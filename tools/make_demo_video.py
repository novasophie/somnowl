"""Demo video: the owl through a day, every window, the science, where to download.

    python tools/make_demo_video.py      -> docs/figures/demo/somnowl_demo.mp4

Renders the real widgets offscreen (at 2x pixel density, so text stays sharp at 1080p) with made-up
logs, then pipes the frames to ffmpeg. Never touches your own log. Needs ffmpeg on PATH.
"""

from __future__ import annotations

import io
import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from PySide6.QtCore import QBuffer, QPoint, QRect, Qt  # noqa: E402
from PySide6.QtGui import QPixmap, QRegion  # noqa: E402
from PySide6.QtWidgets import QApplication, QWidget  # noqa: E402

from make_demo_media import MOODS, SPRITES, demo_log  # noqa: E402
from somnowl import engine  # noqa: E402
from somnowl.store import Log  # noqa: E402

W, H, FPS, FADE = 1920, 1080, 30, 0.5
BG = (19, 17, 42)
INK, MUTED, ACCENT = (242, 238, 252), (185, 178, 217), (203, 219, 252)
PIXEL = str(ROOT / "somnowl" / "pet" / "fonts" / "PixelifySans.ttf")
OUT = ROOT / "docs" / "figures" / "demo" / "somnowl_demo.mp4"
DAY = datetime(2026, 12, 12)


def font(size, pixel=False):
    return ImageFont.truetype(PIXEL if pixel else "C:/Windows/Fonts/segoeui.ttf", size)


def to_pil(pm: QPixmap) -> Image.Image:
    buf = QBuffer()
    buf.open(QBuffer.ReadWrite)
    pm.save(buf, "PNG")
    return Image.open(io.BytesIO(bytes(buf.data()))).convert("RGBA")


