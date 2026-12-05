# The World Today - 4 December 2026

A one-page broadsheet poster summing up the world news of Friday,
4 December 2026 in a single 1024x1024 image.

## What it shows

- Masthead: THE WORLD TODAY, dated Friday, 4 December 2026.
- Lead story: a Houthi ballistic missile struck the King Fahd Air Base
  area near Taif, Saudi Arabia - the first known successful Houthi
  strike on a Saudi military installation (Reuters).
- Nepal: a 5.2 magnitude earthquake hit Bajhang district in far-west
  Nepal; no deaths reported, only minor injuries.
- Ukraine: a recorded call attributed to Kremlin aide Yuri Ushakov
  discussed Witkoff and Kushner, while Ukrainian strikes hit a Russian
  airfield and an oil refinery.
- Gaza: Israeli airstrikes killed five people, including a woman, at a
  food distribution centre in Khan Younis despite the ceasefire.
- Markets: bitcoin slid to a two-year low as oil and crypto sold off.
- Washington strip: the House passed the Keystone XL permit bill, with
  President Trump expected to sign.
- A bottom ticker repeats two of the day's stories in short form.

## How it is made

`main.py` uses only the Python 3.13 standard library (`os`, `struct`,
`zlib`). It builds the page pixel by pixel in its own framebuffer,
draws text with a hand-drawn 5x7 bitmap font defined in the file, and
encodes the result with a small zlib-based PNG writer. There is no
network access, no clock and no randomness, so two runs always produce
byte-identical output, and the file is written with mode 0644.

## Run it

    MAKEFUN_OUTPUT_DIR=out python3 main.py

writes `out/entry.png` (defaults to `/output/entry.png` when the
environment variable is not set).
