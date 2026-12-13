# Somnowl design system: implementation spec

For PySide6 developers. Pick **one** variation (A is recommended), copy its tokens and stylesheet, and follow the per-surface notes.

**Chosen (2026-12-12):** A · Pixel Roost for every surface, except the curves chart, which uses B · Night Glass. Implemented in `somnowl/pet/theme.py`.

- Design system (tokens, brand book, voice, components): https://claude.ai/artifact/1y7Wk2moJxzg9E6yf1Uh34
- Mocks of every surface, A and B side by side: https://claude.ai/artifact/BGZzvqwPeFjBgLhJSSEcdT

| | **A · Pixel Roost** (recommended) | **B · Night Glass** |
|---|---|---|
| Idea | All chrome uses the sprite's pixel language: 2 px grid, ink outline, bevels | Soft Windows 11 panels around the pixel owl |
| Theme | Dark only | Pet surfaces dark; dialogs follow the Windows theme |
| Fonts | Pixelify Sans (titles, bubble, menus, buttons) + Segoe UI (paragraphs, numbers) | Segoe UI only |
| Hard part | Notched corners and bevels need a small custom `paintEvent` | No real blur behind frameless Qt windows; use translucent solid (Mica on dialogs is optional) |

---

## 1. Rules that apply to both

1. **No text on the bare desktop.** Bubble, meter labels, zzz and toast are always drawn on `pet-plate`, or (zzz only) with a 2 px `owl-ink` outline. This fixes the light-wallpaper bug. In `owl.py`: the L/H labels and zzz are currently `TEXT` drawn straight onto the transparent window, so they vanish on light wallpapers.
2. **Pet surfaces ignore the Windows theme.** They always use `pet-plate` + `pet-text`.
3. **Amber (`hidden`) only means hidden pressure.** Never a button, focus or brand colour.
4. **Integer scaling only.** Sprite at 1×/2×/3×, `QPainter.SmoothPixmapTransform` off. On 125/150% DPI, draw each art pixel as `floor(2 * devicePixelRatio)` physical pixels (so 2, 3 or 4), never a fraction like 2.5.
5. **Fonts**: ship `PixelifySans-Regular.ttf` and `-SemiBold.ttf` (OFL) in `somnowl/pet/fonts/` and load with `QFontDatabase.addApplicationFont`. UI stack: `"Segoe UI Variable Text", "Segoe UI"`, fallback `Inter` / system sans on non-Windows (`QFont.setFamilies([...])`).
6. **No emoji** in menus or the owl's messages (replace `☕ 🌙 📈 ⚙` in `app.py` with icons from §5).

## 2. Tokens

### Shared colours

| Token | Dark | Light | Use |
|---|---|---|---|
| `owl-ink` | `#08071A` | same | Sprite outline, A outlines, text on `owl-eye` |
| `owl-shadow` | `#2B293F` | same | A raised panel, button bottom bevel |
| `owl-body` | `#3E3B66` | same | A buttons, selected row, title bar |
| `owl-sheen` | `#6E84B1` | same | Bevel highlight only (not for text) |
| `owl-eye` | `#CBDBFC` | same | A primary button, pixel zzz |
| `pet-plate` | `rgba(26,22,40,0.94)` | same | Bubble, meter plate, toast |
| `pet-text` | `#f2eefc` | same | Text on `pet-plate` (16:1) |
| `felt` | `#8fd3ff` | `#1f6fa8` | Felt pressure (meter, chart) |
| `felt-true` | `rgba(143,211,255,0.28)` | `rgba(31,111,168,0.25)` | True pressure (faint) |
| `hidden` | `#f5b83d` | `#9a5c00` | Hidden pressure: halo, meter overflow, chart band |
| `danger` | `#ff8f8f` | `#b3261e` | Inline errors |
| `ok` | `#8fe3b0` | `#1d7a46` | Confirmations |
| `surface-0` | `#12101f` | `#f5f4fa` | Dialog background |
| `surface-1` | `#1d1a33` | `#ffffff` | Inputs, menus, cards |
| `surface-2` | `#2b293f` | `#e9e7f3` | Hover / pressed rows |
| `line` | `#3e3b66` | `#cfcbe0` | Dividers, input borders |
| `ink` | `#f2eefc` | `#1b1930` | Body text |
| `ink-muted` | `#a9a3c4` | `#57536f` | Hints, units (6.5:1 or more) |
| `accent` | `#CBDBFC` | `#3E3B66` | Primary button, focus ring, switch on |
| `accent-ink` | `#08071A` | `#ffffff` | Text on `accent` |

