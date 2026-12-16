#!/usr/bin/env python3
"""Totally Fine: a snowman's first shift selling ice cream at the beach.

Pure-stdlib procedural picture. Drawn at twice size and box-downsampled
for smooth edges, then written as a deterministic 1024x1024 PNG.
"""

import math
import os
import struct
import zlib

W = 1024
SS = 2
S = W * SS
OUT = "/output/entry.png"

# Palette: sunny children's-book colours with a deep teal ink.
INK = (31, 74, 96)
SKY_TOP = (84, 190, 242)
SKY_LOW = (205, 243, 255)
SEA = (24, 174, 190)
SEA_DEEP = (13, 140, 168)
SAND = (250, 216, 145)
SAND_DARK = (238, 192, 112)
SUN = (255, 205, 54)
SUN_CORE = (255, 226, 110)
WHITE = (255, 255, 255)
SNOW = (250, 253, 255)
SNOW_SHADE = (205, 232, 246)
PUDDLE = (150, 218, 244)
CORAL = (244, 92, 84)
PINK = (255, 143, 171)
MINT = (111, 220, 178)
TEAL = (20, 154, 158)
YELLOW = (255, 196, 64)
ORANGE = (245, 128, 42)
BROWN = (122, 76, 44)
CHOC = (128, 82, 54)
CREAM = (255, 244, 214)

px = bytearray(S * S * 3)


def put(x, y, color, alpha=1.0):
    if 0 <= x < S and 0 <= y < S:
        i = (y * S + x) * 3
        if alpha >= 1.0:
            px[i], px[i + 1], px[i + 2] = color
        else:
            px[i] = int(px[i] * (1 - alpha) + color[0] * alpha)
            px[i + 1] = int(px[i + 1] * (1 - alpha) + color[1] * alpha)
            px[i + 2] = int(px[i + 2] * (1 - alpha) + color[2] * alpha)


def rect(x0, y0, x1, y1, color, alpha=1.0):
    for y in range(int(y0 * SS), int(y1 * SS)):
        for x in range(int(x0 * SS), int(x1 * SS)):
            put(x, y, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    x0, x1 = int((cx - rx) * SS), int((cx + rx) * SS) + 1
    y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS) + 1
    for y in range(y0, y1):
        dy = ((y + 0.5) / SS - cy) / ry
        if abs(dy) > 1:
            continue
        dx = rx * math.sqrt(1 - dy * dy)
        for x in range(int((cx - dx) * SS), int((cx + dx) * SS) + 1):
            put(x, y, color, alpha)


def circle(cx, cy, r, color, alpha=1.0):
    ellipse(cx, cy, r, r, color, alpha)


def polygon(points, color, alpha=1.0):
    ys = [p[1] for p in points]
    for yi in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        y = (yi + 0.5) / SS
        nodes = []
        for i in range(len(points)):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % len(points)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(int(nodes[i] * SS), int(nodes[i + 1] * SS) + 1):
                put(x, yi, color, alpha)


def capsule(x1, y1, x2, y2, width, color, alpha=1.0):
    r = width / 2
    x0, x3 = int((min(x1, x2) - r) * SS), int((max(x1, x2) + r) * SS) + 1
    y0, y3 = int((min(y1, y2) - r) * SS), int((max(y1, y2) + r) * SS) + 1
    vx, vy = x2 - x1, y2 - y1
    length2 = vx * vx + vy * vy or 1.0
    for yi in range(y0, y3):
        y = (yi + 0.5) / SS
        for xi in range(x0, x3):
            x = (xi + 0.5) / SS
            t = max(0.0, min(1.0, ((x - x1) * vx + (y - y1) * vy) / length2))
            if (x - x1 - t * vx) ** 2 + (y - y1 - t * vy) ** 2 <= r * r:
                put(xi, yi, color, alpha)


def polyline(points, width, color, alpha=1.0):
    for a, b in zip(points, points[1:]):
        capsule(a[0], a[1], b[0], b[1], width, color, alpha)


def arc(cx, cy, r, start_deg, end_deg, width, color, alpha=1.0):
    steps = max(12, int(abs(end_deg - start_deg) / 4))
    pts = []
    for i in range(steps + 1):
        a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    polyline(pts, width, color, alpha)


