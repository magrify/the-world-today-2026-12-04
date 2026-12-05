#!/usr/bin/env python3
"""THE WORLD TODAY - the world news of Friday, 4 December 2026 on one page.

A pure-stdlib broadsheet poster: a hand-built framebuffer, a hand-drawn
5x7 bitmap font and a small zlib-based PNG writer. No third-party code,
no network, no clock: every run produces byte-identical output.

Run:  MAKEFUN_OUTPUT_DIR=out python3 main.py   ->   out/entry.png
"""

import os
import struct
import zlib

W = 1024
H = 1024

PAPER = (246, 243, 235)
INK = (26, 26, 30)
RED = (158, 32, 32)
GRAY = (96, 96, 100)
BAND = (18, 18, 22)
BAND_TEXT = (250, 250, 248)

MARGIN = 48
RIGHT = W - MARGIN

# ---------------------------------------------------------------- font
# A 5x7 bitmap font, drawn by hand for this poster. Each glyph is seven
# rows of five pixels; '#' is ink, '.' is paper.

GLYPHS = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "2": (".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####"),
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
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "..##.", "..#..", ".....", "..#.."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "%": ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    "&": (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
}

# ------------------------------------------------------------- drawing

def new_canvas():
    return bytearray(bytes(PAPER) * (W * H))


def fill_rect(buf, x, y, w, h, color):
    if w <= 0 or h <= 0:
        return
    row = bytes(color) * w
    for yy in range(y, y + h):
        if 0 <= yy < H:
            start = (yy * W + x) * 3
            buf[start:start + 3 * w] = row


def text_width(s, scale):
    if not s:
        return 0
    return len(s) * 6 * scale - scale


def draw_text(buf, x, y, s, scale, color):
    cx = x
    for ch in s:
        glyph = GLYPHS.get(ch, GLYPHS["?"])
        for r, row in enumerate(glyph):
            for c, px in enumerate(row):
                if px == "#":
                    fill_rect(buf, cx + c * scale, y + r * scale,
                              scale, scale, color)
        cx += 6 * scale
    return cx


def draw_centered(buf, y, s, scale, color):
    x = (W - text_width(s, scale)) // 2
    draw_text(buf, x, y, s, scale, color)


def draw_right(buf, right_x, y, s, scale, color):
    draw_text(buf, right_x - text_width(s, scale), y, s, scale, color)


def hline(buf, x, y, w, t, color=INK):
    fill_rect(buf, x, y, w, t, color)


def wrap(s, max_chars):
    lines = []
    cur = ""
    for word in s.split(" "):
        trial = word if not cur else cur + " " + word
        if len(trial) <= max_chars:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_paragraph(buf, x, y, s, scale, color, max_chars, pitch):
    for line in wrap(s, max_chars):
        draw_text(buf, x, y, line, scale, color)
        y += pitch
    return y


# -------------------------------------------------------------- poster

def panel(buf, x, y, label, headline_lines, body, body_chars=37):
    draw_text(buf, x, y, label, 2, RED)
    hy = y + 24
    for line in headline_lines:
        draw_text(buf, x, hy, line, 3, INK)
        hy += 29
    draw_paragraph(buf, x, hy + 10, body, 2, INK, body_chars, 20)


