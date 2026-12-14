"""Basics tour: what every symbol means, with an example each. Shown after first-run
setup and again from the menu ("Basics tour…"). Same look as onboarding.py."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QPixmap, QRegion
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QStackedWidget, QVBoxLayout, QWidget

from .. import engine
from ..store import Log
from . import icons
from .onboarding import _ADialog, _block, _label
from .owl import BUBBLE_H, SPRITES, OwlWidget


def _pic(pm: QPixmap) -> QLabel:
    w = QLabel()
    w.setPixmap(pm)
    w.setFixedWidth(max(pm.width(), 32))
    w.setAlignment(Qt.AlignTop | Qt.AlignHCenter)
    return w


def _sprite(mood: str, side: int = 64) -> QPixmap:
    return QPixmap(str(SPRITES / f"owl_{mood}_0.png")).scaled(side, side, Qt.KeepAspectRatio,
                                                               Qt.FastTransformation)  # stay pixel-crisp


def _example_owl() -> QPixmap:
    """The real owl and meter for 'a Club-Mate at 17:00, now 18:00', so the symbols match the app."""
    log = Log()
    log.go_to_sleep(datetime(2026, 12, 11, 23))
    log.wake_up(datetime(2026, 12, 12, 7))
    log.add_drink(100, "Club-Mate (500 ml)", datetime(2026, 12, 12, 17))
    r = engine.read(log, datetime(2026, 12, 12, 18))
    owl = OwlWidget(None, 1)
    owl.set_reading(r)
    owl._halo_anim.stop()  # a still picture: full glow and the wired face now, no fade or blink
    owl._halo, owl._transition = min(1.0, r.state.hidden / 0.25), []
    pm = QPixmap(owl.size())
    pm.fill(Qt.transparent)  # grab() of a never-shown translucent widget comes out on white
    owl.render(pm, QPoint(), QRegion(), QWidget.DrawChildren)  # no window background
    return pm.copy(0, BUBBLE_H, pm.width(), pm.height() - BUBBLE_H)  # the bubble isn't explained here


# (picture, name, what it means, example)
def _pages() -> list[tuple[str, list[tuple[QPixmap, str, str]]]]:
    moods = [(_sprite(m), n, t) for m, n, t in (
        ("happy", "Happy", "Low sleep pressure: you're well rested. Example: an hour after a good night."),
        ("idle", "Calm", "Normal daytime tiredness. Example: early afternoon."),
        ("wired", "Wired", "Caffeine is hiding tiredness from you. Example: just after an energy drink."),
        ("sleepy", "Sleepy", "Close to bedtime, or groggy in the first ~20 minutes after waking."),
        ("grumpy", "Grumpy", "You're past your sleep gate and still up. Example: 01:30 on a school night."),
        ("asleep", "Asleep", "You told the owl you're sleeping. Example: after 'Going to sleep'."))]
    meter = [
        (_example_owl(), "The bar under the owl",
         "Example: a Club-Mate at 17:00, an hour later. Each block is a step of sleep pressure."),
        (QPixmap(), "Blue blocks", "How tired you feel right now. More blocks = more tired."),
        (QPixmap(), "Amber checker", "Tiredness your caffeine is hiding. It is still there and comes back "
                                     "as the caffeine wears off."),
        (QPixmap(), "L and H marks", "L = wake gate, H = sleep gate. When the blue reaches H your body is "
                                     "ready to sleep; after sleep it drains down to L and you wake up."),
        (QPixmap(), "Amber glow", "The soft glow behind the owl is the same hidden tiredness. Brighter = "
                                  "more caffeine at work."),
    ]
    menu = [(icons.px_pixmap(n), t, d) for n, t, d in (
        ("cup", "I drank…", "Log a drink. Example: I drank… → Espresso. The chips at the top of the "
                            "menu re-log a recent drink in one click."),
        ("plus", "Custom amount / Edit my drinks", "Any amount in mg, or save your own drinks."),
        ("moon", "Going to sleep", "Tell the owl you're going to bed."),
        ("sun", "I'm awake", "Tell it you got up. Your night now counts."),
        ("undo", "Undo", "Take back the last thing you logged (or Ctrl+Z)."),
        ("check", "Logged toast", "Appears after logging. Its Undo button removes exactly that entry."),
        ("chart", "Show my curves", "A chart of your night and day, with a plain-language summary."),
        ("gear", "Settings", "Your body mass, caffeine half-life, usual sleep times, nudge, owl size."),
        ("pause", "Pause nudge tonight", "No bedtime reminder until 06:00 tomorrow."),
        ("eye", "Hide owl", "The owl disappears but keeps running in the tray."),
        ("power", "Quit", "Close Somnowl completely."))]
    handling = [
        (QPixmap(), "Drag", "Move the owl anywhere. Click it to show or hide its speech bubble; hover for "
                            "the exact numbers."),
        (QPixmap(), "Owl size", "Small, Medium or Large from the menu, or Ctrl + mouse wheel over the owl."),
        (QPixmap(), "Lock position here", "Keeps the owl where it is: it opens there every time and can't be "
                                          "dragged. Unlocked, it opens in the middle of the screen."),
        (icons.owl_pixmap(scale=2), "Tray owl", "Next to the clock (maybe under ^). Click it to show a hidden "
                                                "owl; right-click for the menu."),
        (icons.owl_pixmap(scale=2, hidden=True), "Tray owl, amber", "Caffeine is hiding tiredness right now."),
        (icons.owl_pixmap(scale=2, asleep=True), "Tray owl, eyes closed", "You're logged as asleep."),
        (_sprite("grumpy", 32), "Bedtime nudge", "From 03:00 (change it in Settings) a full-screen card asks "
                                                 "you to go to bed. '15 more minutes' unlocks after 10 s."),
    ]
    return [("Meet your owl: its moods", moods), ("Reading the bar", meter),
            ("The menu (right-click the owl)", menu), ("Moving, hiding and the tray", handling)]


class Tour(_ADialog):
    def __init__(self, parent=None):
        super().__init__("Somnowl basics", parent)
        self.setFixedWidth(560)
        pages = _pages()
        self.n = len(pages)
        self.dots = [_block("#2B293F", 8, 8) for _ in range(self.n)]
        for d in self.dots:
            self.bar.addWidget(d)
        self.bar.addStretch()
        self.step_label = _label("", "hint")
        self.bar.addWidget(self.step_label)
        self.pages = QStackedWidget()
        self.body.addWidget(self.pages)
        for title, rows in pages:
            v = QVBoxLayout()
            v.setContentsMargins(0, 0, 0, 0)
            v.addWidget(_label(title, "title"))
            for pm, name, text in rows:
                row = QHBoxLayout()
                if pm.isNull():
                    row.addSpacing(32 + row.spacing())  # text lines up with the rows that have a picture
                else:
                    row.addWidget(_pic(pm))
                row.addWidget(_label(f"<b>{name}</b><br>{text}", "body"), 1)
                v.addLayout(row)
            v.addStretch()
            w = QWidget()
            w.setLayout(v)
            self.pages.addWidget(w)
        # a stacked widget sizes to sizeHint, which ignores wrapped text: reserve the tallest page
        inner = 560 - 32
        self.pages.setMinimumHeight(max(self.pages.widget(k).layout().totalHeightForWidth(inner)
                                        for k in range(self.n)))
        self.body.addWidget(_label("Replay this any time: right-click the owl → Basics tour…", "hint"))
        self.back = QPushButton()
        self.next = QPushButton(default=True)
        self.foot.addWidget(self.back)
        self.foot.addWidget(self.next)
        self.back.clicked.connect(lambda: self._show(self.i - 1) if self.i else self.reject())
        self.next.clicked.connect(lambda: self._show(self.i + 1) if self.i < self.n - 1 else self.accept())
        self._show(0)

    def _show(self, i: int) -> None:
        self.i = i
        self.pages.setCurrentIndex(i)
        for k, d in enumerate(self.dots):
            d.setStyleSheet(f"background: {'#CBDBFC' if k == i else '#2B293F'};")
        self.step_label.setText(f"{i + 1} of {self.n}")
        self.setAccessibleName(f"Somnowl basics, page {i + 1} of {self.n}")
        self.back.setText("Back" if i else "Skip")
        self.next.setText("Done" if i == self.n - 1 else "Next")
        self.next.setFocus()
