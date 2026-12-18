"""A hopeless alarm clock vs. an orange cat, drawn with the stdlib only.

The scene is rasterised on a 2x canvas and box-downsampled for smooth
edges, then encoded as a 1024x1024 PNG with zlib. No text anywhere:
the gag is a frantic red alarm clock ringing itself hoarse next to a
cat that is blissfully, immovably asleep.
"""

import math
import os
import struct
import zlib

S = 2            # supersampling factor
W = H = 1024     # final image size
CW, CH = W * S, H * S

# palette
WALL = (250, 238, 214)
WALL_LOW = (244, 222, 186)
FLOOR = (214, 164, 116)
FLOOR_LINE = (196, 144, 96)
RUG = (112, 160, 168)
RUG_RING = (86, 132, 142)
CAT = (244, 145, 52)
CAT_DARK = (214, 108, 32)
CAT_CREAM = (255, 226, 188)
PINK = (244, 140, 150)
INK = (62, 42, 34)
CLOCK_RED = (216, 54, 48)
CLOCK_DARK = (168, 34, 32)
FACE = (255, 250, 236)
BRASS = (240, 184, 64)
BRASS_DARK = (204, 146, 36)
SWEAT = (96, 176, 224)
WHITE = (255, 255, 255)

canvas = bytearray(CW * CH * 3)


def put(x, y, color):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        canvas[i:i + 3] = bytes(color)


def fill_rect(x0, y0, x1, y1, color):
    for y in range(int(y0 * S), int(y1 * S)):
        row = y * CW * 3
        seg = bytes(color) * (int(x1 * S) - int(x0 * S))
        start = row + int(x0 * S) * 3
        canvas[start:start + len(seg)] = seg


def ellipse(cx, cy, rx, ry, color):
    for y in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        fy = (y / S - cy) / ry
        if abs(fy) > 1:
            continue
        half = rx * math.sqrt(1 - fy * fy)
        x0, x1 = int((cx - half) * S), int((cx + half) * S)
        seg = bytes(color) * max(0, x1 - x0)
        start = (y * CW + x0) * 3
        if 0 <= y < CH:
            canvas[start:start + len(seg)] = seg


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def polygon(points, color):
    ys = [p[1] for p in points]
    for y in range(int(min(ys) * S), int(max(ys) * S) + 1):
        fy = y / S
        nodes = []
        for i in range(len(points)):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % len(points)]
            if (y1 <= fy < y2) or (y2 <= fy < y1):
                nodes.append(x1 + (fy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            x0, x1 = int(nodes[i] * S), int(nodes[i + 1] * S)
            seg = bytes(color) * max(0, x1 - x0)
            start = (y * CW + x0) * 3
            if 0 <= y < CH:
                canvas[start:start + len(seg)] = seg


def thick_line(x1, y1, x2, y2, width, color):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * S))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, color)


def arc(cx, cy, r, a0, a1, width, color):
    steps = max(8, int(abs(a1 - a0) * r * S / 4))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev:
            thick_line(prev[0], prev[1], p[0], p[1], width, color)
        prev = p


def curve(points, width, color):
    for i in range(len(points) - 1):
        thick_line(*points[i], *points[i + 1], width, color)


def droplet(cx, cy, size, color):
    polygon([(cx, cy - size), (cx - size * 0.62, cy + size * 0.35),
             (cx + size * 0.62, cy + size * 0.35)], color)
    circle(cx, cy + size * 0.35, size * 0.62, color)


