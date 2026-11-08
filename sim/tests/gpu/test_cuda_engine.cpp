// SPDX-License-Identifier: GPL-3.0-or-later
//
// CUDA engine tests (T-005). CTest label `gpu`. Every test is skipped, not failed, when no CUDA
// device is present.
//
// Equivalence: CPU and CUDA burn_probability agree within |p_cpu - p_gpu| <= 0.01 in every cell
// (docs/model/spread-model.md). With counter-based draws (ADR-0013) both engines draw the same
// numbers, so differences come only from exp() rounding that flips a draw lying within one
// rounding error of p.

#include <gtest/gtest.h>

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <filesystem>
#include <sstream>
#include <string>

#include <nlohmann/json.hpp>

#include "test_landscape.hpp"
#include "wildfire/cli.hpp"
#include "wildfire/config.hpp"
#include "wildfire/engine.hpp"
#include "wildfire/engine_cuda.hpp"
#include "wildfire/landscape.hpp"

using namespace wildfire;
namespace fs = std::filesystem;

namespace {

constexpr double kTolerance = 0.01;

class Cuda : public ::testing::Test {
protected:
    void SetUp() override {
        if (!cuda_device_available(&device_)) GTEST_SKIP() << "no CUDA device";
        config_ = parse_config(support::read_file(WILDFIRE_REPO_CONFIG));
    }
    std::string device_;
    ModelConfig config_;
};

Request make_request(int row, int col, double wind, std::uint64_t seed, int members, int steps = 400) {
    Request r;
    r.ignition_row = row;
    r.ignition_col = col;
    r.wind_speed_ms = wind;
    r.wind_toward_deg = 225.0;
    r.ensemble_size = members;
    r.seed = seed;
    r.max_steps = steps;
    return r;
}

struct Comparison {
    double max_diff = 0.0;
    int differing_cells = 0;
    int burned_cells = 0;
};

Comparison compare(const ModelConfig& c, const Landscape& l, const Request& r) {
    const auto cpu = burn_probability(run_ensemble_cpu(c, l, r), r.ensemble_size);
    const EnsembleResult gpu_result = run_ensemble_cuda(c, l, r);
    EXPECT_EQ(gpu_result.members_completed, r.ensemble_size);
    const auto gpu = burn_probability(gpu_result, r.ensemble_size);
    Comparison out;
    for (std::size_t i = 0; i < cpu.size(); ++i) {
        const double d = std::fabs(static_cast<double>(cpu[i]) - static_cast<double>(gpu[i]));
        out.max_diff = std::max(out.max_diff, d);
        if (cpu[i] != gpu[i]) ++out.differing_cells;
        if (cpu[i] > 0.0f) ++out.burned_cells;
    }
    return out;
}

void check_equivalence(const char* name, const ModelConfig& c, const Landscape& l, int row, int col) {
    for (const double wind : {0.0, 6.0}) {
        for (const std::uint64_t seed : {42ULL, 7ULL, 2026ULL}) {
            const Comparison cmp = compare(c, l, make_request(row, col, wind, seed, 500));
            std::printf("[equivalence] %s wind=%.0f seed=%llu: max |p_cpu - p_gpu| = %.6f, cells differing = %d "
                        "of %d burned\n",
                        name, wind, static_cast<unsigned long long>(seed), cmp.max_diff, cmp.differing_cells,
                        cmp.burned_cells);
            EXPECT_LE(cmp.max_diff, kTolerance) << name << " wind " << wind << " seed " << seed;
            EXPECT_GT(cmp.burned_cells, 1) << "fire did not spread; the comparison would be trivial";
        }
    }
}

}  // namespace

TEST_F(Cuda, ReportsTheDevice) {
    std::printf("[device] %s\n", device_.c_str());
    EXPECT_FALSE(device_.empty());
    const Landscape l = load_landscape(std::string(WILDFIRE_FIXTURES_DIR) + "/landscape_small", config_, true);
    const EnsembleResult r = run_ensemble_cuda(config_, l, make_request(32, 32, 6.0, 42, 10));
    EXPECT_EQ(r.device, "cuda:" + device_);
}

