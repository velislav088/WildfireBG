// SPDX-License-Identifier: GPL-3.0-or-later
//
// Step rule (docs/model/spread-model.md). A test config with certain ignition (p = 1) turns
// the stochastic model into a deterministic one, so the step rule can be checked exactly.

#include <gtest/gtest.h>

#include <cstdlib>
#include <string>

#include "test_landscape.hpp"
#include "wildfire/config.hpp"
#include "wildfire/engine.hpp"

using namespace wildfire;

namespace {

// Class 1 always ignites (p = 1) and burns for `burn_steps`; class 0 never ignites.
ModelConfig certain_config(int burn_steps) {
    return parse_config(R"(
schema_version: 1
model_version: "test"
time_step_s: 60
neighborhood: moore8
max_ignition_probability: 1.0
wind_coefficient: 0.0
slope_coefficient: 0.0
fuel_moisture_fraction: 1.0
fuel_classes:
  0: { name: non_burnable, base_ignition: 0.0, burn_steps: 0 }
  1: { name: always, base_ignition: 1.0, burn_steps: )" +
                        std::to_string(burn_steps) + " }\n");
}

Landscape flat(int rows, int cols, std::vector<std::uint8_t> fuel = {}) {
    Landscape l;
    l.rows = rows;
    l.cols = cols;
    l.cell_size_m = 30.0;
    l.elevation.assign(static_cast<std::size_t>(rows * cols), 100.0);
    l.fuel = fuel.empty() ? std::vector<std::uint8_t>(static_cast<std::size_t>(rows * cols), 1) : fuel;
    return l;
}

Request request(int row, int col, int steps, int size = 1, std::uint64_t seed = 1) {
    Request r;
    r.ignition_row = row;
    r.ignition_col = col;
    r.max_steps = steps;
    r.ensemble_size = size;
    r.seed = seed;
    return r;
}

std::vector<std::uint8_t> burned(const ModelConfig& c, const Landscape& l, const Request& r) {
    std::vector<std::uint8_t> b(static_cast<std::size_t>(l.rows * l.cols), 0);
    simulate_member(c, l, r, 0, b);
    return b;
}

int count(const std::vector<std::uint8_t>& b) {
    int n = 0;
    for (auto v : b) n += v;
    return n;
}

}  // namespace

TEST(StepRule, NoChainingWithinOneStep) {
    // With p = 1 the fire front moves exactly one cell (Chebyshev distance) per step.
    const ModelConfig c = certain_config(100);
    const Landscape l = flat(21, 21);
    for (int t = 1; t <= 4; ++t) {
        const auto b = burned(c, l, request(10, 10, t));
        EXPECT_EQ(count(b), (2 * t + 1) * (2 * t + 1)) << "t=" << t;
        for (int r = 0; r < 21; ++r) {
            for (int col = 0; col < 21; ++col) {
                const bool inside = std::abs(r - 10) <= t && std::abs(col - 10) <= t;
                EXPECT_EQ(b[static_cast<std::size_t>(r * 21 + col)], inside ? 1 : 0);
            }
        }
    }
}

TEST(StepRule, CountdownRunsBeforeSpread) {
    // burn_steps = 1: at step 1 the ignition cell's countdown reaches 0 before spread is
    // attempted, so it burns out without spreading.
    EXPECT_EQ(count(burned(certain_config(1), flat(9, 9), request(4, 4, 10))), 1);
    // burn_steps = 2: the ignition cell spreads once (step 1). Its neighbours ignite at the end
    // of step 1, spread at step 2, and so on, so the fire keeps going.
    EXPECT_EQ(count(burned(certain_config(2), flat(9, 9), request(4, 4, 1))), 9);
}

TEST(StepRule, StopsAtMaxSteps) {
    EXPECT_EQ(count(burned(certain_config(100), flat(31, 31), request(15, 15, 3))), 49);
}

TEST(StepRule, NonBurnableTargetNeverIgnites) {
    // A full column of class 0 separates the grid. Even with p = 1 elsewhere, nothing crosses.
    const int n = 11;
    std::vector<std::uint8_t> fuel(static_cast<std::size_t>(n * n), 1);
    for (int r = 0; r < n; ++r) fuel[static_cast<std::size_t>(r * n + 5)] = 0;
    const Landscape l = flat(n, n, fuel);
    const auto b = burned(certain_config(100), l, request(5, 2, 50));
    for (int r = 0; r < n; ++r) {
        for (int col = 5; col < n; ++col) EXPECT_EQ(b[static_cast<std::size_t>(r * n + col)], 0);
        for (int col = 0; col < 5; ++col) EXPECT_EQ(b[static_cast<std::size_t>(r * n + col)], 1);
    }
}

