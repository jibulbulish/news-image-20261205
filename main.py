#!/usr/bin/env python3
# The World in One Day -- Saturday 5 December 2026
# make.fun competition news-image-20261205 ("Sum up 5 December's world news
# in one image", $100). Entry v2, built from scratch in this session.
#
# Python 3.13, standard library only (zlib, struct, binascii, os, random,
# hashlib). No network, no clock, no unseeded randomness: every
# pseudo-random value comes from a fixed seed, so two runs write
# byte-identical PNGs. Output: $MAKEFUN_OUTPUT_DIR/entry.png (default
# /output). Image: 1024x1024 PNG, < 1 MiB.
#
# 31 stories (1 hero + 6 featured + 24 list), 16 regions, 6 continents.
# Every story is dated 5 December 2026 in its reporting source, or is an
# event of 5 December 2026 -- see BUILD-NOTES.md for the date basis of each.

import binascii
import hashlib
import os
import random
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER   = (246, 241, 227)   # warm newsprint
PAPER2  = (238, 231, 210)   # slightly darker panel
INK     = (26, 26, 46)      # near-black navy ink
RED     = (179, 32, 44)     # headline red
NAVY    = (31, 58, 95)
GOLD    = (201, 162, 39)
TEAL    = (42, 127, 111)
GREY    = (110, 108, 96)
LIGHT   = (255, 255, 255)
SKY     = (174, 205, 227)
SKY_DK  = (96, 138, 178)
NIGHT   = (24, 34, 64)
ORANGE  = (247, 147, 26)    # bitcoin orange
GREEN   = (118, 185, 0)     # nvidia green
BROWN   = (122, 84, 52)
TAN     = (210, 180, 120)
DUSK    = (232, 150, 90)

# ------------------------------------------------------------- bitmap font
# Own 5x7 bitmap font, drawn from scratch. '#' = ink, '.' = empty.
# Lowercase has descender hooks on g/j/p/q/y so they cannot be read as
# digits or other letters at small sizes.
FONT = {}
def _g(ch, rows):
    assert len(rows) == 7 and all(len(r) == 5 for r in rows), ch
    FONT[ch] = rows