def rounded_rect(x0, y0, x1, y1, r, color, alpha=1.0):
    rect(x0 + r, y0, x1 - r, y1, color, alpha)
    rect(x0, y0 + r, x1, y1 - r, color, alpha)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, color, alpha)


def outlined_ellipse(cx, cy, rx, ry, fill, line=7):
    ellipse(cx, cy, rx + line, ry + line, INK)
    ellipse(cx, cy, rx, ry, fill)


def drop(cx, cy, size, color, tilt=0.0):
    pts = []
    for i in range(25):
        a = math.pi * 2 * i / 24
        # Teardrop: narrow at the top, round at the bottom.
        rr = size * (0.55 + 0.45 * math.sin(a)) if math.sin(a) > 0 else size * 0.45
        x = cx + rr * math.cos(a) * 0.72 + tilt * (-math.sin(a))
        y = cy + rr * math.sin(a)
        pts.append((x, y))
    polygon(pts, color)


FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    " ": ("00000",) * 7,
}


def text_width(s, unit):
    return len(s) * 6 * unit - unit


def draw_text(s, cx, y, unit, color):
    x = cx - text_width(s, unit) / 2
    for ch in s:
        glyph = FONT[ch]
        for row, line in enumerate(glyph):
            for col, bit in enumerate(line):
                if bit == "1":
                    rect(x + col * unit, y + row * unit,
                         x + (col + 1) * unit,
                         y + (row + 1) * unit, color)
        x += 6 * unit


def background():
    # Sky gradient.
    for yi in range(int(560 * SS)):
        t = yi / (560 * SS)
        color = tuple(int(SKY_TOP[i] + (SKY_LOW[i] - SKY_TOP[i]) * t)
                      for i in range(3))
        for xi in range(S):
            put(xi, yi, color)

    # Sun with chunky rays and a knowing smirk.
    for i in range(12):
        a = math.radians(i * 30 + 8)
        capsule(858 + 104 * math.cos(a), 148 + 104 * math.sin(a),
                858 + 142 * math.cos(a), 148 + 142 * math.sin(a), 17, SUN)
    outlined_ellipse(858, 148, 88, 88, SUN_CORE, 6)
    circle(828, 132, 8, INK)
    arc(884, 130, 17, 185, 345, 7, INK)          # wink
    arc(858, 152, 38, 25, 130, 8, INK)           # smirk
    ellipse(806, 168, 17, 10, (255, 176, 92))
    ellipse(912, 168, 17, 10, (255, 176, 92))

    # One small cloud, keeping well away from the action.
    for cx, cy, rx, ry in ((610, 118, 72, 30), (660, 100, 55, 36),
                           (560, 104, 45, 27)):
        ellipse(cx, cy, rx, ry, WHITE, 0.92)

    # Sea, with scalloped foam where it meets the sand.
    rect(0, 528, 1024, 716, SEA)
    rect(0, 528, 1024, 560, SEA_DEEP)
    for i, x in enumerate(range(-20, 1060, 92)):
        ellipse(x + (34 if i % 2 else 0), 600 + (i % 3) * 34, 42, 9,
                WHITE, 0.5)
    # A distant gull, for a little life in the sky.
    arc(548, 300, 22, 200, 330, 6, INK)
    arc(590, 300, 22, 210, 340, 6, INK)

    # Sand.
    polygon([(0, 700), (1024, 664), (1024, 1024), (0, 1024)], SAND)
    for x in range(-30, 1070, 86):
        ellipse(x, 706 - x * 0.018, 48, 13, WHITE, 0.85)
    # Deterministic speckles (a tiny LCG, so every run matches).
    seed = 20261216
    for _ in range(340):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % 1024
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = 730 + seed % 280
        ellipse(x, y, 3.2, 1.8, SAND_DARK, 0.55)


