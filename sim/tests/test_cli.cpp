// SPDX-License-Identifier: GPL-3.0-or-later
//
// CLI exit codes (docs/engine-interface.md, "Exit codes") and run_manifest.json fields.

#include <gtest/gtest.h>

#include <algorithm>
#include <filesystem>
#include <nlohmann/json.hpp>
#include <sstream>
#include <stdexcept>

#include "test_landscape.hpp"
#include "wildfire/cli.hpp"
#include "wildfire/engine_cuda.hpp"
#include "wildfire/errors.hpp"
#include "wildfire/geotiff.hpp"

using namespace wildfire;
namespace fs = std::filesystem;
using nlohmann::json;

namespace {

class Cli : public ::testing::Test {
   protected:
    void SetUp() override {
        root_ = support::make_temp_dir("cli");
        landscape_ = root_ / "landscape";
        out_ = root_ / "out";
        fs::create_directories(out_);
        support::LandscapeSpec spec = support::synthetic_landscape(24, 32);
        spec.fuel[0] = 0;           // cell (0, 0) is non-burnable
        spec.fuel[5 * 32 + 7] = 1;  // cell (5, 7) is burnable
        support::write_landscape(landscape_, spec);
        request_ = json::parse(R"({
          "schema_version": 1,
          "ignition": { "row": 5, "col": 7 },
          "wind": { "speed_ms": 6.0, "toward_deg": 225.0 },
          "ensemble": { "size": 20, "seed": 42 },
          "max_steps": 100
        })");
    }
    void TearDown() override {
        std::error_code ec;
        fs::remove_all(root_, ec);
    }

    int run(std::vector<std::string> extra = {}, const EnsembleRunner& runner = run_ensemble_cpu,
            const EnsembleRunner& cuda_runner = run_ensemble_cuda) {
        support::write_text(root_ / "request.json", request_.dump());
        std::vector<std::string> args = {"run",
                                         "--config",
                                         config_.empty() ? std::string(WILDFIRE_REPO_CONFIG_03) : config_.string(),
                                         "--request",
                                         (root_ / "request.json").string(),
                                         "--landscape",
                                         landscape_.string(),
                                         "--out",
                                         out_.string()};
        args.insert(args.end(), extra.begin(), extra.end());
        std::ostringstream out, err;
        const int code = run_cli(args, out, err, runner, cuda_runner);
        stdout_ = out.str();
        stderr_ = err.str();
        return code;
    }

    json summary() const { return json::parse(stdout_); }

    // Switch the run to a schema 2 config (ADR-0029) with this step per metre.
    void use_schema_two(double step_s_per_m = 0.2) {
        config_ = root_ / "config2.yaml";
        support::write_text(config_, std::string(R"(schema_version: 2
model_version: "test-0.4"
time_basis: calibrated-test
step_s_per_m: )") + std::to_string(step_s_per_m) + R"(
neighborhood: moore8
max_ignition_probability: 0.95
fuel_moisture_fraction: 1.0
calibrated_domain:
  wind_speed_ms: { min: 2, max: 12 }
  cell_sizes_m: [30, 60]
fuel_classes:
  0: { name: non_burnable, base_ignition: 0.0, burn_steps: 0, wind_coefficient: 0.0, slope_coefficient: 0.0 }
  1: { name: grass, base_ignition: 0.3, burn_steps: 3, wind_coefficient: 0.07, slope_coefficient: 1.5 }
  2: { name: shrub, base_ignition: 0.2, burn_steps: 5, wind_coefficient: 0.05, slope_coefficient: 1.1 }
  3: { name: forest, base_ignition: 0.1, burn_steps: 8, wind_coefficient: 0.03, slope_coefficient: 1.9 }
  4: { name: cropland_low, base_ignition: 0.1, burn_steps: 2, wind_coefficient: 0.07, slope_coefficient: 1.4 }
)");
        request_["schema_version"] = 2;
    }

    std::vector<float> raster(const std::string& name) const {
        const auto bytes = support::read_file(out_ / name);
        return decode_geotiff(std::vector<std::uint8_t>(bytes.begin(), bytes.end())).f32;
    }

    fs::path root_, landscape_, out_, config_;
    json request_;
    std::string stdout_, stderr_;
};

}  // namespace

