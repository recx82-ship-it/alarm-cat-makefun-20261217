"""Draw the entry picture: a frantic alarm clock failing to wake a cat.

Pure standard library. Shapes are rasterised on a 2x supersampled
canvas (scanline ellipse/polygon fills, stamped thick lines) and box
downscaled to 1024x1024, which gives clean anti-aliased edges without
any imaging dependency. No text anywhere in the picture.
"""

import math
import os
import struct
import zlib

SS = 2            # supersampling factor
W = H = 1024
OUT = (62, 38, 48)  # warm dark outline used for the main silhouettes


class Canvas:
    def __init__(self):
        self.w = W * SS
        self.h = H * SS
        self.px = bytearray(self.w * self.h * 3)

    def _blend_row(self, y, x0, x1, color, alpha):
        x0 = max(0, x0)
        x1 = min(self.w, x1)
        if x1 <= x0 or y < 0 or y >= self.h:
            return
        base = (y * self.w + x0) * 3
        n = x1 - x0
        if alpha >= 255:
            self.px[base:base + n * 3] = bytes(color) * n
        else:
            inv = 255 - alpha
            r, g, b = color
            px = self.px
            for i in range(base, base + n * 3, 3):
                px[i] = (r * alpha + px[i] * inv) // 255
                px[i + 1] = (g * alpha + px[i + 1] * inv) // 255
                px[i + 2] = (b * alpha + px[i + 2] * inv) // 255

    def gradient(self, top, bottom):
        for y in range(self.h):
            t = y / self.h
            color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
            self._blend_row(y, 0, self.w, color, 255)

    def rect(self, x, y, w, h, color, alpha=255):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self._blend_row(yy, int(x * SS), int((x + w) * SS), color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        cy2, ry2 = cy * SS, ry * SS
        for yy in range(int(cy2 - ry2), int(cy2 + ry2) + 1):
            t = (yy - cy2) / ry2
            if abs(t) > 1:
                continue
            dx = rx * SS * math.sqrt(1 - t * t)
            self._blend_row(yy, int(cx * SS - dx), int(cx * SS + dx), color, alpha)

    def circle(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def polygon(self, points, color, alpha=255):
        pts = [(x * SS, y * SS) for x, y in points]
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
                self._blend_row(yy, int(nodes[i]), int(nodes[i + 1]), color, alpha)

    def line(self, x1, y1, x2, y2, width, color, alpha=255):
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(dist * SS))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                        width / 2, color, alpha)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, width, color, alpha=255):
        steps = max(8, int(abs(end_deg - start_deg) * SS))
        for i in range(steps + 1):
            a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
            self.circle(cx + rx * math.cos(a), cy + ry * math.sin(a),
                        width / 2, color, alpha)

    def rrect(self, x, y, w, h, r, color, alpha=255):
        self.rect(x + r, y, w - 2 * r, h, color, alpha)
        self.rect(x, y + r, w, h - 2 * r, color, alpha)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, color, alpha)

    def downscale_png(self):
        raw = bytearray()
        px, w = self.px, self.w
        for y in range(H):
            raw.append(0)
            r0 = (2 * y) * w * 3
            r1 = r0 + w * 3
            for x in range(W):
                i = r0 + x * 6
                j = r1 + x * 6
                raw.append((px[i] + px[i + 3] + px[j] + px[j + 3]) >> 2)
                raw.append((px[i + 1] + px[i + 4] + px[j + 1] + px[j + 4]) >> 2)
                raw.append((px[i + 2] + px[i + 5] + px[j + 2] + px[j + 5]) >> 2)

        def chunk(kind, data):
            body = kind + data
            return (struct.pack(">I", len(data)) + body +
                    struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

        ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
                chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
                chunk(b"IEND", b""))