TEST(Ensemble, IgnitionCellHasProbabilityOneAndRangeIsValid) {
    const ModelConfig c = parse_config(support::read_file(WILDFIRE_REPO_CONFIG_03));
    Landscape l = flat(32, 32);
    Request r = request(16, 16, 200, 50, 42);
    r.wind_speed_ms = 10.0;
    r.wind_toward_deg = 90.0;
    const EnsembleResult res = run_ensemble_cpu(c, l, r);
    EXPECT_EQ(res.members_completed, 50);
    const auto p = burn_probability(res, 50);
    EXPECT_EQ(p[16 * 32 + 16], 1.0f);
    for (float v : p) {
        EXPECT_GE(v, 0.0f);
        EXPECT_LE(v, 1.0f);
    }
}

TEST(Ensemble, WindPushesFireDownwind) {
    // Higher spread rate than the repository config so the fire travels far enough to measure.
    const ModelConfig c = parse_config(R"(
schema_version: 1
model_version: "test"
time_step_s: 60
neighborhood: moore8
max_ignition_probability: 0.95
wind_coefficient: 0.07
slope_coefficient: 1.5
fuel_moisture_fraction: 1.0
fuel_classes:
  1: { name: grass, base_ignition: 0.2, burn_steps: 3 }
)");
    const Landscape l = flat(41, 41);
    Request r = request(20, 20, 60, 200, 7);
    r.wind_speed_ms = 15.0;
    r.wind_toward_deg = 90.0;  // toward east
    const auto p = burn_probability(run_ensemble_cpu(c, l, r), 200);
    double east = 0.0, west = 0.0;
    for (int row = 0; row < 41; ++row) {
        for (int col = 0; col < 20; ++col) west += p[static_cast<std::size_t>(row * 41 + col)];
        for (int col = 21; col < 41; ++col) east += p[static_cast<std::size_t>(row * 41 + col)];
    }
    EXPECT_GT(east, 2.0 * west);
}

TEST(Ensemble, SlopePushesFireUphill) {
    const ModelConfig c = parse_config(R"(
schema_version: 1
model_version: "test"
time_step_s: 60
neighborhood: moore8
max_ignition_probability: 0.95
wind_coefficient: 0.07
slope_coefficient: 1.5
fuel_moisture_fraction: 1.0
fuel_classes:
  1: { name: grass, base_ignition: 0.2, burn_steps: 3 }
)");
    Landscape l = flat(41, 41);
    for (int row = 0; row < 41; ++row) {
        for (int col = 0; col < 41; ++col)
            l.elevation[static_cast<std::size_t>(row * 41 + col)] = 10.0 * (40 - row);
    }  // elevation rises toward the north (row 0)
    const auto p = burn_probability(run_ensemble_cpu(c, l, request(20, 20, 12, 200, 7)), 200);
    double north = 0.0, south = 0.0;
    for (int col = 0; col < 41; ++col) {
        for (int row = 0; row < 20; ++row) north += p[static_cast<std::size_t>(row * 41 + col)];
        for (int row = 21; row < 41; ++row) south += p[static_cast<std::size_t>(row * 41 + col)];
    }
    // Short run (12 steps): with longer runs the fire fills both halves and hides the bias.
    EXPECT_GT(north, 2.0 * south);
}

TEST(Ensemble, MembersAreIndependentOfEnsembleSize) {
    // Member k's stream depends only on (seed, k): the first 10 members of a 20-member run
    // burn the same cells as a 10-member run.
    const ModelConfig c = parse_config(support::read_file(WILDFIRE_REPO_CONFIG_03));
    const Landscape l = flat(24, 24);
    for (std::uint64_t k = 0; k < 10; ++k) {
        std::vector<std::uint8_t> a(24 * 24, 0), b(24 * 24, 0);
        simulate_member(c, l, request(12, 12, 100, 10, 99), k, a);
        simulate_member(c, l, request(12, 12, 100, 20, 99), k, b);
        EXPECT_EQ(a, b);
    }
}