TEST_F(Cli, Exit0WritesOutputsAndSummary) {
    ASSERT_EQ(run(), 0) << stdout_ << stderr_;
    EXPECT_TRUE(fs::exists(out_ / "burn_probability.tif"));
    EXPECT_TRUE(fs::exists(out_ / "run_manifest.json"));
    EXPECT_EQ(summary()["status"], "succeeded");
    // Only the summary goes to stdout: exactly one line.
    EXPECT_EQ(std::count(stdout_.begin(), stdout_.end(), '\n'), 1);
    // Every stderr line is a JSON object.
    std::istringstream lines(stderr_);
    for (std::string line; std::getline(lines, line);) EXPECT_TRUE(json::parse(line).is_object()) << line;
}

TEST_F(Cli, RunManifestHasEveryContractField) {
    ASSERT_EQ(run(), 0) << stdout_;
    const json m = json::parse(support::read_file(out_ / "run_manifest.json"));
    for (const char* key :
         {"schema_version", "engine_version", "engine_commit", "device", "config_sha256", "landscape_sha256",
          "request", "ensemble_completed", "runtime_ms", "started_at"}) {
        EXPECT_TRUE(m.contains(key)) << key;
    }
    EXPECT_EQ(m["schema_version"], 1);
    EXPECT_EQ(m["device"], "cpu");
    EXPECT_EQ(m["engine_version"], "0.3.0");
    EXPECT_EQ(m["request"], request_);
    EXPECT_EQ(m["ensemble_completed"], 20);
    EXPECT_EQ(m["config_sha256"].get<std::string>().size(), 64u);
    EXPECT_EQ(m["landscape_sha256"].get<std::string>().size(), 64u);
    EXPECT_TRUE(m["runtime_ms"].is_number_integer());
    EXPECT_EQ(m["started_at"].get<std::string>().back(), 'Z');
}

TEST_F(Cli, Exit2InvalidRequest) {
    request_["unexpected"] = true;
    EXPECT_EQ(run(), 2);
    EXPECT_EQ(summary()["error"], "invalid_request");
}

TEST_F(Cli, Exit2IgnitionOutsideGridOrNotBurnable) {
    request_["ignition"]["row"] = 24;  // rows are 0..23
    EXPECT_EQ(run(), 2);
    request_["ignition"] = {{"row", 0}, {"col", 0}};  // non-burnable
    EXPECT_EQ(run(), 2);
}

TEST_F(Cli, Exit2BadConfigOrUsage) {
    support::write_text(root_ / "bad.yaml", "schema_version: 1\n");
    std::ostringstream out, err;
    EXPECT_EQ(run_cli({"run", "--config", (root_ / "bad.yaml").string(), "--request", "x", "--landscape",
                       landscape_.string(), "--out", out_.string()},
                      out, err),
              2);
    EXPECT_EQ(run({"--bogus", "1"}), 2);
    EXPECT_EQ(run_cli({"simulate"}, out, err), 2);
}

TEST_F(Cli, Exit2OutDirMustBeEmpty) {
    support::write_text(out_ / "leftover.txt", "x");
    EXPECT_EQ(run(), 2);
    EXPECT_EQ(support::read_file(out_ / "leftover.txt"), "x");  // nothing overwritten
}

TEST_F(Cli, Exit3MissingLandscape) {
    fs::remove_all(landscape_);
    EXPECT_EQ(run(), 3);
    EXPECT_EQ(summary()["error"], "landscape_error");
}

TEST_F(Cli, Exit3ChecksumMismatchUnlessNoVerify) {
    json m = json::parse(support::read_file(landscape_ / "manifest.json"));
    m["checksums"]["fuel.tif"] = std::string(64, '0');
    support::write_text(landscape_ / "manifest.json", m.dump());
    EXPECT_EQ(run(), 3);
    EXPECT_EQ(run({"--no-verify"}), 0) << stdout_;
}

