"""Turn the log into what the owl shows and says. No Qt in here, so it's testable."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from .model import State, simulate
from .model import ensemble
from .model.simulate import next_crossing, state_at
from .store import Log, reference_midnight

HORIZON_H = 24.0  # how far ahead read() looks

#: A range over the parameter ensemble. `high` is None when at least one member
#: has no answer before the horizon, so the range is open at the top.
Span = tuple[datetime, datetime | None]

#: (gate, caffeine clear, hidden pressure) ranges, as spans_for returns them.
Spans = tuple["Span | None", "Span | None", "tuple[float, float] | None"]

NO_SPANS: Spans = (None, None, None)


@dataclass
class Reading:
    now: datetime
    state: State
    gate_opens: datetime | None  # when the model says you'd fall asleep
    caffeine_clear: datetime | None  # when <10% of receptors are still blocked
    empty: bool = False  # nothing logged yet
    # Ranges over the parameter ensemble (somnowl/model/ensemble.py). None when
    # read() was asked to skip them, or when no member had an answer at all.
    gate_span: Span | None = None
    clear_span: Span | None = None
    hidden_span: tuple[float, float] | None = None

    @property
    def spans(self) -> Spans:
        return self.gate_span, self.clear_span, self.hidden_span

    def with_spans(self, spans: Spans) -> "Reading":
        """The same reading carrying these ranges. The message follows them."""
        gate, clear, hidden = spans
        return replace(self, gate_span=gate, clear_span=clear, hidden_span=hidden)

    @property
    def message(self) -> str:
        """What the owl says. A property, so reusing cached ranges rewords it."""
        st = self.state
        if not st.awake:
            return "zzz… clearing adenosine"
        d = st.drowsiness
        if self.empty and d < 0.75:  # late at night "go to bed" beats the onboarding hint
            return EMPTY
        if d >= 1.0 and st.hidden > 0.05:
            return (f"You're past your sleep gate, and caffeine is hiding "
                    f"{_amount(st.hidden, self.hidden_span)} more pressure. Bed.")
        if d >= 1.0:
            return "Sleep gate is open. This is the easiest time to fall asleep. Go."
        if st.hidden > 0.08:
            return (f"Feels fine? {_amount(st.hidden, self.hidden_span)} of your sleep "
                    f"pressure is just hidden. It comes back "
                    f"{_when(self.clear_span, self.caffeine_clear)}.")
        if d >= 0.75:
            return f"Pressure's building. Sleep gate opens {_when(self.gate_span, self.gate_opens)}."
        if d <= 0.25:
            return "Fully charged. Adenosine low."
        return f"All good. Sleep gate opens {_when(self.gate_span, self.gate_opens)}."


EMPTY = "Nothing logged yet. Right-click me when you have a coffee."


def _fmt(dt: datetime | None) -> str:
    return dt.strftime("%H:%M") if dt else "?"


def _when(span: Span | None, point: datetime | None) -> str:
    """A time range as the owl says it, falling back to the single value."""
    if span is None:
        return f"~{_fmt(point)}"
    lo, hi = span
    if hi is None:
        return f"{_fmt(lo)} or later"
    return _fmt(lo) if _fmt(lo) == _fmt(hi) else f"{_fmt(lo)}\u2013{_fmt(hi)}"


def _amount(point: float, span: tuple[float, float] | None) -> str:
    """Hidden pressure as a range, or the single value if there is none."""
    if span is None:
        return f"{point:.2f}"
    lo, hi = span
    return f"{lo:.2f}" if f"{lo:.2f}" == f"{hi:.2f}" else f"{lo:.2f}\u2013{hi:.2f}"


def _forward(person, t_now: float, s0: float, awake0: bool, doses: list,
             hours: float = HORIZON_H) -> list[State]:
    return simulate(person, t_now, t_now + hours, s0=s0, awake0=awake0,
                    doses=doses, dt=1 / 30)


def _clear_of(states: list[State]) -> State | None:
    return next((x for x in states if x.occupancy < 0.10), None)


def ensemble_runs(log: Log, now: datetime | None = None,
                  hours: float = HORIZON_H) -> list[list[State]]:
    """One forward run per member of the parameter ensemble, on a shared grid.

    Members that share a tau_rise share their sleep parameters, and with a
    fixed sleep schedule the pressure history does not depend on the caffeine
    parameters at all, so the 72 h run-up is done once per tau_rise group
    rather than once per member.
    """
    now = now or datetime.now()
    ref = reference_midnight(now)
    t_now = (now - ref).total_seconds() / 3600
    schedule, doses = log.to_model(now, ref)

    s = log.settings
    groups: dict[float, list] = defaultdict(list)
    for member in ensemble.variants(log.person(), s.usual_bedtime, s.usual_wake):
        groups[member.sleep.tau_rise].append(member)

    runs = []
    for group in groups.values():
        start = state_at(group[0], t_now, schedule, doses)
        runs += [_forward(member, t_now, start.s, start.awake, doses, hours)
                 for member in group]
    return runs


def spans_for(log: Log, now: datetime | None = None) -> Spans:
    """Ranges for the gate, the clearing time and hidden pressure."""
    now = now or datetime.now()
    ref = reference_midnight(now)
    to_dt = lambda t: ref + timedelta(hours=t)
    runs = ensemble_runs(log, now)

    gates: list[float] = []
    clears: list[float] = []
    hiddens: list[float] = []
    gate_open = clear_open = False  # some member has no answer before the horizon
    for ahead in runs:
        hiddens.append(ahead[0].hidden)
        if ahead[0].awake:
            gate = next_crossing(ahead, awake=False)
            if gate is None:
                gate_open = True
            else:
                gates.append(gate.t)
        if ahead[0].occupancy >= 0.10:
            clear = _clear_of(ahead)
            if clear is None:
                clear_open = True
            else:
                clears.append(clear.t)

    def span(ts: list[float], open_ended: bool) -> Span | None:
        return (to_dt(min(ts)), None if open_ended else to_dt(max(ts))) if ts else None

    return (span(gates, gate_open), span(clears, clear_open),
            (min(hiddens), max(hiddens)) if hiddens else None)


def read(log: Log, now: datetime | None = None, *, spans: bool = True) -> Reading:
    """The current reading. `spans=False` skips the ensemble, which is ~10x cheaper."""
    now = now or datetime.now()
    ref = reference_midnight(now)
    t_now = (now - ref).total_seconds() / 3600
    to_dt = lambda t: ref + timedelta(hours=t)

    person = log.person()
    schedule, doses = log.to_model(now, ref)
    st = state_at(person, t_now, schedule, doses)

    # look ahead as if you let the model decide (free-running)
    ahead = _forward(person, t_now, st.s, st.awake, doses)
    gate = next_crossing(ahead, awake=False) if st.awake else None
    clear = _clear_of(ahead) if st.occupancy >= 0.10 else None

    r = Reading(now, st, to_dt(gate.t) if gate else None, to_dt(clear.t) if clear else None,
                empty=not log.drinks and not log.sleeps)
    return r.with_spans(spans_for(log, now)) if spans else r
