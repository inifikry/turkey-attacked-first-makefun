#!/usr/bin/env python3
"""The Turkey Attacked First.

A guilty dog beside the ruined Christmas dinner, drawn as a deterministic
cartoon with the Python standard library only (no Pillow, no assets, no
network). Renders at 2x and box-downscales for smooth edges, then encodes
a 1024x1024 PNG by hand (zlib + struct) to /output/entry.png.
"""
import binascii
import math
import os
import random
import struct
import zlib

SS = 2
W = H = 1024

INK = (74, 44, 28)
WALL_TOP = (96, 38, 44)
WALL_BOT = (142, 64, 58)
FLOOR = (92, 58, 38)
FLOOR_D = (74, 45, 29)
CREAM = (252, 244, 224)
RED = (178, 34, 44)
GREEN = (34, 102, 62)
GREEN_D = (24, 78, 46)
GOLD = (232, 170, 60)
DOG = (226, 164, 92)
DOG_D = (196, 128, 64)
DOG_L = (246, 205, 150)
GRAVY = (128, 78, 38)
CRAN = (186, 26, 48)
WHITE = (255, 255, 255)
BONE = (250, 244, 228)


class Canvas:
    """Tiny RGB rasterizer on a bytearray, coordinates in output pixels."""

    def __init__(self):
        self.w = W * SS
        self.h = H * SS
        self.px = bytearray(self.w * self.h * 3)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0 * SS), int(y1 * SS)):
            self._span(y, int(x0 * SS), int(x1 * SS) - 1, color)

    def ellipse(self, x0, y0, x1, y1, color, outline=None, width=4):
        if outline is not None:
            self.ellipse(x0, y0, x1, y1, outline)
            self.ellipse(x0 + width, y0 + width, x1 - width, y1 - width,
                         color)
            return
        cx, cy = (x0 + x1) / 2 * SS, (y0 + y1) / 2 * SS
        rx, ry = max(1.0, (x1 - x0) / 2 * SS), max(1.0, (y1 - y0) / 2 * SS)
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(y, int(cx - dx), int(cx + dx), color)

    def circle(self, cx, cy, r, color, outline=None, width=3):
        self.ellipse(cx - r, cy - r, cx + r, cy + r, color, outline, width)

    def poly(self, points, color, outline=None, width=4):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x_a, y_a = pts[i]
                x_b, y_b = pts[(i + 1) % len(pts)]
                if (y_a <= y < y_b) or (y_b <= y < y_a):
                    nodes.append(x_a + (y - y_a) * (x_b - x_a) / (y_b - y_a))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(y, int(nodes[i]), int(nodes[i + 1]), color)
        if outline is not None:
            for i in range(len(points)):
                self.line(points[i], points[(i + 1) % len(points)],
                          outline, width)

    def line(self, p0, p1, color, width=4):
        """Thick round-capped segment, stamped along its length."""
        dist = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        steps = max(1, int(dist / max(1.0, width * 0.35)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(p0[0] + (p1[0] - p0[0]) * t,
                        p0[1] + (p1[1] - p0[1]) * t, width / 2, color)

    def polyline(self, points, color, width=4):
        for i in range(len(points) - 1):
            self.line(points[i], points[i + 1], color, width)

    def arc(self, x0, y0, x1, y1, a0, a1, color, width=4):
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = (x1 - x0) / 2, (y1 - y0) / 2
        steps = max(8, int(abs(a1 - a0) / 4))
        pts = []
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.polyline(pts, color, width)

    def rrect(self, x0, y0, x1, y1, r, color, outline=None, width=4):
        if outline is not None:
            self.rrect(x0, y0, x1, y1, r, outline)
            self.rrect(x0 + width, y0 + width, x1 - width, y1 - width,
                       max(1, r - width), color)
            return
        self.rect(x0 + r, y0, x1 - r, y1, color)
        self.rect(x0, y0 + r, x1, y1 - r, color)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, color)

    def downscale(self):
        """Box-average the 2x buffer down to W x H RGB bytes."""
        out = bytearray(W * H * 3)
        src, sw = self.px, self.w
        for y in range(H):
            r0 = (2 * y) * sw * 3
            r1 = r0 + sw * 3
            o = y * W * 3
            for x in range(W):
                i0 = r0 + x * 6
                i1 = r1 + x * 6
                out[o] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) >> 2
                out[o + 1] = (src[i0 + 1] + src[i0 + 4] +
                              src[i1 + 1] + src[i1 + 4]) >> 2
                out[o + 2] = (src[i0 + 2] + src[i0 + 5] +
                              src[i1 + 2] + src[i1 + 5]) >> 2
                o += 3
        return bytes(out)


