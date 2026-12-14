"""The owl. Give it a Reading, it picks a mood sprite and animates it."""

from __future__ import annotations

import math
import random
from pathlib import Path

from PySide6.QtCore import QEasingCurve, QPoint, QPointF, QRect, QRectF, Qt, QTimer, QVariantAnimation
from PySide6.QtGui import QColor, QCursor, QPainter, QPixmap
from PySide6.QtWidgets import QWidget

from ..engine import Reading
from .theme import (FELT, FELT_TRUE, HIDDEN, OWL_INK, OWL_SHADOW, PET_PLATE, PET_TEXT, animations_enabled,
                    outlined_text, paint_px_frame, px_font)

HOP_TICKS, HOP_PX = 8, 6
TICK_MS = 40
T_MOOD, T_EYELIDS, T_HALO = 120, 150, 600  # spec §2 Motion

SPRITES = Path(__file__).parent / "sprites"
SIZES = {1: "Small", 2: "Medium", 3: "Large"}  # integer art scale only, so pixels stay crisp
METER_W = 128  # meter plate width in art px: same as the sprite at every size
BUBBLE_H = 112  # room for 4 lines of 16 px pixel text + stepped tail (text never scales)
MOODS = ("idle", "happy", "sleepy", "grumpy", "wired", "asleep", "blink")
ACTIONS = ("look_left", "look_right", "ruffle", "stretch")  # extra frame pairs from tools/make_owl_sprites.py
IDLE_MOODS = ("idle", "happy")  # moods calm enough for idle actions

# reaction = steps of (frame set, frame index or None = follow breathing, ms, lift in art px)
REACTIONS = {
    "stretch": [("stretch", 0, 120, 0), ("stretch", 1, 480, 0), ("stretch", 0, 120, 0)],  # "I'm awake"
    "startle": [("wired", 0, 240, 2), ("wired", None, 560, 0)],  # 3 AM nudge: wide eyes + 2 px jump
    "look_left": [("look_left", None, 1600, 0)],
    "look_right": [("look_right", None, 1600, 0)],
    "ruffle": [("ruffle", i % 2, 120, 0) for i in range(5)],
}


def reaction_steps(name: str, motion: bool) -> list[list]:
    """[frame set, index, ticks left, lift] per step; reduced motion keeps the frame swaps but drops the jump."""
    return [[f, i, max(1, round(ms / TICK_MS)), lift if motion else 0] for f, i, ms, lift in REACTIONS[name]]


def idle_delay_ticks(rng=random) -> int:
    """Ticks until the next idle action: every 20–40 s."""
    return rng.randint(20_000, 40_000) // TICK_MS


def pick_idle(rng, cursor_dx: float | None, near: float) -> str:
    """Idle action; if the mouse is off to one side (beyond `near` px), half the time look toward it."""
    if cursor_dx is not None and abs(cursor_dx) > near:
        return rng.choice(["ruffle", "look_left" if cursor_dx < 0 else "look_right"])
    return rng.choice(["ruffle", "look_left", "look_right"])


def sprite_side(scale: int, dpr: float) -> float:
    """Logical size of the 128-px sprite so each art pixel is a whole number of physical pixels.

    scale × dpr physical px per art px, rounded down (125% at Small → 1, 150% at Medium → 3), never below 1.
    """
    k = max(1, math.floor(scale * dpr + 1e-6))  # epsilon: 1.5 * 2 can come out as 2.9999
    return 128 * k / dpr


def mood_transition(old: str, new: str) -> list[tuple[str, int]]:
    """In-between frames (mood, ms) to show before `new` settles in."""
    if old == new:
        return []
    if (old, new) == ("sleepy", "asleep"):
        return [("sleepy", T_EYELIDS), ("blink", T_EYELIDS)]  # eyelids close, then asleep
    return [("blink", T_MOOD)]


def mood_for(r: Reading | None) -> str:
    """Which sprite set the model state maps to (frames made by tools/make_owl_sprites.py)."""
    if r is None:
        return "idle"
    st = r.state
    if not st.awake:
        return "asleep"
    if st.drowsiness >= 1.0:
        return "grumpy"  # past the sleep gate and still up
    if st.hidden > 0.08 or st.occupancy > 0.5:
        return "wired"
    if st.drowsiness >= 0.75 or st.inertia > 0.5:  # or still groggy: the first ~20 min after waking
        return "sleepy"
    if st.drowsiness <= 0.25:
        return "happy"
    return "idle"


