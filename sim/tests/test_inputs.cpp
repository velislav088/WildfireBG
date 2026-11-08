// SPDX-License-Identifier: GPL-3.0-or-later
//
// Request and config validation (docs/engine-interface.md, "Request file").
// Malformed or below-minimum values: exit 2. Above an operator cap: exit 4.

#include <gtest/gtest.h>

#include <string>

#include <nlohmann/json.hpp>

#include "test_landscape.hpp"
#include "wildfire/config.hpp"
#include "wildfire/errors.hpp"
#include "wildfire/request.hpp"

using namespace wildfire;
using nlohmann::json;

namespace {

json valid_request() {
    return json::parse(R"({
      "schema_version": 1,
      "ignition": { "row": 240, "col": 310 },
      "wind": { "speed_ms": 6.0, "toward_deg": 225.0 },
      "ensemble": { "size": 500, "seed": 42 },
      "max_steps": 400
    })");
}

ExitCode request_code(const json& j, const Limits& limits = Limits{}) {
    try {
        parse_request(j.dump(), limits);
        return ExitCode::kSuccess;
    } catch (const EngineError& e) {
        return e.code();
    }
}

std::string repo_config() { return support::read_file(WILDFIRE_REPO_CONFIG); }

ExitCode config_code(const std::string& yaml) {
    try {
        parse_config(yaml);
        return ExitCode::kSuccess;
    } catch (const EngineError& e) {
        return e.code();
    }
}

std::string replace(std::string s, const std::string& from, const std::string& to) {
    const auto pos = s.find(from);
    if (pos == std::string::npos) throw std::runtime_error("pattern not found: " + from);
    return s.replace(pos, from.size(), to);
}

}  // namespace

TEST(Request, ValidRequestParses) {
    const Request r = parse_request(valid_request().dump(), Limits{});
    EXPECT_EQ(r.ignition_row, 240);
    EXPECT_EQ(r.ignition_col, 310);
    EXPECT_DOUBLE_EQ(r.wind_speed_ms, 6.0);
    EXPECT_DOUBLE_EQ(r.wind_toward_deg, 225.0);
    EXPECT_EQ(r.ensemble_size, 500);
    EXPECT_EQ(r.seed, 42u);
    EXPECT_EQ(r.max_steps, 400);
    EXPECT_EQ(r.echo, valid_request());
}

TEST(Request, CommittedFixtureIsValid) {
    EXPECT_NO_THROW(parse_request(support::read_file(std::string(WILDFIRE_FIXTURES_DIR) + "/request_small.json"), Limits{}));
}

TEST(Request, RejectsUnknownFieldsAtEveryLevel) {
    for (const char* path : {"/extra", "/ignition/x", "/wind/from_deg", "/ensemble/threads"}) {
        json j = valid_request();
        j[json::json_pointer(path)] = 1;
        EXPECT_EQ(request_code(j), ExitCode::kInvalidRequest) << path;
    }
}

TEST(Request, RejectsMissingFields) {
    for (const char* path : {"/schema_version", "/ignition", "/ignition/row", "/wind/speed_ms",
                             "/wind/toward_deg", "/ensemble/size", "/ensemble/seed", "/max_steps"}) {
        json j = valid_request();
        const json::json_pointer p(path);
        j[p.parent_pointer()].erase(p.back());
        EXPECT_EQ(request_code(j), ExitCode::kInvalidRequest) << path;
    }
}

TEST(Request, BoundaryValuesAreAccepted) {
    for (auto [path, value] : std::vector<std::pair<const char*, json>>{
             {"/wind/speed_ms", 0}, {"/wind/speed_ms", 30}, {"/wind/toward_deg", 0},
             {"/wind/toward_deg", 360}, {"/ensemble/size", 1}, {"/ensemble/size", 2000},
             {"/max_steps", 1}, {"/max_steps", 1000}, {"/ensemble/seed", 0},
             {"/ensemble/seed", 18446744073709551615ULL}, {"/ignition/row", 0}}) {
        json j = valid_request();
        j[json::json_pointer(path)] = value;
        EXPECT_EQ(request_code(j), ExitCode::kSuccess) << path << "=" << value;
    }
}

