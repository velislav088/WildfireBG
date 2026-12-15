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

std::string provisional_config() { return support::read_file(WILDFIRE_REPO_CONFIG_03); }

// Config schema 2 (ADR-0029): step per metre of cell, a wind coefficient per class, a domain.
const char* kSchemaTwo = R"(schema_version: 2
model_version: "test-0.4"
time_basis: calibrated-test
step_s_per_m: 0.2
neighborhood: moore8
max_ignition_probability: 0.95
fuel_moisture_fraction: 1.0
calibrated_domain:
  wind_speed_ms: { min: 2, max: 12 }
  cell_sizes_m: [30, 60]
fuel_classes:
  0: { name: non_burnable, base_ignition: 0.0, burn_steps: 0, wind_coefficient: 0.0, slope_coefficient: 0.0 }
  1: { name: grass, base_ignition: 0.45, burn_steps: 3, wind_coefficient: 0.11, slope_coefficient: 5.7 }
  3: { name: forest, base_ignition: 0.20, burn_steps: 8, wind_coefficient: 0.04, slope_coefficient: 1.9 }
)";

json schema_two_request() {
    json j = valid_request();
    j["schema_version"] = 2;
    j["max_steps"] = 7200;
    j["horizons_min"] = json::array({60, 180});
    return j;
}

Limits long_runs() {
    Limits limits;
    limits.max_steps = 28800;
    return limits;
}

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
             {"/schema_version", 3}, {"/wind/speed_ms", -0.1}, {"/wind/speed_ms", 30.01},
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

