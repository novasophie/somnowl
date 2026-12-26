"""Build the parameter ensemble the app uses to show a range instead of one number.

The sensitivity analysis (docs/SCIENCE.md 5b, figure 5) found that caffeine
half-life and receptor affinity K_i, not the homeostatic parameters, are what
move Somnowl's predictions, and that emax and K_i are not separately
identifiable: one calibration point fixes roughly their product. So an honest
range has to re-fit emax at every setting, or it would count the same
uncertainty twice.

This script does that re-fit over the published ranges and writes
somnowl/model/ensemble.py, which the engine imports. Fitting takes a few
seconds per member, so it is done here and baked in, not at runtime.

    python tools/fit_ensemble.py           # re-fit and write the module
    python tools/fit_ensemble.py --check   # fail if the file is out of date
"""
from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fit_emax import sleep_loss_minutes
from somnowl.model import Dose, Person
from somnowl.model.caffeine import CaffeineParams
from somnowl.model.sleep import SleepParams, calibrate

OUT = ROOT / "somnowl" / "model" / "ensemble.py"

# Published ranges. Half-life: IOM 2001, ~1.5-9.5 h in healthy adults.
# K_i: Fredholm et al. 2011, Pharmacol Rev 63:1, Table 4, ~10-45 uM.
# tau_r: Rusterholz et al. 2010, J Neurosci 30:8379, between-subject spread.
HALF_LIVES = (1.5, 3.0, 5.0, 7.0, 9.5)
KI_VALUES = (10.0, 20.0, 45.0)
TAU_RISE = (14.1, 18.18, 26.4)

# Drake et al. 2013: 400 mg 6 h before a 23:00 bedtime costs ~60 min of sleep.
TARGET_MIN = 60.0
CAL_DOSE = Dose(17, 400)


def _person(half_life: float, ki_um: float, tau_rise: float, emax: float) -> Person:
    """A person at the default schedule with these parameters.

    calibrate() re-solves the thresholds for the 23:00 bedtime at every
    tau_rise, so the ensemble varies the shape of the pressure curve without
    moving the bedtime it was built around.
    """
    return Person(sleep=calibrate(23.0, 7.0, SleepParams(tau_rise=tau_rise)),
                  caffeine=CaffeineParams(half_life=half_life, ki_um=ki_um, emax=emax))


def _loss(person: Person, dose) -> float:
    """sleep_loss_minutes, but an unbounded loss instead of a crash.

    Under heavy blockade the simulated person can stay awake past the whole
    40 h window, so next_crossing finds nothing. That is not an error.
    """
    try:
        return sleep_loss_minutes(person, dose)
    except AttributeError:
        return float("inf")


def refit(half_life: float, ki_um: float, tau_rise: float, steps: int = 24) -> tuple[float, bool]:
    """Re-fit emax to Drake 2013 at this setting. Returns (emax, saturated).

    saturated means the bisection ran into its own upper bound: at this
    setting no blockade strength at all reproduces the calibration, so the
    value returned is a boundary, not a fit, and the member is not usable.
    """
    lo, hi = 0.0, 1.0
    for _ in range(steps):
        mid = (lo + hi) / 2
        if _loss(_person(half_life, ki_um, tau_rise, mid), CAL_DOSE) < TARGET_MIN:
            lo = mid
        else:
            hi = mid
    emax = (lo + hi) / 2
    return emax, emax >= 0.95


