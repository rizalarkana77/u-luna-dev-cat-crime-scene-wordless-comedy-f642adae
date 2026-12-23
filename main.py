# SPDX-License-Identifier: MIT
"""Cat Crime Scene: Wordless Comedy.

One frame, no words anywhere. An orange house cat sits bolt
upright beside the flower pot it has just knocked over -- chin
lifted, eyes wide and innocent, one paw still resting on the
fallen pot like a trophy. Soil and the poor plant sprawl across
the rug, a coffee mug lies tipped on the other side, soil paw
prints lead away from the scene, and the picture on the wall
hangs crooked. The cat has clearly done all of it and is
clearly proud of all of it.

Rendered with the Python standard library only: shapes are
rasterised into a pixel buffer at 2x and box-downscaled for
smooth edges, then encoded as a PNG with zlib/struct.
Deterministic: identical bytes every run.
"""

import math
import os
import struct
import sys
import zlib

SIZE = 1024
SS = 2  # supersample factor
MAX_BYTES = 1024 * 1024

# Palette: warm room, orange cat, teal rug for contrast.
INK = (74, 44, 32)          # dark brown outline
WALL_TOP = (250, 231, 199)
WALL_BOT = (244, 205, 160)
FLOOR = (196, 138, 90)
FLOOR_LINE = (166, 110, 68)
RUG = (94, 143, 139)
RUG_DARK = (74, 120, 117)
RUG_RING = (240, 220, 180)
CAT = (240, 145, 58)
CAT_DARK = (214, 110, 38)
CAT_STRIPE = (198, 96, 32)
CREAM = (255, 240, 214)
PINK = (244, 150, 150)
NOSE = (226, 106, 118)
EYE_WHITE = (255, 252, 245)
PUPIL = (52, 36, 30)
TERRA = (196, 96, 62)
TERRA_DARK = (164, 74, 46)
TERRA_LIGHT = (218, 124, 84)
SOIL = (92, 62, 42)
SOIL_DARK = (70, 46, 30)
LEAF = (88, 158, 84)
LEAF_DARK = (62, 128, 66)
MUG = (84, 128, 178)
MUG_DARK = (62, 102, 148)
COFFEE = (134, 86, 48)
GOLD = (250, 196, 80)
BLUSH = (248, 170, 140)
SHADOW = (90, 58, 40)


