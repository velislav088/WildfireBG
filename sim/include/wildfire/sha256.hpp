// SPDX-License-Identifier: GPL-3.0-or-later
//
// SHA-256 (FIPS 180-4). Used for landscape checksum verification and the run manifest.

#pragma once

#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

namespace wildfire {

// Lowercase hexadecimal digest.
std::string sha256_hex(const std::uint8_t* data, std::size_t size);
std::string sha256_hex(const std::vector<std::uint8_t>& data);
std::string sha256_hex(const std::string& data);

}  // namespace wildfire
