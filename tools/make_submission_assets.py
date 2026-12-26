"""Render the two submission images: the Devpost cover and the A3 poster.

Run:  python tools/make_submission_assets.py
Out:  docs/figures/submission/cover.png   (1200x630)
      docs/figures/submission/poster.png  (1754x2480, A3 portrait at 150 dpi)

Every number, equation and citation is copied from docs/SUBMISSION.md and docs/SCIENCE.md.
The cover curve is computed by the model; the poster embeds the figures written by experiments.py.
The build stops if a glyph is missing from a font or if text runs out of its panel.
"""

from __future__ import annotations

import io
import re
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager, mathtext
from matplotlib.ft2font import FT2Font
from PIL import Image, ImageDraw, ImageFont

from somnowl.model import Dose, Person, simulate
from somnowl.model.simulate import next_crossing
from somnowl.model.sleep import steady_state
from somnowl.pet import theme

FIGS = ROOT / "docs" / "figures"
OUT = FIGS / "submission"
SPRITES = ROOT / "somnowl" / "pet" / "sprites"
PIXEL_TTF = theme.FONTS / "PixelifySans.ttf"

INK = theme.OWL_INK.name()
BG = theme.CHART_B["dark"]["bg"]
PANEL = theme.A_PANEL.name()
BEVEL_HI, BEVEL_LO = theme.A_BEVEL_HI.name(), theme.A_BEVEL_LO.name()
TEXT = theme.PET_TEXT.name()
MUTED = "#b4aed0"  # body/hint colour in theme.QSS_A
EYE = theme.OWL_EYE.name()
FELT = theme.FELT.name()
AMBER = theme.HIDDEN.name()


# ---- fonts and text ---------------------------------------------------------------------

def _ui_font(style: str) -> str:
    """Segoe UI like the app; matplotlib's bundled DejaVu Sans elsewhere."""
    win = Path("C:/Windows/Fonts") / {"regular": "segoeui.ttf", "bold": "seguisb.ttf", "italic": "segoeuii.ttf"}[style]
    if win.exists():
        return str(win)
    return font_manager.findfont(font_manager.FontProperties(
        family="DejaVu Sans", weight="bold" if style == "bold" else "normal",
        style="italic" if style == "italic" else "normal"))


@lru_cache(None)
def font(style: str, size: int) -> ImageFont.FreeTypeFont:
    # BASIC layout = no ligatures: Pixelify's "fi" ligature is a stray glyph
    path = str(PIXEL_TTF) if style == "pixel" else _ui_font(style)
    f = ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.BASIC)
    if style == "pixel":
        f.set_variation_by_axes([600])
    return f


@lru_cache(None)
def _glyphs(path: str) -> frozenset:
    return frozenset(FT2Font(path).get_charmap())


def put(d: ImageDraw.ImageDraw, xy, text: str, style: str, size: int, fill, anchor: str = "ls") -> float:
    """Draw one run on its baseline and return its width. Refuses to draw a missing glyph."""
    f = font(style, size)
    missing = [c for c in text if ord(c) not in _glyphs(f.path)]
    if missing:
        raise SystemExit(f"{Path(f.path).name} has no glyph for {missing!a} in {text!a}")
    d.text(xy, text, font=f, fill=fill, anchor=anchor)
    return f.getlength(text)


TAG = re.compile(r"(</?(?:b|i|sub|sup|amber|felt|hi)>)")


def _words(markup: str):
    """Split markup into words; each word is a list of (text, active tags)."""
    on, words, cur = [], [], []
    for part in TAG.split(markup):
        if TAG.fullmatch(part):
            name = part.strip("</>")
            on.remove(name) if part[1] == "/" else on.append(name)
            continue
        for i, piece in enumerate(part.split(" ")):
            if i:
                words.append(cur)
                cur = []
            if piece:
                cur.append((piece, tuple(on)))
    return [w for w in (*words, cur) if w]


def _look(tags, size, color):
    style = "bold" if "b" in tags else "italic" if "i" in tags else "regular"
    fill = AMBER if "amber" in tags else FELT if "felt" in tags else TEXT if "hi" in tags or "b" in tags else color
    small = "sub" in tags or "sup" in tags
    dy = size * 0.18 if "sub" in tags else -size * 0.34 if "sup" in tags else 0
    return style, round(size * 0.72) if small else size, fill, dy


