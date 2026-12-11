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


if __name__ == "__main__":
    for f in (fig1_baseline, fig2_club_mate, fig3_drake, fig4_3am_school_night):
        f()
        print("wrote", f.__name__)
