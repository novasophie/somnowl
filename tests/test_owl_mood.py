from datetime import datetime, timedelta

from somnowl.engine import read
from somnowl.pet.owl import SPRITES, mood_for
from somnowl.store import Log


def test_moods_follow_the_model():
    assert mood_for(read(Log(), datetime(2026, 12, 12, 8, 0))) == "happy"
    log = Log()
    now = datetime(2026, 12, 12, 21, 0)
    log.add_drink(160, "Energy drink", now - timedelta(hours=1))
    assert mood_for(read(log, now)) == "wired"
    log = Log()
    log.go_to_sleep(datetime(2026, 12, 10, 23, 0))
    log.wake_up(datetime(2026, 12, 11, 7, 0))
    assert mood_for(read(log, datetime(2026, 12, 12, 4, 0))) == "grumpy"
    log.go_to_sleep(datetime(2026, 12, 12, 4, 30))
    assert mood_for(read(log, datetime(2026, 12, 12, 6, 0))) == "asleep"


def test_every_mood_has_both_frames():
    for m in ("idle", "happy", "sleepy", "grumpy", "wired", "asleep", "blink"):
        assert all((SPRITES / f"owl_{m}_{i}.png").exists() for i in (0, 1))


def test_mood_change_blinks_first_and_eyelids_close_into_sleep():
    from somnowl.pet.owl import T_EYELIDS, T_MOOD, mood_transition
    assert mood_transition("idle", "idle") == []
    assert mood_transition("happy", "wired") == [("blink", T_MOOD)]
    assert mood_transition("sleepy", "asleep") == [("sleepy", T_EYELIDS), ("blink", T_EYELIDS)]


def test_groggy_right_after_waking_then_fine():
    log = Log()
    log.go_to_sleep(datetime(2026, 12, 11, 23, 0))
    log.wake_up(datetime(2026, 12, 12, 7, 0))
    assert mood_for(read(log, datetime(2026, 12, 12, 7, 5))) == "sleepy"  # sleep inertia
    assert mood_for(read(log, datetime(2026, 12, 12, 8, 0))) == "happy"


def test_nights_skip_naps_and_open_sleeps():
    log = Log()
    log.go_to_sleep(datetime(2026, 12, 11, 23, 0)); log.wake_up(datetime(2026, 12, 12, 7, 0))
    log.go_to_sleep(datetime(2026, 12, 12, 14, 0)); log.wake_up(datetime(2026, 12, 12, 14, 30))
    log.go_to_sleep(datetime(2026, 12, 12, 23, 0))
    assert log.nights() == [(datetime(2026, 12, 11, 23, 0), datetime(2026, 12, 12, 7, 0))]