Variation-only: A `a-panel #1d1a33`, `a-bevel-hi #3E3B66`, `a-bevel-lo #13112a`, `a-btn-hover #4d4a80`. B `b-glass` dark `rgba(26,23,44,0.88)` / light `rgba(255,255,255,0.90)`, `b-glass-line` dark `rgba(203,219,252,0.16)` / light `rgba(27,25,48,0.12)`, `b-btn` dark `rgba(203,219,252,0.10)` / light `rgba(27,25,48,0.06)`.

### Type

| Style | Family | Size / line | Weight | Use |
|---|---|---|---|---|
| `px-display` | Pixelify Sans | 32 / 36 | 600 | A nudge title |
| `px-title` | Pixelify Sans | 24 / 28 | 600 | A dialog titles |
| `px-body` | Pixelify Sans | 16 / 20 | 400 | A bubble, menus, buttons, labels |
| `ui-display` | Segoe UI | 26 / 32 | 600 | B nudge title |
| `ui-title` | Segoe UI | 18 / 24 | 600 | B dialog titles, stat values |
| `ui-body` | Segoe UI | 14 / 20 | 400 | Paragraphs, input values (both) |
| `ui-bubble` | Segoe UI | 13 / 18 | 500 | B bubble, menus, toast |
| `ui-caption` | Segoe UI | 12 / 16 | 400 | Hints, units, chart axes |
| `ui-overline` | Segoe UI | 11 / 12, +0.7 px, uppercase | 600 | Group headings |

Pixel text only at 16/24/32 px. Sizes are px; in Qt use `QFont.setPixelSize`, not point sizes.

### Spacing, radius, elevation

- Spacing: `2, 4, 8, 12, 16, 24, 32` px. A uses multiples of 2 for everything.
- Radius: A `0` everywhere. B `8` inputs/rows, `10` buttons, `14` panels, `999` pills.
- Elevation: one level. A `6px 6px 0 rgba(8,7,26,.45)` hard drop (paint a rect offset by 6 px). B `0 12px 32px rgba(8,7,26,.42)` (`QGraphicsDropShadowEffect(blurRadius=32, offset=(0,12), color=#6b08071A)`), only on top-level floating panels.

### Motion (ms)

| Constant | Value | Notes |
|---|---|---|
| `T_BREATH` | 800 | per frame, awake (current code: 40 ticks × 40 ms / 2 = 800 ✓) |
| `T_BREATH_ASLEEP` | 1200 | per frame, asleep (current 60 ticks → 1200 ✓) |
| `T_BLINK` | 160 | 4 ticks; next blink random 2400–6400 |
| `T_MOOD` | 120 | mood change shows the blink frame first |
| `T_HOP` | 320 | 4 steps: −4, −8, −4, 0 px (2 art px), no easing |
| `T_EYELIDS` | 450 | sleepy → blink → asleep, 150 each |
| `T_HALO` | 600 | halo alpha, OutCubic (`QVariantAnimation`) |
| `T_BUBBLE` | 160 | bubble opacity |
| `T_TOAST` | 6000 | undo window, pauses on hover/focus |
| `T_SNOOZE_LOCK` | 10000 | existing |

