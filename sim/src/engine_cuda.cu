// SPDX-License-Identifier: GPL-3.0-or-later
//
// CUDA engine (T-005). Implements the same step rule as the CPU reference (engine_cpu.cpp), with
// the same model functions (model.hpp, compiled for host and device through WILDFIRE_HD), the
// same host-computed tables (precompute.hpp) and the same counter-based draws (ADR-0013).
//
// Parallelism: one thread per (member, burning cell) pair. Members of a batch advance in lockstep,
// one kernel launch per step.
//
// Per member and cell, one 32-bit state word:
//   0           unburned
//   1..2^32-2   burning, with this many steps left before it burns out
//   0xFFFFFFFF  burned (burnt out)
// Each member also has two frontier lists (cells burning at the start of the step, and the next
// step's list), each with room for every cell.
//
// One step, per thread (burning cell c of member m):
//   1. decrement c's countdown; at 0 mark it burned and stop
//   2. append c to the next list (it keeps burning)
//   3. for each in-grid neighbour j that is unburned and can ignite (p > 0): if the draw for
//      (seed, member, step, c, neighbour) is below p, atomically change j from 0 to its burn
//      steps. The thread that wins the change appends j to the next list.
// A newly ignited cell is not in the current list, so it neither spreads nor counts down in the
// step where it ignites, which is the spec's end-of-step rule. Whether one or several tests ignite
// j in a step, the outcome is the same: ignition is a union of independent tests. The result is
// therefore independent of thread scheduling, and the list order does not matter.
//
// Wind series (ADR-0029, item 15): the host builds one wind factor table per entry. With more than one
// entry, all tables are uploaded once; at an entry's first step, and when a batch starts again from
// step 1, the host copies that entry's table into constant memory (device to device) between two step
// launches. A wind object, or a series of one entry, never copies a table after the first upload.
//
// After a batch, a reduction kernel adds, per cell, the number of members in which the cell's
// state is non-zero (it burned), and for each horizon the members in which it ignited by the
// horizon's last step (ADR-0029). Integer adds, so results do not depend on thread order.

#include <cuda_runtime.h>

#include <algorithm>
#include <cstdint>
#include <string>
#include <vector>

#include "precompute.hpp"
#include "wildfire/engine_cuda.hpp"
#include "wildfire/errors.hpp"
#include "wildfire/model.hpp"

namespace wildfire {
namespace {

constexpr std::uint32_t kBurnedState = 0xFFFFFFFFu;
constexpr int kThreadsPerBlock = 256;
constexpr int kMaxGridY = 65535;
// Fraction of free device memory the batch may use. The rest is left for the driver and the
// display (the RTX 5050 laptop GPU may also drive a screen).
constexpr double kUsableMemoryFraction = 0.8;

__constant__ double c_base_times_moisture[256];
__constant__ double c_wind[256 * kNeighbourCount];  // [fuel class][neighbour], the current WindTable
__constant__ double c_distance[kNeighbourCount];
__constant__ std::uint32_t c_burn_steps[256];
__constant__ double c_slope_coefficient[256];  // per target fuel class, as Precomputed::slope_coefficient
__constant__ double c_max_ignition_probability;
__constant__ std::uint32_t c_horizon_steps[kMaxHorizons];
__constant__ int c_horizon_count;

void check(cudaError_t status, const char* what) {
    if (status != cudaSuccess) {
        fail(ExitCode::kInternalError, std::string("cuda: ") + what + ": " + cudaGetErrorString(status));
    }
}

// Owns one device allocation. Freed when it goes out of scope, also on error paths.
template <typename T>
class DeviceBuffer {
   public:
    DeviceBuffer() = default;
    explicit DeviceBuffer(std::size_t count) : count_(count) {
        void* p = nullptr;
        check(cudaMalloc(&p, std::max<std::size_t>(count, 1) * sizeof(T)), "allocate device memory");
        ptr_ = static_cast<T*>(p);
    }
    ~DeviceBuffer() {
        if (ptr_) cudaFree(ptr_);
    }
    DeviceBuffer(const DeviceBuffer&) = delete;
    DeviceBuffer& operator=(const DeviceBuffer&) = delete;
    DeviceBuffer(DeviceBuffer&& o) noexcept : ptr_(o.ptr_), count_(o.count_) {
        o.ptr_ = nullptr;
        o.count_ = 0;
    }
    DeviceBuffer& operator=(DeviceBuffer&& o) noexcept {
        std::swap(ptr_, o.ptr_);
        std::swap(count_, o.count_);
        return *this;
    }
    T* get() const { return ptr_; }
    std::size_t bytes() const { return count_ * sizeof(T); }

