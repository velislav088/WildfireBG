// SPDX-License-Identifier: GPL-3.0-or-later
//
// Engine errors and their exit codes (docs/engine-interface.md, "Exit codes").
// Exceptions are used inside the engine only. The CLI entry point catches every exception and
// turns it into an exit code, so no exception crosses the process boundary.

#pragma once

#include <stdexcept>
#include <string>

namespace wildfire {

enum class ExitCode : int {
    kSuccess = 0,
    kInvalidRequest = 2,  // invalid request or config, or invalid invocation
    kLandscapeError = 3,  // landscape missing or inconsistent with its manifest
    kLimitExceeded = 4,   // grid, ensemble or step limit exceeded
    kInternalError = 5,   // bug, I/O failure while writing output, or device failure
};

// Stable error name printed in the stdout summary line. Matches the API error codes.
const char* exit_code_name(ExitCode code);

class EngineError : public std::runtime_error {
public:
    EngineError(ExitCode code, const std::string& message)
        : std::runtime_error(message), code_(code) {}
    ExitCode code() const { return code_; }

private:
    ExitCode code_;
};

[[noreturn]] inline void fail(ExitCode code, const std::string& message) {
    throw EngineError(code, message);
}

}  // namespace wildfire
