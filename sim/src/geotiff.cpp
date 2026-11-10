// SPDX-License-Identifier: GPL-3.0-or-later
//
// Minimal GeoTIFF reader and writer. See wildfire/geotiff.hpp for the supported subset.

#include "wildfire/geotiff.hpp"

#include <algorithm>
#include <cstring>
#include <map>
#include <stdexcept>

namespace wildfire {
namespace {

// TIFF tag numbers.
constexpr std::uint16_t kImageWidth = 256;
constexpr std::uint16_t kImageLength = 257;
constexpr std::uint16_t kBitsPerSample = 258;
constexpr std::uint16_t kCompression = 259;
constexpr std::uint16_t kPhotometric = 262;
constexpr std::uint16_t kStripOffsets = 273;
constexpr std::uint16_t kSamplesPerPixel = 277;
constexpr std::uint16_t kRowsPerStrip = 278;
constexpr std::uint16_t kStripByteCounts = 279;
constexpr std::uint16_t kPlanarConfig = 284;
constexpr std::uint16_t kTileWidth = 322;
constexpr std::uint16_t kSampleFormat = 339;
constexpr std::uint16_t kModelPixelScale = 33550;
constexpr std::uint16_t kModelTiepoint = 33922;
constexpr std::uint16_t kGeoKeyDirectory = 34735;
constexpr std::uint16_t kGeoDoubleParams = 34736;
constexpr std::uint16_t kGeoAsciiParams = 34737;
constexpr std::uint16_t kGdalNoData = 42113;

// TIFF field types.
constexpr std::uint16_t kTypeByte = 1;
constexpr std::uint16_t kTypeAscii = 2;
constexpr std::uint16_t kTypeShort = 3;
constexpr std::uint16_t kTypeLong = 4;
constexpr std::uint16_t kTypeDouble = 12;

std::size_t type_size(std::uint16_t type) {
    switch (type) {
        case kTypeByte:
        case kTypeAscii:
            return 1;
        case kTypeShort:
            return 2;
        case kTypeLong:
            return 4;
        case kTypeDouble:
            return 8;
        default:
            return 0;
    }
}

[[noreturn]] void bad(const std::string& why) { throw std::runtime_error("GeoTIFF: " + why); }

class Reader {
   public:
    explicit Reader(const std::vector<std::uint8_t>& b) : b_(b) {}

    std::uint64_t u(std::size_t offset, std::size_t width) const {
        if (offset > b_.size() || width > b_.size() - offset) bad("read past end of file");
        std::uint64_t v = 0;
        for (std::size_t i = 0; i < width; ++i) v |= static_cast<std::uint64_t>(b_[offset + i]) << (8 * i);
        return v;
    }
    std::uint16_t u16(std::size_t o) const { return static_cast<std::uint16_t>(u(o, 2)); }
    std::uint32_t u32(std::size_t o) const { return static_cast<std::uint32_t>(u(o, 4)); }
    double f64(std::size_t o) const {
        const std::uint64_t bits = u(o, 8);
        double d;
        std::memcpy(&d, &bits, sizeof d);
        return d;
    }
    float f32(std::size_t o) const {
        const std::uint32_t bits = u32(o);
        float f;
        std::memcpy(&f, &bits, sizeof f);
        return f;
    }
    std::size_t size() const { return b_.size(); }
    std::uint8_t at(std::size_t o) const { return b_[o]; }

