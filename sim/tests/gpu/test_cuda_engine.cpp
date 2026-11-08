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
