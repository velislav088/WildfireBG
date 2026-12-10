// SPDX-License-Identifier: GPL-3.0-or-later
//
// CLI: argument parsing, the run pipeline, logs (stderr, JSON lines) and the summary line
// (stdout, one JSON object). Every exception is caught here and mapped to an exit code.

#include "wildfire/cli.hpp"

#include <chrono>
#include <ctime>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <nlohmann/json.hpp>

#include "wildfire/errors.hpp"
#include "wildfire/geotiff.hpp"
#include "wildfire/sha256.hpp"
#include "wildfire/version.hpp"

namespace wildfire {

const char* exit_code_name(ExitCode code) {
    switch (code) {
        case ExitCode::kSuccess:
            return "succeeded";
        case ExitCode::kInvalidRequest:
            return "invalid_request";
        case ExitCode::kLandscapeError:
            return "landscape_error";
        case ExitCode::kLimitExceeded:
            return "limit_exceeded";
        case ExitCode::kInternalError:
            return "engine_error";
    }
    return "engine_error";
}

namespace {

namespace fs = std::filesystem;
using nlohmann::json;
using nlohmann::ordered_json;

struct Options {
    std::string config;
    std::string request;
    std::string landscape;
    std::string out;
    bool verify = true;
    std::string device = "cpu";  // "cpu" or "cuda"
    Limits limits;
};

[[noreturn]] void usage(const std::string& why) { fail(ExitCode::kInvalidRequest, "usage: " + why); }

std::int64_t parse_limit(const std::string& flag, const std::string& value) {
    try {
        std::size_t used = 0;
        const long long v = std::stoll(value, &used);
        if (used != value.size() || v < 1) usage(flag + " must be a positive integer");
        return v;
    } catch (const EngineError&) {
        throw;
    } catch (const std::exception&) {
        usage(flag + " must be a positive integer");
    }
}

Options parse_args(const std::vector<std::string>& args) {
    if (args.empty() || args[0] != "run")
        usage("wildfire-sim run --config <yaml> --request <json> --landscape <dir> --out <dir>");
    Options o;
    for (std::size_t i = 1; i < args.size(); ++i) {
        const std::string& a = args[i];
        if (a == "--no-verify") {
            o.verify = false;
            continue;
        }
        if (i + 1 >= args.size()) usage("missing value for " + a);
        const std::string& v = args[++i];
        if (a == "--config")
            o.config = v;
        else if (a == "--request")
            o.request = v;
        else if (a == "--landscape")
            o.landscape = v;
        else if (a == "--out")
            o.out = v;
        else if (a == "--max-ensemble")
            o.limits.max_ensemble = parse_limit(a, v);
        else if (a == "--max-steps")
            o.limits.max_steps = parse_limit(a, v);
        else if (a == "--max-cells")
            o.limits.max_cells = parse_limit(a, v);
        else if (a == "--device") {
            if (v != "cpu" && v != "cuda") usage("--device must be 'cpu' or 'cuda'");
            o.device = v;
        } else
            usage("unknown argument " + a);
    }
    if (o.config.empty() || o.request.empty() || o.landscape.empty() || o.out.empty()) {
        usage("--config, --request, --landscape and --out are required");
    }
    return o;
}

std::string read_text(const std::string& path, const char* what) {
    std::ifstream in(path, std::ios::binary);
    if (!in) fail(ExitCode::kInvalidRequest, std::string("cannot read ") + what + " file: " + path);
    return std::string(std::istreambuf_iterator<char>(in), std::istreambuf_iterator<char>());
}

void write_file(const fs::path& path, const std::string& bytes) {
    std::ofstream o(path, std::ios::binary | std::ios::trunc);
    o.write(bytes.data(), static_cast<std::streamsize>(bytes.size()));
    o.close();
    if (!o) fail(ExitCode::kInternalError, "cannot write " + path.string());
}

std::string utc_now_iso8601() {
    const std::time_t now = std::chrono::system_clock::to_time_t(std::chrono::system_clock::now());
    std::tm tm{};
#if defined(_WIN32)
    gmtime_s(&tm, &now);
#else
    gmtime_r(&now, &tm);
#endif
    char buf[32];
    std::strftime(buf, sizeof buf, "%Y-%m-%dT%H:%M:%SZ", &tm);
    return buf;
}

void log(std::ostream& err, const char* level, const std::string& event,
         const json& fields = json::object()) {
    json line = {{"level", level}, {"event", event}};
    line.update(fields);
    err << line.dump() << '\n';
}

int run(const std::vector<std::string>& args, std::ostream& out, std::ostream& err,
        const EnsembleRunner& cpu_runner, const EnsembleRunner& cuda_runner) {
    const Options o = parse_args(args);

    std::error_code ec;
    if (!fs::is_directory(o.out, ec)) usage("--out must be an existing directory");
    if (!fs::is_empty(o.out, ec) || ec) usage("--out must be empty");

    const std::string config_text = read_text(o.config, "config");
    const ModelConfig config = parse_config(config_text);
    Request request = parse_request(read_text(o.request, "request"), o.limits);
    log(err, "info", "inputs_valid", {{"model_version", config.model_version}});

    const Landscape landscape = load_landscape(o.landscape, config, o.verify);
    const std::int64_t cells = static_cast<std::int64_t>(landscape.rows) * landscape.cols;
    if (cells > o.limits.max_cells) {
        fail(ExitCode::kLimitExceeded, "landscape has " + std::to_string(cells) +
                                           " cells, above the limit of " +
                                           std::to_string(o.limits.max_cells));
    }
    if (request.ignition_row >= landscape.rows || request.ignition_col >= landscape.cols) {
        fail(ExitCode::kInvalidRequest, "request: ignition cell is outside the landscape grid");
    }
    const std::uint8_t ignition_fuel =
        landscape
            .fuel[static_cast<std::size_t>(request.ignition_row) * static_cast<std::size_t>(landscape.cols) +
                  static_cast<std::size_t>(request.ignition_col)];
    if (!config.burnable(ignition_fuel)) {
        fail(ExitCode::kInvalidRequest,
             "request: ignition cell is not burnable (fuel class " + std::to_string(ignition_fuel) + ")");
    }
    log(err, "info", "landscape_loaded", {{"rows", landscape.rows}, {"cols", landscape.cols}});

    // Real time (ADR-0029): the step follows from the config and, for schema 2, the cell size.
    const double time_step_s = config.run_time_step_s(landscape.cell_size_m);
    const double run_s = static_cast<double>(request.max_steps) * time_step_s;
    for (int minutes : request.horizons_min) {
        // A relative margin of 1e-9 keeps a horizon equal to the run's length despite rounding.
        if (static_cast<double>(minutes) * 60.0 > run_s * (1.0 + 1e-9)) {
            fail(ExitCode::kInvalidRequest, "request: horizon of " + std::to_string(minutes) +
                                                " min is past the end of the run");
        }
        request.horizon_steps.push_back(horizon_step_limit(minutes, time_step_s));
    }
    // Wind series (ADR-0029, items 14 and 15): every entry starts before the end of the run, and
    // the engine needs the first step of each. The margin keeps an entry at the run's length out
    // despite rounding.
    for (const WindEntry& entry : request.wind_series) {
        if (static_cast<double>(entry.from_min) * 60.0 >= run_s * (1.0 - 1e-9)) {
            fail(ExitCode::kInvalidRequest, "request: wind_series entry from " + std::to_string(entry.from_min) +
                                                " min is not before the end of the run");
        }
        request.wind_series_steps.push_back(wind_entry_first_step(entry.from_min, time_step_s));
    }
    // Outside the calibrated domain when the wind, or any entry of the series, is (ADR-0029, item 4).
    bool outside_domain = request.wind_series.empty() &&
                          config.outside_calibrated_domain(request.wind_speed_ms, landscape.cell_size_m);
    for (const WindEntry& entry : request.wind_series) {
        outside_domain = outside_domain || config.outside_calibrated_domain(entry.speed_ms, landscape.cell_size_m);
    }

    const std::string started_at = utc_now_iso8601();
    const auto t0 = std::chrono::steady_clock::now();
    log(err, "info", "run_started", {{"device", o.device}});
    const EnsembleResult result = (o.device == "cuda" ? cuda_runner : cpu_runner)(config, landscape, request);
    const auto runtime_ms =
        std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now() - t0).count();
    bool complete = result.members_completed == request.ensemble_size &&
                    result.burn_counts.size() == static_cast<std::size_t>(cells) &&
                    result.arrival_step_sums.size() == static_cast<std::size_t>(cells) &&
                    result.horizon_counts.size() == request.horizon_steps.size();
    for (const auto& counts : result.horizon_counts) {
        complete = complete && counts.size() == static_cast<std::size_t>(cells);
    }
    if (!complete) fail(ExitCode::kInternalError, "engine returned an incomplete result");

