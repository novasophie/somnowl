"""The ranges the UI shows, and the ensemble they come from."""

from datetime import datetime, timedelta

from somnowl.engine import NO_SPANS, read, spans_for
from somnowl.model import Dose, ensemble
from somnowl.store import Log

NOW = datetime(2026, 12, 12, 21, 0)


def _evening_coffee() -> Log:
    log = Log()
    log.go_to_sleep(datetime(2026, 12, 11, 23, 0))
    log.wake_up(datetime(2026, 12, 12, 7, 0))
    log.add_drink(100, "Coffee", datetime(2026, 12, 12, 17, 0))
    return log


# ---- the ensemble itself -------------------------------------------------

def test_no_member_is_a_saturated_boundary_value():
    """A member whose emax hit the bisection bound is not a fit, so it is out."""
    assert ensemble.MEMBERS
    assert all(0.0 < emax < 0.95 for _, _, _, emax in ensemble.MEMBERS)


def test_the_settings_that_cannot_be_calibrated_are_kept_separate():
    settings = {(hl, ki, tau) for hl, ki, tau, _ in ensemble.MEMBERS}
    assert set(ensemble.UNCALIBRATED).isdisjoint(settings)
    # every one of them is a fast metaboliser: that is the known blind spot
    assert all(hl < ensemble.CALIBRATED_FROM_HALF_LIFE or ki >= 45.0
               for hl, ki, _ in ensemble.UNCALIBRATED)


def test_a_member_still_reproduces_drake():
    """Spot-check that the baked emax values really are the Drake re-fit."""
    from dataclasses import replace

    from fit_emax import sleep_loss_minutes
    from somnowl.model import Person
    from somnowl.model.caffeine import CaffeineParams
    from somnowl.model.sleep import SleepParams, calibrate

    half_life, ki_um, tau_rise, emax = ensemble.MEMBERS[0]
    person = Person(sleep=calibrate(23.0, 7.0, SleepParams(tau_rise=tau_rise)),
                    caffeine=CaffeineParams(half_life=half_life, ki_um=ki_um, emax=emax))
    assert abs(sleep_loss_minutes(person, Dose(17, 400)) - 60.0) < 2.0


def test_variants_keep_what_the_user_told_us():
    log = Log()
    log.settings.body_mass_kg = 95.0
    members = ensemble.variants(log.person(), 23.0, 7.0)
    assert len(members) == len(ensemble.MEMBERS)
    assert all(m.caffeine.body_mass == 95.0 for m in members)  # mass is known, not uncertain
    assert len({m.sleep.tau_rise for m in members}) > 1  # the ensemble really does vary


# ---- the ranges the UI shows ---------------------------------------------

def test_the_single_answer_lies_inside_the_range():
    r = read(_evening_coffee(), NOW)
    low, high = r.gate_span
    assert low <= r.gate_opens <= high
    assert high > low  # caffeine on board: the answer is genuinely uncertain
    lo_h, hi_h = r.hidden_span
    assert lo_h <= r.state.hidden <= hi_h


def test_without_caffeine_the_range_nearly_collapses():
    """The thresholds are re-solved per member, so an empty log is barely uncertain."""
    log = Log()
    log.go_to_sleep(datetime(2026, 12, 11, 23, 0))
    log.wake_up(datetime(2026, 12, 12, 7, 0))
    r = read(log, datetime(2026, 12, 12, 10, 0))
    low, high = r.gate_span
    assert high - low < timedelta(minutes=10)


def test_more_caffeine_widens_the_range():
    small = read(_evening_coffee(), NOW).gate_span
    log = _evening_coffee()
    log.add_drink(300, "Energy drink", datetime(2026, 12, 12, 20, 0))
    big = read(log, NOW).gate_span
    assert big[1] - big[0] > small[1] - small[0]


def test_spans_can_be_skipped_and_added_back():
    log = _evening_coffee()
    cheap = read(log, NOW, spans=False)
    assert cheap.spans == NO_SPANS
    assert "~" in cheap.message  # falls back to the single value

    full = cheap.with_spans(spans_for(log, NOW))
    assert full.gate_span is not None
    assert "\u2013" in full.message  # the message follows the ranges
    assert full.gate_opens == cheap.gate_opens  # and the reading itself is unchanged


def test_an_answer_past_the_horizon_leaves_the_range_open():
    log = Log()
    log.go_to_sleep(datetime(2026, 12, 11, 23, 0))
    log.wake_up(datetime(2026, 12, 12, 7, 0))
    log.add_drink(400, "Energy drink", datetime(2026, 12, 12, 20, 0))
    _, clear_span, _ = spans_for(log, datetime(2026, 12, 12, 22, 30))
    assert clear_span[1] is None  # the slowest member has not cleared within 24 h
    r = read(log, datetime(2026, 12, 12, 22, 30))
    assert "or later" in r.message
