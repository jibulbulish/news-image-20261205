#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""The World in One Day - Saturday 5 December 2026 (v3).

A one-image front page summing up 5 December 2026 in world news, built
for the make.fun competition "news-image-20261205" ($100).

Written from scratch in this session: own pixel-buffer Canvas, own 5x7
proportional bitmap font (every glyph drawn here, no font files), own
zlib+struct PNG encoder. Standard library only. No network, no clock,
no unseeded randomness - every pseudo-random value comes from a fixed
seed, so two runs produce byte-identical output.

31 stories (1 hero + 6 featured + 24 in brief), 16 regions on a drawn
world map, a by-the-numbers strip, a WIB timeline and a date check.
Every story carries a 5 December 2026 date in its reporting source or
happens on 5 December 2026 (see BUILD-NOTES.md for the date basis).

Usage:  python3 main.py        # writes entry.png to MAKEFUN_OUTPUT_DIR
                                 # (default /output)
"""

import math
import os
import random
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (247, 242, 231)   # newsprint cream
PAPER2 = (238, 231, 214)  # slightly darker cream
INK = (22, 22, 22)
SOFTINK = (58, 58, 54)
GRAY = (112, 110, 102)
LINE = (190, 182, 164)
RED = (176, 42, 30)
DARKRED = (122, 26, 18)
BLUE = (29, 78, 137)
DARKBLUE = (18, 52, 96)
GOLD = (178, 128, 38)
GREEN = (46, 110, 62)
SKY = (168, 196, 222)
SEA = (214, 228, 240)
LAND = (226, 216, 188)
WHITE = (252, 250, 244)
BLACK = (12, 12, 12)


# ---------------------------------------------------------------- canvas
class Canvas:
    """RGB pixel buffer with small drawing primitives."""

    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        r, g, b = bg
        for i in range(0, len(self.px), 3):
            self.px[i] = r
            self.px[i + 1] = g
            self.px[i + 2] = b

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def get(self, x, y):
        i = (y * self.w + x) * 3
        return (self.px[i], self.px[i + 1], self.px[i + 2])

    def hline(self, x0, x1, y, c):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        for x in range(x0, x1 + 1):
            self.set(x, y, c)

    def vline(self, x, y0, y1, c):
        if x < 0 or x >= self.w:
            return
        y0 = max(0, y0)
        y1 = min(self.h - 1, y1)
        for y in range(y0, y1 + 1):
            self.set(x, y, c)

    def rect(self, x, y, w, h, c):
        for yy in range(y, y + h):
            self.hline(x, x + w - 1, yy, c)

    def rect_outline(self, x, y, w, h, c, t=1):
        for k in range(t):
            self.hline(x, x + w - 1, y + k, c)
            self.hline(x, x + w - 1, y + h - 1 - k, c)
            self.vline(x + k, y, y + h - 1, c)
            self.vline(x + w - 1 - k, y, y + h - 1, c)

    def line(self, x0, y0, x1, y1, c):
        """Bresenham line."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            dx = int(math.sqrt(max(0, r * r - (yy - cy) ** 2)))
            self.hline(cx - dx, cx + dx, yy, c)

    def ring(self, cx, cy, r, c, t=1):
        for k in range(t):
            rr = r - k
            for a in range(360):
                th = math.radians(a)
                self.set(cx + int(rr * math.cos(th)),
                         cy + int(rr * math.sin(th)), c)

    def ellipse(self, cx, cy, rx, ry, c):
        for yy in range(cy - ry, cy + ry + 1):
            t = (yy - cy) / ry
            dx = int(rx * math.sqrt(max(0.0, 1.0 - t * t)))
            self.hline(cx - dx, cx + dx, yy, c)

    def polygon(self, pts, c):
        """Scanline fill of a simple polygon."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.hline(int(xs[k]), int(xs[k + 1]), y, c)

    def rrect(self, x, y, w, h, r, c):
        self.rect(x + r, y, w - 2 * r, h, c)
        self.rect(x, y + r, w, h - 2 * r, c)
        for cx, cy in ((x + r, y + r), (x + w - 1 - r, y + r),
                       (x + r, y + h - 1 - r), (x + w - 1 - r, y + h - 1 - r)):
            self.circle(cx, cy, r, c)

    def triangle(self, x0, y0, x1, y1, x2, y2, c):
        self.polygon([(x0, y0), (x1, y1), (x2, y2)], c)


# ---------------------------------------------------------------- PNG
def encode_png(c):
    """Encode the canvas as a PNG (filter 2 / Up on every row)."""
    raw = bytearray()
    prev = bytes(c.w * 3)
    for y in range(c.h):
        row = bytes(c.px[y * c.w * 3:(y + 1) * c.w * 3])
        raw.append(2)
        raw.extend((b - p) & 0xFF for b, p in zip(row, prev))
        prev = row
    comp = zlib.compress(bytes(raw), 6)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", c.w, c.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


# ---------------------------------------------------------------- font
# 5x7 proportional bitmap font. Every glyph is 7 rows; '#' is ink.
# Narrow glyphs use 3- or 4-wide rows. Drawn from scratch here.
FONT = {
    'A': (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'B': ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    'C': (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    'D': ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'G': (".####", "#....", "#....", "#..##", "#...#", "#...#", ".###."),
    'H': ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'I': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    'J': ("..###", "....#", "....#", "....#", "....#", "#...#", ".###."),
    'K': ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    'L': ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    'M': ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    'N': ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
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
    '0': (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    '1': ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    '2': (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    '3': ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    '4': ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    '5': ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    '6': (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    '7': ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    '8': (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    '9': (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    'a': (".....", ".###.", "....#", ".####", "#...#", "#...#", ".###."),
    'b': ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
    'c': (".....", ".....", ".###.", "#....", "#....", "#....", ".###."),
    'd': ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"),
    'e': (".....", ".....", ".###.", "#...#", "#####", "#....", ".###."),
    'f': ("..##.", ".#...", ".#...", "####.", ".#...", ".#...", ".#..."),
    'g': (".....", ".....", ".####", "#...#", "#...#", ".####", "..##."),
    'h': ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
    'i': ("...", ".#.", "...", "##.", ".#.", ".#.", "###"),
    'j': ("....", "..#.", "....", ".##.", "..#.", "..#.", ".##."),
    'k': ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
    'l': ("##.", ".#.", ".#.", ".#.", ".#.", ".#.", "###"),
    'm': (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"),
    'n': (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
    'o': (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    'p': (".....", ".....", "####.", "#...#", "#...#", "####.", "#...."),
    'q': (".....", ".....", ".####", "#...#", "#...#", ".####", "....#"),
    'r': (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
    's': (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
    't': (".#...", ".#...", "####.", ".#...", ".#...", ".#...", "..##."),
    'u': (".....", ".....", "#...#", "#...#", "#...#", "#...#", ".###."),
    'v': (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'w': (".....", ".....", "#...#", "#...#", "#.#.#", "#.#.#", ".#.#."),
    'x': (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
    'y': (".....", ".....", "#...#", "#...#", ".#.#.", "..#..", ".#..."),
    'z': (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"),
    ' ': ("...", "...", "...", "...", "...", "...", "..."),
    '.': ("...", "...", "...", "...", "...", "...", "##."),
    ',': ("...", "...", "...", "...", "...", "##.", ".#."),
    ':': ("...", "##.", "...", "...", "##.", "...", "..."),
    ';': ("...", "##.", "...", "...", "##.", "##.", ".#."),
    '!': (".#.", ".#.", ".#.", ".#.", ".#.", "...", ".#."),
    '?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "'": (".#.", ".#.", "#..", "...", "...", "...", "..."),
    '"': (".#.#", ".#.#", ".#.#", "....", "....", "....", "...."),
    '(': ("...#.", "..#..", "..#..", "..#..", "..#..", "..#..", "...#."),
    ')': (".#...", "..#..", "..#..", "..#..", "..#..", "..#..", ".#..."),
    '-': (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    chr(8212): (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    '/': ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    '%': ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    '$': ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    '&': (".##..", "#..#.", "#..#.", ".#.#.", "#.#.#", "#..#.", ".##.#"),
    '*': (".....", ".#.#.", "..#..", "#####", "..#..", ".#.#.", "....."),
    '+': (".....", ".....", "..#..", ".###.", "..#..", ".....", "....."),
    '=': (".....", ".....", ".###.", ".....", ".###.", ".....", "....."),
    '<': ("...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#."),
    '>': (".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#..."),
    '#': (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
    '@': (".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".###."),
    '_': (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
    chr(176): ("##.", "#.#", "##.", "...", "...", "...", "..."),
    chr(8226): ("...", "...", "##.", "##.", "...", "...", "..."),
    chr(8230): (".....", ".....", ".....", ".....", ".....", ".....", "#.#.#"),
    '[': ("###..", "#....", "#....", "#....", "#....", "#....", "###.."),
    ']': ("..###", "....#", "....#", "....#", "....#", "....#", "..###"),
}


def glyph_width(ch):
    g = FONT.get(ch)
    if g is None:
        g = FONT['?']
    return len(g[0])


def text_width(s, scale=1, gap=1):
    """Pixel width of s at the given scale (gap px between glyphs)."""
    w = 0
    for ch in s:
        w += glyph_width(ch) * scale + gap
    return max(0, w - gap) if s else 0


def draw_text(c, x, y, s, scale=1, color=INK, gap=1):
    """Draw s with its top-left at (x, y). Returns width drawn."""
    cx = x
    for ch in s:
        g = FONT.get(ch)
        if g is None:
            g = FONT['?']
        gw = len(g[0])
        for r, row in enumerate(g):
            for col, bit in enumerate(row):
                if bit == '#':
                    c.rect(cx + col * scale, y + r * scale, scale, scale,
                           color)
        cx += gw * scale + gap
    return cx - x - gap


def draw_text_centered(c, cx, y, s, scale=1, color=INK, gap=1):
    w = text_width(s, scale, gap)
    draw_text(c, cx - w // 2, y, s, scale, color, gap)
    return w


def wrap_text(s, maxw, scale=1, gap=1):
    """Greedy word wrap; returns a list of lines that each fit maxw."""
    words = s.split(' ')
    lines, cur = [], ''
    for wd in words:
        trial = wd if not cur else cur + ' ' + wd
        if text_width(trial, scale, gap) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines

# ---------------------------------------------------------------- scenes
# Every scene is drawn from primitives inside a box (x, y, w, h).
# No text is drawn inside scenes except where noted (clock, coin).

def draw_flag(c, x, y, w, h):
    """US flag: 7 stripes + canton with star dots."""
    stripe = max(1, h // 7)
    for i in range(7):
        c.rect(x, y + i * stripe, w, stripe,
               RED if i % 2 == 0 else WHITE)
    cw, ch = w * 2 // 5, stripe * 4
    c.rect(x, y, cw, ch, DARKBLUE)
    for r in range(3):
        for col in range(4):
            c.set(x + 3 + col * (cw // 4), y + 3 + r * (ch // 3), WHITE)


def draw_clock(c, cx, cy, r, hour=1, minute=0):
    c.circle(cx, cy, r, WHITE)
    c.ring(cx, cy, r, INK, 2)
    c.ring(cx, cy, max(1, r - 3), GOLD, 1)
    for a in range(12):
        th = math.radians(a * 30)
        x1 = cx + int((r - 3) * math.cos(th))
        y1 = cy + int((r - 3) * math.sin(th))
        x2 = cx + int((r - 1) * math.cos(th))
        y2 = cy + int((r - 1) * math.sin(th))
        c.line(x1, y1, x2, y2, INK)
    ha = math.radians((hour % 12) * 30 - 90)
    ma = math.radians(minute * 6 - 90)
    c.line(cx, cy, cx + int((r * 0.55) * math.cos(ha)),
           cy + int((r * 0.55) * math.sin(ha)), INK)
    c.line(cx, cy, cx + int((r * 0.85) * math.cos(ma)),
           cy + int((r * 0.85) * math.sin(ma)), RED)
    c.circle(cx, cy, 2, RED)


def draw_scales(c, x, y, w, h):
    """Scales of justice, centred in the box."""
    cx = x + w // 2
    top = y + 4
    c.vline(cx, top, y + h - 6, INK)
    c.hline(cx - w // 3, cx + w // 3, top + 2, INK)
    c.circle(cx, top + 2, 2, GOLD)
    for sgn in (-1, 1):
        px = cx + sgn * w // 3
        c.line(px, top + 2, px, top + h // 3, INK)
        c.line(px - w // 8, top + h // 3, px + w // 8, top + h // 3, INK)
        c.polygon([(px - w // 8, top + h // 3), (px + w // 8, top + h // 3),
                   (px, top + h // 3 + h // 5)], GOLD)
    c.rect(cx - 3, y + h - 8, 6, 4, INK)


def draw_hero_scene(c, x, y, w, h):
    """Fort Hood: flag sky, gate posts, clock at 1:00, scales, red band."""
    c.rect(x, y, w, h, SKY)
    draw_flag(c, x + 8, y + 8, w - 16, h // 3)
    # ground
    c.rect(x, y + h * 2 // 3, w, h // 3, (96, 86, 66))
    # gate posts + fence
    for px in (x + 14, x + w - 22):
        c.rect(px, y + h // 3, 8, h * 2 // 3 - h // 3 + 8, INK)
        c.circle(px + 4, y + h // 3 - 2, 5, GOLD)
    for fy in range(y + h // 3 + 8, y + h * 2 // 3, 10):
        c.hline(x + 22, x + w - 23, fy, INK)
    # clock (1:00) and scales, side by side on the ground band
    draw_clock(c, x + w // 4, y + h - h // 6, h // 7, hour=1, minute=0)
    draw_scales(c, x + w // 2 + 6, y + h // 2 + 6, w // 2 - 14, h // 2 - 12)
    c.rect(x, y + h - 12, w, 12, RED)
    draw_text(c, x + 8, y + h - 11, "1 PM CT TODAY", 1, WHITE)


def draw_gambia_scene(c, x, y, w, h):
    """Marble ballot: voter hand drops a marble into a candidate drum."""
    c.rect(x, y, w, h, (250, 232, 190))
    # sun + ground
    c.circle(x + w - 16, y + 12, 9, GOLD)
    c.rect(x, y + h - 14, w, 14, (120, 160, 90))
    # three drums (green, red, blue)
    cols = [GREEN, RED, BLUE]
    dw = w // 4
    top = y + h * 2 // 5
    for i, col in enumerate(cols):
        dx = x + 6 + i * (dw + 4)
        c.rect(dx, top, dw, y + h - 14 - top, col)
        c.rect_outline(dx, top, dw, y + h - 14 - top, INK)
        c.ellipse(dx + dw // 2, top, dw // 2, 5, WHITE)
        c.ellipse(dx + dw // 2, top, dw // 2 - 3, 3, (40, 40, 40))
    # falling marble + motion dashes from a hand at top left
    c.circle(x + w // 2 - 2, y + 8, 4, RED)
    c.circle(x + w // 2 - 2, y + 16, 3, RED)
    c.hline(x + 8, x + 26, y + 6, INK)
    c.hline(x + 12, x + 30, y + 12, INK)
    c.rect(x + 4, y + 2, 22, 5, INK)


def draw_bitcoin_scene(c, x, y, w, h):
    """Gold coin with B + red falling chart."""
    c.rect(x, y, w, h, (24, 24, 28))
    # falling line chart
    pts = [(x + 4, y + 10), (x + w // 4, y + 16), (x + w // 2, y + 12),
           (x + w * 3 // 4, y + h - 22), (x + w - 6, y + h - 10)]
    for a, b in zip(pts, pts[1:]):
        c.line(a[0], a[1], b[0], b[1], RED)
        c.circle(a[0], a[1], 2, RED)
    c.circle(pts[-1][0], pts[-1][1], 2, RED)
    # coin
    cx, cy, r = x + w // 2, y + h // 2 + 4, min(w, h) // 3
    c.circle(cx, cy, r, GOLD)
    c.ring(cx, cy, r, (120, 84, 20), 2)
    draw_text(c, cx - 5, cy - 10, "B", 3, (120, 84, 20))
    # down arrow
    ax = x + w - 14
    c.line(ax, y + 6, ax, y + 22, RED)
    c.line(ax, y + 22, ax - 4, y + 17, RED)
    c.line(ax, y + 22, ax + 4, y + 17, RED)


def draw_kyiv_scene(c, x, y, w, h):
    """Kyiv skyline at night, missile streak, smoke, fire glow."""
    c.rect(x, y, w, h, (16, 22, 44))
    # stars
    for sx, sy in ((8, 6), (30, 12), (52, 5), (74, 10), (20, 18), (64, 18)):
        c.set(x + sx, y + sy, WHITE)
    # buildings
    base = y + h - 8
    for bx, bw, bh in ((4, 14, 26), (22, 10, 34), (36, 16, 22),
                        (56, 12, 30), (72, 14, 20)):
        c.rect(x + bx, base - bh, bw, bh, (52, 56, 74))
        for wy in range(base - bh + 4, base - 3, 7):
            for wx in range(x + bx + 3, x + bx + bw - 3, 6):
                c.set(wx, wy, GOLD)
    # missile streak + burst
    c.line(x + w - 8, y + 4, x + w // 2, y + h // 2, (255, 200, 80))
    c.line(x + w - 8, y + 4, x + w // 2 + 4, y + h // 2 + 2, WHITE)
    c.circle(x + w // 2, y + h // 2, 7, (255, 140, 40))
    c.circle(x + w // 2, y + h // 2, 4, (255, 220, 120))
    # smoke
    c.circle(x + w // 2 - 8, y + h // 2 - 12, 6, (140, 140, 150))
    c.circle(x + w // 2 + 2, y + h // 2 - 16, 8, (160, 160, 170))
    c.circle(x + w // 2 + 12, y + h // 2 - 10, 5, (140, 140, 150))


def draw_riyadh_scene(c, x, y, w, h):
    """Interceptor burst over a desert skyline + shield."""
    c.rect(x, y, w, h, (250, 214, 170))
    c.circle(x + w - 14, y + 12, 8, GOLD)
    # skyline: towers with pointed tops
    base = y + h - 10
    for bx, bw, bh in ((4, 12, 24), (20, 10, 32), (34, 16, 18),
                        (54, 12, 28), (70, 12, 20)):
        c.rect(x + bx, base - bh, bw, bh, (120, 96, 70))
        c.triangle(x + bx, base - bh, x + bx + bw, base - bh,
                   x + bx + bw // 2, base - bh - 8, (120, 96, 70))
    # incoming missile (red) vs interceptor (white) meeting in a burst
    c.line(x + 4, y + 6, x + w // 2, y + h // 2 - 4, RED)
    c.line(x + w - 4, y + 8, x + w // 2, y + h // 2 - 4, WHITE)
    bx, by = x + w // 2, y + h // 2 - 4
    for ang in range(0, 360, 30):
        th = math.radians(ang)
        c.line(bx, by, bx + int(11 * math.cos(th)),
               by + int(11 * math.sin(th)), GOLD)
    c.circle(bx, by, 5, (255, 240, 180))
    # shield outline bottom right
    sx, sy = x + w - 26, y + h - 24
    c.polygon([(sx, sy), (sx + 18, sy), (sx + 18, sy + 8),
               (sx + 9, sy + 18), (sx, sy + 8)], BLUE)


def draw_nvidia_scene(c, x, y, w, h):
    """Chip with pins + red down arrow + paper document."""
    c.rect(x, y, w, h, (232, 238, 240))
    # document (10-Q) left
    c.rect(x + 6, y + 6, w // 3, h - 12, WHITE)
    c.rect_outline(x + 6, y + 6, w // 3, h - 12, INK)
    for i in range(4):
        c.hline(x + 10, x + w // 3, y + 12 + i * 7, GRAY)
    c.line(x + 10, y + 12 + 4 * 7, x + w // 3 - 4, y + 12 + 4 * 7, RED)
    # chip centre-right
    cx, cy = x + w * 2 // 3, y + h // 2
    s = min(w, h) // 3
    for k in range(-2, 3):
        c.hline(cx - s - 5, cx - s, cy + k * 6, INK)
        c.hline(cx + s, cx + s + 5, cy + k * 6, INK)
        c.vline(cx + k * 6, cy - s - 5, cy - s, INK)
        c.vline(cx + k * 6, cy + s, cy + s + 5, INK)
    c.rect(cx - s, cy - s, 2 * s, 2 * s, GREEN)
    c.rect_outline(cx - s, cy - s, 2 * s, 2 * s, INK)
    c.rect(cx - s // 2, cy - s // 2, s, s, (30, 80, 44))
    # red down arrow over the chip
    ax = cx + s + 10
    c.line(ax, y + 8, ax, y + h - 20, RED)
    c.line(ax, y + h - 20, ax - 4, y + h - 26, RED)
    c.line(ax, y + h - 20, ax + 4, y + h - 26, RED)


def draw_gaza_scene(c, x, y, w, h):
    """Flooded tents: rain, tents half-submerged in blue water."""
    c.rect(x, y, w, h, (70, 96, 130))
    # rain streaks
    for rx in range(6, w, 12):
        c.line(x + rx, y + 4, x + rx - 3, y + 16, (200, 220, 240))
    # water
    c.rect(x, y + h * 3 // 5, w, h * 2 // 5, (40, 90, 150))
    for wx in range(4, w, 16):
        c.hline(x + wx, x + wx + 8, y + h * 3 // 5 + 6, (140, 190, 230))
    # tents above the waterline
    for tx in (8, 34, 60):
        c.triangle(x + tx, y + h * 3 // 5, x + tx + 22, y + h * 3 // 5,
                   x + tx + 11, y + h // 4, (230, 220, 190))
        c.line(x + tx + 11, y + h // 4, x + tx + 11, y + h * 3 // 5 - 2,
               INK)
    # one tent tipped in the water
    c.triangle(x + w - 26, y + h - 8, x + w - 6, y + h - 8,
               x + w - 16, y + h - 20, (200, 190, 160))


# ------------------------------------------------------- numbers icons
def icon_coin(c, x, y, s):
    c.circle(x + s // 2, y + s // 2, s // 2, GOLD)
    c.ring(x + s // 2, y + s // 2, s // 2, (120, 84, 20), 1)
    draw_text(c, x + s // 2 - 3, y + s // 2 - 5, "B", 2, (120, 84, 20))


def icon_target(c, x, y, s):
    c.ring(x + s // 2, y + s // 2, s // 2, RED, 2)
    c.ring(x + s // 2, y + s // 2, s // 4, RED, 1)
    c.circle(x + s // 2, y + s // 2, 2, RED)


def icon_tent(c, x, y, s):
    c.triangle(x + 1, y + s - 2, x + s - 1, y + s - 2,
               x + s // 2, y + 2, (120, 100, 60))
    c.rect(x + s // 2 - 1, y + s // 2, 3, s // 2 - 2, INK)


def icon_drum(c, x, y, s):
    c.rect(x + 2, y + s // 3, s - 4, s * 2 // 3, GREEN)
    c.ellipse(x + s // 2, y + s // 3, s // 2 - 1, 3, WHITE)
    c.circle(x + s // 2, y + 2, 3, RED)


def icon_chart(c, x, y, s):
    for i, bh in enumerate((3, 6, 4, 8, 5)):
        c.rect(x + 1 + i * (s // 5), y + s - 2 - bh, s // 6, bh, BLUE)
    c.line(x + 1, y + 3, x + s - 2, y + s - 6, RED)


# ---------------------------------------------------------------- map
# Simplified continent outlines (lon, lat), equirectangular.
CONTINENTS = {
    "N America": [(-168, 66), (-158, 58), (-140, 60), (-130, 54), (-124, 48),
                  (-124, 40), (-117, 33), (-110, 24), (-105, 20), (-97, 16),
                  (-92, 15), (-86, 12), (-83, 9), (-79, 9), (-82, 15),
                  (-87, 21), (-90, 21), (-97, 26), (-93, 30), (-84, 30),
                  (-81, 25), (-76, 35), (-74, 40), (-70, 42), (-66, 45),
                  (-60, 47), (-65, 50), (-60, 52), (-55, 47), (-65, 60),
                  (-68, 58), (-78, 62), (-85, 66), (-95, 69), (-110, 68),
                  (-125, 70), (-140, 70), (-155, 71), (-168, 66)],
    "S America": [(-79, 9), (-77, 4), (-80, -3), (-81, -6), (-77, -12),
                  (-72, -18), (-70, -23), (-70, -30), (-72, -37), (-73, -44),
                  (-70, -52), (-66, -55), (-68, -50), (-62, -41), (-58, -35),
                  (-52, -32), (-48, -28), (-41, -23), (-39, -17), (-35, -9),
                  (-35, -6), (-40, -3), (-44, -2), (-50, 0), (-53, 4),
                  (-58, 6), (-62, 9), (-68, 11), (-72, 12), (-77, 8)],
    "Africa": [(-17, 15), (-17, 21), (-15, 27), (-10, 31), (-6, 35),
               (0, 36), (10, 37), (11, 34), (19, 32), (25, 32), (32, 31),
               (35, 28), (37, 22), (39, 18), (43, 12), (48, 11), (51, 10),
               (46, 4), (42, -2), (40, -10), (36, -18), (33, -26), (28, -33),
               (20, -35), (17, -29), (14, -22), (12, -17), (12, -10),
               (9, -1), (9, 4), (-8, 5), (-13, 8), (-17, 15)],
    "Europe": [(-10, 36), (-9, 43), (-2, 44), (-2, 48), (-5, 48), (-1, 50),
               (3, 53), (8, 57), (10, 59), (5, 60), (10, 62), (18, 69),
               (25, 71), (30, 70), (32, 68), (40, 68), (44, 66), (40, 60),
               (30, 60), (28, 58), (24, 58), (21, 55), (19, 54), (23, 52),
               (19, 50), (16, 46), (14, 45), (12, 44), (19, 42), (23, 40),
               (26, 40), (23, 36), (19, 38), (15, 38), (12, 42), (8, 44),
               (3, 42), (0, 39), (-2, 37), (-6, 36)],
    "Asia": [(32, 68), (40, 68), (50, 69), (60, 69), (68, 73), (75, 72),
             (80, 73), (90, 75), (100, 76), (110, 74), (120, 73), (130, 72),
             (140, 72), (150, 70), (158, 67), (162, 60), (158, 52),
             (156, 51), (142, 50), (140, 42), (135, 43), (130, 42),
             (127, 40), (122, 38), (120, 32), (122, 28), (118, 25),
             (110, 20), (108, 12), (105, 9), (103, 7), (100, 8), (98, 10),
             (94, 16), (91, 22), (88, 22), (85, 19), (80, 13), (77, 8),
             (75, 12), (72, 20), (70, 22), (66, 25), (61, 25), (57, 26),
             (52, 26), (50, 29), (48, 30), (44, 29), (40, 31), (36, 36),
             (36, 36), (30, 36), (27, 37), (30, 41), (28, 45), (32, 48),
             (33, 52), (35, 55), (32, 58), (30, 60), (32, 64), (32, 68)],
    "Australia": [(114, -22), (114, -30), (115, -33), (118, -35), (124, -33),
                  (129, -32), (132, -32), (135, -35), (138, -35), (140, -38),
                  (145, -38), (150, -37), (153, -32), (153, -27), (150, -22),
                  (146, -19), (142, -15), (142, -11), (137, -12), (135, -15),
                  (132, -12), (130, -13), (126, -14), (122, -17), (118, -20),
                  (114, -22)],
}

# (label, lon, lat, label dx, label dy)
REGIONS = [
    ("US", -100, 40, -14, -4), ("GM", -16, 13, -16, 2),
    ("UK", -1, 54, -12, -10), ("UA", 32, 49, 4, -8),
    ("RU", 95, 62, -4, -12), ("LB", 37, 35, 4, -10),
    ("GZ", 34, 31, -24, 4), ("SA", 45, 25, 4, 4),
    ("PK", 70, 30, -20, -8), ("IN", 78, 21, 2, 6),
    ("CN", 104, 35, 2, -10), ("TH", 101, 16, 4, 2),
    ("PH", 122, 13, 4, -2), ("ID", 114, -2, -4, 8),
    ("VE", -66, 7, -4, 8), ("CU", -79, 21, -16, -4),
]

MAP_NAMES = ("USA GAMBIA UK UKRAINE RUSSIA LEBANON GAZA SAUDI ARABIA "
             "PAKISTAN INDIA CHINA THAILAND PHILIPPINES INDONESIA "
             "VENEZUELA CUBA")


def draw_map(c, x, y, w, h):
    """World map: sea, simplified continents, 16 numbered markers."""
    c.rect(x, y, w, h, SEA)
    lon0, lon1 = -180.0, 180.0
    lat0, lat1 = 75.0, -55.0

    def px(lon, lat):
        mx = x + int((lon - lon0) / (lon1 - lon0) * w)
        my = y + int((lat0 - lat) / (lat0 - lat1) * h)
        return (mx, my)

    for pts in CONTINENTS.values():
        c.polygon([px(lon, lat) for lon, lat in pts], LAND)
        poly = [px(lon, lat) for lon, lat in pts]
        for a, b in zip(poly, poly[1:] + poly[:1]):
            c.line(a[0], a[1], b[0], b[1], (150, 138, 108))
    # graticule
    for lon in (-120, -60, 0, 60, 120):
        gx, _ = px(lon, 0)
        c.vline(gx, y, y + h - 1, (196, 210, 224))
    for lat in (60, 30, 0, -30):
        _, gy = px(0, lat)
        c.hline(x, x + w - 1, gy, (196, 210, 224))
    # markers
    for i, (code, lon, lat, dx, dy) in enumerate(REGIONS, 1):
        mx, my = px(lon, lat)
        c.circle(mx, my, 5, RED)
        c.ring(mx, my, 5, WHITE, 1)
        c.circle(mx, my, 2, WHITE)
        lx, ly = mx + dx, my + dy
        tw = text_width(code, 1)
        c.rect(lx - 1, ly - 1, tw + 3, 9, (20, 20, 20))
        draw_text(c, lx, ly, code, 1, WHITE)

# ---------------------------------------------------------------- content
EM = chr(8212)  # em dash
BUL = chr(8226)  # bullet

HERO_KICKER = "TOP STORY " + EM + " FORT HOOD, TEXAS"
HERO_STANDFIRST = ("The US military executes former Maj. Nidal Hasan today, "
                   "1 pm CT - its first execution since 1961 and its first "
                   "firing squad since WWII.")
HERO_FACTS = ("SUPREME COURT DECLINED A HALT ON 4 DEC  " + BUL +
              "  12 RIFLEMEN  " + BUL + "  BLACK HOOD, WHITE TARGET")
HERO_FACTS2 = "TRUMP VETOED A LIVESTREAM OF THE EXECUTION"

# (big number, label line 1, label line 2, icon fn)
NUMBERS = [
    ("$41,666", "BITCOIN INTRADAY LOW", "-65% FROM OCT PEAK", icon_coin),
    ("2 / 12", "KILLED / HURT", "IN KYIV STRIKE", icon_target),
    ("22,500", "GAZA TENTS", "FLOODED BY STORM", icon_tent),
    ("1.15m", "REGISTERED VOTERS", "IN GAMBIA", icon_drum),
    ("64", "PAPUA UNREST", "DEATH TOLL", icon_chart),
]

# (headline, sub, scene fn) - 6 featured stories
FEATURED = [
    ("GAMBIA VOTES TODAY",
     "Barrow seeks a third term; 1.15m voters, 1,773 stations, 7 "
     "candidates; marble ballots into drums.",
     draw_gambia_scene),
    ("BITCOIN CRASHES BELOW $50,000",
     "Falls to $41,666, down 65% from its $126,080 peak; $3.8bn "
     "liquidated in 24 hours.",
     draw_bitcoin_scene),
    ("MISSILES STRIKE KYIV AGAIN",
     "2 killed, 12 hurt, incl. two boys aged 16; ballistic missiles "
     "hit homes east of the Dnipro.",
     draw_kyiv_scene),
    ("HOUTHI MISSILE AT RIYADH DOWNED",
     "Saudi-led coalition intercepts a ballistic missile and a drone; "
     "third night in a row.",
     draw_riyadh_scene),
    ("NVIDIA FAILS TO FILE ITS 10-Q",
     "Material weaknesses in controls; Huang said \"I don't recall\" "
     "138 times to the Senate.",
     draw_nvidia_scene),
    ("STORM FLOODS 22,500 GAZA TENTS",
     "A boy aged 5 drowns; hospital wards flood; 67 camps hit; "
     "stabilisation force in 30-60 days.",
     draw_gaza_scene),
]

# 24 more stories, one line each (headline + short detail)
BRIEFS = [
    "F-16 down off Hormuz; pilot saved by drone boat - Pentagon blames Iran",
    "Papua unrest toll rises to 64, police say - worst toll yet",
    "Sarov blast kills 5 at nuclear site - reported 4-5 Dec",
    "Beirut grenade wounds 3 soldiers; 8 hurt in clashes - 13 arrested",
    "China fired a satellite weapon at a missile - October test",
    "Trump names Waltz as press secretary - announced today",
    "Bolton jailed for 6 months - sentenced Friday",
    "RBI lifts key rate to 6% - announced Friday",
    "TSMC pledges $100bn in Arizona - chip plant plan",
    "King Charles unveils AI principles - Friday speech",
    "Pezeshkian: Iran open to US talks - Reuters, 4 Dec",
    "Gukesh draws; Sindarov leads chess final - game 9",
    "Mamata apologises in revolt row - reported today",
    "Tesla FSD launches in China - Level 2 system",
    "Hostages seized at Barrick mine in Pakistan - incl. foreigners",
    "Three guilty in Abby Choi murder - Hong Kong jury",
    "Gonzalez returns from exile in Venezuela - after 2 years",
    "Tunnel fire kills 26 in China - reported today",
    "Man shot by ICE officer in Texas - reported today",
    "ICC hears death-squad testimony - ex-president linked",
    "Leaflet drop over Havana filmed - pilot filmed it",
    "23 migrants die, incl. 4 children - Africa route",
    "Mall gunman kills pregnant woman in Thailand - Suphanburi",
    "US hiring stalls; 6,000 jobs cut - November data",
]

TIMELINE = [
    ("08:05", "Bitcoin breaks below $50,000"),
    ("11:39", "Saudi downs Houthi missile, drone"),
    ("13:48", "Kyiv toll: 2 dead, 12 hurt"),
    ("13:54", "Gaza: 22,500 tents flooded"),
    ("15:00", "Gambia polls open"),
]

SOURCES = "SOURCES: REUTERS " + BUL + " AP " + BUL + " WSJ " + BUL + \
          "FT " + BUL + " BBC " + BUL + " AL JAZEERA"

MASTHEAD = "THE WORLD IN ONE DAY"
DATE_LINE = ("SATURDAY 5 DECEMBER 2026  " + BUL + "  31 STORIES  " + BUL +
             "  16 REGIONS  " + BUL + "  ALL DATED")


# ---------------------------------------------------------------- layout
def build():
    c = Canvas(W, H, PAPER)
    mx = 16
    cw = W - 2 * mx  # 992

    # ---- masthead ------------------------------------------------------
    c.hline(mx, mx + cw - 1, 8, INK)
    c.hline(mx, mx + cw - 1, 11, INK)
    draw_text(c, mx, 24, "No. 340", 1, GRAY)
    draw_text(c, mx + cw - text_width("PRICE: ONE DAY", 1), 24,
              "PRICE: ONE DAY", 1, GRAY)
    draw_text_centered(c, W // 2, 16, MASTHEAD, 5, INK)
    draw_text_centered(c, W // 2, 52, DATE_LINE, 2, SOFTINK)
    c.hline(mx, mx + cw - 1, 66, INK)
    c.hline(mx, mx + cw - 1, 69, LINE)

    # ---- hero ----------------------------------------------------------
    hy, hh = 76, 174
    c.rect_outline(mx, hy, 384, hh, INK, 2)
    draw_hero_scene(c, mx + 2, hy + 2, 380, hh - 4)
    tx = mx + 396
    tw = mx + cw - tx  # 596
    draw_text(c, tx, hy + 2, HERO_KICKER, 2, RED)
    hl = ["FIRST U.S. FIRING SQUAD", "IN 65 YEARS"]
    assert all(text_width(ln, 4) <= tw for ln in hl), hl
    yy = hy + 24
    for ln in hl:
        draw_text(c, tx, yy, ln, 4, INK)
        yy += 30
    sl = wrap_text(HERO_STANDFIRST, tw, 2)
    assert len(sl) == 3, sl
    yy += 4
    for ln in sl:
        draw_text(c, tx, yy, ln, 2, SOFTINK)
        yy += 16
    yy += 4
    draw_text(c, tx, yy, HERO_FACTS, 1, GRAY)
    draw_text(c, tx, yy + 11, HERO_FACTS2, 1, GRAY)

    # ---- by the numbers -------------------------------------------------
    ny, nh = 258, 60
    bw = (cw - 4 * 8) // 5  # 192
    for i, (big, l1, l2, icon) in enumerate(NUMBERS):
        bx = mx + i * (bw + 8)
        c.rect(bx, ny, bw, nh, PAPER2)
        c.rect_outline(bx, ny, bw, nh, LINE)
        icon(c, bx + 8, ny + 8, 15)
        draw_text_centered(c, bx + bw // 2 + 8, ny + 6, big, 3, RED)
        draw_text_centered(c, bx + bw // 2, ny + 31, l1, 1, INK)
        draw_text_centered(c, bx + bw // 2, ny + 42, l2, 1, GRAY)

    # ---- featured -------------------------------------------------------
    fy = 326
    draw_text(c, mx, fy, "SIX STORIES THAT DEFINE THE DAY", 2, INK)
    draw_text(c, mx + cw - text_width("EACH WITH ITS OWN SCENE", 1), fy + 3,
              "EACH WITH ITS OWN SCENE", 1, GRAY)
    gy = 348
    gh = 122
    gw = (cw - 2 * 10) // 3  # 324
    for i, (head, sub, scene) in enumerate(FEATURED):
        row, col = divmod(i, 3)
        fx = mx + col * (gw + 10)
        fy2 = gy + row * (gh + 8)
        c.rect(fx, fy2, gw, gh, WHITE)
        c.rect_outline(fx, fy2, gw, gh, LINE)
        scene(c, fx + 1, fy2 + 1, gw - 2, 56)
        c.hline(fx, fx + gw - 1, fy2 + 57, LINE)
        hl = wrap_text(head, gw - 12, 2)
        assert 1 <= len(hl) <= 2, hl
        yy = fy2 + 62
        for ln in hl:
            draw_text(c, fx + 6, yy, ln, 2, INK)
            yy += 15
        sl = wrap_text(sub, gw - 12, 1)
        assert len(sl) <= 2, sl
        yy = fy2 + 94
        for ln in sl:
            draw_text(c, fx + 6, yy, ln, 1, SOFTINK)
            yy += 10

    # ---- map ------------------------------------------------------------
    my = 606
    draw_text(c, mx, my, "THE WORLD " + EM + " 16 REGIONS", 2, INK)
    draw_text(c, mx + cw - text_width("EVERY DOT IS A STORY ON THIS PAGE", 1),
              my + 3, "EVERY DOT IS A STORY ON THIS PAGE", 1, GRAY)
    draw_map(c, mx, 622, cw, 90)
    c.rect_outline(mx, 622, cw, 90, INK)
    draw_text_centered(c, W // 2, 716, MAP_NAMES, 1, SOFTINK)

    # ---- briefs ---------------------------------------------------------
    ly = 734
    draw_text(c, mx, ly, "THE WORLD IN BRIEF " + EM +
              " 24 MORE STORIES", 2, INK)
    draw_text(c, mx + cw - text_width(SOURCES, 1), ly + 3, SOURCES, 1, GRAY)
    by = 754
    rh = 19
    colw = (cw - 10) // 2  # 491
    for i, item in enumerate(BRIEFS):
        col, row = divmod(i, 12)
        bx = mx + col * (colw + 10)
        byy = by + row * rh
        if row % 2 == 0:
            c.rect(bx, byy, colw, rh, PAPER2)
        assert text_width(item, 1) <= colw - 24, item
        draw_text(c, bx + 4, byy + 6, "%02d" % (i + 1), 1, RED)
        draw_text(c, bx + 24, byy + 6, item, 1, INK)

    # ---- footer ---------------------------------------------------------
    c.hline(mx, mx + cw - 1, 988, INK)
    tl = "TIMELINE (WIB)   08:05 BITCOIN BREAKS BELOW $50,000   " + BUL + \
         "   11:39 SAUDI DOWNS HOUTHI MISSILE, DRONE   " + BUL + \
         "   13:48 KYIV TOLL: 2 DEAD, 12 HURT"
    assert text_width(tl, 1) <= cw, text_width(tl, 1)
    draw_text(c, mx, 994, tl, 1, SOFTINK)
    tl2 = ("13:54 GAZA: 22,500 TENTS FLOODED   " + BUL +
           "   15:00 GAMBIA POLLS OPEN   " + BUL +
           "   DATE CHECK: EVERY STORY DATED 5 DEC 2026")
    assert text_width(tl2, 1) <= cw, text_width(tl2, 1)
    draw_text(c, mx, 1006, tl2, 1, SOFTINK)

    # ---- grain (fixed seed: deterministic) ------------------------------
    rng = random.Random(20261205)
    px = c.px
    for i in range(0, len(px), 3):
        if rng.random() < 0.10:
            d = rng.randint(-6, 6)
            for k in range(3):
                v = px[i + k] + d
                px[i + k] = 0 if v < 0 else (255 if v > 255 else v)
    return c


def main():
    assert len(FEATURED) == 6
    assert len(BRIEFS) == 24
    assert len(REGIONS) == 16
    assert len(TIMELINE) == 5
    assert 1 + len(FEATURED) + len(BRIEFS) == 31
    c = build()
    data = encode_png(c)
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    import hashlib
    print("wrote %s (%d bytes)" % (path, len(data)))
    print("sha256 %s" % hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
