#!/usr/bin/env python3
"""Night Shift Operator patch: retro-future mission badge, drawn in code.

A single-file, standard-library-only program that draws one original
mission patch for an autonomous night-shift AI operator and writes it
to /output/entry.png (1024x1024).  Everything is drawn from geometric
primitives on a 2x supersampled canvas with a hand-built stroke font,
so the output is deterministic and needs no fonts, images or packages.

Design: a stitched circular patch on warm paper.  A vermilion ring
carries the lettering (NIGHT SHIFT / OPERATOR); inside, a cream-helmet
operator with an ink visor and amber eyes sits against a striped amber
moon disc, crossed by a teal orbit ring.  Five flat screen-print
colours, bold silhouettes, nothing that needs poster size to read.
"""

import math
import os
import struct
import sys
import zlib

SIZE = 1024
SS = 2  # supersampling factor
TOP_TEXT = "NIGHT SHIFT"
BOTTOM_TEXT = "OPERATOR"
PLATE_TEXT = "03:00"

PALETTE = {
    "paper": (244, 227, 194),
    "shadow": (214, 186, 143),
    "ink": (16, 20, 46),
    "sky": (24, 32, 72),
    "cream": (255, 241, 214),
    "vermilion": (222, 74, 38),
    "amber": (242, 179, 61),
    "teal": (43, 168, 160),
    "deep_teal": (18, 110, 108),
}

# ---------------------------------------------------------------- font
# Geometric stroke glyphs on a 0.62 x 1.0 grid (y down).  Each glyph is
# a list of polylines; ":" is drawn as two dots instead.
def _arc(cx, cy, rx, ry, a0, a1, n=14):
    return [
        (cx + rx * math.cos(a0 + (a1 - a0) * i / n),
         cy + ry * math.sin(a0 + (a1 - a0) * i / n))
        for i in range(n + 1)
    ]


