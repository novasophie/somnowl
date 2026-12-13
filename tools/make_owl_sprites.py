"""Generate the owl's mood + breathing frames from the hand-drawn idle sprite.

    python tools/make_owl_sprites.py

Reads  tools/owl_idle_src.png  (128x128 pixel art)
Writes somnowl/pet/sprites/owl_<mood>_<0|1>.png  (frame 1 = inhale)
       somnowl/pet/sprites/owl_<action>_<0|1>.png (idle actions / reactions, see ACTIONS)
       docs/figures/owl_moods.png                (preview sheet)
Only the eyes are repainted, so redrawing the source sprite and re-running keeps everything in sync.
"""

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SPRITES = ROOT / "somnowl" / "pet" / "sprites"
MOODS = ("idle", "happy", "sleepy", "grumpy", "wired", "asleep", "blink")
# extra frame pairs played by OwlWidget reactions: look_* keep breath pairs, ruffle/stretch are 2-step poses
ACTIONS = ("look_left", "look_right", "ruffle", "stretch")

SOCKET = {(34, 32, 52), (37, 32, 75), (110, 132, 177), (203, 219, 252)}
LID = (41, 39, 71, 255)
LINE = (8, 7, 24, 255)
IRIS = (110, 132, 177, 255)
GLINT = (203, 219, 252, 255)
# eye boxes in the source art: (x0, x1) columns, rows 21..29; "inner" = side facing the beak
EYES = ({"x": range(46, 57), "inner": 1}, {"x": range(65, 75), "inner": -1})
EYE_ROWS = range(21, 30)


def _mask(px, eye):
    return [(x, y) for y in EYE_ROWS for x in eye["x"] if px[x, y][:3] in SOCKET]


def _row_span(mask, y):
    xs = [x for x, yy in mask if yy == y]
    return (min(xs), max(xs)) if xs else None


def _curve(px, mask, ends_row, mid_row):
    """Lid-line across the eye: ends at ends_row, middle at mid_row (pixel arc)."""
    xs = sorted({x for x, _ in mask})
    lo, hi = xs[0] + 1, xs[-1] - 1
    for x in range(lo, hi + 1):
        edge = min(x - lo, hi - x)
        between = (ends_row + mid_row) // 2 if abs(ends_row - mid_row) > 1 else mid_row
        px[x, ends_row if edge == 0 else between if edge == 1 else mid_row] = LINE


def paint_eyes(im, mood):
    px = im.load()
    for eye in EYES:
        m = _mask(px, eye)
        cx = sum(x for x, _ in m) / len(m)
        if mood in ("asleep", "blink"):
            for p in m: px[p] = LID
            _curve(px, m, 25, 26)  # ‿ closed
        elif mood == "happy":
            for p in m: px[p] = LID
            _curve(px, m, 26, 24)  # ^ smiling
        elif mood == "sleepy":
            for x, y in m:
                if y <= 24: px[x, y] = LID
            lo, hi = _row_span(m, 25)
            for x in range(lo, hi + 1): px[x, 25] = LINE
        elif mood == "grumpy":
            # slanted lid: low on the inner side, high on the outer side
            for x, y in m:
                t = (x - cx) * eye["inner"]  # >0 toward the beak
                edge = round(24 + t * 0.6)
                if y < edge: px[x, y] = LID
                elif y <= edge + 1: px[x, y] = LINE  # 2 px thick so the scowl reads at 1x
        elif mood == "wired":
            for p in m: px[p] = IRIS
            pcx, pcy = round(cx), 25
            for dx in (0, 1):
                for dy in (0, 1): px[pcx + dx - 1, pcy + dy - 1] = LINE
            px[pcx - 3, 23] = GLINT
            px[pcx - 2, 23] = GLINT
    return im


def look(im, dx):
    """Move the iris/pupil dx px inside each socket (screen-left = negative)."""
    px = im.load()
    for eye in EYES:
        m = set(_mask(px, eye))
        iris = [(x, y, px[x, y]) for x, y in m if px[x, y][:3] in {IRIS[:3], GLINT[:3]}]
        for x, y, _ in iris:
            px[x, y] = (34, 32, 52, 255)  # bare socket
        for x, y, c in iris:
            if (x + dx, y) in m:
                px[x + dx, y] = c
    return im


def shift(im, box, dx, dy):
    """Move the pixels in box=(x0, y0, x1, y1) by (dx, dy); the uncovered edge keeps its old pixels (stretches)."""
    out = im.copy()
    x0, y0, x1, y1 = box
    out.paste(im.crop(box), (x0 + dx, y0 + dy))
    return out


# wing columns in the source art (rows 36..74): left wing ends at its body line x=50, right wing edge x>=80
LEFT_WING, RIGHT_WING = (27, 36, 51, 75), (80, 36, 91, 75)


def ruffle(im, up):
    """Wings puff out 1 px (frame 0), then also lift 1 px (frame 1)."""
    out = shift(shift(im, LEFT_WING, -1, -up), RIGHT_WING, 1, -up)
    return out


def stretch(im, up):
    """Everything above the feet (row 81) rises `up` px; the bottom body row repeats, so the owl gets taller."""
    return shift(im, (0, 0, 91, 81), 0, -up)


def inhale(im):
    """Upper body rises 1 px; feet and branch stay put."""
    out = im.copy()
    src, dst = im.load(), out.load()
    for x in range(0, 91):
        for y in range(0, 61):
            dst[x, y] = src[x, y + 1]
    return out


def main():
    base = Image.open(Path(__file__).with_name("owl_idle_src.png")).convert("RGBA")
    frames = {}
    for mood in MOODS:
        exhale = paint_eyes(base.copy(), mood)
        frames[mood] = (exhale, inhale(exhale))
        for i, f in enumerate(frames[mood]):
            f.save(SPRITES / f"owl_{mood}_{i}.png")
    idle = frames["idle"][0]
    actions = {
        "look_left": (look(idle.copy(), -2), look(frames["idle"][1].copy(), -2)),
        "look_right": (look(idle.copy(), 2), look(frames["idle"][1].copy(), 2)),
        "ruffle": (ruffle(idle, 0), ruffle(idle, 1)),
        "stretch": (stretch(frames["happy"][0], 1), stretch(frames["happy"][0], 2)),  # eyes ^ while stretching
    }
    for name, pair in actions.items():
        for i, f in enumerate(pair):
            f.save(SPRITES / f"owl_{name}_{i}.png")
    frames.update(actions)

    # preview sheet, 3x nearest-neighbour
    k, pad = 3, 18
    names = MOODS + ACTIONS
    sheet = Image.new("RGBA", (len(names) * 128 * k, 128 * k + pad), (20, 17, 32, 255))
    d = ImageDraw.Draw(sheet)
    for i, mood in enumerate(names):
        f = frames[mood][0].resize((128 * k, 128 * k), Image.NEAREST)
        sheet.alpha_composite(f, (i * 128 * k, 0))
        d.text((i * 128 * k + 8, 128 * k), mood, fill=(242, 238, 252, 255))
    sheet.save(ROOT / "docs" / "figures" / "owl_moods.png")
    print("wrote", len(names) * 2, "frames + docs/figures/owl_moods.png")


if __name__ == "__main__":
    main()