TEST_F(Cli, Exit3SizeMismatchAndUnknownFuelClass) {
    json m = json::parse(support::read_file(landscape_ / "manifest.json"));
    m["rows"] = 25;
    support::write_text(landscape_ / "manifest.json", m.dump());
    EXPECT_EQ(run(), 3);

    support::LandscapeSpec spec = support::synthetic_landscape(24, 32);
    spec.fuel[5 * 32 + 7] = 1;
    spec.fuel[100] = 9;  // not defined in the config
    fs::remove_all(landscape_);
    support::write_landscape(landscape_, spec);
    EXPECT_EQ(run(), 3);
}

TEST_F(Cli, Exit3CorruptRaster) {
    support::write_text(landscape_ / "elevation.tif", "not a tiff");
    EXPECT_EQ(run({"--no-verify"}), 3);
}

TEST_F(Cli, Exit4Limits) {
    request_["ensemble"]["size"] = 2001;
    EXPECT_EQ(run(), 4);
    EXPECT_EQ(summary()["error"], "limit_exceeded");
    request_["ensemble"]["size"] = 20;
    request_["max_steps"] = 1001;
    EXPECT_EQ(run(), 4);
    request_["max_steps"] = 100;
    EXPECT_EQ(run({"--max-cells", "100"}), 4);  // grid is 24 x 32 = 768 cells
    EXPECT_EQ(run({"--max-ensemble", "10"}), 4);
}

TEST_F(Cli, Exit5InternalError) {
    const EnsembleRunner throwing = [](const ModelConfig&, const Landscape&,
                                       const Request&) -> EnsembleResult {
        throw std::runtime_error("simulated device failure");
    };
    EXPECT_EQ(run({}, throwing), 5);
    EXPECT_EQ(summary()["error"], "engine_error");

    const EnsembleRunner incomplete = [](const ModelConfig&, const Landscape&, const Request&) {
        return EnsembleResult{};
    };
    EXPECT_EQ(run({}, incomplete), 5);
}

// ---- --device (T-005) -----------------------------------------------------------------------

TEST_F(Cli, DeviceDefaultsToCpu) {
    ASSERT_EQ(run(), 0) << stdout_;
    EXPECT_EQ(json::parse(support::read_file(out_ / "run_manifest.json"))["device"], "cpu");
}

TEST_F(Cli, UnknownDeviceIsExit2) {
    EXPECT_EQ(run({"--device", "tpu"}), 2);
    EXPECT_EQ(summary()["error"], "invalid_request");
}

TEST_F(Cli, DeviceCudaUsesTheCudaRunnerAndRecordsItsName) {
    bool cpu_called = false;
    const EnsembleRunner cpu = [&](const ModelConfig& c, const Landscape& l, const Request& r) {
        cpu_called = true;
        return run_ensemble_cpu(c, l, r);
    };
    const EnsembleRunner fake_cuda = [](const ModelConfig& c, const Landscape& l, const Request& r) {
        EnsembleResult result = run_ensemble_cpu(c, l, r);
        result.device = "cuda:Fake GPU";
        return result;
    };
    ASSERT_EQ(run({"--device", "cuda"}, cpu, fake_cuda), 0) << stdout_;
    EXPECT_FALSE(cpu_called);
    EXPECT_EQ(json::parse(support::read_file(out_ / "run_manifest.json"))["device"], "cuda:Fake GPU");
}

TEST_F(Cli, CudaFailureIsExit5WithAClearMessage) {
    const EnsembleRunner failing = [](const ModelConfig&, const Landscape&,
                                      const Request&) -> EnsembleResult {
        fail(ExitCode::kInternalError, "cuda: no CUDA device found");
    };
    EXPECT_EQ(run({"--device", "cuda"}, run_ensemble_cpu, failing), 5);
    EXPECT_EQ(summary()["error"], "engine_error");
    EXPECT_NE(summary()["message"].get<std::string>().find("no CUDA device"), std::string::npos);
    EXPECT_FALSE(std::filesystem::exists(out_ / "burn_probability.tif"));
}

#ifndef WILDFIRE_HAVE_CUDA
TEST_F(Cli, DeviceCudaWithoutCudaBuildFailsCleanly) {
    // The real CUDA runner of a build with WILDFIRE_ENABLE_CUDA=OFF.
    EXPECT_EQ(run({"--device", "cuda"}), 5);
    EXPECT_EQ(summary()["error"], "engine_error");
    EXPECT_NE(summary()["message"].get<std::string>().find("WILDFIRE_ENABLE_CUDA"), std::string::npos);
}
#endif

