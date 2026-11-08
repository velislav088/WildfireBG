// SPDX-License-Identifier: GPL-3.0-or-later
//
// Model configuration loaded from config/spread_model.yaml (schema_version 1).
// Any problem with the file is exit code 2 (invalid request or config).

#pragma once

#include <array>
#include <string>

namespace wildfire {

struct FuelClass {
    bool defined = false;
    std::string name;
    double base_ignition = 0.0;  // per-step probability, [0, 1]
    int burn_steps = 0;          // steps a cell keeps burning, >= 0
};

struct ModelConfig {
    std::string model_version;
    double time_step_s = 0.0;
    double max_ignition_probability = 0.0;
    double wind_coefficient = 0.0;   // 1 / (m/s)
    double slope_coefficient = 0.0;  // dimensionless
    double fuel_moisture_fraction = 0.0;
    std::array<FuelClass, 256> fuel_classes{};  // indexed by the uint8 code in fuel.tif

    // A class can be ignited when it has a positive base ignition and burns at least one step.
    bool burnable(int code) const {
        const FuelClass& f = fuel_classes[static_cast<std::size_t>(code)];
        return f.defined && f.base_ignition > 0.0 && f.burn_steps > 0;
    }
};

// Parses and validates YAML text. Throws EngineError(kInvalidRequest) on any problem.
ModelConfig parse_config(const std::string& yaml_text);

}  // namespace wildfire
