"""Desktop window, menu, timers and the 3 AM nudge."""

from __future__ import annotations

import sys
from datetime import datetime, timedelta

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtGui import QAction, QColor, QFont, QGuiApplication, QPainter
from PySide6.QtWidgets import (QApplication, QDialog, QHBoxLayout, QInputDialog, QLabel,
                               QMenu, QPushButton, QVBoxLayout, QWidget)

from .. import engine
from ..drinks import DRINKS
from ..store import Log
from .owl import OwlWidget


class PetWindow(QWidget):
    def __init__(self, log: Log):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.log = log
        self.owl = OwlWidget(self)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.owl)
        self._drag: QPoint | None = None
        self._snoozed_until: datetime | None = None
        self._nudge: NudgeOverlay | None = None

        screen = QGuiApplication.primaryScreen().availableGeometry()
        self.move(screen.right() - self.width() - 24, screen.bottom() - self.height() - 24)

        self.timer = QTimer(self, interval=30_000, timeout=self.refresh)
        self.timer.start()
        self.refresh()

    # ---- state -------------------------------------------------------
    def refresh(self):
        self.reading = engine.read(self.log)
        self.owl.set_reading(self.reading)
        st = self.reading.state
        self.setToolTip(f"Process S {st.s:.2f}  ·  felt {st.s_felt:.2f}  ·  "
                        f"receptors blocked {st.occupancy:.0%}")
        self._maybe_nudge()

    def _commit(self):
        self.log.save()
        self.refresh()

    # ---- mouse -------------------------------------------------------
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._drag = e.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self._moved = False

    def mouseMoveEvent(self, e):
        if self._drag is not None:
            self.move(e.globalPosition().toPoint() - self._drag)
            self._moved = True

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and not getattr(self, "_moved", True):
            self.owl.bubble = not self.owl.bubble
            self.owl.update()
        self._drag = None

    def contextMenuEvent(self, e):
        m = QMenu(self)
        drink = m.addMenu("☕  I drank…")
        for label, mg in DRINKS:
            drink.addAction(f"{label}  ·  {mg:g} mg",
                            lambda l=label, mg=mg: (self.log.add_drink(mg, l), self._commit()))
        drink.addSeparator()
        drink.addAction("Custom amount…", self._custom_drink)
        if self.log.is_asleep:
            m.addAction("☀  I'm awake", lambda: (self.log.wake_up(), self._commit()))
        else:
            m.addAction("🌙  Going to sleep", lambda: (self.log.go_to_sleep(), self._commit()))
        m.addSeparator()
        m.addAction("📈  Show my curves", self._show_curves)
        m.addAction("⚙  Settings…", self._settings)
        m.addSeparator()
        m.addAction("Quit", QApplication.quit)
        m.exec(e.globalPos())

    # ---- actions -----------------------------------------------------
    def _custom_drink(self):
        mg, ok = QInputDialog.getDouble(self, "Somnowl", "Caffeine (mg):", 100, 1, 1000, 0)
        if ok:
            self.log.add_drink(mg, "Custom")
            self._commit()

    def _settings(self):
        s = self.log.settings
        v, ok = QInputDialog.getDouble(self, "Somnowl", "Body mass (kg):", s.body_mass_kg, 30, 200, 1)
        if not ok:
            return
        s.body_mass_kg = v
        v, ok = QInputDialog.getDouble(
            self, "Somnowl", "Caffeine half-life (h). Average ≈5, range ≈1.5–9.5;\n"
            "longer with hormonal contraception, shorter if you smoke:", s.caffeine_half_life_h, 1.5, 12, 1)
        if ok:
            s.caffeine_half_life_h = v
        v, ok = QInputDialog.getText(self, "Somnowl", "Bedtime nudge (HH:MM, empty = off):",
                                     text=s.nudge_time if s.nudge_enabled else "")
        if ok:
            s.nudge_enabled = bool(v.strip())
            if v.strip():
                s.nudge_time = v.strip()
        self._commit()

    def _show_curves(self):
        from .curves import CurvesDialog
        CurvesDialog(self.log, self).exec()

    # ---- the 3 AM owl ------------------------------------------------
    def _maybe_nudge(self):
        s = self.log.settings
        if not s.nudge_enabled or self.log.is_asleep or self._nudge is not None:
            return
        now = datetime.now()
        if self._snoozed_until and now < self._snoozed_until:
            return
        try:
            hh, mm = map(int, s.nudge_time.split(":"))
        except ValueError:
            return
        target = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        # active from nudge time until 06:00 (handles the window crossing midnight)
        in_window = target <= now < target.replace(hour=6, minute=0) if hh < 6 else (
            now >= target or now.hour < 6)
        if in_window:
            self._nudge = NudgeOverlay(self.reading, self._nudge_sleep, self._nudge_snooze)
            self._nudge.showFullScreen()

    def _nudge_sleep(self):
        self.log.go_to_sleep()
        self._close_nudge()
        self._commit()

    def _nudge_snooze(self):
        self._snoozed_until = datetime.now() + timedelta(minutes=15)
        self._close_nudge()

    def _close_nudge(self):
        if self._nudge:
            self._nudge.close()
            self._nudge = None


class NudgeOverlay(QWidget):
    """Full-screen 'go to bed' card. Snooze unlocks after 10 s: annoying, never a trap."""

    def __init__(self, reading: engine.Reading, on_sleep, on_snooze):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        st = reading.state
        lay = QVBoxLayout(self)
        lay.setAlignment(Qt.AlignCenter)
        title = QLabel("🦉  It's late.")
        title.setFont(QFont("Segoe UI", 34, QFont.Bold))
        body = QLabel(
            f"Your sleep pressure is {st.s:.2f} (sleep gate {st.upper:.2f}).\n"
            + (f"Caffeine is hiding {st.hidden:.2f} of it, so you feel more awake than you are.\n"
               if st.hidden > 0.02 else "")
            + "Every extra hour awake adds pressure you carry into tomorrow.")
        body.setFont(QFont("Segoe UI", 14))
        for w in (title, body):
            w.setStyleSheet("color: #f2eefc;")
            w.setAlignment(Qt.AlignCenter)
            lay.addWidget(w)
        row = QHBoxLayout()
        sleep_btn = QPushButton("🌙  Okay, going to bed")
        self.snooze_btn = QPushButton("15 more minutes (10)")
        self.snooze_btn.setEnabled(False)
        for b in (sleep_btn, self.snooze_btn):
            b.setFont(QFont("Segoe UI", 12))
            b.setStyleSheet("QPushButton{background:#463c69;color:#f2eefc;border:none;"
                            "padding:12px 22px;border-radius:10px}"
                            "QPushButton:disabled{color:#8d86a8}")
            row.addWidget(b)
        lay.addLayout(row)
        sleep_btn.clicked.connect(on_sleep)
        self.snooze_btn.clicked.connect(on_snooze)
        self._left = 10
        self._t = QTimer(self, interval=1000, timeout=self._count)
        self._t.start()

    def _count(self):
        self._left -= 1
        if self._left <= 0:
            self._t.stop()
            self.snooze_btn.setText("15 more minutes")
            self.snooze_btn.setEnabled(True)
        else:
            self.snooze_btn.setText(f"15 more minutes ({self._left})")

    def paintEvent(self, _):
        QPainter(self).fillRect(self.rect(), QColor(14, 11, 24, 225))


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    win = PetWindow(Log.load())
    win.show()
    sys.exit(app.exec())