class Canvas:
    def __init__(self, size):
        self.n = size * SS
        self.px = bytearray(self.n * self.n * 3)

    def _row(self, y, x0, x1, color, alpha=1.0):
        if y < 0 or y >= self.n:
            return
        x0 = max(0, x0)
        x1 = min(self.n - 1, x1)
        if x1 < x0:
            return
        base = (y * self.n + x0) * 3
        if alpha >= 1.0:
            self.px[base:base + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)
        else:
            r, g, b = color
            ia = 1.0 - alpha
            for x in range(x0, x1 + 1):
                i = (y * self.n + x) * 3
                self.px[i] = int(r * alpha + self.px[i] * ia)
                self.px[i + 1] = int(g * alpha + self.px[i + 1] * ia)
                self.px[i + 2] = int(b * alpha + self.px[i + 2] * ia)

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        for y in range(int(y0 * SS), int(y1 * SS) + 1):
            self._row(y, int(x0 * SS), int(x1 * SS), color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._row(y, int(cx - dx), int(cx + dx), color, alpha)

    def ellipse_rot(self, cx, cy, rx, ry, deg, color, alpha=1.0):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        ext = max(rx, ry)
        for yy in range(int((cy - ext) * SS), int((cy + ext) * SS) + 1):
            for xx in range(int((cx - ext) * SS), int((cx + ext) * SS) + 1):
                dx = xx / SS - cx
                dy = yy / SS - cy
                u = (dx * ca + dy * sa) / rx
                v = (-dx * sa + dy * ca) / ry
                if u * u + v * v <= 1:
                    self._row(yy, xx, xx, color, alpha)

    def polygon(self, points, color, alpha=1.0):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if y0 == y1:
                    continue
                if min(y0, y1) <= y < max(y0, y1):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._row(y, int(nodes[i]), int(nodes[i + 1]), color, alpha)

    def line(self, p0, p1, width, color, alpha=1.0):
        """Thick capsule from p0 to p1."""
        r = width / 2
        x_lo = int((min(p0[0], p1[0]) - r) * SS)
        x_hi = int((max(p0[0], p1[0]) + r) * SS)
        y_lo = int((min(p0[1], p1[1]) - r) * SS)
        y_hi = int((max(p0[1], p1[1]) + r) * SS)
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        length2 = dx * dx + dy * dy or 1.0
        for yy in range(y_lo, y_hi + 1):
            y = yy / SS
            run_start = None
            for xx in range(x_lo, x_hi + 2):
                inside = False
                if xx <= x_hi:
                    x = xx / SS
                    t = max(0.0, min(1.0, ((x - p0[0]) * dx + (y - p0[1]) * dy) / length2))
                    px_ = p0[0] + t * dx
                    py_ = p0[1] + t * dy
                    inside = (x - px_) ** 2 + (y - py_) ** 2 <= r * r
                if inside and run_start is None:
                    run_start = xx
                elif not inside and run_start is not None:
                    self._row(yy, run_start, xx - 1, color, alpha)
                    run_start = None

    def stroke(self, points, width, color, alpha=1.0):
        """Stamp circles along a polyline (for curves and arcs)."""
        for i in range(len(points) - 1):
            x0, y0 = points[i]
            x1, y1 = points[i + 1]
            steps = max(2, int(math.hypot(x1 - x0, y1 - y0) / 3))
            for s in range(steps + 1):
                t = s / steps
                self.ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                             width / 2, width / 2, color, alpha)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, width, color, alpha=1.0):
        pts = []
        steps = 48
        for i in range(steps + 1):
            a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.stroke(pts, width, color, alpha)

    def bezier(self, p0, p1, p2, p3, width, color, alpha=1.0):
        pts = []
        for i in range(65):
            t = i / 64
            mt = 1 - t
            x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
            y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
            pts.append((x, y))
        self.stroke(pts, width, color, alpha)

    # Outlined cartoon shapes: dark silhouette, then inset fill.
    def o_ellipse(self, cx, cy, rx, ry, color, ow=7):
        self.ellipse(cx, cy, rx, ry, INK)
        self.ellipse(cx, cy, rx - ow, ry - ow, color)

    def o_polygon(self, points, color, ow=7):
        self.polygon(points, color)
        for i in range(len(points)):
            self.line(points[i], points[(i + 1) % len(points)], ow, INK)

    def o_line(self, p0, p1, width, color, ow=7):
        self.line(p0, p1, width + 2 * ow, INK)
        self.line(p0, p1, width, color)

    def o_bezier(self, p0, p1, p2, p3, width, color, ow=7):
        self.bezier(p0, p1, p2, p3, width + 2 * ow, INK)
        self.bezier(p0, p1, p2, p3, width, color)

    def downscale(self):
        """Box-downscale the supersampled buffer to SIZE x SIZE."""
        out = bytearray(SIZE * SIZE * 3)
        n = self.n
        for y in range(SIZE):
            for x in range(SIZE):
                i = (y * SIZE + x) * 3
                for c in range(3):
                    total = 0
                    for dy in range(SS):
                        base = ((y * SS + dy) * n + x * SS) * 3 + c
                        for dx in range(SS):
                            total += self.px[base + dx * 3]
                    out[i + c] = total // (SS * SS)
        return bytes(out)