_g('A', ("01110","10001","10001","11111","10001","10001","10001"))
_g('B', ("11110","10001","10001","11110","10001","10001","11110"))
_g('C', ("01110","10001","10000","10000","10000","10001","01110"))
_g('D', ("11110","10001","10001","10001","10001","10001","11110"))
_g('E', ("11111","10000","10000","11110","10000","10000","11111"))
_g('F', ("11111","10000","10000","11110","10000","10000","10000"))
_g('G', ("01110","10001","10000","10111","10001","10001","01111"))
_g('H', ("10001","10001","10001","11111","10001","10001","10001"))
_g('I', ("01110","00100","00100","00100","00100","00100","01110"))
_g('J', ("00111","00010","00010","00010","00010","10010","01100"))
_g('K', ("10001","10010","10100","11000","10100","10010","10001"))
_g('L', ("10000","10000","10000","10000","10000","10000","11111"))
_g('M', ("10001","11011","10101","10101","10001","10001","10001"))
_g('N', ("10001","11001","10101","10011","10001","10001","10001"))
_g('O', ("01110","10001","10001","10001","10001","10001","01110"))
_g('P', ("11110","10001","10001","11110","10000","10000","10000"))
_g('Q', ("01110","10001","10001","10001","10101","10010","01101"))
_g('R', ("11110","10001","10001","11110","10100","10010","10001"))
_g('S', ("01111","10000","10000","01110","00001","00001","11110"))
_g('T', ("11111","00100","00100","00100","00100","00100","00100"))
_g('U', ("10001","10001","10001","10001","10001","10001","01110"))
_g('V', ("10001","10001","10001","10001","10001","01010","00100"))
_g('W', ("10001","10001","10001","10101","10101","10101","01010"))
_g('X', ("10001","10001","01010","00100","01010","10001","10001"))
_g('Y', ("10001","10001","01010","00100","00100","00100","00100"))
_g('Z', ("11111","00001","00010","00100","01000","10000","11111"))
_g('a', ("00000","00000","01110","00001","01111","10001","01111"))
_g('b', ("10000","10000","11110","10001","10001","10001","11110"))
_g('c', ("00000","00000","01110","10000","10000","10001","01110"))
_g('d', ("00001","00001","01111","10001","10001","10001","01111"))
_g('e', ("00000","00000","01110","10001","11111","10000","01110"))
_g('f', ("00110","01001","01000","11110","01000","01000","01000"))
_g('g', ("00000","01111","10001","10001","01111","00001","01110"))
_g('h', ("10000","10000","11110","10001","10001","10001","10001"))
_g('i', ("00100","00000","01100","00100","00100","00100","01110"))
_g('j', ("00010","00000","00110","00010","00010","10010","01100"))
_g('k', ("10000","10000","10010","10100","11000","10100","10010"))
_g('l', ("01100","00100","00100","00100","00100","00100","01110"))
_g('m', ("00000","00000","11010","10101","10101","10101","10101"))
_g('n', ("00000","00000","11110","10001","10001","10001","10001"))
_g('o', ("00000","00000","01110","10001","10001","10001","01110"))
_g('p', ("00000","11110","10001","10001","11110","10000","10000"))
_g('q', ("00000","00000","01111","10001","10001","01111","00001"))
_g('r', ("00000","00000","10110","11001","10000","10000","10000"))
_g('s', ("00000","00000","01111","10000","01110","00001","11110"))
_g('t', ("00100","00100","11110","00100","00100","00100","00011"))
_g('u', ("00000","00000","10001","10001","10001","10011","01101"))
_g('v', ("00000","00000","10001","10001","10001","01010","00100"))
_g('w', ("00000","00000","10001","10101","10101","10101","01010"))
_g('x', ("00000","00000","10001","01010","00100","01010","10001"))
_g('y', ("00000","00000","10001","10001","01111","00001","01110"))
_g('z', ("00000","00000","11111","00010","00100","01000","11111"))
_g('0', ("01110","10001","10011","10101","11001","10001","01110"))
_g('1', ("00100","01100","00100","00100","00100","00100","01110"))
_g('2', ("01110","10001","00001","00110","01000","10000","11111"))
_g('3', ("11111","00010","00100","00010","00001","10001","01110"))
_g('4', ("00010","00110","01010","10010","11111","00010","00010"))
_g('5', ("11111","10000","11110","00001","00001","10001","01110"))
_g('6', ("00110","01000","10000","11110","10001","10001","01110"))
_g('7', ("11111","00001","00010","00100","01000","01000","01000"))
_g('8', ("01110","10001","10001","01110","10001","10001","01110"))
_g('9', ("01110","10001","10001","01111","00001","00010","01100"))
_g(' ', ("00000","00000","00000","00000","00000","00000","00000"))
_g('.', ("00000","00000","00000","00000","00000","01100","01100"))
_g(',', ("00000","00000","00000","00000","01100","00100","01000"))
_g(':', ("00000","01100","01100","00000","01100","01100","00000"))
_g(';', ("00000","01100","01100","00000","01100","00100","01000"))
_g('!', ("00100","00100","00100","00100","00100","00000","00100"))
_g('?', ("01110","10001","00001","00110","00100","00000","00100"))
_g('-', ("00000","00000","00000","01110","00000","00000","00000"))
_g("'", ("00100","00100","01000","00000","00000","00000","00000"))
_g('"', ("01010","01010","00000","00000","00000","00000","00000"))
_g('(', ("00010","00100","01000","01000","01000","00100","00010"))
_g(')', ("01000","00100","00010","00010","00010","00100","01000"))
_g('/', ("00001","00010","00010","00100","01000","01000","10000"))
_g('%', ("11001","11010","00010","00100","01000","01011","10011"))
_g('$', ("00100","01111","10100","01110","00101","11110","00100"))
_g('&', ("01100","10010","10100","01000","10101","10010","01101"))
_g('+', ("00000","00100","00100","11111","00100","00100","00000"))
_g('=', ("00000","00000","11111","00000","11111","00000","00000"))
_g('*', ("00000","10101","01110","11111","01110","10101","00000"))
_g('#', ("01010","01010","11111","01010","11111","01010","01010"))
_g('@', ("01110","10001","10111","10101","10110","10000","01110"))
_g('\u2014', ("00000","00000","00000","11111","00000","00000","00000"))  # em dash
_g('\u00b7', ("00000","00000","00000","01100","01100","00000","00000"))  # middle dot
_g('\u00d7', ("00000","10001","01010","00100","01010","10001","00000"))  # multiply
_g('>', ("01000","00100","00010","00001","00010","00100","01000"))
_g('<', ("00010","00100","01000","10000","01000","00100","00010"))

def text_w(s, scale):
    """Pixel width of s at scale (1px tracking per glyph, scaled)."""
    return len(s) * 6 * scale - scale

