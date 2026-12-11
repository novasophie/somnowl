"""Borbély two-process model of sleep regulation.

Process S (homeostatic sleep pressure) rises exponentially towards 1 while
awake and decays exponentially towards 0 while asleep. Process C (circadian)
modulates an upper threshold H(t) (sleep onset) and a lower threshold L(t)
(waking up).

    awake:  S(t+dt) = 1 - (1 - S(t)) * exp(-dt / tau_rise)
    asleep: S(t+dt) = S(t) * exp(-dt / tau_decay)
    H(t) = H0 + a * C(t),   L(t) = L0 + a * C(t)
    C(t) = sin(2*pi * (t - phase) / 24)

References: Borbély (1982); Daan, Beersma & Borbély (1984). Time constants
18.18 h / 4.2 h and circadian amplitude 0.12 are from Daan et al. (1984).
See docs/SCIENCE.md.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class SleepParams:
    tau_rise: float = 18.18  # h, build-up of S while awake (Daan et al. 1984)
    tau_decay: float = 4.2  # h, dissipation of S during sleep (Daan et al. 1984)
    amplitude: float = 0.12  # circadian modulation of both thresholds (Daan et al. 1984)
    # Hour of day at which C(t) crosses zero going up. phase=11 puts the
    # circadian minimum at ~05:00, near the core-body-temperature minimum.
    phase: float = 11.0
    # Mean threshold levels. Defaults are calibrated (see calibrate()) so that
    # sleeping 23:00-07:00 every day is a stable cycle of the model.
    h0: float = 0.624
    l0: float = 0.197

    def shifted(self, hours: float) -> "SleepParams":
        """Same person, chronotype shifted later (+) or earlier (-) by `hours`."""
        return SleepParams(self.tau_rise, self.tau_decay, self.amplitude,
                           self.phase + hours, self.h0, self.l0)


def circadian(t_hours: float, p: SleepParams) -> float:
    """Process C in [-1, 1]. `t_hours` is hours since any midnight."""
    return math.sin(2 * math.pi * (t_hours - p.phase) / 24.0)


def upper_threshold(t_hours: float, p: SleepParams) -> float:
    return p.h0 + p.amplitude * circadian(t_hours, p)


def lower_threshold(t_hours: float, p: SleepParams) -> float:
    return p.l0 + p.amplitude * circadian(t_hours, p)


def step_s(s: float, dt_hours: float, awake: bool, p: SleepParams) -> float:
    """Advance Process S by dt hours. Exact solution, so any dt is fine."""
    if dt_hours < 0:
        raise ValueError("dt must be >= 0")
    if awake:
        return 1.0 - (1.0 - s) * math.exp(-dt_hours / p.tau_rise)
    return s * math.exp(-dt_hours / p.tau_decay)


def steady_state(wake_hours: float, sleep_hours: float, p: SleepParams) -> tuple[float, float]:
    """S at wake-up and at sleep onset for a regular schedule repeated forever."""
    a = math.exp(-wake_hours / p.tau_rise)
    b = math.exp(-sleep_hours / p.tau_decay)
    s_wake = b * (1 - a) / (1 - a * b)
    s_onset = 1 - (1 - s_wake) * a
    return s_wake, s_onset


def calibrate(bedtime: float = 23.0, wake_time: float = 7.0,
              base: SleepParams | None = None) -> SleepParams:
    """Return params whose thresholds make bedtime->wake_time a stable cycle.

    Solves H(bedtime) = S_onset and L(wake_time) = S_wake for H0 and L0,
    keeping the published time constants and amplitude.
    """
    p = base or SleepParams()
    sleep_h = (wake_time - bedtime) % 24
    s_wake, s_onset = steady_state(24 - sleep_h, sleep_h, p)
    h0 = s_onset - p.amplitude * circadian(bedtime, p)
    l0 = s_wake - p.amplitude * circadian(wake_time, p)
    return SleepParams(p.tau_rise, p.tau_decay, p.amplitude, p.phase, h0, l0)
