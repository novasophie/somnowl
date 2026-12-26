"""Fit caffeine efficacy (emax) to Drake et al. 2013, J Clin Sleep Med 9(11):1195.

Target: 400 mg taken 6 h before habitual bedtime (23:00) reduces total
sleep time by ~60 min versus no caffeine.
Run:  python fit_emax.py
"""
from dataclasses import replace

from somnowl.model import Dose, Person, simulate
from somnowl.model.simulate import next_crossing
from somnowl.model.sleep import steady_state


def sleep_loss_minutes(person: Person, dose: Dose | list[Dose] | None) -> float:
    """Minutes of sleep lost to `dose`, which may be one dose or several."""
    taken = [] if dose is None else ([dose] if isinstance(dose, Dose) else list(dose))
    s_wake, _ = steady_state(16, 8, person.sleep)
    def tst(doses):
        st = simulate(person, 7, 7 + 40, s0=s_wake, doses=doses, dt=1 / 60)
        on = next_crossing(st, awake=False)
        off = next_crossing([x for x in st if x.t >= on.t], awake=True)
        return off.t - on.t
    return (tst([]) - tst(taken)) * 60


def fit(target=60.0) -> float:
    lo, hi = 0.0, 1.0
    for _ in range(30):
        mid = (lo + hi) / 2
        p = Person(caffeine=replace(Person().caffeine, emax=mid))
        if sleep_loss_minutes(p, Dose(17, 400)) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


if __name__ == "__main__":
    e = fit()
    print(f"emax = {e:.3f}")
    p = Person(caffeine=replace(Person().caffeine, emax=round(e, 2)))
    for h in (6, 3, 0):
        print(f"400 mg {h} h before bed -> -{sleep_loss_minutes(p, Dose(23 - h, 400)):.0f} min sleep")