def sparkle(cv, cx, cy, r, color=GOLD):
    """Four-point pride sparkle."""
    pts = [(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
           (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
           (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
           (cx - r * 0.22, cy - r * 0.22)]
    cv.polygon(pts, color)


def paw_print(cv, cx, cy, deg, scale=1.0, color=SOIL_DARK):
    """Soil paw print: one pad, four toe beans in an arc above it."""
    cv.ellipse_rot(cx, cy, 18 * scale, 14 * scale, deg, color, alpha=0.9)
    a = math.radians(deg)
    for off_x, off_y in ((-24, -14), (-9, -24), (9, -24), (24, -14)):
        tx = cx + (off_x * math.cos(a) - off_y * math.sin(a)) * scale
        ty = cy + (off_x * math.sin(a) + off_y * math.cos(a)) * scale
        cv.ellipse(tx, ty, 7 * scale, 8 * scale, color, alpha=0.9)


def leaf(cv, cx, cy, length, deg, color=LEAF):
    cv.ellipse_rot(cx, cy, length, length * 0.36, deg, INK)
    cv.ellipse_rot(cx, cy, length - 5, length * 0.36 - 5, deg, color)
    a = math.radians(deg)
    cv.line((cx - math.cos(a) * length * 0.8, cy - math.sin(a) * length * 0.8),
            (cx + math.cos(a) * length * 0.8, cy + math.sin(a) * length * 0.8),
            4, LEAF_DARK)


def draw_scene(cv):
    # ---- Room: warm wall, wooden floor, teal rug ----
    for y in range(0, 712):
        t = y / 712
        color = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                      for i in range(3))
        cv.rect(0, y, SIZE, y + 1, color)
    cv.rect(0, 712, SIZE, SIZE, FLOOR)
    cv.rect(0, 696, SIZE, 716, (232, 196, 152))          # baseboard
    cv.line((0, 696), (SIZE, 696), 5, INK)
    cv.line((0, 716), (SIZE, 716), 5, INK)
    for y in (790, 872, 956):                            # plank seams
        cv.line((0, y), (SIZE, y), 5, FLOOR_LINE)
    for x, y in ((180, 751), (620, 751), (380, 831), (830, 831),
                 (140, 914), (560, 914), (900, 914)):
        cv.line((x, y - 38), (x, y + 38), 5, FLOOR_LINE)
    cv.ellipse(512, 872, 478, 138, INK)
    cv.ellipse(512, 872, 468, 130, RUG)
    cv.ellipse(512, 872, 408, 104, RUG_RING)
    cv.ellipse(512, 872, 388, 94, RUG_DARK)

    # ---- Crooked picture on the wall: extra evidence ----
    frame = [(96, 150), (300, 196), (268, 352), (64, 306)]
    cv.o_polygon(frame, (150, 104, 66), ow=8)
    inner = [(116, 176), (276, 212), (254, 328), (92, 292)]
    cv.polygon(inner, (196, 226, 232))
    cv.ellipse(222, 238, 26, 26, GOLD)                   # little sun
    cv.polygon([(98, 290), (168, 238), (214, 282), (250, 258), (252, 324)],
               (120, 176, 110))                          # little hills
    cv.line((150, 150), (168, 108), 5, INK)              # hanging wire
    cv.ellipse(168, 104, 8, 8, INK)

    # Round window glow, top right.
    cv.o_ellipse(862, 196, 118, 118, (255, 240, 205), ow=9)
    cv.ellipse(862, 196, 92, 92, (255, 248, 224))
    cv.line((862, 104), (862, 288), 8, (150, 104, 66))
    cv.line((770, 196), (954, 196), 8, (150, 104, 66))

    # ---- Spills first, under everything they touch ----
    cv.ellipse(438, 918, 250, 46, SHADOW, alpha=0.28)    # cat shadow
    cv.ellipse(768, 928, 190, 40, SHADOW, alpha=0.28)    # pot shadow
    # Coffee puddle from the tipped mug (left).
    cv.ellipse(196, 918, 150, 34, COFFEE)
    cv.ellipse(120, 902, 74, 24, COFFEE)
    cv.ellipse(292, 932, 62, 18, COFFEE)
    for x, y, r in ((66, 940, 12), (330, 902, 10), (356, 936, 8), (96, 872, 8)):
        cv.ellipse(x, y, r, r * 0.6, COFFEE)
    cv.ellipse(168, 908, 68, 12, (202, 152, 102), alpha=0.55)  # glossy sheen
    # Soil spilling out of the fallen pot, spreading left.
    cv.ellipse(612, 916, 190, 44, SOIL)
    cv.ellipse(516, 896, 118, 34, SOIL)
    cv.ellipse(688, 884, 130, 38, SOIL_DARK)
    cv.ellipse(452, 926, 76, 24, SOIL)
    for x, y, r in ((420, 892, 15), (486, 946, 17), (580, 954, 14),
                    (720, 946, 16), (800, 922, 12), (648, 958, 11),
                    (392, 928, 10), (540, 868, 11)):
        cv.ellipse(x, y, r, r * 0.62, SOIL_DARK)

    # ---- Tail curling round the left side, tip up ----
    cv.o_bezier((300, 846), (148, 862), (130, 700), (216, 634), 52, CAT)
    cv.bezier((178, 816), (156, 792), (150, 764), (158, 738), 16, CAT_STRIPE)
    cv.bezier((150, 730), (154, 704), (168, 682), (188, 666), 16, CAT_STRIPE)
    cv.o_ellipse(222, 628, 27, 27, CREAM, ow=6)          # pale tail tip

    # ---- Body: sitting bolt upright, chest puffed ----
    cv.o_ellipse(300, 822, 108, 96, CAT)                 # left haunch
    cv.o_ellipse(556, 822, 108, 96, CAT)                 # right haunch
    cv.o_ellipse(428, 664, 188, 238, CAT)                # torso
    cv.ellipse(540, 700, 84, 190, CAT_DARK, alpha=0.35)  # side shade
    cv.o_ellipse(428, 700, 112, 176, CREAM, ow=6)        # proud chest
    for i, y in enumerate((560, 616, 672)):              # flank stripes
        cv.arc(268, y, 42, 26, 300, 420, 13, CAT_STRIPE)
        cv.arc(588, y, 42, 26, 120, 240, 13, CAT_STRIPE)

    # ---- Fallen flower pot (right), opening facing the cat ----
    pot_body = [(652, 716), (872, 752), (872, 884), (652, 922)]
    cv.o_polygon(pot_body, TERRA, ow=8)
    cv.polygon([(652, 716), (872, 752), (872, 800), (652, 776)], TERRA_LIGHT)
    cv.polygon([(652, 862), (872, 838), (872, 884), (652, 922)], TERRA_DARK)
    cv.line((790, 740), (790, 898), 7, TERRA_DARK)       # pot band
    cv.line((812, 744), (812, 894), 7, TERRA_DARK)
    cv.o_ellipse(652, 819, 58, 108, TERRA_DARK, ow=8)    # rim
    cv.ellipse(652, 819, 40, 88, SOIL_DARK)              # soil inside
    cv.ellipse(640, 790, 26, 44, SOIL)
    # The plant, sprawled out of the rim onto the rug.
    cv.bezier((636, 812), (560, 780), (512, 812), (470, 862), 11, LEAF_DARK)
    cv.bezier((640, 848), (580, 862), (548, 892), (540, 922), 11, LEAF_DARK)
    leaf(cv, 520, 796, 58, -32)
    leaf(cv, 478, 848, 62, 24)
    leaf(cv, 560, 884, 54, 58)
    leaf(cv, 596, 772, 46, -64)
    leaf(cv, 440, 896, 48, -8)

    # ---- Tipped coffee mug (left foreground) ----
    cv.arc(108, 826, 40, 34, 90, 300, 20, INK)           # handle outline
    cv.arc(108, 826, 40, 34, 90, 300, 10, MUG_DARK)
    mug_body = [(128, 786), (268, 800), (256, 886), (140, 884)]
    cv.o_polygon(mug_body, MUG, ow=8)
    cv.polygon([(128, 786), (268, 800), (264, 832), (132, 824)], MUG_DARK)
    cv.o_ellipse(262, 843, 26, 46, MUG_DARK, ow=7)       # mug mouth
    cv.ellipse(262, 843, 15, 33, COFFEE)

    # ---- Front legs: one planted, one resting on the trophy ----
    # Right leg first, starting deep inside the torso; the chest
    # is redrawn over its shoulder so the leg emerges naturally
    # instead of ending in a floating capsule cap on the chest.
    cv.o_line((496, 678), (664, 722), 62, CAT)           # right leg to pot
    cv.o_ellipse(428, 700, 112, 176, CREAM, ow=6)        # chest over shoulder
    cv.line((592, 678), (612, 726), 11, CAT_STRIPE)
    cv.o_line((356, 724), (348, 884), 66, CAT)           # left leg
    cv.line((322, 800), (382, 800), 11, CAT_STRIPE)
    cv.o_ellipse(348, 898, 52, 30, CREAM)                # left paw
    cv.line((330, 884), (330, 906), 6, INK)              # toe lines
    cv.line((356, 882), (356, 906), 6, INK)
    cv.o_ellipse(682, 728, 54, 34, CREAM)                # paw ON the pot
    cv.line((664, 714), (664, 738), 6, INK)
    cv.line((692, 712), (692, 738), 6, INK)

    # ---- Head held high: chin up, innocent stare ----
    cv.o_polygon([(292, 292), (306, 116), (428, 208)], CAT, ow=8)   # ear L
    cv.o_polygon([(564, 292), (550, 116), (428, 208)], CAT, ow=8)   # ear R
    cv.polygon([(318, 262), (326, 164), (398, 220)], PINK)
    cv.polygon([(538, 262), (530, 164), (458, 220)], PINK)
    cv.o_ellipse(428, 368, 188, 170, CAT, ow=8)          # head
    cv.ellipse(560, 420, 70, 120, CAT_DARK, alpha=0.30)  # cheek shade
    for x in (372, 428, 484):                            # forehead stripes
        cv.line((x, 216), (x + (x - 428) // 6, 268), 14, CAT_STRIPE)
    cv.ellipse(306, 452, 34, 20, BLUSH, alpha=0.8)       # blush
    cv.ellipse(550, 452, 34, 20, BLUSH, alpha=0.8)
    # Raised innocent brows.
    cv.arc(356, 316, 44, 30, 195, 340, 10, INK)
    cv.arc(500, 316, 44, 30, 200, 345, 10, INK)
    # Wide eyes looking up at the viewer.
    for cx in (356, 500):
        cv.o_ellipse(cx, 366, 40, 50, EYE_WHITE, ow=6)
        cv.ellipse(cx, 352, 19, 26, PUPIL)
        cv.ellipse(cx - 7, 340, 7, 9, EYE_WHITE)
        cv.ellipse(cx + 8, 364, 4, 5, EYE_WHITE)
    # Muzzle lifted high (chin up), small smug smile.
    cv.o_ellipse(428, 444, 108, 76, CREAM, ow=6)
    cv.o_polygon([(404, 404), (452, 404), (428, 432)], NOSE, ow=5)
    cv.line((428, 432), (428, 450), 7, INK)
    cv.arc(404, 442, 26, 20, 15, 150, 8, INK)            # smile left
    cv.arc(456, 438, 28, 22, 20, 165, 8, INK)            # smug smile right
    # Whiskers.
    for dy, tilt in ((-16, -14), (2, 0), (20, 16)):
        cv.line((330, 440 + dy), (212, 440 + dy + tilt), 6, INK)
        cv.line((526, 440 + dy), (644, 440 + dy + tilt), 6, INK)

    # ---- Soil paw prints leading away across the teal rug ----
    paw_print(cv, 470, 962, -14, scale=1.05)
    paw_print(cv, 618, 958, -10, scale=1.1)
    paw_print(cv, 724, 970, -16, scale=1.0)
    paw_print(cv, 828, 952, -8, scale=0.9)

    # ---- Pride sparkles around the innocent face ----
    sparkle(cv, 206, 300, 34)
    sparkle(cv, 656, 268, 40)
    sparkle(cv, 612, 420, 26)
    sparkle(cv, 244, 470, 24)
    sparkle(cv, 428, 120, 28)


def encode_png(rgb):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    canvas = Canvas(SIZE)
    draw_scene(canvas)
    png = encode_png(canvas.downscale())
    if len(png) > MAX_BYTES:
        raise ValueError(f"entry.png {len(png)} bytes exceeds 1 MiB gate")
    folder = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "entry.png")
    with open(path, "wb") as handle:
        handle.write(png)
    print(f"wrote {SIZE}x{SIZE} PNG, {len(png)} bytes to {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
