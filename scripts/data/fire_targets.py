# SPDX-License-Identifier: GPL-3.0-or-later
"""Published head-fire spread rates that the spread model is calibrated to (ADR-0029, A1).

    python scripts/data/fire_targets.py      # prints the targets of the calibration sweep

One dry day, Scott and Burgan's moisture scenario D1L1, and one wind reference, the 10 m open wind
(ADR-0029, section 1, items 2 to 5 and Amendment 1):

- grass: Cheney, Gould and Catchpole (1998), natural pasture, with the curing factor of Cruz et al.
  (2015) as the CSIRO model page codes it; dead fuel moisture 3 % (the 1 h value of D1L1), fully cured.
  Upslope, McArthur's rule that the rate doubles with every 10 degrees (Noble, Bary and Gill, 1980).
  Applied to Cheney's model this is an extrapolation.
- shrub, forest and cropland: Rothermel (1972) with Albini's (1976) changes, as the BehavePlus engine
  computes it (firelab/behave, src/behave: surfaceFuelbedIntermediates.cpp, surfaceFireReactionIntensity.cpp,
  surfaceFire.cpp), with the standard fuel models of Scott and Burgan (2005) from fuelModels.cpp.
  The 10 m wind becomes 20 ft wind (divided by 1.15, windSpeedUtility.cpp), then midflame wind with
  Andrews' (2012) wind adjustment factor (windAdjustmentFactor.cpp). The wind limit is not applied,
  which is BehavePlus's default.

Standard library only. Units inside the Rothermel functions are those of the source: lb, ft, Btu, min.
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass

TONS_PER_ACRE = 2000.0 / 43560.0  # lb/ft^2 per ton/acre (fuelModels.cpp)
FT_PER_M = 1.0 / 0.3048
M_PER_FT = 0.3048
PARTICLE_DENSITY = 32.0  # lb/ft^3 (surfaceFuelbedIntermediates.cpp, initializeMembers)
TOTAL_SILICA = 0.0555
EFFECTIVE_SILICA = 0.01
SAVR_10H, SAVR_100H = 109.0, 30.0  # 1/ft (setSAVR, standard fuel models)
TEN_METRE_TO_TWENTY_FOOT = 1.15  # windSpeedUtility.cpp, windSpeedAtTwentyFeetFromTenMeter


@dataclass(frozen=True)
class FuelModel:
    code: str
    depth_ft: float
    mx_dead: float  # dead moisture of extinction, fraction
    heat: float  # Btu/lb, dead and live
    load_1h: float  # tons/acre
    load_10h: float
    load_100h: float
    load_herb: float
    load_woody: float
    savr_1h: float  # 1/ft
    savr_herb: float
    savr_woody: float
    dynamic: bool


# fuelModels.cpp, FuelModels::populateFuelModels() (Scott and Burgan 2005).
FUEL_MODELS = {
    "GR1": FuelModel("GR1", 0.4, 0.15, 8000.0, 0.10, 0.0, 0.0, 0.30, 0.0, 2200.0, 2000.0, 1500.0, True),
    "GR2": FuelModel("GR2", 1.0, 0.15, 8000.0, 0.10, 0.0, 0.0, 1.0, 0.0, 2000.0, 1800.0, 1500.0, True),
    "SH2": FuelModel("SH2", 1.0, 0.15, 8000.0, 1.35, 2.4, 0.75, 0.0, 3.85, 2000.0, 1800.0, 1600.0, False),
    "TL3": FuelModel("TL3", 0.3, 0.20, 8000.0, 0.5, 2.2, 2.8, 0.0, 0.0, 2000.0, 1800.0, 1600.0, False),
    "TU1": FuelModel("TU1", 0.6, 0.20, 8000.0, 0.2, 0.9, 1.5, 0.2, 0.9, 2000.0, 1800.0, 1600.0, True),
}

# Scott and Burgan (2005), moisture scenario D1L1 (very low dead, fully cured), as fractions.
D1L1 = {"1h": 0.03, "10h": 0.04, "100h": 0.05, "herb": 0.30, "woody": 0.60}

# The forest reference stand of ADR-0029, section 1, item 3.
STAND_HEIGHT_M, STAND_COVER, STAND_CROWN_RATIO = 15.0, 0.5, 0.4

Particle = tuple[float, float, float]  # (load lb/ft^2, savr 1/ft, moisture fraction)


def particles(fm: FuelModel, m: dict[str, float]) -> tuple[list[Particle], list[Particle]]:
    """Dead and live particles with non-zero load, after the dynamic load transfer.

    surfaceFuelbedIntermediates.cpp, dynamicLoadTransfer(): below 30 % herbaceous moisture all of the
    herbaceous load is cured; up to 120 % the cured share is 1.333 - 1.11 M. Cured herbaceous fuel is
    dead, keeps the herbaceous SAVR and takes the 1 h moisture.
    """
    herb = fm.load_herb * TONS_PER_ACRE
    cured = 0.0
    if fm.dynamic and herb > 0.0:
        mh = m["herb"]
        if mh < 0.30:
            cured, herb = herb, 0.0
        elif mh <= 1.20:
            cured = herb * (1.333 - 1.11 * mh)
            herb -= cured
    dead = [(fm.load_1h * TONS_PER_ACRE, fm.savr_1h, m["1h"]),
            (fm.load_10h * TONS_PER_ACRE, SAVR_10H, m["10h"]),
            (fm.load_100h * TONS_PER_ACRE, SAVR_100H, m["100h"]),
            (cured, fm.savr_herb, m["1h"])]
    live = [(herb, fm.savr_herb, m["herb"]), (fm.load_woody * TONS_PER_ACRE, fm.savr_woody, m["woody"])]
    return [p for p in dead if p[0] > 1e-12], [p for p in live if p[0] > 1e-12]


def _size_bin(savr: float) -> int:
    """SAVR bins of the size-sorted weighting (assignFractionOfTotalSurfaceAreaBySizeClass)."""
    for i, bound in enumerate((1200.0, 192.0, 96.0, 48.0, 16.0)):
        if savr >= bound:
            return i
    return 5


@dataclass(frozen=True)
class Fuelbed:
    r0_ft_min: float  # no-wind, no-slope spread rate
    sigma: float  # characteristic SAVR, 1/ft
    beta: float  # packing ratio
    beta_ratio: float  # packing ratio / optimum packing ratio
    reaction_intensity: float  # Btu/ft^2/min


def fuelbed(fm: FuelModel, moisture: dict[str, float] = D1L1) -> Fuelbed:
    dead, live = particles(fm, moisture)
    states = {"dead": dead, "live": live}
    # Surface area per particle and its fractions (calculateTotalSurfaceAreaForLifeState and
    # calculateFractionOfTotalSurfaceAreaForSizeClasses).
    area = {k: [w * s / PARTICLE_DENSITY for w, s, _ in v] for k, v in states.items()}
    total = {k: sum(a) for k, a in area.items()}
    frac = {k: [a / total[k] for a in area[k]] if total[k] > 0 else [] for k in states}
    life = {"dead": total["dead"] / (total["dead"] + total["live"])}
    life["live"] = 1.0 - life["dead"]

    # calculateCharacteristicSAVR, calculateFuelbedIntermediates.
    sigma = sum(life[k] * sum(f * p[1] for f, p in zip(frac[k], states[k])) for k in states)
    all_particles = dead + live
    bulk_density = sum(p[0] for p in all_particles) / fm.depth_ft
    beta = sum(p[0] / (fm.depth_ft * PARTICLE_DENSITY) for p in all_particles)
    beta_ratio = beta / (3.348 / sigma**0.8189)

    # calculateLiveMoistureOfExtinction.
    fine_dead = sum(w * math.exp(-138.0 / s) for w, s, _ in dead)
    fine_dead_moisture = sum(w * math.exp(-138.0 / s) * mo for w, s, mo in dead) / fine_dead
    fine_live = sum(w * math.exp(-500.0 / s) for w, s, _ in live)
    extinction = {"dead": fm.mx_dead, "live": fm.mx_dead}
    if fine_live > 0.0:
        mx_live = 2.9 * (fine_dead / fine_live) * (1.0 - fine_dead_moisture / fm.mx_dead) - 0.226
        extinction["live"] = max(mx_live, fm.mx_dead)

    # surfaceFireReactionIntensity.cpp: calculateReactionIntensity, calculateEtaM, calculateEtaS.
    aa = 133.0 / sigma**0.7913
    gamma_max = sigma**1.5 / (495.0 + 0.0594 * sigma**1.5)
    gamma = gamma_max * beta_ratio**aa * math.exp(aa * (1.0 - beta_ratio))
    eta_s = min(0.174 / EFFECTIVE_SILICA**0.19, 1.0)
    reaction = 0.0
    for k, parts in states.items():
        if not parts:
            continue
        bins: dict[int, float] = {}
        for f, p in zip(frac[k], parts):
            bins[_size_bin(p[1])] = bins.get(_size_bin(p[1]), 0.0) + f
        net_load = sum(bins[_size_bin(p[1])] * p[0] * (1.0 - TOTAL_SILICA) for p in parts)
        relative = sum(f * p[2] for f, p in zip(frac[k], parts)) / extinction[k]
        eta_m = 0.0 if relative >= 1.0 else 1.0 - 2.59 * relative + 5.11 * relative**2 - 3.52 * relative**3
        reaction += gamma * net_load * fm.heat * eta_m * eta_s

    # calculatePropagatingFlux, calculateHeatSink.
    xi = math.exp((0.792 + 0.681 * math.sqrt(sigma)) * (beta + 0.1)) / (192.0 + 0.2595 * sigma)
    sink = bulk_density * sum(life[k] * f * (250.0 + 1116.0 * p[2]) * math.exp(-138.0 / p[1])
                              for k in states for f, p in zip(frac[k], states[k]))
    return Fuelbed(reaction * xi / sink, sigma, beta, beta_ratio, reaction)


def waf_unsheltered(depth_ft: float) -> float:
    """Andrews (2012), unsheltered fuel (windAdjustmentFactor.cpp)."""
    return 1.83 / math.log((20.0 + 0.36 * depth_ft) / (0.13 * depth_ft))


def waf_sheltered(canopy_height_m: float, cover: float, crown_ratio: float) -> float:
    """Andrews (2012), fuel sheltered by a canopy (windAdjustmentFactor.cpp); cover as a fraction."""
    height_ft = canopy_height_m * FT_PER_M
    crown_fill = crown_ratio * cover / 3.0
    if cover < 1e-7 or crown_fill < 0.05 or height_ft < 6.0:
        raise ValueError("the canopy does not shelter the fuel; use waf_unsheltered")
    return 0.555 / (math.sqrt(crown_fill * height_ft) * math.log((20.0 + 0.36 * height_ft) / (0.13 * height_ft)))


def rothermel_m_per_min(fm: FuelModel, wind10_ms: float, slope_deg: float, waf: float,
                        moisture: dict[str, float] = D1L1) -> float:
    """Head-fire rate with the wind blowing straight upslope (surfaceFire.cpp), in m/min."""
    fb = fuelbed(fm, moisture)
    midflame_ft_min = wind10_ms / TEN_METRE_TO_TWENTY_FOOT * waf * FT_PER_M * 60.0
    c = 7.47 * math.exp(-0.133 * fb.sigma**0.55)
    b = 0.02526 * fb.sigma**0.54
    e = 0.715 * math.exp(-0.000359 * fb.sigma)
    phi_w = c * midflame_ft_min**b * fb.beta_ratio**-e if midflame_ft_min > 1e-7 else 0.0
    phi_s = 5.275 * fb.beta**-0.3 * math.tan(math.radians(slope_deg)) ** 2
    return fb.r0_ft_min * (1.0 + phi_w + phi_s) * M_PER_FT


def cheney_m_per_min(wind10_ms: float, dead_moisture_pct: float = 3.0, curing_pct: float = 100.0) -> float:
    """Cheney et al. (1998), natural pasture, with the Cruz et al. (2015) curing factor, in m/min."""
    u = wind10_ms * 3.6
    m = dead_moisture_pct
    phi_m = math.exp(-0.108 * m) if m <= 12 else 0.684 - 0.0342 * m
    phi_c = 1.036 / (1 + 103.989 * math.exp(-0.0996 * (curing_pct - 20))) if curing_pct >= 20 else 0.0
    base = 0.054 + 0.269 * u if u < 5 else 1.4 + 0.838 * (u - 5) ** 0.844
    return base * phi_m * phi_c * 1000 / 60


@dataclass(frozen=True)
class Reference:
    name: str  # the class name in config/spread_model.yaml
    model: str  # the published model, as calibration.md and the config name it


REFERENCES = {
    1: Reference("grass", "Cheney et al. 1998 (natural pasture, 100 % cured), McArthur slope rule"),
    2: Reference("shrub", "Rothermel 1972, Scott & Burgan 2005 SH2, unsheltered"),
    3: Reference("forest", "Rothermel 1972, Scott & Burgan 2005 TU1, sheltered by the reference stand"),
    4: Reference("cropland_low", "Rothermel 1972, Scott & Burgan 2005 GR1, unsheltered"),
}


def target_m_per_min(code: int, wind10_ms: float, slope_deg: float) -> float:
    """The published head-fire speed of a fuel class at D1L1, 10 m wind blowing upslope."""
    if code == 1:
        return cheney_m_per_min(wind10_ms) * 2.0 ** (slope_deg / 10.0)
    if code == 2:
        fm = FUEL_MODELS["SH2"]
        return rothermel_m_per_min(fm, wind10_ms, slope_deg, waf_unsheltered(fm.depth_ft))
    if code == 3:
        waf = waf_sheltered(STAND_HEIGHT_M, STAND_COVER, STAND_CROWN_RATIO)
        return rothermel_m_per_min(FUEL_MODELS["TU1"], wind10_ms, slope_deg, waf)
    if code == 4:
        fm = FUEL_MODELS["GR1"]
        return rothermel_m_per_min(fm, wind10_ms, slope_deg, waf_unsheltered(fm.depth_ft))
    raise ValueError(f"no reference model for fuel class {code}")


def cross_check_gr2(wind10_ms: float, slope_deg: float) -> float:
    """Rothermel with GR2, reported beside Cheney for grass; not fitted."""
    fm = FUEL_MODELS["GR2"]
    return rothermel_m_per_min(fm, wind10_ms, slope_deg, waf_unsheltered(fm.depth_ft))


def main() -> int:
    winds = (0, 2, 4, 6, 9, 12, 15)
    print("m/min at D1L1, 10 m wind upslope; wind m/s: " + " ".join(f"{w:>7}" for w in winds))
    for code, ref in REFERENCES.items():
        for slope in (0.0, 10.0, 20.0):
            row = " ".join(f"{target_m_per_min(code, w, slope):7.2f}" for w in winds)
            print(f"{ref.name:>12} {slope:4.0f} deg {'':>27}{row}")
    print(f"{'GR2 check':>12} {0:4.0f} deg {'':>27}" + " ".join(f"{cross_check_gr2(w, 0.0):7.2f}" for w in winds))
    return 0


if __name__ == "__main__":
    sys.exit(main())