TEST(Ensemble, VisitOrderDoesNotChangeTheResult) {
    // ADR-0013: each draw depends only on (seed, member, step, source cell, neighbour), so
    // visiting burning cells in reverse order burns exactly the same cells.
    const ModelConfig c = parse_config(support::read_file(WILDFIRE_REPO_CONFIG_03));
    const support::LandscapeSpec spec = support::synthetic_landscape(96, 96);
    Landscape l = flat(96, 96, spec.fuel);
    for (std::size_t i = 0; i < l.elevation.size(); ++i) l.elevation[i] = spec.elevation[i];
    l.fuel[48 * 96 + 48] = 1;
    Request r = request(48, 48, 300, 20, 2026);
    r.wind_speed_ms = 6.0;
    r.wind_toward_deg = 90.0;
    int total_burned = 0;
    for (std::uint64_t k = 0; k < 20; ++k) {
        std::vector<std::uint8_t> forward(96 * 96, 0), reverse(96 * 96, 0);
        simulate_member(c, l, r, k, forward, VisitOrder::kRowMajor);
        simulate_member(c, l, r, k, reverse, VisitOrder::kReverse);
        EXPECT_EQ(forward, reverse) << "member " << k;
        total_burned += count(forward);
    }
    EXPECT_GT(total_burned, 20 * 10);  // fires actually spread, so the test is meaningful
}

TEST(Arrival, EndOfStepCutoffAndDuplicateClaims) {
    // Every reachable cell has many potential parents, but contributes once per member.
    const auto res = run_ensemble_cpu(certain_config(100), flat(7, 7), request(3, 3, 2, 3));
    const auto mean = arrival_time_mean(res);
    for (int row = 0; row < 7; ++row) {
        for (int col = 0; col < 7; ++col) {
            const int distance = std::max(std::abs(row - 3), std::abs(col - 3));
            const auto i = static_cast<std::size_t>(row * 7 + col);
            EXPECT_EQ(res.burn_counts[i], distance <= 2 ? 3u : 0u);
            EXPECT_EQ(res.arrival_step_sums[i], distance <= 2 ? 3u * distance : 0u);
            EXPECT_EQ(mean[i], distance <= 2 ? static_cast<float>(distance) : -1.0f);
        }
    }
}

TEST(Arrival, BurnoutBeforeSpreadAndNonBurnableCells) {
    const auto res = run_ensemble_cpu(certain_config(1), flat(1, 3, {0, 1, 1}), request(0, 1, 10, 2));
    EXPECT_EQ(arrival_time_mean(res), (std::vector<float>{-1.0f, 0.0f, -1.0f}));
    EXPECT_EQ(res.arrival_step_sums, (std::vector<std::uint64_t>{0, 0, 0}));
}

TEST(Arrival, ConditionalMeanUsesBurnCountAndWideSum) {
    EnsembleResult res;
    res.burn_counts = {0, 3, 2, 1};
    res.arrival_step_sums = {0, 4, 9, 4294967297ULL};
    const auto mean = arrival_time_mean(res);
    EXPECT_EQ(mean, (std::vector<float>{-1.0f, static_cast<float>(4.0 / 3.0), 4.5f,
                                        static_cast<float>(4294967297.0)}));
}

TEST(Arrival, StochasticTwoCellConditionalMean) {
    auto config = certain_config(3);
    config.fuel_classes[1].base_ignition = 0.5;
    // Independent counter calculation for seed 1, four members, east neighbour:
    // member draws at steps 1/2: (.23858,.73466), (.87012,.95508),
    // (.80346,.20310), (.73309,.29412). Arrivals are 1, absent, 2, 2.
    const auto res = run_ensemble_cpu(config, flat(1, 2), request(0, 0, 2, 4));
    EXPECT_EQ(res.burn_counts, (std::vector<std::uint32_t>{4, 3}));
    EXPECT_EQ(res.arrival_step_sums, (std::vector<std::uint64_t>{0, 5}));
    EXPECT_EQ(arrival_time_mean(res), (std::vector<float>{0.0f, static_cast<float>(5.0 / 3.0)}));
}

