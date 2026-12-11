from datetime import datetime, timedelta

from somnowl.engine import read
from somnowl.store import Log


def test_fresh_install_is_not_sleep_deprived():
    r = read(Log(), datetime(2026, 12, 12, 10, 0))
    assert r.state.awake
    assert r.state.drowsiness < 0.5  # 3 h after a usual 07:00 wake


def test_evening_coffee_hides_pressure_and_pushes_gate_later():
    now = datetime(2026, 12, 12, 21, 0)
    plain = read(Log(), now)
    log = Log()
    log.add_drink(160, "Energy drink (500 ml)", now - timedelta(hours=1))
    wired = read(log, now)
    assert wired.state.hidden > 0.05
    assert wired.gate_opens > plain.gate_opens
    assert wired.caffeine_clear is not None


def test_all_nighter_shows_high_drowsiness():
    log = Log()
    log.go_to_sleep(datetime(2026, 12, 10, 23, 0))
    log.wake_up(datetime(2026, 12, 11, 7, 0))
    r = read(log, datetime(2026, 12, 12, 4, 0))  # awake 21 h
    assert r.state.drowsiness > 1.0


def test_round_trip(tmp_path):
    log = Log()
    log.add_drink(80, "Espresso (single)")
    log.go_to_sleep()
    p = tmp_path / "log.json"
    log.save(p)
    back = Log.load(p)
    assert back.drinks == log.drinks and back.is_asleep
