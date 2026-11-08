// SPDX-License-Identifier: GPL-3.0-or-later
//
// CPU benchmark for T-001: runs the full CLI pipeline (load, validate, simulate, write) on a
// generated 512x512 synthetic landscape with 500 members, five times, and prints the median.
//
//   wildfire-bench <path to config/spread_model.yaml> [runs] [size] [members] [speed_ms]

#include <algorithm>
#include <chrono>
#include <filesystem>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

#include <nlohmann/json.hpp>

#include "test_landscape.hpp"
#include "wildfire/cli.hpp"

namespace fs = std::filesystem;

int main(int argc, char** argv) {
    if (argc < 2) {
        std::cerr << "usage: wildfire-bench <config.yaml> [runs=5] [size=512] [members=500] [speed_ms=6]\n";
        return 2;
    }
    const std::string config = argv[1];
    const int runs = argc > 2 ? std::stoi(argv[2]) : 5;
    const int size = argc > 3 ? std::stoi(argv[3]) : 512;
    const int members = argc > 4 ? std::stoi(argv[4]) : 500;
    const double speed = argc > 5 ? std::stod(argv[5]) : 6.0;

    const fs::path root = wildfire::support::make_temp_dir("bench");
    wildfire::support::LandscapeSpec spec = wildfire::support::synthetic_landscape(size, size);
    const int mid = size / 2;
    spec.fuel[static_cast<std::size_t>(mid) * static_cast<std::size_t>(size) + static_cast<std::size_t>(mid)] = 1;
    wildfire::support::write_landscape(root / "landscape", spec);
    const nlohmann::json request = {{"schema_version", 1},
                                    {"ignition", {{"row", mid}, {"col", mid}}},
                                    {"wind", {{"speed_ms", speed}, {"toward_deg", 225.0}}},
                                    {"ensemble", {{"size", members}, {"seed", 42}}},
                                    {"max_steps", 400}};
    wildfire::support::write_text(root / "request.json", request.dump());

    std::vector<double> seconds;
    for (int i = 0; i < runs; ++i) {
        const fs::path out = root / ("out-" + std::to_string(i));
        fs::create_directories(out);
        std::ostringstream o, e;
        const auto t0 = std::chrono::steady_clock::now();
        const int code = wildfire::run_cli({"run", "--config", config, "--request", (root / "request.json").string(),
                                            "--landscape", (root / "landscape").string(), "--out", out.string()},
                                           o, e);
        const double s = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
        if (code != 0) {
            std::cerr << "run failed: " << o.str() << e.str();
            return 1;
        }
        seconds.push_back(s);
        std::cout << "run " << i + 1 << ": " << s << " s\n";
    }
    std::vector<double> sorted = seconds;
    std::sort(sorted.begin(), sorted.end());
    std::cout << "grid " << size << "x" << size << ", members " << members << ", wind " << speed
              << " m/s, median of " << runs << ": " << sorted[sorted.size() / 2] << " s\n";
    std::error_code ec;
    fs::remove_all(root, ec);
    return 0;
}