def para(d, x, y, w, markup, size=24, color=MUTED, lead=1.36) -> float:
    """Wrapped rich text with its top at y. Returns the y below the last line."""
    space = font("regular", size).getlength(" ")
    lines, line, used = [], [], 0.0
    for word in _words(markup):
        ww = sum(font(*_look(t, size, color)[:2]).getlength(s) for s, t in word)
        if line and used + space + ww > w:
            lines.append(line)
            line, used = [], 0.0
        used += ww + (space if line else 0)
        line.append(word)
    lines.append(line)
    for line in lines:
        cx, base = x, y + size * 1.02
        for word in line:
            for s, tags in word:
                style, sz, fill, dy = _look(tags, size, color)
                cx += put(d, (cx, base + dy), s, style, sz, fill)
            cx += space
        y += size * lead
    return y


def equation(im: Image.Image, x, y, tex: str, size=27, color=TEXT, max_w=None) -> float:
    """Math set by matplotlib's mathtext (STIX, bundled). Returns the y below it."""
    buf = io.BytesIO()
    with matplotlib.rc_context({"mathtext.fontset": "stix"}):
        mathtext.math_to_image(f"${tex}$", buf, dpi=72 * 4, format="png",
                               prop=font_manager.FontProperties(size=size))
    ink = Image.open(buf).convert("L").point(lambda v: 255 - v)
    ink = ink.crop(ink.getbbox())
    ink = ink.resize((round(ink.width / 4), round(ink.height / 4)), Image.LANCZOS)
    if max_w and ink.width > max_w:
        raise SystemExit(f"equation {ink.width}px wide, room for {max_w}: {tex}")
    im.paste(Image.new("RGB", ink.size, color), (round(x), round(y)), ink)
    return y + ink.height


# ---- pixel-art parts --------------------------------------------------------------------

def owl(mood: str, k: int) -> Image.Image:
    im = Image.open(SPRITES / f"owl_{mood}_0.png").convert("RGBA")
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def halo(im: Image.Image, cx, cy, k: int, radii=(58, 80, 104), alphas=(0.42, 0.26, 0.12)) -> None:
    """The app's three hard amber bands (DESIGN_SYSTEM.md §6), drawn on the art-pixel grid."""
    w, h = im.width // k + 1, im.height // k + 1
    a = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(a)
    for r, alpha in sorted(zip(radii, alphas), reverse=True):
        r, x, y = r / 2, cx / k, cy / k
        d.ellipse((x - r, y - r, x + r, y + r), fill=round(255 * alpha))
    a = a.resize((w * k, h * k), Image.NEAREST).crop((0, 0, *im.size))
    im.paste(Image.new("RGB", im.size, AMBER), (0, 0), a)


def panel(d, box, title=None, fill=PANEL) -> None:
    """theme.paint_px_frame at 2x: ink outline with notched corners, bevels, hard drop."""
    x0, y0, x1, y1 = box
    u = 4
    d.rectangle((x0 + 8, y0 + 8, x1 + 8, y1 + 8), fill="#0c0a19")
    d.rectangle((x0 + u, y0, x1 - u, y1), fill=INK)
    d.rectangle((x0, y0 + u, x1, y1 - u), fill=INK)
    d.rectangle((x0 + u, y0 + u, x1 - u, y1 - u), fill=fill)
    d.rectangle((x0 + u, y0 + u, x1 - u, y0 + 2 * u - 1), fill=BEVEL_HI)
    d.rectangle((x0 + u, y1 - 2 * u + 1, x1 - u, y1 - u), fill=BEVEL_LO)
    if title:
        put(d, (x0 + 26, y0 + 47), title, "pixel", 36, EYE)


def figure(name: str, w: int, pad: int = 16) -> Image.Image:
    """An experiments.py figure with its blank margin trimmed, scaled to width w."""
    im = Image.open(FIGS / name).convert("RGB")
    x0, y0, x1, y1 = im.convert("L").point(lambda v: 255 - v).getbbox()
    im = im.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad)))
    return im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)


def fits(y, bottom, what) -> None:
    if y > bottom:
        raise SystemExit(f"{what} overflows its panel by {y - bottom:.0f}px")


# ---- cover ------------------------------------------------------------------------------

