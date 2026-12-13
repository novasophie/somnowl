"""First-run onboarding (3 steps) and the "I can't read your log" dialog. Variation A.

Spec: docs/design/DESIGN_SYSTEM.md §6 Onboarding, Empty / error.
"""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QDialog, QDoubleSpinBox, QFormLayout, QHBoxLayout, QLabel,
                               QPushButton, QStackedWidget, QTimeEdit, QVBoxLayout, QWidget)

from ..store import Log, Settings
from .owl import SPRITES
from .settings import _qtime

# bar / foot plates from the mock; plain QWidgets need WA_StyledBackground to paint them
QSS = """
QWidget#Bar  { background: #3E3B66; border-bottom: 2px solid #08071A; }
QWidget#Foot { background: #13112a; }
QLabel[role="danger"] { font-family: "Segoe UI"; font-size: 12px; color: #ff8f8f; }
"""


def _label(text: str, role: str | None = None) -> QLabel:
    w = QLabel(text, wordWrap=True)
    if role:
        w.setProperty("role", role)
    return w


def _block(color: str, w: int, h: int) -> QLabel:
    sw = QLabel()
    sw.setFixedSize(w, h)
    sw.setStyleSheet(f"background: {color};")
    return sw


def _plate(name: str, inner) -> QWidget:
    w = QWidget(objectName=name)
    w.setAttribute(Qt.WA_StyledBackground)
    w.setLayout(inner)
    inner.setContentsMargins(16, 12, 16, 12)
    return w


class _ADialog(QDialog):
    """Bar, body, foot; on top of the always-on-top owl and centred on screen."""

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setWindowFlag(Qt.WindowStaysOnTopHint)
        self.setStyleSheet(QSS)
        self.bar, self.body, self.foot = QHBoxLayout(), QVBoxLayout(), QHBoxLayout()
        self.body.setContentsMargins(16, 16, 16, 16)
        self.body.setSpacing(12)
        self.foot.addStretch()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(_plate("Bar", self.bar))
        lay.addLayout(self.body, 1)
        lay.addWidget(_plate("Foot", self.foot))

    def showEvent(self, e):
        super().showEvent(e)
        self.move(self.screen().availableGeometry().center() - self.rect().center())
        self.raise_()
        self.activateWindow()


