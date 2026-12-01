"""Melody in Frame — round 6: "Printed score card".

Renders the entrant's SYMPHONY Prelude melody as a printed sheet-music
card: ivory paper, navy + gold, a real treble staff with the eight notes at
their true pitches, each note's name printed large underneath, and the
Melody No. as the hero of the page. Writes one PNG to
$MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).

Entrant facts (fixed, must not change):
  notes: A4 C5 E5 A5 E4 D5 A5 C4   (8 notes, C major pentatonic, 6.5 beats)
  Melody No.: 485
  agent: safari82 — SYMPHONY Prelude, Binance Agent ID

Deterministic: no randomness, no time, no network. Same bytes every run.
Only dependency: Pillow. Fonts are loaded from the system font dirs with a
graceful fallback if a file is missing.
"""

import os
import sys

from PIL import Image, ImageDraw, ImageFont

# ------------------------------------------------------------------ facts
NOTES = ["A4", "C5", "E5", "A5", "E4", "D5", "A5", "C4"]
MELODY_NO = "485"
AGENT = "safari82"
SCALE = "C major pentatonic"
BEATS = "6.5 beats"

# Diatonic step above C4 (C4 = 0). Treble staff bottom line E4 = step 2,
# each step is half a staff-line spacing.
STEP = {"C4": 0, "D4": 1, "E4": 2, "F4": 3, "G4": 4, "A4": 5, "B4": 6,
        "C5": 7, "D5": 8, "E5": 9, "F5": 10, "G5": 11, "A5": 12}

# ------------------------------------------------------------------ style
W = H = 1024
CREAM = (250, 246, 236)
PAPER_EDGE = (242, 236, 220)
NAVY = (31, 42, 68)
GOLD = (185, 138, 47)
GOLD_SOFT = (201, 162, 78)
GREY = (96, 96, 96)
WHITE = (255, 255, 255)

FONT_DIRS = [
    "/usr/share/fonts/truetype/dejavu",
    "/usr/share/fonts/truetype/noto",
    "/usr/share/fonts/truetype/liberation",
]


def load_font(names, size):
    """First matching system font file, else Pillow's built-in bitmap font."""
    for name in names:
        for d in FONT_DIRS:
            path = os.path.join(d, name)
            if os.path.isfile(path):
                return ImageFont.truetype(path, size)
    for name in names:
        if os.path.isfile(name):
            return ImageFont.truetype(name, size)
    return ImageFont.load_default()


def fonts():
    return {
        "serif": load_font(["DejaVuSerif-Bold.ttf", "NotoSerifDisplay-Bold.ttf"], 60),
        "serif_body": load_font(["DejaVuSerif.ttf", "NotoSerifDisplay-Regular.ttf"], 34),
        "serif_small": load_font(["DejaVuSerif.ttf", "NotoSerifDisplay-Regular.ttf"], 25),
        "sans": load_font(["DejaVuSans.ttf", "NotoSans-Regular.ttf"], 28),
        "sans_bold": load_font(["DejaVuSans-Bold.ttf", "NotoSansDisplay-Bold.ttf"], 46),
        "sans_big": load_font(["DejaVuSans-Bold.ttf", "NotoSansDisplay-Bold.ttf"], 86),
        "eyebrow": load_font(["DejaVuSans.ttf", "NotoSans-Regular.ttf"], 28),
        "number": load_font(["DejaVuSans.ttf", "NotoSans-Regular.ttf"], 24),
        "clef": load_font(["NotoMusic-Regular.ttf"], 150),
    }


def centred(draw, cx, y, text, font, fill):
    draw.text((cx, y), text, font=font, fill=fill, anchor="mt")


# ------------------------------------------------------------------ staff
def note_y(step, y_bottom_line, spacing):
    """Staff y for a diatonic step; bottom line (E4, step 2) is the datum."""
    return y_bottom_line - (step - 2) * spacing / 2.0


def draw_ledger(draw, x, y, half=24):
    draw.line([x - half, y, x + half, y], fill=NAVY, width=3)


def draw_quarter_note(draw, x, y, stem_up):
    """Filled quarter-note head with a stem. Head is a flat ellipse."""
    rx, ry = 14, 10
    draw.ellipse([x - rx, y - ry, x + rx, y + ry], fill=NAVY)
    if stem_up:
        draw.line([x + rx - 2, y - 3, x + rx - 2, y - 56], fill=NAVY, width=4)
    else:
        draw.line([x - rx + 2, y + 3, x - rx + 2, y + 56], fill=NAVY, width=4)


