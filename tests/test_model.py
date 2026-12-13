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


def test_20_min_nap_lowers_s_by_exact_decay():
    person = Person()
    s_wake, _ = slp.steady_state(16, 8, person.sleep)
    no = simulate(person, 7, 15, s0=s_wake, schedule=[])
    nap = simulate(person, 7, 15, s0=s_wake, schedule=[(14, 14 + 1 / 3)])
    s14 = next(x.s for x in no if x.t >= 14 - 1e-9)
    after = next(x for x in nap if x.t >= 14 + 1 / 3 - 1e-9)
    # during sleep S decays with tau_d: 20 min keeps exp(-(1/3)/4.2) ≈ 92 % of it
    assert after.s == pytest.approx(s14 * math.exp(-(1 / 3) / 4.2), rel=1e-6)
    drop = s14 - after.s
    assert 0.02 < drop < 0.06  # a dent, not a night: ~0.03 from ~0.38
    # the nap ends on schedule, no free-running "night"
    assert all(x.awake for x in nap if x.t > 14 + 1 / 3 + 0.01)


def test_nap_does_not_move_gates_or_get_used_as_a_night():
    from datetime import datetime
    from somnowl.store import Log
    person = Person()
    a = simulate(person, 7, 20, s0=0.2, schedule=[])
    b = simulate(person, 7, 20, s0=0.2, schedule=[(14, 14.5)])
    assert [x.upper for x in a] == [x.upper for x in b]
    log = Log()
    for d in range(1, 4):  # three nights at 23:30-07:30 plus a nap each afternoon
        log.sleeps.append({"start": datetime(2026, 1, d, 23, 30).isoformat(),
                           "end": datetime(2026, 1, d + 1, 7, 30).isoformat()})
        log.sleeps.append({"start": datetime(2026, 1, d + 1, 14).isoformat(),
                           "end": datetime(2026, 1, d + 1, 14, 20).isoformat()})
    assert log.suggest_schedule() == (23.5, 7.5)


def test_sleep_inertia_decays_after_waking_and_leaves_s_alone():
    person = Person()
    st = simulate(person, 0, 12, s0=0.6, schedule=[(-1, 7)])
    at = lambda t: next(x for x in st if x.t >= t - 1e-9)
    assert at(6).inertia == 0.0  # asleep
    assert at(7).inertia == pytest.approx(1.0)
    tau = person.sleep.inertia_tau
    assert at(7 + tau).inertia == pytest.approx(math.exp(-1), abs=0.03)
    assert at(10).inertia < 0.01  # gone within a few hours (Jewett 1999: 2-4 h)
    plain = simulate(Person(sleep=SleepParams(inertia_tau=1e-9)), 0, 12, s0=0.6, schedule=[(-1, 7)])
    assert [x.s for x in st] == [x.s for x in plain]
    assert [x.drowsiness for x in st] == [x.drowsiness for x in plain]


def test_tolerance_reduces_caffeine_effect_and_defaults_to_none():
    from dataclasses import replace
    from fit_emax import sleep_loss_minutes
    assert CaffeineParams().tolerance == 0.0
    tol = Person(caffeine=replace(CaffeineParams(), tolerance=0.5))
    full, half = sleep_loss_minutes(Person(), Dose(17, 400)), sleep_loss_minutes(tol, Dose(17, 400))
    assert 0 < half < full
    s = simulate(tol, 7, 20, s0=0.2)[-1]
    assert s.s == pytest.approx(simulate(Person(), 7, 20, s0=0.2)[-1].s)  # S untouched


def test_skewed_circadian_is_opt_in_and_default_is_the_sinusoid():
    p = SleepParams()
    assert not p.skewed
    for t in range(0, 24):
        assert slp.circadian(t, p) == pytest.approx(math.sin(2 * math.pi * (t - p.phase) / 24))
    sk = calibrate(23, 7, SleepParams(skewed=True))
    assert sk.skewed and slp.circadian(17, sk) != pytest.approx(slp.circadian(17, p))
    # calibration still yields a stable 23-07 cycle with the skewed form
    s_wake, _ = slp.steady_state(16, 8, sk)
    states = simulate(Person(sleep=sk), 7, 7 + 24 * 5, s0=s_wake)
    last = [x for x in states if x.t >= 7 + 24 * 4]
    assert next_crossing(last, awake=False).t % 24 == pytest.approx(23, abs=0.1)
    assert next_crossing(last, awake=True).t % 24 == pytest.approx(7, abs=0.1)


def test_schedule_suggestion_needs_three_nights():
    from datetime import datetime
    from somnowl.store import Log
    log = Log()
    nights = [((1, 23, 0), (2, 7, 0)), ((2, 0, 30), (3, 8, 0)), ((3, 23, 30), (4, 6, 30))]
    for (d0, h0, m0), (d1, h1, m1) in nights[:2]:
        log.sleeps.append({"start": datetime(2026, 1, d0, h0, m0).isoformat(),
                           "end": datetime(2026, 1, d1, h1, m1).isoformat()})
    assert log.suggest_schedule() is None
    (d0, h0, m0), (d1, h1, m1) = nights[2]
    log.sleeps.append({"start": datetime(2026, 1, d0, h0, m0).isoformat(),
                       "end": datetime(2026, 1, d1, h1, m1).isoformat()})
    log.sleeps.append({"start": datetime(2026, 1, 5, 1).isoformat(), "end": None})  # open: ignored
    assert log.suggest_schedule() == (23.5, 7.0)  # median across midnight, not 16:10


def test_new_settings_load_and_validate():
    from somnowl.store import Log, Settings
    old = Log._parse({"settings": {"body_mass_kg": 70}})  # an old log.json
    assert old.settings.caffeine_tolerance == 0.0 and not old.settings.skewed_circadian
    assert old.person().caffeine.tolerance == 0.0
    ok = Log._parse({"settings": {"caffeine_tolerance": 0.3, "skewed_circadian": True}})
    assert ok.person().caffeine.tolerance == 0.3 and ok.person().sleep.skewed
    # a bad setting resets to its default instead of quarantining the whole log
    bad = Log._parse({"settings": {"caffeine_tolerance": 2, "skewed_circadian": "yes", "body_mass_kg": 0,
                                   "window_pos": "x", "nope": 1}})
    assert bad.settings == Settings()


def test_closer_to_bedtime_hurts_more():
    from fit_emax import sleep_loss_minutes
    p = Person()
    assert (sleep_loss_minutes(p, Dose(23, 400)) > sleep_loss_minutes(p, Dose(20, 400))
            > sleep_loss_minutes(p, Dose(17, 400)))
