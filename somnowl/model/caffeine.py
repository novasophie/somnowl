"""Caffeine pharmacokinetics (PK) and adenosine-receptor occupancy (PD).

PK: one-compartment model with first-order absorption and elimination
(the model that best fits population data, e.g. Seng et al. 2009):

    C(t) = F*D*ka / (V*(ka - ke)) * (exp(-ke*t) - exp(-ka*t))

PD: caffeine is a competitive antagonist at adenosine A1/A2A receptors. It
does NOT remove adenosine; it hides it. We model the fraction of receptors
blocked as a simple binding curve

    occupancy = C_uM / (C_uM + Ki)

and the sleep pressure you *feel* as S_felt = S * (1 - emax * occupancy).

This is a deliberate simplification (it ignores adenosine competition and
receptor up-regulation; tolerance is only an optional scaling of emax).
See docs/SCIENCE.md.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

CAFFEINE_MW = 194.19  # g/mol


@dataclass(frozen=True)
class CaffeineParams:
    half_life: float = 5.0  # h; population mean ~5 h, range ~1.5-9.5 h
    ka: float = 4.94  # 1/h absorption rate -> peak ~45 min after a drink
    vd_per_kg: float = 0.6  # L/kg volume of distribution
    body_mass: float = 60.0  # kg
    bioavailability: float = 1.0  # oral caffeine is ~fully absorbed
    # µM, one effective affinity standing in for all subtypes; published human
    # caffeine K_i values span ~10-45 µM (Fredholm et al. 2011, Pharmacol Rev 63:1, Table 4)
    ki_um: float = 20.0
    # Max fraction of sleep pressure caffeine can mask. Fitted (see
    # fit_emax.py) so that 400 mg taken 6 h before bedtime cuts total sleep
    # by ~1 h, as measured by Drake et al. (2013).
    emax: float = 0.32
    # Optional tolerance in habitual users: fraction of emax lost (0 = none,
    # the Drake-calibrated default). No study gives a single value; see SCIENCE.md.
    tolerance: float = 0.0

    @property
    def emax_effective(self) -> float:
        return self.emax * (1.0 - self.tolerance)

    @property
    def ke(self) -> float:
        return math.log(2) / self.half_life

    @property
    def volume(self) -> float:
        return self.vd_per_kg * self.body_mass


@dataclass(frozen=True)
class Dose:
    t: float  # hours (same clock as the simulation)
    mg: float
    label: str = ""


def concentration_mg_l(t: float, doses: list[Dose], p: CaffeineParams) -> float:
    """Plasma caffeine concentration (mg/L) at time t from all past doses."""
    ka, ke, v = p.ka, p.ke, p.volume
    total = 0.0
    for d in doses:
        dt = t - d.t
        if dt <= 0:
            continue
        if abs(ka - ke) < 1e-9:  # degenerate case, avoid divide by zero
            total += p.bioavailability * d.mg / v * ke * dt * math.exp(-ke * dt)
        else:
            total += (p.bioavailability * d.mg * ka / (v * (ka - ke))
                      * (math.exp(-ke * dt) - math.exp(-ka * dt)))
    return total


def mg_l_to_um(c_mg_l: float) -> float:
    return c_mg_l / CAFFEINE_MW * 1000.0


def occupancy(t: float, doses: list[Dose], p: CaffeineParams) -> float:
    """Fraction (0-1) of adenosine receptors blocked by caffeine."""
    c = mg_l_to_um(concentration_mg_l(t, doses, p))
    return c / (c + p.ki_um)


def time_to_peak(p: CaffeineParams) -> float:
    return math.log(p.ka / p.ke) / (p.ka - p.ke)