Reduced motion: read `SystemParametersInfoW(SPI_GETCLIENTAREAANIMATION)` on Windows; when off, skip hop, zzz drift and halo fade. Keep breathing and blinking.

## 3. Variation A · Pixel Roost: stylesheet

QSS can't draw notched corners or bevels, so the outline is painted by a tiny helper; QSS handles colours, fonts and padding. Apply with `app.setStyleSheet(QSS_A)`.

```python
QSS_A = """
* { color: #f2eefc; font-family: "Pixelify Sans"; font-size: 16px; }
QDialog, QWidget#Panel { background: #12101f; }
QLabel[role="hint"], QLabel[role="body"] { font-family: "Segoe UI"; font-size: 13px; color: #b4aed0; }
QLabel[role="overline"] { font-family: "Segoe UI"; font-size: 11px; font-weight: 600; color: #a9a3c4; letter-spacing: 0.7px; }
QLabel[role="title"] { font-size: 24px; font-weight: 600; }

QPushButton { background: #3E3B66; border: 2px solid #08071A; border-bottom: 6px solid #2B293F;
              border-top: 4px solid #6E84B1; padding: 4px 14px; border-radius: 0; }
QPushButton:hover   { background: #4d4a80; }
QPushButton:pressed { border-top: 2px solid #08071A; border-bottom: 2px solid #08071A; padding-top: 8px; }
QPushButton:default, QPushButton[primary="true"] { background: #CBDBFC; color: #08071A;
              border-top-color: #ffffff; border-bottom-color: #6E84B1; }
QPushButton:disabled { background: #2B293F; color: #8d86a8; border-top-color: #2B293F; border-bottom-color: #2B293F; }
QPushButton:focus { outline: none; }  /* focus ring painted: 2 px #f2eefc, 4 px outside */

QLineEdit, QSpinBox, QDoubleSpinBox, QTimeEdit {
    background: #13112a; border: 2px solid #08071A; padding: 4px 8px; border-radius: 0;
    font-family: "Segoe UI"; font-size: 14px; font-weight: 600; selection-background-color: #3E3B66; }
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QTimeEdit:focus { border-color: #CBDBFC; }
QLineEdit[invalid="true"], QTimeEdit[invalid="true"] { border-color: #ff8f8f; }

QSlider::groove:horizontal { height: 4px; background: #13112a; border: 2px solid #08071A; }
QSlider::sub-page:horizontal { background: #CBDBFC; }
QSlider::handle:horizontal { width: 12px; height: 16px; margin: -8px 0; background: #CBDBFC;
                             border: 2px solid #08071A; border-bottom: 4px solid #6E84B1; }

QCheckBox::indicator { width: 16px; height: 16px; border: 2px solid #08071A; background: #13112a; }
QCheckBox::indicator:checked { background: #CBDBFC; image: url(:/icons/px_check.png); }

QMenu { background: #1d1a33; border: 2px solid #08071A; padding: 4px; }
QMenu::item { padding: 6px 28px 6px 10px; }
QMenu::item:selected { background: #3E3B66; }
QMenu::separator { height: 2px; background: #3E3B66; margin: 4px 6px; }
QMenu::icon { padding-left: 6px; }

QToolTip { background: #1a1628; color: #f2eefc; border: 2px solid #08071A; font-family: "Segoe UI"; font-size: 12px; }
"""
```

Panels (bubble, menu, toast, dialogs) get the pixel frame painted:

```python
def paint_px_frame(p: QPainter, r: QRect, fill="#1d1a33"):
    """2 px ink outline with notched corners, 2 px bevels, 6 px hard drop."""
    p.fillRect(r.translated(6, 6), QColor(8, 7, 26, 115))     # drop
    p.fillRect(r.adjusted(2, 0, -2, 0), QColor("#08071A"))     # outline, corners left open
    p.fillRect(r.adjusted(0, 2, 0, -2), QColor("#08071A"))
    inner = r.adjusted(2, 2, -2, -2)
    p.fillRect(inner, QColor(fill))
    p.fillRect(QRect(inner.left(), inner.top(), inner.width(), 2), QColor("#3E3B66"))       # hi
    p.fillRect(QRect(inner.left(), inner.bottom() - 1, inner.width(), 2), QColor("#13112a")) # lo
```

