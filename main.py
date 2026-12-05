#!/usr/bin/env python3
"""Friday 4 December 2026 world news, drawn as one newspaper front page.

Pure standard library: the picture is painted pixel by pixel into a byte
array and written out as a PNG by hand (zlib + struct only). No network,
no files read, no randomness -- every run writes identical bytes.

Layout (v2 template): navy masthead with the date and a numbers strip,
a counts line, a UTC day timeline, eight featured stories with small
drawn scenes, a longer three-column list of the rest of the day, and a
date-check strip that names the near-miss stories that belong to other
days and were left out on purpose.

VERIFIED is False until the fact-checker signs off every item on the
page in writing; only then does the footer claim render. A render made
with VERIFIED False is a DRAFT and must never be bundled or submitted.
"""

import os
import struct
import zlib

W, H = 1024, 1024

# The fact-checker's written sign-off flips this to True. Until then the
# footer carries a red DRAFT marker instead of the claim line.
VERIFIED = True

PAPER = (247, 242, 231)
INK = (24, 24, 28)
NAVY = (13, 27, 62)
NAVY2 = (22, 42, 88)
GOLD = (201, 162, 39)
RED = (178, 34, 34)
DARKRED = (122, 20, 20)
GREY = (110, 108, 100)
SKY = (38, 58, 96)
SKY2 = (52, 76, 122)
CREAM = (250, 246, 236)
GREEN = (28, 110, 70)
TEAL = (18, 96, 110)
PURPLE = (96, 62, 138)
DECKGREY = (60, 58, 52)
DIVIDER = (60, 74, 110)
PINK = (250, 226, 226)
PALEBLUE = (196, 200, 216)