def render():
    buf = new_canvas()

    # Masthead block
    hline(buf, MARGIN, 34, RIGHT - MARGIN, 3)
    draw_centered(buf, 54, "THE WORLD TODAY", 9, INK)
    hline(buf, MARGIN, 130, RIGHT - MARGIN, 5)
    hline(buf, MARGIN, 139, RIGHT - MARGIN, 2)
    draw_text(buf, MARGIN, 152, "FRIDAY, 4 DECEMBER 2026", 2, INK)
    draw_right(buf, RIGHT, 152, "ALL THE WORLD ON ONE PAGE", 2, GRAY)
    hline(buf, MARGIN, 180, RIGHT - MARGIN, 2)

    # Lead story: the Houthi strike on the Saudi air base
    draw_text(buf, MARGIN, 204, "SAUDI ARABIA - THE LEAD STORY", 2, RED)
    draw_text(buf, MARGIN, 234, "HOUTHI MISSILE", 6, INK)
    draw_text(buf, MARGIN, 288, "HITS SAUDI AIR BASE", 6, INK)
    lead_body = (
        "A HOUTHI BALLISTIC MISSILE STRUCK THE KING FAHD AIR BASE AREA "
        "NEAR TAIF IN SAUDI ARABIA, THE FIRST KNOWN SUCCESSFUL HOUTHI "
        "STRIKE ON A SAUDI MILITARY INSTALLATION, REUTERS REPORTED."
    )
    draw_paragraph(buf, MARGIN, 352, lead_body, 2, INK, 77, 22)
    hline(buf, MARGIN, 428, RIGHT - MARGIN, 2)

    # Four panels in a two-by-two grid
    col_l = MARGIN
    col_r = 524
    panel(buf, col_l, 448, "NEPAL",
          ["5.2 QUAKE SHAKES", "FAR-WEST NEPAL"],
          "A 5.2 MAGNITUDE EARTHQUAKE HIT BAJHANG DISTRICT IN FAR-WEST "
          "NEPAL. NO DEATHS WERE REPORTED, ONLY MINOR INJURIES.")
    panel(buf, col_r, 448, "UKRAINE",
          ["KREMLIN CALL LEAKED", "AS STRIKES LAND"],
          "A RECORDED CALL ATTRIBUTED TO KREMLIN AIDE YURI USHAKOV "
          "DISCUSSED WITKOFF AND KUSHNER. UKRAINIAN STRIKES HIT A "
          "RUSSIAN AIRFIELD AND AN OIL REFINERY.")
    fill_rect(buf, 512, 448, 2, 188, GRAY)
    hline(buf, MARGIN, 656, RIGHT - MARGIN, 2)
    panel(buf, col_l, 676, "GAZA",
          ["FIVE KILLED AT GAZA", "FOOD CENTRE"],
          "ISRAELI AIRSTRIKES KILLED FIVE PEOPLE, INCLUDING A WOMAN, "
          "AT A FOOD DISTRIBUTION CENTRE IN KHAN YOUNIS DESPITE THE "
          "CEASEFIRE.")
    panel(buf, col_r, 676, "MARKETS",
          ["BITCOIN SLIDES TO A", "TWO-YEAR LOW"],
          "BITCOIN FELL TO ITS LOWEST LEVEL IN TWO YEARS AS OIL AND "
          "CRYPTO SOLD OFF TOGETHER IN A BROAD MARKET RETREAT.")
    fill_rect(buf, 512, 676, 2, 188, GRAY)
    hline(buf, MARGIN, 884, RIGHT - MARGIN, 2)

    # Washington strip
    draw_text(buf, MARGIN, 900, "WASHINGTON", 2, RED)
    draw_text(buf, MARGIN + 134, 900,
              "HOUSE PASSES KEYSTONE XL PERMIT BILL - TRUMP EXPECTED TO SIGN",
              2, INK)
    hline(buf, MARGIN, 930, RIGHT - MARGIN, 2)

    # Ticker band
    fill_rect(buf, 0, 952, W, H - 952, BAND)
    draw_centered(buf, 981,
                  "ALSO TODAY +++ NEPAL QUAKE: NO DEATHS REPORTED "
                  "+++ BITCOIN AT A TWO-YEAR LOW",
                  2, BAND_TEXT)

    return buf


# ----------------------------------------------------------------- PNG

def png_bytes(buf):
    raw = bytearray()
    stride = W * 3
    for yy in range(H):
        raw.append(0)
        raw += buf[yy * stride:(yy + 1) * stride]
    idat = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", idat)
            + chunk(b"IEND", b""))


def main():
    os.umask(0o022)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(png_bytes(render()))
    os.chmod(path, 0o644)
    print("wrote", path)


if __name__ == "__main__":
    main()
