#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted kitchen robot hoists its first sourdough.

Pure-stdlib procedural illustration. Shapes are rasterised on a 2x
supersampled canvas with scanline fills, box-downscaled for smooth edges,
and written as a PNG with a hand-rolled zlib/struct encoder.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2  # supersampling factor


def C(hexstr):
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---- palette: warm bakery kitchen -------------------------------------------
WALL_TOP = C("#f9e7c8")
WALL_BOT = C("#f0c491")
WOOD_D = C("#8a5632")
WOOD = C("#b07a45")
WOOD_L = C("#c98f55")
OUTLINE = C("#7c4a2d")
CREAM = C("#fdf3df")
ENAMEL = C("#f7ead2")
ENAMEL_SH = C("#e8d3ae")
TEAL = C("#2e6f6a")
TEAL_D = C("#1f4d4a")
SCREEN = C("#274b4f")
SCREEN_L = C("#35666b")
AMBER = C("#ffb340")
AMBER_L = C("#ffd98a")
CORAL = C("#e8734a")
PINK = C("#f2a18c")
APRON = C("#fffaf0")
APRON_SH = C("#eadfc8")
FLOUR = C("#ffffff")
FLOUR_SH = C("#f1e7d3")
CRUST = C("#c97b35")
CRUST_D = C("#a35a24")
CRUST_L = C("#e8a558")
CRUMB = C("#f6dcb2")
SACK = C("#d9b380")
SACK_D = C("#b98f57")
GOLD = C("#f4b942")


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def span(self, y, x0, x1, col):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(math.ceil(x0)))
        x1 = min(self.w - 1, int(math.floor(x1)))
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        self.px[i:i + n * 3] = bytes(col) * n

    def vgrad(self, top, bot, y0=0, y1=None):
        y1 = self.h if y1 is None else y1
        for y in range(y0, y1):
            t = (y - y0) / max(1, y1 - y0 - 1)
            self.span(y, 0, self.w - 1, mix(top, bot, t))

    def ellipse(self, cx, cy, rx, ry, col):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for y in range(int(cy - ry), int(cy + ry) + 1):
            dy = (y - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self.span(y, cx - dx, cx + dx, col)

    def circle(self, cx, cy, r, col):
        self.ellipse(cx, cy, r, r, col)

    def polygon(self, pts, col):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, xs[i], xs[i + 1], col)

    def rrect(self, x, y, w, h, r, col):
        self.polygon([(x + r, y), (x + w - r, y), (x + w, y + r),
                      (x + w, y + h - r), (x + w - r, y + h),
                      (x + r, y + h), (x, y + h - r), (x, y + r)], col)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                        (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, col)
        self.polygon([(x + r, y), (x + w - r, y), (x + w - r, y + h),
                      (x + r, y + h)], col)
        self.polygon([(x, y + r), (x + w, y + r), (x + w, y + h - r),
                      (x, y + h - r)], col)

    def capsule(self, p1, p2, width, col):
        (x1, y1), (x2, y2) = p1, p2
        dx, dy = x2 - x1, y2 - y1
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln * width / 2, dx / ln * width / 2
        self.polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                      (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col)
        self.circle(x1, y1, width / 2, col)
        self.circle(x2, y2, width / 2, col)

    def arc(self, cx, cy, rx, ry, a0, a1, width, col, steps=40):
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.capsule(prev, p, width, col)
            prev = p

    def blob(self, cx, cy, r, col, seed=0):
        """Irregular flour-dust splotch: overlapping circles."""
        for i in range(7):
            a = seed + i * 2.39996  # golden angle scatter
            d = r * 0.45 * ((i * 37 % 10) / 10)
            self.circle(cx + d * math.cos(a), cy + d * math.sin(a) * 0.7,
                        r * (0.45 + 0.1 * (i % 3)), col)

    def star(self, cx, cy, r, col):
        pts = []
        for i in range(8):
            a = math.pi / 4 * i - math.pi / 2
            rad = r if i % 2 == 0 else r * 0.28
            pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
        self.polygon(pts, col)

    def downscale(self):
        out = bytearray(W * H * 3)
        sw = self.w
        for y in range(H):
            for x in range(W):
                i = ((y * SS) * sw + x * SS) * 3
                j = (y * W + x) * 3
                for ch in range(3):
                    out[j + ch] = (self.px[i + ch] + self.px[i + 3 + ch] +
                                   self.px[i + sw * 3 + ch] +
                                   self.px[i + sw * 3 + 3 + ch] + 2) // 4
        return out