namespace {

// The 0.3-provisional config (config/spread_model-0.3.yaml) written as schema 2: the same values,
// with its single wind and slope coefficients in every class.
const char* kProvisionalConfigAsSchemaTwo = R"(schema_version: 2
model_version: "test"
time_basis: test
step_s_per_m: 0.4
neighborhood: moore8
max_ignition_probability: 0.95
fuel_moisture_fraction: 0.30
calibrated_domain:
  wind_speed_ms: { min: 2, max: 12 }
  cell_sizes_m: [30]
fuel_classes:
  0: { name: non_burnable, base_ignition: 0.0, burn_steps: 0, wind_coefficient: 0.07, slope_coefficient: 1.5 }
  1: { name: grass, base_ignition: 0.45, burn_steps: 3, wind_coefficient: 0.07, slope_coefficient: 1.5 }
  2: { name: shrub, base_ignition: 0.30, burn_steps: 5, wind_coefficient: 0.07, slope_coefficient: 1.5 }
  3: { name: forest, base_ignition: 0.20, burn_steps: 8, wind_coefficient: 0.07, slope_coefficient: 1.5 }
  4: { name: cropland_low, base_ignition: 0.15, burn_steps: 2, wind_coefficient: 0.07, slope_coefficient: 1.5 }
)";

}  // namespace

TEST(Ensemble, SchemaTwoWithEqualCoefficientsMatchesSchemaOne) {
    // A wrong index into the per-class wind or slope table would change these counts.
    const ModelConfig one = parse_config(support::read_file(WILDFIRE_REPO_CONFIG_03));
    const ModelConfig two = parse_config(kProvisionalConfigAsSchemaTwo);
    const support::LandscapeSpec spec = support::synthetic_landscape(96, 96);
    Landscape l = flat(96, 96, spec.fuel);
    for (std::size_t i = 0; i < l.elevation.size(); ++i) l.elevation[i] = spec.elevation[i];
    l.fuel[48 * 96 + 48] = 1;
    Request r = request(48, 48, 300, 100, 2026);
    r.wind_speed_ms = 8.0;
    r.wind_toward_deg = 45.0;
    const EnsembleResult a = run_ensemble_cpu(one, l, r);
    const EnsembleResult b = run_ensemble_cpu(two, l, r);
    EXPECT_EQ(a.burn_counts, b.burn_counts);
    EXPECT_EQ(a.arrival_step_sums, b.arrival_step_sums);
    std::uint64_t burned = 0;
    for (std::uint32_t n : a.burn_counts) burned += n;
    EXPECT_GT(burned, 100u * 50u);  // the fires spread, so the comparison means something
}

TEST(Ensemble, WindCoefficientIsThatOfTheTargetClass) {
    // A 1 x 3 strip: west neighbour (class 2, coefficient 0), ignition (class 2), east neighbour
    // (class 1, coefficient 0.3). Wind 3 m/s toward the east, one step. The ignition probability
    // of each neighbour uses the coefficient of the neighbour's own class, like base_ignition.
    const ModelConfig c = parse_config(R"(schema_version: 2
model_version: "test"
time_basis: test
step_s_per_m: 0.2
neighborhood: moore8
max_ignition_probability: 0.95
fuel_moisture_fraction: 1.0
calibrated_domain:
  wind_speed_ms: { min: 2, max: 12 }
  cell_sizes_m: [30]
fuel_classes:
  1: { name: windy, base_ignition: 0.2, burn_steps: 3, wind_coefficient: 0.3, slope_coefficient: 0.0 }
  2: { name: sheltered, base_ignition: 0.2, burn_steps: 3, wind_coefficient: 0.0, slope_coefficient: 0.0 }
)");
    const Landscape l = flat(1, 3, {2, 2, 1});
    Request r = request(0, 1, 1, 4000, 11);
    r.wind_speed_ms = 3.0;
    r.wind_toward_deg = 90.0;
    const auto p = burn_probability(run_ensemble_cpu(c, l, r), 4000);
    EXPECT_NEAR(p[0], 0.2, 0.03);                    // upwind, sheltered: exp(0) = 1
    EXPECT_NEAR(p[2], 0.2 * std::exp(0.9), 0.03);    // downwind, windy: exp(0.3 * 3 * 1)
}

