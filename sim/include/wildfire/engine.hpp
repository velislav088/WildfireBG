// SPDX-License-Identifier: GPL-3.0-or-later
//
// CPU reference engine: runs the ensemble and counts, per cell, the members in which the
// cell burned. docs/model/spread-model.md is the specification.

#pragma once

#include <cstdint>
#include <string>
#include <vector>

#include "wildfire/config.hpp"
#include "wildfire/landscape.hpp"
#include "wildfire/request.hpp"

namespace wildfire {

struct EnsembleResult {
    std::vector<std::uint32_t> burn_counts;        // per cell, members in which the cell burned
    std::vector<std::uint64_t> arrival_step_sums;  // first ignition steps, summed over burned members
    // One vector per entry of Request::horizon_steps: per cell, the members in which the cell
    // ignited at a step t <= that limit (the ignition cell at t = 0). Empty without horizons.
    std::vector<std::vector<std::uint32_t>> horizon_counts;
    int members_completed = 0;
    std::string device = "cpu";  // "cpu" or "cuda:<device name>", written to run_manifest.json
    int batches = 1;             // member batches the engine used (CUDA batches by device memory)
    // The last step at which any member still had a burning cell to visit. Not written anywhere;
    // tests use it to check that exhausted cells leave the list.
    int steps_run = 0;
};

// Order in which burning cells are visited within a step. The result must not depend on it
// (ADR-0013); kReverse exists so tests can prove that.
enum class VisitOrder { kRowMajor, kReverse };

// Simulates one member. Sets burned[idx] = 1 for every cell that burned. `burned` must be
// sized rows * cols and zeroed by the caller.
void simulate_member(const ModelConfig& config, const Landscape& landscape, const Request& request,
                     std::uint64_t member, std::vector<std::uint8_t>& burned,
                     VisitOrder order = VisitOrder::kRowMajor);

EnsembleResult run_ensemble_cpu(const ModelConfig& config, const Landscape& landscape,
                                const Request& request);

// count / N per cell, as float32.
std::vector<float> member_fraction(const std::vector<std::uint32_t>& counts, int ensemble_size);

// burn_probability = count / N, as float32.
std::vector<float> burn_probability(const EnsembleResult& result, int ensemble_size);

// The last step t >= 0 with t * time_step_s <= minutes * 60 (ADR-0029, horizons).
int horizon_step_limit(int minutes, double time_step_s);

// The first step t >= 1 at which a wind series entry from `from_min` applies: the smallest t with
// from_min * 60 <= (t - 1) * time_step_s (ADR-0029, item 15).
int wind_entry_first_step(int from_min, double time_step_s);

// Conditional mean ignition step; -1 for cells that burned in no member.
std::vector<float> arrival_time_mean(const EnsembleResult& result);

}  // namespace wildfire