   private:
    T* ptr_ = nullptr;
    std::size_t count_ = 0;
};

// Sets up every member of the batch: all cells unburned except the ignition cell.
__global__ void init_batch_kernel(int batch_size, std::uint64_t cell_count, std::int32_t ignition,
                                  std::uint32_t ignition_burn_steps, std::uint32_t* state,
                                  std::int32_t* current, std::int32_t* current_count,
                                  std::uint32_t* arrival_steps) {
    const int m = blockIdx.x * blockDim.x + threadIdx.x;
    if (m >= batch_size) return;
    const std::uint64_t base = static_cast<std::uint64_t>(m) * cell_count;
    state[base + static_cast<std::uint64_t>(ignition)] = ignition_burn_steps;
    arrival_steps[base + static_cast<std::uint64_t>(ignition)] = 0u;
    current[base] = ignition;
    current_count[m] = 1;
}

__global__ void step_kernel(int step, int rows, int cols, std::uint64_t cell_count,
                            std::uint64_t first_member, std::uint64_t request_seed,
                            const double* __restrict__ elevation, const std::uint8_t* __restrict__ fuel,
                            std::uint32_t* state, const std::int32_t* __restrict__ current,
                            const std::int32_t* __restrict__ current_count, std::int32_t* next,
                            std::int32_t* next_count, std::uint32_t* arrival_steps) {
    const int m = blockIdx.y;
    const int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= current_count[m]) return;

    const std::uint64_t base = static_cast<std::uint64_t>(m) * cell_count;
    const std::int32_t c = current[base + static_cast<std::uint64_t>(i)];
    std::uint32_t* member_state = state + base;

    // 1. Countdown. Only this thread writes cell c's state while c is burning.
    const std::uint32_t left = member_state[c] - 1u;
    if (left == 0u) {
        member_state[c] = kBurnedState;
        return;
    }
    member_state[c] = left;

    // 2. Spread attempts. `live`: an unburned burnable neighbour remains.
    bool live = false;
    const std::uint64_t member_seed = derive_seed(request_seed, first_member + static_cast<std::uint64_t>(m));
    const int row = c / cols;
    const int col = c % cols;
    const double elevation_i = elevation[c];
    for (int n = 0; n < kNeighbourCount; ++n) {
        const int nr = row + neighbour_dr(n);
        const int nc = col + neighbour_dc(n);
        if (nr < 0 || nr >= rows || nc < 0 || nc >= cols) continue;
        const std::int32_t j = nr * cols + nc;
        if (member_state[j] != 0u) continue;  // not unburned
        const std::uint8_t fuel_j = fuel[j];
        if (c_base_times_moisture[fuel_j] > 0.0) live = true;
        const double tan_s = slope_tan(elevation_i, elevation[j], c_distance[n]);
        const double p =
            ignition_probability(c_base_times_moisture[fuel_j], 1.0, c_wind[fuel_j * kNeighbourCount + n],
                                 slope_factor(c_slope_coefficient[fuel_j], tan_s), c_max_ignition_probability);
        if (p <= 0.0) continue;  // cannot ignite: no draw needed
        const std::uint64_t counter =
            draw_counter(static_cast<std::uint64_t>(step), cell_count, static_cast<std::uint64_t>(c), n);
        if (counter_uniform(member_seed, counter) < p) {
            if (atomicCAS(&member_state[j], 0u, c_burn_steps[fuel_j]) == 0u) {
                // Only the first successful claim records arrival; later parents add nothing.
                arrival_steps[base + static_cast<std::uint64_t>(j)] = static_cast<std::uint32_t>(step);
                next[base + static_cast<std::uint64_t>(atomicAdd(&next_count[m], 1))] = j;
            }
        }
    }

