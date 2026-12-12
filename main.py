"""One image: the fridge at 3 a.m., where the corn has a dentist appointment.

Standard-library only. A small scanline rasterizer draws the scene at 2x
and box-downsamples to a deterministic 1024x1024 PNG.
"""

import math
import os
import struct
import zlib

W = 1024
S = 2  # supersample factor
CW = W * S

# palette
NAVY_TOP = (16, 28, 58)
NAVY_BOT = (28, 48, 92)
SHELF = (70, 102, 156)
SHELF_DARK = (44, 68, 112)
GLOW = (255, 226, 150)
CORN_DARK = (196, 128, 18)
CORN = (250, 190, 40)
CORN_LIGHT = (255, 214, 84)
CORN_PALE = (255, 232, 140)
HUSK = (52, 160, 76)
HUSK_DARK = (34, 118, 56)
TEAL = (24, 168, 176)
TEAL_DARK = (14, 116, 128)
CHAIR = (96, 140, 180)
CHAIR_DARK = (62, 98, 140)
WHITE = (248, 250, 252)
INK = (24, 30, 48)
RED = (226, 72, 72)
PINK = (248, 150, 160)
CHEESE = (252, 200, 64)
CHEESE_DARK = (224, 164, 36)
EGG = (250, 246, 236)
SWEAT = (140, 210, 250)


class Canvas:
    def __init__(self):
        self.px = bytearray(CW * CW * 3)

    def _span(self, y, x0, x1, color, alpha=255):
        if y < 0 or y >= CW:
            return
        x0 = max(0, x0)
        x1 = min(CW - 1, x1)
        if x1 < x0:
            return
        base = (y * CW + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.px[base:base + n * 3] = bytes(color) * n
        else:
            inv = 255 - alpha
            for i in range(n):
                o = base + i * 3
                self.px[o] = (color[0] * alpha + self.px[o] * inv) // 255
                self.px[o + 1] = (color[1] * alpha + self.px[o + 1] * inv) // 255
                self.px[o + 2] = (color[2] * alpha + self.px[o + 2] * inv) // 255

    def rect(self, x, y, w, h, color, alpha=255):
        for yy in range(int(y * S), int((y + h) * S)):
            self._span(yy, int(x * S), int((x + w) * S) - 1, color, alpha)

    def circle(self, cx, cy, r, color, alpha=255):
        cx, cy, r = cx * S, cy * S, r * S
        for yy in range(int(cy - r), int(cy + r) + 1):
            dy = yy - cy
            dx = math.sqrt(max(0.0, r * r - dy * dy))
            self._span(yy, int(cx - dx), int(cx + dx), color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            dx = rx * math.sqrt(max(0.0, 1.0 - t * t))
            self._span(yy, int(cx - dx), int(cx + dx), color, alpha)

    def polygon(self, pts, color, alpha=255):
        pts = [(x * S, y * S) for x, y in pts]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, int(nodes[i]), int(nodes[i + 1]), color, alpha)

    def line(self, x1, y1, x2, y2, width, color, alpha=255):
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(2, int(dist * S / 2))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                        width / 2, color, alpha)

    def thick_path(self, pts, width, color, alpha=255):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                      width, color, alpha)


def background(c):
    for y in range(W):
        t = y / W
        col = tuple(int(NAVY_TOP[i] + (NAVY_BOT[i] - NAVY_TOP[i]) * t)
                    for i in range(3))
        c.rect(0, y, W, 1, col)
    # fridge back-wall panel seams
    for x in (170, 512, 854):
        c.rect(x, 0, 5, 830, SHELF_DARK, 120)
    # top shelf with sleepy jars and a milk carton silhouette
    c.rect(0, 196, W, 16, SHELF)
    c.rect(0, 212, W, 8, SHELF_DARK)
    for x, w, h, col in ((70, 74, 104, (120, 70, 60)), (168, 60, 84, (90, 130, 90)),
                         (790, 66, 96, (110, 90, 140)), (884, 84, 112, (150, 120, 70))):
        c.rect(x, 196 - h, w, h, col, 210)
        c.rect(x + 6, 196 - h - 14, w - 12, 14, SHELF_DARK, 220)
    c.polygon([(300, 196), (300, 96), (340, 66), (380, 96), (380, 196)],
              (200, 214, 232), 200)
    c.polygon([(340, 66), (380, 96), (340, 96)], (160, 180, 205), 200)
    # sliver of door light down the left edge
    c.rect(0, 0, 16, 824, GLOW, 90)
    c.rect(16, 0, 10, 824, GLOW, 36)
    # main shelf floor
    c.rect(0, 824, W, 18, SHELF)
    c.rect(0, 842, W, 182, SHELF_DARK)
    c.rect(0, 842, W, 6, (30, 50, 88))


