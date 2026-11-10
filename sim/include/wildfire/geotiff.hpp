// SPDX-License-Identifier: GPL-3.0-or-later
//
// Minimal GeoTIFF reader and writer (ADR-0012).
//
// Supported subset, and nothing else:
//   - classic TIFF, little-endian ("II", magic 42), first image only
//   - one band (SamplesPerPixel 1), PlanarConfiguration 1, uncompressed (Compression 1)
//   - strips (any RowsPerStrip); tiled images are rejected
//   - float32 (BitsPerSample 32, SampleFormat 3) or uint8 (BitsPerSample 8, SampleFormat 1)
//   - georeferencing tags ModelPixelScale (33550), ModelTiepoint (33922),
//     GeoKeyDirectory (34735), GeoDoubleParams (34736) and GeoAsciiParams (34737) are kept
//     as raw values so an output raster can carry exactly the input's georeferencing.
//   - optional GDAL_NODATA (42113, ASCII), absent by default
//
// The writer always produces one strip, tags in ascending order, and no timestamps, so the
// same raster and georeferencing always give byte-identical files.

#pragma once

#include <cstdint>
#include <string>
#include <vector>

namespace wildfire {

enum class SampleType { kFloat32, kUInt8 };

struct GeoReference {
    std::vector<double> pixel_scale;      // tag 33550, empty if absent
    std::vector<double> tiepoint;         // tag 33922
    std::vector<std::uint16_t> geo_keys;  // tag 34735
    std::vector<double> geo_doubles;      // tag 34736
    std::string geo_ascii;                // tag 34737, including the trailing NUL if present
};

struct Raster {
    int rows = 0;
    int cols = 0;
    SampleType type = SampleType::kFloat32;
    std::vector<float> f32;        // filled when type == kFloat32, row-major
    std::vector<std::uint8_t> u8;  // filled when type == kUInt8, row-major
    GeoReference geo;
    std::string nodata_ascii;  // optional GDAL_NODATA (42113), without trailing NUL
};

// Throws std::runtime_error with a reason when the bytes are outside the subset.
Raster decode_geotiff(const std::vector<std::uint8_t>& bytes);

// Encodes a raster. Throws std::runtime_error if the raster is inconsistent.
std::vector<std::uint8_t> encode_geotiff(const Raster& raster);

}  // namespace wildfire
