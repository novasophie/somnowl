"""Generate the figures for the NeuroQuest write-up into docs/figures/.

Run:  python experiments.py
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from fit_emax import sleep_loss_minutes
from somnowl.model import Dose, Person, simulate
from somnowl.model.simulate import next_crossing
from somnowl.model.sleep import steady_state
from somnowl.plotting import plot_states

OUT = Path(__file__).parent / "docs" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
P = Person()
S_WAKE, _ = steady_state(16, 8, P.sleep)


def hours_axis(ax, t0, t1):
    ticks = range(int(t0), int(t1) + 1, 6)
    ax.set_xticks(list(ticks), [f"{t % 24:02d}:00" for t in ticks])


def fig1_baseline():
    st = simulate(P, 7, 7 + 72, s0=S_WAKE)
    fig, ax = plt.subplots(figsize=(10, 4))
    plot_states(ax, st)
    hours_axis(ax, 7, 79)
    ax.set_title("Two-process model: sleep pressure (S) between the sleep gate H and wake gate L")
    fig.tight_layout(); fig.savefig(OUT / "1_two_process_baseline.png", dpi=150); plt.close(fig)


def fig2_club_mate():
    d = [Dose(17, 100, "Club-Mate")]
    a = simulate(P, 7, 34, s0=S_WAKE)
    b = simulate(P, 7, 34, s0=S_WAKE, doses=d)
    fig, axs = plt.subplots(1, 2, figsize=(12, 4), sharey=True)
    plot_states(axs[0], a); axs[0].set_title("No caffeine")
    plot_states(axs[1], b, doses=d); axs[1].set_title("Club-Mate (100 mg) at 17:00")
    for ax in axs:
        hours_axis(ax, 7, 34)
    on_a, on_b = next_crossing(a, False).t, next_crossing(b, False).t
    axs[1].annotate(f"sleep gate reached {60 * (on_b - on_a):.0f} min later",
                    xy=(on_b, 0.6), xytext=(on_b - 13, 0.18), fontsize=9,
                    arrowprops=dict(arrowstyle="->", color="#555"))
    fig.tight_layout(); fig.savefig(OUT / "2_club_mate_hidden_pressure.png", dpi=150); plt.close(fig)


def fig3_drake():
    hrs = [0, 3, 6]
    model = [sleep_loss_minutes(P, Dose(23 - h, 400)) for h in hrs]
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar([f"{h} h" for h in hrs], model, color="#5b4fa3", label="Somnowl model")
    ax.scatter(["6 h"], [60], color="#e0a020", zorder=3, s=60,
               label="Drake et al. 2013: >1 h (calibration point)")
    ax.set_xlabel("400 mg caffeine taken … before bedtime")
    ax.set_ylabel("total sleep lost (min)")
    ax.legend(frameon=False, fontsize=8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout(); fig.savefig(OUT / "3_drake_2013_comparison.png", dpi=150); plt.close(fig)


def fig4_3am_school_night():
    # usual night, then up until 03:00 with an energy drink at 22:00, alarm at 07:00
    sched = [(-1, 7), (27, 31), (47, 55)]
    d = [Dose(22, 160, "energy drink")]
    st = simulate(P, 0, 60, s0=0.6, schedule=sched, doses=d)
    ref = simulate(P, 0, 60, s0=0.6, schedule=[(-1, 7), (23, 31), (47, 55)])
    fig, ax = plt.subplots(figsize=(10, 4))
    plot_states(ax, st, doses=d)
    ax.plot([s.t for s in ref], [s.s for s in ref], ":", color="#999", label="if you'd slept at 23:00")
    ax.legend(loc="upper left", fontsize=8, frameon=False, ncol=3)
    hours_axis(ax, 0, 60)
    ax.set_title("The 3 AM owl: bedtime 03:00, alarm 07:00 — pressure carried into the next day")
    fig.tight_layout(); fig.savefig(OUT / "4_3am_school_night.png", dpi=150); plt.close(fig)




# --- figure 5: how far do the published parameter ranges move the prediction? ---------

# Each entry: label, what to vary, (low, baseline, high), and where the range comes from.
# Ranges are published inter-individual spreads, not guesses.
SWEEPS = [
    ("tau_r  build-up of S", "sleep", "tau_rise", (14.1, 18.18, 26.4), "Rusterholz 2010"),
    ("t-half  caffeine", "caffeine", "half_life", (1.5, 5.0, 9.5), "IOM 2001"),
    ("K_i  receptor affinity", "caffeine", "ki_um", (10.0, 20.0, 45.0), "Fredholm 2011"),
    ("V  volume of distribution", "caffeine", "vd_per_kg", (0.6, 0.6, 0.72), "Lelo 1986, IOM 2001"),
    ("body mass", "caffeine", "body_mass", (50.0, 60.0, 100.0), "user range"),
]


def _person(group, field, value, emax):
    """A person with one parameter changed, H0/L0 re-solved, and the given emax."""
    from dataclasses import replace as _replace
    from somnowl.model.caffeine import CaffeineParams
    from somnowl.model.sleep import SleepParams, calibrate
    sp = calibrate(23.0, 7.0, SleepParams(**({field: value} if group == "sleep" else {})))
    cp = CaffeineParams(**({field: value} if group == "caffeine" else {}))
    return Person(sleep=sp, caffeine=_replace(cp, emax=emax))


def _loss(person, dose):
    """sleep_loss_minutes, but tolerant of a run where sleep never starts.

    At extreme blockade the simulated person can stay awake past the whole 40 h
    window, so next_crossing finds nothing and sleep_loss_minutes raises. That
    is an unbounded loss, not an error.
    """
    try:
        return sleep_loss_minutes(person, dose)
    except AttributeError:
        return float("inf")


def _refit(group, field, value, target=60.0, steps=24):
    """Re-fit emax to Drake 2013 for this parameter setting. Returns (emax, saturated).

    saturated means the bisection ran into its own upper bound: within this
    parameter setting, no blockade strength reproduces the calibration target,
    so the returned emax is a boundary value and not a fit.
    """
    lo, hi = 0.0, 1.0
    for _ in range(steps):
        mid = (lo + hi) / 2
        if _loss(_person(group, field, value, mid), Dose(17, 400)) < target:
            lo = mid
        else:
            hi = mid
    emax = (lo + hi) / 2
    return emax, emax >= 0.95


def fig5_sensitivity():
    """Re-fit emax for every parameter setting, then predict an everyday dose.

    The everyday dose is NOT part of the calibration, so this measures how much the
    published spread in each parameter moves a genuine out-of-sample prediction.
    """
    rows = []
    for label, group, field, (lo, base, hi), source in SWEEPS:
        out = []
        for v in (lo, base, hi):
            e, sat = _refit(group, field, v)
            out.append((v, e, _loss(_person(group, field, v, e), Dose(17, 100)), sat))
        rows.append((label, source, out))
        print(f"  {label:28} " + "  ".join(f"{v:g}->{m:.0f}min(emax {e:.2f}{'!' if s else ''})"
                                           for v, e, m, s in out))

    base_min = rows[0][2][1][2]
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.6), gridspec_kw=dict(width_ratios=[1.35, 1]))

    ax = axs[0]
    ys = range(len(rows))
    for y, (label, source, out) in zip(ys, rows):
        mins = [m for _, _, m, _ in out]
        ax.plot([min(mins), max(mins)], [y, y], color="#5b4fa3", lw=7, solid_capstyle="round",
                alpha=.85, zorder=2)
        for v, e, m, sat in out:
            ax.plot(m, y, "o", ms=9 if sat else 6, zorder=3,
                    color="#e0a020" if sat else "#2c2550")
    ax.axvline(base_min, color="#333", ls="--", lw=1, zorder=1)
    ax.annotate(f"baseline {base_min:.0f} min", xy=(base_min, len(rows) - .35),
                xytext=(4, 0), textcoords="offset points", fontsize=8, color="#333")
    ax.set_yticks(list(ys), [f"{l}\n{s}" for l, s, _ in rows], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel("predicted sleep lost from 100 mg at 17:00 (min)")
    ax.set_title("Out-of-sample prediction across published parameter ranges", fontsize=10)
    ax.set_xlim(0, max(max(m for _, _, m, _ in o) for _, _, o in rows) + 4)

    ax = axs[1]
    for y, (label, source, out) in zip(ys, rows):
        es = [e for _, e, _, _ in out]
        ax.plot([min(es), max(es)], [y, y], color="#7a93c4", lw=7, solid_capstyle="round", alpha=.85)
        for v, e, m, sat in out:
            ax.plot(e, y, "o", ms=9 if sat else 6,
                    color="#e0a020" if sat else "#2c2550", zorder=3)
    ax.axvline(0.32, color="#333", ls="--", lw=1)
    ax.set_yticks(list(ys), [""] * len(rows))
    ax.set_ylim(axs[0].get_ylim())  # same row order as the left panel
    ax.set_xlim(0, 1.05)
    ax.set_xlabel("E_max after re-fitting to Drake 2013")
    ax.set_title("amber = fit saturates: target unreachable", fontsize=10)

    for a in axs:
        for s in ("top", "right"):
            a.spines[s].set_visible(False)
    fig.tight_layout(); fig.savefig(OUT / "5_sensitivity.png", dpi=150); plt.close(fig)


if __name__ == "__main__":
    for f in (fig1_baseline, fig2_club_mate, fig3_drake, fig4_3am_school_night, fig5_sensitivity):
        f()
        print("wrote", f.__name__)