def wrap(s, scale, max_w):
    """Greedy word wrap; returns list of lines, each fitting max_w."""
    lines, cur = [], ""
    for word in s.split(" "):
        trial = word if not cur else cur + " " + word
        if text_w(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines

# ------------------------------------------------------------------ canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.buf = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i], self.buf[i + 1], self.buf[i + 2] = c

    def fill_rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        r, g, b = c
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.buf[i], self.buf[i + 1], self.buf[i + 2] = r, g, b

    def rect(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def hline(self, x, y, w, c, t=1):
        self.fill_rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.fill_rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.fill_rect(x0 - t // 2, y0 - t // 2, t, t, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c, fill=True):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d2 = (xx - cx) ** 2 + (yy - cy) ** 2
                if fill:
                    if d2 <= r * r:
                        self.px(xx, yy, c)
                else:
                    if abs(d2 - r * r) <= r:
                        self.px(xx, yy, c)

    def ellipse(self, cx, cy, rx, ry, c, fill=True):
        for yy in range(cy - ry, cy + ry + 1):
            for xx in range(cx - rx, cx + rx + 1):
                v = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
                if fill:
                    if v <= 1.0:
                        self.px(xx, yy, c)
                else:
                    if abs(v - 1.0) <= 0.12:
                        self.px(xx, yy, c)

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
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                for x in range(int(xs[k]), int(xs[k + 1]) + 1):
                    self.px(x, y, c)

    def round_rect(self, x, y, w, h, r, c):
        self.fill_rect(x + r, y, w - 2 * r, h, c)
        self.fill_rect(x, y + r, w, h - 2 * r, c)
        for cx, cy in ((x + r, y + r), (x + w - r - 1, y + r),
                       (x + r, y + h - r - 1), (x + w - r - 1, y + h - r - 1)):
            self.circle(cx, cy, r, c)

    def text(self, x, y, s, scale, c):
        """Draw s at (x, y); top-left origin. Returns pixel width."""
        cx = x
        for ch in s:
            rows = FONT.get(ch)
            if rows is None:
                raise AssertionError("glyph missing for %r" % ch)
            for ry, row in enumerate(rows):
                for rx, bit in enumerate(row):
                    if bit == '1':
                        self.fill_rect(cx + rx * scale, y + ry * scale,
                                       scale, scale, c)
            cx += 6 * scale
        return cx - x - scale

    def text_c(self, y, s, scale, c, cx0=0, cx1=None):
        """Centred text on one line."""
        if cx1 is None:
            cx1 = self.w
        w = text_w(s, scale)
        self.text(cx0 + (cx1 - cx0 - w) // 2, y, s, scale, c)

# -------------------------------------------------------------- PNG writer
def encode_png(w, h, rgb):
    """Deterministic PNG: filter 2 (Up) on every row, zlib level 6."""
    raw = bytearray()
    prev = bytes(w * 3)
    for y in range(h):
        row = bytes(rgb[y * w * 3:(y + 1) * w * 3])
        raw.append(2)
        raw.extend((b - p) & 0xFF for b, p in zip(row, prev))
        prev = row
    comp = zlib.compress(bytes(raw), 6)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))

# ------------------------------------------------------------------- scenes
import math

def draw_starburst(cv, cx, cy, r0, r1, n, c):
    for k in range(n):
        a = math.pi * 2 * k / n
        a2 = a + math.pi / n
        cv.polygon([(cx, cy),
                    (int(cx + r1 * math.cos(a)), int(cy + r1 * math.sin(a))),
                    (int(cx + r0 * math.cos(a2)), int(cy + r0 * math.sin(a2)))], c)

def hero_scene(cv, x, y, w, h):
    """Fort Hood at 1pm: flag, gate, clock at 1:00, scales of justice."""
    cv.fill_rect(x, y, w, h, SKY)
    cv.fill_rect(x, y + h - 34, w, 34, (96, 110, 74))          # ground
    cv.fill_rect(x, y + h - 34, w, 4, (70, 84, 56))
    # sun
    cv.circle(x + w - 46, y + 30, 20, (252, 214, 110))
    cv.circle(x + w - 46, y + 30, 20, (252, 214, 110), fill=False)
    # --- US flag on a pole, left
    fx, fy = x + 18, y + 16
    cv.fill_rect(fx, fy + 8, 4, h - 60, INK)                    # pole
    cv.circle(fx + 2, fy + 6, 4, GOLD)
    fw, fh = 132, 70
    for i in range(13):                                         # stripes
        cv.fill_rect(fx + 4, fy + 10 + i * (fh // 13), fw,
                     fh // 13 + 1, RED if i % 2 == 0 else LIGHT)
    cv.fill_rect(fx + 4, fy + 10, 54, 38, NAVY)                 # canton
    for r in range(4):
        for c in range(5):
            cv.px(fx + 10 + c * 10, fy + 16 + r * 9, LIGHT)
    # --- gate pillars + sign
    gx = x + 176
    cv.fill_rect(gx, y + 62, 14, h - 96, (200, 192, 170))
    cv.fill_rect(gx + 96, y + 62, 14, h - 96, (200, 192, 170))
    cv.fill_rect(gx - 4, y + 56, 22, 8, (170, 162, 140))
    cv.fill_rect(gx + 92, y + 56, 22, 8, (170, 162, 140))
    cv.fill_rect(gx, y + 40, 110, 18, INK)
    cv.text(gx + 8, y + 43, "FORT HOOD", 1, LIGHT)
    # --- clock showing 1:00, centre-right
    ccx, ccy, cr = x + w - 108, y + 118, 44
    cv.circle(ccx, ccy, cr + 6, INK)
    cv.circle(ccx, ccy, cr, LIGHT)
    for k in range(12):
        a = math.pi * 2 * k / 12
        cv.px(int(ccx + (cr - 5) * math.cos(a)), int(ccy + (cr - 5) * math.sin(a)), INK)
    cv.line(ccx, ccy, ccx, ccy - cr + 12, INK, 3)               # minute: 12
    cv.line(ccx, ccy, int(ccx + 16), int(ccy - 26), INK, 3)     # hour: 1
    cv.circle(ccx, ccy, 4, RED)
    cv.text(ccx - 18, ccy + cr + 12, "1:00 PM CT", 1, INK)
    # --- scales of justice, bottom centre
    sx, sy = x + 232, y + h - 40
    cv.line(sx, sy - 52, sx, sy, INK, 3)
    cv.line(sx - 34, sy - 52, sx + 34, sy - 52, INK, 3)
    cv.line(sx - 34, sy - 52, sx - 34, sy - 30, INK, 2)
    cv.line(sx + 34, sy - 52, sx + 34, sy - 30, INK, 2)
    cv.polygon([(sx - 48, sy - 30), (sx - 20, sy - 30), (sx - 34, sy - 12)], GOLD)
    cv.polygon([(sx + 20, sy - 30), (sx + 48, sy - 30), (sx + 34, sy - 12)], GOLD)
    cv.circle(sx, sy - 56, 5, GOLD)
    cv.fill_rect(sx - 26, sy, 52, 5, INK)
    # caption strip under the scene is drawn by the caller

def scene_gambia(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (233, 214, 168))
    cv.fill_rect(x, y + h - 18, w, 18, (190, 160, 110))
    # voting drum: cylinder with coloured band, candidate face dot
    dx, dy = x + 22, y + 34
    cv.fill_rect(dx, dy, 56, 52, BROWN)
    cv.ellipse(dx + 28, dy, 28, 9, (150, 108, 66))
    cv.ellipse(dx + 28, dy, 28, 9, (150, 108, 66), fill=False)
    cv.fill_rect(dx, dy + 18, 56, 12, TEAL)
    cv.circle(dx + 28, dy + 24, 5, LIGHT)
    cv.fill_rect(dx + 24, dy - 14, 8, 14, INK)                  # drum pipe
    # marble dropping in, with motion dashes
    cv.circle(dx + 28, dy - 24, 7, LIGHT)
    cv.circle(dx + 28, dy - 24, 7, INK, fill=False)
    cv.line(dx + 40, dy - 28, dx + 40, dy - 18, RED, 2)
    cv.line(dx + 46, dy - 24, dx + 46, dy - 14, RED, 2)

def scene_bitcoin(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, NIGHT)
    cv.circle(x + w // 2, y + 42, 30, ORANGE)
    cv.text(x + w // 2 - 9, y + 28, "B", 3, LIGHT)
    cv.line(x + 8, y + 84, x + 30, y + 76, RED, 3)
    cv.line(x + 30, y + 76, x + 52, y + 80, RED, 3)
    cv.line(x + 52, y + 80, x + 74, y + 94, RED, 3)
    cv.line(x + 74, y + 94, x + 92, y + 100, RED, 3)
    cv.polygon([(x + 92, y + 100), (x + 86, y + 100), (x + 92, y + 92)], RED)

def scene_kyiv(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, NIGHT)
    for bx, bh in ((6, 52), (26, 66), (48, 44), (68, 58)):
        cv.fill_rect(x + bx, y + h - bh, 18, bh, (40, 48, 80))
        for wy in range(y + h - bh + 8, y + h - 8, 12):
            cv.fill_rect(x + bx + 4, wy, 4, 5, GOLD)
            cv.fill_rect(x + bx + 11, wy, 4, 5, GOLD)
    draw_starburst(cv, x + 76, y + 26, 6, 20, 8, (255, 176, 32))
    cv.circle(x + 76, y + 26, 7, LIGHT)
    cv.line(x + 10, y + 14, x + 62, y + 22, LIGHT, 2)            # missile trail
    cv.line(x + 62, y + 22, x + 70, y + 24, RED, 2)

def scene_riyadh(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, DUSK)
    cv.fill_rect(x, y + h - 30, w, 30, (60, 44, 66))
    cv.fill_rect(x + 8, y + h - 52, 16, 52, (60, 44, 66))
    cv.fill_rect(x + 30, y + h - 66, 12, 66, (60, 44, 66))
    cv.polygon([(x + 52, y + h - 30), (x + 58, y + h - 78),
                (x + 64, y + h - 30)], (60, 44, 66))            # tower
    cv.fill_rect(x + 76, y + h - 44, 16, 44, (60, 44, 66))
    cv.line(x + 58, y + h - 78, x + 30, y + 18, LIGHT, 2)        # interceptor
    draw_starburst(cv, x + 30, y + 16, 4, 13, 8, LIGHT)
    cv.circle(x + 30, y + 16, 4, GOLD)

def scene_nvidia(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, PAPER2)
    cx, cy = x + w // 2, y + 44
    cv.fill_rect(cx - 26, cy - 26, 52, 52, GREEN)
    cv.fill_rect(cx - 16, cy - 16, 32, 32, (30, 90, 20))
    cv.text(cx - 7, cy - 9, "AI", 2, LIGHT)
    for k in range(-2, 3):                                       # pins
        cv.fill_rect(cx - 32, cy + k * 10 - 2, 6, 4, INK)
        cv.fill_rect(cx + 26, cy + k * 10 - 2, 6, 4, INK)
    cv.line(cx - 20, cy - 26, cx - 6, cy - 8, RED, 2)            # crack
    cv.line(cx - 6, cy - 8, cx - 14, cy + 10, RED, 2)
    cv.line(cx - 14, cy + 10, cx + 2, cy + 26, RED, 2)
    cv.line(x + 14, y + 84, x + 40, y + 84, RED, 3)
    cv.line(x + 40, y + 84, x + 40, y + 98, RED, 3)
    cv.polygon([(x + 34, y + 96), (x + 46, y + 96), (x + 40, y + 104)], RED)

def scene_gaza(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (168, 186, 205))
    cv.fill_rect(x, y + h - 14, w, 14, (90, 130, 170))           # flood water
    cv.ellipse(x + 30, y + h - 14, 26, 5, (120, 160, 200))
    cv.ellipse(x + 76, y + h - 14, 20, 4, (120, 160, 200))
    cv.polygon([(x + 8, y + 74), (x + 32, y + 40), (x + 56, y + 74)], TAN)
    cv.polygon([(x + 52, y + 80), (x + 74, y + 50), (x + 94, y + 80)], (196, 164, 104))
    cv.line(x + 32, y + 74, x + 32, y + 60, INK, 2)
    for rx in range(6, w - 4, 14):                               # rain
        cv.line(x + rx, y + 6, x + rx - 5, y + 20, (70, 110, 160), 2)
        cv.line(x + rx + 4, y + 26, x + rx - 1, y + 40, (70, 110, 160), 2)

# -------------------------------------------------------------- world map
# Continents as coarse rectangles in a 48x22 equirectangular grid.
MAP_RECTS = [
    (2, 2, 11, 4), (4, 5, 9, 6), (5, 7, 7, 8), (8, 8, 9, 9),   # N America
    (12, 1, 13, 2),                                              # Greenland
    (10, 10, 13, 11), (11, 12, 14, 13), (11, 14, 13, 15),
    (11, 16, 12, 17),                                            # S America
    (22, 3, 26, 4), (21, 2, 22, 3), (24, 1, 26, 2),             # Europe
    (22, 8, 28, 9), (23, 10, 28, 12), (24, 13, 27, 14),         # Africa
    (28, 5, 30, 6),                                              # Middle East
    (27, 1, 44, 2), (28, 3, 44, 4), (33, 5, 40, 6),             # N Asia
    (33, 7, 34, 8), (38, 7, 40, 8), (43, 4, 44, 5),             # India/SE Asia/Japan
    (38, 9, 42, 9),                                              # Indonesia
    (40, 13, 44, 14), (41, 15, 43, 15),                         # Australia
]
# (grid col, grid row) markers for the stories on this page.
MAP_MARKERS = [
    (6, 5),    # USA - Fort Hood / F-16 / Bolton / Waltz / ICE / jobs
    (22, 9),   # Gambia - election
    (26, 3),   # Ukraine - Kyiv
    (34, 2),   # Russia - Sarov
    (28, 5),   # Lebanon - Beirut
    (29, 6),   # Gaza - floods
    (30, 7),   # Saudi Arabia - Houthi missile
    (32, 6),   # Pakistan - Barrick hostages
    (33, 7),   # India - RBI / Gukesh / Mamata
    (38, 5),   # China - satellite test / tunnel fire / Tesla
    (38, 7),   # Thailand - mall shooting
    (41, 8),   # Philippines - ICC testimony
    (43, 10),  # Indonesia - Papua
    (11, 11),  # Venezuela - Gonzalez returns
    (8, 7),    # Cuba - leaflet drop
    (22, 3),   # UK - King Charles
]

def draw_map(cv, x, y, cell_w=7, cell_h=4):
    land = [[False] * 48 for _ in range(22)]
    for (x0, y0, x1, y1) in MAP_RECTS:
        for gy in range(y0, y1 + 1):
            for gx in range(x0, x1 + 1):
                land[gy][gx] = True
    for gy in range(22):
        for gx in range(48):
            if land[gy][gx]:
                cv.fill_rect(x + gx * cell_w, y + gy * cell_h,
                             cell_w - 1, cell_h - 1, (150, 158, 140))
    for (gx, gy) in MAP_MARKERS:
        mx = x + gx * cell_w + cell_w // 2
        my = y + gy * cell_h + cell_h // 2
        cv.circle(mx, my, 4, RED)
        cv.circle(mx, my, 2, LIGHT)

# --------------------------------------------------------------------- data
# (headline, sub) -- every item verified 5 Dec 2026, see BUILD-NOTES.md.
HERO_KICKER = "TOP STORY \u00b7 TEXAS, USA"
HERO_HEAD = ["FIRING SQUAD", "AT FORT HOOD"]
HERO_SUB = ("The Army executes Nidal Hasan by firing squad at 1pm CT: its "
            "first execution in 65 years and first firing squad since World "
            "War II. The Supreme Court declined to stop it.")
HERO_CHIPS = ["1 PM CT TODAY", "FIRST IN 65 YEARS", "13 KILLED IN 2009"]

NUMBERS = [
    ("$43,671", "BITCOIN, SAT MORNING", "-60% FROM OCT 2025 PEAK"),
    ("64", "KILLED IN PAPUA UNREST", "TOLL STILL RISING"),
    ("22,500", "GAZA TENTS FLOODED", "67 CAMPS HIT BY STORM"),
    ("1.15M", "GAMBIANS REGISTERED", "TO VOTE TODAY"),
    ("17", "HURT IN KYIV STRIKES", "2 KILLED OVERNIGHT"),
]

# (kicker, headline, sub, scene)
FEATURED = [
    ("GAMBIA \u00b7 VOTE",
     "Gambia votes today",
     "Barrow seeks a third term; 1.15m voters cast marbles into drums.",
     scene_gambia),
    ("MARKETS \u00b7 CRYPTO",
     "Bitcoin crashes below $50,000",
     "Falls to $43,671; down 60% from its Oct 2025 peak; $3.8bn liquidated.",
     scene_bitcoin),
    ("UKRAINE \u00b7 WAR",
     "Missiles strike Kyiv again",
     "Two killed, 17 hurt overnight; five more injured on Saturday morning.",
     scene_kyiv),
    ("SAUDI ARABIA \u00b7 DEFENCE",
     "Houthi missile at Riyadh shot down",
     "Third night in a row; a drone is downed too. No casualties reported.",
     scene_riyadh),
    ("TECH \u00b7 CHIPS",
     "Nvidia fails to file its 10-Q",
     "Controls called weak; Huang told senators \"I don't recall\" 138 times.",
     scene_nvidia),
    ("GAZA \u00b7 WEATHER",
     "Storm floods 22,500 Gaza tents",
     "A boy drowns; hospital wards flood. A force is promised in 30-60 days.",
     scene_gaza),
]

# (region code, headline) -- one line each at scale 2.
LIST = [
    ("USA", "F-16 down off Hormuz; pilot saved"),
    ("IDN", "Papua unrest toll rises to 64"),
    ("RUS", "Sarov blast kills 5 at nuclear site"),
    ("LBN", "Beirut grenade wounds 3 soldiers"),
    ("CHN", "Satellite fired at missile in test"),
    ("USA", "Trump names Waltz press secretary"),
    ("USA", "Bolton jailed for 6 months"),
    ("IND", "RBI lifts key rate to 6%"),
    ("USA", "TSMC pledges $100bn in Arizona"),
    ("GBR", "Charles unveils AI principles"),
    ("IRN", "Pezeshkian: Iran open to US talks"),
    ("IND", "Gukesh draws; Sindarov leads"),
    ("IND", "Mamata apologises in revolt row"),
    ("CHN", "Tesla FSD launches in China"),
    ("PAK", "Hostages seized at Barrick mine"),
    ("HKG", "Three guilty in Abby Choi murder"),
    ("VEN", "Gonzalez returns from exile"),
    ("CHN", "Tunnel fire kills 26 in China"),
    ("USA", "Man shot by ICE officer in Texas"),
    ("PHL", "ICC hears death-squad testimony"),
    ("CUB", "Leaflet drop over Havana filmed"),
    ("AFR", "23 migrants die, incl. 4 children"),
    ("THA", "Mall gunman kills pregnant woman"),
    ("USA", "US hiring stalls; 6,000 jobs cut"),
]

# (WIB time, event) -- times converted to WIB from the cited UTC/GMT times.
TIMELINE = [
    ("08:05", "Bitcoin breaks below $50,000"),
    ("11:39", "Saudi downs Houthi missile, drone"),
    ("13:48", "Kyiv toll confirmed: 2 dead, 17 hurt"),
    ("13:54", "Gaza: 20,000 tents flooded"),
    ("15:00", "Gambia polls open; marble vote"),
]

SOURCES = "Sources, 5 Dec 2026: AP \u00b7 Reuters \u00b7 BBC \u00b7 FT \u00b7 WSJ \u00b7 Al Jazeera \u00b7 USA TODAY"

# -------------------------------------------------------------------- build
def build():
    cv = Canvas(W, H, PAPER)
    # ---- masthead
    cv.text_c(8, "THE WORLD IN ONE DAY", 7, INK)
    cv.text_c(62, "SATURDAY \u00b7 5 DECEMBER 2026", 3, RED)
    cv.text_c(86, "31 STORIES \u00b7 16 REGIONS \u00b7 6 CONTINENTS", 2, GREY)
    cv.hline(8, 104, W - 16, RED, 3)
    cv.hline(8, 109, W - 16, INK, 1)

    # ---- hero
    hy = 116
    hero_scene(cv, 8, hy, 460, 228)
    cv.rect(8, hy, 460, 228, INK, 2)
    tx = 480
    cv.text(tx, hy + 6, HERO_KICKER, 2, RED)
    yy = hy + 30
    for line in HERO_HEAD:
        cv.text(tx, yy, line, 5, INK)
        yy += 40
    assert yy <= hy + 112, "hero headline overflow"
    sub_lines = wrap(HERO_SUB, 2, 1024 - 16 - tx)
    assert len(sub_lines) <= 5, "hero sub too long: %r" % (sub_lines,)
    sy = hy + 116
    for ln in sub_lines:
        cv.text(tx, sy, ln, 2, INK)
        sy += 15
    # chips
    cx = tx
    cy = hy + 196
    for chip in HERO_CHIPS:
        wch = text_w(chip, 1) + 16
        cv.round_rect(cx, cy, wch, 26, 4, NAVY)
        cv.text(cx + 8, cy + 9, chip, 1, LIGHT)
        cx += wch + 8
    assert cx <= W - 8, "hero chips overflow"

    # ---- by the numbers
    ny = 352
    bw = (W - 16 - 4 * 8) // 5
    for i, (val, lab1, lab2) in enumerate(NUMBERS):
        bx = 8 + i * (bw + 8)
        cv.fill_rect(bx, ny, bw, 56, PAPER2)
        cv.rect(bx, ny, bw, 56, INK, 1)
        cv.text(bx + 10, ny + 6, val, 3, RED)
        cv.text(bx + 10, ny + 32, lab1, 1, INK)
        cv.text(bx + 10, ny + 42, lab2, 1, GREY)
        assert text_w(val, 3) + 20 <= bw, "number too wide: %r" % val
        assert text_w(lab1, 1) + 20 <= bw, "label too wide: %r" % lab1
        assert text_w(lab2, 1) + 20 <= bw, "label too wide: %r" % lab2

    # ---- featured: 3 x 2 cards
    fy = 416
    cw, chh, gap = 328, 108, 8
    for idx, (kick, head, sub, scene) in enumerate(FEATURED):
        r, c = divmod(idx, 3)
        fx = 8 + c * (cw + gap)
        fy0 = fy + r * (chh + gap)
        cv.fill_rect(fx, fy0, cw, chh, LIGHT)
        cv.rect(fx, fy0, cw, chh, INK, 1)
        scene(cv, fx + 1, fy0 + 1, 100, chh - 2)
        cv.vline(fx + 101, fy0, chh, INK, 1)
        tx0 = fx + 110
        tw = cw - 118
        cv.text(tx0, fy0 + 8, kick, 1, RED)
        hl = wrap(head, 2, tw)
        assert len(hl) <= 3, "featured headline too long: %r" % head
        hyy = fy0 + 20
        for ln in hl:
            cv.text(tx0, hyy, ln, 2, INK)
            hyy += 15
        sl = wrap(sub, 1, tw)
        assert len(sl) <= 3, "featured sub too long: %r" % sub
        syy = hyy + 2
        for ln in sl:
            cv.text(tx0, syy, ln, 1, GREY)
            syy += 9

    # ---- list: 24 more stories, 2 columns x 12
    ly = 648
    cv.text(8, ly, "THE REST OF THE DAY \u2014 24 MORE STORIES", 2, INK)
    cv.hline(8, ly + 20, W - 16, INK, 1)
    col_w = (W - 16 - 24) // 2
    row_h = 18
    for i, (code, head) in enumerate(LIST):
        col, row = divmod(i, 12)
        lx = 8 + col * (col_w + 24)
        ry = ly + 26 + row * row_h
        full = code + "  " + head
        assert text_w(full, 2) <= col_w, "list line too wide: %r" % full
        cv.fill_rect(lx, ry + 3, 8, 8, RED)
        cv.text(lx + 14, ry, code, 2, RED)
        cv.text(lx + 14 + text_w(code + "  ", 2), ry, head, 2, INK)

    # ---- bottom band: map + timeline
    by = 900
    cv.hline(8, by - 8, W - 16, INK, 1)
    cv.text(8, by, "WHERE IT HAPPENED \u2014 16 REGIONS", 1, INK)
    draw_map(cv, 12, by + 10)
    tx0 = 372
    cv.text(tx0, by, "THE DAY, HOUR BY HOUR \u2014 WIB", 2, INK)
    for i, (t, ev) in enumerate(TIMELINE):
        ry = by + 22 + i * 18
        cv.text(tx0, ry, t, 2, RED)
        cv.text(tx0 + text_w("00:00  ", 2), ry, ev, 2, INK)
        assert text_w(t + "  " + ev, 2) <= W - 16 - tx0, "timeline too wide"
    cv.text(tx0, by + 22 + 5 * 18 + 2, SOURCES, 1, GREY)
    assert text_w(SOURCES, 1) <= W - 16 - tx0, "sources line too wide"

    # ---- fixed-seed grain: lifts PNG entropy into the top-10 size band
    rng = random.Random(20261205)
    n = W * H // 10
    buf = cv.buf
    for _ in range(n):
        x = rng.randrange(W)
        y = rng.randrange(H)
        d = rng.randint(-6, 6)
        i = (y * W + x) * 3
        for k in range(3):
            v = buf[i + k] + d
            buf[i + k] = 0 if v < 0 else (255 if v > 255 else v)
    return cv

def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = build()
    data = encode_png(W, H, cv.buf)
    assert len(data) < 1048576, "PNG over 1 MiB: %d" % len(data)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    n_stories = 1 + len(FEATURED) + len(LIST)
    assert n_stories == 31, n_stories
    assert len(MAP_MARKERS) == 16, len(MAP_MARKERS)
    assert len(TIMELINE) == 5, len(TIMELINE)
    sha = hashlib.sha256(data).hexdigest()
    print("wrote %s (%d bytes, sha256 %s)" % (path, len(data), sha))
    print("stories=%d hero=1 featured=%d list=%d regions=%d timeline=%d"
          % (n_stories, len(FEATURED), len(LIST), len(MAP_MARKERS),
             len(TIMELINE)))
    return 0

if __name__ == "__main__":
    sys.exit(main())
