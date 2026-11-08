// SPDX-License-Identifier: GPL-3.0-or-later
//
// Landscape directory loading (docs/engine-interface.md, "Landscape directory").
//
//   <landscape>/manifest.json   schema_version, name, crs, cell_size_m, rows, cols, sources,
//                               checksums: { "elevation.tif": "<sha256 hex>",
//                                            "fuel.tif": "<sha256 hex>" }
//   <landscape>/elevation.tif   float32, metres
//   <landscape>/fuel.tif        uint8, fuel class codes
//
// Every problem is exit code 3 (landscape error). Unknown manifest fields are ignored, as the
// contract allows for manifests.

#pragma once

#include <cstdint>
#include <string>
#include <vector>

#include "wildfire/config.hpp"
#include "wildfire/geotiff.hpp"

namespace wildfire {

struct Landscape {
    int rows = 0;
    int cols = 0;
    double cell_size_m = 0.0;
    std::vector<double> elevation;     // metres, row-major
    std::vector<std::uint8_t> fuel;    // class codes, row-major
    GeoReference geo;                  // copied from elevation.tif, reused for the output raster
    std::string manifest_sha256;       // SHA-256 of manifest.json bytes ("landscape_sha256")
};

// Loads and checks the landscape. When verify_checksums is true, each raster's SHA-256 must
// match manifest.json. Fuel codes must be defined in the config.
Landscape load_landscape(const std::string& directory, const ModelConfig& config,
                         bool verify_checksums);

}  // namespace wildfire