def card(title: str, caption: str = "", pic: Image.Image | None = None, side: Image.Image | None = None) -> Image.Image:
    """One video frame: heading, caption, and a picture (or two) centred below."""
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((W // 2, 90), title, font=font(64, True), fill=INK, anchor="mm")
    y = 160
    for line in caption.split("\n"):
        if line:
            d.text((W // 2, y), line, font=font(34), fill=MUTED, anchor="mm")
        y += 48
    pics = [p for p in (pic, side) if p is not None]
    if pics:
        top, room_h = y + 20, H - y - 60
        gap = 80
        room_w = (W - 160 - gap * (len(pics) - 1)) // len(pics)
        fitted = []
        for p in pics:
            k = min(1.0, room_w / p.width, room_h / p.height)  # only ever shrink
            fitted.append(p if k == 1 else p.resize((int(p.width * k), int(p.height * k)), Image.LANCZOS))
        x = (W - sum(p.width for p in fitted) - gap * (len(fitted) - 1)) // 2
        for p in fitted:
            im.paste(p, (x, top + (room_h - p.height) // 2), p)
            x += p.width + gap
    return im


def owl_frames(r: engine.Reading, scale: int = 2, bubble: bool = True) -> list[Image.Image]:
    """The real pet owl for one reading: two breathing frames, settled (no fade-in or blink)."""
    from somnowl.pet.owl import OwlWidget

    owl = OwlWidget(None, scale)
    owl._timer.stop()
    owl.bubble = bubble
    owl.set_reading(r)
    owl._halo_anim.stop()
    owl._halo, owl._transition, owl._reaction, owl._blinking = min(1.0, r.state.hidden / 0.25), [], [], 0
    out = []
    for tick in (0, 20 if owl._mood != "asleep" else 30):
        owl._tick = tick
        out.append(snap(owl, transparent=True))
    return out


def snap(w: QWidget, transparent: bool = False) -> Image.Image:
    """Render a widget at 2x pixel density: sharp text at 1080p without a 2x virtual screen."""
    pm = QPixmap(w.size() * 2)
    pm.setDevicePixelRatio(2)
    pm.fill(Qt.transparent if transparent else Qt.black)
    w.render(pm, QPoint(), QRegion(), QWidget.DrawChildren if transparent else QWidget.DrawWindowBackground | QWidget.DrawChildren)
    return to_pil(pm)


def grab(w: QWidget, app: QApplication, fit: bool = True) -> Image.Image:
    w.show()
    app.processEvents()
    if fit:
        w.adjustSize()
        app.processEvents()
    im = snap(w)
    w.close()
    return im


def day_log(until: datetime, drink: bool, asleep_at: datetime | None = None) -> Log:
    log = Log()
    for d in range(5, 0, -1):
        log.go_to_sleep(DAY - timedelta(days=d) + timedelta(hours=-1))  # 23:00
        log.wake_up(DAY - timedelta(days=d) + timedelta(hours=7))
    log.go_to_sleep(DAY - timedelta(hours=1))
    log.wake_up(DAY + timedelta(hours=7))
    if drink and until >= DAY + timedelta(hours=17):
        log.add_drink(100, "Club-Mate (500 ml)", DAY + timedelta(hours=17))
    if asleep_at:
        log.go_to_sleep(asleep_at)
    return log


def scenes(app: QApplication) -> list[tuple[list[Image.Image], float]]:
    """[(frames that alternate like breathing, seconds)]"""
    from somnowl.pet import theme
    from somnowl.pet.app import NudgeOverlay, PetWindow
    from somnowl.pet.curves import CurvesDialog
    from somnowl.pet.settings import SettingsDialog
    from somnowl.pet.tour import Tour
    from somnowl.pet.weekly import WeeklyDialog

    theme.apply(app)
    Log.save = lambda self, path=None: None  # demo only: never write a log.json
    out = []

    def add(frames, secs):
        out.append((frames if isinstance(frames, list) else [frames], secs))

    # 1. title
    strip = Image.new("RGBA", (128 * 3 * len(MOODS), 128 * 3), (0, 0, 0, 0))
    strips = []
    for i in (0, 1):
        s = strip.copy()
        for k, m in enumerate(MOODS):
            sp = Image.open(SPRITES / f"owl_{m}_{i}.png").convert("RGBA").resize((384, 384), Image.NEAREST)
            s.paste(sp, (384 * k, 0), sp)
        strips.append(s)
    add([card("Somnowl", "A desktop owl that runs a real model of your sleep and caffeine.\n"
              "Built for NeuroQuest 2026.", s) for s in strips], 5)

    # 2. a day with the owl
    moments = [
        (7, 30, False, None, "07:30 - just woke up", "Sleep pressure is low after a full night, so the owl is happy."),
        (15, 30, False, None, "15:30 - afternoon", "Pressure builds the longer you are awake. The bar fills block by block."),
        (17, 30, True, None, "17:30 - a Club-Mate at 17:00", "Caffeine blocks adenosine receptors. The amber glow and checker show\n"
                                                         "tiredness that is still there, just hidden. Sleep gate: 23:02 -> 23:54."),
        (22, 0, True, None, "22:00 - evening", "Pressure is close to the sleep gate (H), so the owl gets sleepy."),
        (24, 30, True, None, "00:30 - still up", "Past the point where the model says you would fall asleep: grumpy."),
        (26, 30, True, DAY + timedelta(hours=25, minutes=45), "02:30 - asleep",
         "Tell the owl you are going to sleep and pressure drains overnight."),
    ]
    for h, mi, drink, asleep, title, cap in moments:
        t = DAY + timedelta(hours=h, minutes=mi)
        r = engine.read(day_log(t, drink, asleep), t)
        add([card(title, cap, f) for f in owl_frames(r)], 4.5)

    # 3. right-click menu
    t = datetime.now().replace(hour=23, minute=40, second=0, microsecond=0)
    log = demo_log(t)
    pet = PetWindow(log)
    pet._maybe_nudge = lambda: None
    pet.reading = engine.read(log, t)
    pet.owl.set_reading(pet.reading)
    menu = pet._context_menu()
    menu.popup(QPoint(0, 0))
    app.processEvents()
    menu_im = snap(menu)
    menu.close()
    owl_im = owl_frames(pet.reading, bubble=False)
    add([card("Right-click the owl", "Log a drink in one click, say you are going to sleep or waking up,\n"
              "and open every window from here.", o, menu_im) for o in owl_im], 6)

    # 4. logged toast
    pet.toast.show_logged("Club-Mate", 100, t, QRect(0, 0, 10, 10))
    app.processEvents()
    toast = snap(pet.toast, transparent=True)
    pet.toast.hide()
    add(card("Every action can be undone", "A drink logged by mistake? Click Undo, or press Ctrl+Z.", toast), 4)

    # 5. windows
    now = datetime.now().replace(second=0, microsecond=0)  # the curves window always reads the real clock
    today = now.replace(hour=0, minute=0)
    clog = Log()
    for d in range(6, -1, -1):  # nights ending today, an espresso each morning, a Club-Mate 3 h ago
        clog.go_to_sleep(today - timedelta(days=d, hours=1))
        clog.wake_up(today - timedelta(days=d) + timedelta(hours=7))
        clog.add_drink(80, "Espresso", today - timedelta(days=d) + timedelta(hours=9))
    clog.add_drink(100, "Club-Mate (500 ml)", now - timedelta(hours=3))
    add(card("Curves", "Your sleep pressure, caffeine and sleep gate over the last and next day,\n"
             "with a plain-English summary anyone can read.", grab(CurvesDialog(clog), app, fit=False)), 7)
    add(card("This week", "How long you slept each night and how much caffeine you had.",
             grab(WeeklyDialog(log, now=t), app)), 5)
    nudge = NudgeOverlay(pet.reading, lambda: None, lambda: None)
    nudge.resize(960, 540)
    nudge.show()
    app.processEvents()
    add(card("Bedtime nudge", "When it is late and your sleep gate is open, the owl gently suggests bed.\n"
             "Snooze it or say you are going to sleep.", snap(nudge)), 5)
    nudge.close()
    add(card("Settings", "Your usual schedule, caffeine sensitivity, owl size, nudges and start with Windows.",
             grab(SettingsDialog(log.settings, log=log), app)), 5)

    # 6. the tour
    tour = Tour()
    tour.show()
    app.processEvents()
    for i in range(tour.n):
        tour._show(i)
        app.processEvents()
        add(card("Basics tour", "Runs once on first start and any time from the menu:\n"
                 "what every mood and symbol means, with examples.", snap(tour)), 4)
    tour.close()

    # 7. hiding
    pet.toast.show_hint("Owl hidden", "Click the owl icon in the taskbar tray, by the clock "
                        "(under ^ if you can't see it), to bring it back.", QRect(0, 0, 10, 10))
    app.processEvents()
    add(card("Out of the way when you need it", "Drag it anywhere, lock its position, or hide it to the tray.",
             snap(pet.toast, transparent=True)), 4)
    pet.toast.hide()

    # 8. the science
    fig = Image.open(ROOT / "docs" / "figures" / "3_drake_2013_comparison.png").convert("RGBA")
    add(card("Real neuroscience inside", "Borbely two-process model + caffeine pharmacokinetics + adenosine\n"
             "receptor occupancy, calibrated to Drake et al. 2013 (400 mg caffeine at 0, 3 and 6 h before bed).",
             fig), 7)
    fig2 = Image.open(ROOT / "docs" / "figures" / "2_club_mate_hidden_pressure.png").convert("RGBA")
    add(card("Hidden sleep pressure", "Caffeine does not remove tiredness, it hides it.\n"
             "When it wears off, the pressure that built up underneath comes back.", fig2), 7)

    # 9. outro
    add([card("Somnowl", "Download: github.com/novasophie/somnowl/releases\n\n"
              "Everything stays on your computer. Educational, not medical advice.", s) for s in strips], 5)
    return out


def main():
    app = QApplication.instance() or QApplication([])
    sc = scenes(app)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow",
                           "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUT)],
                          stdin=subprocess.PIPE)
    breath = int(0.8 * FPS)
    frames = [[f.convert("RGB") for f in fs] for fs, _ in sc]
    fade = int(FADE * FPS)
    for k, (fs, secs) in enumerate(sc):
        n = int(secs * FPS)
        for i in range(n):
            im = frames[k][(i // breath) % len(frames[k])]
            if k + 1 < len(sc) and i >= n - fade:  # crossfade into the next scene
                im = Image.blend(im, frames[k + 1][0], (i - (n - fade) + 1) / (fade + 1))
            ff.stdin.write(im.tobytes())
    ff.stdin.close()
    assert ff.wait() == 0, "ffmpeg failed"
    print(OUT.relative_to(ROOT), f"{sum(s for _, s in sc):.0f} s")


if __name__ == "__main__":
    main()
