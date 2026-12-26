"""The parameter ensemble behind every range Somnowl shows. GENERATED FILE.

Rebuild with `python tools/fit_ensemble.py`; that script explains why the
ensemble is built this way. Do not edit by hand.

Each member is one setting of the three parameters that move the sleep
gate, with caffeine efficacy emax re-fitted so that the member still
reproduces Drake et al. 2013. Without that re-fit a range would count the
same uncertainty twice, because one calibration point fixes roughly the
product of emax and K_i rather than either on its own.
"""

from __future__ import annotations

from dataclasses import replace

from .caffeine import CaffeineParams
from .simulate import Person
from .sleep import calibrate

# (caffeine half-life in h, K_i in uM, tau_rise in h, emax re-fitted to Drake)
Member = tuple[float, float, float, float]

#: Settings where the re-fit succeeded. These are what a range spans.
MEMBERS: tuple[Member, ...] = (
    (3.0, 10.0, 14.1, 0.3398),
    (3.0, 20.0, 14.1, 0.5366),
    (5.0, 10.0, 14.1, 0.2183),
    (5.0, 20.0, 14.1, 0.3007),
    (5.0, 45.0, 14.1, 0.5104),
    (7.0, 10.0, 14.1, 0.1865),
    (7.0, 20.0, 14.1, 0.2489),
    (7.0, 45.0, 14.1, 0.3906),
    (9.5, 10.0, 14.1, 0.1722),
    (9.5, 20.0, 14.1, 0.2177),
    (9.5, 45.0, 14.1, 0.3298),
    (3.0, 10.0, 18.18, 0.3568),
    (3.0, 20.0, 18.18, 0.5604),
    (5.0, 10.0, 18.18, 0.2285),
    (5.0, 20.0, 18.18, 0.3165),
    (5.0, 45.0, 18.18, 0.5460),
    (7.0, 10.0, 18.18, 0.1967),
    (7.0, 20.0, 18.18, 0.2586),
    (7.0, 45.0, 18.18, 0.4109),
    (9.5, 10.0, 18.18, 0.1825),
    (9.5, 20.0, 18.18, 0.2308),
    (9.5, 45.0, 18.18, 0.3518),
    (3.0, 10.0, 26.4, 0.3819),
    (3.0, 20.0, 26.4, 0.5958),
    (5.0, 10.0, 26.4, 0.2480),
    (5.0, 20.0, 26.4, 0.3452),
    (5.0, 45.0, 26.4, 0.5793),
    (7.0, 10.0, 26.4, 0.2181),
    (7.0, 20.0, 26.4, 0.2870),
    (7.0, 45.0, 26.4, 0.4518),
    (9.5, 10.0, 26.4, 0.2002),
    (9.5, 20.0, 26.4, 0.2559),
    (9.5, 45.0, 26.4, 0.3799),
)

#: Settings where no emax at all reproduces the calibration, so the model
#: has no validated answer there. Kept on record, deliberately left out of
#: every range: a boundary value is not a prediction. They are the fast
#: metabolisers and the weakest-binding corner, the model's known blind
#: spot (docs/SCIENCE.md 5b).
UNCALIBRATED: tuple[tuple[float, float, float], ...] = (
    (1.5, 10.0, 14.1),
    (1.5, 20.0, 14.1),
    (1.5, 45.0, 14.1),
    (3.0, 45.0, 14.1),
    (1.5, 10.0, 18.18),
    (1.5, 20.0, 18.18),
    (1.5, 45.0, 18.18),
    (3.0, 45.0, 18.18),
    (1.5, 10.0, 26.4),
    (1.5, 20.0, 26.4),
    (1.5, 45.0, 26.4),
    (3.0, 45.0, 26.4),
)

#: The fastest caffeine half-life the ensemble can still vouch for, in hours.
CALIBRATED_FROM_HALF_LIFE = 3.0


def variants(person: Person, bedtime: float, wake: float) -> list[Person]:
    """`person` once per ensemble member, keeping everything else theirs.

    `bedtime` and `wake` are the user's own usual hours. The thresholds are
    re-solved against them at each tau_rise, so a member varies the shape of
    the pressure build-up without moving the rhythm it is anchored to.

    Body mass is not varied and emax is not re-fitted for it: the user told
    us their mass, and a heavier person genuinely reaching a lower
    concentration is the model working, not uncertainty about it.
    """
    out = []
    for half_life, ki_um, tau_rise, emax in MEMBERS:
        sleep = calibrate(bedtime, wake, replace(person.sleep, tau_rise=tau_rise))
        out.append(replace(person, sleep=sleep,
                           caffeine=replace(person.caffeine, half_life=half_life,
                                            ki_um=ki_um, emax=emax)))
    return out
