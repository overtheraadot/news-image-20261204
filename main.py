"""news-image-20261204 -- account A (overtheraa).

"The Global Broadsheet": a one-image front page summing up Friday
4 December 2026 -- 47 dated stories across 11 regions, one lead
headline, a world map with hot spots, and 16 small drawn vignettes.

Every story shows headline + event date + location + a named person
(or the named actor where the story names an institution). All 47
stories come from the verified Plan A list; nothing is invented.

Pure Python standard library only. No network, no Pillow, no external
fonts: this file carries its own 5x7 bitmap font and its own PNG
encoder (zlib + struct + binascii). Fully deterministic -- running it
twice writes byte-identical output.

Output: $MAKEFUN_OUTPUT_DIR/entry.png, else /output/entry.png,
else ./out/entry.png. Canvas is 1024x1024, well under 1 MiB.
"""

import binascii
import math
import os
import struct
import zlib

W, H = 1024, 1024
PAPER = (250, 246, 233)
PAPER2 = (238, 231, 210)
INK = (18, 18, 18)
GREY = (96, 93, 84)
RED = (178, 32, 32)
BLUE = (24, 58, 110)
TEAL = (13, 108, 108)
GOLD = (150, 106, 10)
GREEN = (32, 108, 52)
PURPLE = (98, 54, 132)
ORANGE = (178, 86, 10)
SEA = (226, 236, 240)
LAND = (176, 194, 202)
LANDLINE = (110, 136, 150)