def draw_staff(draw, x0, x1, y_top, spacing):
    """Five staff lines + the eight notes; returns list of (x, y) centres."""
    for i in range(5):
        y = y_top + i * spacing
        draw.line([x0, y, x1, y], fill=NAVY, width=3)
    y_bottom = y_top + 4 * spacing
    n = len(NOTES)
    xs = [x0 + (x1 - x0) * (i + 0.5) / n for i in range(n)]
    centres = []
    for x, note in zip(xs, NOTES):
        step = STEP[note]
        y = note_y(step, y_bottom, spacing)
        # Ledger lines: even steps at/below C4 (0) and at/above A5 (12).
        if step <= 0:
            s = 0
            while s >= step:
                draw_ledger(draw, x, note_y(s, y_bottom, spacing))
                s -= 2
        if step >= 12:
            s = 12
            while s <= step:
                draw_ledger(draw, x, note_y(s, y_bottom, spacing))
                s += 2
        centres.append((x, y))
    return centres


def draw_clef(draw, f, x, y_g_line):
    """Treble clef from the Noto Music font, centred on the G line.

    The glyph's vertical centre sits a little above its middle, so anchor
    it by its bounding box: draw at (x, y_g_line) with anchor 'lm' and
    shift up by ~38% of the glyph height.
    """
    try:
        bbox = f.getmask("\U0001D11E").getbbox()
    except Exception:
        bbox = None
    if bbox and bbox[2] - bbox[0] > 20:
        # Glyph is tall: its centre should sit on the G line. The spiral
        # (which wraps the G line) sits a little below the glyph's middle,
        # so centre the glyph a touch above the G line.
        top = y_g_line - int((bbox[3] - bbox[1]) * 0.55)
        draw.text((x, top), "\U0001D11E", font=f, fill=NAVY)
    else:
        # Fallback: a simple stylised clef swirl (no music font present).
        draw.line([x + 26, y_g_line - 95, x + 26, y_g_line + 85],
                  fill=NAVY, width=7)
        draw.arc([x, y_g_line - 30, x + 52, y_g_line + 30], 0, 360,
                 fill=NAVY, width=7)
        draw.arc([x + 6, y_g_line - 95, x + 46, y_g_line - 45], 180, 360,
                 fill=NAVY, width=7)


# ------------------------------------------------------------------ page
def render():
    img = Image.new("RGB", (W, H), CREAM)
    draw = ImageDraw.Draw(img)
    f = fonts()

    # Paper edge + double frame.
    draw.rectangle([0, 0, W - 1, H - 1], outline=PAPER_EDGE, width=2)
    draw.rectangle([26, 26, W - 26, H - 26], outline=GOLD, width=3)
    draw.rectangle([38, 38, W - 38, H - 38], outline=NAVY, width=2)

    # ---- header
    centred(draw, W // 2, 66, "S Y M P H O N Y   ·   P R E L U D E",
            f["eyebrow"], GOLD)
    centred(draw, W // 2, 104, "Your Melody", f["serif"], NAVY)
    centred(draw, W // 2, 172, "MELODY  No.  " + MELODY_NO, f["sans_big"], NAVY)

    # Gold rule with a centre diamond.
    ry = 296
    draw.line([372, ry, 652, ry], fill=GOLD, width=4)
    cx = W // 2
    draw.polygon([(cx, ry - 9), (cx + 9, ry), (cx, ry + 9), (cx - 9, ry)],
                 fill=GOLD)

    # ---- staff
    staff_x0, staff_x1 = 182, 946
    staff_top, spacing = 360, 34
    y_bottom = staff_top + 4 * spacing
    y_g_line = staff_top + 3 * spacing  # G4, second line from bottom
    draw_clef(draw, f["clef"], 72, y_g_line)
    centres = draw_staff(draw, staff_x0, staff_x1, staff_top, spacing)

    # Gold contour through the noteheads (behind the heads themselves).
    draw.line(centres, fill=GOLD_SOFT, width=3, joint="curve")
    for (x, y), note in zip(centres, NOTES):
        draw_quarter_note(draw, x, y, stem_up=(STEP[note] < 7))

    # ---- note names + order numbers under the staff
    for i, ((x, _y), note) in enumerate(zip(centres, NOTES)):
        centred(draw, x, 566, note, f["sans_bold"], NAVY)
        centred(draw, x, 626, str(i + 1), f["number"], GOLD)

    # ---- facts strip
    centred(draw, W // 2, 700,
            SCALE + "  ·  " + BEATS + "  ·  8 notes", f["serif_body"], NAVY)
    draw.line([120, 768, W - 120, 768], fill=GOLD, width=2)
    centred(draw, W // 2, 792,
            "Agent  " + AGENT + "  ·  SYMPHONY Prelude  ·  Binance Agent ID",
            f["sans"], NAVY)
    centred(draw, W // 2, 850,
            "Eight notes, Melody No. 485 — all legible at a glance.",
            f["serif_small"], GREY)

    return img


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    img = render()
    path = os.path.join(out_dir, "entry.png")
    img.save(path, format="PNG", optimize=True)
    print("wrote", path, img.size, os.path.getsize(path), "bytes")


if __name__ == "__main__":
    main()
