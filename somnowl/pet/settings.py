"""One Settings dialog instead of a chain of input boxes."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTime
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout,
                               QHBoxLayout, QLabel, QMessageBox, QPushButton, QTimeEdit, QVBoxLayout)

from .. import autostart
from ..store import Log, Settings
from .owl import SIZES


def _qtime(hours: float) -> QTime:
    m = round(hours * 60) % (24 * 60)
    return QTime(m // 60, m % 60)


def _hours(t: QTime) -> float:
    return t.hour() + t.minute() / 60


class SettingsDialog(QDialog):
    def __init__(self, s: Settings, parent=None, log: Log | None = None):
        super().__init__(parent)
        self.setWindowTitle("Somnowl settings")
        self.s, self.log = s, log
        outer = QVBoxLayout(self)
        outer.setSizeConstraint(QVBoxLayout.SetFixedSize)  # size to the wrapped hint text instead of clipping it
        cols = QHBoxLayout()
        cols.setSpacing(24)
        f, g = QFormLayout(), QFormLayout()  # two columns so the dialog fits a 1366x768 screen
        cols.addLayout(f)
        cols.addLayout(g)
        self.mass = QDoubleSpinBox(minimum=30, maximum=200, decimals=1, suffix=" kg", value=s.body_mass_kg)
        self.half = QDoubleSpinBox(minimum=1.5, maximum=12, decimals=1, singleStep=0.5, suffix=" h",
                                   value=s.caffeine_half_life_h)
        self.half.setToolTip("Average ≈5 h, range ≈1.5–9.5 h. Longer with hormonal "
                             "contraception, shorter if you smoke.")
        self.bed = QTimeEdit(_qtime(s.usual_bedtime), displayFormat="HH:mm")
        self.wake = QTimeEdit(_qtime(s.usual_wake), displayFormat="HH:mm")
        self.nudge_on = QCheckBox("Bedtime nudge", checked=s.nudge_enabled)
        hh, _, mm = s.nudge_time.partition(":")
        self.nudge = QTimeEdit(QTime(int(hh or 3), int(mm or 0)), displayFormat="HH:mm")
        self.nudge.setEnabled(s.nudge_enabled)
        self.nudge_on.toggled.connect(self.nudge.setEnabled)
        self.autostart = QCheckBox("Start with Windows", checked=autostart.is_enabled())
        self.tolerance = QDoubleSpinBox(minimum=0, maximum=0.9, decimals=1, singleStep=0.1,
                                        value=s.caffeine_tolerance)
        self.skewed = QCheckBox("Skewed circadian rhythm", checked=s.skewed_circadian)
        self.suggest = QPushButton("Use my logged schedule", enabled=log is not None)
        self.suggest.clicked.connect(self._suggest)
        self.owl_size = QComboBox()
        self.owl_size.addItems(SIZES.values())
        self.owl_size.setCurrentIndex(max(1, min(3, s.owl_scale)) - 1)
        def label(text, role):
            w = QLabel(text, wordWrap=True)
            w.setProperty("role", role)
            return w

        outer.addWidget(label("Settings", "title"))
        outer.addLayout(cols)
        f.addRow(label("YOU", "overline"))
        f.addRow("Body mass", self.mass)
        f.addRow("Caffeine half-life", self.half)
        f.addRow(label("Average 5 h, range 1.5–9.5. Longer with hormonal contraception or "
                       "pregnancy, shorter if you smoke.", "hint"))
        f.addRow(label("YOUR SCHEDULE", "overline"))
        f.addRow("Usual bedtime", self.bed)
        f.addRow("Usual wake", self.wake)
        self.schedule_hint = label("Calibrates your sleep gates.", "hint")
        f.addRow(self.schedule_hint)
        f.addRow(self.suggest)
        g.addRow(label("BEDTIME NUDGE", "overline"))
        g.addRow(self.nudge_on, self.nudge)
        g.addRow(label("Active until 06:00.", "hint"))
        g.addRow(label("SCIENCE (EXPERIMENTAL)", "overline"))
        g.addRow("Habitual caffeine use", self.tolerance)
        g.addRow(label("Share of caffeine's effect you've lost to tolerance: 0 for light users (what "
                       "the model was fitted on), 0.3 some, 0.6 heavy. A number rather than presets "
                       "so you can play \"what if\".", "hint"))
        g.addRow(self.skewed)
        g.addRow(label("A lopsided body-clock curve instead of a pure wave. The caffeine fit "
                       "wasn't redone for it, so predicted sleep loss comes out lower.", "hint"))
        g.addRow(label("APP", "overline"))
        g.addRow("Owl size", self.owl_size)
        g.addRow(self.autostart)
        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        outer.addWidget(bb)
        self.setWindowFlag(Qt.WindowStaysOnTopHint)  # the owl is always-on-top; don't hide behind it

    def _suggest(self):
        if got := self.log.suggest_schedule():
            self.bed.setTime(_qtime(got[0]))
            self.wake.setTime(_qtime(got[1]))
            self.schedule_hint.setText("Filled in from your logged nights. Save to keep it.")
        else:
            self.schedule_hint.setText("Log at least 3 nights first.")

    def showEvent(self, e):
        super().showEvent(e)
        screen = (self.parentWidget() or self).screen().availableGeometry()
        self.move(screen.center() - self.rect().center())
        self.raise_()
        self.activateWindow()

    def accept(self):
        new = Settings(**{**vars(self.s),
                          "body_mass_kg": self.mass.value(),
                          "caffeine_half_life_h": self.half.value(),
                          "usual_bedtime": _hours(self.bed.time()),
                          "usual_wake": _hours(self.wake.time()),
                          "nudge_enabled": self.nudge_on.isChecked(),
                          "nudge_time": self.nudge.time().toString("HH:mm"),
                          "start_with_windows": self.autostart.isChecked(),
                          "caffeine_tolerance": round(self.tolerance.value(), 1),
                          "skewed_circadian": self.skewed.isChecked(),
                          "owl_scale": self.owl_size.currentIndex() + 1})
        if problem := new.check():
            QMessageBox.warning(self, "Somnowl", problem)
            return
        vars(self.s).update(vars(new))
        super().accept()
