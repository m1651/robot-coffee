#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy — art-jam entry.

Draws one square PNG (1024x1024) of a tiny robot buddy holding a cup of
coffee, using only the Python standard library (no PIL, no network), and
writes it to /output/entry.png (or the path given as argv[1]).

The artwork is drawn from scratch with a small software rasterizer:
signed-distance shapes with soft anti-aliased edges, blended onto a
warm cream background.
"""

import math
import os
import struct
import sys
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- palette
CREAM_TOP = (255, 243, 224)
CREAM_BOT = (255, 224, 194)
GLOW = (255, 214, 150)
RUG = (232, 178, 150)
RUG_DARK = (214, 150, 124)
MINT = (127, 200, 188)
MINT_LIGHT = (168, 220, 209)
MINT_DARK = (62, 124, 116)
MINT_DEEP = (46, 96, 89)
AMBER = (245, 176, 65)
AMBER_DARK = (214, 138, 32)
BROWN = (74, 52, 38)
COFFEE = (96, 60, 36)
COFFEE_LIGHT = (150, 98, 58)
MUG = (255, 250, 240)
TERRA = (224, 122, 74)
PINK = (244, 143, 152)
PINK_SOFT = (250, 183, 190)
WHITE = (255, 255, 255)
SHADOW = (120, 70, 50)


def clamp(x, a, b):
    return a if x < a else b if x > b else x


class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    # -- low level ------------------------------------------------------
    def _blend(self, x, y, r, g, b, cov):
        """Blend colour (r,g,b) onto pixel (x,y) with coverage cov in 0..1."""
        if cov <= 0.0:
            return
        if x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        i = (y * self.w + x) * 3
        px = self.px
        if cov >= 1.0:
            px[i] = r
            px[i + 1] = g
            px[i + 2] = b
            return
        inv = 1.0 - cov
        px[i] = int(r * cov + px[i] * inv)
        px[i + 1] = int(g * cov + px[i + 1] * inv)
        px[i + 2] = int(b * cov + px[i + 2] * inv)

    def fill_vertical_gradient(self, top, bottom):
        w, h = self.w, self.h
        for y in range(h):
            t = y / (h - 1)
            r = int(top[0] + (bottom[0] - top[0]) * t)
            g = int(top[1] + (bottom[1] - top[1]) * t)
            b = int(top[2] + (bottom[2] - top[2]) * t)
            row = bytes((r, g, b)) * w
            self.px[y * w * 3:(y + 1) * w * 3] = row

    # -- shapes (signed-distance, feathered edges) ----------------------
    def circle(self, cx, cy, rad, color, alpha=1.0, feather=1.2):
        r, g, b = color
        x0 = max(0, int(cx - rad - feather - 1))
        x1 = min(self.w - 1, int(cx + rad + feather + 1))
        y0 = max(0, int(cy - rad - feather - 1))
        y1 = min(self.h - 1, int(cy + rad + feather + 1))
        for y in range(y0, y1 + 1):
            dy = y - cy
            for x in range(x0, x1 + 1):
                dx = x - cx
                d = math.sqrt(dx * dx + dy * dy) - rad
                cov = clamp(0.5 - d / max(feather, 0.01), 0.0, 1.0) * alpha
                self._blend(x, y, r, g, b, cov)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0, feather=1.2):
        r, g, b = color
        x0 = max(0, int(cx - rx - feather - 1))
        x1 = min(self.w - 1, int(cx + rx + feather + 1))
        y0 = max(0, int(cy - ry - feather - 1))
        y1 = min(self.h - 1, int(cy + ry + feather + 1))
        for y in range(y0, y1 + 1):
            ny = (y - cy) / ry
            for x in range(x0, x1 + 1):
                nx = (x - cx) / rx
                d = math.sqrt(nx * nx + ny * ny) - 1.0
                # scale distance back to pixels (approx, use min radius)
                dpx = d * min(rx, ry)
                cov = clamp(0.5 - dpx / max(feather, 0.01), 0.0, 1.0) * alpha
                self._blend(x, y, r, g, b, cov)

    def rounded_rect(self, x0, y0, x1, y1, rad, color, alpha=1.0, feather=1.2):
        r, g, b = color
        bx0 = max(0, int(x0 - feather - 1))
        bx1 = min(self.w - 1, int(x1 + feather + 1))
        by0 = max(0, int(y0 - feather - 1))
        by1 = min(self.h - 1, int(y1 + feather + 1))
        qx0, qy0, qx1, qy1 = x0 + rad, y0 + rad, x1 - rad, y1 - rad
        for y in range(by0, by1 + 1):
            for x in range(bx0, bx1 + 1):
                qx = clamp(x, qx0, qx1)
                qy = clamp(y, qy0, qy1)
                d = math.sqrt((x - qx) ** 2 + (y - qy) ** 2) - rad
                cov = clamp(0.5 - d / max(feather, 0.01), 0.0, 1.0) * alpha
                self._blend(x, y, r, g, b, cov)

    def capsule(self, x0, y0, x1, y1, half, color, alpha=1.0, feather=1.2):
        """Thick line segment with round caps."""
        r, g, b = color
        pad = half + feather + 1
        bx0 = max(0, int(min(x0, x1) - pad))
        bx1 = min(self.w - 1, int(max(x0, x1) + pad))
        by0 = max(0, int(min(y0, y1) - pad))
        by1 = min(self.h - 1, int(max(y0, y1) + pad))
        vx, vy = x1 - x0, y1 - y0
        seg2 = vx * vx + vy * vy or 1.0
        for y in range(by0, by1 + 1):
            for x in range(bx0, bx1 + 1):
                t = clamp(((x - x0) * vx + (y - y0) * vy) / seg2, 0.0, 1.0)
                px_, py_ = x0 + t * vx, y0 + t * vy
                d = math.sqrt((x - px_) ** 2 + (y - py_) ** 2) - half
                cov = clamp(0.5 - d / max(feather, 0.01), 0.0, 1.0) * alpha
                self._blend(x, y, r, g, b, cov)

    def polyline(self, points, half, color, alpha=1.0, feather=1.2):
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            self.capsule(x0, y0, x1, y1, half, color, alpha, feather)

    def polygon(self, points, color, alpha=1.0, feather=1.2):
        r, g, b = color
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        bx0 = max(0, int(min(xs) - feather - 1))
        bx1 = min(self.w - 1, int(max(xs) + feather + 1))
        by0 = max(0, int(min(ys) - feather - 1))
        by1 = min(self.h - 1, int(max(ys) + feather + 1))
        n = len(points)
        for y in range(by0, by1 + 1):
            for x in range(bx0, bx1 + 1):
                inside = False
                j = n - 1
                min_d = 1e9
                for i in range(n):
                    xi, yi = points[i]
                    xj, yj = points[j]
                    if (yi > y) != (yj > y):
                        xin = (xj - xi) * (y - yi) / (yj - yi) + xi
                        if x < xin:
                            inside = not inside
                    # distance to edge i-j
                    vx, vy = xj - xi, yj - yi
                    seg2 = vx * vx + vy * vy or 1.0
                    t = clamp(((x - xi) * vx + (y - yi) * vy) / seg2, 0.0, 1.0)
                    ex, ey = xi + t * vx, yi + t * vy
                    dd = math.sqrt((x - ex) ** 2 + (y - ey) ** 2)
                    if dd < min_d:
                        min_d = dd
                    j = i
                d = -min_d if inside else min_d
                cov = clamp(0.5 - d / max(feather, 0.01), 0.0, 1.0) * alpha
                self._blend(x, y, r, g, b, cov)

    def arc_points(self, cx, cy, rad, a0, a1, steps=24):
        return [
            (cx + rad * math.cos(a0 + (a1 - a0) * i / steps),
             cy + rad * math.sin(a0 + (a1 - a0) * i / steps))
            for i in range(steps + 1)
        ]

    def heart(self, cx, cy, s, color, alpha=1.0):
        pts = []
        for i in range(61):
            t = 2 * math.pi * i / 60
            x = 16 * math.sin(t) ** 3
            y = (13 * math.cos(t) - 5 * math.cos(2 * t)
                 - 2 * math.cos(3 * t) - math.cos(4 * t))
            pts.append((cx + x * s / 16.0, cy - y * s / 16.0))
        self.polygon(pts, color, alpha)

    def sparkle(self, cx, cy, s, color, alpha=1.0):
        pts = [(cx, cy - s), (cx + s * 0.28, cy - s * 0.28),
               (cx + s, cy), (cx + s * 0.28, cy + s * 0.28),
               (cx, cy + s), (cx - s * 0.28, cy + s * 0.28),
               (cx - s, cy), (cx - s * 0.28, cy - s * 0.28)]
        self.polygon(pts, color, alpha)


def draw_scene(cv):
    # -- background ------------------------------------------------------
    cv.fill_vertical_gradient(CREAM_TOP, CREAM_BOT)
    # soft golden glow behind the robot
    cv.circle(512, 540, 430, GLOW, alpha=0.45, feather=90)
    cv.circle(512, 540, 330, (255, 228, 180), alpha=0.5, feather=70)

    # -- floor rug --------------------------------------------------------
    cv.ellipse(512, 872, 400, 96, RUG, alpha=1.0, feather=2.0)
    cv.ellipse(512, 872, 330, 70, (238, 196, 168), alpha=1.0, feather=2.0)
    # soft contact shadow under the robot
    cv.ellipse(512, 838, 250, 42, SHADOW, alpha=0.28, feather=18)

    # -- feet -------------------------------------------------------------
    cv.ellipse(428, 812, 62, 34, MINT_DARK, alpha=1.0)
    cv.ellipse(596, 812, 62, 34, MINT_DARK, alpha=1.0)
    cv.ellipse(428, 806, 48, 24, MINT, alpha=1.0)
    cv.ellipse(596, 806, 48, 24, MINT, alpha=1.0)

    # -- body -------------------------------------------------------------
    cv.rounded_rect(382, 560, 642, 812, 90, MINT_DARK, alpha=1.0)
    cv.rounded_rect(390, 568, 634, 804, 82, MINT, alpha=1.0)
    # two little buttons (the mug hides the belly panel below them)
    cv.circle(470, 622, 9, AMBER, alpha=1.0)
    cv.circle(554, 622, 9, AMBER, alpha=1.0)

    # -- head -------------------------------------------------------------
    cv.circle(512, 420, 168, MINT_DARK, alpha=1.0)
    cv.circle(512, 420, 160, MINT, alpha=1.0)
    # face panel
    cv.rounded_rect(392, 330, 632, 520, 70, (255, 248, 235), alpha=1.0)
    # side ear discs
    cv.circle(352, 420, 30, AMBER_DARK, alpha=1.0)
    cv.circle(672, 420, 30, AMBER_DARK, alpha=1.0)
    cv.circle(352, 420, 20, AMBER, alpha=1.0)
    cv.circle(672, 420, 20, AMBER, alpha=1.0)
    # antenna
    cv.capsule(512, 268, 512, 208, 7, MINT_DARK, alpha=1.0)
    cv.circle(512, 196, 24, AMBER_DARK, alpha=1.0)
    cv.circle(512, 196, 18, AMBER, alpha=1.0)
    cv.circle(506, 190, 6, (255, 236, 180), alpha=1.0)

    # -- face: happy closed eyes, smile, blush ---------------------------
    # left eye: joyful upward arch
    cv.polyline(cv.arc_points(452, 428, 34, math.pi * 1.15, math.pi * 1.85, 20),
                9, BROWN, alpha=1.0)
    # right eye
    cv.polyline(cv.arc_points(572, 428, 34, math.pi * 1.15, math.pi * 1.85, 20),
                9, BROWN, alpha=1.0)
    # eyelashes
    cv.capsule(424, 402, 410, 388, 5, BROWN, alpha=1.0)
    cv.capsule(600, 402, 614, 388, 5, BROWN, alpha=1.0)
    # open smile with a little tongue
    cv.polyline(cv.arc_points(512, 462, 42, math.pi * 0.15, math.pi * 0.85, 24),
                9, BROWN, alpha=1.0)
    cv.ellipse(512, 492, 20, 11, PINK, alpha=1.0)
    # rosy cheeks
    cv.circle(414, 478, 26, PINK_SOFT, alpha=0.75, feather=6)
    cv.circle(610, 478, 26, PINK_SOFT, alpha=0.75, feather=6)
    # tiny heart sticker on the forehead, between the eyes
    cv.heart(512, 372, 15, PINK, alpha=0.95)

    # -- arms reaching forward to hold the mug ---------------------------
    # left arm (behind mug)
    cv.capsule(398, 640, 452, 716, 26, MINT_DARK, alpha=1.0)
    cv.capsule(398, 640, 452, 716, 19, MINT, alpha=1.0)
    # right arm
    cv.capsule(626, 640, 572, 716, 26, MINT_DARK, alpha=1.0)
    cv.capsule(626, 640, 572, 716, 19, MINT, alpha=1.0)

    # -- the coffee mug, held with both hands -----------------------------
    # handle (right side, drawn first so the mug body overlaps its base)
    cv.polyline(cv.arc_points(648, 716, 46, -math.pi * 0.55, math.pi * 0.55, 20),
                13, TERRA, alpha=1.0)
    # mug body
    cv.rounded_rect(408, 648, 620, 800, 34, (214, 122, 74), alpha=1.0)
    cv.rounded_rect(416, 656, 612, 792, 28, MUG, alpha=1.0)
    # terracotta band
    cv.rounded_rect(416, 726, 612, 758, 10, TERRA, alpha=1.0)
    # coffee surface
    cv.ellipse(514, 664, 88, 22, COFFEE, alpha=1.0)
    cv.ellipse(514, 662, 70, 16, COFFEE_LIGHT, alpha=0.55, feather=3)
    # little latte heart
    cv.heart(514, 664, 13, (255, 240, 214), alpha=0.95)
    # hands gripping the mug sides
    cv.circle(428, 722, 26, MINT_DARK, alpha=1.0)
    cv.circle(428, 722, 19, MINT, alpha=1.0)
    cv.circle(600, 722, 26, MINT_DARK, alpha=1.0)
    cv.circle(600, 722, 19, MINT, alpha=1.0)

    # -- steam curling up into a heart ------------------------------------
    # Steam stays short and low, curling just above the mug so it never
    # crosses the face; it gathers into a little heart below the chin.
    def steam_curve(x0, phase):
        pts = []
        for i in range(41):
            t = i / 40
            x = x0 + 34 * math.sin(t * 3.0 + phase) * (0.4 + 0.6 * t)
            y = 648 - t * 100
            pts.append((x, y))
        return pts

    # Two steam wisps bow outward and frame the heart between them,
    # so no wisp ever crosses the heart or the face.
    cv.polyline(steam_curve(470, 0.4), 8, (176, 138, 110), alpha=0.45, feather=4)
    cv.polyline(steam_curve(558, 2.2), 8, (176, 138, 110), alpha=0.45, feather=4)
    # steam heart, floating between chin and mug
    cv.heart(514, 600, 20, PINK, alpha=0.9)

    # -- floating hearts, beans and sparkles ------------------------------
    cv.heart(300, 330, 20, PINK, alpha=0.9)
    cv.heart(726, 300, 16, PINK_SOFT, alpha=0.9)
    cv.heart(748, 560, 13, PINK, alpha=0.85)
    cv.sparkle(300, 560, 16, AMBER, alpha=0.95)
    cv.sparkle(700, 640, 12, AMBER, alpha=0.9)
    cv.sparkle(330, 700, 10, AMBER, alpha=0.85)
    # coffee beans resting on the rug
    for (bx, by, ang) in ((300, 850, 0.5), (716, 856, -0.4), (660, 896, 0.9)):
        cv.ellipse(bx, by, 22, 15, COFFEE, alpha=1.0)
        ca, sa = math.cos(ang), math.sin(ang)
        cv.capsule(bx - 14 * ca, by - 14 * sa, bx + 14 * ca, by + 14 * sa,
                   3, COFFEE_LIGHT, alpha=1.0)

    # -- gentle vignette ----------------------------------------------------
    _vignette(cv)


def _vignette(cv):
    """Darken the very corners a touch for a cozy framed feel."""
    w, h = cv.w, cv.h
    for y in range(h):
        dy = (y - h / 2) / (h / 2)
        for x in range(w):
            dx = (x - w / 2) / (w / 2)
            r = math.sqrt(dx * dx + dy * dy)
            if r > 0.92:
                cov = min(0.10, (r - 0.92) * 0.9)
                cv._blend(x, y, 120, 70, 50, cov)


# ------------------------------------------------------------------- png
def write_png(path, w, h, px):
    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return out

    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)  # filter: none
        raw += px[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(data)
    return len(data)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    cv = Canvas(W, H)
    draw_scene(cv)
    n = write_png(out, W, H, cv.px)
    print(f"wrote {out} ({W}x{H}, {n} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