    // 3. Still burning next step, unless no neighbour can ever ignite: neighbours only go from
    // unburned to burning to burned, and p > 0 for every burnable target. Such a cell counts as
    // burned now. It takes no draws, so the result is the same (a neighbour claimed by another
    // thread during this step only delays the drop by one step).
    if (live) {
        next[base + static_cast<std::uint64_t>(atomicAdd(&next_count[m], 1))] = c;
    } else {
        member_state[c] = kBurnedState;
    }
}

// counts[cell] += number of members in the batch in which the cell burned.
__global__ void accumulate_kernel(int batch_size, std::uint64_t cell_count,
                                  const std::uint32_t* __restrict__ state, std::uint32_t* counts,
                                  const std::uint32_t* __restrict__ arrival_steps,
                                  std::uint64_t* arrival_sums, std::uint32_t* horizon_counts) {
    const std::uint64_t cell = static_cast<std::uint64_t>(blockIdx.x) * blockDim.x + threadIdx.x;
    if (cell >= cell_count) return;
    std::uint32_t burned = 0;
    std::uint64_t sum = 0;
    std::uint32_t by_horizon[kMaxHorizons] = {};
    for (int m = 0; m < batch_size; ++m) {
        const auto index = static_cast<std::uint64_t>(m) * cell_count + cell;
        if (state[index] != 0u) {
            ++burned;
            const std::uint32_t arrival = arrival_steps[index];
            sum += arrival;
            for (int h = 0; h < c_horizon_count; ++h) {
                if (arrival <= c_horizon_steps[h]) ++by_horizon[h];
            }
        }
    }
    counts[cell] += burned;
    arrival_sums[cell] += sum;
    for (int h = 0; h < c_horizon_count; ++h) {
        horizon_counts[static_cast<std::uint64_t>(h) * cell_count + cell] += by_horizon[h];
    }
}

unsigned int blocks_for(std::uint64_t items) {
    return static_cast<unsigned int>((items + kThreadsPerBlock - 1) / kThreadsPerBlock);
}

}  // namespace

bool cuda_device_available(std::string* name) {
    int count = 0;
    if (cudaGetDeviceCount(&count) != cudaSuccess || count == 0) {
        cudaGetLastError();  // clear the sticky error
        return false;
    }
    cudaDeviceProp prop{};
    if (cudaGetDeviceProperties(&prop, 0) != cudaSuccess) {
        cudaGetLastError();
        return false;
    }
    if (name) *name = prop.name;
    return true;
}

EnsembleResult run_ensemble_cuda(const ModelConfig& config, const Landscape& landscape,
                                 const Request& request) {
    return run_ensemble_cuda_with(config, landscape, request, CudaOptions{});
}