def cover() -> Image.Image:
    k, W, H = 4, 1200, 630  # everything pixel-art sits on one 4 px grid
    im = Image.new("RGB", (W, H), BG)
    person = Person()
    s_wake, _ = steady_state(16, 8, person.sleep)
    st = simulate(person, 7, 34, s0=s_wake, doses=[Dose(17, 100, "Club-Mate")])
    t0, t1 = 14.5, next_crossing(st, False).t
    st = [s for s in st if t0 <= s.t <= t1]

    halo(im, 944, 176, k)

    gw, gh = W // k, H // k + 1
    chart = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
    c = ImageDraw.Draw(chart)
    lo, hi, top, bottom = st[0].s, st[-1].s, 106, 150

    def gy(v):
        return round(bottom - (v - lo) / (hi - lo) * (bottom - top))

    cols = [st[min(len(st) - 1, round(i / (gw - 1) * (len(st) - 1)))] for i in range(gw)]
    for x, s in enumerate(cols):
        a, b = gy(s.s), gy(s.s_felt)
        c.line((x, b, x, gh), fill="#1d1a33")
        if s.hidden > 1e-3:
            c.line((x, a, x, b), fill=AMBER)
    for key, col in (("s_felt", FELT), ("s", TEXT)):
        pts = [(x, gy(getattr(s, key))) for x, s in enumerate(cols)]
        c.line(pts, fill=col, width=1)
        c.line([(x, y + 1) for x, y in pts], fill=col, width=1)
    big = chart.resize((W, H), Image.NEAREST)
    bird = owl("wired", k)
    im.paste(big, (0, 0), big)
    im.paste(bird, (688, 0), bird)

    d = ImageDraw.Draw(im)
    put(d, (50, 142), "Somnowl", "pixel", 136, TEXT)
    put(d, (54, 226), "Caffeine doesn't", "pixel", 56, EYE)
    put(d, (54, 286), "remove sleep pressure.", "pixel", 56, EYE)
    put(d, (54, 366), "It hides it.", "pixel", 80, AMBER)
    put(d, (300, 484), "true pressure", "pixel", 40, TEXT)
    put(d, (640, 596), "felt pressure", "pixel", 40, FELT)
    put(d, (W - 24, H - 18), "Model curve, 100 mg at 17:00", "regular", 18, MUTED, "rs")
    return im


# ---- poster -----------------------------------------------------------------------------

