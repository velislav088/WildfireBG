// SPDX-License-Identifier: GPL-3.0-or-later
//
// Model header: seed derivation, RNG, wind and slope factors, clamp.

#include <gtest/gtest.h>

#include <cmath>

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