def write_png(path, rgb):
    """Encode RGB bytes as a PNG with zlib + struct only."""
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


# Stroke glyphs on a 4x6 grid, just the letters the caption needs.
GLYPHS = {
    "A": [[(0, 6), (2, 0), (4, 6)], [(0.9, 4), (3.1, 4)]],
    "C": [[(4, 1), (2, 0), (0.4, 1.6), (0.4, 4.4), (2, 6), (4, 5)]],
    "D": [[(0, 0), (0, 6)], [(0, 0), (2.6, 0.6), (4, 3), (2.6, 5.4), (0, 6)]],
    "E": [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3, 3)]],
    "F": [[(4, 0), (0, 0), (0, 6)], [(0, 3), (3, 3)]],
    "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    "I": [[(2, 0), (2, 6)], [(0.6, 0), (3.4, 0)], [(0.6, 6), (3.4, 6)]],
    "K": [[(0, 0), (0, 6)], [(4, 0), (0.4, 3.2)], [(1.2, 2.8), (4, 6)]],
    "R": [[(0, 6), (0, 0), (2.8, 0), (4, 1.5), (2.8, 3), (0, 3)],
          [(2.4, 3), (4, 6)]],
    "S": [[(4, 1), (2.2, 0), (0.4, 1.2), (1, 3), (3, 3.6), (3.8, 5),
           (2, 6), (0, 5)]],
    "T": [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    "U": [[(0, 0), (0, 4.6), (2, 6), (4, 4.6), (4, 0)]],
    "Y": [[(0, 0), (2, 2.8), (4, 0)], [(2, 2.8), (2, 6)]],
}


def draw_text(cv, text, cx, cy, color=INK):
    """Centered caption line; glyph cell 22x44, advance 31."""
    advance, ux, uy = 31, 5.5, 7.3
    x = cx - advance * len(text) / 2
    y = cy - 3 * uy
    for ch in text:
        if ch == ".":
            cv.circle(x + 8, y + 6 * uy - 3, 4.5, color)
        elif ch in GLYPHS:
            for stroke in GLYPHS[ch]:
                cv.polyline([(x + gx * ux, y + gy * uy) for gx, gy in stroke],
                            color, 7)
        x += advance


def paw_print(cv, cx, cy, r, color, angle=0):
    a = math.radians(angle)
    ca, sa = math.cos(a), math.sin(a)

    def place(dx, dy, rx, ry):
        x = cx + dx * ca - dy * sa
        y = cy + dx * sa + dy * ca
        cv.ellipse(x - rx, y - ry, x + rx, y + ry, color)

    place(0, r * 0.35, r * 0.85, r * 0.68)
    for dx, dy in ((-1.05, -0.55), (-0.38, -0.95), (0.38, -0.95),
                   (1.05, -0.55)):
        place(dx * r, dy * r, r * 0.34, r * 0.46)