def draw_room():
    fill_rect(0, 0, W, 700, WALL)
    fill_rect(0, 560, W, 700, WALL_LOW)
    fill_rect(0, 700, W, H, FLOOR)
    for x in range(-200, W + 200, 170):
        thick_line(x, 700, x - 90, H, 5, FLOOR_LINE)
    thick_line(0, 700, W, 700, 7, FLOOR_LINE)
    # window with a moon: it is clearly the middle of the night
    fill_rect(742, 74, 958, 330, (44, 54, 96))
    circle(884, 150, 40, (250, 240, 200))
    circle(862, 138, 36, (44, 54, 96))
    for sx, sy in [(782, 120), (820, 210), (770, 262), (928, 258), (806, 300)]:
        circle(sx, sy, 5, WHITE)
    fill_rect(742, 74, 958, 92, INK)
    fill_rect(742, 312, 958, 330, INK)
    fill_rect(742, 74, 760, 330, INK)
    fill_rect(940, 74, 958, 330, INK)
    fill_rect(841, 74, 859, 330, INK)
    # rug the cat has claimed
    ellipse(560, 852, 470, 128, RUG_RING)
    ellipse(560, 846, 440, 112, RUG)
    ellipse(560, 846, 360, 84, RUG_RING)
    ellipse(560, 846, 330, 72, RUG)


def draw_cat():
    # tail curled around the body, tip twitching in a dream
    arc(660, 790, 235, math.radians(195), math.radians(345), 54, CAT)
    arc(660, 790, 235, math.radians(300), math.radians(345), 54, CAT_DARK)
    # big round sleeping body
    ellipse(672, 762, 252, 148, CAT)
    ellipse(640, 730, 210, 118, (248, 158, 66))  # sunlit top of the loaf
    # back stripes
    for dx, tilt in [(-150, -26), (-88, -12), (-24, 2), (42, 14), (108, 26)]:
        curve([(672 + dx, 636), (672 + dx + tilt, 690), (672 + dx + tilt, 736)],
              17, CAT_DARK)
    # cream belly patch
    ellipse(650, 822, 168, 78, CAT_CREAM)
    # head resting on paws, facing the clock
    polygon([(462, 668), (438, 528), (552, 606)], CAT)          # left ear
    polygon([(636, 606), (738, 520), (722, 664)], CAT)          # right ear
    polygon([(476, 640), (462, 562), (526, 610)], PINK)
    polygon([(654, 608), (708, 556), (702, 640)], PINK)
    circle(592, 700, 128, CAT)
    for dx in (-46, 0, 46):                                       # forehead stripes
        curve([(592 + dx, 584), (592 + dx, 622)], 13, CAT_DARK)
    ellipse(548, 756, 74, 52, CAT_CREAM)                          # muzzle
    polygon([(524, 724), (560, 724), (542, 746)], PINK)          # nose
    arc(542, 742, 26, math.radians(15), math.radians(95), 8, INK)   # sleepy smile
    arc(500, 688, 30, math.radians(20), math.radians(160), 11, INK)  # closed eye
    arc(648, 688, 30, math.radians(20), math.radians(160), 11, INK)  # closed eye
    circle(472, 736, 22, (250, 178, 150))                         # cheek blush
    for wy, tilt in [(726, -14), (744, 0), (762, 14)]:            # whiskers
        thick_line(486, wy, 398, wy + tilt, 5, WHITE)
        thick_line(620, wy, 706, wy + tilt, 5, WHITE)
    # front paws tucked under the chin
    ellipse(508, 848, 72, 34, CAT)
    ellipse(636, 852, 72, 34, CAT)
    for px in (482, 510, 612, 640):
        thick_line(px, 830, px, 856, 6, CAT_DARK)
    # dream bubbles drifting up: fish, obviously
    for bx, by, br in [(726, 512, 16), (772, 450, 24), (830, 378, 38)]:
        circle(bx, by, br, WHITE)
        arc(bx, by, br, 0, math.tau, 5, (196, 214, 224))
    ellipse(830, 378, 24, 13, SWEAT)
    polygon([(850, 378), (872, 364), (872, 392)], SWEAT)
    circle(818, 374, 4, INK)


