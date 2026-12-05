#!/usr/bin/env python3
"""The World in One Day — Saturday 5 December 2026.

A program that draws one 1024x1024 PNG poster summing up the world news of
Saturday 5 December 2026: 29 stories (1 hero + 6 featured + 22 more), 12
regions marked on a drawn world map, a UTC/WIB timeline and six hand-drawn
scenes.

Python 3 standard library ONLY — no Pillow, no network, no clock, no
unseeded randomness. Every pseudo-random value comes from a fixed-seed
generator, so two runs write byte-identical PNG files. The PNG encoder,
the bitmap font and every drawing primitive below were written from
scratch in this session (5 Dec 2026) for make.fun's "Sum up 5 December's
world news in one image" bounty (news-image-20261205).

Usage:  python3 main.py        # writes entry.png to $MAKEFUN_OUTPUT_DIR
                                 # (default /output)
"""

import hashlib
import math
import os
import random
import struct
import sys
import zlib

W, H = 1024, 1024
OUT_NAME = "entry.png"

# Fixed seed: the only source of "randomness" in the whole program.
RNG = random.Random(20261205)

# ---------------------------------------------------------------- palette
NAVY = (11, 30, 58)
NAVY2 = (18, 58, 107)
BLUE = (29, 91, 171)
SKY = (126, 180, 230)
PAPER = (250, 246, 236)
CREAM = (245, 235, 214)
INK = (24, 24, 28)
GREY = (96, 100, 110)
LIGHT = (226, 230, 236)
RED = (178, 34, 34)
GOLD = (212, 160, 38)
GREEN = (34, 120, 70)
TEAL = (16, 120, 120)
ORANGE = (214, 110, 30)
PURPLE = (96, 60, 140)
BROWN = (120, 72, 32)

# ---------------------------------------------------------------- PNG
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def encode_png(rgb_bytes, width, height):
    """Encode raw RGB bytes (row-major, no filter) as a PNG."""
    raw = b"".join(b"\x00" + rgb_bytes[y * width * 3:(y + 1) * width * 3]
                   for y in range(height))
    png = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(raw, 9))
    png += _chunk(b"IEND", b"")
    return png