def background(cv, rng):
    for y in range(0, 706, 4):
        t = y / 706
        c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                  for i in range(3))
        cv.rect(0, y, W, y + 4, c)
    cv.rect(0, 706, W, H, FLOOR)
    for y in range(742, H, 52):
        cv.line((0, y), (W, y), FLOOR_D, 3)
    for x in range(60, W, 190):
        cv.line((x, 706), (x - 70, H), FLOOR_D, 3)
    cv.ellipse(70, 820, 970, 1010, (128, 40, 48), INK, 4)
    cv.ellipse(120, 845, 920, 990, (150, 52, 56))
    cv.ellipse(185, 868, 855, 968, (128, 40, 48))
    # snowy window, left, below the speech bubble
    cv.rrect(52, 238, 272, 500, 14, (30, 44, 78), INK, 7)
    cv.circle(212, 292, 30, (246, 238, 200))
    cv.circle(196, 284, 28, (30, 44, 78))
    for _ in range(60):
        x, y = rng.uniform(66, 258), rng.uniform(252, 486)
        r = rng.uniform(2, 5)
        cv.circle(x, y, r, (240, 246, 255))
    cv.poly([(52, 500), (120, 440), (200, 480), (272, 432), (272, 500)],
            (238, 244, 250))
    cv.line((162, 238), (162, 500), INK, 7)
    cv.line((52, 369), (272, 369), INK, 7)
    # garland swags with lights across the top
    for cx in (250, 540, 830):
        pts = [(cx - 260 + i * 20, 20 + 54 * math.sin(math.pi * i / 26))
               for i in range(27)]
        cv.polyline(pts, GREEN_D, 13)
        cv.polyline(pts, GREEN, 8)
        for i in range(2, 26, 3):
            x, y = pts[i]
            col = [(255, 210, 90), (240, 90, 90), (120, 220, 160),
                   (130, 190, 255)][i % 4]
            cv.circle(x, y + 11, 13, tuple(
                int(col[j] * 0.45 + WALL_TOP[j] * 0.55) for j in range(3)))
            cv.circle(x, y + 11, 6, col, INK, 2)
    # Christmas tree peeking in at the right edge
    cv.poly([(1024, 250), (928, 470), (1024, 470)], GREEN_D)
    cv.poly([(1024, 380), (905, 640), (1024, 640)], GREEN)
    cv.poly([(1024, 530), (890, 820), (1024, 820)], GREEN_D)
    for x, y, col in ((985, 420, RED), (962, 560, GOLD), (992, 660, RED),
                      (945, 740, (130, 190, 255)), (1000, 780, GOLD)):
        cv.circle(x, y, 13, col, INK, 3)
        cv.circle(x - 4, y - 4, 4, WHITE)


def ruined_table(cv, rng):
    cv.rrect(128, 690, 164, 884, 8, (70, 42, 26), INK, 4)
    cv.rrect(548, 690, 584, 884, 8, (70, 42, 26), INK, 4)
    # cloth pulled askew, long corner dragged toward the dog
    cv.poly([(78, 592), (646, 592), (612, 806), (520, 772), (430, 820),
             (330, 778), (228, 826), (140, 786), (96, 812)], CREAM, INK, 5)
    cv.poly([(560, 592), (646, 592), (668, 800), (612, 806)],
            (240, 228, 200), INK, 5)
    cv.line((120, 640), (600, 640), (226, 210, 182), 4)
    cv.ellipse(66, 540, 660, 640, (255, 250, 236), INK, 5)
    cv.ellipse(96, 556, 630, 626, (246, 236, 214))
    # red paw prints marching across the cloth toward the dog
    paw_print(cv, 300, 664, 19, CRAN, 18)
    paw_print(cv, 392, 706, 19, CRAN, 24)
    paw_print(cv, 486, 664, 19, CRAN, 18)
    paw_print(cv, 566, 720, 19, CRAN, 28)
    # gravy and cranberry splats down the front of the cloth
    cv.ellipse(172, 644, 258, 688, GRAVY)
    cv.ellipse(196, 628, 240, 660, GRAVY)
    cv.line((232, 682), (232, 730), GRAVY, 8)
    cv.ellipse(222, 722, 244, 748, GRAVY)
    cv.ellipse(424, 724, 502, 758, CRAN)
    cv.ellipse(446, 710, 484, 736, CRAN)
    cv.line((462, 752), (462, 786), CRAN, 8)
    # gravy boat tipped over, spilling; overturned plate; tipped glass
    cv.ellipse(120, 566, 238, 620, (210, 220, 232), INK, 4)
    cv.ellipse(132, 574, 226, 612, GRAVY)
    cv.poly([(226, 584), (300, 606), (238, 618)], GRAVY)
    cv.ellipse(288, 600, 356, 626, GRAVY)
    cv.line((150, 618), (146, 668), GRAVY, 9)
    cv.ellipse(136, 662, 160, 686, GRAVY)
    cv.ellipse(96, 612, 196, 648, (222, 228, 238), INK, 4)
    cv.ellipse(118, 620, 174, 640, (198, 208, 224))
    cv.poly([(566, 560), (612, 540), (626, 566), (584, 584)],
            (190, 220, 240), INK, 4)
    cv.ellipse(540, 566, 606, 592, (150, 30, 50))
    # toppled candle, flame out, smoke curl
    cv.rrect(238, 596, 330, 622, 12, (246, 240, 224), INK, 4)
    cv.ellipse(322, 592, 356, 626, (252, 246, 230), INK, 3)
    cv.line((340, 600), (356, 584), (90, 90, 90), 4)
    cv.arc(344, 552, 384, 592, 200, 340, (150, 150, 150), 4)
    # the turkey: mostly a carcass, ribs showing, one drumstick left
    cv.ellipse(268, 500, 540, 606, (206, 214, 226), INK, 5)
    cv.ellipse(292, 512, 516, 592, (226, 232, 242))
    cv.ellipse(318, 462, 500, 566, (176, 106, 52), INK, 5)
    cv.ellipse(344, 444, 474, 526, (198, 128, 66))
    cv.ellipse(352, 462, 466, 548, (122, 68, 34))
    for i in range(5):
        x = 362 + i * 20
        cv.arc(x, 470, x + 40, 544, 290, 90, BONE, 9)
    # the other drumstick: nothing left but the bare bone
    cv.line((352, 500), (272, 452), BONE, 14)
    cv.ellipse(244, 428, 282, 466, BONE, INK, 4)
    cv.ellipse(262, 448, 298, 484, BONE, INK, 4)
    # remaining drumstick, gnawed
    cv.line((478, 520), (548, 472), BONE, 15)
    cv.ellipse(528, 448, 566, 486, BONE, INK, 4)
    cv.ellipse(550, 462, 584, 500, BONE, INK, 4)
    cv.ellipse(438, 486, 516, 548, (186, 116, 58), INK, 4)
    # cranberry splat, scattered peas and potatoes
    cv.ellipse(300, 556, 392, 592, CRAN)
    for x, y, r in ((288, 566, 9), (404, 574, 8), (352, 596, 7),
                    (318, 540, 6)):
        cv.circle(x, y, r, CRAN)
    for _ in range(46):
        x, y = rng.uniform(110, 620), rng.uniform(556, 622)
        cv.circle(x, y, 7, (96, 168, 84), INK, 2)
    for x, y in ((180, 540), (560, 604), (250, 614)):
        cv.ellipse(x - 20, y - 14, x + 20, y + 14, (238, 206, 150), INK, 3)
    # mess on the floor: peas, broken plate, red paw trail to the dog
    for _ in range(30):
        x, y = rng.uniform(120, 700), rng.uniform(830, 950)
        cv.circle(x, y, 7, (96, 168, 84), INK, 2)
    cv.poly([(240, 906), (330, 890), (348, 922), (262, 936)],
            (222, 228, 238), INK, 4)
    cv.line((262, 912), (326, 906), INK, 3)
    paw_print(cv, 690, 852, 20, CRAN, 96)
    paw_print(cv, 646, 916, 20, CRAN, 100)


