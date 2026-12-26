"""Demo video: the owl through a day, every window, the science, where to download.

    python tools/make_demo_video.py      -> docs/figures/demo/somnowl_demo.mp4

Renders the real widgets offscreen (at 2x pixel density, so text stays sharp at 1080p) with made-up
logs, then pipes the frames to ffmpeg. Never touches your own log.

The English voiceover is spoken by a local, offline Kokoro TTS and muxed in by the same command.
Needs ffmpeg on PATH, and Kokoro's say.cmd in ../../../tools/tts-kokoro (or point the SOMNOWL_TTS
environment variable at it). Without say.cmd it prints a warning and writes a silent video.

To change a line, edit it in VO and run again: only lines that changed are spoken again
(docs/figures/demo/vo/NN.wav, one per scene). To force one, delete its WAV.
"""

from __future__ import annotations

import io
import json
import math
import os
import subprocess
import sys
import tempfile
import wave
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

SAY = Path(os.environ.get("SOMNOWL_TTS") or os.path.abspath(ROOT / "../../../tools/tts-kokoro/say.cmd"))
VO_DIR = OUT.parent / "vo"
VOICE, SPEED, RATE = "af_heart", "0.95", 24000
BREATH = 0.8  # silence after each line, seconds
SAY_AS = {"Somnowl": "Somnoul"}  # respelled for the TTS, which otherwise says "som-nole"

# One spoken line per scene, by scene name (None = silence). Numbers and claims: docs/SCIENCE.md, README.md.
VO: dict[str, str | None] = {
    "title": "Meet Somnowl, a desktop owl that knows when caffeine is hiding how tired you really are.",
    "07:30": "Overnight, sleep cleared most of yesterday's pressure. From here, every waking hour adds some back.",
    "15:30": "This is Process S, homeostatic sleep pressure. It's linked to adenosine, a molecule that builds up "
             "in the brain while you're awake.",
    "17:30": "You feel less tired now than before the drink, yet your real sleep pressure is still climbing underneath.",
    "22:00": "In the model, roughly half that caffeine is still in the body five hours later, masking part of "
             "your pressure.",
    "00:30": "The drink delayed tonight's sleep gate by almost an hour. Now even that later time has passed.",
    "02:30": "Pressure falls much faster in sleep than it builds while awake, so eight hours can balance a "
             "sixteen hour day.",
    "menu": "The model only knows what you tell it, so logging has to be quick. Pick a drink, and you're done.",
    "undo": "A wrong entry would skew the curves that follow, so taking it back is just as quick.",
    "curves": "Here you can see why you feel the way you do: true pressure, felt pressure, and the gap caffeine "
              "opens between them.",
    "week": "Single nights are noisy. The whole week puts your caffeine right next to your sleep.",
    "nudge": "It's annoying on purpose, but never a trap. Fifteen more minutes unlocks after ten seconds.",
    "settings": "Caffeine half-life ranges from about one and a half to nine and a half hours between people, "
                "so you can adjust it.",
    "tour 1": "There are six moods, each driven by your log and the model, so one glance is enough.",
    "tour 2": "Blue is the tiredness you feel. Amber is the tiredness caffeine is covering up.",
    "tour 3": "Everything is explained in plain words, so you don't need a neuroscience background to start.",
    "tour 4": "Even the tray icon turns amber while caffeine is masking tiredness, so you can tell with the owl hidden.",
    "hiding": "Hide it during a game or a presentation, and the model keeps running quietly in the background.",
    "drake": "We fitted our one free parameter, E-max, to the six hour result. More loss closer to bedtime is the "
             "model's own prediction.",
    "hidden": "Caffeine is blocking adenosine receptors, not clearing pressure. The shaded gap is what you don't "
              "feel, until the caffeine is eliminated.",
    "outro": "Only sleep clears the pressure. Somnowl makes sure you can still see it.",
}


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


