#!/usr/bin/env python3
"""Sofa Fluff Denial: one editorial cartoon, drawn procedurally.

A golden retriever sits proudly in the middle of an exploded sofa cushion,
one paw raised in a shrug, fluff still on his ear and nose, asking
"WHAT CUSHION?" Pure standard library: shapes are rasterised on a 2x
supersampled canvas, box-downscaled to 1024x1024 and written as a PNG to
/output/entry.png (OUTPUT_PATH overrides, for local rendering).
Deterministic: no randomness, no fonts, no network, no third-party code.
"""
import math
import os
import struct
import zlib

SS = 2                      # supersample factor
SIZE = 1024
W = H = SIZE * SS

INK = (43, 30, 34)
WALL = (20, 78, 88)
WALL_D = (15, 60, 69)
HALO = (247, 232, 193)
FLOOR = (122, 79, 52)
FLOOR_D = (99, 62, 40)
RUG = (178, 58, 52)
RUG_L = (205, 92, 74)
SOFA = (216, 112, 54)
SOFA_L = (235, 143, 79)
SOFA_D = (176, 84, 40)
SHELL = (31, 105, 112)      # torn cushion fabric
SHELL_IN = (244, 228, 196)  # cushion innards side
GOLD = (233, 166, 63)
GOLD_L = (250, 203, 112)
GOLD_D = (194, 122, 36)
CREAM = (254, 233, 187)
FLUFF = (255, 253, 247)
FLUFF_S = (231, 220, 199)
RED = (198, 52, 48)
PINK = (240, 138, 138)
WHITE = (255, 255, 255)


class Canvas:
    """Tiny RGB rasteriser: filled ellipses/polygons and stroked paths."""

    def __init__(self):
        self.px = bytearray(W * H * 3)

    def _span(self, y, x0, x1, colour):
        if y < 0 or y >= H:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(colour) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, colour):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self._span(yy, int(x * SS), int((x + w) * SS) - 1, colour)

    def ellipse(self, cx, cy, rx, ry, colour, rot=0.0):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        cr, sr = math.cos(rot), math.sin(rot)
        ext_y = math.sqrt((rx * sr) ** 2 + (ry * cr) ** 2)
        for yy in range(int(cy - ext_y), int(cy + ext_y) + 1):
            dy = yy - cy
            a = (cr / rx) ** 2 + (sr / ry) ** 2
            b = 2 * dy * cr * sr * (1 / rx ** 2 - 1 / ry ** 2)
            c = (dy * sr / rx) ** 2 + (dy * cr / ry) ** 2 - 1
            disc = b * b - 4 * a * c
            if disc < 0:
                continue
            root = math.sqrt(disc)
            self._span(yy, int(cx + (-b - root) / (2 * a)),
                       int(cx + (-b + root) / (2 * a)), colour)

    def disc(self, cx, cy, r, colour):
        self.ellipse(cx, cy, r, r, colour)

    def poly(self, points, colour):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(yy, int(xs[i]), int(xs[i + 1]), colour)

    def stroke(self, points, width, colour):
        r = width / 2
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS / 2))
            for i in range(steps + 1):
                t = i / steps
                self.disc(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, colour)

    def curve(self, p0, p1, p2, p3, width, colour):
        pts = []
        for i in range(41):
            t = i / 40
            u = 1 - t
            pts.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0]
                        + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                        u ** 3 * p0[1] + 3 * u * u * t * p1[1]
                        + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
        self.stroke(pts, width, colour)

    def arc(self, cx, cy, rx, ry, a0, a1, width, colour):
        pts = [(cx + rx * math.cos(a0 + (a1 - a0) * i / 40),
                cy + ry * math.sin(a0 + (a1 - a0) * i / 40)) for i in range(41)]
        self.stroke(pts, width, colour)

    def rrect(self, x, y, w, h, r, colour):
        self.rect(x + r, y, w - 2 * r, h, colour)
        self.rect(x, y + r, w, h - 2 * r, colour)
        for cx, cy in [(x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)]:
            self.disc(cx, cy, r, colour)

    def outlined_ellipse(self, cx, cy, rx, ry, colour, rot=0.0, ink=7):
        self.ellipse(cx, cy, rx + ink, ry + ink, INK, rot)
        self.ellipse(cx, cy, rx, ry, colour, rot)

    def cloud(self, cx, cy, r):
        """One puff of cushion stuffing: shadowed bumps under white bumps."""
        bumps = [(0, 0, 1.0), (-0.8, 0.3, 0.66), (0.8, 0.3, 0.7),
                 (-0.45, -0.5, 0.6), (0.45, -0.48, 0.64), (0, 0.45, 0.74)]
        for dx, dy, k in bumps:
            self.disc(cx + dx * r, cy + dy * r + r * 0.16, r * k, FLUFF_S)
        for dx, dy, k in bumps:
            self.disc(cx + dx * r, cy + dy * r, r * k, FLUFF)
        self.arc(cx - r * 0.28, cy - r * 0.08, r * 0.4, r * 0.28,
                 math.pi * 0.15, math.pi * 0.85, 3.5, FLUFF_S)

    def spring(self, x, y, height, colour=INK):
        """A popped sofa spring: zigzag with a button flying off the top."""
        pts = []
        turns = 5
        for i in range(turns * 2 + 1):
            pts.append((x + (16 if i % 2 else -16), y - height * i / (turns * 2)))
        self.stroke(pts, 6, colour)
        self.disc(x + 26, y - height - 22, 13, RED)
        self.disc(x + 26, y - height - 22, 5, INK)