def draw(c):
    # Dawn room: deep teal wall, warm floor, sunny window.
    c.gradient((43, 78, 116), (96, 140, 164))
    c.rect(0, 770, 1024, 254, (146, 96, 64))
    c.rect(0, 770, 1024, 14, (112, 70, 46))
    for x in range(60, 1024, 150):
        c.line(x, 790, x - 40, 1024, 5, (128, 82, 54))
    c.rrect(712, 52, 252, 300, 90, (250, 226, 170))
    c.rrect(732, 72, 212, 260, 76, (168, 216, 238))
    c.circle(858, 168, 56, (255, 205, 66))
    c.circle(858, 168, 44, (255, 224, 110))
    for a in range(0, 360, 45):
        x1 = 858 + 66 * math.cos(math.radians(a))
        y1 = 168 + 66 * math.sin(math.radians(a))
        x2 = 858 + 88 * math.cos(math.radians(a))
        y2 = 168 + 88 * math.sin(math.radians(a))
        c.line(x1, y1, x2, y2, 9, (255, 205, 66))
    c.line(838, 72, 838, 332, 10, (250, 226, 170))
    c.line(732, 202, 944, 202, 10, (250, 226, 170))
    # Rug and the cat's enormous cushion.
    c.ellipse(560, 884, 452, 118, (92, 64, 128))
    c.ellipse(560, 884, 392, 92, (112, 80, 150))
    c.ellipse(676, 812, 356, 142, OUT)
    c.ellipse(676, 804, 348, 136, (196, 74, 104))
    c.ellipse(676, 790, 300, 108, (222, 104, 132))

    orange = (246, 141, 44)
    dark_orange = (214, 104, 28)
    cream = (255, 236, 204)

    # The cat: a huge curled orange loaf, dead to the world.
    c.ellipse(716, 692, 292, 196, OUT)
    c.ellipse(716, 686, 284, 188, orange)
    c.ellipse(742, 748, 196, 116, cream)
    for cx, cy, rx, ry in ((640, 596, 120, 70), (760, 566, 130, 76),
                           (872, 620, 96, 84)):
        c.arc(cx, cy, rx, ry, 205, 320, 17, dark_orange)
    # Tail wrapped around the front, striped, outlined against the belly.
    c.arc(700, 742, 272, 138, 18, 168, 60, OUT)
    c.arc(700, 742, 272, 138, 18, 168, 48, orange)
    for a in (38, 66, 94, 122, 148):
        x = 700 + 272 * math.cos(math.radians(a))
        y = 742 + 138 * math.sin(math.radians(a))
        c.line(x - 8, y - 24, x + 8, y + 24, 15, dark_orange)
    # Head resting on the cushion, ears flopped.
    c.polygon([(492, 512), (512, 378), (612, 470)], OUT)
    c.polygon([(502, 500), (520, 402), (598, 468)], orange)
    c.polygon([(522, 472), (532, 424), (578, 462)], (250, 168, 168))
    c.polygon([(700, 462), (786, 372), (800, 516)], OUT)
    c.polygon([(706, 462), (774, 398), (788, 500)], orange)
    c.polygon([(726, 456), (762, 420), (772, 482)], (250, 168, 168))
    c.circle(646, 596, 164, OUT)
    c.circle(646, 590, 156, orange)
    c.ellipse(646, 668, 104, 72, cream)
    for x in (576, 646, 716):
        c.line(x, 452, x, 492, 14, dark_orange)
    # Earmuffs: the final insult. Band over the head, big teal pads.
    c.arc(646, 586, 168, 168, 180, 360, 26, (32, 128, 140))
    c.ellipse(482, 600, 48, 80, OUT)
    c.ellipse(482, 600, 42, 74, (38, 150, 162))
    c.ellipse(482, 600, 24, 50, (96, 196, 204))
    c.ellipse(810, 600, 48, 80, OUT)
    c.ellipse(810, 600, 42, 74, (38, 150, 162))
    c.ellipse(810, 600, 24, 50, (96, 196, 204))
    # Blissful sleeping face.
    c.arc(566, 592, 40, 26, 15, 165, 11, OUT)
    c.arc(726, 592, 40, 26, 15, 165, 11, OUT)
    c.polygon([(628, 636), (664, 636), (646, 658)], (232, 96, 120))
    c.arc(624, 656, 24, 18, 10, 150, 8, OUT)
    c.arc(668, 656, 24, 18, 30, 170, 8, OUT)
    c.ellipse(536, 652, 34, 18, (250, 150, 130), alpha=150)
    c.ellipse(756, 652, 34, 18, (250, 150, 130), alpha=150)
    for x1, y1, x2, y2 in ((540, 640, 452, 624), (540, 662, 458, 672),
                           (752, 640, 840, 624), (752, 662, 834, 672)):
        c.line(x1, y1, x2, y2, 6, (255, 244, 224))
    # One paw draped over the cushion edge.
    c.ellipse(520, 806, 76, 42, OUT)
    c.ellipse(520, 800, 70, 37, orange)
    for x in (486, 520, 554):
        c.line(x, 776, x, 800, 7, dark_orange)
    # Sleep bubbles drifting up, growing.
    for cx, cy, r in ((688, 408, 16), (716, 324, 23), (756, 228, 32)):
        c.arc(cx, cy, r, r, 0, 360, 7, (230, 246, 255), alpha=210)
        c.circle(cx - r // 3, cy - r // 3, max(4, r // 5),
                 (255, 255, 255), alpha=220)

    # The alarm clock: leaning in, shouting through a megaphone.
    red = (216, 52, 62)
    gold = (244, 178, 52)
    # Running legs and shoes.
    c.line(196, 692, 140, 792, 30, OUT)
    c.line(292, 692, 356, 772, 30, OUT)
    c.ellipse(122, 806, 56, 26, OUT)
    c.ellipse(122, 800, 52, 22, (52, 52, 74))
    c.ellipse(374, 784, 56, 26, OUT)
    c.ellipse(374, 778, 52, 22, (52, 52, 74))
    # Bells, hammer and a popped spring.
    c.line(150, 438, 196, 486, 18, OUT)
    c.line(330, 438, 288, 486, 18, OUT)
    c.circle(128, 408, 62, OUT)
    c.circle(128, 404, 56, gold)
    c.circle(354, 408, 62, OUT)
    c.circle(354, 404, 56, gold)
    c.ellipse(106, 384, 22, 14, (255, 224, 130))
    c.ellipse(332, 384, 22, 14, (255, 224, 130))
    c.line(241, 470, 241, 402, 14, OUT)
    c.circle(241, 392, 20, OUT)
    c.circle(241, 392, 15, red)
    spring = [(241, 372), (214, 348), (268, 330), (218, 308), (262, 288)]
    for i in range(len(spring) - 1):
        c.line(*spring[i], *spring[i + 1], 9, (120, 130, 148))
    # Motion arcs: the bells are ringing themselves apart.
    c.arc(128, 404, 86, 86, 150, 235, 10, (255, 226, 130))
    c.arc(128, 404, 112, 112, 155, 230, 8, (255, 226, 130), alpha=170)
    c.arc(354, 404, 86, 86, -55, 30, 10, (255, 226, 130))
    c.arc(354, 404, 112, 112, -50, 25, 8, (255, 226, 130), alpha=170)
    # Body and face.
    c.circle(241, 566, 158, OUT)
    c.circle(241, 566, 150, red)
    c.circle(241, 566, 122, (255, 246, 226))
    for a in range(0, 360, 30):
        x1 = 241 + 104 * math.cos(math.radians(a))
        y1 = 566 + 104 * math.sin(math.radians(a))
        x2 = 241 + 116 * math.cos(math.radians(a))
        y2 = 566 + 116 * math.sin(math.radians(a))
        c.line(x1, y1, x2, y2, 8, OUT)
    # Hands at seven, straining.
    c.line(241, 566, 241, 486, 13, OUT)
    c.line(241, 566, 196, 622, 16, OUT)
    c.circle(241, 566, 15, red)
    # Bulging eyes fixed on the cat, shouting mouth.
    c.circle(188, 516, 34, OUT)
    c.circle(188, 516, 29, (255, 255, 255))
    c.circle(294, 516, 34, OUT)
    c.circle(294, 516, 29, (255, 255, 255))
    c.circle(202, 522, 12, OUT)
    c.circle(308, 522, 12, OUT)
    c.circle(206, 517, 4, (255, 255, 255))
    c.circle(312, 517, 4, (255, 255, 255))
    c.line(156, 472, 214, 486, 11, OUT)
    c.line(326, 472, 268, 486, 11, OUT)
    c.ellipse(241, 648, 40, 34, OUT)
    c.ellipse(241, 654, 30, 24, (122, 32, 44))
    c.ellipse(241, 670, 22, 13, (244, 120, 140))
    # Sweat flying off.
    for cx, cy in ((96, 520), (66, 612), (392, 500)):
        c.polygon([(cx, cy - 30), (cx - 17, cy + 12), (cx + 17, cy + 12)],
                  (120, 205, 245))
        c.circle(cx, cy + 12, 17, (120, 205, 245))
    # Arm thrusting a megaphone at the earmuffed cat.
    c.line(372, 620, 438, 592, 30, OUT)
    c.polygon([(430, 566), (430, 622), (540, 668), (540, 520)], OUT)
    c.polygon([(438, 574), (438, 614), (532, 656), (532, 532)], (250, 196, 60))
    c.ellipse(540, 594, 26, 76, OUT)
    c.ellipse(540, 594, 19, 68, (255, 226, 130))
    c.ellipse(540, 594, 10, 44, (196, 120, 40))
    c.circle(430, 594, 24, OUT)
    c.circle(430, 594, 19, red)
    # Sound waves slamming into the earmuff and dying there.
    for r in (44, 74, 104):
        c.arc(548, 594, r, r + 26, -52, 52, 11, (255, 232, 150))
    # The other arm waves a tiny flag of surrender... no, a feather.
    c.line(116, 624, 62, 700, 28, OUT)
    c.circle(58, 708, 22, OUT)
    c.circle(58, 708, 17, red)
    # A bell that already gave up, cracked on the floor.
    c.ellipse(150, 918, 64, 34, OUT)
    c.ellipse(150, 912, 58, 29, gold)
    c.line(126, 892, 150, 912, 7, OUT)
    c.line(150, 912, 138, 932, 7, OUT)
    c.line(150, 912, 176, 926, 7, OUT)


def main():
    canvas = Canvas()
    draw(canvas)
    png = canvas.downscale_png()
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
    except OSError:
        path = "entry.png"
    with open(path, "wb") as fh:
        fh.write(png)


if __name__ == "__main__":
    main()
