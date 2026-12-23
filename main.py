#!/usr/bin/env python3
"""Caught Red-Pawed: a guilty dog beside the ruined Christmas dinner.

Draws one deterministic cartoon with PIL only (no external assets, no
network) and writes /output/entry.png at 1024x1024.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

SS = 2  # supersample, then downscale for smooth edges
W = H = 1024

# Palet hangat Natal: merah dinding, hijau garland, cokelat anjing.
INK = (74, 44, 28)
WALL_TOP = (96, 38, 44)
WALL_BOT = (140, 62, 58)
FLOOR = (92, 58, 38)
FLOOR_D = (74, 45, 29)
CREAM = (252, 244, 224)
RED = (178, 34, 44)
RED_D = (140, 24, 36)
GREEN = (34, 102, 62)
GREEN_D = (24, 78, 46)
GOLD = (232, 170, 60)
DOG = (226, 164, 92)
DOG_D = (196, 128, 64)
DOG_L = (246, 205, 150)
GRAVY = (128, 78, 38)
CRAN = (186, 26, 48)

img = Image.new("RGB", (W * SS, H * SS), WALL_BOT)
d = ImageDraw.Draw(img, "RGBA")


def s(v):
    return v * SS


def box(x0, y0, x1, y1):
    return [s(x0), s(y0), s(x1), s(y1)]


def ell(x0, y0, x1, y1, fill, outline=None, width=1):
    d.ellipse(box(x0, y0, x1, y1), fill=fill,
              outline=outline, width=s(width) if outline else 1)


def rrect(x0, y0, x1, y1, r, fill, outline=None, width=1):
    d.rounded_rectangle(box(x0, y0, x1, y1), radius=s(r), fill=fill,
                        outline=outline, width=s(width) if outline else 1)


def poly(points, fill, outline=None, width=1):
    pts = [(s(x), s(y)) for x, y in points]
    d.polygon(pts, fill=fill)
    if outline:
        d.line(pts + [pts[0]], fill=outline, width=s(width), joint="curve")


def line(points, fill, width=3):
    d.line([(s(x), s(y)) for x, y in points], fill=fill,
           width=s(width), joint="curve")


def arc(x0, y0, x1, y1, a0, a1, fill, width=3):
    d.arc(box(x0, y0, x1, y1), a0, a1, fill=fill, width=s(width))


def font(size):
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, s(size))
    try:
        return ImageFont.load_default(size=s(size))
    except TypeError:
        return ImageFont.load_default()


def paw_print(cx, cy, r, color, angle=0):
    """One paw print: main pad plus four toes, rotated by angle degrees."""
    a = math.radians(angle)
    ca, sa = math.cos(a), math.sin(a)

    def place(dx, dy, rx, ry):
        x = cx + dx * ca - dy * sa
        y = cy + dx * sa + dy * ca
        ell(x - rx, y - ry, x + rx, y + ry, color)

    place(0, r * 0.35, r * 0.85, r * 0.68)
    for dx, dy in ((-1.05, -0.55), (-0.38, -0.95), (0.38, -0.95), (1.05, -0.55)):
        place(dx * r, dy * r, r * 0.34, r * 0.46)


def background(rng):
    """Dinding, lantai, jendela bersalju, garland, dan pohon di kanan."""
    # wall gradient
    for y in range(0, 706, 4):
        t = y / 706
        c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                  for i in range(3))
        d.rectangle(box(0, y, W, y + 4), fill=c)
    # floor planks
    d.rectangle(box(0, 706, W, H), fill=FLOOR)
    for i, y in enumerate(range(742, H, 52)):
        line([(0, y), (W, y)], FLOOR_D, 3)
    for x in range(60, W, 190):
        line([(x, 706), (x - 70, H)], FLOOR_D, 3)
    # rug
    ell(70, 820, 970, 1010, (128, 40, 48), INK, 4)
    ell(120, 845, 920, 990, (150, 52, 56))
    ell(185, 868, 855, 968, (128, 40, 48))
    # window with snow, left
    rrect(52, 64, 292, 392, 14, (30, 44, 78), INK, 7)
    ell(196, 92, 256, 152, (246, 238, 200))
    ell(182, 86, 240, 146, (30, 44, 78))
    for _ in range(70):
        x, y = rng.uniform(66, 278), rng.uniform(78, 378)
        r = rng.uniform(2, 5)
        ell(x - r, y - r, x + r, y + r, (240, 246, 255))
    poly([(52, 392), (120, 330), (200, 372), (292, 322), (292, 392)],
         (238, 244, 250))
    line([(172, 64), (172, 392)], INK, 7)
    line([(52, 228), (292, 228)], INK, 7)
    # garland swag with lights across the top
    for cx in (250, 540, 830):
        pts = [(cx - 260 + i * 20,
                26 + 62 * math.sin(math.pi * i / 26)) for i in range(27)]
        line(pts, GREEN_D, 13)
        line(pts, GREEN, 8)
        for i in range(2, 26, 3):
            x, y = pts[i]
            col = [(255, 210, 90), (240, 90, 90), (120, 220, 160),
                   (130, 190, 255)][i % 4]
            ell(x - 13, y - 2, x + 13, y + 24, col + (70,))
            ell(x - 6, y + 5, x + 6, y + 17, col, INK, 2)
    # Christmas tree peeking in at the right edge
    poly([(1024, 250), (928, 470), (1024, 470)], GREEN_D)
    poly([(1024, 380), (905, 640), (1024, 640)], GREEN)
    poly([(1024, 530), (890, 820), (1024, 820)], GREEN_D)
    for x, y, col in ((985, 420, RED), (962, 560, GOLD), (992, 660, RED),
                      (945, 740, (130, 190, 255)), (1000, 780, GOLD)):
        ell(x - 13, y - 13, x + 13, y + 13, col, INK, 3)
        ell(x - 5, y - 8, x + 2, y - 1, (255, 255, 255))


def ruined_table(rng):
    # table legs and pulled-askew cloth
    rrect(128, 690, 164, 884, 8, (70, 42, 26), INK, 4)
    rrect(548, 690, 584, 884, 8, (70, 42, 26), INK, 4)
    poly([(78, 592), (646, 592), (612, 806), (520, 772), (430, 820),
          (330, 778), (228, 826), (140, 786), (96, 812)], CREAM, INK, 5)
    # cloth dragged toward the dog: long corner hanging at right
    poly([(560, 592), (646, 592), (668, 800), (612, 806)], (240, 228, 200),
         INK, 5)
    line([(120, 640), (600, 640)], (226, 210, 182), 4)
    # tabletop
    ell(66, 540, 660, 640, (255, 250, 236), INK, 5)
    ell(96, 556, 630, 626, (246, 236, 214))
    # red paw prints marching across the cloth toward the dog
    paw_print(300, 664, 19, CRAN, 18)
    paw_print(392, 706, 19, CRAN, 24)
    paw_print(486, 664, 19, CRAN, 18)
    paw_print(566, 720, 19, CRAN, 28)
    # gravy and cranberry splats down the front of the cloth
    ell(172, 644, 258, 688, GRAVY)
    ell(196, 628, 240, 660, GRAVY)
    line([(232, 682), (232, 730)], GRAVY, 8)
    ell(222, 722, 244, 748, GRAVY)
    ell(424, 724, 502, 758, CRAN)
    ell(446, 710, 484, 736, CRAN)
    line([(462, 752), (462, 786)], CRAN, 8)
    # gravy boat tipped over, spilling
    ell(120, 566, 238, 620, (210, 220, 232), INK, 4)
    ell(132, 574, 226, 612, GRAVY)
    poly([(226, 584), (300, 606), (238, 618)], GRAVY)
    ell(288, 600, 356, 626, GRAVY)
    line([(150, 618), (146, 668)], GRAVY, 9)
    ell(136, 662, 160, 686, GRAVY)
    # overturned plate and a tipped glass
    ell(96, 612, 196, 648, (222, 228, 238), INK, 4)
    ell(118, 620, 174, 640, (198, 208, 224))
    poly([(566, 560), (612, 540), (626, 566), (584, 584)],
         (190, 220, 240), INK, 4)
    ell(540, 566, 606, 592, (150, 30, 50))
    # toppled candle, flame out, wax puddle
    rrect(238, 596, 330, 622, 12, (246, 240, 224), INK, 4)
    ell(322, 592, 356, 626, (252, 246, 230), INK, 3)
    line([(340, 600), (356, 584)], (90, 90, 90), 4)
    arc(344, 552, 384, 592, 200, 340, (150, 150, 150), 4)
    # the turkey: mostly a carcass, one drumstick left, ribs showing
    ell(268, 500, 540, 606, (206, 214, 226), INK, 5)      # platter
    ell(292, 512, 516, 592, (226, 232, 242))
    ell(318, 462, 500, 566, (176, 106, 52), INK, 5)       # body
    ell(344, 444, 474, 526, (198, 128, 66))
    ell(352, 462, 466, 548, (122, 68, 34))                 # carved hollow
    for i in range(5):                                     # rib bones
        x = 362 + i * 20
        arc(x, 470, x + 40, 544, 290, 90, (250, 244, 228), 9)
    # the other drumstick: nothing left but the bare bone
    line([(352, 500), (272, 452)], (250, 244, 228), 14)
    ell(244, 428, 282, 466, (250, 244, 228), INK, 4)
    ell(262, 448, 298, 484, (250, 244, 228), INK, 4)
    # remaining drumstick, gnawed
    line([(478, 520), (548, 472)], (250, 244, 228), 15)
    ell(528, 448, 566, 486, (250, 244, 228), INK, 4)
    ell(550, 462, 584, 500, (250, 244, 228), INK, 4)
    ell(438, 486, 516, 548, (186, 116, 58), INK, 4)
    # cranberry splat and scattered peas / sprouts / potatoes
    ell(300, 556, 392, 592, CRAN)
    for x, y, r in ((288, 566, 9), (404, 574, 8), (352, 596, 7), (318, 540, 6)):
        ell(x - r, y - r, x + r, y + r, CRAN)
    for _ in range(46):
        x, y = rng.uniform(110, 620), rng.uniform(556, 622)
        ell(x - 7, y - 7, x + 7, y + 7, (96, 168, 84), INK, 2)
    for x, y in ((180, 540), (560, 604), (250, 614)):
        ell(x - 20, y - 14, x + 20, y + 14, (238, 206, 150), INK, 3)
    # mess on the floor: peas, a sprout, broken plate, red paw trail
    for _ in range(30):
        x, y = rng.uniform(120, 700), rng.uniform(830, 950)
        ell(x - 7, y - 7, x + 7, y + 7, (96, 168, 84), INK, 2)
    poly([(240, 906), (330, 890), (348, 922), (262, 936)], (222, 228, 238),
         INK, 4)
    line([(262, 912), (326, 906)], INK, 3)
    paw_print(690, 852, 20, CRAN, 96)
    paw_print(646, 916, 20, CRAN, 100)


def dog():
    """Anjing bersalah: kaki merah terangkat, bib kotor, senyum polos."""
    # tail thumping guiltily behind
    poly([(884, 820), (990, 742), (1002, 800), (916, 884)], DOG_D, INK, 5)
    ell(958, 726, 1006, 786, DOG_L, INK, 4)
    # sitting body
    ell(612, 520, 934, 958, DOG, INK, 6)
    ell(668, 600, 880, 940, DOG_L)
    # haunches and back feet
    ell(596, 796, 742, 946, DOG, INK, 6)
    ell(806, 796, 952, 946, DOG, INK, 6)
    ell(612, 898, 756, 962, DOG_L, INK, 5)
    ell(800, 898, 944, 962, DOG_L, INK, 5)
    for x in (664, 706, 852, 894):
        line([(x, 918), (x, 950)], INK, 4)
    # napkin bib, gravy-stained (he dressed for dinner)
    poly([(690, 560), (862, 560), (838, 756), (776, 792), (714, 756)],
         CREAM, INK, 5)
    ell(716, 634, 800, 694, GRAVY)
    ell(742, 614, 790, 654, GRAVY)
    ell(706, 664, 748, 700, GRAVY)
    line([(786, 690), (786, 730)], GRAVY, 8)
    ell(776, 722, 798, 750, GRAVY)
    ell(788, 696, 840, 738, CRAN)
    ell(806, 682, 832, 708, CRAN)
    # front leg down, paw planted "naturally"
    rrect(806, 700, 876, 916, 32, DOG, INK, 6)
    ell(794, 884, 892, 956, DOG_L, INK, 5)
    for x in (826, 856):
        line([(x, 910), (x, 942)], INK, 4)
    # fork hidden behind his back, peeking out on the right
    line([(918, 640), (962, 540)], (170, 178, 190), 11)
    for dx in (-14, 0, 14):
        line([(962 + dx, 540), (966 + dx, 492)], (170, 178, 190), 7)
    # raised front paw, pads to camera, smeared red: caught red-pawed
    poly([(668, 640), (600, 560), (560, 600), (620, 720)], DOG, INK, 6)
    ell(516, 500, 648, 632, DOG_L, INK, 6)
    paw_print(582, 572, 34, CRAN, 0)
    ell(540, 606, 566, 640, CRAN)  # drip off the paw
    # ears, flattened back in guilt
    poly([(648, 300), (566, 470), (636, 520), (700, 380)], DOG_D, INK, 6)
    poly([(884, 300), (966, 470), (896, 520), (832, 380)], DOG_D, INK, 6)
    # head, big and front-facing
    ell(610, 222, 922, 584, DOG, INK, 7)
    ell(668, 392, 864, 572, DOG_L)          # muzzle
    ell(706, 300, 826, 420, (238, 190, 126))  # forehead light
    # Santa hat, knocked askew, drumstick bone tucked under it
    line([(856, 268), (920, 196)], (250, 244, 228), 14)
    ell(900, 168, 940, 208, (250, 244, 228), INK, 4)
    ell(922, 188, 958, 226, (250, 244, 228), INK, 4)
    poly([(640, 292), (700, 168), (806, 128), (884, 210), (892, 300),
          (766, 262)], RED, INK, 6)
    rrect(628, 258, 904, 322, 30, CREAM, INK, 6)
    ell(676, 128, 736, 188, CREAM, INK, 5)
    # eyebrows raised in overdone innocence
    arc(664, 318, 744, 372, 190, 335, INK, 10)
    arc(788, 318, 868, 372, 205, 350, INK, 10)
    # wide eyes, pupils slid sideways toward the turkey
    for cx in (706, 826):
        ell(cx - 42, 356, cx + 42, 446, (255, 255, 255), INK, 6)
        ell(cx - 40, 378, cx + 2, 428, (52, 34, 22))
        ell(cx - 30, 386, cx - 14, 402, (255, 255, 255))
    # nose with a cranberry smear on it
    ell(724, 442, 808, 502, (52, 34, 30), INK, 5)
    ell(742, 452, 776, 472, (120, 96, 92))
    ell(788, 478, 822, 510, CRAN)
    # gravy moustache and a drip on the chin
    ell(688, 492, 762, 534, GRAVY)
    ell(770, 492, 844, 534, GRAVY)
    line([(766, 540), (766, 578)], GRAVY, 10)
    ell(754, 570, 780, 600, GRAVY)
    # tight, toothy, totally-innocent grin
    rrect(696, 512, 836, 562, 22, (255, 255, 255), INK, 6)
    for x in (724, 752, 780, 808):
        line([(x, 516), (x, 558)], INK, 4)
    line([(696, 537), (836, 537)], INK, 4)
    # blush of shame
    ell(640, 452, 700, 492, (232, 130, 110, 120))
    ell(832, 452, 892, 492, (232, 130, 110, 120))
    # sweat drops of panic
    for x, y in ((606, 330), (928, 350), (640, 262)):
        poly([(x, y), (x - 13, y + 30), (x + 13, y + 30)], (150, 205, 245),
             INK, 3)
        ell(x - 13, y + 16, x + 13, y + 42, (150, 205, 245), INK, 3)


def speech():
    poly([(560, 168), (668, 268), (492, 196)], (255, 255, 255), INK, 5)
    rrect(238, 62, 668, 196, 42, (255, 255, 255), INK, 6)
    f = font(47)
    d.text((s(453), s(104)), "The turkey", font=f, fill=INK, anchor="mm")
    d.text((s(453), s(156)), "attacked first.", font=f, fill=INK, anchor="mm")


def main():
    rng = random.Random(20261225)
    background(rng)
    ruined_table(rng)
    dog()
    speech()
    out = img.resize((W, H), Image.LANCZOS)
    os.makedirs("/output", exist_ok=True)
    out.save("/output/entry.png", optimize=True)


if __name__ == "__main__":
    main()