def loaf_points(cx, cy, rx, ry, tilt_deg):
    """Lopsided boule outline: flattened base, sagging right shoulder."""
    pts = []
    tilt = math.radians(tilt_deg)
    for i in range(72):
        a = 2 * math.pi * i / 72
        ca, sa = math.cos(a), math.sin(a)
        x = rx * ca
        y = ry * sa
        if sa > 0:  # underside flattens onto the board
            y *= 0.45
        if ca > 0.3 and sa < 0.2:  # right side droops, about to slide
            y += 34 * (ca - 0.3)
            x += 10 * ca
        if ca < -0.4 and sa < 0:  # left crown rises proud and high
            y -= 16 * (-ca - 0.4)
        xr = x * math.cos(tilt) - y * math.sin(tilt)
        yr = x * math.sin(tilt) + y * math.cos(tilt)
        pts.append((cx + xr, cy + yr))
    return pts


def draw():
    cv = Canvas(W * SS, H * SS)

    # ---- warm kitchen backdrop -------------------------------------------
    cv.vgrad(WALL_TOP, WALL_BOT, 0, 800 * SS)
    # arched window, upper left
    cv.rrect(56, 120, 210, 330, 90, WOOD_D)
    cv.rrect(72, 136, 178, 298, 78, C("#fdeecb"))
    cv.circle(140, 225, 42, C("#ffd98a"))
    cv.circle(140, 225, 58, C("#ffe9b8"))
    cv.circle(140, 225, 42, C("#ffd98a"))
    cv.polygon([(72, 330), (250, 300), (250, 434), (72, 434)], C("#f6cf96"))
    cv.capsule((161, 140), (161, 434), 10, WOOD_D)
    cv.capsule((74, 292), (248, 292), 10, WOOD_D)
    cv.rrect(44, 438, 234, 20, 8, WOOD)
    # little plant on the sill
    cv.polygon([(196, 438), (238, 438), (230, 402), (204, 402)], CORAL)
    for a, ln in ((-50, 44), (-20, 56), (15, 50), (45, 38)):
        ar = math.radians(a - 90)
        cv.capsule((217, 404), (217 + ln * math.cos(ar),
                                404 + ln * math.sin(ar)), 9, TEAL)
    # shelf with jars, upper right (kept small: kitchen stays uncluttered)
    cv.rrect(752, 300, 220, 18, 7, WOOD)
    for jx, jh, jc in ((782, 74, C("#e8a558")), (846, 92, C("#d96f4e")),
                       (912, 64, C("#7fae8e"))):
        cv.rrect(jx, 300 - jh, 46, jh, 12, jc)
        cv.rrect(jx + 4, 300 - jh - 12, 38, 14, 6, WOOD_D)
        cv.rrect(jx + 8, 300 - jh + 12, 12, jh - 30, 6, mix(jc, FLOUR, 0.45))
    # hanging lamp with a warm glow
    cv.capsule((862, 0), (862, 92), 7, OUTLINE)
    cv.polygon([(806, 150), (918, 150), (886, 92), (838, 92)], CORAL)
    cv.circle(862, 158, 24, AMBER_L)
    # bunting across the top
    cols = [CORAL, GOLD, TEAL, C("#d96f8e")]
    for i in range(9):
        x = 300 + i * 52
        y = 34 + 26 * math.sin(i / 8 * math.pi)
        cv.polygon([(x, y), (x + 40, y + 4), (x + 20, y + 44)], cols[i % 4])
    # wooden counter / floor
    cv.vgrad(WOOD_L, WOOD, 800 * SS, H * SS)
    cv.polygon([(0, 800), (1024, 800), (1024, 826), (0, 826)], WOOD_D)
    for fx in range(90, 1024, 150):
        cv.capsule((fx, 838), (fx - 26, 1024), 5, mix(WOOD, WOOD_D, 0.55))
    cv.ellipse(470, 936, 300, 44, mix(WOOD, WOOD_D, 0.45))  # soft shadow

    # ---- tipped flour sack, right -----------------------------------------
    cv.ellipse(822, 918, 168, 40, mix(WOOD, WOOD_D, 0.4))
    sack = [(726, 906), (712, 760), (748, 668), (822, 636), (902, 668),
            (934, 770), (926, 906)]
    cv.polygon([(x, y + 7) for x, y in sack], OUTLINE)
    cv.polygon(sack, SACK)
    cv.polygon([(748, 668), (822, 636), (902, 668), (886, 706),
                (822, 682), (762, 706)], SACK_D)  # folded cuff
    cv.ellipse(822, 664, 62, 24, FLOUR)            # flour heaped in the mouth
    cv.blob(822, 656, 30, FLOUR, seed=1.3)
    cv.circle(822, 798, 52, CREAM)                 # label
    cv.circle(822, 798, 52, CREAM)
    cv.arc(822, 798, 44, 44, 0, 360, 5, SACK_D)
    for s in (-1, 1):                              # wheat stalk on label
        for k in range(4):
            yy = 838 - k * 17
            cv.capsule((822, yy), (822 + s * 20, yy - 16), 7, GOLD)
    cv.capsule((822, 844), (822, 764), 7, GOLD)
    # spilled flour pile creeping toward the robot
    cv.ellipse(700, 916, 120, 30, FLOUR_SH)
    cv.ellipse(690, 908, 96, 28, FLOUR)
    cv.blob(650, 902, 34, FLOUR, seed=2.1)
    cv.blob(748, 896, 26, FLOUR, seed=4.0)
    cv.polygon([(636, 884), (700, 862), (716, 886), (656, 904)], WOOD_L)
    cv.capsule((700, 862), (748, 830), 13, WOOD)   # scoop handle

    # ---- robot body ---------------------------------------------------------
    # legs and shoes, peeking under the apron
    for lx in (398, 506):
        cv.capsule((lx, 846), (lx, 900), 40, TEAL_D)
        cv.ellipse(lx + 8, 912, 46, 20, CORAL)
        cv.ellipse(lx + 8, 904, 40, 15, mix(CORAL, FLOUR, 0.25))
    cv.blob(404, 906, 20, FLOUR, seed=0.7)         # flour on the shoes
    cv.blob(520, 910, 16, FLOUR, seed=3.2)
    # torso
    torso = [(352, 640), (572, 640), (606, 862), (318, 862)]
    cv.polygon([(x, y + 7) for x, y in torso], OUTLINE)
    cv.polygon(torso, TEAL)
    cv.polygon([(352, 640), (430, 640), (404, 862), (318, 862)],
               mix(TEAL, FLOUR, 0.16))
    # apron: straps, bib, skirt, pocket
    cv.capsule((392, 612), (420, 700), 22, APRON)
    cv.capsule((532, 612), (504, 700), 22, APRON)
    apron = [(398, 688), (526, 688), (566, 866), (358, 866)]
    cv.polygon([(x, y + 6) for x, y in apron], APRON_SH)
    cv.polygon(apron, APRON)
    cv.rrect(424, 776, 76, 58, 12, APRON_SH)
    cv.rrect(424, 776, 76, 16, 8, mix(APRON_SH, OUTLINE, 0.25))
    # flour all over the apron, incl. one proud handprint
    cv.blob(404, 730, 30, FLOUR_SH, seed=1.9)
    cv.blob(528, 742, 24, FLOUR_SH, seed=5.1)
    cv.blob(462, 850, 34, FLOUR_SH, seed=2.8)
    cv.ellipse(492, 716, 17, 20, FLOUR_SH)
    for fx, fy in ((474, 692), (488, 686), (502, 688), (514, 696)):
        cv.capsule((492, 706), (fx, fy), 9, FLOUR_SH)

    # ---- arms raised to the board ------------------------------------------
    for sx, ex, hx, hy in ((356, 206, 252, 318), (568, 718, 672, 276)):
        cv.capsule((sx, 664), (ex, 512), 52, OUTLINE)
        cv.capsule((sx, 664), (ex, 512), 42, ENAMEL)
        cv.capsule((ex, 512), (hx, hy + 26), 46, OUTLINE)
        cv.capsule((ex, 512), (hx, hy + 26), 37, ENAMEL)
        cv.circle(ex, 512, 29, CORAL)              # elbow joint
        cv.circle(ex, 512, 12, AMBER_L)
        cv.circle(sx, 664, 24, CORAL)              # shoulder joint
        cv.blob((ex + hx) // 2, (512 + hy) // 2, 17, FLOUR_SH, seed=ex)

    # ---- head ---------------------------------------------------------------
    cv.capsule((462, 612), (462, 648), 54, TEAL_D)         # neck
    cv.circle(262, 478, 34, OUTLINE)                        # ear knobs
    cv.circle(662, 478, 34, OUTLINE)
    cv.circle(262, 478, 27, CORAL)
    cv.circle(662, 478, 27, CORAL)
    cv.circle(262, 478, 11, AMBER_L)
    cv.circle(662, 478, 11, AMBER_L)
    cv.ellipse(462, 486, 206, 178, OUTLINE)
    cv.ellipse(462, 478, 206, 178, ENAMEL)
    cv.ellipse(396, 392, 120, 74, mix(ENAMEL, FLOUR, 0.55))  # dome sheen
    # (no antenna: the hoisted board would hide it anyway)
    # face screen
    cv.ellipse(462, 496, 158, 128, TEAL_D)
    cv.ellipse(462, 490, 158, 128, SCREEN)
    cv.ellipse(398, 424, 84, 46, SCREEN_L)
    # the proud squinting glowing eye (left) + squeezed-shut happy eye
    cv.ellipse(398, 486, 40, 46, AMBER_L)
    cv.ellipse(398, 492, 31, 38, AMBER)
    cv.ellipse(398, 500, 15, 20, C("#5a3418"))
    cv.circle(388, 478, 8, FLOUR)
    cv.polygon([(352, 436), (446, 430), (446, 478), (352, 492)],
               SCREEN)  # heavy proud eyelid
    cv.arc(399, 484, 44, 40, 205, 338, 9, AMBER_L)  # lid line
    cv.arc(538, 492, 34, 26, 195, 345, 13, AMBER_L)  # happy shut eye
    # raised hopeful brows
    cv.arc(398, 452, 46, 34, 215, 320, 10, AMBER_L)
    cv.arc(538, 458, 38, 28, 220, 325, 10, AMBER_L)
    # cheeks, nose dot, open delighted mouth
    cv.ellipse(352, 548, 30, 17, PINK)
    cv.ellipse(576, 548, 30, 17, PINK)
    cv.circle(468, 528, 7, AMBER_L)
    cv.polygon([(430, 552), (506, 552), (492, 596), (444, 596)], C("#7c3b2e"))
    cv.ellipse(468, 588, 24, 12, C("#e88a7a"))
    cv.polygon([(430, 552), (506, 552), (502, 566), (434, 566)], FLOUR)
    # flour dusted across face and dome: it lost the fight, happily
    cv.blob(330, 402, 27, FLOUR, seed=1.1)
    cv.blob(596, 416, 22, FLOUR, seed=2.6)
    cv.blob(462, 330, 24, FLOUR, seed=4.4)
    cv.blob(318, 540, 17, FLOUR, seed=0.9)
    cv.blob(610, 552, 16, FLOUR, seed=3.7)
    cv.blob(560, 596, 13, FLOUR, seed=5.5)

    # ---- board + lopsided loaf, hoisted high --------------------------------
    tilt = -7  # degrees; right end higher, loaf sliding left-downhill
    bx, by = 462, 252
    board = []
    for dx, dy in ((-268, -16), (268, -16), (268, 16), (-268, 16)):
        a = math.radians(tilt)
        board.append((bx + dx * math.cos(a) - dy * math.sin(a),
                      by + dx * math.sin(a) + dy * math.cos(a)))
    cv.polygon([(x, y + 14) for x, y in board], WOOD_D)   # board edge
    cv.polygon(board, WOOD_L)
    cv.capsule((board[0][0] + 18, board[0][1] + 4),
               (board[1][0] - 18, board[1][1] + 4), 5,
               mix(WOOD_L, WOOD_D, 0.4))
    # hands gripping the board underside
    for hx, hy in ((252, 292), (672, 252)):
        cv.circle(hx, hy, 30, OUTLINE)
        cv.circle(hx, hy, 24, ENAMEL)
        for f in range(3):
            cv.capsule((hx - 14 + f * 14, hy - 16),
                       (hx - 14 + f * 14, hy - 34), 11, ENAMEL)
    # the loaf itself: a round boule leaning and sagging toward the low end
    loaf = loaf_points(452, 188, 204, 132, tilt)
    cv.polygon([(x, y + 8) for x, y in loaf], CRUST_D)
    cv.polygon(loaf, CRUST)
    inner = loaf_points(446, 176, 184, 116, tilt)
    cv.polygon(inner, CRUST_L)
    crown = loaf_points(430, 158, 146, 90, tilt)
    cv.polygon(crown, mix(CRUST_L, CRUMB, 0.35))
    # droopy lobe spilling over the low edge of the board
    cv.ellipse(278, 250, 34, 46, CRUST_D)
    cv.ellipse(278, 244, 29, 41, CRUST)
    cv.ellipse(273, 234, 17, 27, CRUST_L)
    # scoring slashes: pale diagonal cuts fanning across the crown
    for sx, sy in ((352, 152), (436, 124), (522, 120), (598, 142)):
        cv.arc(sx, sy + 30, 40, 34, 215, 325, 15, CRUMB)
        cv.arc(sx, sy + 36, 40, 34, 220, 320, 5, CRUST_D)
    # flour dusting on the crust, soft and patchy
    cv.blob(386, 104, 22, FLOUR_SH, seed=1.6)
    cv.blob(512, 96, 18, FLOUR_SH, seed=3.9)
    cv.blob(612, 150, 15, FLOUR_SH, seed=0.2)
    cv.blob(292, 172, 14, FLOUR_SH, seed=2.2)
    # sliding motion arcs + proud sparkles
    cv.arc(452, 196, 262, 150, 150, 205, 8, mix(WALL_BOT, OUTLINE, 0.45))
    cv.arc(452, 196, 292, 172, 158, 200, 8, mix(WALL_BOT, OUTLINE, 0.35))
    for sx, sy, sr in ((176, 120, 26), (742, 96, 30), (806, 196, 20),
                        (128, 252, 18), (700, 330, 16)):
        cv.star(sx, sy, sr, GOLD)
        cv.star(sx, sy, sr // 2, AMBER_L)
    # drifting flour motes in the warm air
    motes = [(150, 560), (210, 640), (720, 470), (780, 560), (300, 350),
             (640, 392), (120, 720), (860, 420), (560, 300), (360, 268)]
    for i, (mx, my) in enumerate(motes):
        cv.blob(mx, my, 9 + (i % 3) * 4, FLOUR, seed=i * 1.7)
    # a small heart of pure pride
    hx, hy = 742, 392
    cv.circle(hx - 15, hy, 17, CORAL)
    cv.circle(hx + 15, hy, 17, CORAL)
    cv.polygon([(hx - 30, hy + 6), (hx + 30, hy + 6), (hx, hy + 44)], CORAL)

    return cv.downscale()


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    rgb = draw()
    out_dir = "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "entry.png")
        size = write_png(path, rgb)
    except OSError:
        out_dir = os.path.join(os.getcwd(), "output")
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "entry.png")
        size = write_png(path, rgb)
    # read the PNG back and verify signature, dimensions and size cap
    with open(path, "rb") as f:
        head = f.read(24)
    assert head[:8] == b"\x89PNG\r\n\x1a\n", "bad PNG signature"
    got_w, got_h = struct.unpack(">II", head[16:24])
    assert (got_w, got_h) == (W, H), f"bad dimensions {got_w}x{got_h}"
    assert size <= 1024 * 1024, f"entry.png too large: {size} bytes"
    print(f"wrote {path} {W}x{H} {size} bytes (verified read-back)")


if __name__ == "__main__":
    main()
