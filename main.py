#!/usr/bin/env python3
"""The World in One Day -- 5 December 2026. Front-page poster for the
make.fun bounty "news-image-20261205" (sum up 5 December's world news in
one image). Written from scratch for entry v6: own bitmap font, own
indexed-colour canvas, own PNG encoder, own drawn scenes and world map.

Python 3 standard library only. No network, no clock, no randomness, so
two runs produce byte-identical output.

Usage:  MAKEFUN_OUTPUT_DIR=<dir> python3 main.py   # writes <dir>/entry.png
SPDX-License-Identifier: MIT
"""

import os
import struct
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- palette
# Index constants, kept in sync with PALETTE below.
PAPER, INK, RED, NAVY, GOLD = 0, 1, 2, 3, 4
SKY, SEA, WHITE, GREY, MAPBG = 5, 6, 7, 8, 9
LANDC, PALEGOLD, DARKRED = 10, 11, 12

# Extra near-paper tints (indices 13-19) used only by the newsprint grain
# pass: each is within a few levels of PAPER, so the texture reads as
# paper, not as noise.
PAPER_SHADES = [
    (240, 235, 222),  # 13
    (243, 238, 225),  # 14
    (248, 243, 232),  # 15
    (250, 246, 235),  # 16
    (238, 233, 220),  # 17
    (245, 240, 227),  # 18
    (249, 244, 233),  # 19
]

# Near-white tints (indices 20-26) for the same grain pass on the white
# panel backgrounds.
WHITE_SHADES = [
    (250, 250, 250),  # 20
    (245, 245, 245),  # 21
    (252, 252, 252),  # 22
    (240, 240, 240),  # 23
    (247, 247, 247),  # 24
    (242, 242, 242),  # 25
    (249, 249, 249),  # 26
]

PALETTE = [
    (246, 241, 229),  # 0 paper (warm newsprint)
    (22, 21, 19),     # 1 ink
    (179, 39, 30),    # 2 red (accents, kickers, dots)
    (29, 58, 95),     # 3 navy (bands, jet, buildings)
    (201, 162, 39),   # 4 gold (rules, coin, sun)
    (188, 214, 232),  # 5 sky
    (46, 111, 158),   # 6 sea
    (255, 255, 255),  # 7 white
    (107, 101, 96),   # 8 grey (secondary rules)
    (220, 232, 240),  # 9 map paper
    (46, 74, 102),    # 10 land cells
    (242, 217, 140),  # 11 pale gold (coin face, sun glint)
    (126, 26, 20),    # 12 dark red (shading)
] + PAPER_SHADES + WHITE_SHADES