# Minimal stroke lettering on a 4x6 grid, just the glyphs the bubble needs.
GLYPH = {
    'A': [[(0, 6), (2, 0), (4, 6)], [(1, 4), (3, 4)]],
    'C': [[(4, 1), (3, 0), (1, 0), (0, 2), (0, 4), (1, 6), (3, 6), (4, 5)]],
    'H': [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    'I': [[(2, 0), (2, 6)], [(0, 0), (4, 0)], [(0, 6), (4, 6)]],
    'N': [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    'O': [[(2, 0), (4, 1), (4, 5), (2, 6), (0, 5), (0, 1), (2, 0)]],
    'S': [[(4, 1), (3, 0), (1, 0), (0, 1), (0, 2), (1, 3), (3, 3), (4, 4), (4, 5), (3, 6), (1, 6), (0, 5)]],
    'T': [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    'U': [[(0, 0), (0, 5), (2, 6), (4, 5), (4, 0)]],
    'W': [[(0, 0), (1, 6), (2, 2), (3, 6), (4, 0)]],
    '?': [[(0, 1), (2, 0), (4, 1), (4, 3), (2, 4), (2, 5)], [(2, 6), (2, 5.7)]],
}


def lettering(cv, text, cx, y, size, colour, width=8):
    advance = size * 0.88
    x = cx - advance * len(text) / 2
    for ch in text:
        for stroke in GLYPH.get(ch, []):
            cv.stroke([(x + gx * size / 6, y + gy * size / 6) for gx, gy in stroke],
                      width, colour)
        x += advance


def paint(cv):
    # ---- room: deep teal wall, halo of innocence behind the suspect ----
    cv.rect(0, 0, SIZE, SIZE, WALL)
    cv.rect(0, 0, SIZE, 26, WALL_D)
    cv.disc(512, 448, 356, HALO)
    cv.arc(512, 448, 356, 356, 0, math.pi * 2, 7, INK)
    cv.rect(0, 812, SIZE, 212, FLOOR)
    for i in range(5):
        cv.stroke([(0, 848 + i * 40), (SIZE, 848 + i * 40)], 3, FLOOR_D)
    cv.ellipse(512, 918, 478, 92, RUG)
    cv.ellipse(512, 918, 398, 70, RUG_L)
    cv.ellipse(512, 918, 318, 50, RUG)

    # crooked picture frame, collateral damage, fluff on its corner
    cv.poly([(64, 92), (268, 64), (288, 226), (84, 254)], INK)
    cv.poly([(82, 108), (252, 84), (268, 212), (98, 236)], (170, 205, 214))
    cv.disc(216, 128, 24, (250, 205, 90))
    cv.poly([(98, 236), (152, 160), (204, 216), (238, 182), (268, 212)], SHELL)
    cv.stroke([(140, 78), (176, 44)], 5, INK)
    cv.cloud(272, 78, 24)

    # ---- sofa: burnt orange, low and wide ----
    cv.rrect(84, 486, 856, 322, 58, INK)
    cv.rrect(96, 474, 832, 322, 54, SOFA)
    cv.rrect(128, 502, 352, 196, 42, SOFA_L)     # back cushions
    cv.rrect(544, 502, 352, 196, 42, SOFA_L)
    cv.rrect(56, 612, 132, 216, 46, SOFA)        # armrests
    cv.rrect(836, 612, 132, 216, 46, SOFA)
    cv.ellipse(122, 632, 62, 34, SOFA_L)
    cv.ellipse(902, 632, 62, 34, SOFA_L)
    cv.rect(112, 820, 36, 46, INK)               # feet
    cv.rect(876, 820, 36, 46, INK)
    cv.cloud(122, 606, 32)                       # fluff landed on both arms
    cv.cloud(902, 600, 36)

    # ---- the exploded cushion: two torn halves flanking the dog ----
    left_half = [(150, 792), (154, 640), (212, 700), (264, 612), (320, 692),
                 (372, 606), (426, 688), (452, 792)]
    right_half = [(572, 792), (598, 688), (652, 606), (704, 692), (760, 612),
                  (812, 700), (870, 640), (874, 792)]
    for half in (left_half, right_half):
        cv.poly(half, SHELL_IN)
        cv.stroke(half[1:-1], 15, SHELL)   # torn fabric lip along the burst seam
        cv.stroke(half + [half[0]], 7, INK)
    cv.poly([(150, 792), (158, 676), (214, 716), (230, 792)], SHELL)
    cv.poly([(874, 792), (866, 676), (810, 716), (794, 792)], SHELL)
    cv.spring(252, 730, 104)                      # springs have escaped
    cv.spring(772, 730, 116)

    # fluff volcano erupting behind his shoulders
    for cx, cy, r in [(356, 640, 56), (668, 640, 58), (512, 668, 52)]:
        cv.cloud(cx, cy, r)

    # tail, wagging with total unconcern
    cv.curve((660, 770), (812, 772), (896, 700), (884, 596), 46, GOLD_D)
    cv.curve((660, 770), (812, 772), (896, 700), (884, 596), 30, GOLD)
    cv.arc(912, 622, 46, 76, -0.9, 0.9, 7, INK)
    cv.arc(942, 622, 46, 76, -0.9, 0.9, 7, INK)

    # ---- the dog: planted proudly in the wreckage ----
    cv.outlined_ellipse(512, 724, 196, 132, GOLD)          # haunches
    cv.outlined_ellipse(512, 622, 134, 152, GOLD)          # chest
    cv.ellipse(512, 648, 88, 112, CREAM)                   # chest blaze
    # left front leg, planted like a statue, paw proprietorial on fluff
    cv.rrect(402, 656, 80, 150, 32, GOLD)
    cv.stroke([(414, 668), (414, 792)], 6, GOLD_D)
    cv.stroke([(470, 668), (470, 792)], 6, GOLD_D)
    cv.cloud(442, 822, 44)
    cv.ellipse(442, 800, 46, 22, GOLD_L)
    cv.stroke([(428, 792), (428, 808)], 4, GOLD_D)
    cv.stroke([(452, 792), (452, 808)], 4, GOLD_D)
    # hind paws poking out of the drifts
    for hx in (352, 672):
        cv.ellipse(hx, 840, 52, 26, GOLD_L)
        cv.stroke([(hx - 16, 826), (hx - 16, 844)], 4, GOLD_D)
        cv.stroke([(hx + 14, 826), (hx + 14, 844)], 4, GOLD_D)
    # right front leg raised in a shrug: "who, me?"
    cv.curve((612, 648), (668, 606), (706, 556), (738, 512), 76, INK)
    cv.curve((612, 648), (668, 606), (706, 556), (738, 512), 60, GOLD)
    cv.outlined_ellipse(752, 486, 56, 64, GOLD_L, rot=-0.3)
    for dx, dy in [(-34, -42), (0, -54), (34, -42)]:
        cv.disc(752 + dx, 486 + dy, 17, GOLD_L)
        cv.arc(752 + dx, 486 + dy, 17, 17, math.pi, math.pi * 2, 4, GOLD_D)
    cv.ellipse(752, 500, 23, 18, PINK)                     # paw pad

    # head, tilted, chin up
    cv.outlined_ellipse(376, 404, 58, 122, GOLD_D, rot=0.3)    # ears
    cv.outlined_ellipse(648, 404, 58, 122, GOLD_D, rot=-0.3)
    cv.ellipse(384, 412, 36, 94, GOLD, rot=0.3)
    cv.ellipse(640, 412, 36, 94, GOLD, rot=-0.3)
    cv.outlined_ellipse(512, 386, 152, 138, GOLD)              # skull
    cv.ellipse(512, 344, 122, 88, GOLD_L)                      # forehead light
    cv.ellipse(512, 462, 92, 66, CREAM)                        # muzzle
    cv.ellipse(512, 432, 40, 28, INK)                          # nose
    cv.ellipse(497, 422, 13, 8, (130, 104, 94))
    cv.stroke([(512, 458), (512, 480)], 6, INK)
    cv.arc(524, 470, 40, 26, 0.15, math.pi - 0.55, 7, INK)     # smug smirk
    cv.ellipse(566, 492, 20, 30, PINK, rot=0.25)               # tongue tip
    # collar and tag
    cv.arc(512, 500, 104, 58, 0.12, math.pi - 0.12, 24, RED)
    cv.disc(512, 560, 19, (250, 205, 90))
    cv.disc(512, 560, 19, (250, 205, 90))
    cv.arc(512, 560, 19, 19, 0, math.pi * 2, 4, INK)
    # eyes sliding up and away from the evidence, brows at maximum innocence
    for cx in (448, 576):
        cv.ellipse(cx, 368, 32, 25, WHITE)
        cv.disc(cx - 13, 358, 13, INK)
        cv.disc(cx - 17, 352, 5, WHITE)
        cv.arc(cx, 360, 33, 24, math.pi * 1.08, math.pi * 1.92, 10, GOLD_D)
        cv.arc(cx, 322, 36, 18, math.pi * 1.12, math.pi * 1.88, 9, GOLD_D)
    # evidence he has not noticed: fluff on ear, head and nose
    cv.cloud(640, 300, 38)
    cv.cloud(452, 258, 30)
    cv.cloud(556, 420, 19)

    # ---- foreground: drifts, airborne tufts, paw-print trail ----
    for cx, cy, r in [(168, 856, 58), (336, 892, 66), (688, 892, 64),
                      (862, 850, 56), (512, 908, 48), (92, 756, 42),
                      (934, 742, 44)]:
        cv.cloud(cx, cy, r)
    for cx, cy, r in [(286, 430, 26), (742, 392, 30), (806, 500, 21),
                      (222, 556, 21), (676, 238, 23), (348, 196, 19)]:
        cv.cloud(cx, cy, r)
    for i, (cx, cy) in enumerate([(150, 952), (238, 928), (326, 952),
                                  (414, 928)]):
        cv.ellipse(cx, cy, 17, 13, FLUFF_S)
        for dx in (-16, 0, 16):
            cv.disc(cx + dx, cy - 17, 7, FLUFF_S)

    # ---- speech bubble: the denial itself ----
    cv.poly([(700, 210), (640, 318), (756, 222)], INK)
    cv.poly([(704, 204), (652, 306), (748, 216)], WHITE)
    cv.rrect(612, 44, 384, 176, 56, INK)
    cv.rrect(620, 52, 368, 160, 50, WHITE)
    lettering(cv, 'WHAT', 804, 78, 42, INK, width=7)
    lettering(cv, 'CUSHION?', 804, 140, 42, INK, width=7)


def write_png(cv, path):
    """Box-downscale the supersampled canvas and write a 1024x1024 PNG."""
    out = bytearray(SIZE * SIZE * 3)
    px = cv.px
    for y in range(SIZE):
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        o = y * SIZE * 3
        for x in range(SIZE):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) // 4
            out[j + 1] = (px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) // 4
            out[j + 2] = (px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) // 4
    raw = b''.join(b'\x00' + bytes(out[y * SIZE * 3:(y + 1) * SIZE * 3])
                   for y in range(SIZE))

    def chunk(tag, data):
        return (struct.pack('>I', len(data)) + tag + data
                + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff))

    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 9))
           + chunk(b'IEND', b''))
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)


if __name__ == '__main__':
    canvas = Canvas()
    paint(canvas)
    target = os.environ.get('OUTPUT_PATH', '/output/entry.png')
    try:
        size = write_png(canvas, target)
    except OSError:
        target = 'entry.png'
        size = write_png(canvas, target)
    print(f'wrote {target} ({size} bytes, {SIZE}x{SIZE})')
