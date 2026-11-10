// SPDX-License-Identifier: GPL-3.0-or-later
//
// CLI exit codes (docs/engine-interface.md, "Exit codes") and run_manifest.json fields.

#include <gtest/gtest.h>

#include <algorithm>
#include <filesystem>
#include <nlohmann/json.hpp>
#include <sstream>
#include <stdexcept>

#include "test_landscape.hpp"
#include "wildfire/cli.hpp"
#include "wildfire/engine_cuda.hpp"
#include "wildfire/errors.hpp"
#include "wildfire/geotiff.hpp"

using namespace wildfire;
namespace fs = std::filesystem;
using nlohmann::json;

namespace {

class Cli : public ::testing::Test {
   protected:
    void SetUp() override {
        root_ = support::make_temp_dir("cli");
        landscape_ = root_ / "landscape";
        out_ = root_ / "out";
        fs::create_directories(out_);
        support::LandscapeSpec spec = support::synthetic_landscape(24, 32);
        spec.fuel[0] = 0;           // cell (0, 0) is non-burnable
        spec.fuel[5 * 32 + 7] = 1;  // cell (5, 7) is burnable
        support::write_landscape(landscape_, spec);
        request_ = json::parse(R"({
          "schema_version": 1,
          "ignition": { "row": 5, "col": 7 },
          "wind": { "speed_ms": 6.0, "toward_deg": 225.0 },
          "ensemble": { "size": 20, "seed": 42 },
          "max_steps": 100
        })");
    }
    void TearDown() override {
        std::error_code ec;
        fs::remove_all(root_, ec);
    }

    int run(std::vector<std::string> extra = {}, const EnsembleRunner& runner = run_ensemble_cpu,
            const EnsembleRunner& cuda_runner = run_ensemble_cuda) {
        support::write_text(root_ / "request.json", request_.dump());
        std::vector<std::string> args = {"run",
                                         "--config",
                                         WILDFIRE_REPO_CONFIG,
                                         "--request",
                                         (root_ / "request.json").string(),
                                         "--landscape",
                                         landscape_.string(),
                                         "--out",
                                         out_.string()};
        args.insert(args.end(), extra.begin(), extra.end());
        std::ostringstream out, err;
        const int code = run_cli(args, out, err, runner, cuda_runner);
        stdout_ = out.str();
        stderr_ = err.str();
        return code;
    }

    json summary() const { return json::parse(stdout_); }

    fs::path root_, landscape_, out_;
    json request_;
    std::string stdout_, stderr_;
};

}  // namespace

TEST_F(Cli, Exit0WritesOutputsAndSummary) {
    ASSERT_EQ(run(), 0) << stdout_ << stderr_;
    EXPECT_TRUE(fs::exists(out_ / "burn_probability.tif"));
    EXPECT_TRUE(fs::exists(out_ / "run_manifest.json"));
    EXPECT_EQ(summary()["status"], "succeeded");
    // Only the summary goes to stdout: exactly one line.
    EXPECT_EQ(std::count(stdout_.begin(), stdout_.end(), '\n'), 1);
    // Every stderr line is a JSON object.
    std::istringstream lines(stderr_);
    for (std::string line; std::getline(lines, line);) EXPECT_TRUE(json::parse(line).is_object()) << line;
}

TEST_F(Cli, RunManifestHasEveryContractField) {
    ASSERT_EQ(run(), 0) << stdout_;
    const json m = json::parse(support::read_file(out_ / "run_manifest.json"));
    for (const char* key :
         {"schema_version", "engine_version", "engine_commit", "device", "config_sha256", "landscape_sha256",
          "request", "ensemble_completed", "runtime_ms", "started_at"}) {
        EXPECT_TRUE(m.contains(key)) << key;
    }
    EXPECT_EQ(m["schema_version"], 1);
    EXPECT_EQ(m["device"], "cpu");
    EXPECT_EQ(m["engine_version"], "0.2.0");
    EXPECT_EQ(m["request"], request_);
    EXPECT_EQ(m["ensemble_completed"], 20);
    EXPECT_EQ(m["config_sha256"].get<std::string>().size(), 64u);
    EXPECT_EQ(m["landscape_sha256"].get<std::string>().size(), 64u);
    EXPECT_TRUE(m["runtime_ms"].is_number_integer());
    EXPECT_EQ(m["started_at"].get<std::string>().back(), 'Z');
}