def clock(c):
    c.circle(128, 320, 62, INK)
    c.circle(128, 320, 54, WHITE)
    for ang in range(0, 360, 30):
        a = math.radians(ang)
        c.circle(128 + 44 * math.sin(a), 320 - 44 * math.cos(a), 4, INK)
    c.line(128, 320, 128, 282, 9, INK)      # minute hand up
    c.line(128, 320, 162, 320, 11, RED)     # hour hand on three
    c.circle(128, 320, 8, INK)


def chair(c):
    # reclined dentist chair peeking out under the corn's underside
    c.polygon([(300, 790), (620, 470), (706, 556), (410, 856)], CHAIR_DARK)
    c.polygon([(322, 776), (618, 486), (684, 552), (412, 830)], CHAIR)
    c.polygon([(350, 796), (690, 796), (726, 846), (318, 846)], CHAIR)
    c.polygon([(350, 796), (690, 796), (702, 818), (338, 818)], CHAIR_DARK)
    c.polygon([(492, 838), (562, 838), (578, 896), (476, 896)], CHAIR_DARK)
    c.ellipse(527, 906, 132, 20, CHAIR_DARK)
    c.ellipse(527, 898, 132, 18, CHAIR)


def corn(c):
    # axis from husk end (low-left) to tip (high-right)
    ax, ay = 315, 685
    bx, by = 655, 355
    ux, uy = bx - ax, by - ay
    length = math.hypot(ux, uy)
    ux, uy = ux / length, uy / length
    vx, vy = -uy, ux
    # husk leaves fanning from the base
    for pts, col in (
        ([(ax, ay), (170, 780), (210, 640), (300, 600)], HUSK_DARK),
        ([(ax, ay), (250, 860), (330, 720), (380, 640)], HUSK),
        ([(ax, ay), (150, 620), (260, 540), (350, 590)], HUSK),
    ):
        c.polygon(pts, col)
    # cob body with a dark rim
    c.line(ax, ay, bx, by, 232, CORN_DARK)
    c.line(ax, ay, bx, by, 208, CORN)
    # kernel rows
    shades = (CORN_LIGHT, CORN_PALE, CORN, CORN_LIGHT)
    row = 0
    t = 26
    while t < length - 10:
        off = -78
        col_i = 0
        while off <= 78:
            if math.hypot(off, 0) < 96:
                jitter = 6 if (row + col_i) % 2 else -6
                cx = ax + ux * (t + jitter) + vx * off
                cy = ay + uy * (t + jitter) + vy * off
                c.circle(cx, cy, 19, CORN_DARK)
                c.circle(cx, cy, 16, shades[(row + col_i) % len(shades)])
            off += 39
            col_i += 1
        t += 40
        row += 1
    # face near the tip, staring at the floss in horror
    fx, fy = ax + ux * (length - 118), ay + uy * (length - 118)
    for sgn in (-1, 1):
        ex = fx + vx * 44 * sgn + ux * 26
        ey = fy + vy * 44 * sgn + uy * 26
        c.circle(ex, ey, 27, WHITE)
        c.circle(ex + 10, ey - 4, 12, INK)
        c.circle(ex + 14, ey - 9, 4, WHITE)
        # raised worried brow
        c.line(ex - 24, ey - 40, ex + 22, ey - 52, 9, CORN_DARK)
    mx, my = fx - ux * 34, fy - uy * 34
    c.ellipse(mx, my, 34, 26, (120, 36, 36))
    c.ellipse(mx, my + 12, 20, 12, PINK)
    for sgn in (-1, 1):
        c.circle(fx + vx * 82 * sgn, fy + vy * 82 * sgn, 16, PINK, 170)
    # sweat drops flying off
    for dx, dy in ((142, -104), (188, -28)):
        x, y = fx + dx, fy + dy
        c.polygon([(x, y - 26), (x - 13, y + 8), (x + 13, y + 8)], SWEAT)
        c.circle(x, y + 8, 13, SWEAT)
    return fx, fy, ux, uy, vx, vy


