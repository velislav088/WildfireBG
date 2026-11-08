// SPDX-License-Identifier: GPL-3.0-or-later
//
// CUDA entry points for builds with WILDFIRE_ENABLE_CUDA=OFF (the default).

#include "wildfire/engine_cuda.hpp"
#include "wildfire/errors.hpp"

namespace wildfire {

EnsembleResult run_ensemble_cuda(const ModelConfig& config, const Landscape& landscape, const Request& request) {
    return run_ensemble_cuda_with(config, landscape, request, CudaOptions{});
}

EnsembleResult run_ensemble_cuda_with(const ModelConfig&, const Landscape&, const Request&, const CudaOptions&) {
    fail(ExitCode::kInternalError,
         "cuda: this engine was built without CUDA support (configure with -DWILDFIRE_ENABLE_CUDA=ON)");
}

bool cuda_device_available(std::string*) { return false; }

}  // namespace wildfire
