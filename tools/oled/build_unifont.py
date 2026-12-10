#!/usr/bin/env python3
"""Builds app/unifont.bin: GNU Unifont packed for Watch Studio's OLED languages.

    python tools/oled/build_unifont.py

The OLED's own fonts (Adafruit GFX) only have plain English letters. For other
languages (Thai, Chinese, Japanese, Korean, Vietnamese, accented letters...)
Watch Studio takes the characters a watch needs from this file and saves them on
the watch with the language's words (/oled/_lang.json, docs/OLED_SCREENS.md).

Unifont is a 16-pixel-tall bitmap font covering nearly all of Unicode's Basic
Multilingual Plane. Licence: SIL Open Font License 1.1, or GNU GPL 2+ with the
font embedding exception (we use it under the OFL; see licenses/Unifont-OFL.txt).

The file is gzip-compressed "glyph pack" format, the same as the "g" part of
/oled/_lang.json (that one is base64 and not gzipped):

    "WGP1"                 4 bytes
    count                  uint16, little-endian
    count x 4 bytes        index, sorted by code point:
                             uint16 code point
                             uint8  width in pixels (8 or 16), +0x80 if it is a combining mark
                             int8   where a combining mark is drawn, relative to the pen (Unifont's
                                    combining offsets: -8 puts it over the 8-pixel letter before it)
    bitmaps                in index order, 16 rows each, width/8 bytes a row, left pixel in the top bit

A combining mark takes no room: it is drawn over the character before it.
"""
import gzip, hashlib, os, struct, sys, urllib.request

VERSION = "18.0.02"
BASE = "https://unifoundry.com/pub/unifont/unifont-%s/font-builds/" % VERSION
FILES = {   # name -> sha256, so a changed download is noticed
    "unifont-%s.hex.gz" % VERSION: "d3ce17bd594725ae99c2b15b964852d3c697f041c24cb977ea263dbef8363b7c",
    "unifont-combining-%s.txt" % VERSION: "d2372351ad05b050b7ceb41ee894961a33e6fdd6cf0201c4896aef2e55cf1bd0",
}
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CACHE = os.path.join(ROOT, "tools", "oled", ".unifont")      # git-ignored
OUT = os.path.join(ROOT, "app", "unifont.bin")


def fetch(name):
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        os.makedirs(CACHE, exist_ok=True)
        print("downloading", BASE + name)
        with urllib.request.urlopen(BASE + name, timeout=60) as r:
            data = r.read()
        with open(path, "wb") as f:
            f.write(data)
    data = open(path, "rb").read()
    if hashlib.sha256(data).hexdigest() != FILES[name]:
        sys.exit("%s does not match its checksum: delete %s and try again" % (name, path))
    return data


def main():
    hexdata = gzip.decompress(fetch("unifont-%s.hex.gz" % VERSION)).decode("ascii")
    comb = {}
    for line in fetch("unifont-combining-%s.txt" % VERSION).decode("ascii").splitlines():
        if ":" in line:
            cp, off = line.split(":")
            comb[int(cp, 16)] = int(off)
    glyphs = []
    for line in hexdata.splitlines():
        cp, bits = line.strip().split(":")
        cp = int(cp, 16)
        if cp < 0xA0 or cp > 0xFFFF or 0xD800 <= cp <= 0xF8FF:   # ASCII has the OLED's own fonts; no control codes, surrogates or private use
            continue
        b = bytes.fromhex(bits)
        if len(b) not in (16, 32):
            continue
        glyphs.append((cp, b))
    glyphs.sort()
    index = b"".join(struct.pack("<HBb", cp, (len(b) // 2) | (0x80 if cp in comb else 0), max(-128, min(127, comb.get(cp, 0))))
                     for cp, b in glyphs)
    data = b"WGP1" + struct.pack("<H", len(glyphs)) + index + b"".join(b for _, b in glyphs)
    with open(OUT, "wb") as f:
        f.write(gzip.compress(data, 9, mtime=0))   # mtime 0: the same bytes on every run
    print("wrote %s: %d glyphs, %d kB" % (os.path.relpath(OUT, ROOT), len(glyphs), os.path.getsize(OUT) // 1024))


if __name__ == "__main__":
    main()