def toothbrush(c, fx, fy):
    # the dentist: a toothbrush standing on the shelf, floss in both hands
    x = 848
    c.ellipse(x, 872, 66, 14, (20, 34, 66), 160)
    # legs and shoes
    c.line(x - 18, 780, x - 26, 852, 20, TEAL_DARK)
    c.line(x + 18, 780, x + 30, 852, 20, TEAL_DARK)
    c.ellipse(x - 34, 862, 30, 13, RED)
    c.ellipse(x + 40, 862, 30, 13, RED)
    # handle body
    c.polygon([(x - 34, 800), (x - 30, 470), (x + 30, 470), (x + 34, 800)],
              TEAL)
    c.polygon([(x - 34, 800), (x - 30, 470), (x - 12, 470), (x - 14, 800)],
              TEAL_DARK)
    # brush head with bristles facing the patient
    c.rect(x - 34, 330, 68, 150, TEAL_DARK)
    for i in range(5):
        yy = 344 + i * 27
        c.rect(x - 78, yy, 46, 17, WHITE if i % 2 else (170, 224, 248))
    # head mirror on a strap
    c.line(x - 34, 452, x + 34, 452, 12, INK)
    c.circle(x, 452, 24, (210, 228, 244))
    c.circle(x, 452, 24, INK, 0)
    c.circle(x - 7, 445, 7, WHITE)
    # determined eyes under the mirror
    for sgn in (-1, 1):
        c.circle(x + 17 * sgn, 512, 13, WHITE)
        c.circle(x + 17 * sgn - 5, 512, 6, INK)
        c.line(x + 17 * sgn - 14, 492, x + 17 * sgn + 13, 498, 7, INK)
    c.line(x - 12, 552, x + 14, 552, 7, INK)
    # arms reaching left with the floss
    c.line(x - 28, 600, x - 128, 520, 19, TEAL)
    c.line(x - 28, 660, x - 118, 612, 19, TEAL)
    c.circle(x - 132, 518, 17, WHITE)
    c.circle(x - 122, 614, 17, WHITE)
    # floss: from upper hand, zigzagging between kernels, to lower hand
    pts = [(x - 132, 518), (fx + 118, fy - 42), (fx + 74, fy + 12),
           (fx + 120, fy + 62), (fx + 70, fy + 108), (x - 122, 614)]
    c.thick_path(pts, 7, WHITE)
    c.thick_path(pts, 3, (190, 220, 240))


def waiting_room(c):
    # bench with the next patients, both holding their cheeks
    c.rect(40, 792, 272, 20, CHAIR_DARK)
    c.rect(60, 812, 18, 58, CHAIR_DARK)
    c.rect(272, 812, 18, 58, CHAIR_DARK)
    # egg with a magazine it is too nervous to read
    c.ellipse(122, 706, 54, 70, EGG)
    c.circle(104, 686, 9, INK)
    c.circle(144, 686, 9, INK)
    c.line(110, 720, 138, 720, 6, INK)
    c.polygon([(88, 746), (158, 736), (164, 792), (96, 800)], (240, 120, 90))
    c.polygon([(123, 741), (158, 736), (164, 792), (130, 796)], (250, 170, 120))
    c.line(168, 736, 176, 694, 13, EGG)
    c.circle(178, 688, 13, EGG)
    # tomato with an ice pack pressed to its cheek
    c.circle(248, 730, 56, RED)
    c.circle(230, 706, 16, (240, 110, 100))
    c.polygon([(248, 676), (226, 652), (248, 664), (262, 644), (268, 668),
               (292, 656), (272, 680)], HUSK)
    c.circle(232, 724, 8, INK)
    c.circle(266, 724, 8, INK)
    c.line(238, 752, 262, 748, 6, INK)
    c.ellipse(302, 734, 21, 32, (150, 205, 245))
    c.ellipse(302, 734, 13, 23, (190, 228, 252))
    c.line(302, 716, 302, 752, 7, WHITE)
    c.line(288, 734, 316, 734, 7, WHITE)
    c.line(296, 786, 306, 756, 13, (190, 60, 60))
    c.circle(308, 750, 12, RED)


def lamp(c):
    # articulated arm in from the top-right, head over the patient
    c.line(1024, 36, 852, 104, 22, INK)
    c.circle(852, 104, 17, INK)
    c.line(852, 104, 748, 176, 20, INK)
    c.polygon([(660, 262), (730, 180), (802, 222), (736, 302)], (240, 244, 248))
    c.line(730, 180, 802, 222, 14, INK)
    c.polygon([(660, 262), (736, 302), (716, 326), (644, 288)], GLOW)
    # warm cone of light over the patient
    c.polygon([(648, 292), (720, 326), (880, 740), (470, 830)], GLOW, 16)
    c.circle(692, 290, 26, GLOW, 220)
    c.circle(692, 290, 44, GLOW, 60)


def render():
    c = Canvas()
    background(c)
    clock(c)
    chair(c)
    fx, fy, *_ = corn(c)
    lamp(c)
    waiting_room(c)
    toothbrush(c, fx, fy)
    # box downsample 2x -> 1024
    out = bytearray(W * W * 3)
    for y in range(W):
        for x in range(W):
            o = (y * W + x) * 3
            for ch in range(3):
                total = 0
                for dy in (0, 1):
                    row = ((y * S + dy) * CW + x * S) * 3 + ch
                    total += c.px[row] + c.px[row + 3]
                out[o + ch] = total // 4
    return bytes(out)


def png_bytes(rgb):
    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    raw = bytearray()
    stride = W * 3
    for y in range(W):
        raw.append(0)
        raw.extend(rgb[y * stride:(y + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(png_bytes(render()))


if __name__ == "__main__":
    main()