class OwlWidget(QWidget):
    def __init__(self, parent=None, scale: int = 1):
        super().__init__(parent)
        self.set_scale(scale)
        self.motion = animations_enabled()  # OS "show animations"; off = no hop, drift or fade
        self.reading: Reading | None = None
        self._mood = mood_for(None)
        self._transition: list[list] = []  # [mood, ticks left] frames before _mood shows
        self._halo = 0.0  # current halo strength 0..1, eased towards the reading's
        self._halo_anim = QVariantAnimation(self, duration=T_HALO, easingCurve=QEasingCurve.OutCubic)
        self._halo_anim.valueChanged.connect(lambda v: setattr(self, "_halo", v))
        self.bubble = True
        self.frames = {m: [QPixmap(str(SPRITES / f"owl_{m}_{i}.png")) for i in (0, 1)]
                       for m in MOODS + ACTIONS}
        self._reaction: list[list] = []  # reaction_steps() still to play; wins over transitions and blinks
        self._next_idle = idle_delay_ticks()
        self._tick = 0
        self._blinking = 0  # ticks of closed eyes left
        self._next_blink = random.randint(60, 140)
        self._hop = 0  # ticks of hop left
        self._timer = QTimer(self, interval=40, timeout=self._animate)
        self._timer.start()

    def set_scale(self, s: int) -> None:
        """Owl size 1/2/3: sprite, halo, zzz, hop and meter grow; bubble text stays 16 px."""
        self.scale = s = max(1, min(3, int(s)))  # clamp: comes from a hand-editable log.json
        self.sprite = 128 * s
        self.bubble_w = max(256, self.sprite + 64)  # wider than a Small owl so 16 px text still fits
        self.w = self.bubble_w
        self.h = BUBBLE_H + 145 * s  # sprite art ends at row ~105; 40-unit meter (plate + drop) under it
        self.owl_x = (self.w - self.sprite) / 2  # owl centred under the bubble's tail
        self.setFixedSize(self.w, self.h)
        self.update()

    def set_reading(self, r: Reading) -> None:
        if self.reading and not self.reading.state.awake and r.state.awake:
            self.react("stretch")  # asleep → awake: covers "I'm awake" from the owl menu and the tray
        self.reading = r
        self.motion = animations_enabled()
        mood = mood_for(r)
        if mood != self._mood:
            self._transition = [[m, max(1, round(ms / TICK_MS))] for m, ms in mood_transition(self._mood, mood)]
            self._mood = mood
        target = min(1.0, r.state.hidden / 0.25) if r.state.hidden > 0.01 else 0.0
        self._halo_anim.stop()
        if self.motion and abs(target - self._halo) > 1e-3:
            self._halo_anim.setStartValue(float(self._halo))
            self._halo_anim.setEndValue(target)
            self._halo_anim.start()
        else:
            self._halo = target
        self.update()

    def hop(self) -> None:
        """Little jump when a drink is logged: 8 ticks × 40 ms ≈ 320 ms."""
        if self.motion:
            self._hop = HOP_TICKS

    def react(self, name: str) -> None:
        """Play a REACTIONS entry (stretch, startle, look_left/right, ruffle)."""
        self.motion = animations_enabled()
        self._reaction = reaction_steps(name, self.motion)
        self.update()

    def _hop_offset(self) -> float:
        # 0 → up → 0, snapped to 2 art-px steps so it moves like pixel art, not smoothly
        lift = self._reaction[0][3] if self._reaction else 0
        return self.scale * (2 * round(HOP_PX * math.sin(math.pi * self._hop / HOP_TICKS) / 2) + lift)

    def _cursor_dx(self) -> float:
        """Mouse x relative to the owl's centre, in logical px."""
        return QCursor.pos().x() - self.mapToGlobal(QPoint(round(self.owl_x + self.sprite / 2), 0)).x()

    # ---- animation ---------------------------------------------------
    def _animate(self):
        self._tick += 1
        self._hop = max(0, self._hop - 1)
        self._next_blink -= 1
        if self._transition:
            self._transition[0][1] -= 1
            if self._transition[0][1] <= 0:
                self._transition.pop(0)
        if self._reaction:
            self._reaction[0][2] -= 1
            if self._reaction[0][2] <= 0:
                self._reaction.pop(0)
        self._next_idle -= 1
        if self._next_idle <= 0:
            self._next_idle = idle_delay_ticks()
            if self._mood in IDLE_MOODS and not (self._transition or self._reaction):
                self.react(pick_idle(random, self._cursor_dx(), self.sprite / 2))
        if self._blinking:
            self._blinking -= 1
        elif self._next_blink <= 0:
            self._blinking, self._next_blink = 4, random.randint(60, 160)
        self.update()

    def _frame(self) -> QPixmap:
        mood = self._mood
        period = 60 if mood == "asleep" else 40  # slower breathing while asleep
        breath = int((self._tick % period) >= period // 2)
        if self._reaction:
            name, i = self._reaction[0][:2]
            return self.frames[name][breath if i is None else i]
        if self._transition:
            return self.frames[self._transition[0][0]][breath]
        if self._blinking and mood not in ("asleep", "happy"):
            mood = "blink"
        return self.frames[mood][breath]

    # ---- painting ----------------------------------------------------
    def paintEvent(self, _):
        p = QPainter(self)
        r = self.reading
        if r and self.bubble:
            self._paint_bubble(p, r.message)
        self._paint_owl(p, r)
        if r:
            self._paint_meter(p, r)

    def _art(self):
        """(drawn sprite side, its snapped left x, snap fn): the sprite and meter share these."""
        dpr = self.devicePixelRatioF()
        side = sprite_side(self.scale, dpr)
        snap = lambda v: round(v * dpr) / dpr
        return side, snap(self.owl_x + (self.sprite - side) / 2), snap

    def _paint_owl(self, p: QPainter, r: Reading | None):
        s = self.scale
        top = BUBBLE_H - self._hop_offset()
        # High DPI (spec §1.4): whole physical px per art px; centred, art row 105 (branch) kept in place,
        # corner snapped to the physical grid so no column ends up a pixel wider than its neighbours
        side, x, snap = self._art()
        k = side / 128  # logical px per art px as drawn; halo and zzz follow the sprite, not 128 × scale
        y = snap(top + (self.sprite - side) * 105 / 128)
        # hidden-pressure halo: three hard bands (A), strength = how much caffeine is hiding
        if self._halo > 0.004:
            c = QPointF(x + 58 * k, y + 55 * k)
            p.setPen(Qt.NoPen)
            for radius, alpha in ((52, 0.12), (40, 0.26), (29, 0.42)):
                p.setBrush(QColor(HIDDEN.red(), HIDDEN.green(), HIDDEN.blue(), int(255 * alpha * self._halo)))
                p.drawEllipse(c, radius * k, radius * k)
        p.setRenderHint(QPainter.SmoothPixmapTransform, False)
        p.drawPixmap(QRectF(x, y, side, side), self._frame(), QRectF(0, 0, 128, 128))
        # floating zzz: pixel font, eye colour, ink outline so it reads on light wallpaper
        if r and not r.state.awake:
            for i, size in enumerate((12 * s, 16 * s, 24 * s)):  # font sizes stay pixel-font multiples
                # each z drifts up and fades; reduced motion keeps them still
                phase = ((self._tick + i * 25) % 75) / 75 if self.motion else 0.0
                p.setOpacity(1 - phase)
                p.setFont(px_font(size, bold=True))
                zx = x + (92 + i * 12 + phase * 10) * k
                zy = y + (20 - phase * 40) * k
                outlined_text(p, QRectF(zx, zy - size, size * 2, size + 4), Qt.AlignLeft | Qt.AlignBottom, "z")
            p.setOpacity(1)

    def _paint_meter(self, p: QPainter, r: Reading):
        """128-unit plate, as wide as the sprite and scaled with it: felt pressure solid, true pressure
        faint, hidden as amber checker; 18 blocks of 4 px with 2 px gaps."""
        st = r.state
        side, mx, snap = self._art()
        p.save()  # drawn in art units, scaled like the sprite so every block is whole physical px
        p.translate(mx, snap(self.h - 40 * self.scale))
        p.scale(side / 128, side / 128)
        plate = QRect(0, 0, METER_W, 32)
        paint_px_frame(p, plate, PET_PLATE)
        x0, y, n = 11, plate.top() + 18, 18  # 18 × 6 px = 108 px, centred in 128
        X = lambda v: x0 + 106 * min(1.0, max(0.0, v))
        for i in range(n):
            v = (i + 0.5) / n
            bx = x0 + i * 6
            if v <= st.s_felt:
                p.fillRect(bx, y, 4, 8, FELT)
            elif v <= st.s and st.hidden > 0.005:
                for cx in (0, 2):  # 2×2 checker: hidden pressure is readable without colour
                    for cy in range(0, 8, 2):
                        if (cx + cy) % 4 == 0:
                            p.fillRect(bx + cx, y + cy, 2, 2, HIDDEN)
            elif v <= st.s:
                p.fillRect(bx, y, 4, 8, FELT_TRUE)
            else:
                p.fillRect(bx, y, 4, 8, OWL_SHADOW)
        p.setFont(px_font(12))
        for v, label in ((st.lower, "L"), (st.upper, "H")):
            x = round(X(v)) - 1
            p.fillRect(x, y - 2, 2, 12, PET_TEXT)
            p.setPen(PET_TEXT)
            lx = max(4, min(x - 8, METER_W - 22))  # keep the letter inside the plate near the ends
            p.drawText(QRectF(lx, plate.top() + 3, 18, 13), Qt.AlignCenter, label)
        p.restore()

    def _paint_bubble(self, p: QPainter, text: str):
        p.setFont(px_font(16))
        flags = Qt.TextWordWrap | Qt.AlignCenter
        bw = self.bubble_w - 16
        h = min(4 * 20, p.fontMetrics().boundingRect(0, 0, bw - 24, 1000, flags, text).height())
        bottom = BUBBLE_H - 12
        rect = QRect((self.w - bw) // 2, bottom - h - 16, bw, h + 16)
        paint_px_frame(p, rect, PET_PLATE, drop=False)
        # stepped tail: 3 rows of 2 px
        cx = self.w // 2
        for row, half in enumerate((6, 4, 2)):
            y = rect.bottom() + 1 + row * 2
            p.fillRect(cx - half - 2, y, 2 * half + 4, 2, OWL_INK)
            p.fillRect(cx - half, y, 2 * half, 2, PET_PLATE if row < 2 else OWL_INK)
        p.setPen(PET_TEXT)
        p.drawText(rect.adjusted(12, 8, -12, -8), flags, text)