def poster() -> Image.Image:
    W, H, M, G = 1754, 2480, 56, 20
    R = W - M
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)

    # header
    k = 4
    halo(im, 1442, 190, k)
    bird = owl("wired", k)
    im.paste(bird, (1186, -10), bird)
    d = ImageDraw.Draw(im)
    put(d, (M - 4, 158), "Somnowl", "pixel", 150, TEXT)
    put(d, (M, 226), "Caffeine does not remove sleep pressure.", "pixel", 52, EYE)
    put(d, (M, 286), "It hides it.", "pixel", 52, AMBER)
    y = para(d, M, 310, 1120, "<b>Question.</b> Given only a self-reported log of drinks and sleep, can a published, "
             "parameterised model tell a user something true and non-obvious about their own nervous system right now?", 26)
    fits(y, 424, "question")

    # background + the inversion
    y0, y1 = 424, 692
    split = 1010
    panel(d, (M, y0, split, y1), "Background")
    x, w = M + 26, split - M - 52
    y = para(d, x, y0 + 64, w, "While you are awake, <b>adenosine</b> accumulates in the brain and signals sleep pressure, "
             "acting mainly at A<sub>1</sub> and A<sub>2A</sub> receptors. Sleep clears it again.", 25, lead=1.32)
    y = para(d, x, y + 10, w, "Caffeine is a <b>competitive antagonist</b> at those receptors. It blocks the signal; it does "
             "not clear the molecule. Pressure keeps building underneath and returns as caffeine is eliminated.", 25, lead=1.32)
    fits(y, y1 - 14, "background")

    bx = split + G
    panel(d, (bx, y0, R, y1), "One drink, two readings")
    col = (bx + 250, bx + 392, bx + 520)
    for cx, t in zip(col[:2], ("16:00", "18:00")):
        put(d, (cx, y0 + 86), t, "bold", 24, MUTED, "ms")
    for i, (name, a, b, arrow, colr) in enumerate((("True S", "0.45", "0.50", "rises", TEXT),
                                                    ("Felt S", "0.45", "0.44", "drops", FELT))):
        yy = y0 + 134 + i * 50
        put(d, (bx + 26, yy), name, "pixel", 36, colr)
        put(d, (col[0], yy), a, "bold", 44, colr, "ms")
        put(d, (col[1], yy), b, "bold", 44, colr, "ms")
        put(d, (col[2], yy), arrow, "pixel", 36, colr, "ms")
    y = para(d, bx + 26, y0 + 198, R - bx - 52, "Model output, 100 mg at 17:00. At 18:00, 39 % of receptors are blocked "
             "and <amber>0.06 is hidden</amber>.", 22)
    fits(y, y1 - 10, "inversion")

    # methods
    y0, y1 = y1 + G, y1 + G + 408
    panel(d, (M, y0, R, y1), "Methods: three model layers")
    cw = (R - M - 52 - 2 * 40) / 3
    xs = [M + 26 + i * (cw + 40) for i in range(3)]
    for i in (1, 2):
        d.rectangle((xs[i] - 22, y0 + 74, xs[i] - 20, y1 - 26), fill=BEVEL_HI)
    heads = ("1  Two-process model [1, 2]", "2  Caffeine kinetics [3]", "3  Receptor occupancy")
    eqs = (
        (r"\mathrm{awake:}\ S(t{+}\Delta t)=1-(1-S(t))\,e^{-\Delta t/\tau_r}",
         r"\mathrm{asleep:}\ S(t{+}\Delta t)=S(t)\,e^{-\Delta t/\tau_d}",
         r"C(t)=\sin(2\pi(t-\varphi)/24)",
         r"H(t)=H_0+a\,C(t),\ \ L(t)=L_0+a\,C(t)"),
        (r"c(t)=\dfrac{F\,D\,k_a}{V\,(k_a-k_e)}\left(e^{-k_e t}-e^{-k_a t}\right)",
         r"k_e=\ln 2\,/\,t_{1/2}"),
        (r"\mathrm{occupancy}=\dfrac{c}{c+K_i}",
         r"S_{\mathrm{felt}}=S\,(1-E_{\max}\cdot\mathrm{occupancy})"),
    )
    notes = (
        "τ<sub>r</sub> = 18.18 h, τ<sub>d</sub> = 4.2 h, a = 0.12 [2]. φ = 11 h puts the minimum of C near 05:00. "
        "H<sub>0</sub>, L<sub>0</sub> are solved so the user's usual schedule is a stable cycle. "
        "Sleep starts at gate H, waking at gate L.",
        "One compartment, first-order. t<sub>1/2</sub> = 5 h, adjustable (range ≈1.5–9.5 h) [4]. "
        "k<sub>a</sub> = 4.94 h<sup>−1</sup>, peak ≈45 min [5]. V = 0.6 L/kg × body mass [4, 6]. F = 1. "
        "Check: 100 mg at 60 kg peaks at ≈13 µM.",
        "K<sub>i</sub> = 20 µM: one effective value inside the human range of ≈10–45 µM [7]. "
        "<b>S itself is never changed.</b> Sleep onset uses S<sub>felt</sub> reaching H, so caffeine delays sleep "
        "while S keeps rising.",
    )
    for x, head, eq, note in zip(xs, heads, eqs, notes):
        put(d, (x, y0 + 98), head, "bold", 27, TEXT)
        y = y0 + 120
        for tex in eq:
            y = equation(im, x, y, tex, 26 if len(eq) == 4 else 30, FELT, cw) + (12 if len(eq) == 4 else 22)
        y = para(d, x, y0 + 272, cw, note, 22, lead=1.32)
        fits(y, y1 - 12, head)

    # result 1
    y0 = y1 + G
    fw = R - M - 8
    fig = figure("2_club_mate_hidden_pressure.png", fw)
    y1 = y0 + 64 + fig.height + 52
    panel(d, (M, y0, R, y1), "Result 1: felt pressure drops while true pressure keeps rising")
    im.paste(fig, (M + 4, y0 + 64))
    y = para(d, M + 26, y0 + 64 + fig.height + 8, R - M - 52, "One 500 ml Club-Mate (100 mg) at 17:00: the sleep gate "
             "is reached ≈53 min later, and the model predicts ≈23 min less sleep if waking is free.", 24)
    fits(y, y1 - 6, "result 1")

    # result 2 with calibration
    y0, y1 = y1 + G, H - 60
    split = 736
    panel(d, (M, y0, split, y1), "Result 2: where the model is wrong")
    fw = split - M - 8
    fig = figure("3_drake_2013_comparison.png", fw - 60)
    fh = fig.height
    im.paste(fig, (M + 34, y0 + 64))
    y = para(d, M + 26, y0 + 64 + fh + 8, split - M - 52, "<b>One parameter is fitted:</b> "
             "<amber>E<sub>max</sub> = 0.32</amber>, from Drake's 6 h dose [8]. The gradient was "
             "<b>not</b> fitted, and <b>the data do not show it</b>: all three times cost 1.1–1.2 h. "
             "Paraxanthine, unmodelled, plausibly carries the effect further. So the app shows a "
             "<b>range</b> over 33 re-fitted parameter sets, never one number — and against Drapeau "
             "[10] <b>the whole range still misses</b>: a lower bound, not a confidence interval.",
             21, lead=1.24)
    fits(y, y1 - 8, "result 2")

    # limitations + references
    lx = split + G
    ly = y1 - 254 - G
    panel(d, (lx, y0, R, ly), "Limitations")
    y = y0 + 62
    for item in ("Somnowl <b>measures nothing about your body</b>. It only knows what you type.",
                 "S is abstract (0–1), not an adenosine concentration.",
                 "E<sub>max</sub> rests on <b>one study, n = 12</b>, and is not identifiable apart from "
                 "K<sub>i</sub>: one calibration point fixes roughly their product.",
                 "<b>Boundary of validity:</b> at a 1.5 h half-life no E<sub>max</sub> reproduces Drake, so "
                 "late coffee is overstated for fast metabolisers, 23 vs 11 min.",
                 "One binding curve stands in for A<sub>1</sub>/A<sub>2A</sub>; competition, up-regulation "
                 "and paraxanthine are not modelled.",
                 "Half-life is not inferred; tolerance is a user-set “what if”. No light-driven "
                 "phase shifts, no sleep stages, average-adult values [9]."):
        d.rectangle((lx + 26, y + 10, lx + 32, y + 16), fill=AMBER)
        y = para(d, lx + 46, y, R - lx - 70, item, 21, lead=1.22) + 1
    fits(y, ly - 8, "limitations")

    ry = ly + G
    panel(d, (lx, ry, R, y1), None)
    put(d, (lx + 26, ry + 36), "References", "pixel", 26, EYE)
    y = ry + 46
    for i, ref in enumerate((
            "Borbély AA (1982). <i>Human Neurobiology</i> 1:195–204.",
            "Daan S, Beersma DGM, Borbély AA (1984). <i>Am J Physiol</i> 246:R161–R178.",
            "Seng KY et al. (2009). <i>J Clin Pharm Ther</i> 34(1):103–114.",
            "Institute of Medicine (2001). <i>Caffeine for the Sustainment of Mental Task Performance.</i>",
            "Sasaki S et al. (2021). <i>J Pharm Health Care Sci</i> 7.",
            "Lelo A et al. (1986). <i>Br J Clin Pharmacol</i> 22(2):177–182.",
            "Fredholm BB et al. (2011). <i>Pharmacol Rev</i> 63(1):1–34, Table 4.",
            "Drake C et al. (2013). <i>J Clin Sleep Med</i> 9(11):1195–1200.",
            "Rusterholz T, Dürr R, Achermann P (2010). <i>Sleep</i> 33(4):491–498.",
            "Drapeau C et al. (2006). <i>J Sleep Res</i> 15(2):133–141, via [8]."), 1):
        put(d, (lx + 26, y + 17), f"{i}", "bold", 17, MUTED)
        y = para(d, lx + 48, y, R - lx - 72, ref, 17, lead=1.17)
    fits(y, y1 - 8, "references")

    put(d, (M, H - 24), "Educational model, not a medical device.", "bold", 21, TEXT)
    put(d, (R, H - 24), "github.com/novasophie/somnowl", "regular", 21, MUTED, "rs")
    return im


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, make, dpi in (("cover", cover, 72), ("poster", poster, 150)):
        im = make()
        im.save(OUT / f"{name}.png", dpi=(dpi, dpi), optimize=True)
        print("wrote", OUT / f"{name}.png", im.size)


if __name__ == "__main__":
    main()
