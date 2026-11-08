// SPDX-License-Identifier: GPL-3.0-or-later
//
// wildfire-sim entry point. See wildfire/cli.hpp and docs/engine-interface.md.

#include <iostream>
#include <string>
#include <vector>

#include "wildfire/cli.hpp"

int main(int argc, char** argv) {
    std::vector<std::string> args(argv + 1, argv + argc);
    return wildfire::run_cli(args, std::cout, std::cerr);
}