TEST(Config, ProvisionalConfigLoads) {
    const ModelConfig c = parse_config(provisional_config());
    EXPECT_EQ(c.model_version, "0.3-provisional");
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

TEST(Config, CalibratedConfigLoads) {
    // Model 0.4-calibrated (ADR-0029, A1), written by scripts/data/calibrate_spread.py.
    const ModelConfig c = parse_config(support::read_file(WILDFIRE_REPO_CONFIG_04));
    EXPECT_EQ(c.schema_version, 2);
    EXPECT_EQ(c.model_version, "0.4-calibrated");
    EXPECT_EQ(c.time_basis, "calibrated-0.4");
    EXPECT_DOUBLE_EQ(c.run_time_step_s(30.0), 6.0);
    EXPECT_FALSE(c.outside_calibrated_domain(6.0, 30.0));
    EXPECT_TRUE(c.outside_calibrated_domain(13.0, 30.0));
    EXPECT_FALSE(c.burnable(0));
    for (int code : {1, 2, 3, 4}) {
        EXPECT_TRUE(c.burnable(code)) << code;
        EXPECT_GE(c.fuel_classes[code].slope_coefficient, 0.0) << code;
        EXPECT_LE(c.fuel_classes[code].burn_steps, 100000) << code;
    }
}

TEST(Config, InvalidConfigsAreExitTwo) {
    const std::string base = provisional_config();
    EXPECT_EQ(config_code(replace(base, "schema_version: 1", "schema_version: 3")), ExitCode::kInvalidRequest);
    EXPECT_EQ(config_code(replace(base, "neighborhood: moore8", "neighborhood: vonneumann")), ExitCode::kInvalidRequest);
    EXPECT_EQ(config_code(replace(base, "max_ignition_probability: 0.95", "max_ignition_probability: 1.5")), ExitCode::kInvalidRequest);
    EXPECT_EQ(config_code(replace(base, "wind_coefficient: 0.07", "wind_coefficient: fast")), ExitCode::kInvalidRequest);
    EXPECT_EQ(config_code(replace(base, "time_step_s: 12", "time_step_s: 12\nextra_key: 1")), ExitCode::kInvalidRequest);
    EXPECT_EQ(config_code(replace(base, "base_ignition: 0.45", "base_ignition: 1.2")), ExitCode::kInvalidRequest);
    EXPECT_EQ(config_code(replace(base, "burn_steps: 3", "burn_steps: 0")), ExitCode::kInvalidRequest);
    EXPECT_EQ(config_code(replace(base, "slope_coefficient: 1.5", "")), ExitCode::kInvalidRequest);
    EXPECT_EQ(config_code("key: [unclosed"), ExitCode::kInvalidRequest);
    EXPECT_EQ(config_code("- a list"), ExitCode::kInvalidRequest);
}

TEST(Config, SchemaTwoLoads) {
    const ModelConfig c = parse_config(kSchemaTwo);
    EXPECT_EQ(c.schema_version, 2);
    EXPECT_EQ(c.model_version, "test-0.4");
    EXPECT_EQ(c.time_basis, "calibrated-test");
    EXPECT_DOUBLE_EQ(c.step_s_per_m, 0.2);
    EXPECT_DOUBLE_EQ(c.fuel_classes[1].wind_coefficient, 0.11);
    EXPECT_DOUBLE_EQ(c.fuel_classes[3].wind_coefficient, 0.04);
    EXPECT_DOUBLE_EQ(c.fuel_classes[1].slope_coefficient, 5.7);
    EXPECT_DOUBLE_EQ(c.fuel_classes[3].slope_coefficient, 1.9);
    EXPECT_TRUE(c.has_calibrated_domain);
    EXPECT_DOUBLE_EQ(c.run_time_step_s(30.0), 6.0);
    EXPECT_DOUBLE_EQ(c.run_time_step_s(60.0), 12.0);
    EXPECT_FALSE(c.outside_calibrated_domain(6.0, 30.0));
    EXPECT_FALSE(c.outside_calibrated_domain(2.0, 60.0));
    EXPECT_FALSE(c.outside_calibrated_domain(12.0, 30.0));
    EXPECT_TRUE(c.outside_calibrated_domain(1.0, 30.0));
    EXPECT_TRUE(c.outside_calibrated_domain(13.0, 30.0));
    EXPECT_TRUE(c.outside_calibrated_domain(6.0, 45.0));
}

TEST(Config, SchemaOneFillsTheNewFields) {
    const ModelConfig c = parse_config(provisional_config());
    EXPECT_EQ(c.schema_version, 1);
    for (int code : {0, 1, 2, 3, 4}) {
        EXPECT_DOUBLE_EQ(c.fuel_classes[code].wind_coefficient, 0.07) << code;
        EXPECT_DOUBLE_EQ(c.fuel_classes[code].slope_coefficient, 1.5) << code;
    }
    EXPECT_DOUBLE_EQ(c.run_time_step_s(30.0), 12.0);
    EXPECT_DOUBLE_EQ(c.run_time_step_s(60.0), 12.0);
    EXPECT_EQ(c.time_basis, "approximate-grass-12s");
    EXPECT_FALSE(c.has_calibrated_domain);
    EXPECT_TRUE(c.outside_calibrated_domain(6.0, 30.0));
}

TEST(Config, InvalidSchemaTwoIsExitTwo) {
    const std::string base = kSchemaTwo;
    for (const auto& [from, to] : std::vector<std::pair<std::string, std::string>>{
             {"burn_steps: 3, wind_coefficient: 0.11", "burn_steps: 3"},
             {"max_ignition_probability: 0.95", "max_ignition_probability: 0.95\nwind_coefficient: 0.07"},
             {"max_ignition_probability: 0.95", "max_ignition_probability: 0.95\nslope_coefficient: 1.5"},
             {"wind_coefficient: 0.11, slope_coefficient: 5.7", "wind_coefficient: 0.11"},
             {"slope_coefficient: 1.9", "slope_coefficient: steep"},
             {"step_s_per_m: 0.2", "step_s_per_m: 0.2\ntime_step_s: 6"},
             {"step_s_per_m: 0.2", "step_s_per_m: 0"},
             {"step_s_per_m: 0.2", "step_s_per_m: -0.2"},
             {"step_s_per_m: 0.2", ""},
             {"{ min: 2, max: 12 }", "{ min: 12, max: 2 }"},
             {"{ min: 2, max: 12 }", "{ min: -1, max: 12 }"},
             {"{ min: 2, max: 12 }", "{ min: 2 }"},
             {"[30, 60]", "[]"},
             {"[30, 60]", "[30, -60]"},
             {"cell_sizes_m: [30, 60]", "cell_sizes_m: [30, 60]\n  slope_deg: 20"},
             {"time_basis: calibrated-test", "time_basis: \"\""},
             {"time_basis: calibrated-test", ""},
             {"wind_coefficient: 0.04", "wind_coefficient: strong"},
             {"schema_version: 2", "schema_version: 3"}}) {
        EXPECT_EQ(config_code(replace(base, from, to)), ExitCode::kInvalidRequest) << from << " -> " << to;
    }
}

TEST(Request, SchemaTwoWithHorizonsParses) {
    const Request r = parse_request(schema_two_request().dump(), long_runs());
    EXPECT_EQ(r.schema_version, 2);
    EXPECT_EQ(r.max_steps, 7200);
    EXPECT_EQ(r.horizons_min, (std::vector<int>{60, 180}));
    json j = schema_two_request();
    j.erase("horizons_min");
    EXPECT_TRUE(parse_request(j.dump(), long_runs()).horizons_min.empty());
    EXPECT_TRUE(parse_request(valid_request().dump(), Limits{}).horizons_min.empty());
    EXPECT_EQ(parse_request(valid_request().dump(), Limits{}).schema_version, 1);
}

TEST(Request, HorizonShapeErrorsAreExitTwo) {
    for (const json& horizons : std::vector<json>{
             json::array(), json::array({10, 20, 30, 40, 50, 60, 70}), json::array({0}),
             json::array({60, 60}), json::array({180, 60}), json::array({1.5}), json("60"),
             json::array({-5}), json::array({json::array({60})}), json(nullptr)}) {
        json j = schema_two_request();
        j["horizons_min"] = horizons;
        EXPECT_EQ(request_code(j, long_runs()), ExitCode::kInvalidRequest) << horizons;
    }
    json v1 = valid_request();
    v1["horizons_min"] = json::array({60});
    EXPECT_EQ(request_code(v1, long_runs()), ExitCode::kInvalidRequest);
}

TEST(Request, StepLimitsBySchema) {
    json j = schema_two_request();
    j["max_steps"] = 50000;
    Limits huge;
    huge.max_steps = 1000000;
    EXPECT_EQ(request_code(j, huge), ExitCode::kSuccess);
    j["max_steps"] = 50001;
    EXPECT_EQ(request_code(j, huge), ExitCode::kInvalidRequest);
    // Above the schema maximum is invalid whatever the operator cap is.
    EXPECT_EQ(request_code(j), ExitCode::kInvalidRequest);
    EXPECT_EQ(request_code(j, long_runs()), ExitCode::kInvalidRequest);
    j["max_steps"] = 2000;
    EXPECT_EQ(request_code(j), ExitCode::kLimitExceeded);
    json v1 = valid_request();
    v1["max_steps"] = 1500;
    EXPECT_EQ(request_code(v1, long_runs()), ExitCode::kInvalidRequest);
    EXPECT_EQ(request_code(v1), ExitCode::kLimitExceeded);
    v1["max_steps"] = 1000;
    EXPECT_EQ(request_code(v1, long_runs()), ExitCode::kSuccess);
}

namespace {

// Request schema 2 with a wind series instead of a wind object (ADR-0029, item 14).
json series_request() {
    json j = schema_two_request();
    j.erase("wind");
    j["wind_series"] = json::parse(R"([
      { "from_min": 0, "speed_ms": 6.0, "toward_deg": 225.0 },
      { "from_min": 120, "speed_ms": 9.0, "toward_deg": 90.0 }
    ])");
    return j;
}

json series_entry(int from_min) { return {{"from_min", from_min}, {"speed_ms", 6.0}, {"toward_deg", 90.0}}; }

}  // namespace

