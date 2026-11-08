// SPDX-License-Identifier: GPL-3.0-or-later
//
// Model header: seed derivation, RNG, wind and slope factors, clamp.

#include <gtest/gtest.h>

#include <algorithm>
#include <cmath>
#include <vector>

#include "wildfire/model.hpp"

using namespace wildfire;

namespace {
constexpr int kN = 0, kE = 2, kS = 4, kW = 6, kNE = 1;
}

TEST(DeriveSeed, MatchesFixedValues) {
    // Expected values computed independently (Python) from the formula in model.hpp.
    // derive_seed(0, 0) is also the first output of the published splitmix64 reference.
    EXPECT_EQ(derive_seed(0, 0), 0xE220A8397B1DCDAFULL);
    EXPECT_EQ(derive_seed(42, 0), 0xBDD732262FEB6E95ULL);
    EXPECT_EQ(derive_seed(42, 1), 0x28EFE333B266F103ULL);
    EXPECT_EQ(derive_seed(42, 499), 0x61A82A6034397B25ULL);
    EXPECT_EQ(derive_seed(0xFFFFFFFFFFFFFFFFULL, 0), 0xE4D971771B652C20ULL);
    EXPECT_EQ(derive_seed(123456789, 1999), 0x2B97554E9E7EBD01ULL);
}

TEST(SplitMix64, UniformStreamMatchesFixedValues) {
    SplitMix64 rng{derive_seed(42, 0)};
    EXPECT_DOUBLE_EQ(rng.uniform(), 0.34329192209867343);
    EXPECT_DOUBLE_EQ(rng.uniform(), 0.9557467261317436);
    EXPECT_DOUBLE_EQ(rng.uniform(), 0.48634953628166855);
}

TEST(SplitMix64, UniformIsInHalfOpenUnitInterval) {
    SplitMix64 rng{7};
    for (int i = 0; i < 100000; ++i) {
        const double u = rng.uniform();
        ASSERT_GE(u, 0.0);
        ASSERT_LT(u, 1.0);
    }
}

TEST(WindFactor, DownwindCrosswindUpwind) {
    const double c = 0.07, v = 6.0;
    // Wind blows toward east (90 degrees).
    // 0 degrees between wind and step (east neighbour): exp(c V).
    EXPECT_NEAR(wind_factor(c, v, wind_cos_theta(90.0, kE)), std::exp(c * v), 1e-12);
    // 90 degrees (north and south neighbours): factor 1.
    EXPECT_NEAR(wind_factor(c, v, wind_cos_theta(90.0, kN)), 1.0, 1e-12);
    EXPECT_NEAR(wind_factor(c, v, wind_cos_theta(90.0, kS)), 1.0, 1e-12);
    // 180 degrees (west neighbour): exp(-c V).
    EXPECT_NEAR(wind_factor(c, v, wind_cos_theta(90.0, kW)), std::exp(-c * v), 1e-12);
    // Diagonal at 45 degrees: cos = sqrt(2)/2.
    EXPECT_NEAR(wind_cos_theta(90.0, kNE), std::sqrt(0.5), 1e-12);
    // Wind toward north: the north neighbour is downwind.
    EXPECT_NEAR(wind_cos_theta(0.0, kN), 1.0, 1e-12);
    EXPECT_NEAR(wind_cos_theta(360.0, kN), 1.0, 1e-12);
}

TEST(WindFactor, CalmAirIsExactlyOne) {
    for (int n = 0; n < kNeighbourCount; ++n) {
        EXPECT_EQ(wind_factor(0.07, 0.0, wind_cos_theta(225.0, n)), 1.0);
    }
}

TEST(SlopeFactor, SignAndBound) {
    const double c = 1.5;
    EXPECT_GT(slope_factor(c, slope_tan(100.0, 110.0, 30.0)), 1.0);  // uphill
    EXPECT_LT(slope_factor(c, slope_tan(110.0, 100.0, 30.0)), 1.0);  // downhill
    EXPECT_EQ(slope_factor(c, slope_tan(100.0, 100.0, 30.0)), 1.0);  // flat
    // Steeper than 60 degrees is treated as 60 degrees, both ways.
    EXPECT_DOUBLE_EQ(slope_tan(0.0, 1000.0, 30.0), kMaxSlopeTan);
    EXPECT_DOUBLE_EQ(slope_tan(1000.0, 0.0, 30.0), -kMaxSlopeTan);
    EXPECT_NEAR(kMaxSlopeTan, std::tan(60.0 * 3.14159265358979323846 / 180.0), 1e-15);
}

TEST(IgnitionProbability, ClampAtMaximum) {
    EXPECT_DOUBLE_EQ(ignition_probability(0.9, 1.0, 3.0, 2.0, 0.95), 0.95);
    EXPECT_DOUBLE_EQ(ignition_probability(0.45, 0.1, 1.0, 1.0, 0.95), 0.45 * 0.1);
}

TEST(IgnitionProbability, NonBurnableTargetIsZero) {
    EXPECT_EQ(ignition_probability(0.0, 1.0, 100.0, 100.0, 0.95), 0.0);
}

// ---- ADR-0013 counter-based draws ----------------------------------------------------------