TEST(Request, OutOfRangeAndWrongTypesAreInvalid) {
    for (auto [path, value] : std::vector<std::pair<const char*, json>>{
             {"/schema_version", 2}, {"/wind/speed_ms", -0.1}, {"/wind/speed_ms", 30.01},
             {"/wind/toward_deg", -1}, {"/wind/toward_deg", 360.5}, {"/wind/speed_ms", "6"},
             {"/ensemble/size", 0}, {"/ensemble/size", -5}, {"/ensemble/size", 10.0},
             {"/max_steps", 0}, {"/max_steps", 2.5}, {"/ensemble/seed", -1},
             {"/ensemble/seed", 4.2}, {"/ignition/row", -1}, {"/ignition/col", 1.5},
             {"/ignition", json::array({1, 2})}}) {
        json j = valid_request();
        j[json::json_pointer(path)] = value;
        EXPECT_EQ(request_code(j), ExitCode::kInvalidRequest) << path << "=" << value;
    }
}

TEST(Request, AboveCapIsLimitExceeded) {
    json j = valid_request();
    j["ensemble"]["size"] = 2001;
    EXPECT_EQ(request_code(j), ExitCode::kLimitExceeded);
    j = valid_request();
    j["max_steps"] = 1001;
    EXPECT_EQ(request_code(j), ExitCode::kLimitExceeded);
    // Operator-configured caps.
    Limits tight;
    tight.max_ensemble = 100;
    tight.max_steps = 50;
    EXPECT_EQ(request_code(valid_request(), tight), ExitCode::kLimitExceeded);
}

TEST(Request, NotJsonIsInvalid) {
    try {
        parse_request("{ not json", Limits{});
        FAIL();
    } catch (const EngineError& e) {
        EXPECT_EQ(e.code(), ExitCode::kInvalidRequest);
    }
}

TEST(Config, RepositoryConfigLoads) {
    const ModelConfig c = parse_config(repo_config());
    EXPECT_EQ(c.model_version, "0.2-provisional");
    EXPECT_DOUBLE_EQ(c.max_ignition_probability, 0.95);
    EXPECT_DOUBLE_EQ(c.wind_coefficient, 0.07);
    EXPECT_DOUBLE_EQ(c.slope_coefficient, 1.5);
    EXPECT_DOUBLE_EQ(c.fuel_moisture_fraction, 0.30);
    EXPECT_FALSE(c.burnable(0));
    EXPECT_TRUE(c.burnable(1));
    EXPECT_EQ(c.fuel_classes[3].burn_steps, 8);
    EXPECT_DOUBLE_EQ(c.fuel_classes[2].base_ignition, 0.30);
    EXPECT_FALSE(c.fuel_classes[5].defined);
}

TEST(Config, InvalidConfigsAreExitTwo) {
    const std::string base = repo_config();
    EXPECT_EQ(config_code(replace(base, "schema_version: 1", "schema_version: 2")), ExitCode::kInvalidRequest);
    EXPECT_EQ(config_code(replace(base, "neighborhood: moore8", "neighborhood: vonneumann")), ExitCode::kInvalidRequest);
    EXPECT_EQ(config_code(replace(base, "max_ignition_probability: 0.95", "max_ignition_probability: 1.5")), ExitCode::kInvalidRequest);
    EXPECT_EQ(config_code(replace(base, "wind_coefficient: 0.07", "wind_coefficient: fast")), ExitCode::kInvalidRequest);
    EXPECT_EQ(config_code(replace(base, "time_step_s: 60", "time_step_s: 60\nextra_key: 1")), ExitCode::kInvalidRequest);
    EXPECT_EQ(config_code(replace(base, "base_ignition: 0.45", "base_ignition: 1.2")), ExitCode::kInvalidRequest);
    EXPECT_EQ(config_code(replace(base, "burn_steps: 3", "burn_steps: 0")), ExitCode::kInvalidRequest);
    EXPECT_EQ(config_code(replace(base, "slope_coefficient: 1.5", "")), ExitCode::kInvalidRequest);
    EXPECT_EQ(config_code("key: [unclosed"), ExitCode::kInvalidRequest);
    EXPECT_EQ(config_code("- a list"), ExitCode::kInvalidRequest);
}
