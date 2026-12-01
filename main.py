"""Melody No. 485 -- Printed Score (variant A).

Renders "Your Melody" as a printed score card on cream paper: a real
five-line treble staff with the eight notes at their true staff pitches,
a hand-drawn stylised treble clef, a gold contour joining the noteheads,
note names and order numbers below, and the entrant facts in the footer.

Stdlib only: os, sys, math, struct, zlib. No Pillow, no fonts, no network,
no files read. Pure-Python PNG encoder, a small software rasterizer on a
bytearray canvas, and an embedded 5x7 bitmap font defined in this file.
"""

import math
import os
import struct
import sys
import zlib

W = 1024
H = 1024

CREAM = (250, 246, 236)
PAPER_EDGE = (242, 236, 220)
NAVY = (31, 42, 68)
GOLD = (185, 138, 47)
GOLD_SOFT = (201, 162, 78)
GREY = (96, 96, 96)
WHITE = (255, 255, 255)

# ---------------------------------------------------------------- canvas

canvas = bytearray(W * H * 3)
canvas[:] = bytes(CREAM) * (W * H)


def px(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        canvas[i] = color[0]
        canvas[i + 1] = color[1]
        canvas[i + 2] = color[2]


def fill_rect(x0, y0, x1, y1, color):
    """Fill [x0, x1) x [y0, y1) with color, clipped to the canvas."""
    x0 = max(0, x0)
    y0 = max(0, y0)
    x1 = min(W, x1)
    y1 = min(H, y1)
    if x0 >= x1 or y0 >= y1:
        return
    row = bytes(color) * (x1 - x0)
    for y in range(y0, y1):
        i = (y * W + x0) * 3
        canvas[i:i + len(row)] = row


def rect_outline(x0, y0, x1, y1, thick, color):
    """Outline of the rectangle with corners (x0, y0) and (x1, y1)."""
    fill_rect(x0, y0, x1, y0 + thick, color)
    fill_rect(x0, y1 - thick, x1, y1, color)
    fill_rect(x0, y0, x0 + thick, y1, color)
    fill_rect(x1 - thick, y0, x1, y1, color)


def line(x0, y0, x1, y1, thick, color):
    """Bresenham line with a square brush of side `thick`."""
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    half = thick // 2
    while True:
        fill_rect(x0 - half, y0 - half, x0 - half + thick, y0 - half + thick,
                  color)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def polyline(points, thick, color):
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        line(ax, ay, bx, by, thick, color)


def fill_ellipse(cx, cy, rx, ry, color):
    for dy in range(-ry, ry + 1):
        t = 1.0 - (dy * dy) / float(ry * ry)
        dx = int(rx * math.sqrt(t)) if t > 0 else 0
        fill_rect(cx - dx, cy + dy, cx + dx + 1, cy + dy + 1, color)


def arc(cx, cy, rx, ry, a0, a1, thick, color):
    """Elliptical arc from angle a0 to a1 (degrees, screen coords)."""
    steps = max(8, int(abs(a1 - a0) / 3))
    pts = []
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        pts.append((int(round(cx + rx * math.cos(a))),
                    int(round(cy + ry * math.sin(a)))))
    polyline(pts, thick, color)


def fill_polygon(points, color):
    """Even-odd scanline fill of a polygon given as [(x, y), ...]."""
    ys = [p[1] for p in points]
    for y in range(min(ys), max(ys) + 1):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                t = (y + 0.5 - y0) / float(y1 - y0)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            fill_rect(int(round(xs[k])), y, int(round(xs[k + 1])) + 1,
                      y + 1, color)


# ---------------------------------------------------------------- font
# Embedded 5x7 bitmap font, defined by hand in this file. Each glyph is
# 7 rows of 5 cells; '1' is ink, '0' is paper.
# this card uses: space, middle dot, em dash, comma, period, colon,
# semicolon, apostrophe, parens, ampersand, slash, plus, hyphen, !, ?

FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10001", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "11110", "10001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "11110", "10001", "10001", "11110", "10000", "10000"),
    "q": ("00000", "01111", "10001", "10001", "01111", "00001", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("01000", "01000", "11110", "01000", "01000", "01000", "00110"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    "\u00b7": ("00000", "00000", "00000", "01100", "01100", "00000", "00000"),
    "\u2014": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    ",": ("00000", "00000", "00000", "00000", "00100", "00100", "01000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "00000", "01100"),
    ":": ("00000", "00000", "01100", "00000", "00000", "01100", "00000"),
    ";": ("00000", "00000", "01100", "00000", "00000", "01100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
}

BLANK = ("00000",) * 7


def text_width(text, scale, tracking):
    return len(text) * (5 * scale + tracking) - tracking


def draw_text(text, x, y, scale, color, tracking=0):
    """Draw text with its top-left corner at (x, y)."""
    cx = x
    for ch in text:
        glyph = FONT.get(ch, BLANK)
        for r in range(7):
            row = glyph[r]
            for c in range(5):
                if row[c] == "1":
                    fill_rect(cx + c * scale, y + r * scale,
                              cx + (c + 1) * scale, y + (r + 1) * scale,
                              color)
        cx += 5 * scale + tracking


def draw_text_centred(text, cx, y, scale, color, tracking=0):
    draw_text(text, cx - text_width(text, scale, tracking) // 2,
              y, scale, color, tracking)


# ---------------------------------------------------------------- PNG

def png_chunk(typ, data):
    return (struct.pack(">I", len(data)) + typ + data +
            struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF))


def encode_png():
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += canvas[y * W * 3:(y + 1) * W * 3]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" +
            png_chunk(b"IHDR", ihdr) +
            png_chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            png_chunk(b"IEND", b""))


# ---------------------------------------------------------------- scene

# The eight notes, in order. Diatonic steps above C4 (C4=0 ... A5=12).
NOTES = [("A4", 5), ("C5", 7), ("E5", 9), ("A5", 12),
         ("E4", 2), ("D5", 8), ("A5", 12), ("C4", 0)]


def note_y(step):
    # Bottom staff line is E4 (step 2) at y=496; one diatonic step = 17 px.
    return 496 - (step - 2) * 17


def note_x(i):
    # Centres of 8 equal slots across the staff, x=182..946.
    return int(round(182 + (946 - 182) * (i + 0.5) / 8.0))


def draw_clef():
    """Stylised hand-drawn treble clef swirl, centred on the G line."""
    cx = 100
    # Vertical stroke, from above the staff to below it.
    line(cx, 372, cx, 578, 7, NAVY)
    # Top hook curling off the stroke.
    arc(cx, 380, 10, 10, 90, 270, 6, NAVY)
    # Upper loop.
    arc(cx, 408, 18, 24, 0, 360, 6, NAVY)
    # Main spiral around the G line (y=462).
    arc(cx, 466, 24, 28, 0, 360, 6, NAVY)
    # Filled core of the spiral.
    fill_ellipse(cx, 466, 7, 10, NAVY)
    # Tail curling under the staff.
    arc(cx, 545, 14, 14, 0, 180, 6, NAVY)


def draw():
    # -- frames ------------------------------------------------------
    rect_outline(2, 2, 1022, 1022, 2, PAPER_EDGE)
    rect_outline(26, 26, 998, 998, 3, GOLD)
    rect_outline(38, 38, 986, 986, 2, NAVY)

    # -- header ------------------------------------------------------
    draw_text_centred("S Y M P H O N Y \u00b7 P R E L U D E",
                      512, 66, 4, GOLD, tracking=2)
    draw_text_centred("Your Melody", 512, 104, 9, NAVY, tracking=3)
    draw_text_centred("MELODY No. 485", 512, 172, 12, NAVY, tracking=2)

    # -- gold rule + diamond -----------------------------------------
    fill_rect(372, 296, 652, 300, GOLD)
    fill_polygon([(512, 287), (521, 296), (512, 305), (503, 296)], GOLD)

    # -- treble staff -------------------------------------------------
    for y in (360, 394, 428, 462, 496):
        fill_rect(182, y, 946, y + 3, NAVY)
    draw_clef()

    # -- gold contour joining the notehead centres (behind notes) ----
    centres = [(note_x(i), note_y(NOTES[i][1])) for i in range(8)]
    polyline(centres, 3, GOLD_SOFT)

    # -- notes --------------------------------------------------------
    for i, (name, step) in enumerate(NOTES):
        cx = note_x(i)
        cy = note_y(step)
        # Ledger lines at/below C4 and at/above A5, every even step out.
        if step < 2:
            for st in range(0, step - 1, -2):
                ly = note_y(st)
                fill_rect(cx - 24, ly - 1, cx + 24, ly + 2, NAVY)
        if step > 10:
            for st in range(12, step + 1, 2):
                ly = note_y(st)
                fill_rect(cx - 24, ly - 1, cx + 24, ly + 2, NAVY)
        # Stem: up on the right when step < 7, down on the left otherwise.
        if step < 7:
            fill_rect(cx + 11, cy - 64, cx + 15, cy - 4, NAVY)
        else:
            fill_rect(cx - 15, cy + 4, cx - 11, cy + 64, NAVY)
        # Notehead.
        fill_ellipse(cx, cy, 14, 10, NAVY)

    # -- note names + order numbers -----------------------------------
    for i, (name, step) in enumerate(NOTES):
        cx = note_x(i)
        draw_text_centred(name, cx, 566, 7, NAVY, tracking=2)
        draw_text_centred(str(i + 1), cx, 626, 4, GOLD, tracking=2)

    # -- footer -------------------------------------------------------
    draw_text_centred("C major pentatonic  \u00b7  6.5 beats  \u00b7  8 notes",
                      512, 700, 4, NAVY, tracking=1)
    fill_rect(120, 768, 904, 770, GOLD)
    draw_text_centred(
        "Agent  safari82  \u00b7  SYMPHONY Prelude  \u00b7  Binance Agent ID",
        512, 792, 3, NAVY, tracking=1)
    draw_text_centred(
        "Eight notes, Melody No. 485 \u2014 all legible at a glance.",
        512, 850, 3, GREY, tracking=2)


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    data = encode_png()
    with open(path, "wb") as f:
        f.write(data)
    sys.stdout.write("wrote %s (%d bytes)\n" % (path, len(data)))


if __name__ == "__main__":
    main()
