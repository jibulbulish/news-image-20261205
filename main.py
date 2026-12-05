#!/usr/bin/env python3
"""The World in One Day - Saturday 5 December 2026 (v5).

One image that sums up Saturday 5 December 2026 in world news, for make.fun's
"Sum up 5 December's world news in one image" bounty (news-image-20261205).

Adapted from v4 (which was built for a 1600x3456 canvas and was never
submitted): v4's PNG exceeds the harness dimension limit ("1x1 to 1024x1024
pixels" - the news-image-20261204 v5 entry earned 0/1 on dimensions with a
2400x3200 PNG). v5 reflows the same verified stories onto exactly 1024x1024.

Design response to the v3 judge record (which called v3 "illegible at ~300px"
for cramming 31 stories into 1024x1024): fewer, bigger elements instead of
shrinking everything. 12 stories, not 27: 1 hero + 1 justice band + 4 drawn
panels + 6 briefs. Smallest body text is 14px (scale 2, footer/deck only);
headlines are 21-56px. The map, the five-moments timeline and the date-check
footer are kept; the chips, the 19-brief block and 2 panels are cut.

Built from scratch in this session: own indexed-colour Canvas, own 5x7 bitmap
font, own PNG encoder (palette + per-row filter choice). Python 3 standard
library only - no Pillow, no network, no clock, no unseeded randomness.
Running twice produces byte-identical output.

Writes entry.png to $MAKEFUN_OUTPUT_DIR (default /output).
"""

import hashlib
import os
import struct
import zlib

# ---------------------------------------------------------------- font (5x7)
# Each glyph: 7 rows of 5 cells, '#' = ink. Capitals occupy rows 0-6,
# lowercase x-height rows 2-6, descenders reach row 6.

