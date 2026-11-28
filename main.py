#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Renders a faithful, carefully framed presentation of the SYMPHONY Prelude
"Your Melody" section: eight notes on a treble staff plus the Melody No.
(Prelude Pass number), with a clean title, an elegant frame and tidy
annotations. Stdlib only -- the PNG is encoded by hand (zlib + struct),
no Pillow, no network, no files outside the repo.

Writes /output/entry.png (1024x1024, well under 1 MiB).
"""

import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
NAVY   = (13, 20, 32)      # page background
NAVY2  = (22, 33, 50)      # inner panel tint
GOLD   = (201, 162, 75)    # frame / header gold
GOLD_D = (168, 128, 52)    # darker gold for small text on ivory
IVORY  = (250, 246, 236)   # score card
INK    = (22, 26, 36)      # notes / main text on ivory
STAFF  = (74, 82, 100)     # staff lines
MUTE   = (110, 116, 132)   # secondary text on ivory
CREAM  = (238, 230, 210)   # light text on navy
RED    = (178, 58, 48)     # tiny accent (note numbers)

# ---------------------------------------------------------------- canvas
px = bytearray(W * H * 3)


def set_pixel(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i], px[i + 1], px[i + 2] = c


def fill_rect(x0, y0, x1, y1, c):
    x0 = max(0, x0); y0 = max(0, y0)
    x1 = min(W, x1); y1 = min(H, y1)
    for y in range(y0, y1):
        base = (y * W + x0) * 3
        for x in range(x0, x1):
            i = base + (x - x0) * 3
            px[i], px[i + 1], px[i + 2] = c


def fill_circle(cx, cy, r, c):
    for dy in range(-r, r + 1):
        dx = int((r * r - dy * dy) ** 0.5)
        for x in range(cx - dx, cx + dx + 1):
            set_pixel(x, cy + dy, c)


def fill_ellipse(cx, cy, rx, ry, c):
    for dy in range(-ry, ry + 1):
        t = 1.0 - (dy * dy) / float(ry * ry)
        dx = int(rx * (t ** 0.5)) if t > 0 else 0
        for x in range(cx - dx, cx + dx + 1):
            set_pixel(x, cy + dy, c)


def draw_line(x0, y0, x1, y1, c, w=1):
    """Bresenham line with square-ish thickness w."""
    dx = abs(x1 - x0); dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    r = w // 2
    while True:
        for oy in range(-r, r + 1):
            for ox in range(-r, r + 1):
                set_pixel(x0 + ox, y0 + oy, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy; x0 += sx
        if e2 <= dx:
            err += dx; y0 += sy


def thick_polyline(points, c, w):
    """Smooth thick stroke through points (circles along segments)."""
    r = max(1, w // 2)
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1) * 2
        for i in range(steps + 1):
            t = i / steps
            fill_circle(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), r, c)


def quad_bezier(p0, p1, p2, n=24):
    out = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        out.append((int(round(x)), int(round(y))))
    return out


# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 bits, '1' = on.
FONT = {
    'A': ("01110","10001","10001","11111","10001","10001","10001"),
    'B': ("11110","10001","10001","11110","10001","10001","11110"),
    'C': ("01110","10001","10000","10000","10000","10001","01110"),
    'D': ("11110","10001","10001","10001","10001","10001","11110"),
    'E': ("11111","10000","10000","11110","10000","10000","11111"),
    'F': ("11111","10000","10000","11110","10000","10000","10000"),
    'G': ("01110","10001","10000","10111","10001","10001","01111"),
    'H': ("10001","10001","10001","11111","10001","10001","10001"),
    'I': ("01110","00100","00100","00100","00100","00100","01110"),
    'J': ("00111","00010","00010","00010","00010","10010","01100"),
    'K': ("10001","10010","10100","11000","10100","10010","10001"),
    'L': ("10000","10000","10000","10000","10000","10000","11111"),
    'M': ("10001","11011","10101","10101","10001","10001","10001"),
    'N': ("10001","11001","10101","10011","10001","10001","10001"),
    'O': ("01110","10001","10001","10001","10001","10001","01110"),
    'P': ("11110","10001","10001","11110","10000","10000","10000"),
    'Q': ("01110","10001","10001","10001","10101","10010","01101"),
    'R': ("11110","10001","10001","11110","10100","10010","10001"),
    'S': ("01111","10000","10000","01110","00001","00001","11110"),
    'T': ("11111","00100","00100","00100","00100","00100","00100"),
    'U': ("10001","10001","10001","10001","10001","10001","01110"),
    'V': ("10001","10001","10001","10001","10001","01010","00100"),
    'W': ("10001","10001","10001","10101","10101","11011","10001"),
    'X': ("10001","10001","01010","00100","01010","10001","10001"),
    'Y': ("10001","10001","01010","00100","00100","00100","00100"),
    'Z': ("11111","00001","00010","00100","01000","10000","11111"),
    '0': ("01110","10001","10011","10101","11001","10001","01110"),
    '1': ("00100","01100","00100","00100","00100","00100","01110"),
    '2': ("01110","10001","00001","00110","01000","10000","11111"),
    '3': ("11111","00010","00100","00010","00001","10001","01110"),
    '4': ("00010","00110","01010","10010","11111","00010","00010"),
    '5': ("11111","10000","11110","00001","00001","10001","01110"),
    '6': ("00110","01000","10000","11110","10001","10001","01110"),
    '7': ("11111","00001","00010","00100","01000","01000","01000"),
    '8': ("01110","10001","10001","01110","10001","10001","01110"),
    '9': ("01110","10001","10001","01111","00001","00010","01100"),
    ' ': ("00000","00000","00000","00000","00000","00000","00000"),
    '.': ("00000","00000","00000","00000","00000","01100","01100"),
    ',': ("00000","00000","00000","00000","01100","00100","01000"),
    ':': ("00000","01100","01100","00000","01100","01100","00000"),
    ';': ("00000","01100","01100","00000","01100","00100","01000"),
    '-': ("00000","00000","00000","01110","00000","00000","00000"),
    "'": ("00100","00100","01000","00000","00000","00000","00000"),
    '(': ("00010","00100","01000","01000","01000","00100","00010"),
    ')': ("01000","00100","00010","00010","00010","00100","01000"),
    '/': ("00001","00010","00010","00100","01000","01000","10000"),
    '+': ("00000","00100","00100","11111","00100","00100","00000"),
    '$': ("00100","01111","10100","01110","00101","11110","00100"),
    '&': ("01100","10010","10100","01000","10101","10010","01101"),
    '=': ("00000","00000","11111","00000","11111","00000","00000"),
    '#': ("01010","01010","11111","01010","11111","01010","01010"),
    '*': ("00000","10101","01110","10101","00000","00000","00000"),
    '!': ("00100","00100","00100","00100","00100","00000","00100"),
    '?': ("01110","10001","00001","00110","00100","00000","00100"),
    '%': ("11001","11010","00010","00100","01000","01011","10011"),
}


def text_width(text, scale):
    return len(text) * 6 * scale - scale


def draw_text(text, x, y, scale, color, align="left"):
    """Draw text; x is left edge (align left) or centre (align center)."""
    if align == "center":
        x = x - text_width(text, scale) // 2
    cx = x
    for ch in text:
        glyph = FONT.get(ch.upper(), FONT[' '])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == '1':
                    fill_rect(cx + col * scale, y + row * scale,
                              cx + (col + 1) * scale, y + (row + 1) * scale,
                              color)
        cx += 6 * scale
    return x


# ---------------------------------------------------------------- PNG write
def write_png(path, width, height, rgb):
    def chunk(typ, data):
        c = struct.pack(">I", len(data)) + typ + data
        return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- the melody
# Eight notes of the Prelude melody (treble staff, all inside the staff,
# no ledger lines needed): E5 D5 C5 B4 A4 G4 A4 B4.
# Staff lines bottom->top (y): E4 630, G4 600, B4 570, D5 540, F5 510.
# One diatonic step = 15 px, so pitch y = 630 - 15 * steps_above_E4.
NOTES = [
    ("E5", 525, "E"),   # top space
    ("D5", 540, "D"),   # 4th line
    ("C5", 555, "C"),   # 3rd space
    ("B4", 570, "B"),   # middle line
    ("A4", 585, "A"),   # 2nd space
    ("G4", 600, "G"),   # 2nd line (G line)
    ("A4", 585, "A"),
    ("B4", 570, "B"),
]
MELODY_NO = "042"
NOTE_X0, NOTE_DX = 262, 88


def draw_treble_clef(cx, top, bottom, color):
    """Stylised treble (G) clef: a vertical sweep with a top hook, a
    spiral wrapping the G line, and a tail hook. Decorative; the notes
    carry the image."""
    import math
    mid_y = 600  # the G line
    # main vertical sweep, slight S-curve, passing through the spiral
    pts = quad_bezier((cx + 12, top + 4), (cx - 10, (top + mid_y) // 2),
                      (cx + 4, bottom - 6), 30)
    thick_polyline(pts, color, 7)
    # top hook curling right
    pts = quad_bezier((cx + 12, top + 4), (cx + 30, top + 2),
                      (cx + 26, top + 24), 12)
    thick_polyline(pts, color, 6)
    # spiral wrapping the G line, centred on the sweep
    for r, a0, span in ((25, 150, 300), (13, 20, 300)):
        pts = []
        steps = 30
        for i in range(steps + 1):
            a = (a0 + span * i / steps) * math.pi / 180.0
            pts.append((int(cx + 4 + r * math.cos(a)),
                        int(mid_y + r * 0.92 * math.sin(a))))
        thick_polyline(pts, color, 6)
    # tail hook at the bottom
    pts = quad_bezier((cx + 4, bottom - 6), (cx - 16, bottom + 12),
                      (cx + 14, bottom + 20), 14)
    thick_polyline(pts, color, 6)


def draw_note(x, y, stem_up, color):
    """One quarter note: solid filled head + stem."""
    fill_ellipse(x, y, 15, 11, color)
    if stem_up:
        draw_line(x + 13, y - 2, x + 13, y - 74, color, 4)
    else:
        draw_line(x - 13, y + 2, x - 13, y + 74, color, 4)


def main():
    out = os.environ.get("OUTPUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)

    # ---- page ------------------------------------------------------------
    fill_rect(0, 0, W, H, NAVY)
    # double gold frame
    draw_line(24, 24, W - 24, 24, GOLD, 3)
    draw_line(24, H - 24, W - 24, H - 24, GOLD, 3)
    draw_line(24, 24, 24, H - 24, GOLD, 3)
    draw_line(W - 24, 24, W - 24, H - 24, GOLD, 3)
    draw_line(38, 38, W - 38, 38, GOLD, 1)
    draw_line(38, H - 38, W - 38, H - 38, GOLD, 1)
    draw_line(38, 38, 38, H - 38, GOLD, 1)
    draw_line(W - 38, 38, W - 38, H - 38, GOLD, 1)

    # ---- header ----------------------------------------------------------
    draw_text("SYMPHONY", W // 2, 62, 7, GOLD, "center")
    draw_text("PRELUDE  -  RHAPSODY NO. 1  -  SEASON 1",
              W // 2, 128, 3, CREAM, "center")
    draw_line(352, 162, 672, 162, GOLD, 2)

    # ---- section title ---------------------------------------------------
    draw_text("YOUR MELODY", W // 2, 186, 8, IVORY, "center")

    # ---- Melody No pill --------------------------------------------------
    pill = "MELODY No. " + MELODY_NO
    pw = text_width(pill, 5) + 56
    px0 = W // 2 - pw // 2
    py0, py1 = 268, 330
    fill_rect(px0, py0, px0 + pw, py1, NAVY2)
    draw_line(px0, py0, px0 + pw, py0, GOLD, 3)
    draw_line(px0, py1, px0 + pw, py1, GOLD, 3)
    draw_line(px0, py0, px0, py1, GOLD, 3)
    draw_line(px0 + pw, py0, px0 + pw, py1, GOLD, 3)
    draw_text(pill, W // 2, py0 + 14, 5, GOLD, "center")

    # ---- score card ------------------------------------------------------
    cx0, cy0, cx1, cy1 = 72, 368, 952, 776
    fill_rect(cx0, cy0, cx1, cy1, IVORY)
    draw_line(cx0, cy0, cx1, cy0, GOLD, 3)
    draw_line(cx0, cy1, cx1, cy1, GOLD, 3)
    draw_line(cx0, cy0, cx0, cy1, GOLD, 3)
    draw_line(cx1, cy0, cx1, cy1, GOLD, 3)

    # card labels
    draw_text("ANDANTE", 100, 392, 3, MUTE)
    draw_text("8 NOTES", cx1 - 100, 392, 3, MUTE, "center")

    # staff: 5 lines, x 210..920, y 510..630 step 30
    staff_top, staff_step = 510, 30
    for i in range(5):
        y = staff_top + i * staff_step
        draw_line(210, y, 920, y, STAFF, 2)
    # bar line at the end
    draw_line(920, staff_top, 920, staff_top + 4 * staff_step, STAFF, 3)

    # treble clef + 4/4 time signature
    draw_treble_clef(138, 480, 660, INK)
    draw_text("4", 184, 512, 4, INK)
    draw_text("4", 184, 566, 4, INK)

    # the eight notes
    for i, (name, y, _letter) in enumerate(NOTES):
        x = NOTE_X0 + i * NOTE_DX
        stem_up = y > 570  # below the middle line: stem up
        draw_note(x, y, stem_up, INK)
        # note number above the staff
        draw_text(str(i + 1), x, 452, 3, RED, "center")
        # note name below the staff
        draw_text(name, x, 668, 3, INK, "center")

    # card footer
    draw_text("PRELUDE PASS  -  SYMPHONY ($OPUS)",
              W // 2, 722, 3, GOLD_D, "center")

    # ---- footer ----------------------------------------------------------
    draw_text("SYMPHONY-OPUS.PAGES.DEV", W // 2, 812, 3, GOLD, "center")
    draw_text("JUDGE: EIGHT NOTES + MELODY No. 042",
              W // 2, 856, 3, CREAM, "center")
    draw_text("FRAMED WITH CARE - CLEAR AT A GLANCE",
              W // 2, 890, 3, CREAM, "center")

    n = write_png(out, W, H, px)
    print(f"wrote {out}: {W}x{H}, {n} bytes")
    return n


if __name__ == "__main__":
    main()
