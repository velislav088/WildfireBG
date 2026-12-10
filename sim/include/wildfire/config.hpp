// SPDX-License-Identifier: GPL-3.0-or-later
//
// Model configuration loaded from config/spread_model.yaml (schema_version 1 or 2; ADR-0029).
// Any problem with the file is exit code 2 (invalid request or config).

#pragma once

#include <array>
#include <cmath>
#include <string>
#include <vector>

namespace wildfire {

struct FuelClass {
    bool defined = false;
    std::string name;
    double base_ignition = 0.0;  // per-step probability, [0, 1]
    int burn_steps = 0;          // steps a cell keeps burning, >= 0
    double wind_coefficient = 0.0;  // 1 / (m/s); schema 1 copies the single top-level value
    double slope_coefficient = 0.0;  // dimensionless; schema 1 copies the single top-level value
};

struct ModelConfig {
    int schema_version = 1;
    std::string model_version;
    // Schema 1: the fixed approximate step of ADR-0023. Schema 2: unused (0); see step_s_per_m.
    double time_step_s = 0.0;
    // Schema 2: seconds per metre of cell, so a run's step is step_s_per_m * cell_size_m.
    double step_s_per_m = 0.0;
    // What the time is based on, written to run_manifest.json.
    std::string time_basis;
    // Schema 2: the wind speeds and cell sizes the calibration covers. Schema 1 has none.
    bool has_calibrated_domain = false;
    double domain_wind_min_ms = 0.0;
    double domain_wind_max_ms = 0.0;
    std::vector<double> domain_cell_sizes_m;
    double max_ignition_probability = 0.0;
    double wind_coefficient = 0.0;   // 1 / (m/s); schema 1 only, copied into every class
    double slope_coefficient = 0.0;  // dimensionless; schema 1 only, copied into every class
    double fuel_moisture_fraction = 0.0;
    std::array<FuelClass, 256> fuel_classes{};  // indexed by the uint8 code in fuel.tif

    // A class can be ignited when it has a positive base ignition and burns at least one step.
    bool burnable(int code) const {
        const FuelClass& f = fuel_classes[static_cast<std::size_t>(code)];
        return f.defined && f.base_ignition > 0.0 && f.burn_steps > 0;
    }

    // Seconds one step represents on a grid of this cell size.
    double run_time_step_s(double cell_size_m) const {
        return schema_version == 1 ? time_step_s : step_s_per_m * cell_size_m;
    }

    // True when the run's wind or cell size lies outside what the calibration covers. Always true
    // for a schema 1 config, which is not calibrated.
    bool outside_calibrated_domain(double wind_speed_ms, double cell_size_m) const {
        if (!has_calibrated_domain) return true;
        if (wind_speed_ms < domain_wind_min_ms || wind_speed_ms > domain_wind_max_ms) return true;
        for (double size : domain_cell_sizes_m) {
            if (std::fabs(size - cell_size_m) <= 1e-6) return false;
        }
        return true;
    }
};

// Parses and validates YAML text. Throws EngineError(kInvalidRequest) on any problem.
ModelConfig parse_config(const std::string& yaml_text);

}  // namespace wildfire
