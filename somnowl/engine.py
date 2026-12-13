"""Turn the log into what the owl shows and says. No Qt in here, so it's testable."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from .model import State, simulate
from .model.simulate import next_crossing, state_at
from .store import Log, reference_midnight


@dataclass
class Reading:
    now: datetime
    state: State
    gate_opens: datetime | None  # when the model says you'd fall asleep
    caffeine_clear: datetime | None  # when <10% of receptors are still blocked
    message: str


def _fmt(dt: datetime | None) -> str:
    return dt.strftime("%H:%M") if dt else "?"


def read(log: Log, now: datetime | None = None) -> Reading:
    now = now or datetime.now()
    ref = reference_midnight(now)
    t_now = (now - ref).total_seconds() / 3600
    to_dt = lambda t: ref + timedelta(hours=t)

    person = log.person()
    schedule, doses = log.to_model(now, ref)
    st = state_at(person, t_now, schedule, doses)

    # look ahead 24 h as if you let the model decide (free-running)
    ahead = simulate(person, t_now, t_now + 24, s0=st.s, awake0=st.awake, doses=doses, dt=1 / 30)
    gate = next_crossing(ahead, awake=False) if st.awake else None
    clear = next((x for x in ahead if x.occupancy < 0.10), None) if st.occupancy >= 0.10 else None

    return Reading(now, st, to_dt(gate.t) if gate else None,
                   to_dt(clear.t) if clear else None,
                   _message(st, to_dt(gate.t) if gate else None, to_dt(clear.t) if clear else None,
                            empty=not log.drinks and not log.sleeps))


EMPTY = "Nothing logged yet. Right-click me when you have a coffee."


def _message(st: State, gate: datetime | None, clear: datetime | None, empty: bool = False) -> str:
    if not st.awake:
        return "zzz… clearing adenosine"
    d = st.drowsiness
    if empty and d < 0.75:  # late at night "go to bed" beats the onboarding hint
        return EMPTY
    if d >= 1.0 and st.hidden > 0.05:
        return f"You're past your sleep gate, and caffeine is hiding {st.hidden:.2f} more pressure. Bed."
    if d >= 1.0:
        return "Sleep gate is open. This is the easiest time to fall asleep. Go."
    if st.hidden > 0.08:
        return f"Feels fine? {st.hidden:.2f} of your sleep pressure is just hidden. It comes back ~{_fmt(clear)}."
    if d >= 0.75:
        return f"Pressure's building. Sleep gate opens ~{_fmt(gate)}."
    if d <= 0.25:
        return "Fully charged. Adenosine low."
    return f"All good. Sleep gate opens ~{_fmt(gate)}."
