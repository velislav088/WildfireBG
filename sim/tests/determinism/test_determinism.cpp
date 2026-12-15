// SPDX-License-Identifier: GPL-3.0-or-later
//
// Determinism guarantee (docs/engine-interface.md): the same engine, config, landscape,
// request and seed give a byte-identical burn_probability.tif.

#include <gtest/gtest.h>

#include <filesystem>
#include <nlohmann/json.hpp>
#include <sstream>

#include "test_landscape.hpp"
#include "wildfire/cli.hpp"

using namespace wildfire;
namespace fs = std::filesystem;

namespace {

std::string run_once(const fs::path& root, const std::string& name, std::uint64_t seed) {
    const fs::path out = root / name;
    fs::create_directories(out);
    const nlohmann::json request = {{"schema_version", 1},
                                    {"ignition", {{"row", 40}, {"col", 40}}},
                                    {"wind", {{"speed_ms", 8.0}, {"toward_deg", 45.0}}},
                                    {"ensemble", {{"size", 100}, {"seed", seed}}},
                                    {"max_steps", 300}};
    support::write_text(root / (name + ".json"), request.dump());
    std::ostringstream o, e;
    const int code =
        run_cli({"run", "--config", WILDFIRE_REPO_CONFIG_03, "--request", (root / (name + ".json")).string(),
                 "--landscape", (root / "landscape").string(), "--out", out.string()},
                o, e);
    EXPECT_EQ(code, 0) << o.str() << e.str();
    return support::read_file(out / "burn_probability.tif");
}

}  // namespace

TEST(Determinism, SameSeedGivesByteIdenticalRaster) {
    const fs::path root = support::make_temp_dir("determinism");
    support::LandscapeSpec spec = support::synthetic_landscape(80, 80);
    spec.fuel[40 * 80 + 40] = 1;
    support::write_landscape(root / "landscape", spec);

    const std::string a = run_once(root, "a", 42);
    const std::string b = run_once(root, "b", 42);
    const std::string c = run_once(root, "c", 43);
    ASSERT_FALSE(a.empty());
    EXPECT_EQ(a, b);
    EXPECT_EQ(support::read_file(root / "a" / "arrival_time_mean.tif"),
              support::read_file(root / "b" / "arrival_time_mean.tif"));
    EXPECT_NE(a, c);  // a different seed changes the result
    std::error_code ec;
    fs::remove_all(root, ec);
}