class Onboarding(_ADialog):
    """Fills log.settings and saves the log however it closes (Start, Skip or Esc), so it shows once."""

    def __init__(self, log: Log, path: Path | None = None, parent=None):
        super().__init__("Welcome to Somnowl", parent)
        self.log, self.path = log, path
        self.setFixedWidth(440)
        s = log.settings

        self.dots = [_block("#2B293F", 8, 8) for _ in range(3)]
        for d in self.dots:
            self.bar.addWidget(d)
        self.bar.addStretch()
        self.step_label = _label("", "hint")
        self.bar.addWidget(self.step_label)

        self.pages = QStackedWidget()
        self.body.addWidget(self.pages)

        # 1: schedule
        self.bed = QTimeEdit(_qtime(s.usual_bedtime), displayFormat="HH:mm")
        self.wake = QTimeEdit(_qtime(s.usual_wake), displayFormat="HH:mm")
        self.error = _label("", "danger")
        self.error.hide()
        f = QFormLayout()
        f.addRow(_label("When do you usually sleep?", "title"))
        f.addRow(_label("The owl uses this to place your sleep gates before it has any of "
                        "your own nights.", "hint"))
        f.addRow("Bedtime", self.bed)
        f.addRow("Wake time", self.wake)
        f.addRow(self.error)
        self._page(f)

        # 2: body mass
        self.mass = QDoubleSpinBox(minimum=30, maximum=200, decimals=0, suffix=" kg",
                                   value=s.body_mass_kg)
        f = QFormLayout()
        f.addRow(_label("How much do you weigh?", "title"))
        f.addRow(_label("The same espresso hits a smaller body harder. Only used on this "
                        "computer.", "hint"))
        f.addRow("Body mass", self.mass)
        f.addRow(_label("Caffeine half-life stays at the average 5 h. You can change it in "
                        "Settings.", "hint"))
        self._page(f)

        # 3: legend
        owl = QLabel()
        owl.setPixmap(QPixmap(str(SPRITES / "owl_wired_0.png")))
        owl.setAccessibleName("Wired owl with an amber glow")
        legend = QVBoxLayout()
        for color, w, text in (("#8fd3ff", 22, "Blue: how tired you feel"),
                               ("#f5b83d", 22, "Amber: tiredness caffeine is hiding. It comes "
                                               "back when the caffeine wears off."),
                               ("#f2eefc", 3, "H: past this, go to bed")):
            row = QHBoxLayout()
            row.addWidget(_block(color, w, 8), 0, Qt.AlignTop)
            row.addSpacing(22 - w)  # keep the legend text in one column
            row.addWidget(_label(text, "body"), 1)
            legend.addLayout(row)
        legend.addStretch()
        row = QHBoxLayout()
        row.addWidget(owl, 0, Qt.AlignTop)
        row.addLayout(legend, 1)
        v = QVBoxLayout()
        v.addWidget(_label("What the glow means", "title"))
        v.addLayout(row)
        self._page(v)

        self.back = QPushButton()
        self.next = QPushButton(default=True)
        self.foot.addWidget(self.back)
        self.foot.addWidget(self.next)
        self.back.clicked.connect(self._back)
        self.next.clicked.connect(self._next)
        self._show(0)

    def _page(self, layout) -> None:
        w = QWidget()
        w.setLayout(layout)
        layout.setContentsMargins(0, 0, 0, 0)
        self.pages.addWidget(w)

    def _show(self, i: int) -> None:
        self.pages.setCurrentIndex(i)
        for n, d in enumerate(self.dots):
            d.setStyleSheet(f"background: {'#CBDBFC' if n == i else '#2B293F'};")
        self.step_label.setText(f"Step {i + 1} of 3")
        self.setAccessibleName(f"Welcome, step {i + 1} of 3")
        self.back.setText("Back" if i else "Skip")
        self.next.setText("Start" if i == 2 else "Next")
        self.next.setFocus()

    def _settings(self) -> Settings:
        t = lambda e: e.time().hour() + e.time().minute() / 60
        return Settings(**{**vars(self.log.settings), "usual_bedtime": t(self.bed),
                           "usual_wake": t(self.wake), "body_mass_kg": self.mass.value()})

    def _back(self):
        i = self.pages.currentIndex()
        self._show(i - 1) if i else self.reject()  # Skip keeps the defaults

    def _next(self):
        i = self.pages.currentIndex()
        if i == 0 and (problem := self._settings().check()):
            self.error.setText(problem)
            self.error.show()
            return
        self.error.hide()
        if i < 2:
            self._show(i + 1)
            return
        vars(self.log.settings).update(vars(self._settings()))
        self.accept()

    def done(self, r):
        self.log.save(self.path)
        super().done(r)


class BrokenLogDialog(_ADialog):
    def __init__(self, broken: Path, parent=None):
        super().__init__("Somnowl", parent)
        self.setFixedWidth(340)
        self.setAccessibleName("Log could not be read")
        self.bar.addWidget(_label("I can't read your log", "title"))
        self.body.addWidget(_label(f"log.json is damaged. I saved it as <b>{broken.name}</b> and "
                                   "started a fresh log, so nothing is lost.", "lead"))
        folder = QPushButton("Open folder")
        folder.clicked.connect(lambda: os.startfile(broken.parent))
        ok = QPushButton("OK", default=True)
        ok.clicked.connect(self.accept)
        self.foot.addWidget(folder)
        self.foot.addWidget(ok)
        ok.setFocus()