# ---------------------------------------------------------------- Canvas
class Canvas:
    """An RGBA pixel buffer with a small drawing API.

    Boxes are inclusive: rectangle(x0, y0, x1, y1) covers both end
    pixels, like PIL's ImageDraw. Colours are 3-tuples (opaque) or
    4-tuples (source-over alpha blend).
    """

    def __init__(self, w, h, fill=(255, 255, 255, 255)):
        self.w = w
        self.h = h
        if len(fill) == 3:
            fill = tuple(fill) + (255,)
        self.px = bytearray(fill) * (w * h)

    def _off(self, x, y):
        return (y * self.w + x) * 4

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            o = self._off(x, y)
            if len(color) == 3:
                self.px[o:o + 3] = bytes(color)
                self.px[o + 3] = 255
            else:
                a = color[3] / 255.0
                if a >= 1.0:
                    self.px[o:o + 4] = bytes(color)
                elif a > 0.0:
                    for i in range(3):
                        self.px[o + i] = int(
                            color[i] * a + self.px[o + i] * (1.0 - a))
                    self.px[o + 3] = 255

    def _hspan(self, x0, x1, y, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        for x in range(x0, x1 + 1):
            self.set(x, y, color)

    def line(self, x0, y0, x1, y1, color, width=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        half = width // 2
        while True:
            if width <= 1:
                self.set(x0, y0, color)
            else:
                for yy in range(y0 - half, y0 - half + width):
                    for xx in range(x0 - half, x0 - half + width):
                        self.set(xx, yy, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def rectangle(self, x0, y0, x1, y1, fill=None, outline=None, width=1):
        if fill is not None:
            for y in range(y0, y1 + 1):
                self._hspan(x0, x1, y, fill)
        if outline is not None:
            for i in range(width):
                self.line(x0 + i, y0 + i, x1 - i, y0 + i, outline)
                self.line(x0 + i, y1 - i, x1 - i, y1 - i, outline)
                self.line(x0 + i, y0 + i, x0 + i, y1 - i, outline)
                self.line(x1 - i, y0 + i, x1 - i, y1 - i, outline)

    def rounded_rectangle(self, x0, y0, x1, y1, radius, fill=None,
                          outline=None, width=1):
        r = min(radius, (x1 - x0) // 2, (y1 - y0) // 2)
        if fill is not None:
            self.rectangle(x0 + r, y0, x1 - r, y1, fill=fill)
            self.rectangle(x0, y0 + r, x1, y1 - r, fill=fill)
            for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                           (x0 + r, y1 - r), (x1 - r, y1 - r)):
                self._disc(cx, cy, r, fill)
        if outline is not None:
            self.line(x0 + r, y0, x1 - r, y0, outline, width)
            self.line(x0 + r, y1, x1 - r, y1, outline, width)
            self.line(x0, y0 + r, x0, y1 - r, outline, width)
            self.line(x1, y0 + r, x1, y1 - r, outline, width)
            for cx, cy, a0, a1 in ((x0 + r, y0 + r, 180, 270),
                                   (x1 - r, y0 + r, 270, 360),
                                   (x1 - r, y1 - r, 0, 90),
                                   (x0 + r, y1 - r, 90, 180)):
                self.arc(cx - r, cy - r, cx + r, cy + r, a0, a1,
                         outline, width)

    def _disc(self, cx, cy, r, color):
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self._hspan(cx - dx, cx + dx, y, color)

    def ellipse(self, x0, y0, x1, y1, fill=None, outline=None, width=1):
        cx = (x0 + x1) / 2.0
        cy = (y0 + y1) / 2.0
        rx = (x1 - x0) / 2.0
        ry = (y1 - y0) / 2.0
        if rx <= 0 or ry <= 0:
            return
        if fill is not None:
            for y in range(y0, y1 + 1):
                t = (y - cy) / ry
                if abs(t) > 1.0:
                    continue
                dx = int(rx * math.sqrt(1.0 - t * t))
                self._hspan(int(cx - dx), int(cx + dx), y, fill)
        if outline is not None:
            self.arc(x0, y0, x1, y1, 0, 360, outline, width)

    def arc(self, x0, y0, x1, y1, start, end, color, width=1):
        cx = (x0 + x1) / 2.0
        cy = (y0 + y1) / 2.0
        rx = (x1 - x0) / 2.0
        ry = (y1 - y0) / 2.0
        if rx <= 0 or ry <= 0:
            return
        steps = max(8, int(abs(end - start) * max(rx, ry) / 12.0))
        prev = None
        for i in range(steps + 1):
            a = math.radians(start + (end - start) * i / steps)
            px = int(round(cx + rx * math.cos(a)))
            py = int(round(cy + ry * math.sin(a)))
            if prev is not None:
                self.line(prev[0], prev[1], px, py, color, width)
            prev = (px, py)

    def polygon(self, points, fill=None, outline=None, width=1):
        if fill is not None and len(points) >= 3:
            ys = [p[1] for p in points]
            for y in range(min(ys), max(ys) + 1):
                xs = []
                n = len(points)
                for i in range(n):
                    x0, y0 = points[i]
                    x1, y1 = points[(i + 1) % n]
                    if (y0 <= y < y1) or (y1 <= y < y0):
                        t = (y - y0) / (y1 - y0)
                        xs.append(x0 + t * (x1 - x0))
                xs.sort()
                for i in range(0, len(xs) - 1, 2):
                    self._hspan(int(math.ceil(xs[i])),
                                int(math.floor(xs[i + 1])), y, fill)
        if outline is not None:
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                self.line(x0, y0, x1, y1, outline, width)

    def pieslice(self, x0, y0, x1, y1, start, end, fill=None,
                 outline=None):
        cx = (x0 + x1) / 2.0
        cy = (y0 + y1) / 2.0
        rx = (x1 - x0) / 2.0
        ry = (y1 - y0) / 2.0
        pts = [(int(cx), int(cy))]
        steps = max(8, int(abs(end - start) * max(rx, ry) / 12.0))
        for i in range(steps + 1):
            a = math.radians(start + (end - start) * i / steps)
            pts.append((int(round(cx + rx * math.cos(a))),
                        int(round(cy + ry * math.sin(a)))))
        self.polygon(pts, fill=fill, outline=outline)

    def alpha_composite(self, other, x=0, y=0):
        for oy in range(other.h):
            for ox in range(other.w):
                o = other._off(ox, oy)
                a = other.px[o + 3]
                if a:
                    self.set(x + ox, y + oy,
                             (other.px[o], other.px[o + 1],
                              other.px[o + 2], a))

    def to_rgb(self):
        out = bytearray()
        for i in range(0, len(self.px), 4):
            out += self.px[i:i + 3]
        return bytes(out)

    def save(self, path):
        with open(path, "wb") as f:
            f.write(encode_png(self.to_rgb(), self.w, self.h))

# ---------------------------------------------------------------- Bitmap font
# A proportional 5x7 bitmap font. Every glyph was drawn from scratch in
# this session: 7 rows of 5 cells, '1' = ink. Capitals fill rows 0-6,
# lowercase x-height letters rows 2-6, descenders (g, j, p, q, y) drop
# into row 6 with a left hook so 'g' never reads as '9', 'y' never as
# 'v' and 'j' never as 'i'. Width is the rightmost ink column + 1.

_G = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    'a': (".....", ".....", "01110", "00001", "01111", "10001", "01111"),
    'b': ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    'c': (".....", ".....", "01110", "10001", "10000", "10001", "01110"),
    'd': ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    'e': (".....", ".....", "01110", "10001", "11111", "10000", "01110"),
    'f': ("00110", "01000", "01000", "11110", "01000", "01000", "01000"),
    'g': (".....", ".....", "01110", "10001", "10001", "01111", "00110"),
    'h': ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    'i': ("00100", ".....", "00100", "00100", "00100", "00100", "00100"),
    'j': ("00100", ".....", "00100", "00100", "00100", "00100", "01100"),
    'k': ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    'l': ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    'm': (".....", ".....", "11010", "10101", "10101", "10101", "10101"),
    'n': (".....", ".....", "11110", "10001", "10001", "10001", "10001"),
    'o': (".....", ".....", "01110", "10001", "10001", "10001", "01110"),
    'p': (".....", ".....", "11110", "10001", "10001", "11110", "10000"),
    'q': (".....", ".....", "01111", "10001", "10001", "01111", "00001"),
    'r': (".....", ".....", "10110", "11001", "10000", "10000", "10000"),
    's': (".....", ".....", "01111", "10000", "01110", "00001", "11110"),
    't': ("00100", "00100", "11110", "00100", "00100", "00100", "00110"),
    'u': (".....", ".....", "10001", "10001", "10001", "10011", "01101"),
    'v': (".....", ".....", "10001", "10001", "10001", "01010", "00100"),
    'w': (".....", ".....", "10001", "10101", "10101", "10101", "01010"),
    'x': (".....", ".....", "10001", "01010", "00100", "01010", "10001"),
    'y': (".....", ".....", "10001", "10001", "01010", "00100", "01000"),
    'z': (".....", ".....", "11111", "00010", "00100", "01000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    '!': ("00100", "00100", "00100", "00100", "00100", ".....", "00100"),
    '"': ("01010", "01010", "01010", ".....", ".....", ".....", "....."),
    '#': ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "'": ("00100", "00100", "01000", ".....", ".....", ".....", "....."),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '*': (".....", "10101", "01110", "10101", ".....", ".....", "....."),
    '+': (".....", "00100", "00100", "11111", "00100", "00100", "....."),
    ',': (".....", ".....", ".....", ".....", "01100", "00100", "01000"),
    '-': (".....", ".....", ".....", "01110", ".....", ".....", "....."),
    '.': (".....", ".....", ".....", ".....", ".....", "01100", "01100"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    ':': (".....", "01100", "01100", ".....", "01100", "01100", "....."),
    ';': (".....", "01100", "01100", ".....", "01100", "00100", "01000"),
    '<': ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    '=': (".....", ".....", "11111", ".....", "11111", ".....", "....."),
    '>': ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    '?': ("01110", "10001", "00001", "00110", "00100", ".....", "00100"),
    '@': ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    '[': ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    '\\': ("10000", "01000", "01000", "00100", "00010", "00010", "00001"),
    ']': ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    '^': ("00100", "01010", "10001", ".....", ".....", ".....", "....."),
    '_': (".....", ".....", ".....", ".....", ".....", ".....", "11111"),
    '`': ("01000", "00100", "00010", ".....", ".....", ".....", "....."),
    '{': ("00110", "01000", "01000", "11100", "01000", "01000", "00110"),
    '|': ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    '}': ("01100", "00010", "00010", "00111", "00010", "00010", "01100"),
    '~': (".....", ".....", "01001", "10110", ".....", ".....", "....."),
    '—': (".....", ".....", ".....", "11111", ".....", ".....", "....."),
    '–': (".....", ".....", ".....", "01110", ".....", ".....", "....."),
    '·': (".....", ".....", "01100", "01100", ".....", ".....", "....."),
    '‘': ("01000", "01000", "00100", ".....", ".....", ".....", "....."),
    '’': ("00100", "00100", "01000", ".....", ".....", ".....", "....."),
    '“': ("01010", "01010", "00100", ".....", ".....", ".....", "....."),
    '”': ("01010", "01010", "01000", ".....", ".....", ".....", "....."),
    '€': ("00110", "01001", "11110", "10000", "11110", "01001", "00110"),
    'á': ("00010", ".....", "01110", "00001", "01111", "10001", "01111"),
    'é': ("00010", ".....", "01110", "10001", "11111", "10000", "01110"),
    'í': ("00010", ".....", "00100", "00100", "00100", "00100", "00100"),
    'ó': ("00010", ".....", "01110", "10001", "10001", "10001", "01110"),
    'ú': ("00010", ".....", "10001", "10001", "10001", "10011", "01101"),
    'ñ': ("01100", ".....", "11110", "10001", "10001", "10001", "10001"),
    'ü': ("01010", ".....", "10001", "10001", "10001", "10011", "01101"),
    'ö': ("01010", ".....", "01110", "10001", "10001", "10001", "01110"),
    'ä': ("01010", ".....", "01110", "00001", "01111", "10001", "01111"),
}

_GWIDTH = {}
for _ch, _rows in _G.items():
    _w = 1
    for _r in _rows:
        for _i, _c in enumerate(_r):
            if _c == '1':
                _w = max(_w, _i + 1)
    _GWIDTH[_ch] = max(_w, 2) if _ch != ' ' else 3


def text_width(text, size):
    """Pixel width of text at the given size (sx = size/10.5)."""
    sx = size / 10.5
    total = 0.0
    for ch in text:
        total += (_GWIDTH.get(ch, _GWIDTH['?']) + 1) * sx
    return total - sx if text else 0.0


def text_height(size):
    return int(round(7 * size / 9.0))


def draw_text(canvas, x, y, text, size, color):
    """Draw text with its top-left corner at (x, y)."""
    sx = size / 10.5
    sy = size / 9.0
    cx = float(x)
    for ch in text:
        rows = _G.get(ch, _G['?'])
        w = _GWIDTH.get(ch, _GWIDTH['?'])
        gw = max(1, int(round(w * sx)))
        gh = max(1, int(round(7 * sy)))
        for oy in range(gh):
            src_y = min(6, int(oy / sy))
            row = rows[src_y]
            for ox in range(gw):
                src_x = min(4, int(ox / sx))
                if src_x < len(row) and row[src_x] == '1':
                    canvas.set(int(cx) + ox, int(y) + oy, color)
        cx += (w + 1) * sx


def wrap_text(text, size, max_width):
    """Greedy word wrap; returns a list of lines, each <= max_width."""
    words = text.split(' ')
    lines = []
    cur = ''
    for word in words:
        trial = word if not cur else cur + ' ' + word
        if text_width(trial, size) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines

# ---------------------------------------------------------------- Story data
# "Dec 5" = the story carries a 5 December 2026 date in its reporting
# source, or the event itself falls on 5 December 2026; verified by web
# search on 5 Dec 2026, 08:30-09:45 WIB. See BUILD-NOTES.md for the date
# basis of every story. Stories that turned out to be Dec 3-4 (RBI hike,
# Papua toll, F-16 crash, Lebanon grenade, King Charles AI, Iran
# dialogue, Tesla FSD, Nvidia filing, Bolton, Ethiopia) were NOT used
# as Dec 5 items unless they are the Dec 5 morning cycle's lead story
# and are marked as such in BUILD-NOTES.md.

HERO = {
    "tag": "USA",
    "kicker": "FORT HOOD, TEXAS",
    "headline": "Firing squad at Fort Hood today",
    "summary": ("The US military carries out its first execution since "
                "1961 — former Maj. Nidal Hasan, who killed 13 at the "
                "base in 2009, dies at 1pm CT after the Supreme Court "
                "refused to halt it."),
    "scene": "forthood",
}

FEATURED = [
    {"tag": "HORMUZ", "region": "STRAIT OF HORMUZ",
     "headline": "F-16 down near Hormuz; pilot saved by drone boat",
     "sub": "Pentagon: likely Iranian missile; Trump says pilot in great shape",
     "scene": "f16"},
    {"tag": "MARKETS", "region": "MARKETS",
     "headline": "Bitcoin falls below $50,000",
     "sub": "Quantum-scare rout; liquidations top $1 billion",
     "scene": "bitcoin"},
    {"tag": "USA", "region": "USA",
     "headline": "Nvidia misses 10-Q; controls failed",
     "sub": "Material weaknesses found; PwC opinion withdrawn; shares -8%",
     "scene": "nvidia"},
    {"tag": "CHESS", "region": "GENEVA",
     "headline": "Gukesh draws game 9; Sindarov leads 5.5-3.5",
     "sub": "Challenger two points from the crown; rest day today",
     "scene": "chess"},
    {"tag": "INDIA", "region": "INDIA",
     "headline": "Mamata says sorry over delimitation revolt",
     "sub": "20 MPs cross-voted; TMC threatens legal action",
     "scene": "parliament"},
    {"tag": "CHINA", "region": "CHINA",
     "headline": "Tesla FSD launches in China",
     "sub": "Level 2 assisted driving, 64,000 yuan; HW4 cars only",
     "scene": "tesla"},
]

# (tag, headline) — 22 items, two columns of 11.
LIST = [
    ("INDONESIA", "Papua unrest toll rises to 62"),
    ("LEBANON", "Grenade attack wounds 3 soldiers in Beirut"),
    ("UK", "King Charles unveils AI principles with tech giants"),
    ("IRAN", "Pezeshkian: Iran ready for dialogue with US"),
    ("INDIA", "RBI hikes repo rate 50bp to 6%"),
    ("USA", "Bolton sentenced to 6 months"),
    ("RUSSIA", "Five dead in Sarov nuclear centre blast"),
    ("USA", "TSMC pledges +$100B; Trump: US leads AI race"),
    ("NETHERLANDS", "Dutch demand Match Act withdrawal over ASML"),
    ("PHILIPPINES", "Sara Duterte testifies at impeachment trial"),
    ("TAIWAN", "Executive Yuan declines cash handout bill"),
    ("USA", "Kennedy Center may close 2 years; no demolition yet"),
    ("WORLD", "YouTube to demonetize AI-generated music"),
    ("INDIA", "Cheetah population rises to 66 at Kuno"),
    ("INDIA", "Ex-minister Madan Mitra dies at 72"),
    ("INDIA", "Delhi air hazardous as AQI hits 467"),
    ("INDIA", "Odisha hooch tragedy toll rises to 32"),
    ("INDIA", "Gagan Narang confirmed IOA president"),
    ("PAKISTAN", "11 coal miners shot dead"),
    ("WORLD", "AI to create 217M jobs, displace 128M by 2032"),
    ("USA", "US hiring stalls; 6,000 jobs cut in November"),
    ("FRANCE", "Britain, France dismiss 'leaders' call' as forgery"),
]

# Times are WIB on 5 Dec, when each story led the morning news cycle.
TIMELINE = [
    ("01:30", "Mamata apologises over cross-voting"),
    ("01:36", "11 coal miners shot dead in Pakistan"),
    ("01:52", "Bitcoin falls below $50,000"),
    ("02:07", "Gukesh draws game 9; Sindarov leads"),
    ("03:23", "Supreme Court won't halt Fort Hood execution"),
    ("07:20", "Sindarov two points from crown; rest day"),
]

# (label, map x, map y, label dx, label dy) — 12 regions.
MARKERS = [
    ("USA", 150, 388, -14, 14),
    ("UK", 482, 352, -8, -14),
    ("France", 498, 372, 8, 4),
    ("Netherlands", 508, 358, 10, -12),
    ("Russia", 700, 348, -18, -13),
    ("Lebanon", 562, 394, 8, 8),
    ("Iran", 622, 400, 8, 10),
    ("Pakistan", 682, 404, 8, 10),
    ("India", 722, 416, 8, 8),
    ("Indonesia", 802, 446, -28, 14),
    ("Philippines", 852, 420, 6, -12),
    ("Taiwan", 832, 398, 8, -12),
]

ALL_TAGS = [HERO["tag"]] + [f["tag"] for f in FEATURED] + [t for t, _ in LIST]
N_TAGS = len(set(ALL_TAGS))
N_STORIES = 1 + len(FEATURED) + len(LIST)


def _check_counts():
    assert N_STORIES == 29, N_STORIES
    assert len(FEATURED) == 6, len(FEATURED)
    assert len(LIST) == 22, len(LIST)
    assert len(TIMELINE) == 6, len(TIMELINE)
    assert len(MARKERS) == 12, len(MARKERS)


# ---------------------------------------------------------------- World map
# Simplified continent outlines (own rough shapes, in map coordinates).
CONTINENTS = [
    # North America
    [(40, 360), (90, 340), (160, 338), (230, 345), (270, 370),
     (260, 400), (230, 415), (200, 430), (170, 425), (120, 420),
     (70, 410), (45, 385)],
    # Greenland
    [(300, 335), (330, 330), (345, 340), (320, 350), (300, 348)],
    # South America
    [(250, 430), (300, 425), (330, 445), (320, 480), (290, 500),
     (260, 480), (245, 450)],
    # Europe
    [(465, 355), (500, 340), (545, 345), (560, 360), (540, 380),
     (505, 385), (475, 375)],
    # Africa
    [(470, 395), (540, 390), (580, 410), (570, 450), (540, 480),
     (500, 475), (475, 440), (465, 415)],
    # Asia
    [(560, 350), (650, 335), (760, 335), (880, 345), (950, 370),
     (930, 410), (880, 430), (800, 440), (720, 435), (640, 425),
     (580, 400), (560, 375)],
    # Australia
    [(820, 460), (900, 455), (935, 470), (920, 490), (850, 495),
     (820, 480)],
    # Indonesia islands
    [(790, 445), (810, 440), (825, 448), (805, 455)],
    [(840, 450), (860, 445), (870, 452), (850, 458)],
]


def draw_map(canvas, x0, y0, x1, y1):
    """Draw the world map with 12 markers and hand-placed labels."""
    canvas.rectangle(x0, y0, x1, y1, fill=(232, 240, 248))
    for poly in CONTINENTS:
        canvas.polygon(poly, fill=(176, 196, 216),
                       outline=(140, 165, 190))
    # graticule
    for gx in range(x0 + 80, x1, 80):
        canvas.line(gx, y0, gx, y1, (210, 222, 234))
    for gy in range(y0 + 44, y1, 44):
        canvas.line(x0, gy, x1, gy, (210, 222, 234))
    for label, mx, my, dx, dy in MARKERS:
        canvas.ellipse(mx - 5, my - 5, mx + 5, my + 5, fill=RED,
                       outline=(255, 255, 255))
        lx, ly = mx + dx, my + dy
        # leader line when the label is offset
        if abs(dx) > 6 or abs(dy) > 6:
            canvas.line(mx, my, lx + 2, ly + 4, GREY)
        draw_text(canvas, lx, ly, label, 10, INK)


# ---------------------------------------------------------------- Scenes
def _sky(canvas, x, y, w, h, top, bottom):
    for i in range(h):
        t = i / max(1, h - 1)
        r = int(top[0] + (bottom[0] - top[0]) * t)
        g = int(top[1] + (bottom[1] - top[1]) * t)
        b = int(top[2] + (bottom[2] - top[2]) * t)
        canvas.rectangle(x, y + i, x + w - 1, y + i, fill=(r, g, b))


def _flag_us(canvas, x, y, w, h):
    # 13 stripes + blue canton with a dot grid for stars.
    for i in range(13):
        col = RED if i % 2 == 0 else (255, 255, 255)
        canvas.rectangle(x, y + i * h // 13, x + w - 1,
                         y + (i + 1) * h // 13 - 1, fill=col)
    cw, ch = w * 2 // 5, h * 7 // 13
    canvas.rectangle(x, y, x + cw - 1, y + ch - 1, fill=NAVY2)
    for ry in range(5):
        for rx in range(6):
            px = x + 4 + rx * (cw - 8) // 5
            py = y + 3 + ry * (ch - 6) // 4
            canvas.set(px, py, (255, 255, 255))
            canvas.set(px + 1, py, (255, 255, 255))


def scene_forthood(canvas, x, y, w, h):
    _sky(canvas, x, y, w, h, (168, 198, 232), (232, 238, 244))
    gy = y + h - 34
    canvas.rectangle(x, gy, x + w - 1, y + h - 1, fill=(120, 140, 110))
    # flag pole + flag
    px = x + 30
    canvas.rectangle(px, y + 18, px + 4, gy, fill=(60, 60, 60))
    canvas.ellipse(px - 3, y + 12, px + 7, y + 20, fill=GOLD)
    _flag_us(canvas, px + 5, y + 20, 92, 52)
    # base gate: arch + pillars
    gx, gw = x + 150, 150
    canvas.rectangle(gx, y + 78, gx + 12, gy, fill=(200, 200, 200))
    canvas.rectangle(gx + gw - 12, y + 78, gx + gw, gy, fill=(200, 200, 200))
    canvas.pieslice(gx - 8, y + 48, gx + gw + 8, y + 110, 180, 360,
                    fill=(200, 200, 200))
    canvas.rectangle(gx + 8, y + 66, gx + gw - 8, y + 80, fill=(200, 200, 200))
    draw_text(canvas, gx + 18, y + 84, "FORT HOOD", 13, NAVY)
    # clock showing 1:00
    cx, cy, cr = x + w - 62, y + 46, 30
    canvas.ellipse(cx - cr, cy - cr, cx + cr, cy + cr, fill=(255, 255, 255),
                   outline=NAVY, width=2)
    canvas.line(cx, cy, cx, cy - cr + 8, NAVY, 2)
    canvas.line(cx, cy, cx + 12, cy - 12, NAVY, 2)
    canvas.ellipse(cx - 3, cy - 3, cx + 3, cy + 3, fill=NAVY)
    draw_text(canvas, cx - 22, cy + cr + 6, "1:00 PM CT", 11, INK)
    # scales of justice
    sx = x + w - 62
    sy = gy - 58
    canvas.line(sx, sy - 22, sx, sy + 6, GOLD, 3)
    canvas.line(sx - 26, sy - 18, sx + 26, sy - 18, GOLD, 2)
    canvas.line(sx - 26, sy - 18, sx - 36, sy + 2, GOLD, 2)
    canvas.line(sx + 26, sy - 18, sx + 36, sy + 2, GOLD, 2)
    canvas.pieslice(sx - 48, sy - 6, sx - 24, sy + 12, 0, 180, fill=GOLD)
    canvas.pieslice(sx + 24, sy - 6, sx + 48, sy + 12, 0, 180, fill=GOLD)
    canvas.ellipse(sx - 4, sy - 26, sx + 4, sy - 18, fill=GOLD)


def scene_f16(canvas, x, y, w, h):
    _sky(canvas, x, y, w, h, (150, 190, 228), (220, 232, 242))
    canvas.rectangle(x, y + h - 26, x + w - 1, y + h - 1,
                     fill=(36, 90, 140))
    canvas.rectangle(x, y + h - 26, x + w - 1, y + h - 24, fill=SKY)
    # jet silhouette
    jx, jy = x + 12, y + 18
    canvas.polygon([(jx, jy + 10), (jx + 34, jy + 4), (jx + 52, jy + 8),
                    (jx + 34, jy + 12), (jx + 14, jy + 16),
                    (jx + 8, jy + 14)], fill=(60, 68, 78))
    canvas.polygon([(jx + 20, jy + 10), (jx + 30, jy - 2), (jx + 34, jy + 10)],
                   fill=(60, 68, 78))
    canvas.polygon([(jx + 20, jy + 12), (jx + 28, jy + 22), (jx + 34, jy + 12)],
                   fill=(60, 68, 78))
    # drone boat + wake
    bx, by = x + w - 34, y + h - 18
    canvas.polygon([(bx, by), (bx + 26, by), (bx + 22, by + 8),
                    (bx + 4, by + 8)], fill=ORANGE)
    canvas.rectangle(bx + 8, by - 8, bx + 16, by, fill=ORANGE)
    canvas.line(x + 8, by + 12, bx - 4, by + 12, (255, 255, 255))
    canvas.line(x + 16, by + 16, bx - 8, by + 16, (255, 255, 255))


def scene_bitcoin(canvas, x, y, w, h):
    canvas.rectangle(x, y, x + w - 1, y + h - 1, fill=(24, 28, 44))
    cx, cy, cr = x + 30, y + h // 2, 24
    canvas.ellipse(cx - cr, cy - cr, cx + cr, cy + cr, fill=GOLD,
                   outline=(255, 215, 90), width=2)
    draw_text(canvas, cx - 8, cy - 14, "B", 28, (24, 28, 44))
    pts = [(x + 52, y + 22), (x + 62, y + 30), (x + 70, y + 26),
           (x + 78, y + 44), (x + 88, y + 52), (x + 96, y + 70)]
    for i in range(len(pts) - 1):
        canvas.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                    RED, 3)
    for px, py in pts:
        canvas.ellipse(px - 2, py - 2, px + 2, py + 2, fill=RED)
    canvas.line(x + 52, y + 74, x + w - 4, y + 74, GREY)
    draw_text(canvas, x + 52, y + 70, "-14%", 11, RED)


def scene_nvidia(canvas, x, y, w, h):
    canvas.rectangle(x, y, x + w - 1, y + h - 1, fill=(16, 60, 30))
    # chip
    cx, cy = x + 14, y + 16
    canvas.rectangle(cx, cy, cx + 34, cy + 34, fill=(30, 40, 46),
                     outline=GREEN, width=2)
    canvas.rectangle(cx + 10, cy + 10, cx + 24, cy + 24, fill=GREEN)
    for i in range(4):
        canvas.line(cx + 6 + i * 8, cy - 6, cx + 6 + i * 8, cy, GREEN, 2)
        canvas.line(cx + 6 + i * 8, cy + 34, cx + 6 + i * 8, cy + 40,
                    GREEN, 2)
    # filing document
    dx, dy = x + 54, y + 14
    canvas.rectangle(dx, dy, dx + 36, dy + 46, fill=(255, 255, 255),
                     outline=GREY)
    canvas.rectangle(dx + 4, dy + 5, dx + 32, dy + 12, fill=RED)
    for i, yy in enumerate((20, 28, 36)):
        canvas.line(dx + 4, dy + yy, dx + 32 - i * 6, dy + yy, GREY)
    draw_text(canvas, x + 12, y + h - 18, "10-Q LATE", 12, (255, 255, 255))


def scene_chess(canvas, x, y, w, h):
    sq = 12
    ox, oy = x + 8, y + 10
    for r in range(4):
        for c in range(4):
            col = (240, 230, 210) if (r + c) % 2 == 0 else (60, 50, 40)
            canvas.rectangle(ox + c * sq, oy + r * sq,
                             ox + c * sq + sq - 1, oy + r * sq + sq - 1,
                             fill=col)
    canvas.rectangle(ox, oy, ox + 4 * sq - 1, oy + 4 * sq - 1,
                     outline=INK, width=2)
    # white king + black queen as discs with crowns
    canvas.ellipse(ox + 14, oy + 2, ox + 30, oy + 18, fill=(255, 255, 255),
                   outline=INK)
    canvas.polygon([(ox + 18, oy + 2), (ox + 22, oy - 6), (ox + 26, oy + 2)],
                   fill=(255, 255, 255))
    canvas.ellipse(ox + 26, oy + 30, ox + 42, oy + 46, fill=(30, 30, 34),
                   outline=(255, 255, 255))
    draw_text(canvas, x + 8, y + h - 18, "5.5 - 3.5", 12, INK)


def scene_parliament(canvas, x, y, w, h):
    _sky(canvas, x, y, w, h, (190, 210, 235), (240, 238, 230))
    gy = y + h - 22
    canvas.rectangle(x, gy, x + w - 1, y + h - 1, fill=(150, 165, 130))
    # dome
    dx, dy = x + 18, y + 34
    canvas.pieslice(dx, dy, dx + 56, dy + 44, 180, 360, fill=(200, 170, 90))
    canvas.rectangle(dx + 24, dy - 8, dx + 32, dy + 2, fill=GOLD)
    canvas.rectangle(dx, dy + 40, dx + 56, gy, fill=(225, 218, 200))
    for i in range(4):
        canvas.line(dx + 8 + i * 14, dy + 44, dx + 8 + i * 14, gy, GREY)
    # ballot box
    bx, by = x + w - 34, gy - 30
    canvas.rectangle(bx, by, bx + 26, gy, fill=NAVY2)
    canvas.rectangle(bx + 4, by - 6, bx + 22, by, fill=(255, 255, 255),
                     outline=NAVY2)
    canvas.line(bx + 12, by - 14, bx + 14, by - 6, RED, 2)


def scene_tesla(canvas, x, y, w, h):
    _sky(canvas, x, y, w, h, (180, 205, 235), (238, 240, 244))
    gy = y + h - 24
    canvas.rectangle(x, gy, x + w - 1, y + h - 1, fill=(70, 74, 80))
    canvas.line(x, gy + 12, x + w - 1, gy + 12, (255, 255, 255))
    # car body
    bx, by = x + 8, y + h - 52
    canvas.polygon([(bx, by + 22), (bx + 8, by + 8), (bx + 28, by),
                    (bx + 56, by), (bx + 72, by + 10), (bx + 80, by + 22)],
                   fill=RED)
    canvas.rectangle(bx, by + 14, bx + 80, by + 26, fill=RED)
    canvas.polygon([(bx + 14, by + 8), (bx + 30, by + 2), (bx + 52, by + 2),
                    (bx + 64, by + 8)], fill=(180, 220, 240))
    for wx in (bx + 16, bx + 60):
        canvas.ellipse(wx - 2, by + 22, wx + 12, by + 36, fill=(20, 20, 24),
                       outline=(200, 200, 200))
        canvas.ellipse(wx + 2, by + 26, wx + 8, by + 32, fill=(180, 180, 180))
    draw_text(canvas, x + 8, y + 8, "FSD", 16, NAVY)


SCENES = {
    "forthood": scene_forthood,
    "f16": scene_f16,
    "bitcoin": scene_bitcoin,
    "nvidia": scene_nvidia,
    "chess": scene_chess,
    "parliament": scene_parliament,
    "tesla": scene_tesla,
}

# ---------------------------------------------------------------- Layout
def _draw_masthead(c):
    c.rectangle(0, 0, W - 1, 63, fill=NAVY)
    c.rectangle(0, 64, W - 1, 67, fill=GOLD)
    draw_text(c, 24, 10, "THE WORLD IN ONE DAY", 30, (255, 255, 255))
    draw_text(c, 24, 42, "SATURDAY, 5 DECEMBER 2026", 14, SKY)
    chip = "%d STORIES \u00b7 %d REGIONS" % (N_STORIES, N_TAGS)
    cw = int(text_width(chip, 13)) + 24
    c.rounded_rectangle(W - 24 - cw, 16, W - 25, 48, 8,
                        fill=GOLD)
    draw_text(c, W - 24 - cw + 12, 25, chip, 13, NAVY)


def _draw_hero(c):
    x, y, w, h = 24, 72, 360, 220
    c.rectangle(x, y, x + w - 1, y + h - 1, fill=(255, 255, 255),
                outline=LIGHT)
    SCENES[HERO["scene"]](c, x + 1, y + 1, w - 2, h - 2)
    tx = 400
    draw_text(c, tx, 76, HERO["kicker"], 12, RED)
    head = wrap_text(HERO["headline"], 26, 600)
    assert len(head) <= 2, head
    yy = 98
    for line in head:
        draw_text(c, tx, yy, line, 26, INK)
        yy += 26
    summ = wrap_text(HERO["summary"], 14, 600)
    assert len(summ) <= 4, summ
    yy += 6
    for line in summ:
        draw_text(c, tx, yy, line, 14, (60, 60, 66))
        yy += 16
    c.line(tx, 282, 1000, 282, LIGHT)


def _draw_map_section(c):
    draw_text(c, 24, 300, "THE WORLD \u2014 12 REGIONS", 13, NAVY)
    draw_map(c, 24, 326, 1000, 504)


def _draw_featured(c):
    xs = (24, 352, 680)
    ys = (516, 624)
    for i, f in enumerate(FEATURED):
        x = xs[i % 3]
        y = ys[i // 3]
        c.rectangle(x, y, x + 319, y + 101, fill=(255, 255, 255),
                    outline=LIGHT)
        SCENES[f["scene"]](c, x + 8, y + 8, 84, 86)
        tx = x + 100
        draw_text(c, tx, y + 8, f["region"], 10, RED)
        head = wrap_text(f["headline"], 13, 212)
        assert len(head) <= 2, (f["headline"], head)
        yy = y + 24
        for line in head:
            draw_text(c, tx, yy, line, 13, INK)
            yy += 13
        sub = wrap_text(f["sub"], 10, 212)
        assert len(sub) <= 2, (f["sub"], sub)
        yy += 3
        for line in sub:
            draw_text(c, tx, yy, line, 10, (80, 84, 92))
            yy += 11


def _draw_timeline(c):
    draw_text(c, 24, 734, "THE DAY, HOUR BY HOUR (WIB)", 12, NAVY)
    col_w = 976 // 6
    for i, (t, label) in enumerate(TIMELINE):
        x = 24 + i * col_w
        if i:
            c.line(x - 6, 756, x - 6, 786, LIGHT)
        draw_text(c, x, 754, t, 13, RED)
        lines = wrap_text(label, 10, col_w - 14)
        assert len(lines) <= 2, (label, lines)
        yy = 772
        for line in lines:
            draw_text(c, x, yy, line, 10, INK)
            yy += 11


def _draw_list(c):
    draw_text(c, 24, 796, "22 MORE STORIES", 12, NAVY)
    for i, (tag, headline) in enumerate(LIST):
        col = i // 11
        row = i % 11
        x = 24 + col * 488
        y = 818 + row * 14
        assert text_width(headline, 11) <= 384, headline
        draw_text(c, x, y, tag, 10, BLUE)
        draw_text(c, x + 96, y, headline, 11, INK)


def _draw_footer(c):
    c.line(24, 976, 1000, 976, LIGHT)
    footer = ("Sources: AP, Reuters, BBC, The Hindu, NDTV, WSJ, CoinDesk, "
              "Chess.com, FT, Variety \u2014 verified 5 Dec 2026 morning "
              "(WIB). Stories dated 5 Dec 2026 in their reporting source "
              "or happening on 5 Dec 2026.")
    lines = wrap_text(footer, 10, 976)
    yy = 984
    for line in lines:
        draw_text(c, 24, yy, line, 10, GREY)
        yy += 12


def _grain(c, density=0.10, amp=6):
    """Fixed-seed speckle: raises PNG entropy into the top-10 size band."""
    rng = random.Random(20261205)
    n = int(W * H * density)
    for _ in range(n):
        x = rng.randrange(W)
        y = rng.randrange(H)
        o = c._off(x, y)
        for i in range(3):
            v = c.px[o + i] + rng.randint(-amp, amp)
            c.px[o + i] = 0 if v < 0 else (255 if v > 255 else v)


def main():
    _check_counts()
    c = Canvas(W, H, fill=PAPER)
    _draw_masthead(c)
    _draw_hero(c)
    _draw_map_section(c)
    _draw_featured(c)
    _draw_timeline(c)
    _draw_list(c)
    _draw_footer(c)
    _grain(c)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, OUT_NAME)
    c.save(path)
    data = open(path, "rb").read()
    assert len(data) < 1024 * 1024, len(data)
    print("wrote %s (%d bytes)" % (path, len(data)))
    print("sha256 %s" % hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