Menus and dialogs: `setWindowFlags(... | Qt.FramelessWindowHint)` + `WA_TranslucentBackground`, then call `paint_px_frame` in `paintEvent`. Dialog title bar: 2 px `#08071A` bottom rule on `#3E3B66`.

## 4. Variation B · Night Glass: stylesheet

Two stylesheets; choose by `QGuiApplication.styleHints().colorScheme()` and switch on `colorSchemeChanged`. Pet surfaces (bubble, meter, toast) always use the dark values.

```python
QSS_B_DARK = """
* { font-family: "Segoe UI Variable Text", "Segoe UI"; font-size: 13px; color: #f2eefc; }
QDialog, QWidget#Panel { background: #12101f; }
QLabel[role="title"] { font-size: 18px; font-weight: 600; }
QLabel[role="hint"] { font-size: 12px; color: #a9a3c4; }
QLabel[role="overline"] { font-size: 11px; font-weight: 600; color: #a9a3c4; letter-spacing: 0.7px; }

QPushButton { background: rgba(203,219,252,0.10); border: 1px solid rgba(203,219,252,0.16);
              border-radius: 10px; padding: 7px 16px; font-weight: 600; }
QPushButton:hover { background: rgba(203,219,252,0.18); }
QPushButton:default, QPushButton[primary="true"] { background: #CBDBFC; color: #08071A; border-color: transparent; }
QPushButton:disabled { color: rgba(242,238,252,0.45); background: rgba(203,219,252,0.05); }
QPushButton:focus { border: 2px solid #CBDBFC; }

QLineEdit, QSpinBox, QDoubleSpinBox, QTimeEdit { background: #13112a; border: 1px solid #3e3b66;
    border-radius: 8px; padding: 5px 10px; font-size: 14px; selection-background-color: #3E3B66; }
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QTimeEdit:focus { border: 2px solid #CBDBFC; }
QLineEdit[invalid="true"], QTimeEdit[invalid="true"] { border-color: #ff8f8f; }

QSlider::groove:horizontal { height: 4px; border-radius: 2px; background: #3e3b66; }
QSlider::sub-page:horizontal { border-radius: 2px; background: #CBDBFC; }
QSlider::handle:horizontal { width: 16px; height: 16px; margin: -7px 0; border-radius: 9px;
                             background: #1d1a33; border: 2px solid #CBDBFC; }
QCheckBox::indicator { width: 18px; height: 18px; border-radius: 5px; border: 1px solid #3e3b66; background: #13112a; }
QCheckBox::indicator:checked { background: #CBDBFC; border-color: #CBDBFC; }

QMenu { background: rgba(26,23,44,0.96); border: 1px solid rgba(203,219,252,0.16); border-radius: 14px; padding: 6px; }
QMenu::item { padding: 7px 28px 7px 10px; border-radius: 8px; }
QMenu::item:selected { background: rgba(203,219,252,0.12); }
QMenu::separator { height: 1px; background: rgba(203,219,252,0.16); margin: 4px 8px; }
QToolTip { background: #1a1628; color: #f2eefc; border: 1px solid rgba(203,219,252,0.16); border-radius: 8px; padding: 4px 8px; }
"""

QSS_B_LIGHT = QSS_B_DARK  # then replace values:
for a, b in {"#12101f": "#f5f4fa", "#13112a": "#ffffff", "#1d1a33": "#ffffff", "#3e3b66": "#cfcbe0",
             "color: #f2eefc": "color: #1b1930", "#a9a3c4": "#57536f",
             "rgba(203,219,252,0.10)": "rgba(27,25,48,0.06)", "rgba(203,219,252,0.18)": "rgba(27,25,48,0.11)",
             "rgba(203,219,252,0.16)": "rgba(27,25,48,0.12)", "rgba(203,219,252,0.12)": "rgba(27,25,48,0.08)",
             "rgba(26,23,44,0.96)": "rgba(255,255,255,0.97)", "#CBDBFC": "#3E3B66",
             "color: #08071A": "color: #ffffff", "#ff8f8f": "#b3261e"}.items():
    QSS_B_LIGHT = QSS_B_LIGHT.replace(a, b)
```

