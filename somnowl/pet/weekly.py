"""Weekly summary: last 7 days of sleep and caffeine. Variation A, the bar chart uses B colours."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from ..store import Log
from ..summary import LATE, Week, clock, week
from .onboarding import _ADialog, _label
from .theme import UI_FAMILIES, chart_colors

QSS = """
QWidget#Stat { background: #13112a; border: 2px solid #08071A; }
QLabel[role="stat"] { font-size: 24px; font-weight: 600; }
"""


class _Bars(QWidget):
    """Caffeine per day, stacked: before 14:00 below, after 14:00 on top."""

    def __init__(self, w: Week):
        super().__init__()
        self.w, self.c = w, chart_colors()
        self.setMinimumHeight(150)
        self.setAccessibleName("Caffeine per day")
        self.setAccessibleDescription(", ".join(f"{d:%a} {mg:g} mg" for d, mg in zip(w.days, w.mg)))

    def paintEvent(self, _):
        p = QPainter(self)
        c = {k: QColor(v) for k, v in self.c.items()}
        p.fillRect(self.rect(), c["bg"])
        f = QFont()
        f.setFamilies(UI_FAMILIES)
        f.setPixelSize(12)
        p.setFont(f)
        top, bottom = 18, self.height() - 20
        top_mg = max(max(self.w.mg), 100)
        slot = self.width() / len(self.w.days)
        p.fillRect(QRectF(0, bottom, self.width(), 1), c["grid"])
        if not any(self.w.mg):
            p.setPen(c["text"])
            p.drawText(QRectF(0, top, self.width(), bottom - top), Qt.AlignCenter, "No drinks this week")
        for i, (d, mg, late) in enumerate(zip(self.w.days, self.w.mg, self.w.mg_late)):
            x, bw = i * slot + slot * 0.25, slot * 0.5
            y = lambda v: bottom - (bottom - top) * v / top_mg
            p.fillRect(QRectF(x, y(mg - late), bw, bottom - y(mg - late)), c["sleep"])
            p.fillRect(QRectF(x, y(mg), bw, y(mg - late) - y(mg)), c["felt"])
            p.setPen(c["text"])
            p.drawText(QRectF(i * slot, bottom + 2, slot, 18), Qt.AlignCenter, f"{d:%a}")
            if mg:
                p.setPen(c["ink"])
                p.drawText(QRectF(i * slot, y(mg) - 17, slot, 16), Qt.AlignCenter, f"{mg:g}")


class WeeklyDialog(_ADialog):
    def __init__(self, log: Log, parent=None, now: datetime | None = None):
        super().__init__("Somnowl · your week", parent)
        self.setStyleSheet(self.styleSheet() + QSS)
        self.setFixedWidth(500)
        self.setAccessibleName("Weekly summary")
        w = week(log, now)
        self.bar.addWidget(_label("Your week", "title"))
        self.bar.addStretch()
        self.bar.addWidget(_label(f"{w.days[0]:%d %b} to {w.days[-1]:%d %b}", "hint"))

        h = lambda x: f"{x:.1f} h"
        debt = ("–" if not w.nights else h(w.debt_h) if w.debt_h >= 0 else f"{-w.debt_h:.1f} h extra")
        rows = [[("Average bedtime", clock(w.avg_bed)), ("Average wake", clock(w.avg_wake)),
                 ("Latest bedtime", f"{w.latest_bed:%a %H:%M}" if w.latest_bed else "–")],
                [(f"Sleep, {w.nights} night{'s' * (w.nights != 1)}", h(w.sleep_h) if w.nights else "–"),
                 ("Sleep debt vs usual", debt)],
                [("Caffeine per day", f"{sum(w.mg) / 7:.0f} mg"),
                 (f"After {LATE}:00, total", f"{sum(w.mg_late):g} mg")]]
        for tiles in rows:
            row = QHBoxLayout()
            row.setSpacing(8)
            for name, value in tiles:
                tile = QWidget(objectName="Stat")
                tile.setAttribute(Qt.WA_StyledBackground)
                v = QVBoxLayout(tile)
                v.setContentsMargins(10, 8, 10, 8)
                v.setSpacing(2)
                v.addWidget(_label(value, "stat"))
                v.addWidget(_label(name, "hint"))
                row.addWidget(tile, 1)
            self.body.addLayout(row)
        if not w.nights:
            self.body.addWidget(_label("No finished nights this week. Use Going to sleep and I'm "
                                       "awake to log them.", "hint"))

        self.body.addWidget(_label("CAFFEINE PER DAY (MG)", "overline"))
        self.body.addWidget(_Bars(w))
        c = chart_colors()
        self.body.addWidget(_label(f"<span style='color:{c['sleep']}'>■</span> before {LATE}:00"
                                   f"&nbsp;&nbsp;&nbsp;<span style='color:{c['felt']}'>■</span> "
                                   f"after {LATE}:00", "hint"))
        ok = QPushButton("Close", default=True)
        ok.clicked.connect(self.accept)
        self.foot.addWidget(ok)
