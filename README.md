# The World Today: 4 December 2026

A pure Python (standard library only) program that draws a broadsheet-style
poster summing up the world news of Friday, 4 December 2026, and writes it
as a 1024x1024 PNG.

## Quickstart

```sh
mkdir -p out
MAKEFUN_OUTPUT_DIR=out python3 main.py
```

That writes `out/entry.png`. With no environment variable set, the program
writes to `/output/entry.png` instead. It needs no network and no installed
packages, and every run produces exactly the same bytes.

## What it shows

- Lead story: a Houthi strike on a Saudi base kills Syria's navy commander
  and three Syrian officers.
- Five staff are killed in a fire at Russia's Sarov nuclear centre;
  radiation levels are said to be normal.
- The Kremlin promotes a transcript of a Burnham-Macron call; London and
  Paris denounce it as fake.
- Bitcoin slides to a two-year low amid AI encryption fears, as major tech
  firms urge encryption upgrades.
- An international force outlines a possible deployment to Gaza.
- Trump signs a bipartisan permitting overhaul promoting Keystone XL.
- Ticker: oil down about $2 a barrel on oversupply.

Stories as reported on 4 December 2026 by Reuters, the BBC and Just
Security's Early Edition.

## How it works

`main.py` renders into its own framebuffer with a small 5x7 bitmap font and
encodes the PNG itself (zlib-compressed scanlines, CRC-checked chunks).
No image libraries are used.