TEST(CounterDraw, MatchesFixedValues) {
    // Expected values computed independently (Python) from the formula in model.hpp.
    const std::uint64_t ms = derive_seed(42, 0);
    EXPECT_DOUBLE_EQ(counter_uniform(ms, 0), 0.270221545570006);
    EXPECT_DOUBLE_EQ(counter_uniform(ms, 1), 0.28796363071163467);
    EXPECT_DOUBLE_EQ(counter_uniform(ms, 8), 0.1533159594466348);
    EXPECT_DOUBLE_EQ(counter_uniform(ms, 123456789), 0.8951718411867239);
    EXPECT_DOUBLE_EQ(counter_uniform(derive_seed(42, 1), 0), 0.31200722552487536);
    EXPECT_DOUBLE_EQ(counter_uniform(derive_seed(0, 0), 0), 0.2818803453819423);
    // counter = (step * cell_count + source) * 8 + neighbour
    EXPECT_EQ(draw_counter(1, 4096, 32 * 64 + 32, 3), 49411u);
    EXPECT_DOUBLE_EQ(counter_uniform(ms, draw_counter(1, 4096, 32 * 64 + 32, 3)), 0.24947295380954515);
    EXPECT_EQ(draw_counter(400, 512 * 512, 256 * 512 + 256, 7), 839911431u);
    EXPECT_DOUBLE_EQ(counter_uniform(ms, 839911431u), 0.9614147245730201);
}

TEST(CounterDraw, DistinctTestsGetDistinctCounters) {
    // Every (step, source cell, neighbour) maps to a different counter.
    const std::uint64_t cells = 3 * 4;
    std::vector<std::uint64_t> seen;
    for (std::uint64_t t = 1; t <= 3; ++t)
        for (std::uint64_t src = 0; src < cells; ++src)
            for (int n = 0; n < kNeighbourCount; ++n) seen.push_back(draw_counter(t, cells, src, n));
    std::sort(seen.begin(), seen.end());
    EXPECT_EQ(std::adjacent_find(seen.begin(), seen.end()), seen.end());
}

namespace {

// Pearson correlation of x[i] and y[i].
double correlation(const std::vector<double>& x, const std::vector<double>& y) {
    const double n = static_cast<double>(x.size());
    double sx = 0, sy = 0, sxx = 0, syy = 0, sxy = 0;
    for (std::size_t i = 0; i < x.size(); ++i) {
        sx += x[i];
        sy += y[i];
        sxx += x[i] * x[i];
        syy += y[i] * y[i];
        sxy += x[i] * y[i];
    }
    const double cov = sxy / n - (sx / n) * (sy / n);
    return cov / std::sqrt((sxx / n - (sx / n) * (sx / n)) * (syy / n - (sy / n) * (sy / n)));
}

constexpr std::size_t kSamples = 1000000;
// For 1e6 independent pairs the correlation has standard deviation 1e-3; 0.005 is five sigma.
constexpr double kMaxCorrelation = 0.005;

}  // namespace

TEST(CounterDraw, UniformityChiSquare) {
    // 100 equal bins, 1e6 draws over consecutive counters. Chi-square with 99 degrees of
    // freedom: the 0.1 % critical value is 148.2. Deterministic, so not flaky.
    const std::uint64_t ms = derive_seed(2026, 3);
    std::vector<double> bins(100, 0.0);
    double sum = 0.0;
    for (std::uint64_t c = 0; c < kSamples; ++c) {
        const double u = counter_uniform(ms, c);
        ASSERT_GE(u, 0.0);
        ASSERT_LT(u, 1.0);
        bins[static_cast<std::size_t>(u * 100.0)] += 1.0;
        sum += u;
    }
    const double expected = static_cast<double>(kSamples) / 100.0;
    double chi2 = 0.0;
    for (double b : bins) chi2 += (b - expected) * (b - expected) / expected;
    EXPECT_LT(chi2, 148.2);
    EXPECT_NEAR(sum / static_cast<double>(kSamples), 0.5, 0.002);
}

TEST(CounterDraw, NoCorrelationBetweenAdjacentCounters) {
    const std::uint64_t ms = derive_seed(7, 0);
    std::vector<double> a(kSamples), b(kSamples), step_a(kSamples), step_b(kSamples), m0(kSamples), m1(kSamples);
    const std::uint64_t cells = 512 * 512;
    const std::uint64_t ms1 = derive_seed(7, 1);
    for (std::size_t i = 0; i < kSamples; ++i) {
        const std::uint64_t c = i;
        a[i] = counter_uniform(ms, c);
        b[i] = counter_uniform(ms, c + 1);                 // next neighbour / next counter
        step_a[i] = counter_uniform(ms, draw_counter(1, cells, i, 0));
        step_b[i] = counter_uniform(ms, draw_counter(2, cells, i, 0));  // same test, next step
        m0[i] = a[i];
        m1[i] = counter_uniform(ms1, c);                   // same counter, next member
    }
    EXPECT_LT(std::fabs(correlation(a, b)), kMaxCorrelation);
    EXPECT_LT(std::fabs(correlation(step_a, step_b)), kMaxCorrelation);
    EXPECT_LT(std::fabs(correlation(m0, m1)), kMaxCorrelation);
}

TEST(Neighbourhood, OffsetsFollowTheSpecOrder) {
    // N, NE, E, SE, S, SW, W, NW
    const int dr[8] = {-1, -1, 0, 1, 1, 1, 0, -1};
    const int dc[8] = {0, 1, 1, 1, 0, -1, -1, -1};
    for (int n = 0; n < kNeighbourCount; ++n) {
        EXPECT_EQ(neighbour_dr(n), dr[n]) << n;
        EXPECT_EQ(neighbour_dc(n), dc[n]) << n;
        EXPECT_EQ(neighbour_is_diagonal(n), dr[n] != 0 && dc[n] != 0) << n;
    }
}