def draw_clock():
    cx, cy = 262, 640
    # ringing motion arcs, bigger and more desperate on the cat side
    for r, wdt in [(196, 13), (238, 13), (282, 13)]:
        arc(cx, cy - 40, r, math.radians(-58), math.radians(38), wdt, CLOCK_RED)
        arc(cx, cy - 40, r - 34, math.radians(140), math.radians(218), wdt, BRASS_DARK)
    # legs, one kicked off the ground mid-rattle
    thick_line(cx - 92, cy + 150, cx - 140, cy + 238, 26, CLOCK_DARK)
    thick_line(cx + 96, cy + 146, cx + 168, cy + 196, 26, CLOCK_DARK)
    ellipse(cx - 148, cy + 246, 34, 15, INK)
    ellipse(cx + 182, cy + 200, 34, 15, INK)
    # bells and the hammer between them
    thick_line(cx - 96, cy - 128, cx - 138, cy - 196, 20, BRASS_DARK)
    thick_line(cx + 96, cy - 128, cx + 142, cy - 200, 20, BRASS_DARK)
    ellipse(cx - 152, cy - 208, 66, 44, BRASS)
    ellipse(cx + 158, cy - 212, 66, 44, BRASS)
    ellipse(cx - 170, cy - 224, 26, 14, (252, 214, 120))
    ellipse(cx + 140, cy - 228, 26, 14, (252, 214, 120))
    thick_line(cx, cy - 158, cx + 34, cy - 226, 14, INK)
    circle(cx + 40, cy - 232, 19, CLOCK_DARK)
    # body and face
    circle(cx, cy, 178, CLOCK_RED)
    circle(cx, cy, 150, CLOCK_DARK)
    circle(cx, cy, 140, FACE)
    for i in range(12):                                           # hour ticks
        a = i * math.tau / 12
        big = i % 3 == 0
        r0 = 112 if big else 122
        thick_line(cx + r0 * math.cos(a), cy + r0 * math.sin(a),
                   cx + 132 * math.cos(a), cy + 132 * math.sin(a),
                   11 if big else 6, INK)
    # hands at seven sharp, the hour nobody asked for
    thick_line(cx, cy, cx + 16, cy - 92, 15, INK)
    thick_line(cx, cy, cx - 66, cy + 58, 19, INK)
    circle(cx, cy, 15, CLOCK_RED)
    # frantic face: squeezed eyes, wide shouting mouth
    arc(cx - 58, cy - 34, 24, math.radians(200), math.radians(340), 11, INK)
    arc(cx + 58, cy - 34, 24, math.radians(200), math.radians(340), 11, INK)
    thick_line(cx - 88, cy - 78, cx - 34, cy - 58, 11, INK)       # raised brows
    thick_line(cx + 88, cy - 78, cx + 34, cy - 58, 11, INK)
    ellipse(cx, cy + 78, 40, 48, INK)                             # open mouth
    ellipse(cx, cy + 104, 26, 20, PINK)                           # tongue
    # little arms waving at the cat
    curve([(cx + 150, cy + 40), (cx + 216, cy - 6), (cx + 238, cy - 74)], 24, CLOCK_RED)
    circle(cx + 240, cy - 84, 21, FACE)
    curve([(cx - 150, cy + 44), (cx - 208, cy + 96), (cx - 196, cy + 158)], 24, CLOCK_RED)
    circle(cx - 194, cy + 168, 21, FACE)
    # sweat flying off
    droplet(cx - 196, cy - 150, 24, SWEAT)
    droplet(cx + 212, cy - 168, 20, SWEAT)
    droplet(cx - 238, cy - 40, 18, SWEAT)


def encode_png():
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(S):
                base = ((y * S + dy) * CW + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    r += canvas[i]
                    g += canvas[i + 1]
                    b += canvas[i + 2]
            n = S * S
            raw += bytes((r // n, g // n, b // n))

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw_room()
    draw_cat()
    draw_clock()
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "entry.png"), "wb") as f:
        f.write(encode_png())


if __name__ == "__main__":
    main()
