import sys
from datetime import datetime

from somnowl.store import Log, Settings

T = datetime(2026, 12, 12, 20, 0)


def test_undo_reverts_newest_event_in_order():
    log = Log()
    log.go_to_sleep(T.replace(day=11, hour=23))
    log.wake_up(T.replace(hour=7))
    log.add_drink(80, "Espresso", T.replace(hour=9))
    assert log.undo() == "drink" and log.drinks == []
    assert log.undo() == "wake" and log.is_asleep
    assert log.undo() == "sleep" and log.sleeps == []
    assert log.undo() is None


def test_undo_prefers_wake_after_drink():
    log = Log()
    log.add_drink(80, "Espresso", T.replace(hour=1))
    log.go_to_sleep(T.replace(hour=2))
    assert log.undo() == "sleep" and len(log.drinks) == 1


def test_delete_drink_and_old_log_loads(tmp_path):
    log = Log()
    for mg in (10, 20, 30):
        log.add_drink(mg, "x", T)
    log.delete_drink(1)
    assert [d["mg"] for d in log.drinks] == [10, 30]
    p = tmp_path / "log.json"
    p.write_text('{"drinks": [], "sleeps": [], "settings": {"body_mass_kg": 70}}')
    old = Log.load(p)  # file written before the new settings fields existed
    assert old.settings.body_mass_kg == 70 and old.settings.window_pos is None
    old.settings.window_pos = [5, 6]
    old.save(p)
    assert Log.load(p).settings.window_pos == [5, 6]


def test_settings_check():
    assert Settings().check() is None
    assert Settings(usual_bedtime=23, usual_wake=0).check()  # 1 h of sleep
    assert Settings(usual_bedtime=1.5, usual_wake=9.5).check() is None


def test_autostart_command_runs_the_module():
    import shlex
    import subprocess
    from pathlib import Path
    from somnowl import autostart
    exe, flag, code, root = shlex.split(autostart.command(), posix=False)
    if sys.platform == "win32":  # pythonw.exe keeps the console window away at login
        assert "pythonw" in exe.lower()
    assert flag == "-c" and "run_module('somnowl'" in code
    # same code, but only check somnowl is importable from anywhere (login starts in System32)
    probe = code.strip('"').replace("runpy.run_module('somnowl', run_name='__main__')",
                                    "sys.exit(__import__('importlib.util').util.find_spec('somnowl') is None)")
    assert subprocess.run([sys.executable, "-I", "-c", probe, root.strip('"')], cwd=Path.home()).returncode == 0


def test_owl_scale_round_trips_and_old_logs_default_to_medium(tmp_path):
    p = tmp_path / "log.json"
    p.write_text('{"drinks": [], "sleeps": [], "settings": {"window_pos": [1, 2]}}')
    log = Log.load(p)  # written before owl_scale existed
    assert log.settings.owl_scale == 2
    for s in (1, 3):  # old values keep their meaning: 1 Small, 3 Large
        log.settings.owl_scale = s
        log.save(p)
        assert Log.load(p).settings.owl_scale == s


def test_unusual_but_valid_schedule_survives_reload(tmp_path):
    p = tmp_path / "log.json"
    log = Log()
    log.settings.usual_bedtime, log.settings.usual_wake = 12.0, 20.0  # night shift
    log.save(p)
    s = Log.load(p).settings
    assert (s.usual_bedtime, s.usual_wake) == (12.0, 20.0)


def test_old_nights_only_still_assume_usual_sleep():
    from datetime import datetime
    from somnowl.store import reference_midnight
    log = Log()
    log.go_to_sleep(datetime(2026, 11, 1, 23)); log.wake_up(datetime(2026, 11, 2, 7))
    now = datetime(2026, 12, 12, 12)
    schedule, _ = log.to_model(now, reference_midnight(now))
    assert len(schedule) >= 6  # usual nights fill the simulated week, not "awake since November"
    log.add_drink(50, "Tea", datetime(2026, 12, 11, 10))
    log.drinks[-1]["time"] = "2026-12-11 10:00:00"  # hand-edited, space separator
    assert Log._parse({"drinks": log.drinks}).drinks[-1]["time"] == "2026-12-11T10:00:00"