def cart():
    # Parasol: its shade lands on the cart, pointedly not on the seller.
    ellipse(806, 902, 190, 34, (214, 164, 92), 0.55)
    capsule(792, 392, 818, 700, 13, BROWN)
    # Alternating canopy wedges.
    cx, cy = 792, 430
    for i in range(8):
        a0 = math.radians(180 + i * 22.5)
        a1 = math.radians(180 + (i + 1) * 22.5)
        pts = [(cx, cy)]
        for j in range(7):
            a = a0 + (a1 - a0) * j / 6
            pts.append((cx + 238 * math.cos(a), cy + 118 * math.sin(a)))
        polygon(pts, CORAL if i % 2 == 0 else CREAM)
    # Elliptical canopy outline plus a scalloped lower edge.
    rim = [(cx + 238 * math.cos(math.radians(180 + i * 5)),
            cy + 118 * math.sin(math.radians(180 + i * 5)))
           for i in range(37)]
    polyline(rim, 6, INK)
    for i in range(8):
        sx = cx - 238 + (i + 0.5) * 59.5
        ellipse(sx, cy + 2, 30, 14, CORAL if i % 2 == 0 else CREAM)
        scallop = [(sx + 30 * math.cos(math.radians(j * 10)),
                    cy + 2 + 14 * math.sin(math.radians(j * 10)))
                   for j in range(19)]
        polyline(scallop, 4, INK)
    circle(cx, cy - 122, 13, YELLOW)
    circle(cx, cy - 122, 13, INK, 0.0)

    # Cart body.
    rounded_rect(628, 646, 958, 876, 26, INK)
    rounded_rect(636, 654, 950, 868, 20, CREAM)
    for i, x in enumerate(range(656, 940, 48)):
        if i % 2 == 0:
            rect(x, 760, x + 24, 860, PINK, 0.75)
    # Glass case and three proud scoops.
    rounded_rect(656, 612, 930, 742, 22, INK)
    rounded_rect(664, 620, 922, 734, 16, (214, 246, 255))
    for cx, color in ((724, PINK), (793, MINT), (862, CHOC)):
        polygon([(cx - 30, 700), (cx + 30, 700), (cx, 734)], (222, 166, 96))
        circle(cx, 676, 39, color)
        circle(cx - 13, 662, 9, WHITE, 0.65)
    capsule(684, 640, 756, 716, 10, WHITE, 0.55)
    # Sign, handle and wheels.
    rounded_rect(668, 762, 918, 824, 16, TEAL)
    draw_text("ICE CREAM", 793, 778, 4.4, WHITE)
    for cx in (696, 892):
        circle(cx, 884, 40, INK)
        circle(cx, 884, 27, CORAL)
        circle(cx, 884, 9, CREAM)