TEST(Request, WindSeriesParses) {
    const Request r = parse_request(series_request().dump(), long_runs());
    ASSERT_EQ(r.wind_series.size(), 2u);
    EXPECT_EQ(r.wind_series[0].from_min, 0);
    EXPECT_DOUBLE_EQ(r.wind_series[0].speed_ms, 6.0);
    EXPECT_DOUBLE_EQ(r.wind_series[0].toward_deg, 225.0);
    EXPECT_EQ(r.wind_series[1].from_min, 120);
    EXPECT_DOUBLE_EQ(r.wind_series[1].speed_ms, 9.0);
    EXPECT_DOUBLE_EQ(r.wind_series[1].toward_deg, 90.0);
    EXPECT_TRUE(r.wind_series_steps.empty());  // the CLI fills them once the step is known
    EXPECT_EQ(r.echo, series_request());
    // A request with a wind object has no series.
    EXPECT_TRUE(parse_request(schema_two_request().dump(), long_runs()).wind_series.empty());
    // Boundary values of an entry, and the most entries the engine accepts.
    json j = series_request();
    j["wind_series"] = json::array();
    for (int k = 0; k < static_cast<int>(kMaxWindEntries); ++k) j["wind_series"].push_back(series_entry(60 * k));
    j["wind_series"][0]["speed_ms"] = 0;
    j["wind_series"][1]["speed_ms"] = 30;
    j["wind_series"][2]["toward_deg"] = 0;
    j["wind_series"][3]["toward_deg"] = 360;
    EXPECT_EQ(parse_request(j.dump(), long_runs()).wind_series.size(), kMaxWindEntries);
}