TEST_F(Cli, Exit2InvalidRequest) {
    request_["unexpected"] = true;
    EXPECT_EQ(run(), 2);
    EXPECT_EQ(summary()["error"], "invalid_request");
}

TEST_F(Cli, Exit2IgnitionOutsideGridOrNotBurnable) {
    request_["ignition"]["row"] = 24;  // rows are 0..23
    EXPECT_EQ(run(), 2);
    request_["ignition"] = {{"row", 0}, {"col", 0}};  // non-burnable
    EXPECT_EQ(run(), 2);
}

TEST_F(Cli, Exit2BadConfigOrUsage) {
    support::write_text(root_ / "bad.yaml", "schema_version: 1\n");
    std::ostringstream out, err;
    EXPECT_EQ(run_cli({"run", "--config", (root_ / "bad.yaml").string(), "--request", "x", "--landscape",
                       landscape_.string(), "--out", out_.string()},
                      out, err),
              2);
    EXPECT_EQ(run({"--bogus", "1"}), 2);
    EXPECT_EQ(run_cli({"simulate"}, out, err), 2);
}

TEST_F(Cli, Exit2OutDirMustBeEmpty) {
    support::write_text(out_ / "leftover.txt", "x");
    EXPECT_EQ(run(), 2);
    EXPECT_EQ(support::read_file(out_ / "leftover.txt"), "x");  // nothing overwritten
}

TEST_F(Cli, Exit3MissingLandscape) {
    fs::remove_all(landscape_);
    EXPECT_EQ(run(), 3);
    EXPECT_EQ(summary()["error"], "landscape_error");
}

TEST_F(Cli, Exit3ChecksumMismatchUnlessNoVerify) {
    json m = json::parse(support::read_file(landscape_ / "manifest.json"));
    m["checksums"]["fuel.tif"] = std::string(64, '0');
    support::write_text(landscape_ / "manifest.json", m.dump());
    EXPECT_EQ(run(), 3);
    EXPECT_EQ(run({"--no-verify"}), 0) << stdout_;
}

TEST_F(Cli, Exit3SizeMismatchAndUnknownFuelClass) {
    json m = json::parse(support::read_file(landscape_ / "manifest.json"));
    m["rows"] = 25;
    support::write_text(landscape_ / "manifest.json", m.dump());
    EXPECT_EQ(run(), 3);

    support::LandscapeSpec spec = support::synthetic_landscape(24, 32);
    spec.fuel[5 * 32 + 7] = 1;
    spec.fuel[100] = 9;  // not defined in the config
    fs::remove_all(landscape_);
    support::write_landscape(landscape_, spec);
    EXPECT_EQ(run(), 3);
}

TEST_F(Cli, Exit3CorruptRaster) {
    support::write_text(landscape_ / "elevation.tif", "not a tiff");
    EXPECT_EQ(run({"--no-verify"}), 3);
}

TEST_F(Cli, Exit4Limits) {
    request_["ensemble"]["size"] = 2001;
    EXPECT_EQ(run(), 4);
    EXPECT_EQ(summary()["error"], "limit_exceeded");
    request_["ensemble"]["size"] = 20;
    request_["max_steps"] = 1001;
    EXPECT_EQ(run(), 4);
    request_["max_steps"] = 100;
    EXPECT_EQ(run({"--max-cells", "100"}), 4);  // grid is 24 x 32 = 768 cells
    EXPECT_EQ(run({"--max-ensemble", "10"}), 4);
}

TEST_F(Cli, Exit5InternalError) {
    const EnsembleRunner throwing = [](const ModelConfig&, const Landscape&,
                                       const Request&) -> EnsembleResult {
        throw std::runtime_error("simulated device failure");
    };
    EXPECT_EQ(run({}, throwing), 5);
    EXPECT_EQ(summary()["error"], "engine_error");

    const EnsembleRunner incomplete = [](const ModelConfig&, const Landscape&, const Request&) {
        return EnsembleResult{};
    };
    EXPECT_EQ(run({}, incomplete), 5);
}

// ---- --device (T-005) -----------------------------------------------------------------------

TEST_F(Cli, DeviceDefaultsToCpu) {
    ASSERT_EQ(run(), 0) << stdout_;
    EXPECT_EQ(json::parse(support::read_file(out_ / "run_manifest.json"))["device"], "cpu");
}

TEST_F(Cli, UnknownDeviceIsExit2) {
    EXPECT_EQ(run({"--device", "tpu"}), 2);
    EXPECT_EQ(summary()["error"], "invalid_request");
}