   private:
    const std::vector<std::uint8_t>& b_;
};

struct Entry {
    std::uint16_t type = 0;
    std::uint32_t count = 0;
    std::size_t value_offset = 0;  // absolute offset of the first value
};

std::vector<std::uint64_t> integers(const Reader& r, const Entry& e) {
    std::vector<std::uint64_t> out;
    const std::size_t w = type_size(e.type);
    if (e.type != kTypeByte && e.type != kTypeShort && e.type != kTypeLong) bad("expected an integer tag");
    out.reserve(e.count);
    for (std::uint32_t i = 0; i < e.count; ++i) out.push_back(r.u(e.value_offset + i * w, w));
    return out;
}

std::vector<double> doubles(const Reader& r, const Entry& e) {
    if (e.type != kTypeDouble) bad("expected a DOUBLE tag");
    std::vector<double> out;
    for (std::uint32_t i = 0; i < e.count; ++i) out.push_back(r.f64(e.value_offset + i * 8u));
    return out;
}

std::uint64_t single(const Reader& r, const std::map<std::uint16_t, Entry>& tags, std::uint16_t tag,
                     std::uint64_t fallback, bool required) {
    auto it = tags.find(tag);
    if (it == tags.end()) {
        if (required) bad("missing required tag " + std::to_string(tag));
        return fallback;
    }
    const auto v = integers(r, it->second);
    if (v.empty()) bad("empty tag " + std::to_string(tag));
    for (auto x : v) {
        if (x != v[0]) bad("per-sample values differ in tag " + std::to_string(tag));
    }
    return v[0];
}

// ---- Writer helpers ----------------------------------------------------------------------

void put(std::vector<std::uint8_t>& b, std::uint64_t v, std::size_t width) {
    for (std::size_t i = 0; i < width; ++i) b.push_back(static_cast<std::uint8_t>(v >> (8 * i)));
}
void put_at(std::vector<std::uint8_t>& b, std::size_t offset, std::uint64_t v, std::size_t width) {
    for (std::size_t i = 0; i < width; ++i) b[offset + i] = static_cast<std::uint8_t>(v >> (8 * i));
}

struct OutTag {
    std::uint16_t tag;
    std::uint16_t type;
    std::uint32_t count;
    std::vector<std::uint8_t> payload;  // little-endian values
};

OutTag make_ints(std::uint16_t tag, std::uint16_t type, const std::vector<std::uint64_t>& values) {
    OutTag t{tag, type, static_cast<std::uint32_t>(values.size()), {}};
    for (auto v : values) put(t.payload, v, type_size(type));
    return t;
}

OutTag make_doubles(std::uint16_t tag, const std::vector<double>& values) {
    OutTag t{tag, kTypeDouble, static_cast<std::uint32_t>(values.size()), {}};
    for (double d : values) {
        std::uint64_t bits;
        std::memcpy(&bits, &d, sizeof bits);
        put(t.payload, bits, 8);
    }
    return t;
}

}  // namespace

Raster decode_geotiff(const std::vector<std::uint8_t>& bytes) {
    const Reader r(bytes);
    if (bytes.size() < 8) bad("file too short");
    if (bytes[0] != 'I' || bytes[1] != 'I') bad("only little-endian (II) TIFF is supported");
    const std::uint16_t magic = r.u16(2);
    if (magic == 43) bad("BigTIFF is not supported");
    if (magic != 42) bad("not a TIFF file");

    const std::size_t ifd = r.u32(4);
    const std::uint16_t n = r.u16(ifd);
    std::map<std::uint16_t, Entry> tags;
    for (std::uint16_t i = 0; i < n; ++i) {
        const std::size_t e = ifd + 2 + 12u * i;
        Entry entry;
        const std::uint16_t tag = r.u16(e);
        entry.type = r.u16(e + 2);
        entry.count = r.u32(e + 4);
        const std::size_t w = type_size(entry.type);
        if (w == 0) continue;  // a type outside the subset; only fatal if the tag is needed
        const std::uint64_t total = static_cast<std::uint64_t>(w) * entry.count;
        entry.value_offset = total <= 4 ? e + 8 : r.u32(e + 8);
        if (entry.value_offset + total > bytes.size())
            bad("tag " + std::to_string(tag) + " points past end of file");
        tags[tag] = entry;
    }

    if (tags.count(kTileWidth)) bad("tiled TIFF is not supported");
    if (single(r, tags, kCompression, 1, false) != 1) bad("compressed TIFF is not supported");
    if (single(r, tags, kSamplesPerPixel, 1, false) != 1) bad("only one band is supported");
    if (single(r, tags, kPlanarConfig, 1, false) != 1) bad("only PlanarConfiguration 1 is supported");

    Raster out;
    const std::uint64_t width = single(r, tags, kImageWidth, 0, true);
    const std::uint64_t height = single(r, tags, kImageLength, 0, true);
    if (width == 0 || height == 0 || width > 1u << 20 || height > 1u << 20) bad("invalid image size");
    out.cols = static_cast<int>(width);
    out.rows = static_cast<int>(height);

    const std::uint64_t bits = single(r, tags, kBitsPerSample, 1, true);
    const std::uint64_t format = single(r, tags, kSampleFormat, 1, false);
    std::size_t sample_bytes = 0;
    if (bits == 32 && format == 3) {
        out.type = SampleType::kFloat32;
        sample_bytes = 4;
    } else if (bits == 8 && format == 1) {
        out.type = SampleType::kUInt8;
        sample_bytes = 1;
    } else {
        bad("only float32 and uint8 samples are supported");
    }

    auto offsets_it = tags.find(kStripOffsets);
    auto counts_it = tags.find(kStripByteCounts);
    if (offsets_it == tags.end() || counts_it == tags.end()) bad("missing strip tags");
    const auto offsets = integers(r, offsets_it->second);
    const auto counts = integers(r, counts_it->second);
    const std::uint64_t rows_per_strip =
        std::min<std::uint64_t>(single(r, tags, kRowsPerStrip, height, false), height);
    if (rows_per_strip == 0) bad("RowsPerStrip is 0");
    const std::uint64_t strips = (height + rows_per_strip - 1) / rows_per_strip;
    if (offsets.size() != strips || counts.size() != strips) bad("strip count does not match image size");

    const std::size_t pixels = static_cast<std::size_t>(width * height);
    std::vector<std::uint8_t> data;
    data.reserve(pixels * sample_bytes);
    for (std::size_t s = 0; s < strips; ++s) {
        const std::uint64_t strip_rows = std::min(rows_per_strip, height - s * rows_per_strip);
        const std::uint64_t expected = strip_rows * width * sample_bytes;
        if (counts[s] < expected) bad("strip is shorter than its rows");
        if (offsets[s] + expected > bytes.size()) bad("strip points past end of file");
        data.insert(data.end(), bytes.begin() + static_cast<std::ptrdiff_t>(offsets[s]),
                    bytes.begin() + static_cast<std::ptrdiff_t>(offsets[s] + expected));
    }

    if (out.type == SampleType::kFloat32) {
        out.f32.resize(pixels);
        for (std::size_t i = 0; i < pixels; ++i) {
            const std::uint32_t v = static_cast<std::uint32_t>(data[4 * i]) |
                                    (static_cast<std::uint32_t>(data[4 * i + 1]) << 8) |
                                    (static_cast<std::uint32_t>(data[4 * i + 2]) << 16) |
                                    (static_cast<std::uint32_t>(data[4 * i + 3]) << 24);
            std::memcpy(&out.f32[i], &v, sizeof v);
        }
    } else {
        out.u8 = std::move(data);
    }

    if (auto it = tags.find(kModelPixelScale); it != tags.end()) out.geo.pixel_scale = doubles(r, it->second);
    if (auto it = tags.find(kModelTiepoint); it != tags.end()) out.geo.tiepoint = doubles(r, it->second);
    if (auto it = tags.find(kGeoDoubleParams); it != tags.end()) out.geo.geo_doubles = doubles(r, it->second);
    if (auto it = tags.find(kGeoKeyDirectory); it != tags.end()) {
        for (auto v : integers(r, it->second)) out.geo.geo_keys.push_back(static_cast<std::uint16_t>(v));
    }
    if (auto it = tags.find(kGeoAsciiParams); it != tags.end()) {
        if (it->second.type != kTypeAscii) bad("GeoAsciiParams must be ASCII");
        for (std::uint32_t i = 0; i < it->second.count; ++i) {
            out.geo.geo_ascii.push_back(static_cast<char>(r.at(it->second.value_offset + i)));
        }
    }
    if (auto it = tags.find(kGdalNoData); it != tags.end()) {
        if (it->second.type != kTypeAscii) bad("GDAL_NODATA must be ASCII");
        for (std::uint32_t i = 0; i < it->second.count; ++i) {
            const char c = static_cast<char>(r.at(it->second.value_offset + i));
            if (c == '\0') break;
            out.nodata_ascii.push_back(c);
        }
    }
    return out;
}

std::vector<std::uint8_t> encode_geotiff(const Raster& raster) {
    if (raster.rows <= 0 || raster.cols <= 0) throw std::runtime_error("GeoTIFF: empty raster");
    const std::size_t pixels = static_cast<std::size_t>(raster.rows) * static_cast<std::size_t>(raster.cols);
    const bool is_float = raster.type == SampleType::kFloat32;
    if ((is_float && raster.f32.size() != pixels) || (!is_float && raster.u8.size() != pixels)) {
        throw std::runtime_error("GeoTIFF: pixel buffer does not match rows * cols");
    }
    const std::size_t sample_bytes = is_float ? 4 : 1;

    // Layout: 8-byte header, pixel data, then the IFD, then out-of-line tag values.
    std::vector<std::uint8_t> b;
    b.reserve(8 + pixels * sample_bytes + 512);
    b.push_back('I');
    b.push_back('I');
    put(b, 42, 2);
    put(b, 0, 4);  // IFD offset, patched below
    const std::size_t data_offset = b.size();
    if (is_float) {
        for (float f : raster.f32) {
            std::uint32_t bits;
            std::memcpy(&bits, &f, sizeof bits);
            put(b, bits, 4);
        }
    } else {
        b.insert(b.end(), raster.u8.begin(), raster.u8.end());
    }
    if (b.size() % 2) b.push_back(0);  // word alignment for the IFD

    const auto rows = static_cast<std::uint64_t>(raster.rows);
    const auto cols = static_cast<std::uint64_t>(raster.cols);
    std::vector<OutTag> tags;
    tags.push_back(make_ints(kImageWidth, kTypeLong, {cols}));
    tags.push_back(make_ints(kImageLength, kTypeLong, {rows}));
    tags.push_back(make_ints(kBitsPerSample, kTypeShort, {is_float ? 32u : 8u}));
    tags.push_back(make_ints(kCompression, kTypeShort, {1}));
    tags.push_back(make_ints(kPhotometric, kTypeShort, {1}));  // BlackIsZero
    tags.push_back(make_ints(kStripOffsets, kTypeLong, {data_offset}));
    tags.push_back(make_ints(kSamplesPerPixel, kTypeShort, {1}));
    tags.push_back(make_ints(kRowsPerStrip, kTypeLong, {rows}));
    tags.push_back(make_ints(kStripByteCounts, kTypeLong, {pixels * sample_bytes}));
    tags.push_back(make_ints(kPlanarConfig, kTypeShort, {1}));
    tags.push_back(make_ints(kSampleFormat, kTypeShort, {is_float ? 3u : 1u}));
    const GeoReference& g = raster.geo;
    if (!g.pixel_scale.empty()) tags.push_back(make_doubles(kModelPixelScale, g.pixel_scale));
    if (!g.tiepoint.empty()) tags.push_back(make_doubles(kModelTiepoint, g.tiepoint));
    if (!g.geo_keys.empty()) {
        tags.push_back(make_ints(kGeoKeyDirectory, kTypeShort,
                                 std::vector<std::uint64_t>(g.geo_keys.begin(), g.geo_keys.end())));
    }
    if (!g.geo_doubles.empty()) tags.push_back(make_doubles(kGeoDoubleParams, g.geo_doubles));
    if (!g.geo_ascii.empty()) {
        OutTag t{kGeoAsciiParams, kTypeAscii, static_cast<std::uint32_t>(g.geo_ascii.size()), {}};
        t.payload.assign(g.geo_ascii.begin(), g.geo_ascii.end());
        tags.push_back(std::move(t));
    }
    if (!raster.nodata_ascii.empty()) {
        OutTag t{kGdalNoData, kTypeAscii, static_cast<std::uint32_t>(raster.nodata_ascii.size() + 1), {}};
        t.payload.assign(raster.nodata_ascii.begin(), raster.nodata_ascii.end());
        t.payload.push_back(0);
        tags.push_back(std::move(t));
    }
    std::sort(tags.begin(), tags.end(), [](const OutTag& a, const OutTag& c) { return a.tag < c.tag; });

    const std::size_t ifd_offset = b.size();
    put_at(b, 4, ifd_offset, 4);
    const std::size_t ifd_size = 2 + 12 * tags.size() + 4;
    std::size_t extra_offset = ifd_offset + ifd_size;
    put(b, tags.size(), 2);
    std::vector<std::uint8_t> extra;
    for (const OutTag& t : tags) {
        put(b, t.tag, 2);
        put(b, t.type, 2);
        put(b, t.count, 4);
        if (t.payload.size() <= 4) {
            std::vector<std::uint8_t> inline_value(t.payload);
            inline_value.resize(4, 0);
            b.insert(b.end(), inline_value.begin(), inline_value.end());
        } else {
            put(b, extra_offset + extra.size(), 4);
            extra.insert(extra.end(), t.payload.begin(), t.payload.end());
            if (extra.size() % 2) extra.push_back(0);
        }
    }
    put(b, 0, 4);  // no next IFD
    b.insert(b.end(), extra.begin(), extra.end());
    if (b.size() > 0xFFFFFFFFull) throw std::runtime_error("GeoTIFF: file larger than 4 GiB");
    return b;
}

}  // namespace wildfire