TEST_F(Cuda, MatchesCpuOnTheFixtureLandscape) {
    const Landscape l = load_landscape(std::string(WILDFIRE_FIXTURES_DIR) + "/landscape_small", config_, true);
    check_equivalence("landscape_small 64x64", config_, l, 32, 32);
}

TEST_F(Cuda, MatchesCpuOnTheSyntheticLandscape) {
    // data/synthetic/synthetic-01, regenerated into the build tree by the CTest fixture
    // gpu_generate_synthetic_01 (scripts/data/make_synthetic_landscape.py --seed 7 --size 512).
    const Landscape l = load_landscape(WILDFIRE_SYNTHETIC_01_DIR, config_, true);
    ASSERT_EQ(l.rows, 512);
    check_equivalence("synthetic-01 512x512", config_, l, 256, 256);
}

TEST_F(Cuda, IsDeterministic) {
    const Landscape l = load_landscape(std::string(WILDFIRE_FIXTURES_DIR) + "/landscape_small", config_, true);
    const Request r = make_request(32, 32, 6.0, 99, 300);
    EXPECT_EQ(run_ensemble_cuda(config_, l, r).burn_counts, run_ensemble_cuda(config_, l, r).burn_counts);
}

TEST_F(Cuda, BatchSizeDoesNotChangeTheResult) {
    const Landscape l = load_landscape(std::string(WILDFIRE_FIXTURES_DIR) + "/landscape_small", config_, true);
    const Request r = make_request(32, 32, 6.0, 5, 100);
    CudaOptions small;
    small.max_batch_members = 7;  // 15 batches, the last one partial
    const EnsembleResult batched = run_ensemble_cuda_with(config_, l, r, small);
    EXPECT_EQ(batched.batches, 15);
    EXPECT_EQ(batched.burn_counts, run_ensemble_cuda(config_, l, r).burn_counts);
}

TEST_F(Cuda, LargestAllowedRunFitsInDeviceMemory) {
    // 2048 x 2048 cells (the --max-cells default) and 2000 members (the --max-ensemble default).
    // Members are processed in batches sized from free device memory, so this must not fail
    // with an allocation error on an 8 GB card. Steps are kept low: memory does not depend on them.
    support::LandscapeSpec spec = support::synthetic_landscape(2048, 2048);
    Landscape l;
    l.rows = spec.rows;
    l.cols = spec.cols;
    l.cell_size_m = 30.0;
    l.elevation.assign(spec.elevation.begin(), spec.elevation.end());
    l.fuel = spec.fuel;
    l.fuel[1024 * 2048 + 1024] = 1;
    const EnsembleResult r = run_ensemble_cuda(config_, l, make_request(1024, 1024, 6.0, 1, 2000, 50));
    std::printf("[memory] 2048x2048, 2000 members: %d batches\n", r.batches);
    EXPECT_EQ(r.members_completed, 2000);
    EXPECT_GE(r.batches, 2);
    EXPECT_EQ(r.burn_counts[1024 * 2048 + 1024], 2000u);  // ignition cell burns in every member
}

TEST_F(Cuda, CliRunWritesCudaDeviceToTheManifest) {
    const fs::path out = support::make_temp_dir("cuda-cli");
    std::ostringstream o, e;
    const std::string fixtures = WILDFIRE_FIXTURES_DIR;
    const int code = run_cli({"run", "--config", WILDFIRE_REPO_CONFIG, "--request", fixtures + "/request_small.json",
                              "--landscape", fixtures + "/landscape_small", "--out", out.string(), "--device", "cuda"},
                             o, e);
    ASSERT_EQ(code, 0) << o.str() << e.str();
    const auto m = nlohmann::json::parse(support::read_file(out / "run_manifest.json"));
    EXPECT_EQ(m["device"], "cuda:" + device_);
    std::error_code ec;
    fs::remove_all(out, ec);
}