QMenu rounded corners need `menu.setWindowFlags(menu.windowFlags() | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)` and `menu.setAttribute(Qt.WA_TranslucentBackground)`. Optional Mica on Windows 11 dialogs: `DwmSetWindowAttribute(hwnd, 38 /*DWMWA_SYSTEMBACKDROP_TYPE*/, 2 /*Mica*/)` with a transparent dialog background; fall back to the solid colour.

## 5. Icons

16 px, one colour (`currentColor` → `ink-muted`, `ink` when selected). Set: cup, moon, sun, chart, gear, undo, eye, power, plus, check, pause.
- A: 8 × 8 pixel bitmaps drawn at 2× (bitmaps are in the mock page source, `PX` object). Render to `QPixmap` with `fillRect` per pixel.
- B: 24-grid line paths, 1.7 px stroke, round caps (`LN` object in the mock page source). Render with `QSvgRenderer`.
- Tray: 16 × 16 pixel owl face (`OWL16` in the mock page source) plus a hand-drawn 32 × 32 version; build a `QIcon` with both sizes. Status: 6 px `hidden` square (A) or circle (B) bottom-right when `state.hidden > 0.02`; eyes closed when asleep.

## 6. Surfaces

**Pet window** (`owl.py`, 256 px wide)
- Bubble: width 240, height fits the text (max 4 lines), tail centred. A: `paint_px_frame` + Pixelify 16/20 + stepped tail (3 rows of 2 px). B: `pet-plate`, radius 14, 1 px `b-glass-line`, Segoe 13/18 medium. Numbers about hidden pressure in `hidden`.
- Meter: on its own plate 220 × 24 (A) / pill (B) at the sprite's bottom. A: 6 px blocks with 2 px gaps; hidden as a 2 × 2 px amber checker; L/H labels Pixelify 12 on the plate. B: 6 px pill; gate ticks only, numbers in the tooltip.
- Halo: centre (116, 110) in sprite space, radius 104. A: three hard bands at alpha 0.42 / 0.26 / 0.12 (radii 58 / 80 / 104). B: smooth radial 0.45 → 0. Overall alpha `min(1, hidden / 0.25)`, animated with `T_HALO`.
- zzz: A Pixelify 16/24/32 in `owl-eye` with a 2 px `owl-ink` outline (draw the text 4× offset ±2 px in ink first). B Segoe 15/19/24 semibold `pet-text` with a dark glow (draw 1 px blurred ink copy, or use a `QPainterPath` stroked 3 px at `rgba(8,7,26,.8)`).

**Right-click menu**: top "Quick log" row with the 3 most recent drinks as chips (a `QWidgetAction`), then `I drank… ▸` (presets with mg right-aligned, `Custom amount…`), `Going to sleep` / `I'm awake`, `Undo: <label> <HH:MM>` (disabled when nothing to undo), separator, `Show my curves`, `Settings…`, `Hide owl`, separator, `Quit`. Accelerators: &D, &S, &U, &C, Se&ttings, &H, &Q.

