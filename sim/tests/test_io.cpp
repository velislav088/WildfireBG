// SPDX-License-Identifier: GPL-3.0-or-later
//
// SHA-256 and the minimal GeoTIFF reader and writer (ADR-0012).

#include <gtest/gtest.h>

#include <stdexcept>
#include <string>

#include "wildfire/geotiff.hpp"
#include "wildfire/sha256.hpp"

using namespace wildfire;

TEST(Sha256, KnownVectors) {
    EXPECT_EQ(sha256_hex(std::string("")), "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855");
    EXPECT_EQ(sha256_hex(std::string("abc")), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");
    EXPECT_EQ(sha256_hex(std::string(1000, 'a')), "41edece42d63e8d9bf515a9ba6932e1c20cbc9f5a5d134645adb5db1b9737ea3");
    // 56 bytes: padding needs a second block.
    EXPECT_EQ(sha256_hex(std::string("abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq")),
              "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1");
}

namespace {
Raster sample_float() {
    Raster r;
    r.rows = 3;
    r.cols = 5;
    r.type = SampleType::kFloat32;
    for (int i = 0; i < 15; ++i) r.f32.push_back(static_cast<float>(i) * 0.25f - 1.0f);
    r.geo.pixel_scale = {30.0, 30.0, 0.0};
    r.geo.tiepoint = {0, 0, 0, 500000.0, 4650000.0, 0};
    r.geo.geo_keys = {1, 1, 0, 1, 3072, 0, 1, 32635};
    r.geo.geo_ascii = "WGS 84 / UTM zone 35N|";
    r.geo.geo_ascii.push_back('\0');
    return r;
}
}  // namespace

TEST(GeoTiff, Float32RoundTrip) {
    const Raster in = sample_float();
    const Raster out = decode_geotiff(encode_geotiff(in));
    EXPECT_EQ(out.rows, 3);
    EXPECT_EQ(out.cols, 5);
    EXPECT_EQ(out.type, SampleType::kFloat32);
    EXPECT_EQ(out.f32, in.f32);
    EXPECT_EQ(out.geo.pixel_scale, in.geo.pixel_scale);
    EXPECT_EQ(out.geo.tiepoint, in.geo.tiepoint);
    EXPECT_EQ(out.geo.geo_keys, in.geo.geo_keys);
    EXPECT_EQ(out.geo.geo_ascii, in.geo.geo_ascii);
}

TEST(GeoTiff, UInt8RoundTripWithOddSize) {
    Raster in;
    in.rows = 3;
    in.cols = 3;  // 9 bytes of data: exercises IFD word alignment
    in.type = SampleType::kUInt8;
    in.u8 = {0, 1, 2, 3, 4, 0, 1, 2, 3};
    const Raster out = decode_geotiff(encode_geotiff(in));
    EXPECT_EQ(out.type, SampleType::kUInt8);
    EXPECT_EQ(out.u8, in.u8);
}

TEST(GeoTiff, EncodingIsByteIdentical) {
    EXPECT_EQ(encode_geotiff(sample_float()), encode_geotiff(sample_float()));
}

namespace {
// Finds the IFD entry for `tag` and overwrites its first SHORT value.
void patch_short_tag(std::vector<std::uint8_t>& b, std::uint16_t tag, std::uint16_t value) {
    const std::size_t ifd = b[4] | (b[5] << 8) | (b[6] << 16) | (static_cast<std::size_t>(b[7]) << 24);
    const std::size_t n = b[ifd] | (b[ifd + 1] << 8);
    for (std::size_t i = 0; i < n; ++i) {
        const std::size_t e = ifd + 2 + 12 * i;
        if ((b[e] | (b[e + 1] << 8)) == tag) {
            b[e + 8] = static_cast<std::uint8_t>(value);
            b[e + 9] = static_cast<std::uint8_t>(value >> 8);
            return;
        }
    }
    FAIL() << "tag not found";
}
}  // namespace

TEST(GeoTiff, RejectsOutsideSubset) {
    auto compressed = encode_geotiff(sample_float());
    patch_short_tag(compressed, 259, 5);  // LZW
    EXPECT_THROW(decode_geotiff(compressed), std::runtime_error);

    auto two_bands = encode_geotiff(sample_float());
    patch_short_tag(two_bands, 277, 2);
    EXPECT_THROW(decode_geotiff(two_bands), std::runtime_error);

    auto int_samples = encode_geotiff(sample_float());
    patch_short_tag(int_samples, 339, 2);  // signed integer
    EXPECT_THROW(decode_geotiff(int_samples), std::runtime_error);

    auto big_endian = encode_geotiff(sample_float());
    big_endian[0] = big_endian[1] = 'M';
    EXPECT_THROW(decode_geotiff(big_endian), std::runtime_error);

    auto truncated = encode_geotiff(sample_float());
    truncated.resize(40);
    EXPECT_THROW(decode_geotiff(truncated), std::runtime_error);

    EXPECT_THROW(decode_geotiff({}), std::runtime_error);
}
