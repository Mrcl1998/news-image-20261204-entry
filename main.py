"""The World Today - 4 December 2026.

A broadsheet front page summing up Friday 4 December 2026's world news,
drawn from fixed constants with a pure-stdlib PNG encoder, rasterizer and
embedded 5x7 bitmap font. No network, no clock, no randomness: two runs
produce byte-identical output.
"""

import binascii
import math
import os
import struct
import zlib

W = 1024
H = 1024

PAPER = (247, 243, 234)
INK = (20, 20, 20)
RED = (179, 32, 44)
BLUE = (31, 90, 140)
LIGHT_BLUE = (120, 170, 210)
ORANGE = (217, 79, 43)
SUN = (232, 120, 40)
GOLD = (240, 180, 60)
GREY = (110, 105, 95)
WHITE = (255, 255, 255)


# ---------------------------------------------------------------- PNG encoder

def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)
    return out


def encode_png(rgb, width, height):
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    idat = zlib.compress(bytes(raw), 9)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", idat) + _chunk(b"IEND", b""))


# ------------------------------------------------------------------- canvas

class Canvas:
    def __init__(self, width, height, bg):
        self.w = width
        self.h = height
        self.px = bytearray(bg * (width * height))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]

    def rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i] = color[0]
                self.px[i + 1] = color[1]
                self.px[i + 2] = color[2]

    def hline(self, x, y, length, color, thick=1):
        self.rect(x, y, length, thick, color)

    def vline(self, x, y, length, color, thick=1):
        self.rect(x, y, thick, length, color)

    def line(self, x0, y0, x1, y1, color, thick=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.rect(x0 - thick // 2, y0 - thick // 2, thick, thick, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(r * r - dy * dy))
            self.hline(cx - dx, cy + dy, 2 * dx + 1, color)

    def ring(self, cx, cy, r, color, thick=3):
        steps = max(24, r * 4)
        for i in range(steps):
            a = 2.0 * math.pi * i / steps
            x = int(cx + r * math.cos(a))
            y = int(cy + r * math.sin(a))
            self.rect(x - thick // 2, y - thick // 2, thick, thick, color)

    def triangle(self, x0, y0, x1, y1, x2, y2, color):
        ys = sorted(((x0, y0), (x1, y1), (x2, y2)), key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = ys
        for y in range(ay, cy + 1):
            if y < by:
                t = 0.0 if by == ay else (y - ay) / (by - ay)
                xa = ax + (bx - ax) * t
            else:
                t = 0.0 if cy == by else (y - by) / (cy - by)
                xa = bx + (cx - bx) * t
            t2 = 0.0 if cy == ay else (y - ay) / (cy - ay)
            xb = ax + (cx - ax) * t2
            lo, hi = (xa, xb) if xa < xb else (xb, xa)
            self.hline(int(lo), y, int(hi) - int(lo) + 1, color)

    def wave(self, x0, x1, y, amp, wavelength, color, thick=3):
        prev = None
        for x in range(x0, x1 + 1, 2):
            yy = int(y + amp * math.sin(2.0 * math.pi * (x - x0) / wavelength))
            if prev is not None:
                self.line(prev[0], prev[1], x, yy, color, thick)
            prev = (x, yy)


# ------------------------------------------------------------- bitmap font
# 5x7 glyphs, '#' = ink. All image text is uppercase, so only capitals,
# digits and punctuation are defined.

FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "-": (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    "'": ("..#..", "..#..", ".....", ".....", ".....", ".....", "....."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "&": (".##..", "#..#.", "#..#.", ".#...", "#.#.#", "#..#.", ".##.#"),
    "%": ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    "+": (".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."),
    "=": (".....", ".....", ".###.", ".....", ".###.", ".....", "....."),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "*": (".....", ".#.#.", ".###.", "#####", ".###.", ".#.#.", "....."),
    "#": (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
    '"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
}


def text_width(text, scale):
    return len(text) * 6 * scale


def draw_text(cv, x, y, text, scale, color):
    cx = x
    for ch in text:
        glyph = FONT.get(ch)
        if glyph is None:
            raise ValueError("no glyph for %r" % ch)
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "#":
                    cv.rect(cx + col_i * scale, y + row_i * scale,
                            scale, scale, color)
        cx += 6 * scale
    return cx


def center_text(cv, cx, y, text, scale, color):
    draw_text(cv, cx - text_width(text, scale) // 2, y, text, scale, color)


def wrap_text(text, width, scale):
    """Greedy word wrap; returns lines that fit within width px."""
    words = text.split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------------- layout
# 1024x1024 broadsheet front page. All coordinates are fixed constants.

MARGIN = 28
RIGHT = W - MARGIN
CONTENT_W = RIGHT - MARGIN  # 968


def draw_masthead(cv):
    draw_text(cv, 62, 22, "THE WORLD TODAY", 10, INK)
    cv.hline(MARGIN, 100, CONTENT_W, INK, 3)
    center_text(cv, W // 2, 110, "FRIDAY, 4 DECEMBER 2026", 4, RED)
    cv.hline(MARGIN, 146, CONTENT_W, RED, 3)


def draw_lead(cv):
    # Left text column x 28..640; right illustration x 660..996.
    draw_text(cv, MARGIN, 162, "CLIMATE - GENEVA", 3, RED)
    draw_text(cv, MARGIN, 192, "STRONGEST EL NINO", 5, INK)
    draw_text(cv, MARGIN, 232, "ON RECORD", 5, INK)
    deck = ("THE WORLD METEOROLOGICAL ORGANIZATION SAYS THE CURRENT EL NINO "
            "IS THE STRONGEST SINCE MODERN RECORDS BEGAN IN 1950. IT WILL "
            "PEAK IN DECEMBER-JANUARY, WITH PACIFIC SEAS +3.7C ABOVE NORMAL "
            "IN DECEMBER AND +3.8C IN JANUARY. THERE IS A NEAR-100% CHANCE "
            "IT LASTS THROUGH MARCH 2027.")
    y = 282
    for line in wrap_text(deck, 612, 2):
        draw_text(cv, MARGIN, y, line, 2, INK)
        y += 17
    draw_text(cv, MARGIN, 400, '"A PLANETARY PRESSURE COOKER"', 2, RED)
    draw_text(cv, MARGIN, 422, "- UN CHIEF GUTERRES", 2, INK)
    draw_text(cv, MARGIN, 444, "2026 AMONG HOTTEST YEARS - 2027 MAY BE HOTTER", 2, INK)
    draw_text(cv, MARGIN, 466, "GENEVA, 3 DECEMBER 2026 - WMO", 2, GREY)
    # Right illustration: blazing sun over ocean waves.
    cx, cy = 828, 255
    for i in range(12):
        a = 2.0 * math.pi * i / 12
        x1 = int(cx + 88 * math.cos(a))
        y1 = int(cy + 88 * math.sin(a))
        x2 = int(cx + 112 * math.cos(a))
        y2 = int(cy + 112 * math.sin(a))
        cv.line(x1, y1, x2, y2, GOLD, 6)
    cv.disc(cx, cy, 78, SUN)
    cv.disc(cx, cy, 62, ORANGE)
    cv.ring(cx, cy, 78, RED, 4)
    draw_text(cv, 792, 248, "+3.7C", 3, WHITE)
    cv.wave(672, 984, 392, 10, 90, BLUE, 4)
    cv.wave(672, 984, 414, 10, 90, LIGHT_BLUE, 4)
    cv.wave(672, 984, 436, 10, 90, BLUE, 4)
    draw_text(cv, 672, 452, "PACIFIC SEAS: +3.7C IN DEC.", 2, BLUE)


def draw_second(cv):
    cv.hline(MARGIN, 482, CONTENT_W, INK, 3)
    draw_text(cv, MARGIN, 496, "WAR IN UKRAINE - BRUSSELS", 3, RED)
    draw_text(cv, MARGIN, 524, "RUBIO WARNS NATO:", 4, INK)
    draw_text(cv, MARGIN, 556, "DON'T WIDEN UKRAINE WAR", 4, INK)
    deck = ("POLAND WANTS ALLIES TO SHOOT DOWN RUSSIAN MISSILES - BUT "
            "WASHINGTON FEARS ESCALATION. A RUSSIAN STRIKE ON KYIV HIT THE "
            "GERMAN EMBASSY; BERLIN CALLED IT 'DELIBERATE, BRAZEN, VILE'. "
            "AT LEAST 10 CIVILIANS WERE KILLED AND THE OPERA HOUSE WAS "
            "DAMAGED.")
    y = 592
    for line in wrap_text(deck, CONTENT_W, 2):
        draw_text(cv, MARGIN, y, line, 2, INK)
        y += 17
    return y


def draw_grid(cv, y_top):
    boxes = [
        ("TECH - WASHINGTON",
         "NVIDIA CHIEF GRILLED",
         "OVER CHINA CHIPS",
         "HUANG: CHIPS LIKELY SMUGGLED TO CHINA."),
        ("AFRICA - UNITED NATIONS",
         "UN SEEKS $2.8BN",
         "TO FIGHT HUNGER",
         "AID APPEAL FOR THE HORN OF AFRICA."),
        ("ASIA - KATHMANDU",
         "NEPAL FLOOD DEAD",
         "PUT AT 5,366",
         "THOUSANDS MISSING IN AUGUST FLOODS."),
        ("INDIA - NEW DELHI",
         "INDIA PASSES WOMEN'S",
         "RESERVATION BILLS",
         "132ND AMENDMENT CLEARS BOTH HOUSES."),
        ("EUROPE - OSLO",
         "NORWAY AXES NOBEL",
         "PEACE PRIZE CHAIR",
         "LABOUR REMOVES ITS COMMITTEE NOMINEE."),
        ("SPORT - GENEVA",
         "GUKESH DRAWS GAME 7",
         "AT WORLD CHESS",
         "CHAMPION HOLDS SINDAROV IN GENEVA."),
    ]
    col_w = (CONTENT_W - 16) // 2  # 476
    row_h = 90
    gap = 4
    for i, (kicker, h1, h2, deck) in enumerate(boxes):
        col = i % 2
        row = i // 2
        x = MARGIN + col * (col_w + 16)
        y = y_top + row * (row_h + gap)
        if col == 1:
            cv.vline(x - 8, y, row_h, GREY, 1)
        if row > 0:
            cv.hline(MARGIN, y - 2, CONTENT_W, GREY, 1)
        draw_text(cv, x, y + 4, kicker, 2, RED)
        draw_text(cv, x, y + 24, h1, 3, INK)
        draw_text(cv, x, y + 48, h2, 3, INK)
        draw_text(cv, x, y + 72, deck, 2, INK)


def draw_ticker(cv, y_top):
    cv.rect(MARGIN, y_top, CONTENT_W, 40, INK)
    draw_text(cv, MARGIN + 8, y_top + 5,
              "TRUMP SEEKS $1.5TN BUDGET - 5.5 QUAKE IN TURKEY - SANDERS: AI EMERGENCY",
              2, WHITE)
    draw_text(cv, MARGIN + 8, y_top + 22,
              "UAE QUITS SUDAN QUAD - ADB $350M FOR BANGLADESH SCHOOLS",
              2, WHITE)


def draw_footer(cv, y):
    center_text(cv, W // 2, y,
                "FRIDAY, 4 DECEMBER 2026 - THE WORLD TODAY", 2, INK)


def build_image():
    cv = Canvas(W, H, PAPER)
    draw_masthead(cv)
    draw_lead(cv)
    y = draw_second(cv)
    grid_top = y + 8
    draw_grid(cv, grid_top)
    ticker_top = grid_top + 3 * 90 + 2 * 4 + 6
    draw_ticker(cv, ticker_top)
    draw_footer(cv, ticker_top + 46)
    return encode_png(bytes(cv.px), W, H)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    data = build_image()
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