def scenes(app: QApplication) -> list[tuple[list[Image.Image], float, str]]:
    """[(frames that alternate like breathing, minimum seconds, name of the spoken line in VO)]"""
    from somnowl.pet import theme
    from somnowl.pet.app import NudgeOverlay, PetWindow
    from somnowl.pet.curves import CurvesDialog
    from somnowl.pet.settings import SettingsDialog
    from somnowl.pet.tour import Tour
    from somnowl.pet.weekly import WeeklyDialog

    theme.apply(app)
    Log.save = lambda self, path=None: None  # demo only: never write a log.json
    out = []

    def add(frames, secs, name):
        out.append((frames if isinstance(frames, list) else [frames], secs, name))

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
              "Built for NeuroQuest 2026.", s) for s in strips], 5, "title")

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
        add([card(title, cap, f) for f in owl_frames(r)], 4.5, title[:5])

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
              "and open every window from here.", o, menu_im) for o in owl_im], 6, "menu")

    # 4. logged toast
    pet.toast.show_logged("Club-Mate", 100, t, QRect(0, 0, 10, 10))
    app.processEvents()
    toast = snap(pet.toast, transparent=True)
    pet.toast.hide()
    add(card("Every action can be undone", "A drink logged by mistake? Click Undo, or press Ctrl+Z.", toast), 4, "undo")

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
             "with a plain-English summary anyone can read.", grab(CurvesDialog(clog), app, fit=False)), 7, "curves")
    add(card("This week", "How long you slept each night and how much caffeine you had.",
             grab(WeeklyDialog(log, now=t), app)), 5, "week")
    nudge = NudgeOverlay(pet.reading, lambda: None, lambda: None)
    nudge.resize(960, 540)
    nudge.show()
    app.processEvents()
    add(card("Bedtime nudge", "When it is late and your sleep gate is open, the owl gently suggests bed.\n"
             "Snooze it or say you are going to sleep.", snap(nudge)), 5, "nudge")
    nudge.close()
    add(card("Settings", "Your usual schedule, caffeine sensitivity, owl size, nudges and start with Windows.",
             grab(SettingsDialog(log.settings, log=log), app)), 5, "settings")

    # 6. the tour
    tour = Tour()
    tour.show()
    app.processEvents()
    for i in range(tour.n):
        tour._show(i)
        app.processEvents()
        add(card("Basics tour", "Runs once on first start and any time from the menu:\n"
                 "what every mood and symbol means, with examples.", snap(tour)), 4, f"tour {i + 1}")
    tour.close()

    # 7. hiding
    pet.toast.show_hint("Owl hidden", "Click the owl icon in the taskbar tray, by the clock "
                        "(under ^ if you can't see it), to bring it back.", QRect(0, 0, 10, 10))
    app.processEvents()
    add(card("Out of the way when you need it", "Drag it anywhere, lock its position, or hide it to the tray.",
             snap(pet.toast, transparent=True)), 4, "hiding")
    pet.toast.hide()

    # 8. the science
    fig = Image.open(ROOT / "docs" / "figures" / "3_drake_2013_comparison.png").convert("RGBA")
    add(card("Real neuroscience inside", "Borbely two-process model + caffeine pharmacokinetics + adenosine\n"
             "receptor occupancy, calibrated to Drake et al. 2013 (400 mg caffeine at 0, 3 and 6 h before bed).",
             fig), 7, "drake")
    fig2 = Image.open(ROOT / "docs" / "figures" / "2_club_mate_hidden_pressure.png").convert("RGBA")
    add(card("Hidden sleep pressure", "Caffeine does not remove tiredness, it hides it.\n"
             "When it wears off, the pressure that built up underneath comes back.", fig2), 7, "hidden")

    # 9. outro
    add([card("Somnowl", "Download: github.com/novasophie/somnowl/releases\n\n"
              "Everything stays on your computer. Educational, not medical advice.", s) for s in strips], 5, "outro")
    return out


