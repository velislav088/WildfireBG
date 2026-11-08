// SPDX-License-Identifier: GPL-3.0-or-later
//
// CPU reference engine. Implements the step rule in docs/model/spread-model.md literally:
//
//   1. every burning cell decrements its countdown; at 0 it becomes burned
//   2. for every still-burning cell i and each in-grid neighbour j that is unburned: take the
//      counter-based draw u for (seed, member, step, i, neighbour) (ADR-0013); if u < p_ij, mark j
//   3. marked cells start burning at the end of the step with countdown burn_steps[fuel(j)]
//   4. stop when nothing burns or after max_steps steps
//
// Because each draw is a pure function of the test's identity, the order in which burning cells
// are visited does not change the result. Tests with p_ij = 0 (non-burnable targets) are skipped:
// their draw could never ignite anything. Only burning cells are visited each step.

#include "wildfire/engine.hpp"

#include <algorithm>

#include "wildfire/model.hpp"

namespace wildfire {
namespace {

enum : std::uint8_t { kUnburned = 0, kBurning = 1, kBurned = 2 };

struct Precomputed {
    double wind[kNeighbourCount];      // W per neighbour direction
    double distance[kNeighbourCount];  // metres per neighbour direction
    double base_times_moisture[256];   // base[fuel] * f_moisture
};

Precomputed precompute(const ModelConfig& c, const Landscape& l, const Request& r) {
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

// Reusable per-member buffers. Only cells that were touched are reset between members.
struct MemberState {
    std::vector<std::uint8_t> status;
    std::vector<int> countdown;
    std::vector<std::int64_t> burning;  // sorted cell indices
    std::vector<std::int64_t> next_burning;
    std::vector<std::int64_t> ignited;  // marked this step
    std::vector<std::int64_t> touched;  // every cell that ever burned in this member

    explicit MemberState(std::size_t cells) : status(cells, kUnburned), countdown(cells, 0) {}

    void reset() {
        for (std::int64_t idx : touched) {
            status[static_cast<std::size_t>(idx)] = kUnburned;
            countdown[static_cast<std::size_t>(idx)] = 0;
        }
        burning.clear();
        touched.clear();
    }
};

// Runs member `member`; afterwards state.touched lists every cell that burned.
void run_member(const ModelConfig& c, const Landscape& l, const Request& r, const Precomputed& pre,
                std::uint64_t member, MemberState& s, VisitOrder order) {
    const std::uint64_t member_seed = derive_seed(r.seed, member);
    const int rows = l.rows;
    const int cols = l.cols;
    const auto cell_count = static_cast<std::uint64_t>(rows) * static_cast<std::uint64_t>(cols);

    const std::int64_t start = static_cast<std::int64_t>(r.ignition_row) * cols + r.ignition_col;
    s.status[static_cast<std::size_t>(start)] = kBurning;
    s.countdown[static_cast<std::size_t>(start)] = c.fuel_classes[l.fuel[static_cast<std::size_t>(start)]].burn_steps;
    s.burning.push_back(start);
    s.touched.push_back(start);

    for (int t = 1; t <= r.max_steps && !s.burning.empty(); ++t) {
        // 1. Countdown. Keeps the list sorted.
        s.next_burning.clear();
        for (std::int64_t idx : s.burning) {
            const auto i = static_cast<std::size_t>(idx);
            if (--s.countdown[i] <= 0) {
                s.status[i] = kBurned;
            } else {
                s.next_burning.push_back(idx);
            }
        }
        s.burning.swap(s.next_burning);

        // 2. Spread attempts. The visit order does not affect the draws (ADR-0013).
        s.ignited.clear();
        const std::size_t burning_count = s.burning.size();
        for (std::size_t b = 0; b < burning_count; ++b) {
            const std::int64_t idx = s.burning[order == VisitOrder::kRowMajor ? b : burning_count - 1 - b];
            const int row = static_cast<int>(idx / cols);
            const int col = static_cast<int>(idx % cols);
            const double elevation_i = l.elevation[static_cast<std::size_t>(idx)];
            for (int n = 0; n < kNeighbourCount; ++n) {
                const int nr = row + kNeighbourDr[n];
                const int nc = col + kNeighbourDc[n];
                if (nr < 0 || nr >= rows || nc < 0 || nc >= cols) continue;
                const std::int64_t j = static_cast<std::int64_t>(nr) * cols + nc;
                const auto ju = static_cast<std::size_t>(j);
                if (s.status[ju] != kUnburned) continue;
                const double tan_s = slope_tan(elevation_i, l.elevation[ju], pre.distance[n]);
                const double p = ignition_probability(pre.base_times_moisture[l.fuel[ju]], 1.0, pre.wind[n],
                                                      slope_factor(c.slope_coefficient, tan_s),
                                                      c.max_ignition_probability);
                if (p <= 0.0) continue;  // cannot ignite: no draw needed
                const std::uint64_t counter =
                    draw_counter(static_cast<std::uint64_t>(t), cell_count, static_cast<std::uint64_t>(idx), n);
                if (counter_uniform(member_seed, counter) < p) s.ignited.push_back(j);
            }
        }

        // 3. Apply ignitions at the end of the step.
        if (!s.ignited.empty()) {
            std::sort(s.ignited.begin(), s.ignited.end());
            s.ignited.erase(std::unique(s.ignited.begin(), s.ignited.end()), s.ignited.end());
            for (std::int64_t j : s.ignited) {
                const auto ju = static_cast<std::size_t>(j);
                s.status[ju] = kBurning;
                s.countdown[ju] = c.fuel_classes[l.fuel[ju]].burn_steps;
                s.touched.push_back(j);
            }
            s.next_burning.clear();
            std::merge(s.burning.begin(), s.burning.end(), s.ignited.begin(), s.ignited.end(),
                       std::back_inserter(s.next_burning));
            s.burning.swap(s.next_burning);
        }
    }
}

}  // namespace

void simulate_member(const ModelConfig& config, const Landscape& landscape, const Request& request,
                     std::uint64_t member, std::vector<std::uint8_t>& burned, VisitOrder order) {
    const Precomputed pre = precompute(config, landscape, request);
    MemberState state(static_cast<std::size_t>(landscape.rows) * static_cast<std::size_t>(landscape.cols));
    run_member(config, landscape, request, pre, member, state, order);
    for (std::int64_t idx : state.touched) burned[static_cast<std::size_t>(idx)] = 1;
}

EnsembleResult run_ensemble_cpu(const ModelConfig& config, const Landscape& landscape, const Request& request) {
    const std::size_t cells = static_cast<std::size_t>(landscape.rows) * static_cast<std::size_t>(landscape.cols);
    EnsembleResult result;
    result.burn_counts.assign(cells, 0);
    const Precomputed pre = precompute(config, landscape, request);
    MemberState state(cells);
    for (int k = 0; k < request.ensemble_size; ++k) {
        state.reset();
        run_member(config, landscape, request, pre, static_cast<std::uint64_t>(k), state, VisitOrder::kRowMajor);
        for (std::int64_t idx : state.touched) ++result.burn_counts[static_cast<std::size_t>(idx)];
        ++result.members_completed;
    }
    return result;
}

std::vector<float> burn_probability(const EnsembleResult& result, int ensemble_size) {
    std::vector<float> p(result.burn_counts.size());
    const double n = static_cast<double>(ensemble_size);
    for (std::size_t i = 0; i < p.size(); ++i) p[i] = static_cast<float>(static_cast<double>(result.burn_counts[i]) / n);
    return p;
}

}  // namespace wildfire
