#!/usr/bin/env python3
"""One Image: The Cat Is Innocent.

Procedural stdlib-only PNG generator (zlib + struct, no PIL/numpy).
Draws a big orange cat sitting primly with a halo and huge innocent
eyes -- while a fish tail sticks out of its mouth, one cheek bulges,
and the empty fishbowl beside it still drips. Writes a 1024x1024 PNG
to /output/entry.png (falls back to ./output/entry.png).
"""
import math
import os
import struct
import sys
import zlib

S = 2                 # supersampling factor for anti-aliasing
W = H = 1024          # final size
CW = W * S            # canvas size

# palette (r, g, b)
WALL = (250, 231, 193)
WALL_D = (243, 214, 164)
FLOOR = (196, 116, 66)
FLOOR_D = (170, 94, 50)
RUG = (23, 110, 108)
RUG_D = (16, 84, 84)
RUG_RING = (240, 196, 92)
ORANGE = (245, 141, 44)
ORANGE_D = (214, 102, 24)
ORANGE_L = (255, 176, 92)
CREAM = (255, 244, 224)
PINK = (247, 150, 158)
PINK_D = (232, 104, 122)
INK = (43, 32, 28)
WHITE = (255, 255, 255)
GOLD = (250, 196, 52)
GOLD_D = (222, 158, 24)
GLASS = (178, 226, 240)
WATER = (86, 178, 224)
WATER_D = (52, 140, 196)
FISH = (64, 160, 220)
FISH_D = (34, 116, 184)
BLUSH = (250, 170, 150)

canvas = bytearray(bytes(WALL) * (CW * CW))


def px(x, y, c):
    if 0 <= x < CW and 0 <= y < CW:
        i = (y * CW + x) * 3
        canvas[i:i + 3] = bytes(c)