def speak(names: list[str]) -> list[bytes]:
    """The 16-bit samples of every scene's line (b"" = silent). Speaks only new or changed lines."""
    VO_DIR.mkdir(parents=True, exist_ok=True)
    index = VO_DIR / "lines.json"  # what each WAV says, so unchanged lines are kept
    spoken = json.loads(index.read_text(encoding="utf-8")) if index.exists() else {}
    out = []
    for i, name in enumerate(names, 1):
        line, wav = VO[name], VO_DIR / f"{i:02d}.wav"
        if not line:
            out.append(b"")
            continue
        for word, sound in SAY_AS.items():
            line = line.replace(word, sound)
        want = {"voice": VOICE, "speed": SPEED, "text": line}
        if spoken.get(wav.name) != want or not wav.exists():
            subprocess.run([str(SAY), line, str(wav), VOICE, SPEED], check=True, stdout=subprocess.DEVNULL)
            spoken[wav.name] = want
            index.write_text(json.dumps(spoken, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        with wave.open(str(wav)) as w:
            assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (RATE, 1, 2), wav
            out.append(w.readframes(w.getnframes()))
    return out


def render(sc, lengths: list[int], path: Path) -> None:
    """The silent video: every scene for its number of frames, crossfading into the next."""
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow",
                           "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(path)],
                          stdin=subprocess.PIPE)
    breath = int(0.8 * FPS)
    frames = [[f.convert("RGB") for f in fs] for fs, _, _ in sc]
    fade = int(FADE * FPS)
    for k, n in enumerate(lengths):
        for i in range(n):
            im = frames[k][(i // breath) % len(frames[k])]
            if k + 1 < len(sc) and i >= n - fade:  # crossfade into the next scene
                im = Image.blend(im, frames[k + 1][0], (i - (n - fade) + 1) / (fade + 1))
            ff.stdin.write(im.tobytes())
    ff.stdin.close()
    assert ff.wait() == 0, "ffmpeg failed"


def main():
    app = QApplication.instance() or QApplication([])
    sc = scenes(app)
    names = [name for _, _, name in sc]
    assert names == list(VO), "VO needs exactly one entry per scene, in order"
    OUT.parent.mkdir(parents=True, exist_ok=True)

    voiced = SAY.exists()
    if not voiced:
        print(f"WARNING: no Kokoro TTS at {SAY}: writing a silent video")
    speech = speak(names) if voiced else [b""] * len(sc)
    spoken = [len(pcm) / 2 / RATE for pcm in speech]
    # whole frames, so sound and picture can't drift apart: one frame is exactly 800 samples
    lengths = [math.ceil(max(secs, said + BREATH if said else 0) * FPS) for (_, secs, _), said in zip(sc, spoken)]

    print(" #  scene      starts  scene   line")
    start = 0
    for i, (name, n, said) in enumerate(zip(names, lengths, spoken), 1):
        assert said <= n / FPS, f"line {name!r} is longer than its scene"
        print(f"{i:2}  {name:9} {start / FPS:6.1f}s {n / FPS:5.1f}s {said:5.1f}s  {VO[name] if said else '-'}")
        start += n

    with tempfile.TemporaryDirectory() as tmp:
        silent, track = Path(tmp) / "silent.mp4", Path(tmp) / "voice.wav"
        render(sc, lengths, silent if voiced else OUT)
        if voiced:
            with wave.open(str(track), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(RATE)
                for pcm, n in zip(speech, lengths):
                    w.writeframes(pcm.ljust(n * RATE // FPS * 2, b"\0"))
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(silent), "-i", str(track),
                            "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                            "-shortest", "-movflags", "+faststart", str(OUT)], check=True)
    print(OUT.relative_to(ROOT), f"{sum(lengths) / FPS:.1f} s", "with voiceover" if voiced else "silent")


if __name__ == "__main__":
    main()