    Raster raster;
    raster.rows = landscape.rows;
    raster.cols = landscape.cols;
    raster.type = SampleType::kFloat32;
    raster.f32 = burn_probability(result, request.ensemble_size);
    raster.geo = landscape.geo;
    const std::vector<std::uint8_t> tif = encode_geotiff(raster);
    write_file(fs::path(o.out) / "burn_probability.tif", std::string(tif.begin(), tif.end()));

    raster.f32 = arrival_time_mean(result);
    raster.nodata_ascii = "-1";
    const auto arrival_tif = encode_geotiff(raster);
    write_file(fs::path(o.out) / "arrival_time_mean.tif",
               std::string(arrival_tif.begin(), arrival_tif.end()));

    ordered_json outputs = {"burn_probability.tif", "arrival_time_mean.tif"};
    ordered_json horizons = ordered_json::array();
    raster.nodata_ascii.clear();
    for (std::size_t h = 0; h < request.horizons_min.size(); ++h) {
        const std::string name = "burn_probability_" + std::to_string(request.horizons_min[h]) + "min.tif";
        raster.f32 = member_fraction(result.horizon_counts[h], request.ensemble_size);
        const auto horizon_tif = encode_geotiff(raster);
        write_file(fs::path(o.out) / name, std::string(horizon_tif.begin(), horizon_tif.end()));
        outputs.push_back(name);
        horizons.push_back({{"minutes", request.horizons_min[h]}, {"file", name}});
    }

