// SPDX-License-Identifier: GPL-3.0-or-later
//
// Landscape loading and consistency checks. Every failure is exit code 3.

#include "wildfire/landscape.hpp"

#include <cctype>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iterator>

#include <nlohmann/json.hpp>

#include "wildfire/errors.hpp"
#include "wildfire/sha256.hpp"

namespace wildfire {
namespace {

namespace fs = std::filesystem;
using nlohmann::json;

[[noreturn]] void bad(const std::string& why) { fail(ExitCode::kLandscapeError, "landscape: " + why); }

std::vector<std::uint8_t> read_file(const fs::path& path) {
    std::ifstream in(path, std::ios::binary);
    if (!in) bad("cannot read " + path.filename().string());
    return std::vector<std::uint8_t>(std::istreambuf_iterator<char>(in), std::istreambuf_iterator<char>());
}

std::int64_t positive_int(const json& m, const char* key) {
    auto it = m.find(key);
    if (it == m.end() || !it->is_number_integer() || it->get<std::int64_t>() <= 0 ||
        it->get<std::int64_t>() > (1 << 20)) {
        bad(std::string("manifest.json: '") + key + "' must be a positive integer");
    }
    return it->get<std::int64_t>();
}

std::string checksum_for(const json& m, const char* file) {
    auto c = m.find("checksums");
    if (c == m.end() || !c->is_object()) bad("manifest.json: 'checksums' must be an object");
    auto it = c->find(file);
    if (it == c->end() || !it->is_string()) bad(std::string("manifest.json: missing checksum for ") + file);
    std::string hex = it->get<std::string>();
    for (char& ch : hex) ch = static_cast<char>(std::tolower(static_cast<unsigned char>(ch)));
    return hex;
}

}  // namespace

Landscape load_landscape(const std::string& directory, const ModelConfig& config, bool verify_checksums) {
    const fs::path dir(directory);
    std::error_code ec;
    if (!fs::is_directory(dir, ec)) bad("directory not found: " + directory);

    const std::vector<std::uint8_t> manifest_bytes = read_file(dir / "manifest.json");
    json m;
    try {
        m = json::parse(manifest_bytes.begin(), manifest_bytes.end());
    } catch (const json::parse_error& e) {
        bad(std::string("manifest.json is not valid JSON: ") + e.what());
    }
    if (!m.is_object()) bad("manifest.json must be an object");
    auto version = m.find("schema_version");
    if (version == m.end() || !version->is_number_integer() || version->get<std::int64_t>() != 1) {
        bad("manifest.json: schema_version must be 1");
    }

    Landscape l;
    l.manifest_sha256 = sha256_hex(manifest_bytes);
    l.rows = static_cast<int>(positive_int(m, "rows"));
    l.cols = static_cast<int>(positive_int(m, "cols"));
    auto cell = m.find("cell_size_m");
    if (cell == m.end() || !cell->is_number() || !(cell->get<double>() > 0.0) ||
        !std::isfinite(cell->get<double>())) {
        bad("manifest.json: 'cell_size_m' must be a positive number");
    }
    l.cell_size_m = cell->get<double>();

    const fs::path elevation_path = dir / "elevation.tif";
    const fs::path fuel_path = dir / "fuel.tif";
    const std::vector<std::uint8_t> elevation_bytes = read_file(elevation_path);
    const std::vector<std::uint8_t> fuel_bytes = read_file(fuel_path);
    if (verify_checksums) {
        if (sha256_hex(elevation_bytes) != checksum_for(m, "elevation.tif")) bad("elevation.tif checksum does not match manifest.json");
        if (sha256_hex(fuel_bytes) != checksum_for(m, "fuel.tif")) bad("fuel.tif checksum does not match manifest.json");
    }

    Raster elevation;
    Raster fuel;
    try {
        elevation = decode_geotiff(elevation_bytes);
        fuel = decode_geotiff(fuel_bytes);
    } catch (const std::exception& e) {
        bad(e.what());
    }
    if (elevation.type != SampleType::kFloat32) bad("elevation.tif must be float32");
    if (fuel.type != SampleType::kUInt8) bad("fuel.tif must be uint8");
    if (elevation.rows != l.rows || elevation.cols != l.cols) bad("elevation.tif size does not match manifest.json");
    if (fuel.rows != l.rows || fuel.cols != l.cols) bad("fuel.tif size does not match manifest.json");
    for (const Raster* r : {&elevation, &fuel}) {
        const auto& scale = r->geo.pixel_scale;
        if (scale.size() >= 2 && (std::fabs(scale[0] - l.cell_size_m) > 1e-9 * l.cell_size_m ||
                                  std::fabs(scale[1] - l.cell_size_m) > 1e-9 * l.cell_size_m)) {
            bad("raster pixel size does not match cell_size_m in manifest.json");
        }
    }

    l.elevation.resize(elevation.f32.size());
    for (std::size_t i = 0; i < elevation.f32.size(); ++i) {
        if (!std::isfinite(elevation.f32[i])) bad("elevation.tif contains a non-finite value");
        l.elevation[i] = static_cast<double>(elevation.f32[i]);
    }
    for (std::uint8_t code : fuel.u8) {
        if (!config.fuel_classes[code].defined) {
            bad("fuel.tif contains class " + std::to_string(code) + ", which the config does not define");
        }
    }
    l.fuel = std::move(fuel.u8);
    l.geo = std::move(elevation.geo);
    return l;
}

}  // namespace wildfire
