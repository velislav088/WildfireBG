// SPDX-License-Identifier: GPL-3.0-or-later
//
// Per-run tables shared by the CPU and CUDA engines, computed once on the host with the model
// functions from model.hpp. Both engines read the same values, so wind factors, distances and
// base ignition products are bit-identical across devices.

#pragma once

#include <cstddef>

#include "wildfire/config.hpp"
#include "wildfire/landscape.hpp"
#include "wildfire/model.hpp"
#include "wildfire/request.hpp"

namespace wildfire {

struct Precomputed {
    double wind[kNeighbourCount];      // W per neighbour direction
    double distance[kNeighbourCount];  // metres per neighbour direction
    double base_times_moisture[256];   // base[fuel] * f_moisture
};

inline Precomputed precompute(const ModelConfig& c, const Landscape& l, const Request& r) {
    Precomputed p{};
    for (int n = 0; n < kNeighbourCount; ++n) {
        p.wind[n] = wind_factor(c.wind_coefficient, r.wind_speed_ms, wind_cos_theta(r.wind_toward_deg, n));
        p.distance[n] = neighbour_is_diagonal(n) ? l.cell_size_m * 1.4142135623730951 : l.cell_size_m;
    }
    for (int code = 0; code < 256; ++code) {
        const FuelClass& f = c.fuel_classes[static_cast<std::size_t>(code)];
        p.base_times_moisture[code] = f.defined ? f.base_ignition * c.fuel_moisture_fraction : 0.0;
    }
    return p;
}

}  // namespace wildfire