TEST_F(Cli, ArrivalRasterHasLandscapeGridAndNoData) {
    ASSERT_EQ(run(), 0) << stdout_ << stderr_;
    const auto bytes = support::read_file(out_ / "arrival_time_mean.tif");
    const auto arrival = decode_geotiff(std::vector<std::uint8_t>(bytes.begin(), bytes.end()));
    const auto elevation_bytes = support::read_file(landscape_ / "elevation.tif");
    const auto elevation =
        decode_geotiff(std::vector<std::uint8_t>(elevation_bytes.begin(), elevation_bytes.end()));
    EXPECT_EQ(arrival.type, SampleType::kFloat32);
    EXPECT_EQ(arrival.rows, 24);
    EXPECT_EQ(arrival.cols, 32);
    EXPECT_EQ(arrival.geo.pixel_scale, elevation.geo.pixel_scale);
    EXPECT_EQ(arrival.geo.tiepoint, elevation.geo.tiepoint);
    EXPECT_EQ(arrival.geo.geo_keys, elevation.geo.geo_keys);
    EXPECT_EQ(arrival.geo.geo_doubles, elevation.geo.geo_doubles);
    EXPECT_EQ(arrival.geo.geo_ascii, elevation.geo.geo_ascii);
    EXPECT_EQ(arrival.nodata_ascii, "-1");
    EXPECT_EQ(arrival.f32[0], -1.0f);
    EXPECT_EQ(arrival.f32[5 * 32 + 7], 0.0f);
    const auto manifest = json::parse(support::read_file(out_ / "run_manifest.json"));
    EXPECT_EQ(manifest["outputs"], json::array({"burn_probability.tif", "arrival_time_mean.tif"}));
    EXPECT_EQ(manifest["schema_version"], 1);
}

TEST_F(Cli, MissingArrivalSumsIsExit5BeforeWritingOutputs) {
    const EnsembleRunner malformed = [](const ModelConfig& c, const Landscape& l, const Request& r) {
        auto res = run_ensemble_cpu(c, l, r);
        res.arrival_step_sums.clear();
        return res;
    };
    EXPECT_EQ(run({}, malformed), 5);
    EXPECT_EQ(summary()["error"], "engine_error");
    EXPECT_TRUE(fs::is_empty(out_));
}

TEST_F(Cli, ManifestHasTimeFieldsForSchemaOne) {
    ASSERT_EQ(run(), 0) << stdout_ << stderr_;
    const json m = json::parse(support::read_file(out_ / "run_manifest.json"));
    EXPECT_EQ(m["model_version"], "0.3-provisional");
    EXPECT_EQ(m["time_step_s"], 12.0);
    EXPECT_EQ(m["time_basis"], "approximate-grass-12s");
    EXPECT_EQ(m["outside_calibrated_domain"], true);
    EXPECT_FALSE(m.contains("horizons"));
}

TEST_F(Cli, ManifestHasTimeFieldsForSchemaTwo) {
    use_schema_two();
    ASSERT_EQ(run(), 0) << stdout_ << stderr_;
    json m = json::parse(support::read_file(out_ / "run_manifest.json"));
    EXPECT_EQ(m["model_version"], "test-0.4");
    EXPECT_DOUBLE_EQ(m["time_step_s"].get<double>(), 0.2 * 30.0);
    EXPECT_EQ(m["time_basis"], "calibrated-test");
    EXPECT_EQ(m["outside_calibrated_domain"], false);
    EXPECT_EQ(m["request"]["schema_version"], 2);
    fs::remove_all(out_);
    fs::create_directories(out_);
    request_["wind"]["speed_ms"] = 1.0;  // below the calibrated wind range
    ASSERT_EQ(run(), 0) << stdout_ << stderr_;
    m = json::parse(support::read_file(out_ / "run_manifest.json"));
    EXPECT_EQ(m["outside_calibrated_domain"], true);
}