def snowman():
    # His puddle: the evidence he is bravely ignoring.
    ellipse(386, 934, 292, 56, PUDDLE)
    ellipse(386, 928, 258, 44, (190, 232, 250))
    for cx, cy, rx in ((150, 918, 54), (622, 946, 66), (500, 972, 80)):
        ellipse(cx, cy, rx, 18, PUDDLE, 0.8)
    ellipse(386, 900, 224, 34, (214, 164, 92), 0.35)

    # Stick arms first, so the body overlaps their shoulders.
    # Left arm proudly offers a cone; right arm gives a thumbs-up.
    polyline([(286, 642), (196, 600), (142, 548)], 17, BROWN)
    polyline([(142, 548), (112, 512)], 11, BROWN)
    polyline([(142, 548), (164, 506)], 11, BROWN)
    polyline([(492, 636), (584, 574), (626, 486)], 17, BROWN)
    polyline([(626, 486), (606, 438)], 12, BROWN)
    polyline([(626, 486), (650, 442)], 12, BROWN)
    polyline([(626, 486), (664, 478)], 12, BROWN)

    # Slumped bottom snowball, then the middle one.
    outlined_ellipse(390, 822, 202, 122, SNOW, 7)
    ellipse(300, 884, 118, 42, SNOW_SHADE, 0.65)
    # Meltwater spilling over the slumped base into the puddle.
    for cx in (250, 390, 530):
        drop(cx, 922, 26, (150, 214, 244))
    ellipse(390, 946, 150, 20, PUDDLE, 0.65)
    outlined_ellipse(392, 650, 158, 150, SNOW, 7)
    ellipse(316, 716, 82, 58, SNOW_SHADE, 0.55)

    # Apron: teal, striped, with straps, a pocket and a scalloped hem.
    capsule(338, 584, 362, 548, 13, TEAL)
    capsule(446, 584, 422, 548, 13, TEAL)
    polygon([(330, 576), (454, 576), (496, 838), (288, 838)], INK)
    polygon([(338, 584), (446, 584), (486, 830), (298, 830)], TEAL)
    for x in (356, 392, 428):
        polygon([(x, 590), (x + 15, 590), (x + 24, 824), (x - 7, 824)],
                WHITE, 0.28)
    capsule(330, 690, 462, 690, 8, (16, 126, 132))
    rounded_rect(350, 744, 436, 812, 14, (16, 126, 132))
    capsule(350, 744, 436, 744, 7, INK)
    circle(393, 776, 12, YELLOW)
    for i in range(6):
        ellipse(318 + i * 30, 834, 17, 10, TEAL)
    # Bow tie above the apron.
    polygon([(392, 560), (338, 532), (338, 588)], CORAL)
    polygon([(392, 560), (446, 532), (446, 588)], CORAL)
    circle(392, 560, 15, (205, 58, 58))
    # DAY 1 badge.
    outlined_ellipse(468, 640, 56, 42, YELLOW, 5)
    draw_text("DAY", 468, 614, 3.4, INK)
    draw_text("1", 468, 640, 3.4, INK)

    # Head, slightly lopsided from the heat.
    outlined_ellipse(398, 420, 128, 122, SNOW, 7)
    ellipse(332, 486, 62, 38, SNOW_SHADE, 0.55)
    # Melt drips sliding down the sides of his head.
    for cx, cy, size in ((288, 470, 24), (508, 478, 20)):
        drop(cx, cy, size, (150, 214, 244))
    capsule(288, 436, 288, 470, 12, (150, 214, 244))
    capsule(508, 448, 508, 478, 10, (150, 214, 244))

    # Tall paper seller's hat, tipped at a jaunty angle.
    polygon([(330, 352), (344, 272), (452, 256), (478, 338)], INK)
    polygon([(338, 348), (350, 280), (446, 266), (468, 334)], WHITE)
    polygon([(338, 348), (468, 334), (464, 312), (342, 326)], CORAL)
    capsule(338, 348, 468, 334, 6, INK)

    # Face: one brave eye, one wink, brows doing their best.
    polyline([(322, 398), (362, 386)], 10, INK)       # raised brow
    polyline([(432, 384), (474, 396)], 10, INK)       # determined brow
    circle(344, 424, 11, INK)
    circle(348, 420, 4, WHITE)
    arc(452, 424, 20, 200, 340, 9, INK)               # wink
    ellipse(312, 472, 26, 15, PINK, 0.85)
    ellipse(486, 466, 26, 15, PINK, 0.85)
    # Drooping carrot nose.
    polygon([(396, 438), (396, 476), (506, 504)], INK)
    polygon([(400, 444), (400, 470), (492, 498)], ORANGE)
    capsule(436, 458, 440, 478, 6, (196, 92, 28))
    capsule(466, 474, 470, 488, 6, (196, 92, 28))
    # Big brave open grin: dark mouth, white teeth, pink tongue.
    mouth = [(398 + 56 * math.cos(math.radians(a)),
              482 + 44 * math.sin(math.radians(a)))
             for a in range(15, 166, 10)]
    polygon(mouth, (122, 52, 62))
    polygon([(356, 494), (440, 494), (434, 514), (362, 514)], WHITE)
    for x in (380, 398, 416):
        capsule(x, 496, x, 512, 4, INK)
    ellipse(398, 522, 24, 9, PINK)
    polyline(mouth, 7, INK)

    # The cone he is offering: melting in sympathy.
    polygon([(104, 492), (186, 492), (146, 590)], INK)
    polygon([(112, 496), (178, 496), (146, 578)], (222, 166, 96))
    capsule(124, 522, 166, 512, 5, (176, 118, 58))
    capsule(132, 546, 160, 538, 5, (176, 118, 58))
    circle(145, 462, 52, INK)
    circle(145, 462, 45, PINK)
    circle(118, 492, 24, PINK)
    circle(172, 492, 22, PINK)
    drop(104, 536, 20, PINK)
    circle(128, 446, 12, WHITE, 0.75)
    circle(145, 414, 15, CORAL)                       # cherry on top
    arc(150, 402, 14, 250, 360, 5, BROWN)


