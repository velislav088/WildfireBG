// SPDX-License-Identifier: GPL-3.0-or-later
//
// Spread model: the single place where the model's formulae live (docs/model/spread-model.md).
// The CPU reference engine uses this header now; the CUDA engine (T-005) will call the same
// functions, so every function here is free of allocation, I/O and global state.
//
// Floating point: the model uses double. The CPU path is bit-reproducible for the same
// compiler, flags and platform. It is not guaranteed to be bit-identical across compilers.

#pragma once

#include <cmath>
#include <cstdint>

#if defined(__CUDACC__)
#define WILDFIRE_HD __host__ __device__
#else
#define WILDFIRE_HD
#endif

namespace wildfire {

// ---- Random numbers ------------------------------------------------------------------------
//
// Generator: splitmix64 (Steele, Lea and Flood 2014; constants as in Vigna's reference code).
// It has 64 bits of state, which keeps one stream per ensemble member cheap on the GPU.
//
//   next():   state += 0x9E3779B97F4A7C15;  return mix64(state)
//   mix64(z): z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9
//             z = (z ^ (z >> 27)) * 0x94D049BB133111EB
//             return z ^ (z >> 31)
//
// Seed derivation for ensemble member k (0-based) from the request seed S:
//
//   derive_seed(S, k) = mix64(S + (k + 1) * 0x9E3779B97F4A7C15)   (arithmetic mod 2^64)
//
// That is the (k + 1)-th output of a splitmix64 generator started at state S. Member k then
// runs its own splitmix64 stream whose initial state is derive_seed(S, k).
//
// Uniform draw on [0, 1): the top 53 bits of next(), times 2^-53. This is exact in double and
// does not depend on the standard library (std::uniform_real_distribution is not portable).

constexpr std::uint64_t kSplitMixGamma = 0x9E3779B97F4A7C15ULL;

WILDFIRE_HD constexpr std::uint64_t mix64(std::uint64_t z) {
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    return z ^ (z >> 31);
}

WILDFIRE_HD constexpr std::uint64_t derive_seed(std::uint64_t seed, std::uint64_t member) {
    return mix64(seed + (member + 1) * kSplitMixGamma);
}

struct SplitMix64 {
    std::uint64_t state;

    WILDFIRE_HD std::uint64_t next() {
        state += kSplitMixGamma;
        return mix64(state);
    }

    // Uniform double on [0, 1).
    WILDFIRE_HD double uniform() {
        return static_cast<double>(next() >> 11) * (1.0 / 9007199254740992.0);  // 2^-53
    }
};

// ---- Neighbourhood ---------------------------------------------------------------------------
//
// Moore 8-neighbourhood in the fixed order required by the model: N, NE, E, SE, S, SW, W, NW.
// Rows grow southward and columns grow eastward (north-up raster, row-major storage).

constexpr int kNeighbourCount = 8;
constexpr int kNeighbourDr[kNeighbourCount] = {-1, -1, 0, 1, 1, 1, 0, -1};
constexpr int kNeighbourDc[kNeighbourCount] = {0, 1, 1, 1, 0, -1, -1, -1};

WILDFIRE_HD inline bool neighbour_is_diagonal(int n) { return (n & 1) == 1; }

// ---- Factors ---------------------------------------------------------------------------------

// tan(60 degrees). Slopes steeper than 60 degrees are treated as 60 degrees.
constexpr double kMaxSlopeTan = 1.7320508075688772;

// cos(theta) between the wind "toward" direction and the step from cell i to neighbour n.
// toward_deg is clockwise from north. East component = sin(phi), north component = cos(phi).
// The step (dr, dc) points east by dc and north by -dr.
WILDFIRE_HD inline double wind_cos_theta(double toward_deg, int n) {
    const double phi = toward_deg * (3.14159265358979323846 / 180.0);
    const double east = static_cast<double>(kNeighbourDc[n]);
    const double north = static_cast<double>(-kNeighbourDr[n]);
    const double length = neighbour_is_diagonal(n) ? 1.4142135623730951 : 1.0;
    return (east * std::sin(phi) + north * std::cos(phi)) / length;
}

// W(theta) = exp(wind_coefficient * V * cos(theta)). V = 0 gives exactly 1.
WILDFIRE_HD inline double wind_factor(double wind_coefficient, double speed_ms, double cos_theta) {
    return std::exp(wind_coefficient * speed_ms * cos_theta);
}

// tan(s_ij) = (elevation_j - elevation_i) / distance_ij, bounded to [-tan 60, +tan 60].
// The spec writes s = atan(rise / run) and then uses tan(s); tan(atan(x)) = x, so the engine
// uses the ratio directly. That avoids two transcendental calls that could differ between the
// CPU and the GPU.
WILDFIRE_HD inline double slope_tan(double elevation_from, double elevation_to, double distance_m) {
    double t = (elevation_to - elevation_from) / distance_m;
    if (t > kMaxSlopeTan) t = kMaxSlopeTan;
    if (t < -kMaxSlopeTan) t = -kMaxSlopeTan;
    return t;
}

// S(s) = exp(slope_coefficient * tan(s)). Greater than 1 uphill when the coefficient is positive.
WILDFIRE_HD inline double slope_factor(double slope_coefficient, double tan_s) {
    return std::exp(slope_coefficient * tan_s);
}

// p_ij = clamp(base * f_moisture * W * S, 0, max_ignition_probability).
// Multiplication order is fixed (left to right) so the CPU result is reproducible.
WILDFIRE_HD inline double ignition_probability(double base_ignition, double moisture_fraction,
                                               double wind, double slope,
                                               double max_ignition_probability) {
    double p = base_ignition * moisture_fraction * wind * slope;
    if (p < 0.0) p = 0.0;
    if (p > max_ignition_probability) p = max_ignition_probability;
    return p;
}

}  // namespace wildfire
