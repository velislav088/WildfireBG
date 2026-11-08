// SPDX-License-Identifier: GPL-3.0-or-later

#include "test_landscape.hpp"

#include <atomic>
#include <cmath>
#include <fstream>
#include <iterator>
#include <random>
#include <stdexcept>

#include <nlohmann/json.hpp>

#include "wildfire/geotiff.hpp"
#include "wildfire/sha256.hpp"

namespace wildfire::support {

namespace fs = std::filesystem;

void write_text(const fs::path& path, const std::string& text) {
    std::ofstream o(path, std::ios::binary | std::ios::trunc);
    o << text;
    if (!o) throw std::runtime_error("cannot write " + path.string());
}

std::string read_file(const fs::path& path) {
    std::ifstream in(path, std::ios::binary);
    if (!in) throw std::runtime_error("cannot read " + path.string());
    return std::string(std::istreambuf_iterator<char>(in), std::istreambuf_iterator<char>());
}

fs::path make_temp_dir(const std::string& prefix) {
    // Test-only naming: randomness here never touches engine results.
    static std::random_device device;
    static std::atomic<int> counter{0};
    for (int attempt = 0; attempt < 1000; ++attempt) {
        const fs::path p = fs::temp_directory_path() /
                           ("wildfire-" + prefix + "-" + std::to_string(device()) + "-" + std::to_string(counter++));
        if (fs::create_directories(p)) return p;
    }
    throw std::runtime_error("cannot create temp dir");
}

void write_landscape(const fs::path& dir, const LandscapeSpec& spec) {
    fs::create_directories(dir);
    const std::size_t cells = static_cast<std::size_t>(spec.rows) * static_cast<std::size_t>(spec.cols);
    GeoReference geo;
    geo.pixel_scale = {spec.cell_size_m, spec.cell_size_m, 0.0};
    geo.tiepoint = {0.0, 0.0, 0.0, 500000.0, 4650000.0, 0.0};
    // GeoKeyDirectory: version 1.1.0, 3 keys: GTModelType=Projected(1),
    // GTRasterType=PixelIsArea(1), ProjectedCSType=EPSG:32635 (WGS 84 / UTM 35N).
    geo.geo_keys = {1, 1, 0, 3, 1024, 0, 1, 1, 1025, 0, 1, 1, 3072, 0, 1, 32635};

    Raster e;
    e.rows = spec.rows;
    e.cols = spec.cols;
    e.type = SampleType::kFloat32;
    e.f32 = spec.elevation.empty() ? std::vector<float>(cells, 100.0f) : spec.elevation;
    e.geo = geo;
    Raster f;
    f.rows = spec.rows;
    f.cols = spec.cols;
    f.type = SampleType::kUInt8;
    f.u8 = spec.fuel.empty() ? std::vector<std::uint8_t>(cells, 1) : spec.fuel;
    f.geo = geo;

    const auto e_bytes = encode_geotiff(e);
    const auto f_bytes = encode_geotiff(f);
    write_text(dir / "elevation.tif", std::string(e_bytes.begin(), e_bytes.end()));
    write_text(dir / "fuel.tif", std::string(f_bytes.begin(), f_bytes.end()));

    nlohmann::ordered_json m;
    m["schema_version"] = 1;
    m["name"] = "test";
    m["crs"] = "EPSG:32635";
    m["cell_size_m"] = spec.cell_size_m;
    m["rows"] = spec.rows;
    m["cols"] = spec.cols;
    m["sources"] = {"synthetic"};
    m["checksums"] = {{"elevation.tif", sha256_hex(e_bytes)}, {"fuel.tif", sha256_hex(f_bytes)}};
    write_text(dir / "manifest.json", m.dump(2) + "\n");
}

LandscapeSpec synthetic_landscape(int rows, int cols) {
    LandscapeSpec s;
    s.rows = rows;
    s.cols = cols;
    s.elevation.resize(static_cast<std::size_t>(rows) * static_cast<std::size_t>(cols));
    s.fuel.resize(s.elevation.size());
    for (int r = 0; r < rows; ++r) {
        for (int c = 0; c < cols; ++c) {
            const double x = static_cast<double>(c) / cols;
            const double y = static_cast<double>(r) / rows;
            const double h = 300.0 + 150.0 * std::sin(6.1 * x + 1.3) * std::cos(4.7 * y + 0.4) +
                             100.0 * std::sin(13.0 * x + 9.0 * y) + 40.0 * std::cos(29.0 * y - 17.0 * x);
            const double patch = std::sin(23.0 * x + 2.0) * std::sin(19.0 * y + 1.0);
            std::uint8_t fuel;
            if (h < 180.0) fuel = 4;                 // valley cropland
            else if (patch > 0.75) fuel = 0;         // rock outcrops
            else if (h > 470.0) fuel = 1;            // high grass
            else if (patch > 0.1) fuel = 3;          // forest
            else if (patch > -0.4) fuel = 2;         // shrub
            else fuel = 1;                           // grass
            const std::size_t i = static_cast<std::size_t>(r) * static_cast<std::size_t>(cols) +
                                  static_cast<std::size_t>(c);
            s.elevation[i] = static_cast<float>(h);
            s.fuel[i] = fuel;
        }
    }
    return s;
}

}  // namespace wildfire::support