TEST_F(Cli, WritesHorizonRasters) {
    use_schema_two();  // 6 s a step: 100 steps are 10 minutes
    request_["horizons_min"] = json::array({1, 2});
    ASSERT_EQ(run(), 0) << stdout_ << stderr_;
    const json m = json::parse(support::read_file(out_ / "run_manifest.json"));
    EXPECT_EQ(m["outputs"], json::array({"burn_probability.tif", "arrival_time_mean.tif",
                                         "burn_probability_1min.tif", "burn_probability_2min.tif"}));
    EXPECT_EQ(m["horizons"], json::parse(R"([{"minutes": 1, "file": "burn_probability_1min.tif"},
                                            {"minutes": 2, "file": "burn_probability_2min.tif"}])"));
    const auto all = raster("burn_probability.tif");
    const auto one = raster("burn_probability_1min.tif");
    const auto two = raster("burn_probability_2min.tif");
    ASSERT_EQ(one.size(), all.size());
    ASSERT_EQ(two.size(), all.size());
    for (std::size_t i = 0; i < all.size(); ++i) {
        EXPECT_GE(one[i], 0.0f);
        EXPECT_LE(one[i], two[i]);
        EXPECT_LE(two[i], all[i]);
    }
    EXPECT_EQ(one[5 * 32 + 7], 1.0f);  // the ignition cell burns from the start
}

TEST_F(Cli, HorizonPastTheRunIsExitTwo) {
    use_schema_two();  // 100 steps of 6 s: 10 minutes
    request_["horizons_min"] = json::array({10});
    ASSERT_EQ(run(), 0) << stdout_ << stderr_;
    fs::remove_all(out_);
    fs::create_directories(out_);
    request_["horizons_min"] = json::array({11});
    EXPECT_EQ(run(), 2);
    EXPECT_EQ(summary()["error"], "invalid_request");
    EXPECT_TRUE(fs::is_empty(out_));
}

TEST_F(Cli, MissingHorizonCountsIsExit5BeforeWritingOutputs) {
    use_schema_two();
    request_["horizons_min"] = json::array({1});
    const EnsembleRunner malformed = [](const ModelConfig& c, const Landscape& l, const Request& r) {
        auto res = run_ensemble_cpu(c, l, r);
        res.horizon_counts.clear();
        return res;
    };
    EXPECT_EQ(run({}, malformed), 5);
    EXPECT_EQ(summary()["error"], "engine_error");
    EXPECT_TRUE(fs::is_empty(out_));
}


// ---- Wind series (ADR-0029, items 14 and 15) -------------------------------------------------

TEST_F(Cli, OneEntryWindSeriesGivesIdenticalRasters) {
    use_schema_two();
    request_["horizons_min"] = json::array({2});
    ASSERT_EQ(run(), 0) << stdout_ << stderr_;
    const std::vector<std::string> files = {"burn_probability.tif", "arrival_time_mean.tif",
                                            "burn_probability_2min.tif"};
    std::vector<std::string> wind_bytes;
    for (const auto& name : files) wind_bytes.push_back(support::read_file(out_ / name));

    fs::remove_all(out_);
    fs::create_directories(out_);
    request_.erase("wind");
    request_["wind_series"] = json::parse(R"([{ "from_min": 0, "speed_ms": 6.0, "toward_deg": 225.0 }])");
    ASSERT_EQ(run(), 0) << stdout_ << stderr_;
    for (std::size_t i = 0; i < files.size(); ++i) {
        EXPECT_EQ(support::read_file(out_ / files[i]), wind_bytes[i]) << files[i];
    }
    // The manifest differs only because it echoes the request.
    const json m = json::parse(support::read_file(out_ / "run_manifest.json"));
    EXPECT_EQ(m["request"], request_);
    EXPECT_FALSE(m["request"].contains("wind"));
}

