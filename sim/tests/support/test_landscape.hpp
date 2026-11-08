// SPDX-License-Identifier: GPL-3.0-or-later
//
// Test support: writes small landscape directories (manifest.json, elevation.tif, fuel.tif)
// generated in code, so engine tests do not depend on downloaded or committed rasters.

#pragma once

#include <cstdint>
#include <filesystem>
#include <string>
#include <vector>

namespace wildfire::support {

struct LandscapeSpec {
    int rows = 16;
    int cols = 16;
    double cell_size_m = 30.0;
    std::vector<float> elevation;      // rows * cols; empty means flat at 100 m
    std::vector<std::uint8_t> fuel;    // rows * cols; empty means all class 1 (grass)
};

// Writes the landscape into `dir` (created if needed) with correct checksums.
void write_landscape(const std::filesystem::path& dir, const LandscapeSpec& spec);

// Hilly 512x512-style landscape: a seeded sum of sines for elevation (0 to ~600 m) and fuel
// classes from elevation bands plus a second sine field. Deterministic. Used by the benchmark.
LandscapeSpec synthetic_landscape(int rows, int cols);

// A fresh empty directory under the system temp directory, unique per call.
std::filesystem::path make_temp_dir(const std::string& prefix);

std::string read_file(const std::filesystem::path& path);
void write_text(const std::filesystem::path& path, const std::string& text);

}  // namespace wildfire::support