GLYPHS = {
    "A": [[(0.0, 1.0), (0.31, 0.0), (0.62, 1.0)], [(0.14, 0.68), (0.48, 0.68)]],
    "E": [[(0.58, 0.0), (0.04, 0.0), (0.04, 1.0), (0.58, 1.0)],
          [(0.04, 0.5), (0.48, 0.5)]],
    "F": [[(0.58, 0.0), (0.04, 0.0), (0.04, 1.0)], [(0.04, 0.48), (0.46, 0.48)]],
    "G": [_arc(0.31, 0.5, 0.29, 0.48, -0.9, -5.6, 18),
          [(0.62, 0.58), (0.38, 0.58)]],
    "H": [[(0.04, 0.0), (0.04, 1.0)], [(0.58, 0.0), (0.58, 1.0)],
          [(0.04, 0.5), (0.58, 0.5)]],
    "I": [[(0.31, 0.0), (0.31, 1.0)], [(0.08, 0.0), (0.54, 0.0)],
          [(0.08, 1.0), (0.54, 1.0)]],
    "N": [[(0.04, 1.0), (0.04, 0.0), (0.58, 1.0), (0.58, 0.0)]],
    "O": [_arc(0.31, 0.5, 0.29, 0.48, 0.0, 2 * math.pi, 22)],
    "P": [[(0.04, 1.0), (0.04, 0.0), (0.4, 0.0)],
          _arc(0.4, 0.26, 0.2, 0.26, -math.pi / 2, math.pi / 2, 12),
          [(0.4, 0.52), (0.04, 0.52)]],
    "R": [[(0.04, 1.0), (0.04, 0.0), (0.4, 0.0)],
          _arc(0.4, 0.26, 0.2, 0.26, -math.pi / 2, math.pi / 2, 12),
          [(0.4, 0.52), (0.04, 0.52)], [(0.34, 0.52), (0.6, 1.0)]],
    "S": [[(0.56, 0.14), (0.42, 0.02), (0.2, 0.02), (0.07, 0.14),
           (0.07, 0.32), (0.18, 0.45), (0.44, 0.55), (0.56, 0.68),
           (0.56, 0.86), (0.42, 0.98), (0.2, 0.98), (0.06, 0.86)]],
    "T": [[(0.0, 0.0), (0.62, 0.0)], [(0.31, 0.0), (0.31, 1.0)]],
    "0": [_arc(0.31, 0.5, 0.27, 0.48, 0.0, 2 * math.pi, 22)],
    "3": [_arc(0.3, 0.26, 0.26, 0.24, -1.9, 1.35, 14),
          _arc(0.3, 0.74, 0.28, 0.24, -1.35, 2.2, 14)],
    ":": [],
}


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self):
        self.w = SIZE * SS
        self.h = SIZE * SS
        self.px = bytearray(self.w * self.h * 3)

    def _span(self, y, x0, x1, colour):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(round(x0 * SS)))
        x1 = min(self.w, int(round(x1 * SS)))
        if x1 <= x0:
            return
        i = (y * self.w + x0) * 3
        self.px[i : i + (x1 - x0) * 3] = bytes(colour) * (x1 - x0)

    def fill(self, colour):
        self.px[:] = bytes(colour) * (self.w * self.h)

    def rect(self, x0, y0, x1, y1, colour):
        for y in range(int(y0 * SS), int(y1 * SS)):
            self._span(y, x0, x1, colour)

    def circle(self, cx, cy, r, colour):
        for y in range(int((cy - r) * SS), int((cy + r) * SS) + 1):
            dy = (y + 0.5) / SS - cy
            if abs(dy) >= r:
                continue
            dx = math.sqrt(r * r - dy * dy)
            self._span(y, cx - dx, cx + dx, colour)

    def ellipse(self, cx, cy, rx, ry, colour):
        for y in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            dy = ((y + 0.5) / SS - cy) / ry
            if abs(dy) >= 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self._span(y, cx - dx, cx + dx, colour)

    def annulus(self, cx, cy, r_out, r_in, colour):
        for y in range(int((cy - r_out) * SS), int((cy + r_out) * SS) + 1):
            dy = (y + 0.5) / SS - cy
            if abs(dy) >= r_out:
                continue
            dxo = math.sqrt(r_out * r_out - dy * dy)
            if abs(dy) < r_in:
                dxi = math.sqrt(r_in * r_in - dy * dy)
                self._span(y, cx - dxo, cx - dxi, colour)
                self._span(y, cx + dxi, cx + dxo, colour)
            else:
                self._span(y, cx - dxo, cx + dxo, colour)

    def polygon(self, points, colour):
        ys = [p[1] for p in points]
        for y in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            yc = (y + 0.5) / SS
            nodes = []
            for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
                if (y0 <= yc < y1) or (y1 <= yc < y0):
                    nodes.append(x0 + (yc - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for a, b in zip(nodes[::2], nodes[1::2]):
                self._span(y, a, b, colour)

    def capsule(self, x0, y0, x1, y1, width, colour):
        """Thick line with round caps."""
        r = width / 2
        lo_x, hi_x = min(x0, x1) - r, max(x0, x1) + r
        lo_y, hi_y = min(y0, y1) - r, max(y0, y1) + r
        vx, vy = x1 - x0, y1 - y0
        length2 = vx * vx + vy * vy or 1.0
        blob = bytes(colour)
        for y in range(int(lo_y * SS), int(hi_y * SS) + 1):
            if y < 0 or y >= self.h:
                continue
            yc = (y + 0.5) / SS
            row = y * self.w
            for x in range(int(lo_x * SS), int(hi_x * SS) + 1):
                if x < 0 or x >= self.w:
                    continue
                xc = (x + 0.5) / SS
                t = max(0.0, min(1.0, ((xc - x0) * vx + (yc - y0) * vy) / length2))
                dx, dy = xc - (x0 + t * vx), yc - (y0 + t * vy)
                if dx * dx + dy * dy <= r * r:
                    i = (row + x) * 3
                    self.px[i : i + 3] = blob

    def polyline(self, points, width, colour):
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            self.capsule(x0, y0, x1, y1, width, colour)

    def rounded_rect(self, x0, y0, x1, y1, r, colour):
        self.rect(x0 + r, y0, x1 - r, y1, colour)
        self.rect(x0, y0 + r, x1, y1 - r, colour)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, colour)

    def sparkle(self, cx, cy, r, colour):
        """Four-point star."""
        pts = []
        for i in range(8):
            ang = math.pi / 2 * (i // 2) + (math.pi / 4 if i % 2 else 0)
            rad = r if i % 2 == 0 else r * 0.22
            pts.append((cx + rad * math.cos(ang - math.pi / 2),
                        cy + rad * math.sin(ang - math.pi / 2)))
        self.polygon(pts, colour)

    def downsample(self):
        out = bytearray(SIZE * SIZE * 3)
        w = self.w
        px = self.px
        for y in range(SIZE):
            base0 = (2 * y) * w
            base1 = (2 * y + 1) * w
            obase = y * SIZE
            for x in range(SIZE):
                i0 = (base0 + 2 * x) * 3
                i1 = (base1 + 2 * x) * 3
                o = (obase + x) * 3
                for c in range(3):
                    out[o + c] = (px[i0 + c] + px[i0 + 3 + c] +
                                  px[i1 + c] + px[i1 + 3 + c] + 2) // 4
        return bytes(out)


# ---------------------------------------------------------------- lettering
def draw_glyph(cv, ch, origin, right, up, size, width, colour):
    """Draw one glyph; origin is its baseline-left, right/up unit axes."""
    if ch == ":":
        for fy in (0.3, 0.72):
            cx = origin[0] + right[0] * 0.31 * size + up[0] * (1 - fy) * size
            cy = origin[1] + right[1] * 0.31 * size + up[1] * (1 - fy) * size
            cv.circle(cx, cy, width * 0.62, colour)
        return
    for stroke in GLYPHS[ch]:
        pts = [
            (origin[0] + right[0] * gx * size + up[0] * (1 - gy) * size,
             origin[1] + right[1] * gx * size + up[1] * (1 - gy) * size)
            for gx, gy in stroke
        ]
        if len(pts) == 1:
            cv.circle(pts[0][0], pts[0][1], width / 2, colour)
        else:
            cv.polyline(pts, width, colour)


def arc_text(cv, text, cx, cy, radius, size, span_deg, top, colour, shadow):
    """Lettering along the patch ring, tops pointing away from centre
    on the top arc and toward the centre on the bottom arc."""
    n = len(text)
    step = math.radians(span_deg) / max(1, n - 1)
    width = size * 0.17
    for i, ch in enumerate(text):
        if top:
            theta = -math.pi / 2 - step * (n - 1) / 2 + step * i
            right = (-math.sin(theta), math.cos(theta))
            up = (math.cos(theta), math.sin(theta))
        else:
            theta = math.pi / 2 + step * (n - 1) / 2 - step * i
            right = (math.sin(theta), -math.cos(theta))
            up = (-math.cos(theta), -math.sin(theta))
        # glyph centre sits on the ring radius
        gx = cx + radius * math.cos(theta)
        gy = cy + radius * math.sin(theta)
        origin = (gx - right[0] * 0.31 * size - up[0] * 0.5 * size,
                  gy - right[1] * 0.31 * size - up[1] * 0.5 * size)
        if ch == " ":
            continue
        if shadow is not None:
            draw_glyph(cv, ch, (origin[0] + 4, origin[1] + 5),
                       right, up, size, width, shadow)
        draw_glyph(cv, ch, origin, right, up, size, width, colour)


def flat_text(cv, text, cx, cy, size, colour):
    advance = size * 0.78
    total = advance * (len(text) - 1) + size * 0.62
    x = cx - total / 2
    for ch in text:
        if ch != " ":
            draw_glyph(cv, ch, (x, cy + size / 2), (1, 0), (0, -1),
                       size, size * 0.18, colour)
        x += advance


# ---------------------------------------------------------------- scene
def draw_patch(cv):
    p = PALETTE
    cx = cy = SIZE / 2

    cv.fill(p["paper"])
    # field-guide frame
    for x0, y0, x1, y1 in ((26, 26, 998, 34), (26, 990, 998, 998),
                           (26, 26, 34, 998), (990, 26, 998, 998)):
        cv.rect(x0, y0, x1, y1, p["ink"])

    # patch body + drop shadow
    cv.circle(cx + 12, cy + 15, 468, p["shadow"])
    cv.circle(cx, cy, 468, p["ink"])
    cv.circle(cx, cy, 440, p["vermilion"])
    cv.circle(cx, cy, 342, p["sky"])

    # halftone dots in the sky, screen-print flavour
    for row, yy in enumerate(range(215, 820, 46)):
        for xx in range(215 + (23 if row % 2 else 0), 820, 46):
            if math.hypot(xx - cx, yy - cy) < 322:
                cv.circle(xx, yy, 3.2, p["deep_teal"])

    # striped amber moon disc behind the operator
    cv.circle(cx, 446, 232, p["amber"])
    for yy, hh in ((556, 11), (596, 15), (642, 20)):
        dy = yy + hh / 2 - 446
        dx = math.sqrt(max(0.0, 232 ** 2 - dy ** 2))
        cv.rect(cx - dx, yy, cx + dx, yy + hh, p["sky"])

    # stars
    cv.sparkle(272, 302, 34, p["cream"])
    cv.sparkle(758, 288, 27, p["amber"])
    cv.sparkle(288, 618, 24, p["amber"])
    cv.sparkle(742, 626, 30, p["cream"])
    for xx, yy, rr in ((352, 238, 6), (672, 226, 7), (238, 462, 6),
                       (788, 468, 6), (398, 742, 5), (640, 756, 5)):
        cv.circle(xx, yy, rr, p["cream"])

    # orbit ring, back half (front half redrawn over the bust)
    orbit = []
    for i in range(97):
        t = 2 * math.pi * i / 96
        ex, ey = 392 * math.cos(t), 128 * math.sin(t)
        rot = math.radians(-16)
        orbit.append((cx + ex * math.cos(rot) - ey * math.sin(rot),
                      528 + ex * math.sin(rot) + ey * math.cos(rot)))
    cv.polyline(orbit, 15, p["teal"])

    # ---- operator bust
    # shoulders / suit
    cv.polygon([(298, 862), (726, 862), (652, 652), (372, 652)], p["deep_teal"])
    cv.polygon([(428, 652), (596, 652), (512, 752)], p["vermilion"])
    cv.polygon([(464, 652), (560, 652), (512, 718)], p["cream"])
    # shoulder rank chevrons
    for sx in (-1, 1):
        for j in range(2):
            yy = 692 + j * 26
            cv.polyline([(cx + sx * 118, yy + 14), (cx + sx * 92, yy),
                         (cx + sx * 66, yy + 14)], 11, p["amber"])
    # neck
    cv.rect(472, 604, 552, 668, p["ink"])
    for xx in (484, 506, 528):
        cv.rect(xx, 618, xx + 10, 658, p["teal"])

    # helmet: teal misregistration offset, then cream shell
    cv.ellipse(cx + 11, 478, 188, 178, p["teal"])
    cv.ellipse(cx, 468, 188, 178, p["cream"])
    # forehead plate with a cream crescent
    cv.rounded_rect(456, 312, 568, 358, 23, p["vermilion"])
    cv.circle(512, 335, 16, p["cream"])
    cv.circle(520, 329, 13, p["vermilion"])

    # ear caps
    for ex in (cx - 186, cx + 186):
        cv.circle(ex, 512, 44, p["vermilion"])
        cv.circle(ex, 512, 24, p["ink"])
        cv.circle(ex, 512, 9, p["cream"])

    # antenna with a vermilion ball tip against the moon disc
    cv.capsule(cx + 88, 320, cx + 126, 268, 13, p["cream"])
    cv.circle(cx + 132, 260, 17, p["vermilion"])
    cv.circle(cx + 126, 254, 5, p["cream"])

    # visor
    cv.rounded_rect(384, 388, 640, 592, 74, p["teal"])
    cv.rounded_rect(396, 400, 628, 580, 64, p["ink"])
    # eyes: two amber pills with highlights
    for ex in (466, 558):
        cv.rounded_rect(ex - 27, 452, ex + 27, 508, 27, p["amber"])
        cv.circle(ex - 9, 470, 7, p["cream"])
    # voice waveform mouth
    for i, hh in enumerate((16, 30, 44, 30, 16)):
        xx = 512 + (i - 2) * 30
        cv.capsule(xx, 548 - hh / 2, xx, 548 + hh / 2, 13, p["teal"])
    # cheek vents
    for sx in (-1, 1):
        for j in range(3):
            yy = 528 + j * 18
            cv.capsule(cx + sx * 92, yy, cx + sx * 112, yy, 8, p["vermilion"])

    # chest plate: crescent badge + shift clock
    cv.rounded_rect(424, 736, 600, 824, 22, p["ink"])
    cv.circle(456, 780, 24, p["amber"])
    cv.circle(467, 771, 20, p["ink"])
    flat_text(cv, PLATE_TEXT, 556, 780, 37, p["cream"])

    # orbit front arc over the bust + satellite
    front = [pt for pt in orbit if pt[1] > 560]
    if len(front) > 1:
        cv.polyline(front, 15, p["teal"])
    sx, sy = orbit[10]
    cv.circle(sx, sy, 21, p["cream"])
    cv.circle(sx, sy, 10, p["vermilion"])

    # ---- ring redrawn clean over scene edges, then lettering
    cv.annulus(cx, cy, 468, 440, p["ink"])
    cv.annulus(cx, cy, 440, 342, p["vermilion"])
    arc_text(cv, TOP_TEXT, cx, cy, 391, 66, 86, True, p["cream"], p["ink"])
    arc_text(cv, BOTTOM_TEXT, cx, cy, 391, 66, 78, False, p["cream"], p["ink"])
    for sx in (cx - 391, cx + 391):
        cv.polygon([(sx, cy - 26), (sx + 20, cy), (sx, cy + 26), (sx - 20, cy)],
                   p["cream"])
        cv.circle(sx, cy, 7, p["ink"])

    # stitched edge: dashed cream circle on the ink band
    for i in range(72):
        if i % 2:
            continue
        a0 = 2 * math.pi * i / 72
        a1 = 2 * math.pi * (i + 0.72) / 72
        pts = [(cx + 456 * math.cos(a0 + (a1 - a0) * k / 4),
                cy + 456 * math.sin(a0 + (a1 - a0) * k / 4)) for k in range(5)]
        cv.polyline(pts, 6, p["cream"])


# ---------------------------------------------------------------- output
def write_png(path, pixels):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += pixels[y * stride : (y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def render(path):
    cv = Canvas()
    draw_patch(cv)
    return write_png(path, cv.downsample())


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    out = argv[0] if argv else "/output/entry.png"
    render(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
