"""Desktop window, menu, timers and the 3 AM nudge."""

from __future__ import annotations

import sys
from datetime import datetime, timedelta
from pathlib import Path

from PySide6.QtCore import QLockFile, QPoint, QRect, Qt, QTimer
from PySide6.QtGui import QColor, QGuiApplication, QKeySequence, QPainter, QPixmap, QShortcut
from PySide6.QtWidgets import (QApplication, QFileDialog, QHBoxLayout, QInputDialog, QLabel, QMenu,
                               QMessageBox, QPushButton, QSystemTrayIcon, QVBoxLayout, QWidget,
                               QWidgetAction)

from .. import autostart, engine
from ..drinks import DRINKS
from ..store import Log, data_dir, short_label
from . import icons, theme
from .owl import SIZES, SPRITES, OwlWidget
from .toast import UndoToast

CHIP_QSS = """
QPushButton#chip { background: #2B293F; border: 2px solid #08071A; border-bottom: 4px solid #13112a;
                   padding: 2px 8px; }
QPushButton#chip:hover { background: #3E3B66; }
"""


class PetWindow(QWidget):
    def __init__(self, log: Log):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.log = log
        self.owl = OwlWidget(self, log.settings.owl_scale)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.owl)
        self._drag: QPoint | None = None
        self._snoozed_until: datetime | None = None
        self._nudge: NudgeOverlay | None = None
        self._actions: list[tuple] = []  # (menu text, toast text after undo, revert() -> bool); Ctrl+Z pops
        self.toast = UndoToast(self._undo)

        self.adjustSize()
        self.move(self._start_pos())
        self._make_tray()
        QShortcut(QKeySequence.Undo, self, self._undo)
        self.setAccessibleName("Somnowl")

        self.timer = QTimer(self, interval=30_000, timeout=self.refresh)
        self.timer.start()
        self._spans, self._spans_at = engine.NO_SPANS, None
        self.refresh()

    # ---- state -------------------------------------------------------
    #: The ensemble ranges cost about ten plain readings, and move by a minute
    #: or two an hour, so they are reused between refreshes rather than redone
    #: every 30 s: the owl animates on its own timer and would stutter.
    SPAN_MAX_AGE = timedelta(minutes=5)

    def _spans_stale(self, r: engine.Reading) -> bool:
        if self._spans_at is None or r.now - self._spans_at > self.SPAN_MAX_AGE:
            return True
        span, gate = self._spans[0], r.gate_opens
        if span is None or gate is None:
            return False
        low, high = span
        return not (low <= gate and (high is None or gate <= high))  # drifted outside

    def refresh(self):
        r = engine.read(self.log, spans=False)
        if self._spans_stale(r):
            self._spans, self._spans_at = engine.spans_for(self.log, r.now), r.now
        self.reading = r.with_spans(self._spans)
        self.owl.set_reading(self.reading)
        self._apply_owl_scale()  # picks up a size changed in the Settings dialog
        st = self.reading.state
        self.setAccessibleDescription(self.reading.message)
        self.setToolTip(f"Process S {st.s:.2f}  ·  felt {st.s_felt:.2f}  ·  "
                        f"receptors blocked {st.occupancy:.0%}")
        self.tray.setIcon(icons.tray_icon(st.hidden > 0.02, self.log.is_asleep))
        self.tray.setToolTip(self.reading.message)
        self._maybe_nudge()

    def _commit(self):
        self.log.save()
        self._spans_at = None  # the log changed: the ranges are about to be wrong
        self.refresh()

    # ---- owl size ----------------------------------------------------
    def _apply_owl_scale(self):
        """Resize to the chosen owl size, keeping the bottom-right corner where it was."""
        if self.owl.scale == self.log.settings.owl_scale:
            return
        br = self.geometry().bottomRight()
        self.owl.set_scale(self.log.settings.owl_scale)
        self.adjustSize()
        area = self.screen().availableGeometry()  # a grown owl in a corner must not slide off-screen
        self.move(max(area.left(), min(br.x() + 1, area.right() + 1) - self.width()),
                  max(area.top(), min(br.y() + 1, area.bottom() + 1) - self.height()))
        if self.log.settings.position_locked:
            self.log.settings.window_pos = [self.x(), self.y()]

    def _set_owl_scale(self, s: int):
        self.log.settings.owl_scale = max(1, min(3, s))
        self._apply_owl_scale()
        self.log.save()

    def wheelEvent(self, e):
        if e.modifiers() & Qt.ControlModifier and e.angleDelta().y():
            self._set_owl_scale(self.owl.scale + (1 if e.angleDelta().y() > 0 else -1))
        else:
            super().wheelEvent(e)

    def _log_drink(self, mg: float, label: str):
        self.log.add_drink(mg, label)
        d, name = self.log.drinks[-1], short_label(label)
        when = datetime.fromisoformat(d["time"])
        act = self._push(f"{name} {when:%H:%M}", f"Removed {name}.", lambda: self._drop(self.log.drinks, d))
        self._commit()
        self.owl.hop()
        self.toast.show_logged(name, mg, when, self.frameGeometry(), lambda: self._undo(act))

    def _delete_drink(self, i: int):
        d = self.log.drinks[i]
        self.log.delete_drink(i)
        name = short_label(d.get("label") or f"{float(d['mg']):g} mg")
        act = self._push(f"remove {name}", f"Restored {name}.", lambda: self.log.drinks.insert(i, d) or True)
        self._commit()
        self.toast.show_deleted(name, self.frameGeometry(), lambda: self._undo(act))

    def _sleep(self):
        if self.log.is_asleep:  # a stale menu: nothing new to log or undo
            return
        self.log.go_to_sleep()
        rec = self.log.sleeps[-1]
        self._push(f"Bedtime {rec['start'][11:16]}", "Removed Bedtime.",
                   lambda: rec["end"] is None and self._drop(self.log.sleeps, rec))
        self._commit()

    def _wake(self):
        if not self.log.is_asleep:
            return
        self.log.wake_up()
        rec = self.log.sleeps[-1]
        end = rec["end"]

        def revert() -> bool:
            if self.log.sleeps[-1] is not rec or rec["end"] != end:
                return False
            rec["end"] = None
            return True
        self._push(f"Wake-up {end[11:16]}", "Removed Wake-up.", revert)
        self._commit()

    def _start_pos(self) -> QPoint:
        """The locked spot if it's still on some screen (monitors come and go), else centre screen."""
        s = self.log.settings
        if s.position_locked and s.window_pos:
            p = QPoint(*s.window_pos)
            if QGuiApplication.screenAt(QRect(p, self.size()).center()):
                return p
        screen = QGuiApplication.primaryScreen().availableGeometry()
        return screen.center() - QPoint(self.width() // 2, self.height() // 2)

    def _toggle_lock(self):
        s = self.log.settings
        s.position_locked = not s.position_locked
        if s.position_locked:
            s.window_pos = [self.x(), self.y()]
        self.log.save()
        self.toast.show_note("Position locked." if s.position_locked else "Position unlocked.",
                             self.frameGeometry())

    def _lock_action(self, m: QMenu):
        a = m.addAction("&Lock position here", self._toggle_lock)
        a.setCheckable(True)
        a.setChecked(self.log.settings.position_locked)

    # ---- menus -------------------------------------------------------
    def _drink_menu(self, parent: QMenu, title: str = "I &drank…", recent: bool = False) -> QMenu:
        drink = parent.addMenu(icons.px_icon("cup"), title)

        def add(label: str, mg: float):
            drink.addAction(f"{label.replace('&', '&&')}\t{mg:g} mg", lambda: self._log_drink(mg, label))

        if recent and (items := self.log.recent_drinks()):
            for label, mg in items:
                add(label, mg)
            drink.addSeparator()
        if mine := self.log.settings.my_drinks:
            for label, mg in mine:
                add(label, mg)
            drink.addSeparator()
        for label, mg in DRINKS:
            add(label, mg)
        drink.addSeparator()
        drink.addAction(icons.px_icon("plus"), "&Custom amount…", self._custom_drink)
        drink.addAction(icons.px_icon("gear"), "&Edit my drinks…", self._edit_drinks)
        return drink

    def _quick_row(self, menu: QMenu) -> QWidgetAction | None:
        """'Quick log' heading plus one-click chips: the newest distinct drinks, topped up to 3
        with the user's own presets."""
        recent = self.log.recent_drinks()
        mine = [(label, float(mg)) for label, mg in self.log.settings.my_drinks]
        recent += [p for p in mine if p not in recent][:3 - len(recent)]
        if not recent:
            return None
        box = QWidget()
        box.setStyleSheet(CHIP_QSS)
        lay = QVBoxLayout(box)
        lay.setContentsMargins(10, 6, 8, 6)
        lay.setSpacing(6)
        head = QLabel("QUICK LOG")
        head.setProperty("role", "overline")
        lay.addWidget(head)
        row = QHBoxLayout()
        row.setSpacing(6)
        for label, mg in recent:
            chip = QPushButton(f"{short_label(label).replace('&', '&&')} {mg:g}")
            chip.setObjectName("chip")
            chip.setToolTip(f"{label}, {mg:g} mg")
            chip.clicked.connect(lambda _=False, l=label, mg=mg: (menu.close(), self._log_drink(mg, l)))
            row.addWidget(chip)
        row.addStretch()
        lay.addLayout(row)
        act = QWidgetAction(menu)
        act.setDefaultWidget(box)
        return act

    def _add_sleep_and_undo(self, m: QMenu):
        if self.log.is_asleep:
            m.addAction(icons.px_icon("sun"), "I'm &awake", self._wake)
        else:
            m.addAction(icons.px_icon("moon"), "Going to &sleep", self._sleep)
        last = self._actions[-1][0] if self._actions else None
        text = f"&Undo: {last.replace('&', '&&')}" if last else "&Undo"
        undo = m.addAction(icons.px_icon("undo"), text, self._undo)  # no "Ctrl+Z" hint: the pixel font draws Z like 2; the shortcut still works
        undo.setEnabled(last is not None)

    def _make_tray(self):
        self.tray = QSystemTrayIcon(icons.tray_icon(), self)
        self._tray_menu = QMenu()  # QSystemTrayIcon doesn't take ownership of its menu
        self._tray_menu.aboutToShow.connect(self._fill_tray_menu)  # undo label and sleep state change
        self._fill_tray_menu()
        self.tray.setContextMenu(self._tray_menu)
        self.tray.activated.connect(lambda why: why == QSystemTrayIcon.Trigger and self._toggle_owl())
        self.tray.show()

    def _fill_tray_menu(self):
        m = self._tray_menu
        for a in m.actions():
            if a.menu():
                a.menu().deleteLater()
        m.clear()
        m.addAction(icons.px_icon("eye"), "&Hide owl" if self.isVisible() else "S&how owl",
                    self._toggle_owl)
        self._lock_action(m)
        self._drink_menu(m, "&Quick log", recent=True)
        self._add_sleep_and_undo(m)
        m.addSeparator()
        m.addAction(icons.px_icon("chart"), "Show my &curves", self._show_curves)
        m.addAction("&Weekly summary…", self._show_week)
        m.addAction("&Basics tour…", self._show_tour)
        m.addAction(icons.px_icon("pause"),
                    "&Resume nudge" if self._nudge_paused() else "&Pause nudge tonight",
                    self._toggle_nudge_pause)
        m.addAction(icons.px_icon("gear"), "Se&ttings…", self._settings)
        m.addSeparator()
        m.addAction(icons.px_icon("power"), "&Quit Somnowl", QApplication.quit)

    def _toggle_owl(self):
        self.setVisible(not self.isVisible())
        if self.isVisible():
            self.raise_()
        else:  # the owl has no taskbar button, so say where it went
            self.toast.show_hint("Owl hidden", "Click the owl icon in the taskbar tray, by the clock "
                                 "(under ^ if you can't see it), to bring it back.", self.frameGeometry())

    # ---- mouse -------------------------------------------------------
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._drag = e.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self._moved = False

    def mouseMoveEvent(self, e):
        if self._drag is not None and not self.log.settings.position_locked:
            self.move(e.globalPosition().toPoint() - self._drag)
            self._moved = True

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and not getattr(self, "_moved", True):
            self.owl.bubble = not self.owl.bubble
            self.owl.update()
        self._drag = None

    def contextMenuEvent(self, e):
        m = self._context_menu()
        m.exec(e.globalPos())
        m.deleteLater()  # parented to the window: would pile up one per right-click

    def _context_menu(self) -> QMenu:
        m = QMenu(self)
        if quick := self._quick_row(m):
            m.addAction(quick)
        self._drink_menu(m)
        self._add_sleep_and_undo(m)
        recent = m.addMenu("Delete a &recent drink")
        n = len(self.log.drinks)
        for i in range(n - 1, max(-1, n - 11), -1):  # newest first, last 10
            d = self.log.drinks[i]
            recent.addAction(f"{d['time'][5:16].replace('T', '  ')}  ·  {d.get('label', '')}  ·  "
                             f"{float(d['mg']):g} mg",
                             lambda i=i: self._delete_drink(i))
        recent.setEnabled(n > 0)
        m.addSeparator()
        m.addAction(icons.px_icon("chart"), "Show my &curves", self._show_curves)
        m.addAction("&Weekly summary…", self._show_week)
        m.addAction("&Basics tour…", self._show_tour)
        m.addAction("E&xport log as CSV…", self._export_csv)
        m.addAction(icons.px_icon("gear"), "Se&ttings…", self._settings)
        size = m.addMenu("Owl si&ze")
        for s, name in SIZES.items():
            a = size.addAction(name, lambda s=s: self._set_owl_scale(s))
            a.setCheckable(True)
            a.setChecked(s == self.owl.scale)
        self._lock_action(m)
        m.addAction(icons.px_icon("eye"), "&Hide owl", self._toggle_owl)
        m.addSeparator()
        m.addAction(icons.px_icon("power"), "&Quit", QApplication.quit)
        return m

    # ---- actions -----------------------------------------------------
    def _push(self, label: str, done: str, revert) -> tuple:
        act = (label, done, revert)
        self._actions.append(act)
        del self._actions[:-20]
        return act

    @staticmethod
    def _drop(items: list, item) -> bool:
        """Remove exactly this entry (by identity); False if it's already gone."""
        for i, x in enumerate(items):
            if x is item:
                del items[i]
                return True
        return False

    def _undo(self, act: tuple | None = None):
        """Ctrl+Z / menu: newest action. Toast button: the action it names, wherever it is."""
        if act is None:
            act = self._actions[-1] if self._actions else None
        if act is None or not any(a is act for a in self._actions):
            return
        self._actions = [a for a in self._actions if a is not act]
        if act[2]():
            self._commit()
            self.toast.show_note(act[1], self.frameGeometry())

    def _nudge_paused(self) -> bool:
        return self._snoozed_until is not None and datetime.now() < self._snoozed_until

    def _toggle_nudge_pause(self):
        """'Pause nudge tonight' = snooze until the next 06:00, when the nudge window ends anyway."""
        if self._nudge_paused():
            self._snoozed_until = None
            return
        now = datetime.now()
        six = now.replace(hour=6, minute=0, second=0, microsecond=0)
        self._snoozed_until = six if six > now else six + timedelta(days=1)

    def _custom_drink(self):
        mg, ok = QInputDialog.getDouble(self, "Somnowl", "Caffeine (mg):", 100, 1, 1000, 0)
        if ok:
            self._log_drink(mg, "Custom")

    def _settings(self):
        from .settings import SettingsDialog
        if SettingsDialog(self.log.settings, self, log=self.log).exec():
            autostart.set_enabled(self.log.settings.start_with_windows)
            self._commit()

    def _show_curves(self):
        from .curves import CurvesDialog
        CurvesDialog(self.log, self).exec()

    def _show_tour(self):
        from .tour import Tour
        Tour(self).exec()

    def _show_week(self):
        from .weekly import WeeklyDialog
        WeeklyDialog(self.log, self).exec()

    def _edit_drinks(self):
        from .my_drinks import MyDrinksDialog
        if MyDrinksDialog(self.log.settings, self).exec():
            self.log.save()

    def _export_csv(self):
        default = str(Path.home() / f"somnowl-log-{datetime.now():%Y-%m-%d}.csv")
        path, _ = QFileDialog.getSaveFileName(self, "Export log as CSV", default, "CSV files (*.csv)")
        if path:
            try:
                self.log.export_csv(Path(path))
            except OSError as err:  # e.g. the file is open in Excel
                QMessageBox.warning(self, "Somnowl", f"Couldn't write {path}:\n{err.strerror}")

    # ---- the 3 AM owl ------------------------------------------------
    def _maybe_nudge(self):
        s = self.log.settings
        if (not s.nudge_enabled or self.log.is_asleep or self._nudge is not None
                or QApplication.activeModalWidget()):  # never cover a dialog the user is in
            return
        now = datetime.now()
        if self._snoozed_until and now < self._snoozed_until:
            return
        if (start := self._nudge_window_start(now)) is None:
            return
        # just woke up inside tonight's window (e.g. "I'm awake" at 04:00): leave them be
        if self.log.sleeps and (end := self.log.sleeps[-1]["end"]) and datetime.fromisoformat(end) >= start:
            return
        self._nudge = NudgeOverlay(self.reading, self._nudge_sleep, self._nudge_snooze)
        self._nudge.showFullScreen()
        self.owl.react("startle")

    def _nudge_window_start(self, now: datetime) -> datetime | None:
        """When tonight's nudge window (nudge_time until 06:00) opened, or None if we're outside it."""
        try:
            hh, mm = map(int, self.log.settings.nudge_time.split(":"))
        except ValueError:
            return None
        start = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if hh >= 6 and now.hour < 6:  # evening nudge time, now after midnight
            start -= timedelta(days=1)
        if hh < 6 and now.hour >= 6:  # night nudge time, now daytime: tonight's window opens later
            start += timedelta(days=1)
        six = now.replace(hour=6, minute=0, second=0, microsecond=0)
        end = six if now.hour < 6 else six + timedelta(days=1)
        return start if start <= now < end else None

    def _nudge_sleep(self):
        self._close_nudge()
        self._sleep()

    def _nudge_snooze(self):
        self._snoozed_until = datetime.now() + timedelta(minutes=15)
        self._close_nudge()

    def _close_nudge(self):
        if nudge := self._nudge:
            self._nudge = None
            nudge._on_close = None
            nudge.close()
            nudge.deleteLater()


class NudgeOverlay(QWidget):
    """Full-screen 'go to bed' card. Snooze unlocks after 10 s: annoying, never a trap."""

    def __init__(self, reading: engine.Reading, on_sleep, on_snooze):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        st = reading.state
        self.setAccessibleName("It's late")
        lay = QVBoxLayout(self)
        lay.setAlignment(Qt.AlignCenter)
        lay.setSpacing(16)
        owl = QLabel(alignment=Qt.AlignCenter)
        owl.setPixmap(QPixmap(str(SPRITES / "owl_grumpy_0.png")))
        title = QLabel(f"It's {reading.now:%H:%M}. Bed?")
        title.setProperty("role", "display")  # app QSS wins over setFont, so style by role
        body = QLabel(
            f"Your sleep pressure is {st.s:.2f} (sleep gate {st.upper:.2f}).\n"
            + (f"Caffeine is hiding {st.hidden:.2f} of it, so you feel more awake than you are.\n"
               if st.hidden > 0.02 else "")
            + "Every extra hour awake adds pressure you carry into tomorrow.")
        body.setProperty("role", "lead")
        for w in (owl, title, body):
            w.setAlignment(Qt.AlignCenter)
            lay.addWidget(w)
        row = QHBoxLayout()
        row.setAlignment(Qt.AlignCenter)
        sleep_btn = QPushButton("Okay, going to bed")
        sleep_btn.setDefault(True)
        self.snooze_btn = QPushButton("15 more minutes · 10")
        self.snooze_btn.setEnabled(False)
        for b in (sleep_btn, self.snooze_btn):
            row.addWidget(b)
        lay.addLayout(row)
        sleep_btn.setFocus()
        sleep_btn.clicked.connect(on_sleep)
        self.snooze_btn.clicked.connect(on_snooze)
        self._left = 10
        self._t = QTimer(self, interval=1000, timeout=self._count)
        self._t.start()
        self._on_close = on_snooze

    def closeEvent(self, e):
        cb, self._on_close = self._on_close, None
        super().closeEvent(e)
        if cb:  # closed by Alt+F4 rather than a button: treat as snooze
            cb()

    def _count(self):
        self._left -= 1
        if self._left <= 0:
            self._t.stop()
            self.snooze_btn.setText("15 more minutes")
            self.snooze_btn.setEnabled(True)
            self.snooze_btn.setAccessibleDescription("Snooze available")
        else:
            self.snooze_btn.setText(f"15 more minutes · {self._left}")

    def paintEvent(self, _):
        QPainter(self).fillRect(self.rect(), QColor(8, 7, 26, 220))  # owl-ink at ~86%


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    theme.apply(app)
    data_dir().mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(data_dir() / "somnowl.lock"))  # a stale lock after a crash is taken over
    if not lock.tryLock(100):
        return  # already running: one owl is enough
    log = Log.load()
    win = PetWindow(log)
    win.show()  # the owl stays visible during onboarding, so people meet it at once
    from .onboarding import BrokenLogDialog, Onboarding
    if log.broken:
        BrokenLogDialog(log.broken).exec()
    if not (data_dir() / "log.json").exists():
        Onboarding(log).exec()
        win._spans_at = None  # onboarding just set the schedule the ranges rest on
        win.refresh()
        from .tour import Tour
        Tour().exec()  # first run only; the menu's "Basics tour…" replays it
    sys.exit(app.exec())
