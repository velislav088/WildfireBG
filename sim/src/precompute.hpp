// SPDX-License-Identifier: GPL-3.0-or-later
//
// Per-run tables shared by the CPU and CUDA engines, computed once on the host with the model
// functions from model.hpp. Both engines read the same values, so wind factors, distances and
// base ignition products are bit-identical across devices.

#pragma once

#include <cstddef>
#include <vector>

#include "wildfire/config.hpp"
#include "wildfire/errors.hpp"
#include "wildfire/landscape.hpp"
#include "wildfire/model.hpp"
#include "wildfire/request.hpp"

namespace wildfire {

// W per target fuel class and neighbour direction, for one wind: each class has its own wind
// coefficient (ADR-0029). Schema 1 configs give every class the same coefficient, so the same values.
struct WindTable {
    double factor[256][kNeighbourCount];
};

struct Precomputed {
    // One table per wind series entry; a request with `wind` has one (ADR-0029, items 14 and 15).
    std::vector<WindTable> wind;
    // First step at which each table applies (wind_first_step[0] is 1). At step t the engines use
    // the last table whose first step is at most t.
    std::vector<int> wind_first_step;
    double distance[kNeighbourCount];  // metres per neighbour direction
    double base_times_moisture[256];   // base[fuel] * f_moisture
    // Slope coefficient per target fuel class (ADR-0029, amendment 2); schema 1 gives every class
    // the same value.
    double slope_coefficient[256];
};

inline void fill_wind_table(const ModelConfig& c, double speed_ms, double toward_deg, WindTable& table) {
    for (int code = 0; code < 256; ++code) {
        const FuelClass& f = c.fuel_classes[static_cast<std::size_t>(code)];
        for (int n = 0; n < kNeighbourCount; ++n) {
            table.factor[code][n] =
                f.defined ? wind_factor(f.wind_coefficient, speed_ms, wind_cos_theta(toward_deg, n)) : 1.0;
        }
    }
}

inline Precomputed precompute(const ModelConfig& c, const Landscape& l, const Request& r) {
    Precomputed p{};
    for (int n = 0; n < kNeighbourCount; ++n) {
        p.distance[n] = neighbour_is_diagonal(n) ? l.cell_size_m * 1.4142135623730951 : l.cell_size_m;
    }
    for (int code = 0; code < 256; ++code) {
        const FuelClass& f = c.fuel_classes[static_cast<std::size_t>(code)];
        p.base_times_moisture[code] = f.defined ? f.base_ignition * c.fuel_moisture_fraction : 0.0;
        p.slope_coefficient[code] = f.defined ? f.slope_coefficient : 0.0;
    }
    if (r.wind_series.empty()) {
        p.wind.resize(1);
        fill_wind_table(c, r.wind_speed_ms, r.wind_toward_deg, p.wind[0]);
        p.wind_first_step = {1};
        return p;
    }
    // The CLI fills the first steps once the run's step is known (wind_entry_first_step).
    if (r.wind_series_steps.size() != r.wind_series.size() || r.wind_series_steps[0] != 1) {
        fail(ExitCode::kInternalError, "wind series steps were not resolved before the run");
    }
    p.wind.resize(r.wind_series.size());
    for (std::size_t e = 0; e < r.wind_series.size(); ++e) {
        fill_wind_table(c, r.wind_series[e].speed_ms, r.wind_series[e].toward_deg, p.wind[e]);
    }
    p.wind_first_step = r.wind_series_steps;
    return p;
}

}  // namespace wildfire