TEST(Ensemble, SlopeCoefficientIsThatOfTheTargetClass) {
    // A 1 x 3 strip: the ignition (class 2, coefficient 0) lies 15 m below both neighbours, so the
    // slope to each is tan = 15 / 30 = 0.5. West neighbour: class 2, coefficient 0. East neighbour:
    // class 1, coefficient 2. No wind, one step. Each neighbour's ignition probability uses the
    // coefficient of the neighbour's own class (ADR-0029, amendment 2), not that of the burning cell.
    const ModelConfig c = parse_config(R"(schema_version: 2
model_version: "test"
time_basis: test
step_s_per_m: 0.2
neighborhood: moore8
max_ignition_probability: 0.95
fuel_moisture_fraction: 1.0
calibrated_domain:
  wind_speed_ms: { min: 2, max: 12 }
  cell_sizes_m: [30]
fuel_classes:
  1: { name: steep, base_ignition: 0.2, burn_steps: 3, wind_coefficient: 0.0, slope_coefficient: 2.0 }
  2: { name: level, base_ignition: 0.2, burn_steps: 3, wind_coefficient: 0.0, slope_coefficient: 0.0 }
)");
    Landscape l = flat(1, 3, {2, 2, 1});
    l.elevation = {115.0, 100.0, 115.0};
    const auto p = burn_probability(run_ensemble_cpu(c, l, request(0, 1, 1, 4000, 13)), 4000);
    EXPECT_NEAR(p[0], 0.2, 0.03);                    // uphill, level class: exp(0 * 0.5) = 1
    EXPECT_NEAR(p[2], 0.2 * std::exp(1.0), 0.03);    // uphill, steep class: exp(2 * 0.5)
}

TEST(Horizon, StepLimit) {
    EXPECT_EQ(horizon_step_limit(60, 6.0), 600);
    EXPECT_EQ(horizon_step_limit(60, 7.0), 514);
    EXPECT_EQ(horizon_step_limit(1, 61.0), 0);
    EXPECT_EQ(horizon_step_limit(1, 60.0), 1);
    // 0.2 * 30.000000000000004 is a hair above 6 s: the limit is the largest t with t * dt <= 3600.
    const double dt = 0.2 * 30.000000000000004;
    const int limit = horizon_step_limit(60, dt);
    EXPECT_LE(static_cast<double>(limit) * dt, 3600.0);
    EXPECT_GT(static_cast<double>(limit + 1) * dt, 3600.0);
}

TEST(Horizon, CertainSpreadCountsByStep) {
    // Certain ignition on a 1 x 9 strip from the middle: by step t the fire covers +-t cells.
    const ModelConfig c = certain_config(100);
    const Landscape l = flat(1, 9);
    Request r = request(0, 4, 6, 3);
    r.horizon_steps = {0, 1, 2};
    const EnsembleResult res = run_ensemble_cpu(c, l, r);
    ASSERT_EQ(res.horizon_counts.size(), 3u);
    const std::vector<std::uint32_t> at0 = {0, 0, 0, 0, 3, 0, 0, 0, 0};
    const std::vector<std::uint32_t> at1 = {0, 0, 0, 3, 3, 3, 0, 0, 0};
    const std::vector<std::uint32_t> at2 = {0, 0, 3, 3, 3, 3, 3, 0, 0};
    EXPECT_EQ(res.horizon_counts[0], at0);
    EXPECT_EQ(res.horizon_counts[1], at1);
    EXPECT_EQ(res.horizon_counts[2], at2);
}

TEST(Horizon, RunLengthEqualsBurnProbability) {
    // A horizon that covers every step counts every cell that burned, the ignition cell included.
    const ModelConfig c = parse_config(support::read_file(WILDFIRE_REPO_CONFIG_03));
    const support::LandscapeSpec spec = support::synthetic_landscape(64, 64);
    Landscape l = flat(64, 64, spec.fuel);
    for (std::size_t i = 0; i < l.elevation.size(); ++i) l.elevation[i] = spec.elevation[i];
    l.fuel[32 * 64 + 32] = 1;
    Request r = request(32, 32, 200, 50, 5);
    r.wind_speed_ms = 6.0;
    r.horizon_steps = {50, 200};
    const EnsembleResult res = run_ensemble_cpu(c, l, r);
    EXPECT_EQ(res.horizon_counts[1], res.burn_counts);
    EXPECT_EQ(member_fraction(res.horizon_counts[1], 50), burn_probability(res, 50));
    bool fewer = false;
    for (std::size_t i = 0; i < res.burn_counts.size(); ++i) {
        EXPECT_LE(res.horizon_counts[0][i], res.horizon_counts[1][i]);
        fewer = fewer || res.horizon_counts[0][i] < res.horizon_counts[1][i];
    }
    EXPECT_TRUE(fewer);  // step 50 is before the end, so some cells burn later
}

