"""Write-up media: an animated GIF of every mood and screenshots of each window.

    python tools/make_demo_media.py      -> docs/figures/demo/

Renders offscreen with a made-up demo log (a late Club-Mate on a short night), so
it never touches your own log.
"""

from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from somnowl.store import Log  # noqa: E402

OUT = ROOT / "docs" / "figures" / "demo"
SPRITES = ROOT / "somnowl" / "pet" / "sprites"
MOODS = ["happy", "idle", "wired", "sleepy", "grumpy", "asleep"]
BG = (19, 17, 42)  # owl-ink night sky, so the transparent sprite edges read


def moods_gif(scale: int = 2) -> Path:
    """All six moods side by side, breathing (frame 0 / frame 1)."""
    frames = []
    for i in (0, 1):
        strip = Image.new("RGB", (128 * scale * len(MOODS), 128 * scale), BG)
        for k, mood in enumerate(MOODS):
            sp = Image.open(SPRITES / f"owl_{mood}_{i}.png").convert("RGBA")
            sp = sp.resize((128 * scale, 128 * scale), Image.NEAREST)  # pixel art: integer, no smoothing
            strip.paste(sp, (128 * scale * k, 0), sp)
        frames.append(strip)
    path = OUT / "owl_moods.gif"
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=600, loop=0)
    return path


def demo_log(now: datetime) -> Log:
    log = Log()
    for d in range(6, 0, -1):  # a week of nights drifting later
        day = now - timedelta(days=d)
        log.go_to_sleep(day.replace(hour=23, minute=30) - timedelta(days=1) + timedelta(minutes=10 * d))
        log.wake_up(day.replace(hour=7, minute=15))
        log.add_drink(80, "Espresso", day.replace(hour=9))
    log.add_drink(100, "Club-Mate (500 ml)", now - timedelta(hours=4))
    return log


def screenshots() -> list[Path]:
    from somnowl.pet import theme
    from somnowl.pet.app import NudgeOverlay, PetWindow
    from somnowl.pet.curves import CurvesDialog
    from somnowl.pet.settings import SettingsDialog
    from somnowl.pet.weekly import WeeklyDialog
    from somnowl import engine

    app = QApplication.instance() or QApplication([])
    theme.apply(app)
    now = datetime.now().replace(hour=23, minute=40, second=0, microsecond=0)
    log = demo_log(now)
    Log.save = lambda self, path=None: None  # demo only: never write a log.json
    pet = PetWindow(log)
    pet._maybe_nudge = lambda: None
    pet.reading = engine.read(log, now)
    pet.owl.set_reading(pet.reading)
    nudge = NudgeOverlay(pet.reading, lambda: None, lambda: None)
    nudge.resize(1280, 720)
    shots = {"pet": pet, "settings": SettingsDialog(log.settings, log=log),
             "curves": CurvesDialog(log, now=now), "weekly": WeeklyDialog(log, now=now), "nudge": nudge}
    paths = []
    # Dialogs that size themselves (a chart needs room) keep their own size;
    # adjustSize would shrink them until the legend sat on the axis labels.
    SELF_SIZED = {"nudge", "curves", "weekly"}
    for name, w in shots.items():
        w.show()
        app.processEvents()
        if name not in SELF_SIZED:
            w.adjustSize()
        app.processEvents()
        path = OUT / f"{name}.png"
        w.grab().save(str(path))
        w.close()
        paths.append(path)
    return paths


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for p in [moods_gif(), *screenshots()]:
        print(p.relative_to(ROOT))
