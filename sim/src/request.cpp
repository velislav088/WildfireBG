// SPDX-License-Identifier: GPL-3.0-or-later
//
// Strict request.json validation (docs/engine-interface.md, "Request file").
// Unknown fields, missing fields, wrong types and values below the documented minimum are
// exit code 2. Values above an operator cap (ensemble size, steps) are exit code 4.

#include "wildfire/request.hpp"

#include <set>

#include "wildfire/errors.hpp"

namespace wildfire {
namespace {

using nlohmann::json;

[[noreturn]] void invalid(const std::string& why) { fail(ExitCode::kInvalidRequest, "request: " + why); }

// `path` is a const char* on purpose: a std::string temporary argument makes GCC's
// -Wdangling-reference warn about the returned reference, which points into `obj`.
const json& object_field(const json& obj, const char* key, const char* path) {
    auto it = obj.find(key);
    if (it == obj.end()) invalid(std::string("missing field '") + path + key + "'");
    return *it;
}

void only_keys(const json& obj, const std::set<std::string>& allowed, const std::string& path) {
    if (!obj.is_object()) invalid("'" + (path.empty() ? std::string("request") : path) + "' must be an object");
    for (auto it = obj.begin(); it != obj.end(); ++it) {
        if (!allowed.count(it.key())) invalid("unknown field '" + path + it.key() + "'");
    }
}

double number(const json& obj, const char* key, const std::string& path, double lo, double hi) {
    const json& v = object_field(obj, key, path.c_str());
    if (!v.is_number()) invalid("'" + path + key + "' must be a number");
    const double d = v.get<double>();
    if (!(d >= lo && d <= hi)) {
        invalid("'" + path + key + "' must be between " + std::to_string(lo) + " and " + std::to_string(hi));
    }
    return d;
}

// Signed integer field. JSON floats such as 3.0 are rejected: the contract says integer.
std::int64_t integer(const json& obj, const char* key, const std::string& path) {
    const json& v = object_field(obj, key, path.c_str());
    if (v.is_number_unsigned()) {
        const auto u = v.get<std::uint64_t>();
        if (u > static_cast<std::uint64_t>(INT64_MAX)) return INT64_MAX;
        return static_cast<std::int64_t>(u);
    }
    if (!v.is_number_integer()) invalid("'" + path + key + "' must be an integer");
    return v.get<std::int64_t>();
}

// Wind series shape: 1 to kMaxWindEntries entries, the first from minute 0, strictly increasing
// minutes, and speed and direction under the rules of `wind`. The run's length is checked by the
// CLI, once the step is known.
std::vector<WindEntry> wind_series(const json& series) {
    if (!series.is_array() || series.empty() || series.size() > kMaxWindEntries) {
        invalid("'wind_series' must be a list of 1 to " + std::to_string(kMaxWindEntries) + " entries");
    }
    std::vector<WindEntry> entries;
    for (std::size_t k = 0; k < series.size(); ++k) {
        const std::string path = "wind_series[" + std::to_string(k) + "].";
        const json& item = series[k];
        only_keys(item, {"from_min", "speed_ms", "toward_deg"}, path);
        const std::int64_t minutes = integer(item, "from_min", path);
        if (minutes < 0 || minutes > INT32_MAX) invalid("'" + path + "from_min' must be at least 0");
        if (k == 0 && minutes != 0) invalid("'wind_series[0].from_min' must be 0");
        if (k > 0 && minutes <= entries.back().from_min) {
            invalid("'wind_series' from_min values must be strictly increasing");
        }
        WindEntry e;
        e.from_min = static_cast<int>(minutes);
        e.speed_ms = number(item, "speed_ms", path, 0.0, 30.0);
        e.toward_deg = number(item, "toward_deg", path, 0.0, 360.0);
        entries.push_back(e);
    }
    return entries;
}

}  // namespace

Request parse_request(const std::string& json_text, const Limits& limits) {
    json root;
    try {
        root = json::parse(json_text);
    } catch (const json::parse_error& e) {
        invalid(std::string("not valid JSON: ") + e.what());
    }

    if (!root.is_object()) invalid("'request' must be an object");
    const json& version = object_field(root, "schema_version", "");
    if (!version.is_number_integer() || (version.get<std::int64_t>() != 1 && version.get<std::int64_t>() != 2)) {
        invalid("schema_version must be 1 or 2");
    }
    Request r;
    r.schema_version = static_cast<int>(version.get<std::int64_t>());
    if (r.schema_version == 1) {
        only_keys(root, {"schema_version", "ignition", "wind", "ensemble", "max_steps"}, "");
    } else {
        only_keys(root, {"schema_version", "ignition", "wind", "wind_series", "ensemble", "max_steps", "horizons_min"},
                  "");
    }

    const json& ignition = object_field(root, "ignition", "");
    only_keys(ignition, {"row", "col"}, "ignition.");
    const std::int64_t row = integer(ignition, "row", "ignition.");
    const std::int64_t col = integer(ignition, "col", "ignition.");
    // The grid check happens later; here only reject values no grid can contain.
    if (row < 0 || row > INT32_MAX) invalid("'ignition.row' is outside the landscape grid");
    if (col < 0 || col > INT32_MAX) invalid("'ignition.col' is outside the landscape grid");
    r.ignition_row = static_cast<int>(row);
    r.ignition_col = static_cast<int>(col);

    // Exactly one of `wind` and `wind_series` (schema 2 only; ADR-0029, item 14).
    if (auto it = root.find("wind_series"); it != root.end()) {
        if (root.contains("wind")) invalid("give either 'wind' or 'wind_series', not both");
        r.wind_series = wind_series(*it);
    } else {
        const json& wind = object_field(root, "wind", "");
        only_keys(wind, {"speed_ms", "toward_deg"}, "wind.");
        r.wind_speed_ms = number(wind, "speed_ms", "wind.", 0.0, 30.0);
        r.wind_toward_deg = number(wind, "toward_deg", "wind.", 0.0, 360.0);
    }

    const json& ensemble = object_field(root, "ensemble", "");
    only_keys(ensemble, {"size", "seed"}, "ensemble.");
    const std::int64_t size = integer(ensemble, "size", "ensemble.");
    if (size < 1) invalid("'ensemble.size' must be at least 1");
    if (size > limits.max_ensemble) {
        fail(ExitCode::kLimitExceeded,
             "request: 'ensemble.size' " + std::to_string(size) + " exceeds the limit of " +
                 std::to_string(limits.max_ensemble));
    }
    r.ensemble_size = static_cast<int>(size);

    const json& seed = object_field(ensemble, "seed", "ensemble.");
    if (!seed.is_number_unsigned()) {
        invalid("'ensemble.seed' must be an unsigned 64-bit integer");
    }
    r.seed = seed.get<std::uint64_t>();

    const std::int64_t steps = integer(root, "max_steps", "");
    if (steps < 1) invalid("'max_steps' must be at least 1");
    // Schema 2: above the schema maximum is invalid whatever the operator cap is.
    if (r.schema_version == 2 && steps > kSchemaMaxSteps) {
        invalid("'max_steps' must be at most " + std::to_string(kSchemaMaxSteps));
    }
    if (steps > limits.max_steps) {
        fail(ExitCode::kLimitExceeded, "request: 'max_steps' " + std::to_string(steps) +
                                           " exceeds the limit of " + std::to_string(limits.max_steps));
    }
    // Schema 1 keeps its order (the cap first, as before ADR-0029); above 1,000 it needs schema 2.
    if (r.schema_version == 1 && steps > kSchema1MaxSteps) {
        invalid("'max_steps' above " + std::to_string(kSchema1MaxSteps) + " needs schema_version 2");
    }
    r.max_steps = static_cast<int>(steps);

    if (auto it = root.find("horizons_min"); it != root.end()) {
        const json& horizons = *it;
        if (!horizons.is_array() || horizons.empty() || horizons.size() > kMaxHorizons) {
            invalid("'horizons_min' must be a list of 1 to " + std::to_string(kMaxHorizons) + " integers");
        }
        for (const json& item : horizons) {
            if (!item.is_number_integer()) invalid("'horizons_min' must hold integers");
            const std::int64_t minutes = item.get<std::int64_t>();
            if (minutes < 1 || minutes > INT32_MAX) invalid("'horizons_min' values must be at least 1");
            if (!r.horizons_min.empty() && minutes <= r.horizons_min.back()) {
                invalid("'horizons_min' must be strictly increasing");
            }
            r.horizons_min.push_back(static_cast<int>(minutes));
        }
    }

    r.echo = root;
    return r;
}

}  // namespace wildfire