# ------------------------------------------------------------- font
# 5x7 bitmap font written for this entry. Each glyph is 7 strings of
# 5 bits ('1' = ink). Covers A-Z, a-z, 0-9 and common punctuation.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "10110", "11001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10001", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01101", "10011", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "10110", "11001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "10110", "11001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "00000", "10110", "11001", "10001", "11110", "10000"),
    "q": ("00000", "00000", "01101", "10011", "10001", "01111", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("01000", "01000", "11100", "01000", "01000", "01001", "00110"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "00100", "10101", "01110", "10101", "00100", "00000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "#": ("01010", "01010", "11111", "01010", "01010", "11111", "01010"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def wrap_text(s, max_w, scale):
    """Greedy word wrap; returns lines that fit inside max_w pixels."""
    out = []
    for para in s.split("\n"):
        words = para.split(" ")
        cur = ""
        for word in words:
            trial = word if not cur else cur + " " + word
            if text_width(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                out.append(cur)
                cur = word
        if cur:
            out.append(cur)
    return out


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)
        for i in range(w * h):
            self.px[i * 3] = bg[0]
            self.px[i * 3 + 1] = bg[1]
            self.px[i * 3 + 2] = bg[2]

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = c[0]
            self.px[i + 1] = c[1]
            self.px[i + 2] = c[2]

    def fill(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i] = c[0]
                self.px[i + 1] = c[1]
                self.px[i + 2] = c[2]

    def box(self, x, y, w, h, c, t=1):
        self.fill(x, y, w, t, c)
        self.fill(x, y + h - t, w, t, c)
        self.fill(x, y, t, h, c)
        self.fill(x + w - t, y, t, h, c)

    def hline(self, x, y, w, c, t=1):
        self.fill(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.fill(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            self.set(x, y, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def disc(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, c)

    def ring(self, cx, cy, r, c, t=1):
        for a in range(360):
            x = int(cx + r * math.cos(math.radians(a)) + 0.5)
            y = int(cy + r * math.sin(math.radians(a)) + 0.5)
            for k in range(t):
                self.set(x + k, y, c)

    def poly(self, pts, c):
        """Scanline fill of a simple polygon."""
        ys = [p[1] for p in pts]
        for yy in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                for xx in range(int(xs[j]), int(xs[j + 1]) + 1):
                    self.set(xx, yy, c)

    def text(self, x, y, s, scale, c, bold=False):
        cx = x
        for ch in s:
            glyph = FONT.get(ch, FONT["?"])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.fill(cx + col * scale, y + row * scale,
                                  scale, scale, c)
                        if bold:
                            self.fill(cx + col * scale + 1,
                                      y + row * scale, scale, scale, c)
            cx += 6 * scale
        return cx - x

    def center(self, cx, y, s, scale, c, bold=False):
        self.text(cx - text_width(s, scale) // 2, y, s, scale, c, bold)


# ------------------------------------------------------------- PNG
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)
    return out


def save_png(cv, path):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw.extend(cv.px[y * cv.w * 3:(y + 1) * cv.w * 3])
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ------------------------------------------------------------- stories
# (num, region, headline, date, place, person/actor)
# Plan A, 47 stories, 11 regions. Headlines kept short so each fits
# two wrapped lines in a 236px column at scale 1.
STORIES = [
    (1, "OBITUARIES", "Michael Caine dies at 93", "3 Dec 2026", "England", "Michael Caine, 93"),
    (2, "OBITUARIES", "Chi McBride dies at 65", "3 Dec 2026", "USA", "Chi McBride, 65"),
    (3, "OBITUARIES", "Adrienne Kennedy dies at 95", "3 Dec 2026", "USA", "Adrienne Kennedy, 95"),
    (4, "OBITUARIES", "Phumzile Mlambo-Ngcuka dies at 71", "1 Dec 2026", "South Africa", "Phumzile Mlambo-Ngcuka, 71"),
    (5, "EUROPE", "Nobel Peace Prize chair denied new term", "3 Dec 2026", "Oslo, Norway", "Nobel Committee, Oslo"),
    (6, "EUROPE", "Trump asks ICC to change Rome Statute", "3 Dec 2026", "The Hague, Netherlands", "Donald Trump"),
    (7, "EUROPE", "Estonia closes Russia border indefinitely", "1 Dec 2026", "Estonia", "Estonian Government"),
    (43, "EUROPE", "Prince Harry denied extra police protection", "3 Dec 2026", "London, England", "Prince Harry"),
    (44, "EUROPE", "Spain right wins vote, ends Sanchez rule", "1 Dec 2026", "Madrid, Spain", "Pedro Sanchez"),
    (31, "OCEANIA", "Grace Tame hails Murdoch executive exits", "3 Dec 2026", "Australia", "Grace Tame"),
    (41, "SCIENCE & NATURE", "Lightning could rise 140% as world warms", "3 Dec 2026", "Global climate study", "Climate scientists"),
    (42, "SCIENCE & NATURE", "26 rare tortoises seized at Dutch airport", "3 Dec 2026", "Netherlands", "Dutch Customs officers"),
    (8, "MIDDLE EAST", "UAE quits Sudan mediation Quad group", "2 Dec 2026", "Abu Dhabi, UAE", "Anwar Gargash"),
    (9, "MIDDLE EAST", "Houthi missile kills 60 Yemeni troops", "2 Dec 2026", "Saudi Arabia", "60 Yemeni soldiers"),
    (10, "MIDDLE EAST", "Israel razes 6 settler outposts in West Bank", "2 Dec 2026", "West Bank", "IDF; 13 settlers held"),
    (11, "MIDDLE EAST", "Settlers attack 2 churches, 1 monastery", "2 Dec 2026", "West Bank", "Pope Leo XIV"),
    (12, "MIDDLE EAST", "Eisenkot signs coalition deal with Bennett", "1-2 Dec 2026", "Israel", "Gadi Eisenkot; Naftali Bennett"),
    (13, "MIDDLE EAST", "Bessent: US isolation of Iran is working", "2 Dec 2026", "Washington, USA", "Scott Bessent"),
    (14, "MIDDLE EAST", "Lebanon refers Hezbollah explosives case", "2 Dec 2026", "Beirut, Lebanon", "Lebanese Cabinet"),
    (27, "LATIN AMERICA", "Colombia to host Americas anti-cartel HQ", "2 Dec 2026", "Bogota, Colombia", "Juan Pablo Segura"),
    (28, "LATIN AMERICA", "Venezuela signs military deal with US", "19 Nov 2026", "Caracas, Venezuela", "Delcy Rodriguez"),
    (29, "LATIN AMERICA", "Haiti deploys Salvadoran troops vs gangs", "3 Dec 2026", "Port-au-Prince, Haiti", "Salvadoran Army"),
    (46, "SPORT", "Abhay Singh beats world No.7 Joel Makin", "3 Dec 2026", "Hong Kong", "Abhay Singh; Joel Makin"),
    (47, "SPORT", "Pochettino worst Man Utd start in 105 years", "3 Dec 2026", "Manchester, England", "Mauricio Pochettino"),
    (15, "ASIA-PACIFIC", "New Asia Forum in Bali eyes $30bn deals", "3-4 Dec 2026", "Nusa Dua, Bali", "Prabowo Subianto"),
    (16, "ASIA-PACIFIC", "ASEAN-India maritime meet opens in Andaman", "3-4 Dec 2026", "Swaraj Dweep, India", "Dinesh Sharma"),
    (17, "ASIA-PACIFIC", "Japan on alert after China combat patrol", "3 Dec 2026", "East China Sea", "PLA Air Force, China"),
    (18, "ASIA-PACIFIC", "Duterte cleared at ICC hearing", "2 Dec 2026", "The Hague, Netherlands", "Rodrigo Duterte"),
    (19, "ASIA-PACIFIC", "Myanmar airstrikes kill 70+ in two days", "2 Dec 2026", "Myanmar", "Myanmar junta forces"),
    (20, "ASIA-PACIFIC", "Papua protest violence kills 17", "3 Dec 2026", "Papua, Indonesia", "Papua protest victims"),
    (21, "ASIA-PACIFIC", "Jagannath Nayak named new DRDO chief", "3 Dec 2026", "India", "Jagannath Nayak"),
    (22, "ASIA-PACIFIC", "Murmu opens Hornbill Festival in Nagaland", "3 Dec 2026", "Nagaland, India", "Droupadi Murmu"),
    (23, "ASIA-PACIFIC", "Thai court upholds Thaksin acquittal", "2 Dec 2026", "Bangkok, Thailand", "Thaksin Shinawatra"),
    (32, "AFRICA", "ADF kills dozens, hits health centre", "2 Dec 2026", "DR Congo", "ADF rebels (ISIS)"),
    (33, "AFRICA", "Kabila-led rebels seize town, near Uvira", "1 Dec 2026", "South Kivu, DR Congo", "Joseph Kabila"),
    (34, "AFRICA", "Ebola in DR Congo: 6,025 dead, 12,254 cases", "29 Nov-2 Dec 2026", "DR Congo", "DR Congo Health Ministry"),
    (24, "NORTH AMERICA", "US sends 600 troops to Latin America", "2 Dec 2026", "Panama; Colombia", "Edward M. Reeder Jr."),
    (25, "NORTH AMERICA", "Mexico protests DEA tip line on officials", "2 Dec 2026", "Mexico City", "Claudia Sheinbaum"),
    (26, "NORTH AMERICA", "2 CIA agents killed in Mexico", "2 Dec 2026", "Mexico", "CIA agents, 2 killed"),
    (30, "NORTH AMERICA", "ICE arrests Ukrainian over illegal voting", "2 Dec 2026", "USA", "Ukrainian national"),
    (39, "TECHNOLOGY", "Big tech urges post-quantum encryption", "3 Dec 2026", "USA", "OpenAI; Anthropic; Microsoft"),
    (40, "TECHNOLOGY", "AWS launches Greenlight AI agent security", "3 Dec 2026", "USA", "Amazon Web Services"),
    (35, "AFRICA", "WHO staff trapped in Ituri hospital", "2 Dec 2026", "Ituri, DR Congo", "WHO Ebola team"),
    (36, "AFRICA", "Court voids report faulting Ramaphosa", "3 Dec 2026", "South Africa", "Cyril Ramaphosa"),
    (37, "AFRICA", "Mashaba elected Johannesburg mayor", "2 Dec 2026", "Johannesburg, S. Africa", "Herman Mashaba"),
    (38, "AFRICA", "Dangote refinery raises $2.05bn in shares", "1 Dec 2026", "Nigeria", "Aliko Dangote"),
    (45, "AFRICA", "Faye threatens to dissolve parliament", "2 Dec 2026", "Dakar, Senegal", "Bassirou Diomaye Faye"),
]

# Column plan: 4 columns, 12/12/12/11 stories. Order above is already
# grouped by column: col 1 = stories[0:12], col 2 = [12:24],
# col 3 = [24:36], col 4 = [36:47].
REGION_COLOR = {
    "OBITUARIES": PURPLE, "EUROPE": BLUE, "OCEANIA": TEAL,
    "SCIENCE & NATURE": GREEN, "MIDDLE EAST": RED,
    "LATIN AMERICA": ORANGE, "SPORT": GOLD, "ASIA-PACIFIC": TEAL,
    "AFRICA": GREEN, "NORTH AMERICA": BLUE, "TECHNOLOGY": PURPLE,
}

# ------------------------------------------------------------- vignettes
# 16 small pictograms, each drawn inside a 40x40 box at (x, y).
# (key, label, draw-function)
def v_mic(cv, x, y, c):
    cv.fill(x + 16, y + 4, 8, 16, c)
    cv.fill(x + 14, y + 20, 12, 3, c)
    cv.vline(x + 20, y + 23, 10, c, 2)
    cv.fill(x + 13, y + 33, 14, 3, c)

def v_dove(cv, x, y, c):
    cv.line(x + 6, y + 22, x + 22, y + 14, c)
    cv.line(x + 22, y + 14, x + 34, y + 18, c)
    cv.line(x + 10, y + 26, x + 24, y + 22, c)
    cv.disc(x + 32, y + 15, 3, c)
    cv.line(x + 10, y + 12, x + 20, y + 20, c)
    cv.line(x + 12, y + 8, x + 18, y + 18, c)

def v_parliament(cv, x, y, c):
    cv.line(x + 4, y + 14, x + 20, y + 4, c)
    cv.line(x + 36, y + 14, x + 20, y + 4, c)
    cv.fill(x + 4, y + 14, 32, 3, c)
    for cx in (8, 15, 22, 29):
        cv.fill(cx, y + 17, 3, 12, c)
    cv.fill(x + 4, y + 29, 32, 3, c)
    cv.fill(x + 2, y + 32, 36, 3, c)

def v_chart(cv, x, y, c):
    cv.vline(x + 6, y + 6, 28, c, 2)
    cv.hline(x + 6, y + 32, 30, c, 2)
    cv.line(x + 8, y + 28, x + 16, y + 20, c)
    cv.line(x + 16, y + 20, x + 24, y + 23, c)
    cv.line(x + 24, y + 23, x + 34, y + 8, c)
    cv.line(x + 28, y + 8, x + 34, y + 8, c)
    cv.line(x + 34, y + 8, x + 34, y + 14, c)

def v_wave(cv, x, y, c):
    for k in range(3):
        yy = y + 10 + k * 9
        for xx in range(4, 37):
            if int(3 * math.sin((xx + k * 7) * 0.35)) == 0:
                cv.set(x + xx, yy, c)
        cv.line(x + 4, yy, x + 36, yy, c)

def v_minimap(cv, x, y, c):
    cv.box(x + 4, y + 6, 32, 26, c, 1)
    cv.poly([(x + 8, y + 10), (x + 16, y + 10), (x + 14, y + 18), (x + 8, y + 16)], c)
    cv.poly([(x + 20, y + 12), (x + 30, y + 12), (x + 28, y + 24), (x + 20, y + 22)], c)
    cv.disc(x + 24, y + 18, 2, RED)

def v_medical(cv, x, y, c):
    cv.fill(x + 16, y + 6, 8, 28, c)
    cv.fill(x + 6, y + 16, 28, 8, c)

def v_globe(cv, x, y, c):
    cv.ring(x + 20, y + 20, 14, c, 2)
    cv.line(x + 20, y + 6, x + 20, y + 34, c)
    cv.line(x + 6, y + 20, x + 34, y + 20, c)
    cv.line(x + 9, y + 11, x + 31, y + 11, c)
    cv.line(x + 9, y + 29, x + 31, y + 29, c)

def v_helmet(cv, x, y, c):
    cv.line(x + 8, y + 22, x + 10, y + 12, c)
    cv.line(x + 10, y + 12, x + 30, y + 12, c)
    cv.line(x + 30, y + 12, x + 32, y + 22, c)
    cv.fill(x + 6, y + 22, 28, 3, c)
    cv.vline(x + 20, y + 12, 10, c, 2)

def v_dollar(cv, x, y, c):
    cv.vline(x + 20, y + 4, 32, c, 2)
    cv.fill(x + 12, y + 10, 16, 3, c)
    cv.fill(x + 12, y + 10, 3, 9, c)
    cv.fill(x + 12, y + 19, 16, 3, c)
    cv.fill(x + 25, y + 19, 3, 9, c)
    cv.fill(x + 12, y + 28, 16, 3, c)

def v_chip(cv, x, y, c):
    cv.fill(x + 12, y + 12, 16, 16, c)
    cv.fill(x + 16, y + 16, 8, 8, PAPER)
    for px in (14, 20, 26):
        cv.vline(x + px, y + 4, 8, c, 2)
        cv.vline(x + px, y + 28, 8, c, 2)
        cv.hline(x + 4, y + px, 8, c, 2)
        cv.hline(x + 28, y + px, 8, c, 2)

def v_coffee(cv, x, y, c):
    cv.fill(x + 10, y + 14, 16, 18, c)
    cv.line(x + 26, y + 17, x + 33, y + 17, c)
    cv.line(x + 33, y + 17, x + 33, y + 27, c)
    cv.line(x + 33, y + 27, x + 26, y + 27, c)
    cv.line(x + 14, y + 8, x + 14, y + 12, c)
    cv.line(x + 20, y + 6, x + 20, y + 12, c)
    cv.fill(x + 8, y + 33, 20, 2, c)

def v_candle(cv, x, y, c):
    cv.disc(x + 20, y + 8, 3, GOLD)
    cv.fill(x + 16, y + 14, 8, 20, c)
    cv.fill(x + 12, y + 34, 16, 2, c)

def v_flag(cv, x, y, c):
    cv.vline(x + 10, y + 4, 32, c, 2)
    cv.fill(x + 12, y + 5, 20, 12, RED)
    cv.fill(x + 12, y + 5, 20, 4, BLUE)

def v_gear(cv, x, y, c):
    cv.ring(x + 20, y + 20, 11, c, 3)
    cv.ring(x + 20, y + 20, 4, c, 2)
    for ang in range(0, 360, 45):
        a = math.radians(ang)
        x0 = int(x + 20 + 11 * math.cos(a))
        y0 = int(y + 20 + 11 * math.sin(a))
        x1 = int(x + 20 + 16 * math.cos(a))
        y1 = int(y + 20 + 16 * math.sin(a))
        cv.line(x0, y0, x1, y1, c)

def v_quill(cv, x, y, c):
    cv.line(x + 30, y + 6, x + 12, y + 30, c)
    cv.line(x + 31, y + 7, x + 13, y + 31, c)
    cv.line(x + 12, y + 30, x + 6, y + 34, c)
    cv.line(x + 24, y + 12, x + 30, y + 20, c)
    cv.line(x + 18, y + 16, x + 26, y + 26, c)

VIGNETTES = [
    ("PRESS", v_mic), ("PEACE", v_dove), ("PARLIAMENT", v_parliament),
    ("MARKETS", v_chart), ("SEAS", v_wave), ("ATLAS", v_minimap),
    ("HEALTH", v_medical), ("WORLD", v_globe), ("CONFLICT", v_helmet),
    ("MONEY", v_dollar), ("AI CHIP", v_chip), ("MORNING", v_coffee),
    ("MEMORIAM", v_candle), ("NATIONS", v_flag), ("INDUSTRY", v_gear),
    ("THE PEN", v_quill),
]

# ------------------------------------------------------------- map
CONTINENTS = [
    [(88, 214), (150, 204), (208, 210), (228, 226), (196, 244),
     (158, 256), (118, 252), (84, 238)],          # N America
    [(196, 258), (236, 252), (254, 272), (232, 296), (206, 286)],  # S America
    [(440, 206), (492, 200), (514, 216), (482, 232), (448, 226)],  # Europe
    [(448, 238), (500, 238), (516, 262), (488, 292), (460, 276)],  # Africa
    [(522, 206), (664, 200), (712, 222), (668, 252), (588, 256),
     (528, 236)],                                   # Asia
    [(652, 272), (702, 270), (708, 286), (660, 290)],              # Australia
]
# (label number, x, y) hot spots, one per region
HOTSPOTS = [
    (1, 470, 216), (2, 150, 226), (3, 520, 240), (4, 620, 232),
    (5, 210, 272), (6, 480, 262), (7, 680, 282), (8, 600, 210),
    (9, 700, 236), (10, 130, 250), (11, 560, 252),
]

# ------------------------------------------------------------- layout
COL_X = [16, 268, 520, 772]
COL_W = 236
GRID_Y = 316
SLOT = 47
HEAD_H = 15


def draw_story(cv, x, y, num, region, headline, date, place, person):
    cv.text(x, y, "%02d" % num, 1, RED, bold=True)
    lines = wrap_text(headline, COL_W - 24, 1)[:2]
    ly = y
    for ln in lines:
        cv.text(x + 24, ly, ln, 1, INK, bold=True)
        ly += 9
    meta = date + " - " + place
    if text_width(meta, 1) > COL_W - 24:
        meta = meta[:38]
    cv.text(x + 24, ly, meta, 1, GREY)
    who = person
    if text_width(who, 1) > COL_W - 24:
        who = who[:38]
    cv.text(x + 24, ly + 9, who, 1, REGION_COLOR.get(region, INK))
    return ly + 20


def draw_column(cv, col, stories):
    x = COL_X[col]
    y = GRID_Y
    cur_region = None
    for st in stories:
        num, region, headline, date, place, person = st
        if region != cur_region:
            cur_region = region
            colr = REGION_COLOR.get(region, INK)
            cv.fill(x, y, COL_W, HEAD_H, colr)
            cv.text(x + 4, y + 4, region, 1, PAPER, bold=True)
            y += HEAD_H + 3
        y = draw_story(cv, x, y, num, region, headline, date, place, person)
        y += 2
    return y


def draw_map(cv, x, y, w, h):
    cv.fill(x, y, w, h, SEA)
    cv.box(x, y, w, h, LANDLINE, 1)
    cv.text(x + 6, y + 4, "THE WORLD AT A GLANCE - 11 REGIONS", 1, BLUE, bold=True)
    for poly in CONTINENTS:
        cv.poly(poly, LAND)
    for n, hx, hy in HOTSPOTS:
        cv.disc(hx, hy, 6, RED)
        cv.ring(hx, hy, 6, PAPER, 1)
        cv.text(hx - 3, hy - 3, str(n), 1, PAPER, bold=True)
    cv.text(x + 6, y + h - 12, "Red dots: the day's hot spots, numbered by region", 1, GREY)


def draw_vignettes(cv, y):
    cv.hline(16, y, W - 32, INK, 2)
    cv.text(16, y + 6, "SIXTEEN SCENES FROM THE DAY", 1, INK, bold=True)
    cell = (W - 32) // 16
    for i, (label, fn) in enumerate(VIGNETTES):
        vx = 16 + i * cell
        fn(cv, vx + 8, y + 18, INK if i % 2 == 0 else BLUE)
        cv.center(vx + cell // 2, y + 60, label, 1, GREY)


def build():
    cv = Canvas(W, H, PAPER)
    # Masthead
    cv.fill(0, 0, W, 8, RED)
    cv.center(W // 2, 20, "THE GLOBAL BROADSHEET", 4, INK, bold=True)
    cv.center(W // 2, 56, "FRIDAY 4 DECEMBER 2026", 2, RED, bold=True)
    cv.center(W // 2, 76, "47 STORIES  |  11 REGIONS  |  16 VIGNETTES  |  ONE IMAGE",
              1, GREY)
    cv.hline(16, 96, W - 32, INK, 2)
    # Lead story: the day's biggest loss
    cv.fill(16, 106, W - 32, 62, PAPER2)
    cv.box(16, 106, W - 32, 62, INK, 1)
    cv.text(28, 116, "LEAD", 2, RED, bold=True)
    cv.text(110, 114, "MICHAEL CAINE, 93, DIES", 2, INK, bold=True)
    cv.text(110, 136, "Two-time Oscar winner - 3 Dec 2026, England - the screen legend", 1, GREY)
    cv.text(110, 148, "whose career spanned seven decades is mourned around the world.", 1, GREY)
    v_candle(cv, 920, 118, INK)
    # World map band
    draw_map(cv, 16, 178, W - 32, 128)
    # Story grid, 4 columns
    draw_column(cv, 0, STORIES[0:12])
    draw_column(cv, 1, STORIES[12:24])
    draw_column(cv, 2, STORIES[24:36])
    draw_column(cv, 3, STORIES[36:47])
    # Vignette strip + footer
    draw_vignettes(cv, 936)
    cv.hline(16, 1012, W - 32, INK, 1)
    cv.center(W // 2, 1016, "THE GLOBAL BROADSHEET - FRIDAY 4 DECEMBER 2026", 1, GREY)
    return cv


def main():
    out = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if out:
        path = os.path.join(out, "entry.png")
    elif os.path.isdir("/output"):
        path = "/output/entry.png"
    else:
        path = os.path.join("out", "entry.png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    cv = build()
    size = save_png(cv, path)
    print("wrote %s (%d bytes, %dx%d)" % (path, size, W, H))


if __name__ == "__main__":
    main()
