// SPDX-License-Identifier: GPL-3.0-or-later
//
// CUDA engine (T-005). Same model, same counter-based draws (ADR-0013) and same tables as the
// CPU reference; results agree with the CPU within the tolerance in docs/model/spread-model.md.
//
// Built only with -DWILDFIRE_ENABLE_CUDA=ON. Without it, run_ensemble_cuda fails with exit
// code 5 and a message saying the build has no CUDA support. Every CUDA problem (no device,
// runtime or allocation failure) is EngineError(kInternalError) with a "cuda: ..." message.

#pragma once

#include <cstddef>
#include <string>

#include "wildfire/engine.hpp"

namespace wildfire {

struct CudaOptions {
    // Upper bound on members simulated at once. 0 means "as many as fit in free device memory".
    // Tests use it to force several batches.
    int max_batch_members = 0;
};

EnsembleResult run_ensemble_cuda(const ModelConfig& config, const Landscape& landscape,
                                 const Request& request);

// Same, with options (batch size cap for tests and measurements).
EnsembleResult run_ensemble_cuda_with(const ModelConfig& config, const Landscape& landscape,
                                      const Request& request, const CudaOptions& options);

// True when this build has CUDA support and at least one CUDA device is present. Writes the
// device name when `name` is not null. Never throws.
bool cuda_device_available(std::string* name = nullptr);

}  // namespace wildfire