TEST(Horizon, NoHorizonsNoCounts) {
    const EnsembleResult res = run_ensemble_cpu(certain_config(3), flat(3, 3), request(1, 1, 5));
    EXPECT_TRUE(res.horizon_counts.empty());
}


// ---- Wind series (ADR-0029, items 14 and 15) -------------------------------------------------

TEST(WindSeries, FirstStepOfAnEntry) {
    // At step t the entry applies when from_min * 60 <= (t - 1) * time_step_s.
    EXPECT_EQ(wind_entry_first_step(0, 6.0), 1);
    EXPECT_EQ(wind_entry_first_step(0, 1e9), 1);
    EXPECT_EQ(wind_entry_first_step(1, 6.0), 11);    // starts on a step boundary: (11 - 1) * 6 = 60
    EXPECT_EQ(wind_entry_first_step(3, 45.0), 5);    // on a boundary: 4 * 45 = 180
    EXPECT_EQ(wind_entry_first_step(2, 45.0), 4);    // inside step 3 (90 s to 135 s): from step 4
    EXPECT_EQ(wind_entry_first_step(1, 7.0), 10);    // 8 * 7 = 56 < 60 <= 9 * 7 = 63
    EXPECT_EQ(wind_entry_first_step(1, 150.0), 2);   // two entries can start in the same step
    EXPECT_EQ(wind_entry_first_step(2, 150.0), 2);
    EXPECT_EQ(wind_entry_first_step(120, 6.0), 1201);
    // 0.2 * 30.000000000000004 is a hair above 6 s: the first step is the smallest with the
    // inequality true in double, whatever the rounding of the quotient.
    const double dt = 0.2 * 30.000000000000004;
    const int first = wind_entry_first_step(60, dt);
    EXPECT_GE(static_cast<double>(first - 1) * dt, 3600.0);
    EXPECT_LT(static_cast<double>(first - 2) * dt, 3600.0);
}

namespace {

// Spread only straight downwind, with certainty: base 1e-200 times exp(20 * 30) caps at p = 1
// downwind, while across and upwind p is 1e-200 or 0. Cells burn for the whole run.
ModelConfig downwind_only_config(double time_step_s) {
    return parse_config(R"(
schema_version: 1
model_version: "test"
time_step_s: )" + std::to_string(time_step_s) + R"(
neighborhood: moore8
max_ignition_probability: 1.0
wind_coefficient: 20.0
slope_coefficient: 0.0
fuel_moisture_fraction: 1.0
fuel_classes:
  1: { name: downwind_only, base_ignition: 1e-200, burn_steps: 1000 }
)");
}

WindEntry entry(int from_min, double speed_ms, double toward_deg) {
    WindEntry e;
    e.from_min = from_min;
    e.speed_ms = speed_ms;
    e.toward_deg = toward_deg;
    return e;
}

void set_series(Request& r, std::vector<WindEntry> series, double time_step_s) {
    r.wind_series = std::move(series);
    r.wind_series_steps.clear();
    for (const WindEntry& e : r.wind_series) {
        r.wind_series_steps.push_back(wind_entry_first_step(e.from_min, time_step_s));
    }
}

// Arrival step per cell of a one-member run on a 1 x 21 strip lit at column 10; -1 if unburned.
std::vector<long long> strip_arrivals(const ModelConfig& c, const Request& r) {
    const EnsembleResult res = run_ensemble_cpu(c, flat(1, 21), r);
    std::vector<long long> arrival(21, -1);
    for (std::size_t i = 0; i < 21; ++i) {
        if (res.burn_counts[i] != 0) arrival[i] = static_cast<long long>(res.arrival_step_sums[i]);
    }
    return arrival;
}

// Expected arrivals when the wind blows east until step `switch_step` and west from it.
std::vector<long long> east_then_west(int switch_step, int max_steps) {
    std::vector<long long> arrival(21, -1);
    arrival[10] = 0;
    for (int k = 1; k < switch_step && 10 + k < 21; ++k) arrival[static_cast<std::size_t>(10 + k)] = k;
    for (int k = 1; switch_step + k - 1 <= max_steps && 10 - k >= 0; ++k) {
        arrival[static_cast<std::size_t>(10 - k)] = switch_step + k - 1;
    }
    return arrival;
}

}  // namespace