def foreground():
    # Sweat drops flying off in every direction.
    for cx, cy, size, tilt in ((250, 356, 24, -14), (548, 350, 22, 14),
                               (228, 452, 19, -12), (566, 452, 18, 12)):
        drop(cx, cy, size, (92, 190, 238), tilt)
    # Heat waves rising off him, either side of the paper hat.
    for cx in (282, 516):
        pts = [(cx + 16 * math.sin(i / 5.5), 306 - i * 9) for i in range(9)]
        polyline(pts, 7, ORANGE, 0.75)

    # Speech bubble: the brave pretense, in his own words.
    polygon([(330, 196), (392, 196), (356, 268)], INK)
    polygon([(338, 190), (384, 190), (356, 252)], WHITE)
    rounded_rect(38, 34, 438, 204, 42, INK)
    rounded_rect(46, 42, 430, 196, 36, WHITE)
    draw_text("TOTALLY", 238, 62, 7.2, INK)
    draw_text("FINE!", 238, 122, 7.2, CORAL)

    # First customer: a crab with a coin, waiting patiently.
    ellipse(150, 946, 92, 20, (214, 164, 92), 0.5)
    for dx in (-64, -34, 34, 64):
        polyline([(150 + dx, 928), (150 + dx * 1.45, 952)], 11, CORAL)
    outlined_ellipse(150, 910, 68, 42, CORAL, 6)
    ellipse(150, 922, 44, 24, (255, 166, 150))
    capsule(126, 876, 118, 844, 9, CORAL)
    capsule(174, 876, 182, 844, 9, CORAL)
    circle(118, 838, 15, WHITE)
    circle(182, 838, 15, WHITE)
    circle(118, 834, 7, INK)
    circle(182, 834, 7, INK)
    arc(150, 906, 24, 25, 155, 7, INK)
    # Raised claw holding a gold coin.
    polyline([(210, 900), (252, 856)], 13, CORAL)
    circle(262, 838, 27, CORAL)
    polygon([(262, 838), (292, 812), (296, 848)], SNOW)
    circle(238, 812, 20, YELLOW)
    circle(238, 812, 20, INK, 0.0)
    arc(238, 812, 13, 0, 360, 4, (196, 140, 30))

    # A bucket of sand at the edge of the beach, out of the way.
    ellipse(70, 748, 34, 16, SAND_DARK)
    polygon([(36, 756), (104, 756), (94, 826), (46, 826)], TEAL)
    rect(30, 744, 110, 760, (16, 126, 132))
    arc(70, 752, 38, 180, 360, 6, YELLOW)


def downsample():
    out = bytearray(W * W * 3)
    for y in range(W):
        for x in range(W):
            total = [0, 0, 0]
            for dy in (0, 1):
                base = ((2 * y + dy) * S + 2 * x) * 3
                for dx in (0, 1):
                    i = base + dx * 3
                    total[0] += px[i]
                    total[1] += px[i + 1]
                    total[2] += px[i + 2]
            j = (y * W + x) * 3
            out[j] = total[0] // 4
            out[j + 1] = total[1] // 4
            out[j + 2] = total[2] // 4
    return out


def write_png(path, pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(W):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    background()
    cart()
    snowman()
    foreground()
    pixels = downsample()
    try:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        size = write_png(OUT, pixels)
        print(f"wrote {OUT} ({size} bytes, {W}x{W})")
    except OSError:
        # Local preview when /output is not writable.
        local = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "output", "entry.png")
        os.makedirs(os.path.dirname(local), exist_ok=True)
        size = write_png(local, pixels)
        print(f"wrote {local} ({size} bytes, {W}x{W})")


if __name__ == "__main__":
    main()
