"""Pixel icons (variation A): 8×8 bitmaps drawn at 2×, and the 16/32 px tray owl.

Bitmaps come from the mock page (docs/design/DESIGN_SYSTEM.md §5, `PX` and `OWL16`).
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap

from .theme import HIDDEN, OWL_BODY, OWL_EYE, OWL_INK, OWL_SHEEN

INK = QColor("#f2eefc")
INK_MUTED = QColor("#a9a3c4")

PX = {
    "cup": [".#.#....", "#.#.....", "######..", "######.#", "######.#", "######..", ".####...", "........"],
    "moon": ["..###...", ".##.....", "##......", "##......", "##......", ".##...#.", "..####..", "........"],
    "sun": ["#..#..#.", ".#.#.#..", "..###...", "#######.", "..###...", ".#.#.#..", "#..#..#.", "........"],
    "chart": ["#.......", "#.....#.", "#....#..", "#.#.#...", "#..#....", "#.......", "#######.", "........"],
    "gear": ["...#....", ".#####..", ".##.##..", "###.###.", ".##.##..", ".#####..", "...#....", "........"],
    "undo": ["..#.....", ".##.....", "#######.", ".##...#.", "..#...#.", "......#.", "..####..", "........"],
    "eye": ["........", "..####..", ".#....#.", "#..##..#", ".#....#.", "..####..", "........", "........"],
    "power": ["...#....", ".#.#.#..", "#..#..#.", "#.....#.", "#.....#.", ".#...#..", "..###...", "........"],
    "plus": ["...#....", "...#....", "...#....", "#######.", "...#....", "...#....", "...#....", "........"],
    "check": ["........", "......#.", ".....#..", "#...#...", ".#.#....", "..#.....", "........", "........"],
    "pause": ["........", ".##.##..", ".##.##..", ".##.##..", ".##.##..", ".##.##..", "........", "........"],
}

OWL16 = ["..k..........k..", ".kbk........kbk.", ".kbbk......kbbk.", ".kbbbkkkkkkbbbk.",
         ".kbbbbbbbbbbbbk.", "kbbsssbbbbsssbbk", "kbseeesbbseeesbk", "kbsekesbbsekesbk",
         "kbseeesbbseeesbk", "kbbsssbkkbsssbbk", "kbbbbbbkkbbbbbbk", ".kbbbbbbbbbbbbk.",
         ".kbbbsbbbbsbbbk.", "..kbbbbbbbbbbk..", "...kkbbbbbbkk...", ".....kkkkkk....."]
_PAL = {"k": OWL_INK, "b": OWL_BODY, "s": OWL_SHEEN, "e": OWL_EYE}


def _paint(rows: list[str], scale: int, colour) -> QPixmap:
    """One fillRect per art pixel; `colour(char, x, y)` returns a QColor or None."""
    pm = QPixmap(len(rows[0]) * scale, len(rows) * scale)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if (col := colour(c, x, y)) is not None:
                p.fillRect(x * scale, y * scale, scale, scale, col)
    p.end()
    return pm


def px_pixmap(name: str, color: QColor = INK_MUTED, scale: int = 2) -> QPixmap:
    return _paint(PX[name], scale, lambda c, x, y: color if c == "#" else None)


def px_icon(name: str) -> QIcon:
    """16 px icon: ink-muted normally, ink when the menu row is selected."""
    icon = QIcon(px_pixmap(name))
    for mode in (QIcon.Active, QIcon.Selected):
        icon.addPixmap(px_pixmap(name, INK), mode)
    return icon


def owl_pixmap(scale: int = 1, hidden: bool = False, asleep: bool = False) -> QPixmap:
    def colour(c, x, y):
        if c == ".":
            return None
        if asleep and c == "e":  # eyes closed: a lid line across the pupil row
            return OWL_INK if y == 7 else OWL_SHEEN
        return _PAL[c]

    pm = _paint(OWL16, scale, colour)
    if hidden:  # 6 px amber status square, bottom-right, 1 px ink edge
        p = QPainter(pm)
        p.fillRect(9 * scale, 9 * scale, 7 * scale, 7 * scale, OWL_INK)
        p.fillRect(10 * scale, 10 * scale, 6 * scale, 6 * scale, HIDDEN)
        p.end()
    return pm


def tray_icon(hidden: bool = False, asleep: bool = False) -> QIcon:
    """16 px owl face plus a 2× 32 px copy, so Windows picks the crisp one at any DPI."""
    icon = QIcon()
    for scale in (1, 2):
        icon.addPixmap(owl_pixmap(scale, hidden, asleep))
    return icon
