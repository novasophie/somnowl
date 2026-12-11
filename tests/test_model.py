import math

import pytest

from somnowl.model import CaffeineParams, Dose, Person, SleepParams, calibrate, simulate
from somnowl.model import caffeine as caf
from somnowl.model import sleep as slp
from somnowl.model.simulate import next_crossing


def test_s_rises_when_awake_and_falls_when_asleep():
    p = SleepParams()
    assert slp.step_s(0.2, 1, True, p) > 0.2
    assert slp.step_s(0.6, 1, False, p) < 0.6


def test_published_time_constants():
    p = SleepParams()
    # one time constant of waking from 0 reaches 1 - 1/e
    assert slp.step_s(0.0, p.tau_rise, True, p) == pytest.approx(1 - math.exp(-1))
    # 4.2 h of sleep keeps 1/e of the pressure
    assert slp.step_s(1.0, 4.2, False, p) == pytest.approx(math.exp(-1))


def test_step_is_exact_regardless_of_dt():
    p = SleepParams()
    one = slp.step_s(0.3, 6, True, p)
    s = 0.3
    for _ in range(360):
        s = slp.step_s(s, 1 / 60, True, p)
    assert s == pytest.approx(one)


def test_default_params_match_calibration():
    cal = calibrate(23, 7)
    p = SleepParams()
    assert p.h0 == pytest.approx(cal.h0, abs=1e-3)
    assert p.l0 == pytest.approx(cal.l0, abs=1e-3)


def test_free_running_model_settles_into_23_to_7():
    person = Person()
    s_wake, _ = slp.steady_state(16, 8, person.sleep)
    states = simulate(person, 7, 7 + 24 * 5, s0=s_wake, awake0=True)
    last_day = [st for st in states if st.t >= 7 + 24 * 4]
    onset = next_crossing(last_day, awake=False)
    wake = next_crossing(last_day, awake=True)
    assert onset.t % 24 == pytest.approx(23, abs=0.1)
    assert wake.t % 24 == pytest.approx(7, abs=0.1)


def test_caffeine_peaks_in_plausible_window():
    # literature: plasma peak 15-120 min after oral intake
    assert 0.25 <= caf.time_to_peak(CaffeineParams()) <= 2.0


def test_caffeine_half_life():
    p = CaffeineParams()
    d = [Dose(0, 100)]
    c4, c9 = caf.concentration_mg_l(4, d, p), caf.concentration_mg_l(9, d, p)
    assert c9 / c4 == pytest.approx(0.5, rel=0.02)  # absorption finished by then


def test_coffee_concentration_is_realistic():
    # ~100 mg in a 60 kg person -> low single-digit mg/L peak
    p = CaffeineParams()
    peak = max(caf.concentration_mg_l(t / 60, [Dose(0, 100)], p) for t in range(1, 240))
    assert 1.5 < peak < 4.0


def test_caffeine_hides_but_does_not_remove_pressure():
    person = Person()
    no = simulate(person, 7, 20, s0=0.2)[-1]
    yes = simulate(person, 7, 20, s0=0.2, doses=[Dose(18, 100)])[-1]
    assert yes.s == pytest.approx(no.s)  # true pressure untouched
    assert yes.s_felt < no.s_felt  # felt pressure lower
    assert yes.hidden > 0


def test_late_caffeine_delays_sleep_onset():
    person = Person()
    s_wake, _ = slp.steady_state(16, 8, person.sleep)
    base = next_crossing(simulate(person, 7, 31, s0=s_wake), awake=False)
    late = next_crossing(simulate(person, 7, 31, s0=s_wake, doses=[Dose(17, 100)]), awake=False)
    assert late.t > base.t


def test_schedule_mode_follows_log():
    person = Person()
    states = simulate(person, 20, 34, s0=0.5, schedule=[(26, 32)])  # 02:00-08:00
    assert all(st.awake for st in states if st.t < 25.9)
    assert not any(st.awake for st in states if 26.1 < st.t < 31.9)


def test_caffeine_matches_drake_2013():
    # 400 mg 6 h before bedtime cut objectively measured sleep by ~1 h
    from fit_emax import sleep_loss_minutes
    loss = sleep_loss_minutes(Person(), Dose(17, 400))
    assert 50 <= loss <= 70


def test_closer_to_bedtime_hurts_more():
    from fit_emax import sleep_loss_minutes
    p = Person()
    assert (sleep_loss_minutes(p, Dose(23, 400)) > sleep_loss_minutes(p, Dose(20, 400))
            > sleep_loss_minutes(p, Dose(17, 400)))