def hline(x0, x1, y, c):
    if y < 0 or y >= CW:
        return
    x0 = max(0, x0)
    x1 = min(CW - 1, x1)
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    canvas[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def rect(x, y, w, h, c):
    for yy in range(int(y * S), int((y + h) * S)):
        hline(int(x * S), int((x + w) * S) - 1, yy, c)


def ellipse(cx, cy, rx, ry, c):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    y0, y1 = int(cy - ry), int(cy + ry)
    for y in range(y0, y1 + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        hline(int(cx - dx), int(cx + dx), y, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def ring(cx, cy, rx, ry, thick, c):
    """Ellipse outline: outer ellipse minus inner (drawn via row spans)."""
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    irx, iry = rx - thick * S, ry - thick * S
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        ti = (y - cy) / iry if iry > 0 else 2
        if abs(ti) < 1:
            dxi = irx * math.sqrt(1 - ti * ti)
            hline(int(cx - dx), int(cx - dxi), y, c)
            hline(int(cx + dxi), int(cx + dx), y, c)
        else:
            hline(int(cx - dx), int(cx + dx), y, c)


def polygon(points, c):
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hline(int(xs[i]), int(xs[i + 1]), y, c)


def thick_line(x0, y0, x1, y1, thick, c):
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(2, int(dist * S / 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, thick / 2, c)


def arc_line(cx, cy, rx, ry, a0, a1, thick, c):
    steps = 90
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            thick_line(prev[0], prev[1], p[0], p[1], thick, c)
        prev = p


def pawprint(cx, cy, scale, angle_deg, c):
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)

    def rot(dx, dy):
        return (cx + (dx * ca - dy * sa) * scale,
                cy + (dx * sa + dy * ca) * scale)
    bx, by = rot(0, 6)
    ellipse(bx, by, 15 * scale, 12 * scale, c)
    for dx, dy in ((-17, -8), (-6, -15), (6, -15), (17, -8)):
        tx, ty = rot(dx, dy)
        ellipse(tx, ty, 6.5 * scale, 8.5 * scale, c)


def draw():
    # ---- room ----
    rect(0, 0, 1024, 700, WALL)
    rect(0, 700, 1024, 324, FLOOR)
    for i, y in enumerate(range(742, 1024, 56)):      # floor planks
        rect(0, y, 1024, 5, FLOOR_D)
    rect(0, 692, 1024, 10, WALL_D)                    # skirting
    # crooked picture frame on the wall (someone bumped it)
    polygon([(96, 120), (300, 96), (316, 268), (112, 292)], (146, 92, 52))
    polygon([(116, 138), (284, 118), (296, 252), (128, 272)], (168, 216, 232))
    circle(238, 168, 26, GOLD)                        # sun in the picture
    polygon([(128, 272), (200, 196), (252, 244), (296, 252)], (96, 168, 110))
    # rug
    ellipse(500, 880, 470, 128, RUG_D)
    ellipse(500, 872, 470, 128, RUG)
    ring(500, 872, 408, 104, 10, RUG_RING)
    ellipse(500, 872, 330, 80, RUG_D)

    # ---- empty fishbowl (right) ----
    bx, by = 806, 618
    # stand shadow + bowl body
    ellipse(bx, 788, 142, 20, RUG_D)
    circle(bx, by, 152, GLASS)
    # water (lower 2/3), clipped by bowl circle rows
    for y in range(int((by - 30) * S), int((by + 152) * S)):
        yy = y / S
        t = (yy - by) / 152
        if abs(t) > 1:
            continue
        dx = 152 * math.sqrt(1 - t * t)
        hline(int((bx - dx + 8) * S), int((bx + dx - 8) * S), y, WATER)
    ellipse(bx, by - 30, 138, 20, WATER_D)            # water surface
    ellipse(bx, by - 34, 138, 18, (140, 208, 242))
    # little castle + gravel, but NO fish
    rect(bx - 34, by + 78, 68, 52, (240, 170, 90))
    rect(bx - 46, by + 58, 24, 72, (240, 170, 90))
    rect(bx + 22, by + 58, 24, 72, (240, 170, 90))
    polygon([(bx - 50, by + 60), (bx - 34, by + 30), (bx - 18, by + 60)], PINK_D)
    polygon([(bx + 18, by + 60), (bx + 34, by + 30), (bx + 50, by + 60)], PINK_D)
    rect(bx - 10, by + 96, 20, 34, (146, 92, 52))
    for gx, gc in ((-82, PINK), (-48, GOLD), (-14, WHITE), (22, PINK),
                   (56, GOLD), (84, WHITE)):
        ellipse(bx + gx, by + 110, 15, 10, gc)
    # bubbles rising to nobody
    for cx, cy, r in ((bx - 74, by - 6, 11), (bx - 58, by - 44, 8),
                      (bx + 66, by + 18, 9), (bx + 82, by - 20, 7)):
        ring(cx, cy, r, r, 3.5, WHITE)
    # bowl rim + glass shine + base
    ring(bx, by - 128, 96, 24, 13, (140, 205, 230))
    ellipse(bx, by - 128, 84, 16, WALL)
    arc_line(bx, by, 132, 132, 128, 196, 13, WHITE)
    rect(bx - 66, by + 142, 132, 18, (140, 205, 230))
    # splash droplets escaping the bowl
    for cx, cy, r in ((bx - 168, by - 96, 13), (bx - 196, by - 40, 10),
                      (bx + 160, by - 118, 11), (bx + 186, by - 56, 9),
                      (bx - 150, by - 150, 9)):
        circle(cx, cy, r, WATER)
        polygon([(cx - r * 0.7, cy - r * 0.4), (cx + r * 0.7, cy - r * 0.4),
                 (cx, cy - r * 2.0)], WATER)

    # wet pawprint trail: bowl -> cat
    pawprint(716, 862, 1.2, -42, (140, 208, 242))
    pawprint(640, 908, 1.2, -34, (140, 208, 242))
    pawprint(556, 944, 1.15, -26, (110, 190, 235))

    # ---- the cat (centre-left, sitting very properly) ----
    cx = 400
    # haunches + body
    ellipse(cx - 168, 742, 104, 138, ORANGE)
    ellipse(cx + 168, 742, 104, 138, ORANGE)
    ellipse(cx, 668, 196, 232, ORANGE)
    ellipse(cx, 716, 118, 168, CREAM)                 # chest/belly
    # body stripes
    for sx, sy in ((-178, 600), (-190, 668), (178, 600), (190, 668)):
        thick_line(cx + sx - 26, sy, cx + sx + 26, sy + 16, 18, ORANGE_D)
    # front legs straight down, paws together (prim!)
    rect(cx - 86, 700, 62, 168, ORANGE)
    rect(cx + 24, 700, 62, 168, ORANGE)
    ellipse(cx - 55, 704, 31, 26, ORANGE)
    ellipse(cx + 55, 704, 31, 26, ORANGE)
    # tail curled around the front over the rug, striped, cream tip
    arc_line(cx + 10, 796, 262, 96, -6, 158, 54, ORANGE)
    for a in (16, 48, 82, 116):
        ar = math.radians(a)
        tx, ty = cx + 10 + 262 * math.cos(ar), 796 + 96 * math.sin(ar)
        thick_line(tx - 12, ty - 24, tx + 12, ty + 24, 16, ORANGE_D)
    ellipse(cx - 55, 872, 46, 30, ORANGE_L)
    ellipse(cx + 55, 872, 46, 30, ORANGE_L)
    for tx in (-72, -55, -38, 38, 55, 72):            # toe lines
        thick_line(cx + tx, 856, cx + tx, 884, 6, ORANGE_D)
    # side paws peeking out
    ellipse(cx - 212, 856, 56, 32, ORANGE_L)
    ellipse(cx + 212, 856, 56, 32, ORANGE_L)

    # ears
    polygon([(cx - 196, 330), (cx - 226, 128), (cx - 62, 216)], ORANGE)
    polygon([(cx + 196, 330), (cx + 226, 128), (cx + 62, 216)], ORANGE)
    polygon([(cx - 182, 300), (cx - 198, 176), (cx - 96, 232)], PINK)
    polygon([(cx + 182, 300), (cx + 198, 176), (cx + 96, 232)], PINK)
    # head
    ellipse(cx, 392, 238, 206, ORANGE)
    # bulging cheek (something is in there)
    circle(cx + 168, 486, 92, ORANGE)
    # forehead stripes
    for dx in (-72, 0, 72):
        thick_line(cx + dx, 206, cx + dx, 268, 20, ORANGE_D)
    thick_line(cx - 196, 368, cx - 146, 384, 16, ORANGE_D)
    thick_line(cx + 196, 352, cx + 152, 366, 16, ORANGE_D)
    # muzzle
    ellipse(cx + 30, 510, 150, 92, CREAM)
    ellipse(cx - 84, 496, 66, 52, CREAM)
    # blush
    ellipse(cx - 168, 486, 42, 24, BLUSH)
    ellipse(cx + 196, 440, 36, 20, BLUSH)

    # huge innocent eyes, gazing up-left at nobody in particular
    for ex in (cx - 104, cx + 96):
        ellipse(ex, 398, 56, 64, WHITE)
        circle(ex - 13, 380, 35, (66, 148, 84))       # green iris, up-left
        circle(ex - 13, 380, 18, INK)
        circle(ex - 26, 365, 12, WHITE)               # sparkle
        circle(ex + 1, 396, 6, WHITE)
        arc_line(ex, 398, 56, 64, 196, 344, 11, INK)  # upper lash line
    # raised innocent brows
    arc_line(cx - 104, 306, 56, 30, 205, 335, 12, ORANGE_D)
    arc_line(cx + 96, 306, 56, 30, 205, 335, 12, ORANGE_D)

    # nose + small prim mouth, firmly closed
    polygon([(cx - 4, 478), (cx + 44, 478), (cx + 20, 506)], PINK_D)
    thick_line(cx + 20, 506, cx + 20, 528, 8, INK)
    arc_line(cx - 16, 516, 38, 26, 18, 128, 9, INK)
    arc_line(cx + 56, 516, 38, 26, 52, 162, 9, INK)

    # THE CLUE: a fish tail sticking out of the corner of the mouth
    def quad(p0, p1, p2, n=14):
        pts = []
        for i in range(n + 1):
            t = i / n
            pts.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                        (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]))
        return pts
    base_t, base_b = (cx + 86, 514), (cx + 94, 570)
    notch = (cx + 156, 542)
    tail_pts = (quad(base_t, (cx + 168, 414), (cx + 242, 444))
                + quad((cx + 242, 444), (cx + 196, 496), notch)
                + quad(notch, (cx + 200, 594), (cx + 248, 644))
                + quad((cx + 248, 644), (cx + 176, 618), base_b))
    polygon(tail_pts, FISH)
    for tx, ty in ((cx + 228, 468), (cx + 182, 542), (cx + 234, 618)):
        thick_line(cx + 104, 542, tx, ty, 6, FISH_D)
    # one droplet on the chin
    circle(cx + 118, 592, 10, WATER)
    polygon([(cx + 111, 588), (cx + 125, 588), (cx + 118, 570)], WATER)

    # whiskers (left side neat; right side slightly bent by events)
    for y0, y1 in ((478, 448), (506, 502), (534, 556)):
        thick_line(cx - 150, y0, cx - 300, y1, 7, (120, 96, 84))
    thick_line(cx + 192, 428, cx + 304, 390, 7, (120, 96, 84))

    # halo, floating innocently above
    ring(cx - 6, 128, 118, 34, 17, GOLD_D)
    ring(cx - 6, 122, 118, 34, 15, GOLD)
    for sx, sy in ((cx - 196, 96), (cx + 196, 78), (cx + 150, 168)):
        polygon([(sx, sy - 22), (sx + 7, sy - 7), (sx + 22, sy),
                 (sx + 7, sy + 7), (sx, sy + 22), (sx - 7, sy + 7),
                 (sx - 22, sy), (sx - 7, sy - 7)], GOLD)


def downsample():
    """Box-downsample the supersampled canvas to 1024x1024 RGB bytes."""
    out = bytearray(W * H * 3)
    row = CW * 3
    for y in range(H):
        top = (2 * y) * row
        bot = top + row
        o = y * W * 3
        for x in range(W):
            i = top + 6 * x
            j = bot + 6 * x
            out[o] = (canvas[i] + canvas[i + 3] + canvas[j] + canvas[j + 3]) >> 2
            out[o + 1] = (canvas[i + 1] + canvas[i + 4] +
                          canvas[j + 1] + canvas[j + 4]) >> 2
            out[o + 2] = (canvas[i + 2] + canvas[i + 5] +
                          canvas[j + 2] + canvas[j + 5]) >> 2
            o += 3
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    rgb = downsample()
    if len(sys.argv) > 1:
        targets = [sys.argv[1]]
    else:
        targets = ["/output/entry.png", "output/entry.png"]
    for path in targets:
        try:
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            size = write_png(path, rgb)
            print(f"wrote {path} ({W}x{H}, {size} bytes)")
            return
        except OSError:
            continue
    raise SystemExit("could not write entry.png anywhere")


if __name__ == "__main__":
    main()
