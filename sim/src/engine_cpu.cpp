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
// A wind series (ADR-0029, item 15) changes only the wind factor table: each step uses the table of
// the last entry that has started, switched at the entry's first step.
//
// Because each draw is a pure function of the test's identity, the order in which burning cells
// are visited does not change the result. Tests with p_ij = 0 (non-burnable targets) are skipped:
// their draw could never ignite anything. Only burning cells are visited each step.

#include <algorithm>
#include <climits>
#include <cmath>

#include "precompute.hpp"
#include "wildfire/engine.hpp"
#include "wildfire/model.hpp"

namespace wildfire {
namespace {

enum : std::uint8_t { kUnburned = 0, kBurning = 1, kBurned = 2 };

// Reusable per-member buffers. Only cells that were touched are reset between members.
struct MemberState {
    std::vector<std::uint8_t> status;
    std::vector<int> countdown;
    std::vector<std::int64_t> burning;  // sorted cell indices
    std::vector<std::int64_t> next_burning;
    std::vector<std::int64_t> ignited;  // marked this step
    std::vector<std::uint8_t> live;     // per entry of burning: has an unburned burnable neighbour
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

// Runs member `member`; afterwards state.touched lists every cell that burned. Returns the last
// step at which the member still had burning cells to visit.
int run_member(const ModelConfig& c, const Landscape& l, const Request& r, const Precomputed& pre,
                std::uint64_t member, MemberState& s, VisitOrder order,
                std::vector<std::uint64_t>* arrival_sums = nullptr,
                std::vector<std::vector<std::uint32_t>>* horizon_counts = nullptr) {
    const std::uint64_t member_seed = derive_seed(r.seed, member);
    const int rows = l.rows;
    const int cols = l.cols;
    const auto cell_count = static_cast<std::uint64_t>(rows) * static_cast<std::uint64_t>(cols);

    const std::int64_t start = static_cast<std::int64_t>(r.ignition_row) * cols + r.ignition_col;
    s.status[static_cast<std::size_t>(start)] = kBurning;
    s.countdown[static_cast<std::size_t>(start)] =
        c.fuel_classes[l.fuel[static_cast<std::size_t>(start)]].burn_steps;
    s.burning.push_back(start);
    s.touched.push_back(start);
    // The ignition cell burns from step 0, within every horizon.
    if (horizon_counts) {
        for (auto& counts : *horizon_counts) ++counts[static_cast<std::size_t>(start)];
    }

    // The wind table of the current series entry: the last one whose first step is at most t.
    std::size_t entry = 0;
    const WindTable* wind = &pre.wind[0];

    int last_step = 0;
    for (int t = 1; t <= r.max_steps && !s.burning.empty(); ++t) {
        last_step = t;
        while (entry + 1 < pre.wind.size() && pre.wind_first_step[entry + 1] <= t) wind = &pre.wind[++entry];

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
        s.live.assign(burning_count, 0);
        for (std::size_t b = 0; b < burning_count; ++b) {
            const std::size_t entry_b = order == VisitOrder::kRowMajor ? b : burning_count - 1 - b;
            const std::int64_t idx = s.burning[entry_b];
            const int row = static_cast<int>(idx / cols);
            const int col = static_cast<int>(idx % cols);
            const double elevation_i = l.elevation[static_cast<std::size_t>(idx)];
            for (int n = 0; n < kNeighbourCount; ++n) {
                const int nr = row + neighbour_dr(n);
                const int nc = col + neighbour_dc(n);
                if (nr < 0 || nr >= rows || nc < 0 || nc >= cols) continue;
                const std::int64_t j = static_cast<std::int64_t>(nr) * cols + nc;
                const auto ju = static_cast<std::size_t>(j);
                if (s.status[ju] != kUnburned) continue;
                const std::uint8_t fuel_j = l.fuel[ju];
                if (pre.base_times_moisture[fuel_j] > 0.0) s.live[entry_b] = 1;
                const double tan_s = slope_tan(elevation_i, l.elevation[ju], pre.distance[n]);
                const double p = ignition_probability(pre.base_times_moisture[fuel_j], 1.0, wind->factor[fuel_j][n],
                                                      slope_factor(pre.slope_coefficient[fuel_j], tan_s),
                                                      c.max_ignition_probability);
                if (p <= 0.0) continue;  // cannot ignite: no draw needed
                const std::uint64_t counter = draw_counter(static_cast<std::uint64_t>(t), cell_count,
                                                           static_cast<std::uint64_t>(idx), n);
                if (counter_uniform(member_seed, counter) < p) s.ignited.push_back(j);
            }
        }

        // A burning cell with no unburned burnable neighbour can never ignite anything again:
        // neighbours only go from unburned to burning to burned, and p > 0 for every burnable
        // target (W and S are exponentials). It leaves the list now and counts as burned. It
        // takes no draws, so the result is the same; the run only does less work.
        std::size_t kept = 0;
        for (std::size_t b = 0; b < burning_count; ++b) {
            if (s.live[b]) {
                s.burning[kept++] = s.burning[b];
            } else {
                s.status[static_cast<std::size_t>(s.burning[b])] = kBurned;
            }
        }
        s.burning.resize(kept);

        // 3. Apply ignitions at the end of the step.
        if (!s.ignited.empty()) {
            std::sort(s.ignited.begin(), s.ignited.end());
            s.ignited.erase(std::unique(s.ignited.begin(), s.ignited.end()), s.ignited.end());
            for (std::int64_t j : s.ignited) {
                const auto ju = static_cast<std::size_t>(j);
                s.status[ju] = kBurning;
                s.countdown[ju] = c.fuel_classes[l.fuel[ju]].burn_steps;
                s.touched.push_back(j);
                if (arrival_sums) (*arrival_sums)[ju] += static_cast<std::uint64_t>(t);
                if (horizon_counts) {
                    for (std::size_t h = 0; h < horizon_counts->size(); ++h) {
                        if (t <= r.horizon_steps[h]) ++(*horizon_counts)[h][ju];
                    }
                }
            }
            s.next_burning.clear();
            std::merge(s.burning.begin(), s.burning.end(), s.ignited.begin(), s.ignited.end(),
                       std::back_inserter(s.next_burning));
            s.burning.swap(s.next_burning);
        }
    }
    return last_step;
}

}  // namespace

void simulate_member(const ModelConfig& config, const Landscape& landscape, const Request& request,
                     std::uint64_t member, std::vector<std::uint8_t>& burned, VisitOrder order) {
    const Precomputed pre = precompute(config, landscape, request);
    MemberState state(static_cast<std::size_t>(landscape.rows) * static_cast<std::size_t>(landscape.cols));
    run_member(config, landscape, request, pre, member, state, order);
    for (std::int64_t idx : state.touched) burned[static_cast<std::size_t>(idx)] = 1;
}

EnsembleResult run_ensemble_cpu(const ModelConfig& config, const Landscape& landscape,
                                const Request& request) {
    const std::size_t cells =
        static_cast<std::size_t>(landscape.rows) * static_cast<std::size_t>(landscape.cols);
    EnsembleResult result;
    result.burn_counts.assign(cells, 0);
    result.arrival_step_sums.assign(cells, 0);
    result.horizon_counts.assign(request.horizon_steps.size(), std::vector<std::uint32_t>(cells, 0));
    const Precomputed pre = precompute(config, landscape, request);
    MemberState state(cells);
    for (int k = 0; k < request.ensemble_size; ++k) {
        state.reset();
        const int last_step = run_member(config, landscape, request, pre, static_cast<std::uint64_t>(k), state,
                                         VisitOrder::kRowMajor, &result.arrival_step_sums, &result.horizon_counts);
        result.steps_run = std::max(result.steps_run, last_step);
        for (std::int64_t idx : state.touched) ++result.burn_counts[static_cast<std::size_t>(idx)];
        ++result.members_completed;
    }
    return result;
}

std::vector<float> member_fraction(const std::vector<std::uint32_t>& counts, int ensemble_size) {
    std::vector<float> p(counts.size());
    const double n = static_cast<double>(ensemble_size);
    for (std::size_t i = 0; i < p.size(); ++i) p[i] = static_cast<float>(static_cast<double>(counts[i]) / n);
    return p;
}

std::vector<float> burn_probability(const EnsembleResult& result, int ensemble_size) {
    return member_fraction(result.burn_counts, ensemble_size);
}

int horizon_step_limit(int minutes, double time_step_s) {
    // Start from the quotient, then step until t * dt <= limit < (t + 1) * dt holds exactly in
    // double: a step of 6.000000000000001 s must not keep a step that ends after the horizon.
    const double limit = static_cast<double>(minutes) * 60.0;
    double t = std::floor(limit / time_step_s);
    while (t > 0.0 && t * time_step_s > limit) t -= 1.0;
    while ((t + 1.0) * time_step_s <= limit) t += 1.0;
    return t >= static_cast<double>(INT_MAX) ? INT_MAX : static_cast<int>(t);
}

int wind_entry_first_step(int from_min, double time_step_s) {
    // k = t - 1 is the smallest k >= 0 with k * dt >= limit. Start from the quotient, then step until
    // (k - 1) * dt < limit <= k * dt holds exactly in double.
    const double limit = static_cast<double>(from_min) * 60.0;
    double k = std::ceil(limit / time_step_s);
    while (k > 0.0 && (k - 1.0) * time_step_s >= limit) k -= 1.0;
    while (k * time_step_s < limit) k += 1.0;
    return k + 1.0 >= static_cast<double>(INT_MAX) ? INT_MAX : static_cast<int>(k) + 1;
}

std::vector<float> arrival_time_mean(const EnsembleResult& result) {
    std::vector<float> mean(result.burn_counts.size(), -1.0f);
    for (std::size_t i = 0; i < mean.size(); ++i) {
        if (result.burn_counts[i] != 0) {
            mean[i] = static_cast<float>(static_cast<double>(result.arrival_step_sums.at(i)) /
                                         static_cast<double>(result.burn_counts[i]));
        }
    }
    return mean;
}

}  // namespace wildfire
