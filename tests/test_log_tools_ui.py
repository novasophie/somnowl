"""Edit-my-drinks dialog, weekly summary, CSV export and where they show up in the menus."""
import os
from datetime import datetime, timedelta

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QFileDialog, QPushButton

from somnowl.pet.app import PetWindow
from somnowl.pet.my_drinks import MyDrinksDialog
from somnowl.pet.weekly import WeeklyDialog
from somnowl.store import Log, Settings

app = QApplication.instance() or QApplication([])


def _texts(menu):
    return [a.text() for a in menu.actions()]


def test_my_drinks_dialog_adds_renames_deletes():
    s = Settings(my_drinks=[["Yerba", 85], ["Old", 10]])
    d = MyDrinksDialog(s)
    assert not d.grab().isNull()
    d.rows[0][1].setText("Yerba mate")  # rename
    d.rows[1][0].findChild(QPushButton).click()  # delete "Old"
    d.add_row("", 120)
    d.accept()  # blank name: refused, settings untouched
    assert d.error.isVisibleTo(d) and s.my_drinks == [["Yerba", 85], ["Old", 10]]
    d.rows[-1][1].setText("Flat white")
    d.accept()
    assert s.my_drinks == [["Yerba mate", 85], ["Flat white", 120]]


def test_my_drinks_cancel_keeps_presets():
    s = Settings(my_drinks=[["Yerba", 85]])
    d = MyDrinksDialog(s)
    d.rows[0][1].setText("changed")
    d.reject()
    assert s.my_drinks == [["Yerba", 85]]


def test_my_drinks_appear_in_menus_and_chips():
    log = Log(settings=Settings(my_drinks=[["Oat & honey latte", 130]]))
    win = PetWindow(log)
    m = win._context_menu()
    drink = next(a.menu() for a in m.actions() if a.menu() and "drank" in a.text())
    assert "Oat && honey latte\t130 mg" in _texts(drink) and "&Edit my drinks…" in _texts(drink)
    assert "&Weekly summary…" in _texts(m) and "E&xport log as CSV…" in _texts(m)
    chips = m.actions()[0].defaultWidget().findChildren(QPushButton)
    assert [c.text() for c in chips] == ["Oat && honey latte 130"]  # no drinks yet: own presets fill in
    win._fill_tray_menu()
    quick = next(a.menu() for a in win._tray_menu.actions() if a.menu())
    assert "Oat && honey latte\t130 mg" in _texts(quick)
    assert "&Weekly summary…" in _texts(win._tray_menu)


def test_weekly_dialog_renders_empty_and_full():
    assert not WeeklyDialog(Log()).grab().isNull()
    log = Log()
    now = datetime(2026, 12, 12, 20, 0)
    for i in range(6):
        day = now - timedelta(days=i)
        log.add_drink(80, "Espresso", day.replace(hour=9))
        log.add_drink(100, "Club-Mate", day.replace(hour=16))
    log.go_to_sleep(now.replace(day=11, hour=23, minute=40))
    log.wake_up(now.replace(hour=7, minute=10))
    assert not WeeklyDialog(log, now=now).grab().isNull()


def test_export_csv_menu_action_writes_file(tmp_path, monkeypatch):
    target = tmp_path / "x.csv"
    seen = []
    monkeypatch.setattr(QFileDialog, "getSaveFileName",
                        lambda *a: (seen.append(a[2]), (str(target), ""))[1])
    log = Log()
    log.add_drink(80, "Espresso")
    PetWindow(log)._export_csv()
    assert seen[0].endswith(f"somnowl-log-{datetime.now():%Y-%m-%d}.csv")
    assert target.read_text(encoding="utf-8").startswith("time,label,mg")
