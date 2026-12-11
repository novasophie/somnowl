"""The owl. Pure painting: give it a Reading, it draws itself."""

from __future__ import annotations

import random

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (QColor, QFont, QLinearGradient, QPainter, QPainterPath,
                           QPen, QPolygonF, QRadialGradient)
from PySide6.QtWidgets import QWidget

from ..engine import Reading

BODY = QColor("#2b2540")
BODY_LIGHT = QColor("#463c69")
BELLY = QColor("#5a4f86")
IRIS = QColor("#f5b83d")
HIDDEN = QColor("#f5b83d")
FELT = QColor("#8fd3ff")
TRUE_S = QColor(143, 211, 255, 70)
TEXT = QColor("#f2eefc")

W, H = 240, 320
BUBBLE_H = 92


class OwlWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(W, H)
        self.reading: Reading | None = None
        self.bubble = True
        self._blink = 0.0  # 0 open .. 1 closed
        self._blink_timer = QTimer(self, interval=40, timeout=self._animate)
        self._blink_timer.start()
        self._next_blink = random.randint(60, 140)
        self._tick = 0

    def set_reading(self, r: Reading) -> None:
        self.reading = r
        self.update()

    # ---- animation ---------------------------------------------------
    def _animate(self):
        self._tick += 1
        if self._tick >= self._next_blink:
            phase = self._tick - self._next_blink
            self._blink = [0.5, 1.0, 1.0, 0.5, 0.0][min(phase, 4)]
            if phase >= 4:
                self._tick, self._next_blink = 0, random.randint(60, 160)
            self.update()

    # ---- painting ----------------------------------------------------
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = self.reading
        if r and self.bubble:
            self._paint_bubble(p, r.message)
        self._paint_owl(p, r)
        if r:
            self._paint_meter(p, r)

    def _openness(self) -> float:
        r = self.reading
        if r is None:
            return 1.0
        if not r.state.awake:
            return 0.0
        d = r.state.drowsiness
        base = 1.0 - max(0.0, d - 0.35) / 0.85  # eyelids start dropping at 35%
        return max(0.12, min(1.0, base)) * (1 - self._blink)

    def _paint_owl(self, p: QPainter, r: Reading | None):
        cx, top = W / 2, BUBBLE_H + 8
        # hidden-pressure halo: caffeine is holding this much back
        if r and r.state.hidden > 0.01:
            glow = QRadialGradient(QPointF(cx, top + 95), 110)
            a = int(min(1.0, r.state.hidden / 0.25) * 110)
            glow.setColorAt(0.55, QColor(245, 184, 61, a))
            glow.setColorAt(1.0, QColor(245, 184, 61, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(glow)
            p.drawEllipse(QPointF(cx, top + 95), 110, 110)

        # ear tufts
        p.setPen(Qt.NoPen)
        p.setBrush(BODY)
        for side in (-1, 1):
            p.drawPolygon(QPolygonF([QPointF(cx + side * 38, top + 30),
                                     QPointF(cx + side * 66, top - 2),
                                     QPointF(cx + side * 62, top + 44)]))
        # body
        grad = QLinearGradient(0, top, 0, top + 190)
        grad.setColorAt(0, BODY_LIGHT)
        grad.setColorAt(1, BODY)
        p.setBrush(grad)
        p.drawEllipse(QRectF(cx - 72, top + 12, 144, 180))
        p.setBrush(BELLY)
        p.drawEllipse(QRectF(cx - 42, top + 95, 84, 90))
        # belly feathers
        p.setPen(QPen(BODY_LIGHT, 2))
        for row, y in enumerate((120, 140, 160)):
            for i in range(3 - (row == 2)):
                x = cx - 22 + i * 22 + (11 if row == 2 else 0)
                p.drawArc(QRectF(x - 8, top + y - 6, 16, 12), 200 * 16, 140 * 16)

        # eyes
        open_ = self._openness()
        caffeinated = r.state.occupancy if r else 0.0
        for side in (-1, 1):
            ex, ey, er = cx + side * 32, top + 70, 25
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#f7f3ea"))
            p.drawEllipse(QPointF(ex, ey), er, er)
            p.setBrush(IRIS)
            p.drawEllipse(QPointF(ex, ey), 15, 15)
            p.setBrush(QColor("#111"))
            pupil = 7 + 5 * caffeinated  # wired owl = wide eyes (just for fun)
            p.drawEllipse(QPointF(ex, ey), pupil, pupil)
            p.setBrush(QColor("white"))
            p.drawEllipse(QPointF(ex - 5, ey - 6), 3, 3)
            # eyelid
            if open_ < 1.0:
                lid = QPainterPath()
                lid.addEllipse(QPointF(ex, ey), er + 1, er + 1)
                cover = QPainterPath()
                cover.addRect(QRectF(ex - er - 2, ey - er - 2, 2 * er + 4, (2 * er + 4) * (1 - open_)))
                p.setBrush(BODY_LIGHT)
                p.drawPath(lid.intersected(cover))
                if open_ <= 0.01:
                    p.setPen(QPen(QColor("#1a1628"), 3, Qt.SolidLine, Qt.RoundCap))
                    p.drawArc(QRectF(ex - 14, ey - 8, 28, 16), 200 * 16, 140 * 16)
                    p.setPen(Qt.NoPen)
        # beak
        p.setBrush(IRIS.darker(115))
        p.drawPolygon(QPolygonF([QPointF(cx - 8, top + 92), QPointF(cx + 8, top + 92),
                                 QPointF(cx, top + 106)]))
        # zzz
        if r and not r.state.awake:
            p.setPen(TEXT)
            p.setFont(QFont("Segoe UI", 13, QFont.Bold))
            p.drawText(QPointF(cx + 58, top + 20), "z")
            p.setFont(QFont("Segoe UI", 17, QFont.Bold))
            p.drawText(QPointF(cx + 70, top + 2), "Z")

    def _paint_meter(self, p: QPainter, r: Reading):
        """Bar: true pressure (faint), felt pressure (solid), gates L and H."""
        st = r.state
        x0, x1, y = 26, W - 26, H - 18
        lo, hi = 0.0, 1.0
        X = lambda v: x0 + (x1 - x0) * (min(hi, max(lo, v)) - lo) / (hi - lo)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 120))
        p.drawRoundedRect(QRectF(x0 - 4, y - 7, x1 - x0 + 8, 14), 7, 7)
        p.setBrush(TRUE_S)
        p.drawRoundedRect(QRectF(x0, y - 4, X(st.s) - x0, 8), 4, 4)
        p.setBrush(FELT)
        p.drawRoundedRect(QRectF(x0, y - 4, X(st.s_felt) - x0, 8), 4, 4)
        if st.hidden > 0.005:
            p.setBrush(HIDDEN)
            p.drawRect(QRectF(X(st.s_felt), y - 2, X(st.s) - X(st.s_felt), 4))
        for v, label in ((st.lower, "L"), (st.upper, "H")):
            p.setPen(QPen(TEXT, 2))
            p.drawLine(QPointF(X(v), y - 9), QPointF(X(v), y + 9))
            p.setFont(QFont("Segoe UI", 7))
            p.drawText(QPointF(X(v) - 3, y - 11), label)

    def _paint_bubble(self, p: QPainter, text: str):
        rect = QRectF(8, 4, W - 16, BUBBLE_H - 18)
        path = QPainterPath()
        path.addRoundedRect(rect, 12, 12)
        tail = QPolygonF([QPointF(W / 2 - 10, rect.bottom()), QPointF(W / 2 + 10, rect.bottom()),
                          QPointF(W / 2, rect.bottom() + 12)])
        path.addPolygon(tail)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(26, 22, 40, 230))
        p.drawPath(path.simplified())
        p.setPen(TEXT)
        p.setFont(QFont("Segoe UI", 9))
        p.drawText(rect.adjusted(10, 6, -10, -6), Qt.TextWordWrap | Qt.AlignCenter, text)
