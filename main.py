#!/usr/bin/env python3
"""The World Today: 4 December 2026 in one image.

Pure Python standard library. Draws a 1024x1024 broadsheet-style poster of
the day's world news into its own framebuffer with a small bitmap font and
writes it as a PNG to /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png).
Deterministic: the same bytes come out of every run.

Run it:  python3 main.py            (writes /output/entry.png)
         MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import os
import struct
import zlib

W = 1024
H = 1024

PAPER = (246, 242, 233)
PANEL = (238, 233, 221)
INK = (22, 22, 22)
RED = (176, 32, 32)
GREY = (96, 92, 84)

# ---------------------------------------------------------------------------
# 5x7 bitmap font. Each glyph is 7 rows of 5 pixels, '#' is ink.
# ---------------------------------------------------------------------------

FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
    "D": ("###..", "#..#.", "#...#", "#...#", "#...#", "#..#.", "###.."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".####"),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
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
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."),
    "X": ("#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"),
    "Y": ("#...#", ".#.#.", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("#####", "....#", "...#.", "..##.", "....#", "#...#", ".###."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".##..", ".#...", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "/": ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    "&": (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".#.#."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "%": ("##..#", "##.#.", "...#.", "..#..", ".#...", ".#.##", "#..##"),
    "$": ("..#..", ".####", "##.#.", ".###.", ".#.##", "####.", "..#.."),
}

# ---------------------------------------------------------------------------
# Framebuffer and drawing helpers
# ---------------------------------------------------------------------------

FB = bytearray(W * H * 3)


def fill_rect(x, y, w, h, color):
    r, g, b = color
    row = bytes((r, g, b)) * w
    for yy in range(y, y + h):
        if 0 <= yy < H:
            start = (yy * W + x) * 3
            FB[start:start + w * 3] = row


def text_width(text, scale):
    return len(text) * 6 * scale - scale


def draw_text(x, y, text, scale, color):
    cx = x
    for ch in text.upper():
        glyph = FONT.get(ch, FONT[" "])
        for row_i, row in enumerate(glyph):
            for col_i, px in enumerate(row):
                if px == "#":
                    fill_rect(cx + col_i * scale, y + row_i * scale,
                              scale, scale, color)
        cx += 6 * scale
    return cx


def draw_text_centered(y, text, scale, color):
    return draw_text((W - text_width(text, scale)) // 2, y, text, scale, color)


def draw_bold_text(x, y, text, scale, color):
    draw_text(x, y, text, scale, color)
    draw_text(x + scale, y, text, scale, color)


# ---------------------------------------------------------------------------
# The poster
# ---------------------------------------------------------------------------

MARGIN = 48
RIGHT = W - MARGIN


def panel(x, y, w, h, kicker, headline, body):
    fill_rect(x, y, w, h, PANEL)
    fill_rect(x, y, w, 3, INK)
    fill_rect(x, y, 6, h, RED)
    draw_bold_text(x + 22, y + 16, kicker, 2, RED)
    ty = y + 46
    for line in headline:
        draw_bold_text(x + 22, ty, line, 3, INK)
        ty += 28
    ty += 4
    for line in body:
        draw_text(x + 22, ty, line, 2, INK)
        ty += 20


def build_poster():
    fill_rect(0, 0, W, H, PAPER)
    fill_rect(24, 24, W - 48, 3, INK)
    fill_rect(24, H - 27, W - 48, 3, INK)

    # Masthead
    draw_text_centered(44, "THE WORLD TODAY", 10, INK)
    fill_rect(MARGIN, 132, RIGHT - MARGIN, 6, INK)
    fill_rect(MARGIN, 144, RIGHT - MARGIN, 2, INK)
    draw_text_centered(158, "FRIDAY, 4 DECEMBER 2026", 4, RED)
    draw_text_centered(196, "ALSO TODAY: OIL DOWN ABOUT $2 A BARREL ON OVERSUPPLY;", 2, GREY)
    draw_text_centered(214, "BITCOIN SLIDES TO A TWO-YEAR LOW", 2, GREY)
    fill_rect(MARGIN, 234, RIGHT - MARGIN, 2, INK)

    # Lead story
    draw_bold_text(MARGIN, 242, "SAUDI ARABIA - TOP STORY", 3, RED)
    draw_bold_text(MARGIN, 282, "HOUTHI STRIKE HITS", 7, INK)
    draw_bold_text(MARGIN, 345, "A SAUDI BASE", 7, INK)
    draw_text(MARGIN, 414, "SYRIA'S NAVY COMMANDER AND THREE SYRIAN", 3, INK)
    draw_text(MARGIN, 443, "OFFICERS KILLED IN THE ATTACK.", 3, INK)
    fill_rect(MARGIN, 486, RIGHT - MARGIN, 3, INK)

    # Story panels, two columns
    col_w = 448
    panel(MARGIN, 502, col_w, 164, "RUSSIA - SAROV",
          ["FIVE STAFF KILLED", "IN CENTRE FIRE"],
          ["FIRE AT THE FEDERAL NUCLEAR",
           "CENTRE IN SAROV. RADIATION",
           "LEVELS SAID TO BE NORMAL."])
    panel(528, 502, col_w, 164, "LONDON AND PARIS",
          ["KREMLIN CALL RECORD", "DENOUNCED AS FAKE"],
          ["MOSCOW PROMOTES A TRANSCRIPT",
           "OF A BURNHAM-MACRON CALL.",
           "BOTH CAPITALS SAY IT IS FAKE."])
    panel(MARGIN, 678, col_w, 164, "MARKETS - CRYPTO",
          ["BITCOIN AT A", "TWO-YEAR LOW"],
          ["AI ENCRYPTION FEARS SPOOK",
           "BUYERS AS BIG TECH FIRMS",
           "URGE ENCRYPTION UPGRADES."])
    panel(528, 678, col_w, 164, "GAZA",
          ["INTERNATIONAL FORCE", "MAPS A DEPLOYMENT"],
          ["AN INTERNATIONAL FORCE",
           "OUTLINES A POSSIBLE",
           "DEPLOYMENT TO GAZA."])

    # Wide bottom panel
    panel(MARGIN, 852, RIGHT - MARGIN, 106, "WASHINGTON",
          ["TRUMP SIGNS PERMIT BILL BACKING KEYSTONE XL"],
          ["A BIPARTISAN OVERHAUL OF PERMITTING, SIGNED INTO LAW IN WASHINGTON."])

    draw_text_centered(966, "AS REPORTED BY REUTERS, BBC AND JUST SECURITY", 2, GREY)
    return bytes(FB)


# ---------------------------------------------------------------------------
# PNG writer (zlib + CRC chunks, filter 0 rows: byte-identical every run)
# ---------------------------------------------------------------------------

def png_chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def encode_png(rgb):
    raw = bytearray()
    stride = W * 3
    for yy in range(H):
        raw.append(0)
        raw += rgb[yy * stride:(yy + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + png_chunk(b"IHDR", ihdr)
            + png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + png_chunk(b"IEND", b""))


def main():
    os.umask(0o022)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(encode_png(build_poster()))
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
