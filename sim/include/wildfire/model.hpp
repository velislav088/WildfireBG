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

// ---- Random numbers (ADR-0013: counter-based draws) ------------------------------------------
//
// mix64 is the splitmix64 finaliser (Steele, Lea and Flood 2014; constants as in Vigna's
// reference code):
//
//   mix64(z): z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9
//             z = (z ^ (z >> 27)) * 0x94D049BB133111EB
//             return z ^ (z >> 31)
//
// Seed derivation for ensemble member k (0-based) from the request seed S:
//
//   derive_seed(S, k) = mix64(S + (k + 1) * 0x9E3779B97F4A7C15)   (arithmetic mod 2^64)
//
// The draw for one neighbour test is a pure function of (S, k, step, source cell, neighbour).
// It does not depend on any earlier draw, so the visit order of burning cells does not matter
// and the CPU and CUDA engines draw identical numbers:
//
//   counter = (step * cell_count + source_cell_index) * 8 + neighbour_index
//   u       = uniform53( mix64( derive_seed(S, k) XOR mix64(counter + 1) ) )
//
// step is 1-based (the spec's t), source_cell_index = row * cols + col, neighbour_index is the
// position in the order N, NE, E, SE, S, SW, W, NW (0 to 7). uniform53(x) takes the top 53 bits
// of x times 2^-53: exact in double and independent of the standard library.

constexpr std::uint64_t kSplitMixGamma = 0x9E3779B97F4A7C15ULL;

WILDFIRE_HD constexpr std::uint64_t mix64(std::uint64_t z) {
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    return z ^ (z >> 31);
}

WILDFIRE_HD constexpr std::uint64_t derive_seed(std::uint64_t seed, std::uint64_t member) {
    return mix64(seed + (member + 1) * kSplitMixGamma);
}

WILDFIRE_HD constexpr double uniform53(std::uint64_t bits) {
    return static_cast<double>(bits >> 11) * (1.0 / 9007199254740992.0);  // 2^-53
}

WILDFIRE_HD constexpr std::uint64_t draw_counter(std::uint64_t step, std::uint64_t cell_count,
                                                 std::uint64_t source_cell, int neighbour) {
    return (step * cell_count + source_cell) * 8u + static_cast<std::uint64_t>(neighbour);
}

// u on [0, 1) for one neighbour test. member_seed = derive_seed(S, k).
WILDFIRE_HD constexpr double counter_uniform(std::uint64_t member_seed, std::uint64_t counter) {
    return uniform53(mix64(member_seed ^ mix64(counter + 1)));
}

// Sequential splitmix64 stream. The engine no longer uses it for spread draws (ADR-0013). It is
// kept because scripts/data/make_synthetic_landscape.py documents its parameters with it.
struct SplitMix64 {
    std::uint64_t state;

    WILDFIRE_HD std::uint64_t next() {
        state += kSplitMixGamma;
        return mix64(state);
    }

    // Uniform double on [0, 1).
    WILDFIRE_HD double uniform() { return uniform53(next()); }
};

// ---- Neighbourhood ---------------------------------------------------------------------------
//
// Moore 8-neighbourhood in the fixed order required by the model: N, NE, E, SE, S, SW, W, NW.
// Rows grow southward and columns grow eastward (north-up raster, row-major storage).

constexpr int kNeighbourCount = 8;

// Row and column offsets of neighbour n. Functions rather than arrays so device code can use
// them (a namespace-scope constexpr array lives in host memory only).
//   n:  0   1   2   3   4   5   6   7
//   dr: -1  -1  0   1   1   1   0   -1
//   dc: 0   1   1   1   0   -1  -1  -1
WILDFIRE_HD constexpr int neighbour_dr(int n) { return (n == 0 || n == 1 || n == 7) ? -1 : (n >= 3 && n <= 5) ? 1 : 0; }
WILDFIRE_HD constexpr int neighbour_dc(int n) { return (n >= 1 && n <= 3) ? 1 : (n >= 5 && n <= 7) ? -1 : 0; }

WILDFIRE_HD inline bool neighbour_is_diagonal(int n) { return (n & 1) == 1; }

// ---- Factors ---------------------------------------------------------------------------------

// tan(60 degrees). Slopes steeper than 60 degrees are treated as 60 degrees.
constexpr double kMaxSlopeTan = 1.7320508075688772;

// cos(theta) between the wind "toward" direction and the step from cell i to neighbour n.
// toward_deg is clockwise from north. East component = sin(phi), north component = cos(phi).
// The step (dr, dc) points east by dc and north by -dr.
WILDFIRE_HD inline double wind_cos_theta(double toward_deg, int n) {
    const double phi = toward_deg * (3.14159265358979323846 / 180.0);
    const double east = static_cast<double>(neighbour_dc(n));
    const double north = static_cast<double>(-neighbour_dr(n));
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
