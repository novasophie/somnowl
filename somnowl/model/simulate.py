"""Combine the two-process model with caffeine.

Time is measured in hours from a reference midnight, so t=23.5 is 23:30 on
day 0 and t=31 is 07:00 on day 1.

Two ways to run it:
  * free-running: the model decides when you fall asleep / wake up
    (felt pressure crosses H -> sleep, crosses L -> wake);
  * schedule-driven: you tell it when you actually slept (the pet's log),
    and it computes your pressure from that.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import caffeine as caf
from . import sleep as slp


@dataclass(frozen=True)
class Person:
    sleep: slp.SleepParams = field(default_factory=slp.SleepParams)
    caffeine: caf.CaffeineParams = field(default_factory=caf.CaffeineParams)


@dataclass(frozen=True)
class State:
    t: float
    awake: bool
    s: float  # true homeostatic sleep pressure (Process S)
    s_felt: float  # pressure left after caffeine hides part of it
    occupancy: float  # fraction of adenosine receptors blocked
    caffeine_mg_l: float
    upper: float  # H(t): sleep gate
    lower: float  # L(t): wake gate
    # Sleep inertia: 1 at waking, decays with SleepParams.inertia_tau. Kept separate
    # from S and NOT used in drowsiness, so it never moves the sleep/wake gates.
    inertia: float = 0.0

    @property
    def hidden(self) -> float:
        """Sleep pressure caffeine is masking: it comes back when caffeine leaves."""
        return self.s - self.s_felt

    @property
    def drowsiness(self) -> float:
        """0 = just woke up rested, 1 = at the sleep gate, >1 = past it."""
        span = self.upper - self.lower
        return (self.s_felt - self.lower) / span if span > 0 else 0.0


def _state(t: float, s: float, awake: bool, doses: list[caf.Dose], person: Person,
           woke_at: float | None = None) -> State:
    occ = caf.occupancy(t, doses, person.caffeine) if doses else 0.0
    return State(
        t=t, awake=awake, s=s, s_felt=s * (1 - person.caffeine.emax_effective * occ), occupancy=occ,
        caffeine_mg_l=caf.concentration_mg_l(t, doses, person.caffeine) if doses else 0.0,
        upper=slp.upper_threshold(t, person.sleep),
        lower=slp.lower_threshold(t, person.sleep),
        inertia=slp.inertia(t - woke_at if awake and woke_at is not None else None, person.sleep),
    )


def _asleep_in(t: float, schedule: list[tuple[float, float]]) -> bool:
    return any(start <= t < end for start, end in schedule)


def _last_wake(t: float, schedule: list[tuple[float, float]]) -> float | None:
    """Most recent logged wake-up at or before t (nap or night alike)."""
    return max((end for _, end in schedule if end <= t), default=None)


def simulate(person: Person, t0: float, t1: float, *, s0: float, awake0: bool = True,
             doses: list[caf.Dose] | None = None,
             schedule: list[tuple[float, float]] | None = None,
             dt: float = 1 / 60) -> list[State]:
    """Simulate from t0 to t1 (hours) in steps of dt (default 1 minute).

    If `schedule` (list of (sleep_start, sleep_end)) is given, sleep/wake
    follows it. Otherwise the model switches state at its thresholds.
    """
    doses = sorted(doses or [], key=lambda d: d.t)
    p = person.sleep
    t, s, awake = t0, s0, awake0
    woke_at = None
    if schedule is not None:
        awake = not _asleep_in(t, schedule)
        woke_at = _last_wake(t, schedule)
    out = [_state(t, s, awake, doses, person, woke_at)]
    n = int(round((t1 - t0) / dt))
    for i in range(1, n + 1):
        s = slp.step_s(s, dt, awake, p)
        t = t0 + i * dt
        was_awake = awake
        st = _state(t, s, awake, doses, person, woke_at)
        if schedule is not None:
            awake = not _asleep_in(t, schedule)
        elif awake and st.s_felt >= st.upper:
            awake = False
        elif not awake and st.s_felt <= st.lower:
            awake = True
        if awake and not was_awake:
            woke_at = t
        out.append(State(**{**st.__dict__, "awake": awake,
                            "inertia": slp.inertia(t - woke_at if awake and woke_at is not None
                                                   else None, p)}))
    return out


def state_at(person: Person, t: float, schedule: list[tuple[float, float]],
             doses: list[caf.Dose] | None = None, history_hours: float = 72.0) -> State:
    """Current state from a sleep log, assuming a regular rhythm before the log."""
    t0 = t - history_hours
    s_wake, s_onset = slp.steady_state(16, 8, person.sleep)
    # start from the regular-rhythm value appropriate to whether we're asleep
    s0 = s_onset if _asleep_in(t0, schedule) else s_wake
    return simulate(person, t0, t, s0=s0, doses=doses, schedule=schedule, dt=1 / 30)[-1]


def next_crossing(states: list[State], awake: bool) -> State | None:
    """First state where the model flips into the given awake/asleep state."""
    for prev, cur in zip(states, states[1:]):
        if prev.awake != awake and cur.awake == awake:
            return cur
    return None