// ---- T-010: equivalence scenarios ----------------------------------------------------------
//
// Five scenarios that each stress one part of the model, with fixed seeds 11, 22 and 33,
// 500 members and 400 steps. Each prints one line:
//   [scenario] <name>: max |p_cpu - p_gpu| = <d> over seeds 11 22 33, cells differing = <n>, burned = <b>
// docs/model/benchmarks.md records the results. Tolerance 0.01 (docs/model/spread-model.md).

namespace {

Landscape grid_landscape(int size, double elevation, std::uint8_t fuel) {
    Landscape l;
    l.rows = size;
    l.cols = size;
    l.cell_size_m = 30.0;
    l.elevation.assign(static_cast<std::size_t>(size) * static_cast<std::size_t>(size), elevation);
    l.fuel.assign(l.elevation.size(), fuel);
    return l;
}

void run_scenario(const char* name, const ModelConfig& c, const Landscape& l, int row, int col, double wind,
                  double toward_deg) {
    Comparison worst;
    for (const std::uint64_t seed : {11ULL, 22ULL, 33ULL}) {
        Request r = make_request(row, col, wind, seed, 500);
        r.wind_toward_deg = toward_deg;
        const Comparison cmp = compare(c, l, r);
        worst.max_diff = std::max(worst.max_diff, cmp.max_diff);
        worst.differing_cells = std::max(worst.differing_cells, cmp.differing_cells);
        worst.burned_cells = std::max(worst.burned_cells, cmp.burned_cells);
        EXPECT_GT(cmp.burned_cells, 100) << name << " seed " << seed << ": fire did not spread";
    }
    std::printf("[scenario] %s: max |p_cpu - p_gpu| = %.6f over seeds 11 22 33, cells differing = %d, burned = %d\n",
                name, worst.max_diff, worst.differing_cells, worst.burned_cells);
    EXPECT_LE(worst.max_diff, kTolerance) << name;
}

}  // namespace

TEST_F(Cuda, ScenarioFlat) {
    // Uniform grass, flat, calm: only fuel and the draws matter.
    run_scenario("flat", config_, grid_landscape(256, 100.0, 1), 128, 128, 0.0, 0.0);
}

TEST_F(Cuda, ScenarioWind) {
    // Uniform grass, flat, strong wind toward the east: W(theta) from 0.43 to 2.3.
    run_scenario("wind", config_, grid_landscape(256, 100.0, 1), 128, 64, 12.0, 90.0);
}

TEST_F(Cuda, ScenarioSlope) {
    // Uniform grass on a north-south ridge (0.5 m rise per metre on each side), calm. Fires climb
    // the west flank and run down the east one, so both signs of the slope factor are exercised.
    Landscape l = grid_landscape(256, 0.0, 1);
    for (int r = 0; r < 256; ++r) {
        for (int c = 0; c < 256; ++c) {
            l.elevation[static_cast<std::size_t>(r * 256 + c)] = 15.0 * (128 - std::abs(c - 128));
        }
    }
    run_scenario("slope", config_, l, 128, 96, 0.0, 0.0);
}

TEST_F(Cuda, ScenarioMixedFuel) {
    // All five fuel classes (T-004 style sum-of-sines pattern), flat, 6 m/s wind toward north-east.
    const support::LandscapeSpec spec = support::synthetic_landscape(256, 256);
    Landscape l = grid_landscape(256, 100.0, 1);
    l.fuel = spec.fuel;
    l.fuel[128 * 256 + 128] = 1;
    run_scenario("mixed fuel", config_, l, 128, 128, 6.0, 45.0);
}

TEST_F(Cuda, ScenarioKresnaTile) {
    // Real terrain and land cover (T-008): data/landscapes/kresna, built by
    // scripts/data/make_bulgaria_landscape.py --tile kresna --out data/landscapes/kresna.
    const std::string dir = WILDFIRE_KRESNA_DIR;
    if (!fs::exists(fs::path(dir) / "elevation.tif")) {
        GTEST_SKIP() << "Kresna tile not built: run scripts/data/make_bulgaria_landscape.py --tile kresna --out "
                        "data/landscapes/kresna";
    }
    const Landscape l = load_landscape(dir, config_, true);
    run_scenario("kresna tile", config_, l, 256, 256, 6.0, 45.0);
}