# ---------------------------------------------------------------- font
# A hand-drawn 5x7 bitmap font. Each glyph is seven rows; each row is a
# five-bit number, bit 4 on the left. Lowercase letters sit on rows 1-5
# with descenders reaching row 6, so they share one baseline with caps.
FONT = {
    'A': (0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    'B': (0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E),
    'C': (0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E),
    'D': (0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E),
    'E': (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F),
    'F': (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10),
    'G': (0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F),
    'H': (0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    'I': (0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    'J': (0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C),
    'K': (0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11),
    'L': (0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F),
    'M': (0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11),
    'N': (0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11),
    'O': (0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    'P': (0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10),
    'Q': (0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D),
    'R': (0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11),
    'S': (0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E),
    'T': (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    'U': (0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    'V': (0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04),
    'W': (0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11),
    'X': (0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11),
    'Y': (0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04),
    'Z': (0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F),
    'a': (0x00, 0x00, 0x0E, 0x01, 0x0F, 0x11, 0x0F),
    'b': (0x10, 0x10, 0x1E, 0x11, 0x11, 0x11, 0x1E),
    'c': (0x00, 0x00, 0x0E, 0x10, 0x10, 0x11, 0x0E),
    'd': (0x01, 0x01, 0x0F, 0x11, 0x11, 0x11, 0x0F),
    'e': (0x00, 0x00, 0x0E, 0x11, 0x1F, 0x10, 0x0E),
    'f': (0x06, 0x09, 0x08, 0x1E, 0x08, 0x08, 0x08),
    'g': (0x00, 0x0F, 0x11, 0x11, 0x0F, 0x01, 0x0E),
    'h': (0x10, 0x10, 0x1E, 0x11, 0x11, 0x11, 0x11),
    'i': (0x04, 0x00, 0x0C, 0x04, 0x04, 0x04, 0x0E),
    'j': (0x02, 0x00, 0x06, 0x02, 0x02, 0x02, 0x0C),
    'k': (0x10, 0x10, 0x12, 0x14, 0x18, 0x14, 0x12),
    'l': (0x0C, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    'm': (0x00, 0x00, 0x1A, 0x15, 0x15, 0x15, 0x15),
    'n': (0x00, 0x00, 0x1E, 0x11, 0x11, 0x11, 0x11),
    'o': (0x00, 0x00, 0x0E, 0x11, 0x11, 0x11, 0x0E),
    'p': (0x10, 0x10, 0x1E, 0x11, 0x1E, 0x10, 0x10),
    'q': (0x00, 0x0F, 0x11, 0x11, 0x0F, 0x01, 0x01),
    'r': (0x00, 0x00, 0x16, 0x19, 0x10, 0x10, 0x10),
    's': (0x00, 0x00, 0x0F, 0x10, 0x0E, 0x01, 0x1E),
    't': (0x08, 0x08, 0x1E, 0x08, 0x08, 0x08, 0x06),
    'u': (0x00, 0x00, 0x11, 0x11, 0x11, 0x13, 0x0D),
    'v': (0x00, 0x00, 0x11, 0x11, 0x11, 0x0A, 0x04),
    'w': (0x00, 0x00, 0x11, 0x15, 0x15, 0x15, 0x0A),
    'x': (0x00, 0x00, 0x11, 0x0A, 0x04, 0x0A, 0x11),
    'y': (0x00, 0x00, 0x11, 0x11, 0x0F, 0x01, 0x0E),
    'z': (0x00, 0x00, 0x1F, 0x02, 0x04, 0x08, 0x1F),
    '0': (0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E),
    '1': (0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E),
    '2': (0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F),
    '3': (0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E),
    '4': (0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02),
    '5': (0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E),
    '6': (0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E),
    '7': (0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08),
    '8': (0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E),
    '9': (0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C),
    ' ': (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00),
    '.': (0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0x0C),
    ',': (0x00, 0x00, 0x00, 0x00, 0x0C, 0x04, 0x08),
    ':': (0x00, 0x0C, 0x0C, 0x00, 0x0C, 0x0C, 0x00),
    ';': (0x00, 0x0C, 0x0C, 0x00, 0x0C, 0x04, 0x08),
    '!': (0x04, 0x04, 0x04, 0x04, 0x04, 0x00, 0x04),
    '?': (0x0E, 0x11, 0x01, 0x06, 0x04, 0x00, 0x04),
    "'": (0x04, 0x04, 0x08, 0x00, 0x00, 0x00, 0x00),
    '"': (0x0A, 0x0A, 0x00, 0x00, 0x00, 0x00, 0x00),
    '-': (0x00, 0x00, 0x00, 0x0E, 0x00, 0x00, 0x00),
    '(': (0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02),
    ')': (0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08),
    '/': (0x01, 0x02, 0x02, 0x04, 0x08, 0x08, 0x10),
    '%': (0x19, 0x1A, 0x02, 0x04, 0x08, 0x0B, 0x13),
    '$': (0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04),
    '&': (0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D),
    '+': (0x00, 0x04, 0x04, 0x1F, 0x04, 0x04, 0x00),
    '=': (0x00, 0x00, 0x1F, 0x00, 0x1F, 0x00, 0x00),
    '*': (0x00, 0x04, 0x15, 0x0E, 0x15, 0x04, 0x00),
    '#': (0x0A, 0x0A, 0x1F, 0x0A, 0x1F, 0x0A, 0x0A),
    '@': (0x0E, 0x11, 0x17, 0x15, 0x16, 0x10, 0x0E),
    '<': (0x02, 0x04, 0x08, 0x10, 0x08, 0x04, 0x02),
    '>': (0x08, 0x04, 0x02, 0x01, 0x02, 0x04, 0x08),
    '[': (0x0E, 0x08, 0x08, 0x08, 0x08, 0x08, 0x0E),
    ']': (0x0E, 0x02, 0x02, 0x02, 0x02, 0x02, 0x0E),
    '_': (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x1F),
    '~': (0x00, 0x00, 0x09, 0x16, 0x00, 0x00, 0x00),
    '^': (0x04, 0x0A, 0x11, 0x00, 0x00, 0x00, 0x00),
    '\u2022': (0x00, 0x00, 0x0E, 0x0E, 0x0E, 0x00, 0x00),
}


def text_width(s, scale):
    """Pixel width of a string at a scale (5 px glyph + 1 px gap)."""
    return len(s) * 6 * scale - scale


def _glyph(ch):
    return FONT.get(ch, FONT['?'])


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def _off(self, x, y):
        return (y * self.w + x) * 3

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            o = self._off(x, y)
            self.px[o:o + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            o = self._off(x0, yy)
            self.px[o:o + len(row)] = row

    def hline(self, x, y, w, color, t=1):
        self.rect(x, y, w, t, color)

    def vline(self, x, y, h, color, t=1):
        self.rect(x, y, t, h, color)

    def line(self, x0, y0, x1, y1, color):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, color)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            span = int((r * r - dy * dy) ** 0.5)
            self.rect(cx - span, cy + dy, span * 2 + 1, 1, color)

    def ring(self, cx, cy, r, color, t=2):
        for dy in range(-r, r + 1):
            span = int((r * r - dy * dy) ** 0.5)
            inner = int(((r - t) ** 2 - dy * dy) ** 0.5) if abs(dy) < r - t else 0
            self.rect(cx - span, cy + dy, span - inner, 1, color)
            self.rect(cx + inner + 1, cy + dy, span - inner, 1, color)

    def triangle(self, x0, y0, x1, y1, x2, y2, color):
        # Filled triangle by scanline: sort vertices by y.
        pts = sorted(((x0, y0), (x1, y1), (x2, y2)), key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = pts
        if ay == cy:
            return

        def interp(xa, ya, xb, yb, y):
            return xa if yb == ya else xa + (xb - xa) * (y - ya) / (yb - ya)

        for y in range(ay, cy + 1):
            xa = interp(ax, ay, cx, cy, y)
            xb = interp(ax, ay, bx, by, y) if y <= by else interp(bx, by, cx, cy, y)
            lo, hi = (xa, xb) if xa <= xb else (xb, xa)
            self.rect(int(lo), y, int(hi) - int(lo) + 1, 1, color)

    def text(self, x, y, s, scale, color):
        cx = x
        for ch in s:
            rows = _glyph(ch)
            for ry, bits in enumerate(rows):
                for rx in range(5):
                    if bits & (1 << (4 - rx)):
                        self.rect(cx + rx * scale, y + ry * scale, scale, scale, color)
            cx += 6 * scale
        return cx

    def text_center(self, cx, y, s, scale, color):
        return self.text(cx - text_width(s, scale) // 2, y, s, scale, color)

    def wrap(self, s, scale, max_w):
        """Greedy word wrap; returns list of lines that fit max_w."""
        lines, cur = [], ""
        for word in s.split(" "):
            trial = word if not cur else cur + " " + word
            if text_width(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines


def round_corners(c, x, y, w, h, r, bg):
    """Repaint the four corner regions outside the quarter-circle with bg."""
    for cx0, cy0 in ((x, y), (x + w - r, y), (x, y + h - r), (x + w - r, y + h - r)):
        ccx, ccy = cx0 + r, cy0 + r
        for py in range(cy0, cy0 + r):
            for px in range(cx0, cx0 + r):
                if (px - ccx) ** 2 + (py - ccy) ** 2 > r * r:
                    c.set(px, py, bg)


# ---------------------------------------------------------------- scenes
# One drawn scene per featured story. Flat shapes only, sized from the
# art rect (w, h) so the same function serves the 500x96 big cards and
# the 328x54 small cards. No scene is reused for two stories.

def scene_kyiv(c, x, y, w, h):
    # Dusk skyline, ONE moon only, lit windows, tower building.
    c.rect(x, y, w, h, SKY)
    for sx, sy in ((30, 10), (120, 22), (210, 8), (330, 16), (430, 10)):
        c.rect(x + sx, y + sy, 3, 3, CREAM)
    # a lighter dusk band behind the rooftops so the scene does not
    # read as a black bar at thumbnail size
    c.rect(x, y + int(h * 0.42), w, int(h * 0.30), SKY2)
    # Moon sits clear of the rooftops: its bottom (y+24) clears the
    # tallest right-hand building top (y+25) by a row.
    c.circle(x + w - 52, y + 13, 11, (240, 234, 214))
    base = y + h - 18
    c.rect(x, base, w, 18, (16, 22, 44))
    for fx, fw, fh in ((0.02, 0.07, 0.48), (0.10, 0.06, 0.62),
                       (0.17, 0.08, 0.40), (0.26, 0.06, 0.68),
                       (0.33, 0.07, 0.50), (0.41, 0.06, 0.64),
                       (0.48, 0.08, 0.44), (0.57, 0.06, 0.58),
                       (0.64, 0.07, 0.46), (0.72, 0.06, 0.66),
                       (0.79, 0.08, 0.42), (0.88, 0.07, 0.56),
                       (0.95, 0.04, 0.48)):
        bx, bw = x + int(w * fx), int(w * fw)
        bh = int(h * fh)
        c.rect(bx, base - bh, bw, bh, (18, 28, 52))
        for wy in range(base - bh + 7, base - 5, 11):
            for wx in range(bx + 5, bx + bw - 3, 11):
                if (wx + wy) % 11 == 0:
                    c.rect(wx, wy, 3, 4, GOLD)
    # tower building with a gold finial on its flat roof. The gold disc
    # that used to sit here read as a second sun next to the moon, so
    # the dome is gone; only the moon hangs in the sky now.
    dx = x + int(w * 0.60)
    c.rect(dx, base - int(h * 0.58), 34, int(h * 0.58), (18, 28, 52))
    c.rect(dx + 15, base - int(h * 0.58) - 10, 4, 10, GOLD)
    # the thirteen mourned, in gold
    c.text(x + w - 112, y + 8, "13", 3, GOLD)


def scene_woolworths(c, x, y, w, h):
    # Shopping trolley with a crack, and the big in-art figure 14M.
    c.rect(x, y, w, h, (214, 226, 238))
    bx, by = x + int(w * 0.06), y + int(h * 0.22)
    bw, bh = int(w * 0.40), int(h * 0.44)
    c.line(bx - 6, by - 8, bx + 8, by + 2, INK)
    c.rect(bx, by, bw, bh, NAVY)
    for vx in range(bx + 8, bx + bw - 4, 14):
        c.vline(vx, by + 2, bh - 4, (214, 226, 238), 3)
    c.hline(bx, by + bh // 2, bw, (214, 226, 238), 3)
    # red crack across the basket
    c.line(bx + 6, by + 4, bx + bw // 2, by + bh // 2, RED)
    c.line(bx + bw // 2, by + bh // 2, bx + bw - 8, by + bh - 4, RED)
    c.line(bx + bw // 2, by + bh // 2, bx + bw // 2 + 10, by + 6, RED)
    ns = 5 if h >= 80 else 3
    c.text(x + w - text_width("14M", ns) - 14, y + int(h * 0.30), "14M", ns, RED)


def scene_rbi(c, x, y, w, h):
    # Bank building, a rising gold arrow, and the big figure 6.00%.
    c.rect(x, y, w, h, CREAM)
    bx = x + int(w * 0.07)
    bw, bh = int(w * 0.34), int(h * 0.62)
    by = y + h - 8 - bh
    th = max(6, int(h * 0.12))
    c.triangle(bx - 6, by, bx + bw // 2, by - th, bx + bw + 6, by, NAVY)
    for i in range(4):
        cx = bx + 4 + i * (bw // 4)
        c.rect(cx, by + 4, 8, bh - 8, NAVY)
    c.rect(bx - 4, by + bh - 4, bw + 8, 6, NAVY)
    # rising arrow
    ax0, ay0 = x + int(w * 0.50), y + h - 14
    ax1, ay1 = x + int(w * 0.72), y + 12
    c.line(ax0, ay0, ax1, ay1, GOLD)
    c.line(ax0, ay0, ax1, ay1, GOLD)
    c.triangle(ax1 - 10, ay1 + 2, ax1 + 2, ay1 + 12, ax1, ay1 - 4, GOLD)
    ns = 4 if h >= 80 else 3
    c.text(x + w - text_width("6.00%", ns) - 12, y + int(h * 0.55),
           "6.00%", ns, NAVY)


def scene_papua(c, x, y, w, h):
    # Sombre hills and a small town; the big figure 62, no gore.
    c.rect(x, y, w, h, (198, 182, 158))
    c.triangle(x, y + h - 16, x + int(w * 0.30), y + 8,
               x + int(w * 0.62), y + h - 16, (120, 100, 80))
    c.triangle(x + int(w * 0.45), y + h - 16, x + int(w * 0.72), y + 18,
               x + w - 1, y + h - 16, (150, 126, 100))
    base = y + h - 16
    c.rect(x, base, w, 16, (90, 76, 60))
    for fx in (0.06, 0.16, 0.26, 0.36, 0.46, 0.58, 0.68, 0.78, 0.88):
        hx = x + int(w * fx)
        c.rect(hx, base - 10, 16, 10, (60, 50, 42))
        c.triangle(hx - 2, base - 10, hx + 8, base - 18, hx + 18, base - 10,
                   (40, 34, 28))
    ns = 4 if h >= 80 else 3
    c.text(x + w - text_width("62", ns) - 14, y + 8, "62", ns, DARKRED)


def scene_kim(c, x, y, w, h):
    # Armoured train crossing at dawn; ONE sun low on the horizon.
    c.rect(x, y, w, h, (90, 110, 150))
    c.rect(x, y + int(h * 0.55), w, h - int(h * 0.55), (232, 196, 120))
    c.circle(x + int(w * 0.72), y + int(h * 0.42), 10, GOLD)
    c.circle(x + int(w * 0.72), y + int(h * 0.42), 14, (240, 210, 130))
    c.circle(x + int(w * 0.72), y + int(h * 0.42), 10, GOLD)
    # train
    tx, ty = x + int(w * 0.08), y + int(h * 0.52)
    tw, th = int(w * 0.52), int(h * 0.26)
    c.rect(tx, ty, tw, th, (24, 24, 28))
    c.rect(tx, ty, tw, 4, GOLD)
    for wx in range(tx + 8, tx + tw - 8, 18):
        c.rect(wx, ty + 7, 10, 8, GOLD)
    c.rect(tx + tw - 4, ty - 6, 6, th + 6, (24, 24, 28))
    for wx in range(tx + 10, tx + tw - 6, 20):
        c.circle(wx, ty + th + 3, 3, INK)
    c.hline(x, ty + th + 8, w, INK, 2)
    c.hline(x, ty + th + 11, w, INK, 1)


def scene_sadr(c, x, y, w, h):
    # Crowd with banners in a square.
    c.rect(x, y, w, h, (232, 226, 210))
    c.rect(x, y + int(h * 0.70), w, h - int(h * 0.70), (200, 190, 170))
    # banners on poles, enlarged so they read at thumbnail size
    for bx, col in ((0.12, RED), (0.78, GREEN)):
        px = x + int(w * bx)
        c.vline(px, y + 6, int(h * 0.55), INK, 2)
        c.rect(px, y + 6, int(w * 0.16), 18, col)
        c.rect(px + 6, y + 11, 10, 6, CREAM)
    # two rows of heads and shoulders, varied in height and tone
    for row, ry in enumerate((0.52, 0.72)):
        cy = y + int(h * ry)
        for i, fx in enumerate((0.06, 0.16, 0.26, 0.36, 0.46, 0.56, 0.66,
                                0.76, 0.86, 0.94)):
            hx = x + int(w * fx)
            col = ((40, 40, 44) if (i + row) % 3 == 0 else
                   (90, 60, 40) if (i + row) % 3 == 1 else (120, 90, 60))
            c.circle(hx, cy, 4 + (i % 3), col)
            c.rect(hx - 7, cy + 5, 14, 8 + (i % 2) * 3, col)


def scene_tsmc(c, x, y, w, h):
    # Chip fab with a crane, and the big figure $265bn.
    c.rect(x, y, w, h, (200, 214, 228))
    bx, by = x + int(w * 0.07), y + int(h * 0.30)
    bw, bh = int(w * 0.44), int(h * 0.56)
    c.rect(bx, by, bw, bh, NAVY2)
    for wy in range(by + 8, by + bh - 6, 12):
        for wx in range(bx + 8, bx + bw - 6, 14):
            c.rect(wx, wy, 7, 6, CREAM)
    # crane
    cx = x + int(w * 0.60)
    c.vline(cx, y + 8, int(h * 0.72), INK, 3)
    c.hline(cx, y + 8, int(w * 0.30), INK, 3)
    c.vline(cx + int(w * 0.28), y + 8, 14, INK, 2)
    c.rect(cx + int(w * 0.28) - 5, y + 22, 10, 8, GOLD)
    ns = 4 if h >= 80 else 3
    c.text(x + w - text_width("$265bn", ns) - 12, y + int(h * 0.55),
           "$265bn", ns, NAVY)


def scene_trappes(c, x, y, w, h):
    # National tribute at Les Invalides: gold dome in morning light,
    # flags at half-mast, a quiet crowd below.
    c.rect(x, y, w, h, (186, 204, 228))
    c.rect(x, y + int(h * 0.62), w, h - int(h * 0.62), (214, 206, 188))
    # the Invalides dome (radius scaled to the art; top stays inside)
    dx, base = x + w // 2, y + int(h * 0.62)
    c.rect(dx - 34, base - int(h * 0.42), 68, int(h * 0.42), (96, 84, 66))
    c.rect(dx - 40, base - 6, 80, 6, (80, 70, 54))
    c.circle(dx, base - int(h * 0.30), int(h * 0.28), GOLD)
    c.rect(dx - 2, base - int(h * 0.30) - 8, 4, 8, GOLD)
    c.circle(dx, base - int(h * 0.30) - 10, 2, GOLD)
    # flags at half-mast on either side
    for fx in (0.14, 0.86):
        px = x + int(w * fx)
        c.vline(px, y + 10, int(h * 0.52), INK, 2)
        c.rect(px, y + 16, 16, 9, NAVY)
        c.rect(px + 16, y + 16, 8, 9, CREAM)
        c.rect(px + 24, y + 16, 8, 9, RED)
    # crowd silhouettes along the bottom
    for i, fx in enumerate((0.06, 0.16, 0.26, 0.36, 0.64, 0.74, 0.84, 0.94)):
        hx = x + int(w * fx)
        col = (40, 40, 44) if i % 2 == 0 else (70, 58, 44)
        c.circle(hx, y + h - 12, 5, col)
        c.rect(hx - 7, y + h - 7, 14, 7, col)


def scene_jobs(c, x, y, w, h):
    # Falling jobs bars: four steady months, then the November
    # drop in red, with the in-art figure -6,000.
    c.rect(x, y, w, h, CREAM)
    base = y + h - 8
    bw = int(w * 0.09)
    gap = int(w * 0.035)
    bx = x + int(w * 0.06)
    for i, frac in enumerate((0.62, 0.50, 0.38, 0.28, 0.16)):
        bh = int(h * frac)
        col = RED if i == 4 else NAVY2
        c.rect(bx + i * (bw + gap), base - bh, bw, bh, col)
    # red trend line falling across the bars
    ax0, ay0 = x + int(w * 0.06), y + 10
    ax1, ay1 = x + int(w * 0.52), y + h - 12
    c.line(ax0, ay0, ax1, ay1, RED)
    c.line(ax0, ay0, ax1, ay1, RED)
    c.triangle(ax1 - 12, ay1 - 2, ax1 + 2, ay1 + 8, ax1, ay1 - 6, RED)
    ns = 4 if h >= 80 else 3
    c.text(x + w - text_width("-6,000", ns) - 12, y + int(h * 0.30),
           "-6,000", ns, RED)


SCENES = {1: scene_kyiv, 2: scene_woolworths, 3: scene_rbi, 4: scene_papua,
          5: scene_kim, 6: scene_sadr, 7: scene_tsmc, 8: scene_jobs}


# ---------------------------------------------------------------- stories
# Every item below was checked against reporting dated Friday 4 Dec 2026.
# Events from other days are named in the date-check strip, not here.
# Headlines and decks are written fresh for this page, in the builder's
# own words, inside the template's character budgets.
FEATURED = [
    dict(n=1, region="EASTERN EUROPE", field="CONFLICT",
         art="DAY OF MOURNING",
         head="Kyiv marks Friday mourning for 13 killed in two days",
         deck="A day of mourning, declared for 13 killed in two days.",
         why="The capital stops to grieve while the war goes on.",
         src="Reuters", status="REPORTED"),
    dict(n=2, region="OCEANIA", field="TECHNOLOGY",
         art="14 MILLION RECORDS",
         head="Woolworths breach exposes 14 million records",
         deck="About half of Australia hit in the data theft.",
         why="Half the country learns its records were exposed.",
         src="Reuters", status="REPORTED"),
    dict(n=3, region="SOUTH ASIA", field="ECONOMY",
         art="6.00% REPO RATE",
         head="India lifts repo rate to 6.00% in half-point hike",
         deck="Governor Malhotra sets the rate at 6.00%.",
         src="Reuters", status="OFFICIAL"),
    dict(n=4, region="S.E. ASIA", field="CONFLICT",
         art="62 DEAD",
         head="Papua riot toll put at 62 as police count dead",
         deck="Police put the toll at 62; 69 hurt in the riots.",
         src="Reuters", status="OFFICIAL"),
    dict(n=5, region="EAST ASIA", field="POLITICS",
         art="DAWN RETURN",
         head="Kim crosses home at dawn after China visit",
         deck="First state trip to China in more than 40 years.",
         src="Reuters - KCNA", status="REPORTED"),
    dict(n=6, region="MIDDLE EAST", field="POLITICS",
         art="TENS OF THOUSANDS",
         head="Sadr crowds rally for Baghdad militia crackdown",
         deck="Tens of thousands fill a Baghdad square.",
         src="Reuters", status="REPORTED"),
    dict(n=7, region="NORTH AMERICA", field="ECONOMY",
         art="$265 BILLION",
         head="Trump set to break ground on TSMC's $265bn campus",
         deck="Fifth Phoenix phase due at 2:05 p.m. local time.",
         src="Reuters", status="TODAY"),
    dict(n=8, region="N. AMERICA", field="ECONOMY",
         art="NOVEMBER JOBS",
         head="US job market stalls as payrolls fall 6,000",
         deck="Unemployment holds at 4.0% in November.",
         src="BLS", status="OFFICIAL"),
]

# Also items, in display order (column-major fill). Headline at most
# 38 chars, source short form at most 9 chars, so every line fits its
# 324 px column at scale 1.
ALSO = [
    ("Nasdaq futures slide 2% on AI worries", "Reuters"),
    ("Trappes victims honoured at tribute", "Le Monde"),
    ("Mercosur leaders meet in Montevideo", "Reuters"),
    ("Venezuela puts quake bill at $21.9bn", "Devdisc"),
    ("FTSE 100 tops 11,000 for first time", "Reuters"),
    ("Norway fund buys three UK malls", "Reuters"),
    ("40 nations meet in Paris on dark fleet", "Reuters"),
    ("UK backs 16 storage projects, 7.65 GW", "Reuters"),
    ("Italy win ODI debut, beat Nepal", "Reuters"),
    ("Strikes hit three Ukraine regions", "Kurs"),
    ("OECD lifts UK growth forecast to 1.2%", "Reuters"),
    ("Tusk to visit China on 7-9 December", "Xinhua"),
    ("29 states condemn Belarus at OSCE", "GOV.UK"),
    ("Iran claims 3 tankers struck sea mines", "Reuters"),
    ("Hezbollah calls Friday of rage sit-ins", "AlJazeera"),
    ("Riyadh downs Houthi missile overnight", "AlJazeera"),
    ("Ten leaders meet at Tehran ECO summit", "Press TV"),
    ("Italy hit by 24-hour general strike", "AirHelp"),
    ("Cairo winter craft fair opens Friday", "Cairo"),
    ("CHORUS radar pair rides Falcon 9 up", "FL Today"),
    ("Proteas name squad for England Tests", "IANS"),
    ("Ghana honours farmers on Farmers Day", "GNA"),
    ("Young founders crowned in Cape Town", "JA Africa"),
    ("Kyrgyz cement plant opens, 500 jobs", "CemNet"),
    ("Mirziyoyeva tapped to lead her party", "Reuters"),
    ("ADB backs Uzbek finance with $300m", "ADB"),
    ("Bootleg liquor kills 15 in Odisha", "Reuters"),
    ("ADB funds Bangladesh rail with $245m", "ADB"),
    ("Sri Lanka logs record November visits", "Xinhua"),
    ("Yoon term cut to 23 years on appeal", "Reuters"),
    ("Tesla brings driver aid to China cars", "Reuters"),
    ("Japan weighs JPY70tn defence plan", "Reuters"),
    ("Korea marks first $1tn export year", "Seoul"),
    ("Hong Kong arrests 13 in fraud probe", "Dim Sum"),
    ("Duterte testifies at impeachment trial", "Reuters"),
    ("Anwar urges faster SPM exam resits", "Malay"),
    ("Manila sends ship to face China boats", "PNA"),
    ("ASEAN told to cut ties with junta", "SAC-M"),
    ("Monash IVF reports data breach", "Reuters"),
    ("NSW to end native forest logging", "NSW Govt"),
    ("Rock hits bus screen, driver killed", "Victoria"),
]

# Region breakdown for the counts strip. Counts must sum to the story total.
REGIONS = [("N. AMERICA", 4), ("LATIN AM", 2), ("W. EUROPE", 8),
           ("E. EUROPE", 4), ("MIDDLE EAST", 5), ("N. AFRICA", 1),
           ("SUB-SAHARAN", 3), ("CENTRAL ASIA", 3), ("S. ASIA", 4),
           ("E. ASIA", 6), ("S.E. ASIA", 5), ("OCEANIA", 4)]

# Six numbers, each from a verified 4 Dec story on this page.
NUMBERS = [("14M", "WOOLWORTHS RECORDS"),
           ("62", "PAPUA RIOT TOLL"),
           ("6.00%", "RBI REPO RATE"),
           ("7.65GW", "UK STORAGE APPROVED"),
           ("$1tn", "KOREA EXPORTS"),
           ("40", "NATIONS AT PARIS")]

# Day timeline: (slot name, rest of the slot). Empty rest means the slot
# stays EMPTY -- no verified timed event, so nothing is drawn there.
# MIDDAY holds the verified CHORUS liftoff (12:55 UTC). AFTERNOON holds
# the verified US jobs release (13:30 UTC, BLS).
TIMELINE = [("OVERNIGHT", "Kim returns home"),
            ("MORNING", "07:01 UTC Yoon term cut"),
            ("MIDDAY", "12:55 UTC CHORUS lifts off"),
            ("AFTERNOON", "13:30 UTC Jobs -6,000"),
            ("EVENING", "21:05 UTC TSMC due to dig")]

TICKER = "Mourning in Kyiv \u2022 Kim returns home \u2022 RBI lifts rates \u2022 Papua toll 62"

DATE_CHECK_ITEMS = [
    "Nepal flood toll 5,366 - 3 Dec",
    "Bitcoin -14% - 3 Dec",
    "918 drones claimed - 3 Dec",
    "UBS billionaires pass 3,000 - 3 Dec",
    "UN $2.8bn hunger appeal - 2 Dec",
    "Gaza tents flood in winter rain - 2-3 Dec",
    "Nvidia Senate hearing - 3 Dec",
    "Strongest El Nino - 3 Dec",
    "Kim in Beijing - 3 Dec",
    "India delimitation bills - 3 Dec",
    "Corum quake - 3 Dec",
    "UAE quits Sudan Quad - 2 Dec",
    "Gukesh game 7 draw - 2 Dec",
    "Riemann proof claim - 20 Nov",
    "Gonzalez lands in Venezuela - 3 Dec",
]

STATUS_COLOR = {"REPORTED": TEAL, "OFFICIAL": NAVY2, "CLAIM": RED,
                "CONFIRMED": GREEN, "TODAY": PURPLE}

# 10 fields on the page: Science verified via the CHORUS launch (#28).
FIELDS = 10

# ---------------------------------------------------------------- layout
def chip(c, x, y, label):
    col = STATUS_COLOR.get(label, GREY)
    w = text_width(label, 1) + 10
    c.rect(x, y, w, 13, col)
    c.text(x + 5, y + 3, label, 1, CREAM)
    return w


def badge(c, x, y, n):
    c.circle(x, y, 13, RED)
    c.ring(x, y, 13, CREAM, 2)
    s = str(n)
    c.text(x - text_width(s, 2) // 2, y - 7, s, 2, CREAM)


def card(c, s, x, y, w, h, big):
    # No borders, no panels: the card sits directly on PAPER.
    art_h = 96 if big else 54
    r = 10 if big else 8
    SCENES[s["n"]](c, x, y, w, art_h)
    round_corners(c, x, y, w, art_h, r, PAPER)
    cap_y = y + art_h
    cap_h = 16 if big else 15
    c.rect(x, cap_y, w, cap_h, DARKRED)
    assert len(s["art"]) <= 30, s["art"]
    c.text(x + 8, cap_y + 4, s["art"], 1, CREAM)
    badge(c, x + 20 if big else x + 18, y + 16 if big else y + 14, s["n"])
    kicker = "%d - %s - %s" % (s["n"], s["region"], s["field"])
    assert text_width(kicker, 1) <= (80 if big else 52) * 6 - 1, kicker
    ky = y + art_h + cap_h + 6
    c.text(x + 8, ky, kicker, 1, RED)
    hs = 3 if big else 2
    lh = 26 if big else 16
    lines = c.wrap(s["head"], hs, w - 16)
    assert len(lines) <= 2, s["head"]
    for line in lines:
        assert text_width(line, hs) <= w - 16, line
    hy = ky + 12
    for line in lines:
        c.text(x + 8, hy, line, hs, INK)
        hy += lh
    deck_y = y + (186 if big else 122)
    assert len(s["deck"]) <= (80 if big else 52), s["deck"]
    assert text_width(s["deck"], 1) <= w - 16, s["deck"]
    c.text(x + 8, deck_y, s["deck"], 1, DECKGREY)
    if big:
        why = "WHY IT MATTERS - " + s["why"]
        assert len(why) <= 80, why
        c.text(x + 8, y + 197, "WHY IT MATTERS - ", 1, RED)
        c.text(x + 8 + text_width("WHY IT MATTERS - ", 1), y + 197,
               s["why"], 1, DECKGREY)
    src_y = y + (212 if big else 140)
    assert len(s["src"]) <= 16, s["src"]
    c.text(x + 8, src_y, "SOURCE: " + s["src"], 1, GREY)
    chip(c, x + w - 8 - (text_width(s["status"], 1) + 10),
         src_y - 2, s["status"])


def build():
    n_total = len(FEATURED) + len(ALSO)
    assert n_total == 49, n_total
    assert sum(v for _, v in REGIONS) == n_total, REGIONS
    sources = {s["src"] for s in FEATURED} | {src for _, src in ALSO}
    n_sources = len(sources)

    c = Canvas(W, H, PAPER)
    # ---- navy masthead, full bleed, y 0-166
    c.rect(0, 0, W, 166, NAVY)
    c.text(24, 10, "THE WORLD IN ONE DAY", 2, GOLD)
    kicker_r = "%d STORIES \u2022 12 REGIONS \u2022 ALL TIMES UTC" % n_total
    c.text(W - 24 - text_width(kicker_r, 2), 10, kicker_r, 2, GOLD)
    c.text_center(W // 2, 34, "Friday 4 December 2026", 6, CREAM)
    assert len(TICKER) <= 78, TICKER
    c.text_center(W // 2, 86, TICKER, 2, PALEBLUE)
    c.hline(24, 110, W - 48, GOLD, 2)
    # IN NUMBERS: numbers y 118, labels y 143 (v1 overlapped them).
    c.text(24, 122, "FRIDAY", 1, GOLD)
    c.text(24, 132, "IN NUMBERS", 1, GOLD)
    centers = (239, 377, 516, 654, 792, 931)
    for i, (num, lab) in enumerate(NUMBERS):
        assert len(num) <= 6, num
        assert len(lab) <= 22, lab
        assert text_width(num, 3) <= 130, num
        c.text_center(centers[i], 118, num, 3, GOLD)
        c.text_center(centers[i], 143, lab, 1, CREAM)
    for dx in (308, 446, 585, 723, 861):
        c.vline(dx, 122, 30, DIVIDER, 1)
    # ---- counts strip, y 167-197
    counts1 = ("%d STORIES \u2022 12 REGIONS \u2022 %d SOURCES \u2022 %d FIELDS"
               % (n_total, n_sources, FIELDS))
    c.text_center(W // 2, 171, counts1, 2, INK)
    counts2 = " \u2022 ".join("%s %d" % (name, v) for name, v in REGIONS)
    assert text_width(counts2, 1) <= 1000, counts2
    c.text_center(W // 2, 187, counts2, 1, INK)
    # ---- day timeline, plain row on paper, y 198-217
    for i, (name, rest) in enumerate(TIMELINE):
        if not rest:
            continue  # empty slot: no verified timed event, draw nothing
        assert len(name) + 1 + len(rest) <= 33, (name, rest)
        sx = 24 + i * 200
        c.text(sx, 204, name, 1, RED)
        c.text(sx + text_width(name + " ", 1), 204, rest, 1, INK)
    # ---- featured stories: big cards are #1 Kyiv and #2 Woolworths
    card(c, FEATURED[0], 8, 221, 500, 232, True)
    card(c, FEATURED[1], 516, 221, 500, 232, True)
    xs = (8, 348, 688)
    for row, yy in enumerate((460, 624)):
        for col, xx in enumerate(xs):
            card(c, FEATURED[2 + row * 3 + col], xx, yy, 328, 157, False)
    # ---- and also
    also_rows = -(-len(ALSO) // 3)
    also_leading = 10 if also_rows <= 11 else 9
    also_y0 = 810
    also_end = also_y0 + (also_rows - 1) * also_leading + 7
    c.rect(8, 788, 1008, 20, NAVY)
    c.text(16, 793, "AND ALSO - MORE OF FRIDAY 4 DECEMBER", 2, CREAM)
    c.text(W - 16 - text_width("%d MORE" % len(ALSO), 2), 793,
           "%d MORE" % len(ALSO), 2, GOLD)
    for i, (txt, src) in enumerate(ALSO):
        assert len(txt) <= 38, txt
        assert len(src) <= 9, src
        line = "%d. %s - %s" % (9 + i, txt, src)
        assert text_width(line, 1) <= 324, line
        col, row = divmod(i, also_rows)
        c.text(16 + col * 334, also_y0 + row * also_leading, line, 1, INK)
    # ---- date check strip, pink, full-bleed
    dc_y = also_end + 8
    dc_h = 54
    c.rect(0, dc_y, W, dc_h, PINK)
    c.text(18, dc_y + 5, "DATE CHECK - NOT 4 DECEMBER:", 2, RED)
    body = " \u2022 ".join(DATE_CHECK_ITEMS)
    assert len(body) <= 490, len(body)
    dc_lines = c.wrap(body, 1, 988)
    assert len(dc_lines) <= 3, dc_lines
    for i, line in enumerate(dc_lines):
        c.text(18, dc_y + 22 + i * 10, line, 1, INK)
    # ---- footer
    footer1_y = dc_y + dc_h + 6
    footer2_y = footer1_y + 10
    assert footer2_y + 7 <= 1020, footer2_y
    legend = ("8 FEATURED \u2022 %d MORE \u2022 REPORTED 1 OUTLET \u2022 "
              "OFFICIAL COURT/AGENCY \u2022 TODAY SET FOR TODAY" % len(ALSO))
    c.text_center(W // 2, footer1_y, legend, 1, GREY)
    if VERIFIED:
        c.text_center(
            W // 2, footer2_y,
            "Every story happened, or was first reported, Fri 4 Dec 2026. "
            "Drawn, not photos.", 1, GREY)
    else:
        c.text_center(W // 2, footer2_y,
                      "DRAFT - NOT YET VERIFIED - DO NOT SUBMIT", 1, RED)
    return c


# ---------------------------------------------------------------- png out
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    return out + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def png_bytes(c):
    raw = bytearray()
    for yy in range(H):
        raw.append(0)
        raw += c.px[yy * W * 3:(yy + 1) * W * 3]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + _chunk(b"IEND", b""))


def main():
    data = png_bytes(build())
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
