// SPDX-License-Identifier: GPL-3.0-or-later
//
// Run request (request.json, schema_version 1) and operator limits.
// docs/engine-interface.md, "Request file".

#pragma once

#include <cstdint>
#include <string>

#include <nlohmann/json.hpp>

namespace wildfire {

// Operator caps. Values above a cap are exit code 4 (limit exceeded); values below the
// documented minimum, wrong types and unknown fields are exit code 2 (invalid request).
struct Limits {
    std::int64_t max_ensemble = 2000;
    std::int64_t max_steps = 1000;
    std::int64_t max_cells = 2048LL * 2048LL;  // landscape rows * cols
};

struct Request {
    int ignition_row = 0;
    int ignition_col = 0;
    double wind_speed_ms = 0.0;
    double wind_toward_deg = 0.0;
    int ensemble_size = 0;
    std::uint64_t seed = 0;
    int max_steps = 0;
    nlohmann::json echo;  // the parsed request, written back into run_manifest.json
};

// Parses and validates JSON text against the contract and the limits.
// Grid-dependent checks (ignition inside the grid and burnable) happen after the landscape loads.
Request parse_request(const std::string& json_text, const Limits& limits);

}  // namespace wildfire