TEST_F(Cli, WindSeriesSwitchesAtTheEntryStep) {
    // A 1 x 21 strip lit at column 10; 45 s steps (1.5 s per metre, 30 m cells). Spread goes only
    // straight downwind, with certainty. East until minute 2, which lies inside step 3 (90 s to
    // 135 s), so step 4 is the first that blows west: column 9 ignites at step 4.
    support::LandscapeSpec strip;
    strip.rows = 1;
    strip.cols = 21;
    fs::remove_all(landscape_);
    support::write_landscape(landscape_, strip);
    config_ = root_ / "downwind.yaml";
    support::write_text(config_, R"(schema_version: 2
model_version: "test-0.4"
time_basis: calibrated-test
step_s_per_m: 1.5
neighborhood: moore8
max_ignition_probability: 1.0
fuel_moisture_fraction: 1.0
calibrated_domain:
  wind_speed_ms: { min: 2, max: 12 }
  cell_sizes_m: [30]
fuel_classes:
  1: { name: downwind_only, base_ignition: 1e-200, burn_steps: 1000, wind_coefficient: 20.0, slope_coefficient: 0.0 }
)");
    request_ = json::parse(R"({
      "schema_version": 2,
      "ignition": { "row": 0, "col": 10 },
      "wind_series": [
        { "from_min": 0, "speed_ms": 30.0, "toward_deg": 90.0 },
        { "from_min": 2, "speed_ms": 30.0, "toward_deg": 270.0 }
      ],
      "ensemble": { "size": 1, "seed": 1 },
      "max_steps": 6
    })");
    ASSERT_EQ(run(), 0) << stdout_ << stderr_;
    const std::vector<float> expected = {-1, -1, -1, -1, -1, -1, -1, 6, 5, 4, 0, 1, 2, 3, -1, -1, -1, -1, -1, -1, -1};
    EXPECT_EQ(raster("arrival_time_mean.tif"), expected);
    EXPECT_EQ(json::parse(support::read_file(out_ / "run_manifest.json"))["outside_calibrated_domain"], true);
}

TEST_F(Cli, WindSeriesPastTheRunIsExitTwo) {
    use_schema_two();  // 100 steps of 6 s: 10 minutes
    request_.erase("wind");
    request_["wind_series"] = json::parse(R"([{ "from_min": 0, "speed_ms": 6.0, "toward_deg": 225.0 },
                                              { "from_min": 9, "speed_ms": 6.0, "toward_deg": 45.0 }])");
    ASSERT_EQ(run(), 0) << stdout_ << stderr_;
    fs::remove_all(out_);
    fs::create_directories(out_);
    request_["wind_series"][1]["from_min"] = 10;  // equal to the run's length (6 s exactly): not before its end
    EXPECT_EQ(run(), 2);
    EXPECT_EQ(summary()["error"], "invalid_request");
    fs::remove_all(out_);
    fs::create_directories(out_);
    use_schema_two(0.200001);  // a step just over 6 s: the run is just over 10 minutes, so minute 10 is
    ASSERT_EQ(run(), 0) << stdout_ << stderr_;  // before its end (ADR-0029, item 14: strictly less)
    fs::remove_all(out_);
    fs::create_directories(out_);
    use_schema_two();
    EXPECT_EQ(run(), 2);
    EXPECT_EQ(summary()["error"], "invalid_request");
    EXPECT_NE(summary()["message"].get<std::string>().find("wind_series"), std::string::npos);
    EXPECT_TRUE(fs::is_empty(out_));
}

TEST_F(Cli, WindSeriesSetsTheDomainFlag) {
    use_schema_two();  // calibrated wind 2 to 12 m/s, 30 m cells
    request_.erase("wind");
    request_["wind_series"] = json::parse(R"([{ "from_min": 0, "speed_ms": 2.0, "toward_deg": 225.0 },
                                              { "from_min": 3, "speed_ms": 12.0, "toward_deg": 45.0 }])");
    ASSERT_EQ(run(), 0) << stdout_ << stderr_;
    EXPECT_EQ(json::parse(support::read_file(out_ / "run_manifest.json"))["outside_calibrated_domain"], false);
    for (const double speed : {1.0, 13.0}) {
        fs::remove_all(out_);
        fs::create_directories(out_);
        request_["wind_series"][1]["speed_ms"] = speed;  // one entry outside the range
        ASSERT_EQ(run(), 0) << stdout_ << stderr_;
        EXPECT_EQ(json::parse(support::read_file(out_ / "run_manifest.json"))["outside_calibrated_domain"], true)
            << speed;
    }
}