    ordered_json manifest;
    manifest["schema_version"] = 1;
    manifest["outputs"] = outputs;
    if (!horizons.empty()) manifest["horizons"] = horizons;
    manifest["engine_version"] = WILDFIRE_ENGINE_VERSION;
    manifest["engine_commit"] = WILDFIRE_ENGINE_COMMIT;
    manifest["device"] = result.device;
    manifest["config_sha256"] = sha256_hex(config_text);
    manifest["landscape_sha256"] = landscape.manifest_sha256;
    manifest["model_version"] = config.model_version;
    manifest["time_step_s"] = time_step_s;
    manifest["time_basis"] = config.time_basis;
    manifest["outside_calibrated_domain"] = outside_domain;
    manifest["request"] = request.echo;
    manifest["ensemble_completed"] = result.members_completed;
    manifest["runtime_ms"] = runtime_ms;
    manifest["started_at"] = started_at;
    write_file(fs::path(o.out) / "run_manifest.json", manifest.dump(2) + "\n");

    log(err, "info", "run_finished",
        {{"device", result.device},
         {"ensemble_completed", result.members_completed},
         {"runtime_ms", runtime_ms}});
    ordered_json summary;
    summary["status"] = "succeeded";
    summary["exit_code"] = 0;
    summary["ensemble_completed"] = result.members_completed;
    summary["runtime_ms"] = runtime_ms;
    out << summary.dump() << '\n';
    return 0;
}

int report_failure(std::ostream& out, std::ostream& err, ExitCode code, const std::string& message) {
    log(err, "error", exit_code_name(code), {{"message", message}});
    ordered_json summary;
    summary["status"] = "failed";
    summary["exit_code"] = static_cast<int>(code);
    summary["error"] = exit_code_name(code);
    summary["message"] = message;
    out << summary.dump() << '\n';
    return static_cast<int>(code);
}

}  // namespace

int run_cli(const std::vector<std::string>& args, std::ostream& out, std::ostream& err,
            const EnsembleRunner& cpu_runner, const EnsembleRunner& cuda_runner) {
    try {
        if (args.size() == 1 && args[0] == "--version") {
            out << json{{"engine_version", WILDFIRE_ENGINE_VERSION},
                        {"engine_commit", WILDFIRE_ENGINE_COMMIT}}
                       .dump()
                << '\n';
            return 0;
        }
        return run(args, out, err, cpu_runner, cuda_runner);
    } catch (const EngineError& e) {
        return report_failure(out, err, e.code(), e.what());
    } catch (const std::exception& e) {
        return report_failure(out, err, ExitCode::kInternalError, std::string("internal error: ") + e.what());
    } catch (...) {
        return report_failure(out, err, ExitCode::kInternalError, "internal error");
    }
}

}  // namespace wildfire