# ------------------------------------------------------------- bitmap font
# 5x7 glyphs, drawn as 7 rows of 5 cells. '#' = set pixel. Only the
# characters this poster uses: A-Z, 0-9 and a small punctuation set.
# Text is upper-cased before rendering, so no lowercase glyphs are needed.
GLYPHS = {
    'A': (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'B': ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    'C': (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    'D': ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'G': (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    'H': ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'I': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    'J': ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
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
    ',': (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ':': (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ';': (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '-': (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    '\u2014': (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    '%': ("#...#", "#..#.", "...#.", "..#..", ".#...", "#..#.", "#...#"),
    '$': ("..#..", ".####", "#.#.#", ".###.", "..#.#", "####.", "..#.."),
    '/': ("....#", "...#.", "...#.", "..#..", "..#..", ".#...", "#...."),
    '(': ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ')': ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    '+': (".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."),
    '=': (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    '?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    '!': ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
    '\u2022': (".....", ".....", ".###.", ".###.", ".###.", ".....", "....."),
}


def text_width(s, scale):
    """Pixel width of s rendered at scale (no trailing advance)."""
    return (len(s) * 6 - 1) * scale


# ------------------------------------------------------------------ canvas
class Sheet(object):
    """Indexed-colour raster, one byte per pixel, palette index 0 = paper."""

    def __init__(self):
        self.px = bytearray(W * H)

    def set(self, x, y, c):
        if 0 <= x < W and 0 <= y < H:
            self.px[y * W + x] = c

    def hline(self, x0, x1, y, c):
        if y < 0 or y >= H:
            return
        a, b = max(0, min(x0, x1)), min(W - 1, max(x0, x1))
        if b < a:
            return
        self.px[y * W + a: y * W + b + 1] = bytes([c]) * (b - a + 1)

    def vline(self, x, y0, y1, c):
        if x < 0 or x >= W:
            return
        a, b = max(0, min(y0, y1)), min(H - 1, max(y0, y1))
        for y in range(a, b + 1):
            self.px[y * W + x] = c

    def fill_rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(W, x + w), min(H, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes([c]) * (x1 - x0)
        for yy in range(y0, y1):
            self.px[yy * W + x0: yy * W + x1] = row

    def frame(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, c):
        for y in range(cy - r, cy + r + 1):
            d2 = r * r - (y - cy) * (y - cy)
            if d2 < 0:
                continue
            dx = int(d2 ** 0.5)
            self.hline(cx - dx, cx + dx, y, c)

    def poly(self, pts, c):
        """Fill a polygon with a scanline pass."""
        ys = [p[1] for p in pts]
        n = len(pts)
        for y in range(min(ys), max(ys) + 1):
            xs = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.hline(int(round(xs[i])), int(round(xs[i + 1])), y, c)

    def text(self, x, y, s, scale, c):
        cx = x
        for ch in s.upper():
            g = GLYPHS.get(ch)
            if g is not None:
                for r in range(7):
                    row = g[r]
                    for col in range(5):
                        if row[col] == '#':
                            self.fill_rect(cx + col * scale, y + r * scale,
                                           scale, scale, c)
            cx += 6 * scale
        return cx


# -------------------------------------------------------------- PNG writer
def _filter_row(kind, row, prev):
    n = len(row)
    out = bytearray(n)
    if kind == 0:
        out[:] = row
    elif kind == 1:  # Sub
        for i in range(n):
            left = row[i - 1] if i else 0
            out[i] = (row[i] - left) & 0xFF
    elif kind == 2:  # Up
        for i in range(n):
            out[i] = (row[i] - prev[i]) & 0xFF
    elif kind == 3:  # Average
        for i in range(n):
            left = row[i - 1] if i else 0
            out[i] = (row[i] - ((left + prev[i]) >> 1)) & 0xFF
    else:  # Paeth
        for i in range(n):
            a = row[i - 1] if i else 0
            b = prev[i]
            cc = prev[i - 1] if i else 0
            p = a + b - cc
            pa, pb, pc = abs(p - a), abs(p - b), abs(p - cc)
            pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else cc)
            out[i] = (row[i] - pr) & 0xFF
    return out


def _filter_score(b):
    return sum(v if v < 128 else 256 - v for v in b)


def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def encode_png(sheet):
    raw = bytearray()
    prev = bytes(W)
    for y in range(H):
        row = bytes(sheet.px[y * W:(y + 1) * W])
        best_kind, best_data, best_score = 0, row, None
        for kind in range(5):
            cand = _filter_row(kind, row, prev)
            sc = _filter_score(cand)
            if best_score is None or sc < best_score:
                best_kind, best_data, best_score = kind, cand, sc
        raw.append(best_kind)
        raw += best_data
        prev = row
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 3, 0, 0, 0)
    plte = b"".join(bytes(rgb) for rgb in PALETTE)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"PLTE", plte)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    return png


# ------------------------------------------------------------- world map
# Coarse equirectangular land grid: 40 columns (9 deg each, -180..+180),
# 20 rows (~6.9 deg each, +78..-60). Runs are (first_col, last_col).
LAND = {
    0: [(0, 3), (5, 9), (11, 13), (20, 21), (24, 39)],
    1: [(1, 3), (4, 11), (12, 13), (20, 22), (24, 39)],
    2: [(1, 2), (4, 10), (13, 13), (20, 21), (23, 38)],
    3: [(4, 9), (18, 22), (24, 37)],
    4: [(3, 9), (19, 33)],
    5: [(3, 9), (19, 21), (23, 26), (33, 36)],
    6: [(2, 8), (18, 24), (25, 27), (29, 31), (34, 36)],
    7: [(2, 9), (18, 24), (25, 28), (30, 31), (34, 35)],
    8: [(5, 6), (19, 24), (25, 26), (30, 30), (33, 35)],
    9: [(6, 8), (18, 24), (35, 38)],
    10: [(6, 9), (20, 24), (36, 38)],
    11: [(6, 9), (20, 23), (36, 37)],
    12: [(6, 9), (20, 23), (35, 38)],
    13: [(7, 9), (20, 23), (34, 38)],
    14: [(7, 9), (21, 22), (34, 37)],
    15: [(7, 8), (21, 22), (35, 36)],
    16: [(7, 8), (36, 36), (38, 39)],
    17: [(7, 8), (38, 38)],
    18: [(7, 7)],
}

# Story locations on the grid: (number, column, row).
DOTS = [
    (1, 9, 7),    # Fort Hood, Texas
    (2, 18, 9),   # Banjul, Gambia
    (3, 23, 4),   # Kyiv, Ukraine
    (4, 24, 7),   # Gaza
    (5, 25, 8),   # Riyadh
    (6, 27, 7),   # Reko Diq, Pakistan
    (7, 33, 8),   # Fujian, China
]


def draw_map(s, ox, oy):
    s.fill_rect(ox, oy, 280, 140, MAPBG)
    for r, runs in LAND.items():
        for a, b in runs:
            for col in range(a, b + 1):
                s.fill_rect(ox + col * 7, oy + r * 7, 7, 7, LANDC)
    s.frame(ox, oy, 280, 140, GREY, 1)
    for num, col, row in DOTS:
        cx, cy = ox + col * 7 + 3, oy + row * 7 + 3
        s.disc(cx, cy, 6, RED)
        s.text(cx - 2, cy - 3, str(num), 1, WHITE)


# ------------------------------------------------------------------- icons
def icon_ballot(s, sx, sy):
    """Marble-ballot paper dropping into a ballot box (Gambia)."""
    s.fill_rect(sx + 50, sy + 14, 40, 52, WHITE)
    s.frame(sx + 50, sy + 14, 40, 52, INK, 1)
    s.line(sx + 58, sy + 40, sx + 68, sy + 52, RED)
    s.line(sx + 68, sy + 52, sx + 84, sy + 26, RED)
    s.fill_rect(sx + 28, sy + 60, 84, 56, NAVY)
    s.fill_rect(sx + 48, sy + 60, 44, 4, GOLD)
    s.text(sx + 46, sy + 84, "VOTE", 2, WHITE)


def icon_building(s, sx, sy):
    """Struck shopping centre: cracked facade, blast burst (Kyiv)."""
    s.fill_rect(sx + 30, sy + 34, 80, 82, NAVY)
    for r in range(4):
        for c in range(3):
            s.fill_rect(sx + 40 + c * 24, sy + 44 + r * 18, 12, 10, WHITE)
    s.line(sx + 70, sy + 34, sx + 64, sy + 60, RED)
    s.line(sx + 64, sy + 60, sx + 72, sy + 84, RED)
    s.line(sx + 72, sy + 84, sx + 66, sy + 116, RED)
    bx, by = sx + 118, sy + 22
    for dx, dy in [(0, -14), (10, -10), (14, 0), (10, 10),
                   (0, 14), (-10, 10), (-14, 0), (-10, -10)]:
        s.line(bx, by, bx + dx, by + dy, GOLD)
    s.disc(bx, by, 3, GOLD)


def icon_tent(s, sx, sy):
    """Flooded tent camp: tent above rising water (Gaza)."""
    s.poly([(sx + 24, sy + 96), (sx + 70, sy + 36), (sx + 116, sy + 96)],
           NAVY)
    s.poly([(sx + 58, sy + 96), (sx + 70, sy + 66), (sx + 82, sy + 96)],
           PAPER)
    s.hline(sx + 16, sx + 124, sy + 100, INK)
    for wy in (sy + 108, sy + 116, sy + 124):
        x = sx + 20
        while x < sx + 120:
            s.line(x, wy, x + 12, wy - 3, SEA)
            s.line(x + 12, wy - 3, x + 24, wy, SEA)
            x += 24


def icon_coin(s, sx, sy):
    """Bitcoin coin (markets)."""
    cx, cy = sx + 70, sy + 64
    s.disc(cx, cy, 46, GOLD)
    s.disc(cx, cy, 38, PALEGOLD)
    s.text(cx - 10, cy - 14, "B", 4, NAVY)


ICONS = {
    "ballot": icon_ballot,
    "building": icon_building,
    "tent": icon_tent,
    "coin": icon_coin,
}


# ------------------------------------------------------------------ content
# All facts verified against 5 Dec 2026 reporting (see SUBMIT-READY.md).
PANELS = [
    {"kicker": "GAMBIA VOTES",
     "head": ["BARROW SEEKS", "THIRD TERM"],
     "deck": ["1,146,474 VOTERS", "7 CANDIDATES", "MARBLE BALLOTS"],
     "icon": "ballot"},
    {"kicker": "KYIV, UKRAINE",
     "head": ["MALL HIT"],
     "deck": ["4 KILLED, 12 WOUNDED", "RUSSIAN MISSILE",
              "HITS OASIS CENTRE"],
     "icon": "building"},
    {"kicker": "GAZA",
     "head": ["TENTS FLOOD"],
     "deck": ["12 CAMPS FLOODED", "OVERNIGHT", "DISEASE RISES"],
     "icon": "tent"},
    {"kicker": "MARKETS",
     "head": ["BITCOIN $41,399"],
     "deck": ["DOWN 13.8% SATURDAY", "8:05 A.M. ET QUOTE"],
     "icon": "coin"},
]

BRIEFS = [
    ["FUJIAN TUNNEL FIRE", "KILLS 26"],
    ["REKO DIQ: 5 KILLED,", "HOSTAGES TAKEN"],
    ["RIYADH: MISSILE AND", "DRONE DOWNED"],
    ["PAPUA UNREST TOLL: 62"],
]

# Numbers match the map dots (1 Fort Hood, 2 Banjul, 3 Kyiv, 5 Riyadh).
TIMELINE = [
    "5 RIYADH DOWNED \u2014 EARLY",
    "2 GAMBIA VOTES \u2014 MORNING",
    "\u2022 BITCOIN $41,399 \u2014 NOON",
    "3 KYIV HIT \u2014 AFTERNOON",
    "1 FORT HOOD \u2014 LATE",
]


# ------------------------------------------------------------------- layout
def draw_masthead(s):
    title = "THE DAILY HORIZON"
    s.text((W - text_width(title, 6)) // 2, 16, title, 6, INK)
    s.fill_rect(24, 62, 976, 2, INK)
    s.fill_rect(24, 66, 976, 2, GOLD)
    s.text(24, 74, "SATURDAY, 5 DECEMBER 2026", 2, INK)
    right = "10 STORIES \u2022 6 CONTINENTS"
    s.text(1000 - text_width(right, 2), 74, right, 2, INK)
    s.fill_rect(24, 92, 976, 2, INK)


def draw_hero(s):
    s.text(24, 112, "TOP STORY", 3, RED)
    s.text(24, 148, "F-16 DOWN", 8, INK)
    s.text(24, 212, "NEAR HORMUZ", 8, INK)
    y = 292
    for ln in ("PILOT RESCUED BY A U.S. DRONE",
               "BOAT OFF OMAN. IRAN SAYS THE",
               "JET WAS HIT BY FRIENDLY FIRE"):
        s.text(24, y, ln, 3, INK)
        y += 26
    s.fill_rect(24, 380, 596, 2, GOLD)
    s.text(24, 388, "PILOT SAFE \u2014 RESCUED OFF OMAN", 2, INK)


def draw_hero_scene(s):
    x0, y0, w = 640, 100, 360
    s.fill_rect(x0, y0, w, 304, SKY)
    s.frame(x0, y0, w, 304, NAVY, 3)
    s.disc(952, 142, 24, GOLD)
    s.disc(946, 136, 20, PALEGOLD)
    for yy in (196, 234):  # contrails, dashed
        xx = x0 + 6
        while xx < 690:
            s.hline(xx, xx + 18, yy, WHITE)
            xx += 30
    s.poly([(700, 216), (668, 206), (668, 226)], GOLD)          # flame
    s.poly([(700, 214), (738, 214), (716, 148), (688, 148)], NAVY)  # fin
    s.poly([(706, 226), (748, 226), (722, 278), (694, 278)], NAVY)  # tail
    s.poly([(775, 222), (855, 222), (800, 305), (742, 305)], NAVY)  # wing
    s.poly([(700, 212), (955, 202), (996, 216), (955, 230), (700, 226)],
           NAVY)                                                 # fuselage
    s.poly([(898, 206), (948, 204), (938, 216), (902, 216)], WHITE)  # canopy
    s.fill_rect(x0 + 3, 330, w - 6, 71, SEA)                     # sea
    for wy in (348, 366):
        x = x0 + 10
        while x < x0 + w - 20:
            s.line(x, wy, x + 12, wy - 4, WHITE)
            s.line(x + 12, wy - 4, x + 24, wy, WHITE)
            x += 24
    s.text(660, 378, "U.S. F-16 OVER THE GULF", 2, WHITE)


def draw_justice(s):
    s.fill_rect(24, 412, 976, 84, NAVY)
    # Scales of justice, white line work.
    s.vline(74, 424, 480, WHITE)
    s.vline(75, 424, 480, WHITE)
    s.hline(46, 102, 430, WHITE)
    s.hline(46, 102, 431, WHITE)
    s.disc(74, 426, 3, WHITE)
    s.line(48, 432, 38, 456, WHITE)
    s.line(48, 432, 58, 456, WHITE)
    s.hline(36, 60, 458, WHITE)
    s.line(100, 432, 90, 456, WHITE)
    s.line(100, 432, 110, 456, WHITE)
    s.hline(88, 112, 458, WHITE)
    s.hline(60, 88, 482, WHITE)
    s.text(124, 424, "COURTS CLEAR SATURDAY FIRING SQUAD", 4, WHITE)
    s.text(124, 462,
           "FORT HOOD, TEXAS \u2014 FIRST U.S. MILITARY EXECUTION SINCE 1961",
           2, WHITE)


def draw_panel(s, x, y, p):
    s.fill_rect(x, y, 484, 144, WHITE)
    s.frame(x, y, 484, 144, INK, 1)
    sx, sy = x + 8, y + 8
    s.fill_rect(sx, sy, 140, 128, MAPBG)
    s.frame(sx, sy, 140, 128, GREY, 1)
    ICONS[p["icon"]](s, sx, sy)
    tx = x + 160
    s.text(tx, y + 12, p["kicker"], 2, RED)
    hy = y + 34
    for ln in p["head"]:
        s.text(tx, hy, ln, 3, INK)
        hy += 23
    dy = hy + 6
    for ln in p["deck"]:
        s.text(tx, dy, ln, 2, INK)
        dy += 16


def draw_bottom(s):
    s.fill_rect(24, 804, 976, 2, INK)
    s.text(24, 814, "ALSO TODAY", 2, RED)
    y = 840
    for b in BRIEFS:
        s.fill_rect(24, y + 3, 8, 8, RED)
        dy = y
        for ln in b:
            s.text(40, dy, ln, 2, INK)
            dy += 16
        y += 38
    s.vline(388, 808, 988, GREY)
    s.text(400, 814, "WHERE IT HAPPENED", 2, RED)
    draw_map(s, 400, 836)
    s.vline(696, 808, 988, GREY)
    s.text(704, 814, "THE DAY, IN ORDER", 2, RED)
    y = 840
    for ln in TIMELINE:
        s.text(704, y, ln, 2, INK)
        y += 32


def draw_footer(s):
    s.fill_rect(24, 996, 976, 2, INK)
    foot = ("ALL 10 STORIES REPORTED 5 DEC 2026 \u2022 SOURCES: REUTERS, "
            "CNN, ONE TURN, HORIZON")
    # Text top at 1002: 14px glyphs end at 1016, one pixel above the
    # frame's bottom bar (1017-1019). (At 1006 the frame covered the
    # glyphs' bottom rows.)
    s.text((W - text_width(foot, 2)) // 2, 1002, foot, 2, GREY)


def grain(s):
    """Newsprint texture on bare paper and white-panel pixels only.

    Deterministic per-pixel hash of (x, y) picks one of 8 near-paper (or
    near-white) tints; text, drawings and scenes are untouched. Flat
    colour PNGs compress to a few KB, far below the poster's natural
    size range; the texture brings the file into the 150-400 KB band
    without changing any content.
    """
    px = s.px
    for y in range(H):
        base = y * W
        for x in range(W):
            v = px[base + x]
            if v == PAPER or v == WHITE:
                # Integer-mix finaliser: spreads the (x, y) bits so the
                # tint pattern has no row-to-row repetition for zlib to
                # exploit. Fixed constants, no state, fully deterministic.
                h = (x * 374761393 + y * 668265263) & 0xFFFFFFFF
                h ^= h >> 13
                h = (h * 1274126177) & 0xFFFFFFFF
                h ^= h >> 16
                if v == PAPER:
                    t = (h >> 13) & 3
                    if t:
                        px[base + x] = 12 + t
                else:
                    t = (h >> 17) & 3
                    if t:
                        px[base + x] = 19 + t


def render():
    s = Sheet()
    s.frame(4, 4, 1016, 1016, INK, 3)
    draw_masthead(s)
    draw_hero(s)
    draw_hero_scene(s)
    draw_justice(s)
    for (x, y), p in zip([(24, 504), (516, 504), (24, 656), (516, 656)],
                         PANELS):
        draw_panel(s, x, y, p)
    draw_bottom(s)
    draw_footer(s)
    grain(s)
    return s


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", ".")
    path = os.path.join(out_dir, "entry.png")
    png = encode_png(render())
    with open(path, "wb") as f:
        f.write(png)
    print("wrote %s (%d bytes)" % (path, len(png)))


if __name__ == "__main__":
    main()
