"""Design tokens and Qt styling. Variation A "Pixel Roost" everywhere; the curves chart uses B "Night Glass".

Spec: docs/design/DESIGN_SYSTEM.md
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from PySide6.QtCore import QRect, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QGuiApplication, QPainter

FONTS = Path(__file__).parent / "fonts"

# shared tokens
OWL_INK = QColor("#08071A")
OWL_SHADOW = QColor("#2B293F")
OWL_BODY = QColor("#3E3B66")
OWL_SHEEN = QColor("#6E84B1")
OWL_EYE = QColor("#CBDBFC")
PET_PLATE = QColor(26, 22, 40, 240)
PET_TEXT = QColor("#f2eefc")
FELT = QColor("#8fd3ff")
FELT_TRUE = QColor(143, 211, 255, 72)
HIDDEN = QColor("#f5b83d")
A_PANEL = QColor("#1d1a33")
A_BEVEL_HI = QColor("#3E3B66")
A_BEVEL_LO = QColor("#13112a")

# Qt doesn't resolve generic names like "sans-serif" (offscreen it picked Agency FB), so list real families:
# Windows, then the usual macOS / Linux sans faces
UI_FAMILIES = ["Segoe UI Variable Text", "Segoe UI", "Inter", "Helvetica Neue", "Noto Sans", "DejaVu Sans", "Arial"]
UI_QSS = ", ".join(f'"{f}"' for f in UI_FAMILIES)


def px_font(px: int, bold: bool = False) -> QFont:
    """Pixel font at one of its crisp sizes (16/24/32, 12 for tiny labels)."""
    f = QFont()
    f.setFamilies(["Pixelify Sans", *UI_FAMILIES])
    f.setPixelSize(px)
    f.setWeight(QFont.DemiBold if bold else QFont.Normal)
    f.setStyleStrategy(QFont.NoAntialias)
    for tag in ("liga", "clig"):  # Pixelify's "fi" ligature renders as a stray glyph
        f.setFeature(QFont.Tag(tag), 0)
    return f


def paint_px_frame(p: QPainter, r: QRect, fill: QColor = A_PANEL, drop: bool = True) -> None:
    """2 px ink outline with notched corners, 2 px bevels, 6 px hard drop."""
    if drop:
        p.fillRect(r.translated(6, 6), QColor(8, 7, 26, 115))
    p.fillRect(r.adjusted(2, 0, -2, 0), OWL_INK)  # outline, corners left open
    p.fillRect(r.adjusted(0, 2, 0, -2), OWL_INK)
    inner = r.adjusted(2, 2, -2, -2)
    p.fillRect(inner, fill)
    p.fillRect(QRect(inner.left(), inner.top(), inner.width(), 2), A_BEVEL_HI)
    p.fillRect(QRect(inner.left(), inner.bottom() - 1, inner.width(), 2), A_BEVEL_LO)


def outlined_text(p: QPainter, rect: QRectF, flags, text: str, color: QColor = OWL_EYE) -> None:
    """Text with a 2 px ink outline, so it reads on any wallpaper."""
    p.setPen(OWL_INK)
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        p.drawText(rect.translated(dx, dy), flags, text)
    p.setPen(color)
    p.drawText(rect, flags, text)


QSS_A = """
* { color: #f2eefc; font-family: "Pixelify Sans", "Segoe UI"; font-size: 16px; }
QDialog, QWidget#Panel { background: #12101f; }
QLabel[role="hint"], QLabel[role="body"] { font-family: "Segoe UI"; font-size: 13px; color: #b4aed0; }
QLabel[role="overline"] { font-family: "Segoe UI"; font-size: 11px; font-weight: 600; color: #a9a3c4;
                          letter-spacing: 0.7px; }
QLabel[role="title"] { font-size: 24px; font-weight: 600; }
QLabel[role="display"] { font-size: 32px; font-weight: 600; }
QLabel[role="lead"] { font-family: "Segoe UI"; font-size: 14px; color: #f2eefc; }

QPushButton { background: #3E3B66; border: 2px solid #08071A; border-bottom: 6px solid #2B293F;
              border-top: 4px solid #6E84B1; padding: 4px 14px; border-radius: 0; }
QPushButton:hover   { background: #4d4a80; }
QPushButton:pressed { border-top: 2px solid #08071A; border-bottom: 2px solid #08071A; padding-top: 8px; }
QPushButton:default, QPushButton[primary="true"] { background: #CBDBFC; color: #08071A;
              border-top-color: #ffffff; border-bottom-color: #6E84B1; }
QPushButton:disabled { background: #2B293F; color: #8d86a8; border-top-color: #2B293F;
              border-bottom-color: #2B293F; }
/* QSS ignores outline: the ring is the border, bottom bevel kept as the button's shadow */
QPushButton:focus { border-color: #f2eefc; border-bottom-color: #2B293F; }

QLineEdit, QSpinBox, QDoubleSpinBox, QTimeEdit {
    background: #13112a; border: 2px solid #08071A; padding: 4px 8px; border-radius: 0;
    font-family: "Segoe UI"; font-size: 14px; font-weight: 600; selection-background-color: #3E3B66;
    selection-color: #f2eefc; }
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QTimeEdit:focus { border-color: #CBDBFC; }
QComboBox { background: #13112a; border: 2px solid #08071A; padding: 4px 8px; border-radius: 0;
            font-family: "Segoe UI"; font-size: 14px; font-weight: 600; }
QComboBox:focus { border-color: #CBDBFC; }
QComboBox::drop-down { width: 0; border: none; }
QComboBox QAbstractItemView { background: #1d1a33; border: 2px solid #08071A; selection-background-color: #3E3B66;
                              font-family: "Segoe UI"; font-size: 14px; }
/* the default spin arrows render as blank dark boxes under this style; type, scroll or use ↑/↓ instead */
QAbstractSpinBox::up-button, QAbstractSpinBox::down-button { width: 0; border: none; }
QLineEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled, QTimeEdit:disabled { color: #8d86a8; }

/* checked = pale box + ink pixel check (image written by apply()); unchecked = empty dark box */
QCheckBox::indicator, QMenu::indicator { width: 16px; height: 16px; border: 2px solid #08071A; background: #13112a; }
QCheckBox::indicator:hover, QMenu::indicator:selected { border-color: #6E84B1; }
QCheckBox::indicator:checked, QMenu::indicator:checked { background: #CBDBFC; image: url(CHECK_INK); }
QCheckBox::indicator:focus { border-color: #f2eefc; }
QCheckBox::indicator:disabled, QMenu::indicator:disabled { background: #2B293F; border-color: #2B293F; }
QCheckBox::indicator:checked:disabled, QMenu::indicator:checked:disabled { image: url(CHECK_MUTED); }
QCheckBox:disabled { color: #8d86a8; }
QMenu::indicator { margin-left: 6px; }

QMenu { background: #1d1a33; border: 2px solid #08071A; padding: 4px; }
QMenu::item { padding: 6px 28px 6px 10px; }
QMenu::item:selected { background: #3E3B66; }
QMenu::item:disabled { color: #8d86a8; }
QMenu::separator { height: 2px; background: #3E3B66; margin: 4px 6px; }

QToolTip { background: #1a1628; color: #f2eefc; border: 2px solid #08071A; font-family: "Segoe UI";
           font-size: 12px; }
""".replace('"Segoe UI"', UI_QSS)  # non-Windows fallback for every Segoe UI rule


def apply(app) -> None:
    """Load the bundled pixel font (OFL) and install the A stylesheet app-wide."""
    QFontDatabase.addApplicationFont(str(FONTS / "PixelifySans.ttf"))
    # QSS can't set font features, but styled widgets keep the app font's: this fixes the broken "fi" in menus/dialogs
    f = QFont(app.font())
    f.setFamilies(["Pixelify Sans", *UI_FAMILIES])
    for tag in ("liga", "clig"):
        f.setFeature(QFont.Tag(tag), 0)
    app.setFont(f)
    app.setStyleSheet(QSS_A.replace("CHECK_INK", check_image(OWL_INK)).replace("CHECK_MUTED", check_image(QColor("#8d86a8"))))


def check_image(color: QColor) -> str:
    """Write the pixel check for QSS `image:` (needs a file path) and return it with forward slashes.

    Generated at runtime, so it works the same from source and from the PyInstaller onefile exe.
    Drawn at 3 device px per art pixel (@3x): crisp at 150 %, and Qt scales it by whole steps elsewhere.
    """
    from .icons import px_pixmap  # icons imports theme

    out = Path(tempfile.gettempdir()) / "somnowl-qss"
    out.mkdir(exist_ok=True)
    path = out / f"check-{color.name()[1:]}.png"
    for suffix, scale in (("", 2), ("@2x", 4), ("@3x", 6)):
        # crop the 8×8 art to its 7×5 glyph (rows 1-5, cols 0-6) so QSS centres it in the box
        px_pixmap("check", color, scale).copy(0, scale, 7 * scale, 5 * scale).save(
            str(path.with_name(path.stem + suffix + ".png")))
    return path.as_posix()


# ---- variation B, chart only (follows the Windows light/dark setting) -----------------
CHART_B = {
    "dark": {"bg": "#12101f", "grid": "#2B293F", "text": "#a9a3c4", "ink": "#f2eefc",
             "felt": "#8fd3ff", "hidden": "#f5b83d", "sleep": "#3E3B66", "accent": "#CBDBFC"},
    "light": {"bg": "#f5f4fa", "grid": "#e9e7f3", "text": "#57536f", "ink": "#1b1930",
              "felt": "#1f6fa8", "hidden": "#9a5c00", "sleep": "#cfcbe0", "accent": "#3E3B66"},
}


def chart_colors() -> dict:
    dark = QGuiApplication.styleHints().colorScheme() != Qt.ColorScheme.Light
    return CHART_B["dark" if dark else "light"]


def animations_enabled() -> bool:
    """Windows "Show animations in Windows" (reduced motion, spec §2); assumed on elsewhere."""
    import sys
    if sys.platform != "win32":
        return True
    import ctypes
    on = ctypes.c_int(1)
    ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(on), 0)  # SPI_GETCLIENTAREAANIMATION
    return bool(on.value)