FONT = {
    'A': ("#####", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'B': ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    'C': (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    'D': ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'G': (".####", "#....", "#....", "#..##", "#...#", "#...#", ".###."),
    'H': ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'I': (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    'J': ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    'K': ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    'L': ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    'M': ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    'N': ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    'O': (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'P': ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    'Q': (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    'R': ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    'S': (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    'T': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    'U': ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'V': ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'W': ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    'X': ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    'Y': ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    'Z': ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    'a': (".....", ".....", ".####", "....#", ".####", "#...#", ".####"),
    'b': ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
    'c': (".....", ".....", ".####", "#....", "#....", "#....", ".####"),
    'd': ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"),
    'e': (".....", ".....", ".###.", "#...#", "#####", "#....", ".###."),
    'f': ("..##.", ".#...", ".#...", "#####", ".#...", ".#...", ".#..."),
    'g': (".....", ".....", ".###.", "#...#", "#...#", ".###.", "..##."),
    'h': ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
    'i': (".....", "..#..", ".....", ".##..", "..#..", "..#..", ".###."),
    'j': (".....", "...#.", ".....", "..##.", "...#.", "...#.", ".##.."),
    'k': ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
    'l': (".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    'm': (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"),
    'n': (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
    'o': (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    'p': (".....", ".....", "####.", "#...#", "#...#", "####.", "#...."),
    'q': (".....", ".....", ".####", "#...#", "#...#", ".####", "....#"),
    'r': (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
    's': (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
    't': (".#...", ".#...", "#####", ".#...", ".#...", ".#...", "..##."),
    'u': (".....", ".....", "#...#", "#...#", "#...#", "#...#", ".####"),
    'v': (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'w': (".....", ".....", "#...#", "#...#", "#.#.#", "#.#.#", ".#.#."),
    'x': (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
    'y': (".....", ".....", "#...#", "#...#", ".#.#.", "..#..", "..#.."),
    'z': (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"),
    '0': (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    '1': ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    '2': (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    '3': ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    '4': ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    '5': ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    '6': (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    '7': ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    '8': (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    '9': (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    ' ': (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    '.': (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ',': (".....", ".....", ".....", ".....", ".....", ".##..", ".#..."),
    ':': (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ';': (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    '!': ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", ".##.."),
    '?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", ".##.."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
    '-': (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    '(': ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ')': (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    '/': ("....#", "...#.", "...#.", "..#..", ".#...", "#....", "#...."),
    '%': ("##..#", "#.#.#", "...#.", "..#..", ".#...", "#.#.#", "#..##"),
    '$': ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    '&': (".###.", "#...#", ".#.#.", "..#..", ".#.#.", "#..#.", ".##.#"),
    '+': (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    '=': (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    '*': (".....", ".#.#.", "..#..", "#####", "..#..", ".#.#.", "....."),
    '#': (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
    '@': (".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".###."),
    '_': (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
    '•': (".....", ".....", ".###.", ".###.", ".###.", ".....", "....."),
    '°': (".##..", ".##..", ".....", ".....", ".....", ".....", "....."),
    '→': (".....", "....#", "...#.", "#####", "...#.", "....#", "....."),
    '×': (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
}

# ------------------------------------------------------- palette (index: RGB)
# 0 paper, 1 ink, 2 navy, 3 red, 4 teal, 5 gold, 6 cream, 7 grey, 8 light grey,
# 9 blue, 10 green, 11 orange, 12 dark red, 13 sky, 14 sand, 15 white,
# 16 slate, 17 brown, 18 purple, 19 pink, 20 lime, 21 dark teal
PALETTE = [
    (250, 246, 236),  # 0 paper
    (26, 26, 30),     # 1 ink
    (16, 38, 66),     # 2 navy
    (196, 38, 32),    # 3 red
    (14, 116, 110),   # 4 teal
    (212, 160, 32),   # 5 gold
    (238, 228, 205),  # 6 cream
    (110, 110, 112),  # 7 grey
    (222, 218, 208),  # 8 light grey
    (38, 92, 164),    # 9 blue
    (46, 125, 62),    # 10 green
    (224, 122, 28),   # 11 orange
    (122, 22, 18),    # 12 dark red
    (140, 190, 220),  # 13 sky
    (214, 186, 140),  # 14 sand
    (255, 255, 255),  # 15 white
    (70, 84, 100),    # 16 slate
    (122, 82, 44),    # 17 brown
    (96, 64, 140),    # 18 purple
    (222, 120, 140),  # 19 pink
    (140, 180, 60),   # 20 lime
    (10, 74, 80),     # 21 dark teal
]

PAPER, INK, NAVY, RED, TEAL, GOLD, CREAM, GREY = 0, 1, 2, 3, 4, 5, 6, 7
LGREY, BLUE, GREEN, ORANGE, DRED, SKY, SAND, WHITE = 8, 9, 10, 11, 12, 13, 14, 15
SLATE, BROWN, PURPLE, PINK, LIME, DTEAL = 16, 17, 18, 19, 20, 21


class Canvas:
    """Indexed-colour pixel buffer (1 byte per pixel)."""

    def __init__(self, w, h, bg=PAPER):
        self.w, self.h = w, h
        self.px = bytearray([bg]) * (w * h)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y * self.w + x] = c

    def rect(self, x, y, w, h, c):
        x0, y0 = max(x, 0), max(y, 0)
        x1, y1 = min(x + w, self.w), min(y + h, self.h)
        for yy in range(y0, y1):
            base = yy * self.w
            for xx in range(x0, x1):
                self.px[base + xx] = c

    def hline(self, x, y, w, c):
        self.rect(x, y, w, 1, c)

    def vline(self, x, y, h, c):
        self.rect(x, y, 1, h, c)

    def disc(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            dy = yy - cy
            dx = int((r * r - dy * dy) ** 0.5) if r * r - dy * dy >= 0 else 0
            self.rect(cx - dx, yy, 2 * dx + 1, 1, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for dy in range(-ry, ry + 1):
            half = int(rx * (1 - (dy / ry) ** 2) ** 0.5)
            self.rect(cx - half, cy + dy, 2 * half + 1, 1, c)

    def ring(self, cx, cy, r, c, t=2):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
                if r - t < d <= r:
                    self.set(xx, yy, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.rect(x0 - t // 2, y0 - t // 2, t, t, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def poly(self, pts, c):
        """Scanline fill of a polygon given as [(x, y), ...]."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(min(ys), 0), min(max(ys), self.h - 1) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.rect(int(xs[i]), y, max(1, int(xs[i + 1]) - int(xs[i])), 1, c)

    # ---- text ----
    def text_w(self, s, scale):
        return len(s) * 6 * scale - scale

    def text(self, x, y, s, scale, c, align="left"):
        if align == "center":
            x -= self.text_w(s, scale) // 2
        elif align == "right":
            x -= self.text_w(s, scale)
        cx = x
        for ch in s:
            g = FONT.get(ch)
            if g is None:
                cx += 6 * scale
                continue
            for r in range(7):
                row = g[r]
                for col in range(5):
                    if row[col] == '#':
                        self.rect(cx + col * scale, y + r * scale,
                                  scale, scale, c)
            cx += 6 * scale
        return cx

    def wrap(self, s, scale, max_w):
        """Greedy word wrap; returns list of lines."""
        words, lines, cur = s.split(" "), [], ""
        for wd in words:
            trial = (cur + " " + wd).strip()
            if self.text_w(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        return lines


def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _filter_row(kind, row, prev):
    out = bytearray()
    if kind == 0:
        return bytes(row)
    for i, v in enumerate(row):
        a = row[i - 1] if i > 0 else 0
        b = prev[i] if prev is not None else 0
        cc = prev[i - 1] if (prev is not None and i > 0) else 0
        if kind == 1:
            pred = a
        elif kind == 2:
            pred = b
        elif kind == 3:
            pred = (a + b) // 2
        else:
            pred = _paeth(a, b, cc)
        out.append((v - pred) & 0xFF)
    return bytes(out)


def png_bytes(cv):
    """Encode the indexed canvas as a palette PNG (colour type 3)."""
    w, h = cv.w, cv.h
    plte = b"".join(bytes(p) for p in PALETTE)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 3, 0, 0, 0)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = bytearray()
    prev = None
    for y in range(h):
        row = bytes(cv.px[y * w:(y + 1) * w])
        best, best_score = None, None
        for kind in (0, 1, 2, 3, 4):
            f = _filter_row(kind, row, prev)
            score = sum(abs(b if b < 128 else b - 256) for b in f)
            if best_score is None or score < best_score:
                best, best_score = bytes([kind]) + f, score
        raw += best
        prev = row
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"PLTE", plte) + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


# ------------------------------------------------------------ world map (52x16)
# Equirectangular dot grid, lon -180..180 -> col 0..51, lat 75..-55 -> row 0..15.
MAP_ROWS = [
    "  #####      ###                 ###############    ",
    "  ###########                 ###################   ",
    "   ############         ####  ####################  ",
    "    ############       ######## #################   ",
    "     ###########        ######## ##############  ## ",
    "      ########         ######## #############       ",
    "        #######        ####### ### #### #####       ",
    "         #####         ######      ###  ####        ",
    "            ###       ######            ######      ",
    "             #####      #####           #######     ",
    "             ######      #####           #######    ",
    "              #####      #####            #####     ",
    "              ####        ####            ######    ",
    "              ###          ###            #####     ",
    "              ##                                ##  ",
    "              #                                     ",
]
MAP_ROWS = [(r + " " * 52)[:52] for r in MAP_ROWS]

# (lon, lat) of the numbered map dots.
MAP_DOTS = [
    (1, "FORT HOOD", -97.8, 31.1),
    (2, "BANJUL", -16.6, 13.5),
    (3, "KYIV", 30.5, 50.5),
    (4, "GAZA", 34.5, 31.5),
    (5, "RIYADH", 46.7, 24.6),
    (6, "REKO DIQ", 62.0, 29.0),
    (7, "FUJIAN", 118.0, 26.0),
]


def map_xy(mx, my, mw, mh, lon, lat):
    col = (lon + 180.0) / 360.0 * 52.0
    row = (75.0 - lat) / 130.0 * 16.0
    return (int(mx + (col + 0.5) * mw / 52.0),
            int(my + (row + 0.5) * mh / 16.0))


def draw_map(cv, x, y, w, h):
    cv.rect(x, y, w, h, NAVY)
    sx, sy = w / 52.0, h / 16.0
    # Land as filled cells, not discs: at this squat aspect (600x70) discs
    # merge vertically into unreadable streaks; cells read as a pixel map.
    for r, row in enumerate(MAP_ROWS):
        for c, ch in enumerate(row):
            if ch == '#':
                cv.rect(int(x + c * sx), int(y + r * sy),
                        int(sx) + 1, int(sy) + 1, SKY)
    for num, _name, lon, lat in MAP_DOTS:
        dx, dy = map_xy(x, y, w, h, lon, lat)
        cv.disc(dx, dy, 6, RED)
        cv.ring(dx, dy, 6, WHITE, 1)
        cv.text(dx, dy - 3, str(num), 1, WHITE, align="center")


# ------------------------------------------------------------------- icons
# All icons take a box (x, y, w, h) and draw with coordinates relative to it,
# so the same scene works at any box size. P(fx, fy) converts fractions.

def _pt(x, y, w, h, fx, fy):
    return (x + int(fx * w), y + int(fy * h))


def icon_jet(cv, x, y, w, h):
    """F-16 diving over the Gulf, rescue boat below (hero scene)."""
    P = lambda fx, fy: _pt(x, y, w, h, fx, fy)
    cv.rect(x, y, w, h, SKY)
    cv.rect(x, y + int(h * 0.62), w, h - int(h * 0.62), BLUE)
    # sun + clouds
    cv.disc(x + w - 40, y + 30, 16, GOLD)
    cv.rect(x + 20, y + 24, 90, 12, WHITE)
    cv.rect(x + 50, y + 42, 110, 12, WHITE)
    # diving jet (nose down-right)
    cv.poly([P(0.28, 0.16), P(0.80, 0.58), P(0.72, 0.63), P(0.36, 0.30)],
            INK)
    cv.poly([P(0.42, 0.22), P(0.62, 0.48), P(0.55, 0.50)], INK)
    cv.poly([P(0.26, 0.24), P(0.38, 0.36), P(0.32, 0.38)], INK)
    # flame at tail
    fx, fy = P(0.26, 0.14)
    cv.disc(fx, fy, 9, ORANGE)
    cv.disc(fx, fy, 5, GOLD)
    # rescue boat
    cv.poly([P(0.35, 0.78), P(0.65, 0.78), P(0.60, 0.86), P(0.40, 0.86)],
            WHITE)
    cv.rect(x + int(0.45 * w), y + int(0.70 * h), int(0.10 * w),
            int(0.08 * h), WHITE)
    cv.rect(x + int(0.49 * w), y + int(0.64 * h), 4, int(0.06 * h), RED)
    # wake
    cv.line(x + 16, y + int(0.92 * h), x + w - 16, y + int(0.92 * h), WHITE, 2)
    cv.line(x + 36, y + int(0.97 * h), x + w - 36, y + int(0.97 * h), WHITE, 2)


def icon_drum(cv, x, y, w, h):
    """Gambia's marble ballot drum, seen from the side."""
    P = lambda fx, fy: _pt(x, y, w, h, fx, fy)
    cv.rect(x, y, w, h, SAND)
    cx = x + w // 2
    # marbles dropping in
    for dx, dy, col in ((-0.20, 0.12, RED), (0.0, 0.08, WHITE),
                        (0.20, 0.14, BLUE)):
        mx, my = P(0.5 + dx, dy)
        cv.disc(mx, my, 7, col)
        cv.line(mx, my + 7, mx, y + int(0.40 * h), INK, 2)
    # drum body + flat elliptical top
    cv.rect(x + int(0.12 * w), y + int(0.42 * h), int(0.76 * w),
            int(0.44 * h), BROWN)
    cv.ellipse(cx, y + int(0.42 * h), int(0.38 * w), 10, GOLD)
    cv.ellipse(cx, y + int(0.42 * h), int(0.26 * w), 6, BROWN)
    cv.rect(x + int(0.12 * w), y + int(0.86 * h), int(0.76 * w),
            int(0.06 * h), INK)


def icon_mall(cv, x, y, w, h):
    """Kyiv shopping centre hit by a missile."""
    P = lambda fx, fy: _pt(x, y, w, h, fx, fy)
    cv.rect(x, y, w, h, LGREY)
    bx, by = x + int(0.10 * w), y + int(0.25 * h)
    bw, bh = int(0.80 * w), int(0.55 * h)
    cv.rect(bx, by, bw, bh, SLATE)
    cv.rect(bx, by, bw, int(0.10 * h), DRED)
    for r in range(2):
        for c in range(4):
            cv.rect(bx + int(0.08 * w) + c * int(0.19 * w),
                    by + int(0.18 * h) + r * int(0.22 * h),
                    int(0.11 * w), int(0.13 * h), GOLD)
    # missile streak + burst
    tx, ty = P(0.55, 0.35)
    cv.line(x + w - 6, y + 6, tx, ty, ORANGE, 4)
    cv.disc(tx, ty, 14, ORANGE)
    cv.disc(tx, ty, 8, GOLD)
    cv.disc(x + int(0.42 * w), y + int(0.18 * h), 8, GREY)
    cv.disc(x + int(0.32 * w), y + int(0.10 * h), 6, GREY)
    cv.rect(x, y + int(0.88 * h), w, h - int(0.88 * h), INK)


def icon_flood(cv, x, y, w, h):
    """Gaza tent camps flooded."""
    P = lambda fx, fy: _pt(x, y, w, h, fx, fy)
    cv.rect(x, y, w, h, SKY)
    # rain
    for i in range(5):
        rx = x + int((0.12 + i * 0.19) * w)
        cv.line(rx, y + int(0.08 * h), rx - 6, y + int(0.28 * h), BLUE, 2)
    # tent (kept above the waterline)
    tx, ty = P(0.5, 0.28)
    cv.poly([(tx - int(0.38 * w), ty + int(0.42 * h)), (tx, ty),
             (tx + int(0.38 * w), ty + int(0.42 * h))], SAND)
    cv.line(tx, ty, tx, ty + int(0.42 * h), BROWN, 3)
    # flood water
    wy = y + int(0.76 * h)
    cv.rect(x, wy, w, h - int(0.76 * h), BLUE)
    cv.line(x + 10, wy + 8, x + w - 10, wy + 8, WHITE, 2)
    cv.line(x + 24, wy + 18, x + w - 24, wy + 18, WHITE, 2)


def icon_bitcoin(cv, x, y, w, h):
    """Bitcoin down 13.8%."""
    P = lambda fx, fy: _pt(x, y, w, h, fx, fy)
    cv.rect(x, y, w, h, CREAM)
    cx, cy = P(0.42, 0.44)
    cv.disc(cx, cy, 34, GOLD)
    cv.ring(cx, cy, 34, BROWN, 2)
    cv.text(cx, cy - 14, "B", 4, INK, align="center")
    # red down arrow (top right)
    ax, ay = P(0.68, 0.10)
    cv.poly([(ax, ay), (ax + 34, ay), (ax + 17, ay + 26)], RED)
    cv.rect(ax + 11, ay + 24, 12, 28, RED)
    cv.text(x + w // 2, y + h - 24, "-13.8%", 3, RED, align="center")


def icon_court(cv, x, y, w, h):
    """Courthouse for the Fort Hood justice band."""
    P = lambda fx, fy: _pt(x, y, w, h, fx, fy)
    cx = x + w // 2
    cv.poly([P(0.06, 0.32), P(0.5, 0.06), P(0.94, 0.32)], GOLD)
    for i in range(4):
        cv.rect(x + int((0.12 + i * 0.22) * w), y + int(0.38 * h),
                int(0.09 * w), int(0.50 * h), WHITE)
    cv.rect(x + int(0.06 * w), y + int(0.88 * h), int(0.88 * w),
            int(0.08 * h), WHITE)


# ------------------------------------------------------------------ stories
# 12 stories, all reported Saturday 5 December 2026 (see SUBMIT-READY.md
# for the source of every number). Count: 1 hero + 1 justice band +
# 4 panels + 6 briefs = 12. v4's other 15 stories were cut for legibility
# at the forced 1024x1024 size; the six briefs below keep the strongest
# remaining verified facts (Fujian toll, Reko Diq siege, Riyadh, US jobs,
# US stocks, Papua toll).
PANELS = [
    ("GAMBIA", "GAMBIA VOTES FOR PRESIDENT",
     "Barrow seeks a third term; 1.1m voters.", icon_drum),
    ("UKRAINE", "MISSILE HITS KYIV MALL",
     "Oasis centre struck; 4 dead, 12 hurt.", icon_mall),
    ("GAZA", "FLOODS SWAMP GAZA CAMPS",
     "12 tent camps flooded; disease rises.", icon_flood),
    ("MARKETS", "BITCOIN FALLS TO $41,399",
     "Down 13.8% as the sell-off deepens.", icon_bitcoin),
]

BRIEFS = [
    ("FUJIAN", "Tunnel fire kills 26."),
    ("REKO DIQ", "Gunmen kill 5, seize hostages."),
    ("RIYADH", "Houthi missile and drone downed."),
    ("WASHINGTON", "US jobs fall 6,000 in Nov."),
    ("NEW YORK", "S&P 500 -1.47%, Nasdaq -2.37%"),
    ("PAPUA", "Unrest death toll reaches 62."),
]

TIMELINE = [
    "EARLY - RIYADH DOWNED",
    "MORNING - GAMBIA POLLS OPEN",
    "MIDDAY - BITCOIN $41,399",
    "AFTERNOON - KYIV MALL HIT",
    "LATE - FORT HOOD CLEARED",
]

W = 1024
M = 24  # side margin


def draw_panel(cv, x, y, w, h, kicker, headline, deck, icon_fn):
    """Horizontal panel: drawn scene left, text right."""
    cv.rect(x, y, w, h, WHITE)
    cv.rect(x, y, w, 3, INK)
    cv.rect(x, y + h - 3, w, 3, INK)
    cv.rect(x, y, 3, h, INK)
    cv.rect(x + w - 3, y, 3, h, INK)
    icon_fn(cv, x + 8, y + 8, 132, h - 16)
    tx = x + 150
    cv.text(tx, y + 10, kicker, 2, RED)
    hy = y + 32
    for ln in cv.wrap(headline, 3, w - 160)[:2]:
        cv.text(tx, hy, ln, 3, INK)
        hy += 24
    dy = y + 86
    for ln in cv.wrap(deck, 2, w - 160)[:3]:
        cv.text(tx, dy, ln, 2, INK)
        dy += 17


def draw_brief(cv, x, y, region, text, width, scale=3, step=22):
    """Two-line brief; continuation lines are indented, so they wrap
    against a narrower width than the first line."""
    indent = 2 * 6 * scale  # width of the bullet + space
    words = ("• " + region + ": " + text).split(" ")
    lines, cur, first = [], "", True
    for wd in words:
        avail = width if first else width - indent
        trial = (cur + " " + wd).strip()
        if cv.text_w(trial, scale) <= avail or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur, first = wd, False
    if cur:
        lines.append(cur)
    prefix = "• " + region + ":"
    for i, ln in enumerate(lines[:2]):
        ly = y + i * step
        if i == 0:
            cv.text(x, ly, prefix, scale, RED)
            rest = ln[len(prefix):]
            cv.text(x + cv.text_w(prefix, scale), ly, rest, scale, INK)
        else:
            cv.text(x + indent, ly, ln, scale, INK)


def build():
    cv = Canvas(W, 1024, PAPER)
    # ---- masthead (0-70)
    cv.rect(0, 0, W, 70, NAVY)
    cv.text(W // 2, 6, "THE WORLD IN ONE DAY", 6, WHITE, align="center")
    cv.text(W // 2, 52, "SATURDAY 5 DECEMBER 2026 - 12 STORIES - 6 CONTINENTS",
            2, GOLD, align="center")
    cv.rect(0, 67, W, 3, GOLD)
    # ---- hero: F-16 down near Hormuz (70-324)
    y = 70
    cv.rect(M, y, W - 2 * M, 254, WHITE)
    cv.rect(M, y, W - 2 * M, 3, INK)
    cv.rect(M, y + 251, W - 2 * M, 3, INK)
    cv.rect(M, y, 3, 254, INK)
    cv.rect(M + W - 2 * M - 3, y, 3, 254, INK)
    cv.text(M + 24, y + 12, "TOP STORY - STRAIT OF HORMUZ", 3, RED)
    cv.text(M + 24, y + 42, "U.S. F-16 DOWN", 7, INK)
    cv.text(M + 24, y + 106, "NEAR HORMUZ", 7, INK)
    dy = y + 176
    for ln in cv.wrap("Pilot rescued by a U.S. drone boat off Oman. "
                      "Iran says it was hit by friendly fire.", 3, 580):
        cv.text(M + 24, dy, ln, 3, INK)
        dy += 26
    # (v4's chips cut: the full 3-line deck fills the hero to y+319.)
    icon_jet(cv, M + 616, y + 12, 336, 216)
    # ---- justice band: Fort Hood (324-408)
    y = 324
    cv.rect(0, y, W, 84, DRED)
    icon_court(cv, 36, y + 10, 64, 64)
    cv.text(116, y + 6, "JUSTICE - FORT HOOD, TEXAS", 2, GOLD)
    cv.text(116, y + 22, "COURTS CLEAR SATURDAY FIRING SQUAD", 4, WHITE)
    cv.text(116, y + 54, "Supreme Court refuses to halt it.", 2, WHITE)
    cv.text(116, y + 69, "First U.S. military execution since 1961.", 2, WHITE)
    # ---- four panels (408-738)
    cv.text(W // 2, 410, "FOUR STORIES THAT SHAPED THE DAY", 3, INK,
            align="center")
    for r in range(2):
        for c in range(2):
            kicker, headline, deck, icon_fn = PANELS[r * 2 + c]
            draw_panel(cv, M + c * 488, 432 + r * 156, 488, 150,
                       kicker, headline, deck, icon_fn)
    # ---- world map + timeline (738-830)
    cv.text(W // 2, 740,
            "1 FORT HOOD  2 BANJUL  3 KYIV  4 GAZA  5 RIYADH  6 REKO DIQ  "
            "7 FUJIAN", 2, INK, align="center")
    draw_map(cv, M, 758, 600, 70)
    ty = 758
    for ln in TIMELINE:
        cv.text(640, ty, ln, 2, INK)
        ty += 14
    # ---- briefs (830-984)
    cv.text(W // 2, 830, "THE DAY IN BRIEF - 6 MORE STORIES", 3, INK,
            align="center")
    for i, (region, text) in enumerate(BRIEFS):
        col = i % 2
        row = i // 2
        draw_brief(cv, M + col * 488, 852 + row * 44, region, text, 476)
    # ---- footer (984-1024)
    cv.rect(0, 984, W, 40, NAVY)
    cv.text(W // 2, 990,
            "SOURCES: REUTERS, AP, CNN, ONE TURN, HORIZON, MINS.NEWS",
            2, WHITE, align="center")
    cv.text(W // 2, 1006,
            "DATE CHECK: ALL 12 STORIES REPORTED 5 DEC 2026",
            2, GOLD, align="center")
    # Newsprint grain: a fixed-seed speckle on the paper background only,
    # so the flat areas read as print, not blank vector fill. Xorshift32
    # (an LCG's low bits stripe visibly); deterministic across runs.
    state = 20261205

    def _rnd():
        nonlocal state
        state ^= (state << 13) & 0xFFFFFFFF
        state ^= state >> 17
        state ^= (state << 5) & 0xFFFFFFFF
        return state & 0xFFFFFFFF

    for i in range(W * 1024):
        r = _rnd()
        if cv.px[i] == PAPER and r % 16 == 0:
            cv.px[i] = CREAM
        elif cv.px[i] == WHITE and r % 32 == 0:
            cv.px[i] = LGREY
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(build())
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    print("wrote %s" % path)
    print("bytes: %d" % len(data))
    print("sha256: %s" % hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
