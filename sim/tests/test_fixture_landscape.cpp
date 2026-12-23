// SPDX-License-Identifier: GPL-3.0-or-later
//
// The committed synthetic landscape (T-004, scripts/data/make_synthetic_landscape.py --seed 7
// --size 64) loads with checksum verification and runs end to end with the fixture request.

#include <gtest/gtest.h>

#include <filesystem>
#include <nlohmann/json.hpp>
#include <sstream>
#include <string>

#include "test_landscape.hpp"
#include "wildfire/cli.hpp"
#include "wildfire/config.hpp"
#include "wildfire/landscape.hpp"
#include "wildfire/sha256.hpp"

using namespace wildfire;
namespace fs = std::filesystem;

namespace {
const std::string kFixtures = WILDFIRE_FIXTURES_DIR;
}

TEST(FixtureLandscape, LoadsWithVerifiedChecksums) {
    const ModelConfig config = parse_config(support::read_file(WILDFIRE_REPO_CONFIG_03));
    const Landscape l = load_landscape(kFixtures + "/landscape_small", config, true);
    EXPECT_EQ(l.rows, 64);
    EXPECT_EQ(l.cols, 64);
    EXPECT_DOUBLE_EQ(l.cell_size_m, 30.0);
    EXPECT_TRUE(config.burnable(l.fuel[32 * 64 + 32]));  // request_small.json ignition
}

TEST(FixtureLandscape, RunsEndToEndWithFixtureRequest) {
    const fs::path out = support::make_temp_dir("fixture-run");
    std::ostringstream o, e;
    const int code =
        run_cli({"run", "--config", WILDFIRE_REPO_CONFIG_03, "--request", kFixtures + "/request_small.json",
                 "--landscape", kFixtures + "/landscape_small", "--out", out.string()},
                o, e);
    EXPECT_EQ(code, 0) << o.str() << e.str();
    EXPECT_EQ(sha256_hex(support::read_file(out / "burn_probability.tif")),
              "265682ee80e17653fa44da5f93b5e034fb1b847970c2a87adb04da96fb33ebf9");
    EXPECT_EQ(support::read_file(out / "arrival_time_mean.tif"),
              support::read_file(kFixtures + "/arrival_time_mean_small.tif"));
    const auto m = nlohmann::json::parse(support::read_file(out / "run_manifest.json"));
    EXPECT_EQ(m["ensemble_completed"], 200);
    std::error_code ec;
    fs::remove_all(out, ec);
}

TEST(FixtureLandscape, RunsEndToEndWithTheLiveConfig) {
    // config/spread_model.yaml, the model every deployed worker runs.
    const fs::path out = support::make_temp_dir("fixture-run-live");
    std::ostringstream o, e;
    const int code =
        run_cli({"run", "--config", WILDFIRE_REPO_CONFIG_04, "--request", kFixtures + "/request_small.json",
                 "--landscape", kFixtures + "/landscape_small", "--out", out.string()},
                o, e);
    EXPECT_EQ(code, 0) << o.str() << e.str();
    const auto m = nlohmann::json::parse(support::read_file(out / "run_manifest.json"));
    EXPECT_EQ(m["model_version"], "0.4-calibrated");
    EXPECT_EQ(m["ensemble_completed"], 200);
    std::error_code ec;
    fs::remove_all(out, ec);
}