def dog(cv):
    # tail thumping guiltily behind
    cv.poly([(884, 820), (990, 742), (1002, 800), (916, 884)], DOG_D, INK, 5)
    cv.ellipse(958, 726, 1006, 786, DOG_L, INK, 4)
    # sitting body, haunches, back feet
    cv.ellipse(612, 520, 934, 958, DOG, INK, 6)
    cv.ellipse(668, 600, 880, 940, DOG_L)
    cv.ellipse(596, 796, 742, 946, DOG, INK, 6)
    cv.ellipse(806, 796, 952, 946, DOG, INK, 6)
    cv.ellipse(612, 898, 756, 962, DOG_L, INK, 5)
    cv.ellipse(800, 898, 944, 962, DOG_L, INK, 5)
    for x in (664, 706, 852, 894):
        cv.line((x, 918), (x, 950), INK, 4)
    # napkin bib, gravy-stained: he dressed for dinner
    cv.poly([(690, 560), (862, 560), (838, 756), (776, 792), (714, 756)],
            CREAM, INK, 5)
    cv.ellipse(716, 634, 800, 694, GRAVY)
    cv.ellipse(742, 614, 790, 654, GRAVY)
    cv.ellipse(706, 664, 748, 700, GRAVY)
    cv.line((786, 690), (786, 730), GRAVY, 8)
    cv.ellipse(776, 722, 798, 750, GRAVY)
    cv.ellipse(788, 696, 840, 738, CRAN)
    cv.ellipse(806, 682, 832, 708, CRAN)
    # front leg down, paw planted "naturally"
    cv.rrect(806, 700, 876, 916, 32, DOG, INK, 6)
    cv.ellipse(794, 884, 892, 956, DOG_L, INK, 5)
    for x in (826, 856):
        cv.line((x, 910), (x, 942), INK, 4)
    # fork hidden behind his back, peeking out on the right
    cv.line((918, 640), (962, 540), (170, 178, 190), 11)
    for dx in (-14, 0, 14):
        cv.line((962 + dx, 540), (966 + dx, 492), (170, 178, 190), 7)
    # raised front paw, pads to camera, smeared red: caught red-pawed
    cv.poly([(668, 640), (600, 560), (560, 600), (620, 720)], DOG, INK, 6)
    cv.ellipse(516, 500, 648, 632, DOG_L, INK, 6)
    paw_print(cv, 582, 572, 34, CRAN, 0)
    cv.ellipse(540, 606, 566, 640, CRAN)
    # ears flattened back in guilt, big front-facing head
    cv.poly([(648, 300), (566, 470), (636, 520), (700, 380)], DOG_D, INK, 6)
    cv.poly([(884, 300), (966, 470), (896, 520), (832, 380)], DOG_D, INK, 6)
    cv.ellipse(610, 222, 922, 584, DOG, INK, 7)
    cv.ellipse(668, 392, 864, 572, DOG_L)
    cv.ellipse(706, 300, 826, 420, (238, 190, 126))
    # Santa hat knocked askew, drumstick bone tucked under it
    cv.line((856, 268), (920, 196), BONE, 14)
    cv.ellipse(900, 168, 940, 208, BONE, INK, 4)
    cv.ellipse(922, 188, 958, 226, BONE, INK, 4)
    cv.poly([(640, 292), (700, 168), (806, 128), (884, 210), (892, 300),
             (766, 262)], RED, INK, 6)
    cv.rrect(628, 258, 904, 322, 30, CREAM, INK, 6)
    cv.circle(706, 158, 30, CREAM, INK, 5)
    # eyebrows raised in overdone innocence
    cv.arc(664, 318, 744, 372, 190, 335, INK, 10)
    cv.arc(788, 318, 868, 372, 205, 350, INK, 10)
    # wide eyes, pupils slid sideways toward the turkey
    for cx in (706, 826):
        cv.ellipse(cx - 42, 356, cx + 42, 446, WHITE, INK, 6)
        cv.ellipse(cx - 40, 378, cx + 2, 428, (52, 34, 22))
        cv.ellipse(cx - 30, 386, cx - 14, 402, WHITE)
    # nose with a cranberry smear on it
    cv.ellipse(724, 442, 808, 502, (52, 34, 30), INK, 5)
    cv.ellipse(742, 452, 776, 472, (120, 96, 92))
    cv.ellipse(788, 478, 822, 510, CRAN)
    # gravy moustache and a drip on the chin
    cv.ellipse(688, 492, 762, 534, GRAVY)
    cv.ellipse(770, 492, 844, 534, GRAVY)
    cv.line((766, 540), (766, 578), GRAVY, 10)
    cv.ellipse(754, 570, 780, 600, GRAVY)
    # tight, toothy, totally-innocent grin
    cv.rrect(696, 512, 836, 562, 22, WHITE, INK, 6)
    for x in (724, 752, 780, 808):
        cv.line((x, 516), (x, 558), INK, 4)
    cv.line((696, 537), (836, 537), INK, 4)
    # blush of shame, sweat drops of panic
    cv.ellipse(640, 452, 700, 492, (236, 150, 128))
    cv.ellipse(832, 452, 892, 492, (236, 150, 128))
    for x, y in ((606, 330), (928, 350), (640, 262)):
        cv.poly([(x, y), (x - 13, y + 30), (x + 13, y + 30)],
                (150, 205, 245), INK, 3)
        cv.ellipse(x - 13, y + 16, x + 13, y + 42, (150, 205, 245), INK, 3)


def speech(cv):
    cv.poly([(540, 176), (668, 268), (470, 200)], WHITE, INK, 5)
    cv.rrect(52, 56, 592, 204, 42, WHITE, INK, 6)
    draw_text(cv, "THE TURKEY", 322, 102)
    draw_text(cv, "ATTACKED FIRST.", 322, 162)


def main():
    rng = random.Random(20261225)
    cv = Canvas()
    background(cv, rng)
    ruined_table(cv, rng)
    dog(cv)
    speech(cv)
    os.makedirs("/output", exist_ok=True)
    write_png("/output/entry.png", cv.downscale())


if __name__ == "__main__":
    main()