def render() -> tuple[str, list, list]:
    members, dropped = [], []
    for tau in TAU_RISE:
        for hl in HALF_LIVES:
            for ki in KI_VALUES:
                emax, saturated = refit(hl, ki, tau)
                if saturated:
                    dropped.append((hl, ki, tau))
                else:
                    members.append((hl, ki, tau, emax))

    lines = [
        '"""The parameter ensemble behind every range Somnowl shows. GENERATED FILE.',
        "",
        "Rebuild with `python tools/fit_ensemble.py`; that script explains why the",
        "ensemble is built this way. Do not edit by hand.",
        "",
        "Each member is one setting of the three parameters that move the sleep",
        "gate, with caffeine efficacy emax re-fitted so that the member still",
        "reproduces Drake et al. 2013. Without that re-fit a range would count the",
        "same uncertainty twice, because one calibration point fixes roughly the",
        "product of emax and K_i rather than either on its own.",
        '"""',
        "",
        "from __future__ import annotations",
        "",
        "from dataclasses import replace",
        "",
        "from .caffeine import CaffeineParams",
        "from .simulate import Person",
        "from .sleep import calibrate",
        "",
        "# (caffeine half-life in h, K_i in uM, tau_rise in h, emax re-fitted to Drake)",
        "Member = tuple[float, float, float, float]",
        "",
        "#: Settings where the re-fit succeeded. These are what a range spans.",
        "MEMBERS: tuple[Member, ...] = (",
    ]
    lines += [f"    ({hl}, {ki}, {tau}, {e:.4f})," for hl, ki, tau, e in members]
    lines += [
        ")",
        "",
        "#: Settings where no emax at all reproduces the calibration, so the model",
        "#: has no validated answer there. Kept on record, deliberately left out of",
        "#: every range: a boundary value is not a prediction. They are the fast",
        "#: metabolisers and the weakest-binding corner, the model's known blind",
        "#: spot (docs/SCIENCE.md 5b).",
        "UNCALIBRATED: tuple[tuple[float, float, float], ...] = (",
    ]
    lines += [f"    ({hl}, {ki}, {tau})," for hl, ki, tau in dropped]
    lines += [
        ")",
        "",
        "#: The fastest caffeine half-life the ensemble can still vouch for, in hours.",
        f"CALIBRATED_FROM_HALF_LIFE = {min(hl for hl, _, _, _ in members)}",
        "",
        "",
        "def variants(person: Person, bedtime: float, wake: float) -> list[Person]:",
        '    """`person` once per ensemble member, keeping everything else theirs.',
        "",
        "    `bedtime` and `wake` are the user's own usual hours. The thresholds are",
        "    re-solved against them at each tau_rise, so a member varies the shape of",
        "    the pressure build-up without moving the rhythm it is anchored to.",
        "",
        "    Body mass is not varied and emax is not re-fitted for it: the user told",
        "    us their mass, and a heavier person genuinely reaching a lower",
        "    concentration is the model working, not uncertainty about it.",
        '    """',
        "    out = []",
        "    for half_life, ki_um, tau_rise, emax in MEMBERS:",
        "        sleep = calibrate(bedtime, wake, replace(person.sleep, tau_rise=tau_rise))",
        "        out.append(replace(person, sleep=sleep,",
        "                           caffeine=replace(person.caffeine, half_life=half_life,",
        "                                            ki_um=ki_um, emax=emax)))",
        "    return out",
        "",
    ]
    return "\n".join(lines), members, dropped


def axis_report(members: list) -> None:
    """What each axis contributes to the sleep gate, printed for the record."""
    from somnowl.model import simulate
    from somnowl.model.simulate import next_crossing
    from somnowl.model.sleep import steady_state

    def gate(hl, ki, tau, emax, dose):
        p = _person(hl, ki, tau, emax)
        s_wake, _ = steady_state(16, 8, p.sleep)
        st = simulate(p, 7, 7 + 24, s0=s_wake, doses=[dose] if dose else [], dt=1 / 60)
        g = next_crossing(st, awake=False)
        return g.t if g else None

    base = next(m for m in members if m[:3] == (5.0, 20.0, 18.18))
    print("\nWhat each axis moves the sleep gate by, 100 mg at 17:00:")
    for name, idx in (("half-life", 0), ("K_i", 1), ("tau_r", 2)):
        row = [m for m in members if all(m[j] == base[j] for j in range(3) if j != idx)]
        ts = [(m[idx], gate(*m, Dose(17, 100))) for m in row]
        ts = [(v, t) for v, t in ts if t is not None]
        if len(ts) > 1:
            lo, hi = min(t for _, t in ts), max(t for _, t in ts)
            vals = sorted(v for v, _ in ts)
            print(f"  {name:10} {(hi - lo) * 60:5.0f} min over the calibrated "
                  f"{vals[0]:g}-{vals[-1]:g}")


if __name__ == "__main__":
    text, members, dropped = render()
    if "--check" in sys.argv:
        current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if current != text:
            print(f"{OUT.relative_to(ROOT)} is out of date: run python tools/fit_ensemble.py")
            sys.exit(1)
        print(f"{OUT.relative_to(ROOT)} is current: {len(members)} members")
    else:
        OUT.write_text(text, encoding="utf-8")
        print(f"wrote {OUT.relative_to(ROOT)}: {len(members)} calibrated members, "
              f"{len(dropped)} settings where no emax reproduces Drake")
        axis_report(members)
