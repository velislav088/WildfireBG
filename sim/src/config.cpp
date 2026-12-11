// SPDX-License-Identifier: GPL-3.0-or-later
//
// Strict loader for config/spread_model.yaml (schema_version 1 or 2). Unknown keys are rejected
// so a typo cannot silently fall back to a default. Schema 2 (ADR-0029) replaces time_step_s with
// step_s_per_m, moves wind_coefficient into each fuel class, and adds time_basis and a calibrated
// domain. Schema 1 is read exactly as before.

#include "wildfire/config.hpp"

#include <cmath>
#include <set>

#include <yaml-cpp/yaml.h>

#include "wildfire/errors.hpp"

namespace wildfire {
namespace {

[[noreturn]] void invalid(const std::string& why) { fail(ExitCode::kInvalidRequest, "config: " + why); }

// Const lookup: a missing key gives an undefined node instead of inserting one.
YAML::Node require(const YAML::Node& map, const std::string& key) {
    const YAML::Node node = map[key];
    if (!node.IsDefined() || node.IsNull()) invalid("missing key '" + key + "'");
    return node;
}

double number(const YAML::Node& map, const std::string& key) {
    const YAML::Node node = require(map, key);
    if (!node.IsScalar()) invalid("'" + key + "' must be a number");
    double v = 0.0;
    if (!YAML::convert<double>::decode(node, v) || !std::isfinite(v)) invalid("'" + key + "' must be a finite number");
    return v;
}

long long integer(const YAML::Node& map, const std::string& key) {
    const YAML::Node node = require(map, key);
    long long v = 0;
    if (!node.IsScalar() || !YAML::convert<long long>::decode(node, v)) invalid("'" + key + "' must be an integer");
    return v;
}

std::string text(const YAML::Node& map, const std::string& key) {
    const YAML::Node node = require(map, key);
    if (!node.IsScalar()) invalid("'" + key + "' must be a string");
    return node.as<std::string>();
}

void only_keys(const YAML::Node& map, const std::set<std::string>& allowed, const std::string& where) {
    for (const auto& kv : map) {
        const std::string key = kv.first.as<std::string>();
        if (!allowed.count(key)) invalid("unknown key '" + key + "' in " + where);
    }
}

void read_domain(const YAML::Node& root, ModelConfig& c) {
    const YAML::Node domain = require(root, "calibrated_domain");
    if (!domain.IsMap()) invalid("calibrated_domain must be a mapping");
    only_keys(domain, {"wind_speed_ms", "cell_sizes_m"}, "calibrated_domain");
    const YAML::Node wind = require(domain, "wind_speed_ms");
    if (!wind.IsMap()) invalid("calibrated_domain.wind_speed_ms must be a mapping");
    only_keys(wind, {"min", "max"}, "calibrated_domain.wind_speed_ms");
    c.domain_wind_min_ms = number(wind, "min");
    c.domain_wind_max_ms = number(wind, "max");
    if (c.domain_wind_min_ms < 0.0 || c.domain_wind_max_ms < c.domain_wind_min_ms) {
        invalid("calibrated_domain.wind_speed_ms needs 0 <= min <= max");
    }
    const YAML::Node sizes = require(domain, "cell_sizes_m");
    if (!sizes.IsSequence() || sizes.size() == 0) invalid("calibrated_domain.cell_sizes_m must be a non-empty list");
    for (const auto& item : sizes) {
        double size = 0.0;
        if (!item.IsScalar() || !YAML::convert<double>::decode(item, size) || !std::isfinite(size) || size <= 0.0) {
            invalid("calibrated_domain.cell_sizes_m must hold positive numbers");
        }
        c.domain_cell_sizes_m.push_back(size);
    }
    c.has_calibrated_domain = true;
}

}  // namespace

ModelConfig parse_config(const std::string& yaml_text) {
    YAML::Node root;
    try {
        root = YAML::Load(yaml_text);
    } catch (const YAML::Exception& e) {
        invalid(std::string("not valid YAML: ") + e.what());
    }
    if (!root.IsMap()) invalid("top level must be a mapping");

    try {
        const long long schema = integer(root, "schema_version");
        if (schema != 1 && schema != 2) invalid("schema_version must be 1 or 2");
        ModelConfig c;
        c.schema_version = static_cast<int>(schema);
        if (schema == 1) {
            only_keys(root,
                      {"schema_version", "model_version", "time_step_s", "neighborhood",
                       "max_ignition_probability", "wind_coefficient", "slope_coefficient",
                       "fuel_classes", "fuel_moisture_fraction"},
                      "top level");
            c.time_step_s = number(root, "time_step_s");
            if (c.time_step_s <= 0.0) invalid("time_step_s must be > 0");
            c.wind_coefficient = number(root, "wind_coefficient");
            c.slope_coefficient = number(root, "slope_coefficient");
            // ADR-0023's approximate scale; ADR-0029 keeps it for configs before calibration.
            c.time_basis = "approximate-grass-12s";
        } else {
            only_keys(root,
                      {"schema_version", "model_version", "time_basis", "step_s_per_m", "neighborhood",
                       "max_ignition_probability", "calibrated_domain",
                       "fuel_classes", "fuel_moisture_fraction"},
                      "top level");
            c.step_s_per_m = number(root, "step_s_per_m");
            if (c.step_s_per_m <= 0.0) invalid("step_s_per_m must be > 0");
            c.time_basis = text(root, "time_basis");
            if (c.time_basis.empty()) invalid("time_basis must not be empty");
            read_domain(root, c);
        }
        c.model_version = text(root, "model_version");
        if (text(root, "neighborhood") != "moore8") invalid("neighborhood must be 'moore8'");
        c.max_ignition_probability = number(root, "max_ignition_probability");
        if (c.max_ignition_probability <= 0.0 || c.max_ignition_probability > 1.0) {
            invalid("max_ignition_probability must be in (0, 1]");
        }
        c.fuel_moisture_fraction = number(root, "fuel_moisture_fraction");
        if (c.fuel_moisture_fraction < 0.0 || c.fuel_moisture_fraction > 1.0) {
            invalid("fuel_moisture_fraction must be in [0, 1]");
        }

        const YAML::Node classes = require(root, "fuel_classes");
        if (!classes.IsMap() || classes.size() == 0) invalid("fuel_classes must be a non-empty mapping");
        for (const auto& kv : classes) {
            int code = -1;
            if (!YAML::convert<int>::decode(kv.first, code) || code < 0 || code > 255) {
                invalid("fuel class codes must be integers 0 to 255");
            }
            const std::string where = "fuel class " + std::to_string(code);
            if (!kv.second.IsMap()) invalid(where + " must be a mapping");
            if (schema == 1) {
                only_keys(kv.second, {"name", "base_ignition", "burn_steps"}, where);
            } else {
                only_keys(kv.second, {"name", "base_ignition", "burn_steps", "wind_coefficient", "slope_coefficient"},
                          where);
            }
            FuelClass& f = c.fuel_classes[static_cast<std::size_t>(code)];
            if (f.defined) invalid(where + " is defined twice");
            f.defined = true;
            f.name = text(kv.second, "name");
            f.base_ignition = number(kv.second, "base_ignition");
            if (f.base_ignition < 0.0 || f.base_ignition > 1.0) invalid(where + ": base_ignition must be in [0, 1]");
            const long long steps = integer(kv.second, "burn_steps");
            if (steps < 0 || steps > 100000) invalid(where + ": burn_steps must be in [0, 100000]");
            f.burn_steps = static_cast<int>(steps);
            f.wind_coefficient = schema == 1 ? c.wind_coefficient : number(kv.second, "wind_coefficient");
            f.slope_coefficient = schema == 1 ? c.slope_coefficient : number(kv.second, "slope_coefficient");
            if (f.base_ignition > 0.0 && f.burn_steps == 0) {
                invalid(where + ": a class that can ignite must burn for at least one step");
            }
        }
        return c;
    } catch (const YAML::Exception& e) {
        invalid(std::string("malformed value: ") + e.what());
    }
}

}  // namespace wildfire