EnsembleResult run_ensemble_cuda_with(const ModelConfig& config, const Landscape& landscape,
                                      const Request& request, const CudaOptions& options) {
    std::string device_name;
    if (!cuda_device_available(&device_name)) fail(ExitCode::kInternalError, "cuda: no CUDA device found");
    check(cudaSetDevice(0), "select device 0");

    const std::uint64_t cells =
        static_cast<std::uint64_t>(landscape.rows) * static_cast<std::uint64_t>(landscape.cols);
    if (cells > static_cast<std::uint64_t>(INT32_MAX)) fail(ExitCode::kInternalError, "cuda: grid too large");

    // Tables shared with the CPU engine.
    const Precomputed pre = precompute(config, landscape, request);
    std::uint32_t burn_steps[256];
    for (int code = 0; code < 256; ++code) {
        burn_steps[code] =
            static_cast<std::uint32_t>(config.fuel_classes[static_cast<std::size_t>(code)].burn_steps);
    }
    check(cudaMemcpyToSymbol(c_base_times_moisture, pre.base_times_moisture, sizeof(pre.base_times_moisture)),
          "copy base ignition table");
    check(cudaMemcpyToSymbol(c_wind, pre.wind[0].factor, sizeof(WindTable)), "copy wind table");
    // Every table of a wind series, uploaded once.
    DeviceBuffer<WindTable> wind_tables;
    if (pre.wind.size() > 1) {
        wind_tables = DeviceBuffer<WindTable>(pre.wind.size());
        check(cudaMemcpy(wind_tables.get(), pre.wind.data(), wind_tables.bytes(), cudaMemcpyHostToDevice),
              "copy wind series tables");
    }
    std::size_t loaded_entry = 0;  // the entry whose table c_wind holds
    const auto load_wind_entry = [&](std::size_t entry) {
        if (entry == loaded_entry) return;
        check(cudaMemcpyToSymbol(c_wind, wind_tables.get() + entry, sizeof(WindTable), 0, cudaMemcpyDeviceToDevice),
              "switch wind table");
        loaded_entry = entry;
    };
    check(cudaMemcpyToSymbol(c_distance, pre.distance, sizeof(pre.distance)), "copy distance table");
    check(cudaMemcpyToSymbol(c_burn_steps, burn_steps, sizeof(burn_steps)), "copy burn steps table");
    check(cudaMemcpyToSymbol(c_slope_coefficient, pre.slope_coefficient, sizeof(pre.slope_coefficient)),
          "copy slope coefficient table");
    check(cudaMemcpyToSymbol(c_max_ignition_probability, &config.max_ignition_probability, sizeof(double)),
          "copy max ignition probability");
    if (request.horizon_steps.size() > kMaxHorizons) fail(ExitCode::kInternalError, "cuda: too many horizons");
    const int horizon_count = static_cast<int>(request.horizon_steps.size());
    std::uint32_t horizon_steps[kMaxHorizons] = {};
    for (int h = 0; h < horizon_count; ++h) {
        horizon_steps[h] = static_cast<std::uint32_t>(std::max(0, request.horizon_steps[static_cast<std::size_t>(h)]));
    }
    check(cudaMemcpyToSymbol(c_horizon_steps, horizon_steps, sizeof(horizon_steps)), "copy horizon steps");
    check(cudaMemcpyToSymbol(c_horizon_count, &horizon_count, sizeof(int)), "copy horizon count");

    // Landscape and per-cell counts.
    DeviceBuffer<double> elevation(cells);
    DeviceBuffer<std::uint8_t> fuel(cells);
    DeviceBuffer<std::uint32_t> counts(cells);
    DeviceBuffer<std::uint64_t> arrival_sums(cells);
    check(cudaMemcpy(elevation.get(), landscape.elevation.data(), elevation.bytes(), cudaMemcpyHostToDevice),
          "copy elevation");
    check(cudaMemcpy(fuel.get(), landscape.fuel.data(), fuel.bytes(), cudaMemcpyHostToDevice), "copy fuel");
    check(cudaMemset(counts.get(), 0, counts.bytes()), "clear counts");

    check(cudaMemset(arrival_sums.get(), 0, arrival_sums.bytes()), "clear arrival sums");
    DeviceBuffer<std::uint32_t> horizon_counts(static_cast<std::uint64_t>(horizon_count) * cells);
    check(cudaMemset(horizon_counts.get(), 0, horizon_counts.bytes()), "clear horizon counts");

    // Free memory is queried after aggregate allocations. Each member also stores arrival steps.
    std::size_t free_bytes = 0, total_bytes = 0;
    check(cudaMemGetInfo(&free_bytes, &total_bytes), "query device memory");
    const std::uint64_t bytes_per_member =
        cells * (2 * sizeof(std::uint32_t) + 2 * sizeof(std::int32_t)) + 2 * sizeof(std::int32_t);
    std::uint64_t fit = static_cast<std::uint64_t>(static_cast<double>(free_bytes) * kUsableMemoryFraction) /
                        bytes_per_member;
    if (fit == 0) fail(ExitCode::kInternalError, "cuda: not enough device memory for one ensemble member");
    std::uint64_t batch_cap = std::min<std::uint64_t>(
        {fit, static_cast<std::uint64_t>(request.ensemble_size), static_cast<std::uint64_t>(kMaxGridY)});
    if (options.max_batch_members > 0) {
        batch_cap = std::min<std::uint64_t>(batch_cap, static_cast<std::uint64_t>(options.max_batch_members));
    }

    DeviceBuffer<std::uint32_t> state(batch_cap * cells);
    // Unburned entries are never read; each burned entry is initialized on its winning claim.
    DeviceBuffer<std::uint32_t> arrival_steps(batch_cap * cells);
    DeviceBuffer<std::int32_t> list_a(batch_cap * cells);
    DeviceBuffer<std::int32_t> list_b(batch_cap * cells);
    DeviceBuffer<std::int32_t> count_a(batch_cap);
    DeviceBuffer<std::int32_t> count_b(batch_cap);

    const std::int32_t ignition = request.ignition_row * landscape.cols + request.ignition_col;
    const std::uint32_t ignition_burn_steps = burn_steps[landscape.fuel[static_cast<std::size_t>(ignition)]];

    EnsembleResult result;
    result.device = "cuda:" + device_name;
    result.batches = 0;
    std::vector<std::int32_t> host_counts;

    for (std::uint64_t first = 0; first < static_cast<std::uint64_t>(request.ensemble_size);
         first += batch_cap) {
        const int batch = static_cast<int>(std::min<std::uint64_t>(batch_cap, request.ensemble_size - first));
        const std::uint64_t batch_cells = static_cast<std::uint64_t>(batch) * cells;
        check(cudaMemset(state.get(), 0, batch_cells * sizeof(std::uint32_t)), "clear state");
        init_batch_kernel<<<blocks_for(static_cast<std::uint64_t>(batch)), kThreadsPerBlock>>>(
            batch, cells, ignition, ignition_burn_steps, state.get(), list_a.get(), count_a.get(),
            arrival_steps.get());
        check(cudaGetLastError(), "launch init kernel");

        std::int32_t* current = list_a.get();
        std::int32_t* next = list_b.get();
        std::int32_t* current_count = count_a.get();
        std::int32_t* next_count = count_b.get();
        host_counts.assign(static_cast<std::size_t>(batch), 1);
        std::size_t entry = 0;  // each batch starts again from step 1, so from the first entry
        load_wind_entry(entry);

        for (int t = 1; t <= request.max_steps; ++t) {
            const std::int32_t widest = *std::max_element(host_counts.begin(), host_counts.end());
            if (widest == 0) break;  // every member of the batch has burnt out
            result.steps_run = std::max(result.steps_run, t);
            while (entry + 1 < pre.wind.size() && pre.wind_first_step[entry + 1] <= t) ++entry;
            load_wind_entry(entry);
            check(cudaMemset(next_count, 0, static_cast<std::size_t>(batch) * sizeof(std::int32_t)),
                  "clear list counts");
            const dim3 grid(blocks_for(static_cast<std::uint64_t>(widest)), static_cast<unsigned int>(batch));
            step_kernel<<<grid, kThreadsPerBlock>>>(
                t, landscape.rows, landscape.cols, cells, first, request.seed, elevation.get(), fuel.get(),
                state.get(), current, current_count, next, next_count, arrival_steps.get());
            check(cudaGetLastError(), "launch step kernel");
            check(cudaMemcpy(host_counts.data(), next_count,
                             static_cast<std::size_t>(batch) * sizeof(std::int32_t), cudaMemcpyDeviceToHost),
                  "read list counts");
            std::swap(current, next);
            std::swap(current_count, next_count);
        }

        accumulate_kernel<<<blocks_for(cells), kThreadsPerBlock>>>(batch, cells, state.get(), counts.get(),
                                                                   arrival_steps.get(), arrival_sums.get(),
                                                                   horizon_counts.get());
        check(cudaGetLastError(), "launch accumulate kernel");
        check(cudaDeviceSynchronize(), "run batch");
        result.members_completed += batch;
        ++result.batches;
    }

    result.burn_counts.resize(cells);
    check(cudaMemcpy(result.burn_counts.data(), counts.get(), counts.bytes(), cudaMemcpyDeviceToHost),
          "read counts");
    result.arrival_step_sums.resize(cells);
    check(cudaMemcpy(result.arrival_step_sums.data(), arrival_sums.get(), arrival_sums.bytes(),
                     cudaMemcpyDeviceToHost),
          "read arrival sums");
    result.horizon_counts.assign(static_cast<std::size_t>(horizon_count), std::vector<std::uint32_t>(cells));
    for (int h = 0; h < horizon_count; ++h) {
        check(cudaMemcpy(result.horizon_counts[static_cast<std::size_t>(h)].data(),
                         horizon_counts.get() + static_cast<std::uint64_t>(h) * cells,
                         cells * sizeof(std::uint32_t), cudaMemcpyDeviceToHost),
              "read horizon counts");
    }
    return result;
}

}  // namespace wildfire
