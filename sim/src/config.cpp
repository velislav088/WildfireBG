// SPDX-License-Identifier: GPL-3.0-or-later
//
// Strict loader for config/spread_model.yaml (schema_version 1). Unknown keys are rejected so
// a typo cannot silently fall back to a default.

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
        only_keys(root,
                  {"schema_version", "model_version", "time_step_s", "neighborhood",
                   "max_ignition_probability", "wind_coefficient", "slope_coefficient",
                   "fuel_classes", "fuel_moisture_fraction"},
                  "top level");

        if (integer(root, "schema_version") != 1) invalid("schema_version must be 1");
        ModelConfig c;
        c.model_version = text(root, "model_version");
        c.time_step_s = number(root, "time_step_s");
        if (c.time_step_s <= 0.0) invalid("time_step_s must be > 0");
        if (text(root, "neighborhood") != "moore8") invalid("neighborhood must be 'moore8'");
        c.max_ignition_probability = number(root, "max_ignition_probability");
        if (c.max_ignition_probability <= 0.0 || c.max_ignition_probability > 1.0) {
            invalid("max_ignition_probability must be in (0, 1]");
        }
        c.wind_coefficient = number(root, "wind_coefficient");
        c.slope_coefficient = number(root, "slope_coefficient");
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
            only_keys(kv.second, {"name", "base_ignition", "burn_steps"}, where);
            FuelClass& f = c.fuel_classes[static_cast<std::size_t>(code)];
            if (f.defined) invalid(where + " is defined twice");
            f.defined = true;
            f.name = text(kv.second, "name");
            f.base_ignition = number(kv.second, "base_ignition");
            if (f.base_ignition < 0.0 || f.base_ignition > 1.0) invalid(where + ": base_ignition must be in [0, 1]");
            const long long steps = integer(kv.second, "burn_steps");
            if (steps < 0 || steps > 100000) invalid(where + ": burn_steps must be in [0, 100000]");
            f.burn_steps = static_cast<int>(steps);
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
