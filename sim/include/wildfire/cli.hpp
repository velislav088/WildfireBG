// SPDX-License-Identifier: GPL-3.0-or-later
//
// Command-line entry point (docs/engine-interface.md, "Invocation").
//
//   wildfire-sim run --config <yaml> --request <json> --landscape <dir> --out <empty dir>
//                    [--no-verify] [--max-ensemble N] [--max-steps N] [--max-cells N]
//   wildfire-sim --version
//
// Logs go to `err` as one JSON object per line. One JSON summary line goes to `out`.

#pragma once

#include <functional>
#include <ostream>
#include <string>
#include <vector>

#include "wildfire/engine.hpp"
#include "wildfire/engine_cuda.hpp"

namespace wildfire {

using EnsembleRunner =
    std::function<EnsembleResult(const ModelConfig&, const Landscape&, const Request&)>;

// Returns the process exit code. Never throws. `runner` is replaceable so tests can check
// that an unexpected failure inside the engine becomes exit code 5.
int run_cli(const std::vector<std::string>& args, std::ostream& out, std::ostream& err,
            const EnsembleRunner& cpu_runner = run_ensemble_cpu,
            const EnsembleRunner& cuda_runner = run_ensemble_cuda);

}  // namespace wildfire
