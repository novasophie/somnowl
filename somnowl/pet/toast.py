"""Undo toast: 'Logged Club-Mate' with an Undo button for 6 s, then 'Removed …' for 2 s."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QPoint, QRect, Qt, QTimer
from PySide6.QtGui import QGuiApplication, QPainter
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from . import icons
from .theme import OWL_EYE, paint_px_frame

T_TOAST = 6000
T_REMOVED = 2000
TICK = 100
W = 300
DROP = 6  # paint_px_frame's hard shadow sits outside the panel


class UndoToast(QWidget):
    def __init__(self, on_undo):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedWidth(W + DROP)
        self.icon = QLabel()
        self.title = QLabel()
        self.caption = QLabel()
        self.caption.setProperty("role", "hint")
        self.caption.setWordWrap(True)
        self.undo_btn = QPushButton("&Undo")
        self._on_undo = on_undo  # default; each show_* can pass the undo for exactly its own entry
        self.undo_btn.clicked.connect(lambda: self._on_undo())
        text = QVBoxLayout()
        text.setSpacing(0)
        text.addWidget(self.title)
        text.addWidget(self.caption)
        row = QHBoxLayout(self)
        row.setContentsMargins(12, 10, 12 + DROP, 12 + DROP)  # bottom leaves room for the bar
        row.setSpacing(12)
        row.addWidget(self.icon)
        row.addLayout(text, 1)
        row.addWidget(self.undo_btn)
        self._total = self._left = 0
        self._hover = False
        self._timer = QTimer(self, interval=TICK, timeout=self._tick)

    # ---- public ------------------------------------------------------
    def show_logged(self, label: str, mg: float, when: datetime, anchor: QRect, on_undo=None) -> None:
        self._show("check", f"Logged {label}", f"{mg:g} mg at {when:%H:%M}", T_TOAST, anchor, True, on_undo)

    def show_deleted(self, label: str, anchor: QRect, on_undo) -> None:
        self._show("undo", f"Removed {label}", "", T_TOAST, anchor, True, on_undo)

    def show_removed(self, label: str, anchor: QRect) -> None:
        self.show_note(f"Removed {label}.", anchor)

    def show_hint(self, title: str, caption: str, anchor: QRect) -> None:
        self._show("eye", title, caption, T_TOAST, anchor, False)

    def show_note(self, title: str, anchor: QRect) -> None:
        self._show("undo", title, "", T_REMOVED, anchor, False)

    @property
    def paused(self) -> bool:
        return self._hover or self.undo_btn.hasFocus()

    # ---- internals ---------------------------------------------------
    def _show(self, icon, title, caption, ms, anchor, can_undo, on_undo=None):
        if on_undo:
            self._on_undo = on_undo
        self.icon.setPixmap(icons.px_pixmap(icon))
        self.title.setText(title)
        self.caption.setText(caption)
        self.caption.setVisible(bool(caption))
        self.undo_btn.setVisible(can_undo)
        self.setAccessibleName(title)
        self._total = self._left = ms
        self.adjustSize()
        self.move(self._place(anchor))
        self.show()
        self.update()
        self._timer.start()

    def _place(self, anchor: QRect) -> QPoint:
        """8 px above the pet (its bubble is on top); below its meter if there's no room."""
        x = anchor.center().x() - W // 2
        y = anchor.top() - 8 - (self.height() - DROP)
        screen = QGuiApplication.screenAt(anchor.center()) or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        if y < area.top():
            y = anchor.bottom() + 8
        return QPoint(max(area.left(), min(x, area.right() - self.width())), y)

    def _tick(self):
        if self.paused:
            return
        self._left -= TICK
        if self._left <= 0:
            self._timer.stop()
            self.hide()
        self.update()

    def enterEvent(self, _):
        self._hover = True

    def leaveEvent(self, _):
        self._hover = False

    def paintEvent(self, _):
        p = QPainter(self)
        frame = QRect(0, 0, W, self.height() - DROP)
        paint_px_frame(p, frame)
        if self.undo_btn.isVisible() and self._total:  # owl-eye dashed bar: 6 px blocks, 2 px gaps
            inner = frame.adjusted(4, 0, -4, 0)
            right = inner.left() + int(inner.width() * self._left / self._total)
            y = frame.bottom() - 7
            for x in range(inner.left(), right, 8):
                p.fillRect(x, y, min(6, right - x), 4, OWL_EYE)