**Undo toast**: frameless tool window 300 px wide, 8 px above the bubble (below the meter if there's no room above). Text "Logged Club-Mate" + caption "100 mg at 17:02" + `Undo` button + progress bar at the bottom (`felt` in B, `owl-eye` dashed blocks in A). 6 s, pauses on hover or focus. Ctrl+Z (a `QShortcut` on the pet window) triggers it. After undo: "Removed Club-Mate." for 2 s.

**Settings dialog**: one `QDialog`, groups with an overline heading and a 1 px (B) / 2 px bevel (A) divider:
- You: Body mass (`QDoubleSpinBox` 30–200 kg, hint "sets how strong a dose is"); Caffeine half-life (`QSlider` 1.5–9.5 h, step 0.1, value label, hint "Average 5 h, range 1.5–9.5. Longer with hormonal contraception or pregnancy, shorter if you smoke.").
- Your schedule: Usual bedtime, Usual wake time (`QTimeEdit`, `HH:mm`), hint "calibrates your sleep gates".
- Bedtime nudge: switch (`QCheckBox` styled) + `QTimeEdit` + hint "until 06:00".
- App: Start with Windows (writes `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`).
- Footer: Cancel, Save (default). Invalid input: set the `invalid` property, re-polish, show a `danger` hint below ("Use HH:MM, for example 07:30."). No message boxes.

**Curves window**: title "Your sleep pressure". A row of 3 stats first: Sleep gate opens (time), Hidden by caffeine now (`hidden` colour), Caffeine below 10% (time). Then the chart. Matplotlib rcParams per variation: background `surface-0`, axes/grid `#2B293F`, text `ink-muted`, felt line `felt` 2.5 px (A: `drawstyle="steps-post"`, 3 px), true pressure `felt` at 45% alpha, hidden band `fill_between(s_felt, s)` in `hidden` α .35–.45, gates dashed `ink` α .7, sleep spans `owl-body` α .35, drinks as `hidden` markers labelled "80 mg", "now" line in `accent`. Font: Segoe UI in both (A titles stay Pixelify). Empty state text: "No drinks or nights logged yet. This curve uses your usual schedule (23:00 to 07:00)."

**3 AM nudge**: full-screen; A dims with a 2 px ink checker dither at ~86%, B with `rgba(10,9,22,.78)`. Grumpy sprite at 1× above the title "It's 03:12. Bed?" (`px-display` / `ui-display`), body in `ui-body`, buttons "Okay, going to bed" (default, focused) and "15 more minutes · 7" + a countdown bar/ring, disabled for 10 s. Esc ignored while locked. Set `setAccessibleName("It's late")`; announce "Snooze available" once when it unlocks.

**Tray**: `QSystemTrayIcon`, left-click toggles the owl, right-click menu: Hide/Show owl, Quick log ▸, Going to sleep / I'm awake, Undo: …, separator, Show my curves, Pause nudge tonight, Settings…, separator, Quit Somnowl. Tooltip: the current bubble message.

**Onboarding** (first run, when no `log.json`): 3-step dialog with dots and "Step n of 3". 1 "When do you usually sleep?" (bedtime 23:00, wake 07:00). 2 "How much do you weigh?" (60 kg; "Only used on this computer."). 3 "What the glow means" (wired owl + legend: blue = how tired you feel, amber = tiredness caffeine is hiding, H = past this, go to bed). Buttons Skip/Back and Next/Start.

**Empty / error**: empty log → bubble "Nothing logged yet. Right-click me when you have a coffee." Unreadable log → rename it to `log.broken-YYYY-MM-DD.json`, start fresh, show a small dialog "I can't read your log" with "Open folder" and "OK". Never overwrite the broken file.

## 7. Accessibility checklist

- [ ] Text 4.5:1 on its own background in every theme (all token pairs above pass).
- [ ] Visible focus on every control (A: 2 px `pet-text`, 4 px offset; B: 2 px `accent`).
- [ ] All menus and dialogs usable with keyboard only; Enter = default, Esc = cancel (except the locked nudge).
- [ ] `setAccessibleName` on the pet window ("Somnowl") and `setAccessibleDescription` = the current message.
- [ ] Hidden pressure distinguishable without colour (A dither pattern; B label in tooltip and curves legend).
- [ ] Reduced motion respected (§2 Motion).
