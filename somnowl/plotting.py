"""Shared matplotlib drawing for the app and the experiments."""

from __future__ import annotations

from typing import Callable

from .model import State

C_S, C_FELT, C_GATE, C_SLEEP, C_CAF = "#5b4fa3", "#2a9fd6", "#9a9a9a", "#e9e4f7", "#e0a020"


def plot_states(ax, states: list[State], x: Callable[[float], object] = lambda t: t, *,
                predicted: bool = False, legend: bool = True, doses=None, colors: dict | None = None) -> None:
    """colors: optional {"s", "felt", "gate", "sleep", "caf"} overrides (the app's themed chart)."""
    c = {"s": C_S, "felt": C_FELT, "gate": C_GATE, "sleep": C_SLEEP, "caf": C_CAF, **(colors or {})}
    ts = [x(s.t) for s in states]
    ls = "--" if predicted else "-"
    # shade sleep
    start = None
    for s in states + [None]:
        if s is not None and not s.awake and start is None:
            start = s.t
        elif (s is None or s.awake) and start is not None:
            end = (s or states[-1]).t
            ax.axvspan(x(start), x(end), color=c["sleep"], lw=0, zorder=0)
            start = None
    ax.plot(ts, [s.upper for s in states], ls, color=c["gate"], lw=1, label="H: sleep gate")
    ax.plot(ts, [s.lower for s in states], ls, color=c["gate"], lw=1, alpha=.6, label="L: wake gate")
    ax.plot(ts, [s.s for s in states], ls, color=c["s"], lw=2, label="Process S (true pressure)")
    if any(s.hidden > 1e-3 for s in states):
        ax.fill_between(ts, [s.s_felt for s in states], [s.s for s in states],
                        color=c["caf"], alpha=.35, lw=0, label="hidden by caffeine")
        ax.plot(ts, [s.s_felt for s in states], ls, color=c["felt"], lw=1.6, label="felt pressure")
    for d in doses or []:
        if states[0].t <= d.t <= states[-1].t:
            ax.axvline(x(d.t), color=c["caf"], lw=1, alpha=.8)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("sleep pressure (a.u.)")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    if legend:
        ax.legend(loc="upper left", fontsize=8, frameon=False, ncol=2)


def plot_envelope(ax, runs: list[list[State]], x: Callable[[float], object] = lambda t: t, *,
                  attr: str = "s_felt", color: str = C_FELT, alpha: float = .18,
                  label: str | None = None) -> None:
    """Shade the spread of one quantity across runs of the parameter ensemble.

    Both the curve and the threshold it has to reach move with the parameters,
    so a reader who sees only one of them shaded would misread where they
    cross. Call this for each curve that moves.

    Every run has to be sampled on the same time grid, which is what you get
    from simulate() calls that share t0, t1 and dt.
    """
    if len(runs) < 2:
        return
    ts = [x(s.t) for s in runs[0]]
    lo = [min(getattr(r[i], attr) for r in runs) for i in range(len(ts))]
    hi = [max(getattr(r[i], attr) for r in runs) for i in range(len(ts))]
    ax.fill_between(ts, lo, hi, color=color, alpha=alpha, lw=0, label=label, zorder=1)