TEST(ExhaustedCells, LeaveTheListOnceNoNeighbourCanIgnite) {
    // Every cell ignites at once and would burn for 900 steps, but after about 5 steps nothing is
    // left to ignite. A cell with no unburned burnable neighbour can never ignite anything again,
    // so the run ends early, and every cell still counts as burned.
    const ModelConfig c = certain_config(900);
    const Landscape l = flat(9, 9);
    const EnsembleResult result = run_ensemble_cpu(c, l, request(4, 4, 1000, 3));
    EXPECT_LT(result.steps_run, 20);
    EXPECT_EQ(result.burn_counts, std::vector<std::uint32_t>(81, 3u));
}

TEST(WindSeries, ChangesDirectionAtTheEntryBoundary) {
    const ModelConfig c = downwind_only_config(45.0);
    Request r = request(0, 10, 9);
    // From minute 3 = 180 s = 4 steps of 45 s: an entry that starts on a step boundary. Steps 1 to 4
    // blow east, step 5 is the first that blows west.
    set_series(r, {entry(0, 30.0, 90.0), entry(3, 30.0, 270.0)}, 45.0);
    EXPECT_EQ(strip_arrivals(c, r), east_then_west(5, 9));
    // From minute 2 = 120 s, inside step 3 (90 s to 135 s). Step 3 still blows east; step 4 is the
    // first that blows west.
    set_series(r, {entry(0, 30.0, 90.0), entry(2, 30.0, 270.0)}, 45.0);
    EXPECT_EQ(strip_arrivals(c, r), east_then_west(4, 9));
}

TEST(WindSeries, LastEntryWinsWhenTwoStartInTheSameStep) {
    // 150 s steps: the entries from minutes 1 and 2 both start at step 2. The later one (west)
    // applies; the earlier one (north) would light nothing on a strip and delay the west front.
    const ModelConfig c = downwind_only_config(150.0);
    Request r = request(0, 10, 4);
    set_series(r, {entry(0, 30.0, 90.0), entry(1, 30.0, 0.0), entry(2, 30.0, 270.0)}, 150.0);
    EXPECT_EQ(strip_arrivals(c, r), east_then_west(2, 4));
}

namespace {

Landscape hilly(int size) {
    const support::LandscapeSpec spec = support::synthetic_landscape(size, size);
    Landscape l = flat(size, size, spec.fuel);
    for (std::size_t i = 0; i < l.elevation.size(); ++i) l.elevation[i] = spec.elevation[i];
    const auto mid = static_cast<std::size_t>(size / 2);
    l.fuel[mid * static_cast<std::size_t>(size) + mid] = 1;
    return l;
}

}  // namespace

TEST(WindSeries, OneEntryMatchesWind) {
    const ModelConfig c = parse_config(support::read_file(WILDFIRE_REPO_CONFIG_03));
    const Landscape l = hilly(64);
    Request wind = request(32, 32, 200, 50, 5);
    wind.wind_speed_ms = 6.0;
    wind.wind_toward_deg = 45.0;
    wind.horizon_steps = {50, 200};
    Request series = request(32, 32, 200, 50, 5);
    series.horizon_steps = {50, 200};
    set_series(series, {entry(0, 6.0, 45.0)}, 12.0);
    const EnsembleResult a = run_ensemble_cpu(c, l, wind);
    const EnsembleResult b = run_ensemble_cpu(c, l, series);
    EXPECT_EQ(a.burn_counts, b.burn_counts);
    EXPECT_EQ(a.arrival_step_sums, b.arrival_step_sums);
    EXPECT_EQ(a.horizon_counts, b.horizon_counts);
}

TEST(WindSeries, TwoEntriesDifferFromEitherWind) {
    // East for the first 10 minutes (50 steps of 12 s), then west: a result of its own.
    const ModelConfig c = parse_config(support::read_file(WILDFIRE_REPO_CONFIG_03));
    const Landscape l = hilly(64);
    Request series = request(32, 32, 200, 50, 5);
    set_series(series, {entry(0, 8.0, 90.0), entry(10, 8.0, 270.0)}, 12.0);
    ASSERT_EQ(series.wind_series_steps, (std::vector<int>{1, 51}));
    const EnsembleResult s = run_ensemble_cpu(c, l, series);
    for (const double toward : {90.0, 270.0}) {
        Request wind = request(32, 32, 200, 50, 5);
        wind.wind_speed_ms = 8.0;
        wind.wind_toward_deg = toward;
        EXPECT_NE(run_ensemble_cpu(c, l, wind).burn_counts, s.burn_counts) << toward;
    }
}
