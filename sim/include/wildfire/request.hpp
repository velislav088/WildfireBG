// SPDX-License-Identifier: GPL-3.0-or-later
//
// Run request (request.json, schema_version 1 or 2; ADR-0029) and operator limits.
// docs/engine-interface.md, "Request file".

#pragma once

#include <cstdint>
#include <string>
#include <vector>

#include <nlohmann/json.hpp>

namespace wildfire {

// Operator caps. Values above a cap are exit code 4 (limit exceeded); values below the
// documented minimum, wrong types and unknown fields are exit code 2 (invalid request).
struct Limits {
    std::int64_t max_ensemble = 2000;
    std::int64_t max_steps = 1000;
    std::int64_t max_cells = 2048LL * 2048LL;  // landscape rows * cols
};

// Highest max_steps each request schema allows. Above an operator cap is still exit 4.
constexpr std::int64_t kSchema1MaxSteps = 1000;
constexpr std::int64_t kSchemaMaxSteps = 50000;
constexpr std::size_t kMaxHorizons = 6;

struct Request {
    int schema_version = 1;
    int ignition_row = 0;
    int ignition_col = 0;
    double wind_speed_ms = 0.0;
    double wind_toward_deg = 0.0;
    int ensemble_size = 0;
    std::uint64_t seed = 0;
    int max_steps = 0;
    // Schema 2: minutes after ignition for which a burn probability raster is written.
    std::vector<int> horizons_min;
    // Filled by the CLI once the run's step is known: the last step that falls within each horizon.
    std::vector<int> horizon_steps;
    nlohmann::json echo;  // the parsed request, written back into run_manifest.json
};

// Parses and validates JSON text against the contract and the limits.
// Grid-dependent checks (ignition inside the grid and burnable) happen after the landscape loads.
Request parse_request(const std::string& json_text, const Limits& limits);

}  // namespace wildfire