TEST(Request, WindSeriesShapeErrorsAreExitTwo) {
    json too_many = json::array();
    for (int k = 0; k <= static_cast<int>(kMaxWindEntries); ++k) too_many.push_back(series_entry(k));
    for (const json& series : std::vector<json>{
             json::array(), too_many, json::array({series_entry(1)}),
             json::array({series_entry(0), series_entry(0)}),
             json::array({series_entry(0), series_entry(60), series_entry(30)}),
             json::array({series_entry(-1), series_entry(0)}), json(nullptr), json("0"), json::object(),
             json::array({series_entry(0), 5}), json::array({json::array({0, 6.0, 90.0})})}) {
        json j = series_request();
        j["wind_series"] = series;
        EXPECT_EQ(request_code(j, long_runs()), ExitCode::kInvalidRequest) << series;
    }
    for (auto [path, value] : std::vector<std::pair<const char*, json>>{
             {"/wind_series/1/from_min", 120.0}, {"/wind_series/1/from_min", 1.5},
             {"/wind_series/1/from_min", "120"}, {"/wind_series/0/from_min", 0.0},
             {"/wind_series/1/speed_ms", -0.1}, {"/wind_series/1/speed_ms", 30.01},
             {"/wind_series/1/speed_ms", "9"}, {"/wind_series/1/toward_deg", -1},
             {"/wind_series/1/toward_deg", 360.5}, {"/wind_series/1/from_deg", 90}}) {
        json j = series_request();
        j[json::json_pointer(path)] = value;
        EXPECT_EQ(request_code(j, long_runs()), ExitCode::kInvalidRequest) << path << "=" << value;
    }
    for (const char* path : {"/wind_series/1/from_min", "/wind_series/1/speed_ms", "/wind_series/1/toward_deg"}) {
        json j = series_request();
        const json::json_pointer p(path);
        j[p.parent_pointer()].erase(p.back());
        EXPECT_EQ(request_code(j, long_runs()), ExitCode::kInvalidRequest) << path;
    }
}

TEST(Request, WindAndWindSeriesAreExclusive) {
    json both = series_request();
    both["wind"] = valid_request()["wind"];
    EXPECT_EQ(request_code(both, long_runs()), ExitCode::kInvalidRequest);
    json neither = series_request();
    neither.erase("wind_series");
    EXPECT_EQ(request_code(neither, long_runs()), ExitCode::kInvalidRequest);
    // Schema 1 does not know wind_series, with or without wind.
    json v1 = valid_request();
    v1["wind_series"] = json::array({series_entry(0)});
    EXPECT_EQ(request_code(v1), ExitCode::kInvalidRequest);
    v1.erase("wind");
    EXPECT_EQ(request_code(v1), ExitCode::kInvalidRequest);
}
