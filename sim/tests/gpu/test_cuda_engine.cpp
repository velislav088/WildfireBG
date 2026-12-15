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
#include <nlohmann/json.hpp>
#include <sstream>
#include <string>

#include "test_landscape.hpp"
#include "wildfire/cli.hpp"
#include "wildfire/config.hpp"
#include "wildfire/engine.hpp"
#include "wildfire/engine_cuda.hpp"
#include "wildfire/geotiff.hpp"
#include "wildfire/landscape.hpp"

using namespace wildfire;
namespace fs = std::filesystem;

namespace {

constexpr double kTolerance = 0.01;

class Cuda : public ::testing::Test {
   protected:
    void SetUp() override {
        if (!cuda_device_available(&device_)) GTEST_SKIP() << "no CUDA device";
        config_ = parse_config(support::read_file(WILDFIRE_REPO_CONFIG_03));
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
    const auto cpu_result = run_ensemble_cpu(c, l, r);
    const auto cpu = burn_probability(cpu_result, r.ensemble_size);
    const EnsembleResult gpu_result = run_ensemble_cuda(c, l, r);
    EXPECT_EQ(gpu_result.members_completed, r.ensemble_size);
    const auto gpu = burn_probability(gpu_result, r.ensemble_size);
    const auto cpu_arrival = arrival_time_mean(cpu_result);
    const auto gpu_arrival = arrival_time_mean(gpu_result);
    int compared = 0, excluded = 0, never_burned = 0;
    Comparison out;
    for (std::size_t i = 0; i < cpu.size(); ++i) {
        if (cpu_result.burn_counts[i] != gpu_result.burn_counts[i]) {
            ++excluded;
        } else if (cpu_result.burn_counts[i] == 0) {
            ++never_burned;
            EXPECT_EQ(cpu_arrival[i], -1.0f);
            EXPECT_EQ(gpu_arrival[i], -1.0f);
            EXPECT_EQ(cpu_result.arrival_step_sums[i], 0u);
            EXPECT_EQ(gpu_result.arrival_step_sums[i], 0u);
        } else {
            ++compared;
            EXPECT_NEAR(cpu_arrival[i], gpu_arrival[i], 1e-3)
                << "cell " << i << " counts " << cpu_result.burn_counts[i]
                << " sums cpu=" << cpu_result.arrival_step_sums[i]
                << " gpu=" << gpu_result.arrival_step_sums[i];
        }
        const double d = std::fabs(static_cast<double>(cpu[i]) - static_cast<double>(gpu[i]));
        out.max_diff = std::max(out.max_diff, d);
        if (cpu[i] != gpu[i]) ++out.differing_cells;
        if (cpu[i] > 0.0f) ++out.burned_cells;
    }
    std::printf("[arrival] seed=%llu wind=%.0f: compared=%d excluded_count_mismatch=%d never_burned=%d\n",
                static_cast<unsigned long long>(r.seed), r.wind_speed_ms, compared, excluded, never_burned);
    EXPECT_GT(compared, 1) << "arrival comparison must cover spread beyond ignition";
    return out;
}

void check_equivalence(const char* name, const ModelConfig& c, const Landscape& l, int row, int col) {
    for (const double wind : {0.0, 6.0}) {
        for (const std::uint64_t seed : {42ULL, 7ULL, 2026ULL}) {
            const Comparison cmp = compare(c, l, make_request(row, col, wind, seed, 500));
            std::printf(
                "[equivalence] %s wind=%.0f seed=%llu: max |p_cpu - p_gpu| = %.6f, cells differing = %d "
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
    const Landscape l =
        load_landscape(std::string(WILDFIRE_FIXTURES_DIR) + "/landscape_small", config_, true);
    const EnsembleResult r = run_ensemble_cuda(config_, l, make_request(32, 32, 6.0, 42, 10));
    EXPECT_EQ(r.device, "cuda:" + device_);
}

TEST_F(Cuda, MatchesCpuOnTheFixtureLandscape) {
    const Landscape l =
        load_landscape(std::string(WILDFIRE_FIXTURES_DIR) + "/landscape_small", config_, true);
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
    const Landscape l =
        load_landscape(std::string(WILDFIRE_FIXTURES_DIR) + "/landscape_small", config_, true);
    const Request r = make_request(32, 32, 6.0, 99, 300);
    const auto a = run_ensemble_cuda(config_, l, r);
    const auto b = run_ensemble_cuda(config_, l, r);
    EXPECT_EQ(a.burn_counts, b.burn_counts);
    EXPECT_EQ(a.arrival_step_sums, b.arrival_step_sums);
    Raster raster;
    raster.rows = l.rows;
    raster.cols = l.cols;
    raster.geo = l.geo;
    raster.nodata_ascii = "-1";
    raster.f32 = arrival_time_mean(a);
    const auto bytes = encode_geotiff(raster);
    raster.f32 = arrival_time_mean(b);
    EXPECT_EQ(bytes, encode_geotiff(raster));
}

TEST_F(Cuda, BatchSizeDoesNotChangeTheResult) {
    const Landscape l =
        load_landscape(std::string(WILDFIRE_FIXTURES_DIR) + "/landscape_small", config_, true);
    const Request r = make_request(32, 32, 6.0, 5, 100);
    CudaOptions small;
    small.max_batch_members = 7;  // 15 batches, the last one partial
    const EnsembleResult batched = run_ensemble_cuda_with(config_, l, r, small);
    EXPECT_EQ(batched.batches, 15);
    const auto unbatched = run_ensemble_cuda(config_, l, r);
    EXPECT_EQ(batched.burn_counts, unbatched.burn_counts);
    EXPECT_EQ(batched.arrival_step_sums, unbatched.arrival_step_sums);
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
    const int code =
        run_cli({"run", "--config", WILDFIRE_REPO_CONFIG_03, "--request", fixtures + "/request_small.json",
                 "--landscape", fixtures + "/landscape_small", "--out", out.string(), "--device", "cuda"},
                o, e);
    ASSERT_EQ(code, 0) << o.str() << e.str();
    const auto m = nlohmann::json::parse(support::read_file(out / "run_manifest.json"));
    EXPECT_EQ(m["device"], "cuda:" + device_);
    EXPECT_EQ(m["outputs"], nlohmann::json::array({"burn_probability.tif", "arrival_time_mean.tif"}));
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
    std::printf(
        "[scenario] %s: max |p_cpu - p_gpu| = %.6f over seeds 11 22 33, cells differing = %d, burned = %d\n",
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
        GTEST_SKIP()
            << "Kresna tile not built: run scripts/data/make_bulgaria_landscape.py --tile kresna --out "
               "data/landscapes/kresna";
    }
    const Landscape l = load_landscape(dir, config_, true);
    run_scenario("kresna tile", config_, l, 256, 256, 6.0, 45.0);
}

TEST_F(Cuda, ArrivalRecordsFirstClaimAndCutoffExactly) {
    auto config = config_;
    config.max_ignition_probability = 1.0;
    config.fuel_classes[1].wind_coefficient = 0.0;
    config.fuel_classes[1].slope_coefficient = 0.0;
    config.fuel_moisture_fraction = 1.0;
    config.fuel_classes[1].base_ignition = 1.0;
    config.fuel_classes[1].burn_steps = 100;
    const auto l = grid_landscape(7, 100.0, 1);
    const auto request = make_request(3, 3, 0.0, 1, 3, 2);
    const auto res = run_ensemble_cuda(config, l, request);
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

TEST_F(Cuda, HorizonsMatchCpu) {
    // ADR-0029: probability by a horizon, within the burn-probability tolerance of the CPU.
    const Landscape l =
        load_landscape(std::string(WILDFIRE_FIXTURES_DIR) + "/landscape_small", config_, true);
    for (const std::uint64_t seed : {42ULL, 2026ULL}) {
        Request r = make_request(32, 32, 6.0, seed, 500);
        r.horizon_steps = {25, 100, 400};
        const EnsembleResult cpu = run_ensemble_cpu(config_, l, r);
        const EnsembleResult gpu = run_ensemble_cuda(config_, l, r);
        ASSERT_EQ(gpu.horizon_counts.size(), 3u);
        for (std::size_t h = 0; h < 3; ++h) {
            const auto a = member_fraction(cpu.horizon_counts[h], 500);
            const auto b = member_fraction(gpu.horizon_counts[h], 500);
            ASSERT_EQ(b.size(), a.size());
            double max_diff = 0.0;
            for (std::size_t i = 0; i < a.size(); ++i) {
                max_diff = std::max(max_diff, std::fabs(static_cast<double>(a[i]) - static_cast<double>(b[i])));
            }
            std::printf("[horizon] seed=%llu limit=%d: max |p_cpu - p_gpu| = %.6f\n",
                        static_cast<unsigned long long>(seed), r.horizon_steps[h], max_diff);
            EXPECT_LE(max_diff, kTolerance);
        }
        // A horizon at the run's length counts every burned cell, on the device too.
        EXPECT_EQ(gpu.horizon_counts[2], gpu.burn_counts);
        std::uint64_t early = 0, late = 0;
        for (std::size_t i = 0; i < gpu.burn_counts.size(); ++i) {
            EXPECT_LE(gpu.horizon_counts[0][i], gpu.horizon_counts[1][i]);
            early += gpu.horizon_counts[0][i];
            late += gpu.horizon_counts[1][i];
        }
        EXPECT_LT(early, late);
    }
}

TEST_F(Cuda, HorizonsDoNotDependOnBatchSize) {
    const Landscape l =
        load_landscape(std::string(WILDFIRE_FIXTURES_DIR) + "/landscape_small", config_, true);
    Request r = make_request(32, 32, 6.0, 5, 100);
    r.horizon_steps = {0, 30, 90};
    CudaOptions small;
    small.max_batch_members = 7;
    const EnsembleResult batched = run_ensemble_cuda_with(config_, l, r, small);
    const EnsembleResult unbatched = run_ensemble_cuda(config_, l, r);
    EXPECT_EQ(batched.horizon_counts, unbatched.horizon_counts);
    // Limit 0: only the ignition cell, in every member.
    EXPECT_EQ(unbatched.horizon_counts[0][32 * l.cols + 32], 100u);
    std::uint64_t at_zero = 0;
    for (std::uint32_t n : unbatched.horizon_counts[0]) at_zero += n;
    EXPECT_EQ(at_zero, 100u);
}

TEST_F(Cuda, SchemaTwoMatchesCpu) {
    // A wind and a slope coefficient per fuel class (ADR-0029): the device reads the same tables.
    const ModelConfig two = parse_config(R"(schema_version: 2
model_version: "test-0.4"
time_basis: calibrated-test
step_s_per_m: 0.2
neighborhood: moore8
max_ignition_probability: 0.95
fuel_moisture_fraction: 0.30
calibrated_domain:
  wind_speed_ms: { min: 2, max: 12 }
  cell_sizes_m: [30, 60]
fuel_classes:
  0: { name: non_burnable, base_ignition: 0.0, burn_steps: 0, wind_coefficient: 0.0, slope_coefficient: 0.0 }
  1: { name: grass, base_ignition: 0.45, burn_steps: 3, wind_coefficient: 0.12, slope_coefficient: 5.7 }
  2: { name: shrub, base_ignition: 0.30, burn_steps: 5, wind_coefficient: 0.08, slope_coefficient: 1.1 }
  3: { name: forest, base_ignition: 0.20, burn_steps: 8, wind_coefficient: 0.03, slope_coefficient: 1.9 }
  4: { name: cropland_low, base_ignition: 0.15, burn_steps: 2, wind_coefficient: 0.10, slope_coefficient: 1.4 }
)");
    const Landscape l = load_landscape(WILDFIRE_SYNTHETIC_01_DIR, two, true);
    check_equivalence("synthetic-01 schema 2", two, l, 256, 256);
}


// ---- Wind series (ADR-0029, items 14 and 15) -------------------------------------------------

namespace {

WindEntry wind_entry(int from_min, double speed_ms, double toward_deg) {
    WindEntry e;
    e.from_min = from_min;
    e.speed_ms = speed_ms;
    e.toward_deg = toward_deg;
    return e;
}

// The series of a request, with the first step of each entry as the CLI fills it.
void set_series(Request& r, std::vector<WindEntry> series, double time_step_s) {
    r.wind_series = std::move(series);
    r.wind_series_steps.clear();
    for (const WindEntry& e : r.wind_series) {
        r.wind_series_steps.push_back(wind_entry_first_step(e.from_min, time_step_s));
    }
}

// Three entries with direction changes; with the 12 s steps of the repository config they start at
// steps 1, 101 and 251.
std::vector<WindEntry> turning_series() {
    return {wind_entry(0, 6.0, 45.0), wind_entry(20, 9.0, 135.0), wind_entry(50, 4.0, 270.0)};
}

}  // namespace

TEST_F(Cuda, OneEntryWindSeriesGivesIdenticalRasters) {
    // The same rasters, byte for byte on the device, as the same wind object; only the manifest's
    // request echo differs.
    const std::string fixtures = WILDFIRE_FIXTURES_DIR;
    const fs::path root = support::make_temp_dir("cuda-series");
    nlohmann::json request = nlohmann::json::parse(support::read_file(fixtures + "/request_small.json"));
    request["schema_version"] = 2;
    request["horizons_min"] = nlohmann::json::array({30, 60});
    const nlohmann::json wind = request["wind"];
    std::vector<std::string> bytes[2];
    const std::vector<std::string> files = {"burn_probability.tif", "arrival_time_mean.tif",
                                            "burn_probability_30min.tif", "burn_probability_60min.tif"};
    for (int k = 0; k < 2; ++k) {
        if (k == 1) {
            request.erase("wind");
            request["wind_series"] = nlohmann::json::array(
                {{{"from_min", 0}, {"speed_ms", wind["speed_ms"]}, {"toward_deg", wind["toward_deg"]}}});
        }
        const fs::path out = root / ("out-" + std::to_string(k));
        fs::create_directories(out);
        support::write_text(root / "request.json", request.dump());
        std::ostringstream o, e;
        ASSERT_EQ(run_cli({"run", "--config", WILDFIRE_REPO_CONFIG_03, "--request", (root / "request.json").string(),
                           "--landscape", fixtures + "/landscape_small", "--out", out.string(), "--device", "cuda"},
                          o, e),
                  0)
            << o.str() << e.str();
        for (const auto& name : files) bytes[k].push_back(support::read_file(out / name));
    }
    for (std::size_t i = 0; i < files.size(); ++i) EXPECT_EQ(bytes[0][i], bytes[1][i]) << files[i];
    std::error_code ec;
    fs::remove_all(root, ec);
}

TEST_F(Cuda, ScenarioWindSeriesDirectionChange) {
    const Landscape l = load_landscape(WILDFIRE_SYNTHETIC_01_DIR, config_, true);
    Comparison worst;
    for (const std::uint64_t seed : {11ULL, 22ULL, 33ULL}) {
        Request r = make_request(256, 256, 0.0, seed, 500);
        set_series(r, turning_series(), config_.time_step_s);
        ASSERT_EQ(r.wind_series_steps, (std::vector<int>{1, 101, 251}));
        const Comparison cmp = compare(config_, l, r);
        worst.max_diff = std::max(worst.max_diff, cmp.max_diff);
        worst.differing_cells = std::max(worst.differing_cells, cmp.differing_cells);
        worst.burned_cells = std::max(worst.burned_cells, cmp.burned_cells);
        EXPECT_GT(cmp.burned_cells, 100) << "seed " << seed << ": fire did not spread";
    }
    std::printf(
        "[scenario] wind series: max |p_cpu - p_gpu| = %.6f over seeds 11 22 33, cells differing = %d, burned = %d\n",
        worst.max_diff, worst.differing_cells, worst.burned_cells);
    EXPECT_LE(worst.max_diff, kTolerance);
}

TEST_F(Cuda, WindSeriesDoesNotDependOnBatchSize) {
    // Each batch starts again from step 1, so from the first entry's table.
    const Landscape l =
        load_landscape(std::string(WILDFIRE_FIXTURES_DIR) + "/landscape_small", config_, true);
    Request r = make_request(32, 32, 0.0, 5, 100);
    set_series(r, turning_series(), config_.time_step_s);
    r.horizon_steps = {50, 200};
    CudaOptions small;
    small.max_batch_members = 7;
    const EnsembleResult batched = run_ensemble_cuda_with(config_, l, r, small);
    EXPECT_EQ(batched.batches, 15);
    const EnsembleResult unbatched = run_ensemble_cuda(config_, l, r);
    EXPECT_EQ(batched.burn_counts, unbatched.burn_counts);
    EXPECT_EQ(batched.arrival_step_sums, unbatched.arrival_step_sums);
    EXPECT_EQ(batched.horizon_counts, unbatched.horizon_counts);
}
TEST_F(Cuda, CalibratedConfigMatchesCpu) {
    // Model 0.4-calibrated (ADR-0029, A1): burn windows of thousands of steps and a slope coefficient
    // per class. The ignition at (256, 256) is grass, so the fire spreads within the 500 steps.
    const ModelConfig calibrated = parse_config(support::read_file(WILDFIRE_REPO_CONFIG_04));
    const Landscape l = load_landscape(WILDFIRE_SYNTHETIC_01_DIR, calibrated, true);
    check_equivalence("synthetic-01 calibrated 0.4", calibrated, l, 256, 256);
}


TEST_F(Cuda, ExhaustedCellsLeaveTheList) {
    // As ExhaustedCells.LeaveTheListOnceNoNeighbourCanIgnite on the CPU: every cell ignites at
    // once and would burn for 900 steps; once nothing is left to ignite, the run ends.
    const ModelConfig certain = parse_config(R"(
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
  1: { name: always, base_ignition: 1.0, burn_steps: 900 }
)");
    Landscape l;
    l.rows = 9;
    l.cols = 9;
    l.cell_size_m = 30.0;
    l.elevation.assign(81, 100.0);
    l.fuel.assign(81, 1);
    Request r;
    r.ignition_row = 4;
    r.ignition_col = 4;
    r.max_steps = 1000;
    r.ensemble_size = 3;
    r.seed = 1;
    const EnsembleResult result = run_ensemble_cuda(certain, l, r);
    EXPECT_LT(result.steps_run, 20);
    EXPECT_EQ(result.burn_counts, std::vector<std::uint32_t>(81, 3u));
}