TEST_F(Cli, DeviceCudaUsesTheCudaRunnerAndRecordsItsName) {
    bool cpu_called = false;
    const EnsembleRunner cpu = [&](const ModelConfig& c, const Landscape& l, const Request& r) {
        cpu_called = true;
        return run_ensemble_cpu(c, l, r);
    };
    const EnsembleRunner fake_cuda = [](const ModelConfig& c, const Landscape& l, const Request& r) {
        EnsembleResult result = run_ensemble_cpu(c, l, r);
        result.device = "cuda:Fake GPU";
        return result;
    };
    ASSERT_EQ(run({"--device", "cuda"}, cpu, fake_cuda), 0) << stdout_;
    EXPECT_FALSE(cpu_called);
    EXPECT_EQ(json::parse(support::read_file(out_ / "run_manifest.json"))["device"], "cuda:Fake GPU");
}

TEST_F(Cli, CudaFailureIsExit5WithAClearMessage) {
    const EnsembleRunner failing = [](const ModelConfig&, const Landscape&,
                                      const Request&) -> EnsembleResult {
        fail(ExitCode::kInternalError, "cuda: no CUDA device found");
    };
    EXPECT_EQ(run({"--device", "cuda"}, run_ensemble_cpu, failing), 5);
    EXPECT_EQ(summary()["error"], "engine_error");
    EXPECT_NE(summary()["message"].get<std::string>().find("no CUDA device"), std::string::npos);
    EXPECT_FALSE(std::filesystem::exists(out_ / "burn_probability.tif"));
}

#ifndef WILDFIRE_HAVE_CUDA
TEST_F(Cli, DeviceCudaWithoutCudaBuildFailsCleanly) {
    // The real CUDA runner of a build with WILDFIRE_ENABLE_CUDA=OFF.
    EXPECT_EQ(run({"--device", "cuda"}), 5);
    EXPECT_EQ(summary()["error"], "engine_error");
    EXPECT_NE(summary()["message"].get<std::string>().find("WILDFIRE_ENABLE_CUDA"), std::string::npos);
}
#endif

TEST_F(Cli, ArrivalRasterHasLandscapeGridAndNoData) {
    ASSERT_EQ(run(), 0) << stdout_ << stderr_;
    const auto bytes = support::read_file(out_ / "arrival_time_mean.tif");
    const auto arrival = decode_geotiff(std::vector<std::uint8_t>(bytes.begin(), bytes.end()));
    const auto elevation_bytes = support::read_file(landscape_ / "elevation.tif");
    const auto elevation =
        decode_geotiff(std::vector<std::uint8_t>(elevation_bytes.begin(), elevation_bytes.end()));
    EXPECT_EQ(arrival.type, SampleType::kFloat32);
    EXPECT_EQ(arrival.rows, 24);
    EXPECT_EQ(arrival.cols, 32);
    EXPECT_EQ(arrival.geo.pixel_scale, elevation.geo.pixel_scale);
    EXPECT_EQ(arrival.geo.tiepoint, elevation.geo.tiepoint);
    EXPECT_EQ(arrival.geo.geo_keys, elevation.geo.geo_keys);
    EXPECT_EQ(arrival.geo.geo_doubles, elevation.geo.geo_doubles);
    EXPECT_EQ(arrival.geo.geo_ascii, elevation.geo.geo_ascii);
    EXPECT_EQ(arrival.nodata_ascii, "-1");
    EXPECT_EQ(arrival.f32[0], -1.0f);
    EXPECT_EQ(arrival.f32[5 * 32 + 7], 0.0f);
    const auto manifest = json::parse(support::read_file(out_ / "run_manifest.json"));
    EXPECT_EQ(manifest["outputs"], json::array({"burn_probability.tif", "arrival_time_mean.tif"}));
    EXPECT_EQ(manifest["schema_version"], 1);
}

TEST_F(Cli, MissingArrivalSumsIsExit5BeforeWritingOutputs) {
    const EnsembleRunner malformed = [](const ModelConfig& c, const Landscape& l, const Request& r) {
        auto res = run_ensemble_cpu(c, l, r);
        res.arrival_step_sums.clear();
        return res;
    };
    EXPECT_EQ(run({}, malformed), 5);
    EXPECT_EQ(summary()["error"], "engine_error");
    EXPECT_TRUE(fs::is_empty(out_));
}
