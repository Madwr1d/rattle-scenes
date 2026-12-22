#!/usr/bin/env python3
"""Binary PPM (P6, maxval 255) -> PNG, standard library only. Usage: ppm_to_png.py in.ppm out.png
This conversion is NOT done by Rattle."""
import re, struct, sys, zlib


def main(src, dst):
    data = open(src, "rb").read()
    m = re.match(rb"P6\s+(\d+)\s+(\d+)\s+255\s", data)
    if not m:
        raise SystemExit("not a P6 255 PPM")
    w, h = int(m[1]), int(m[2])
    pix = data[m.end():]
    if len(pix) != w * h * 3:
        raise SystemExit(f"pixel data is {len(pix)} bytes, expected {w*h*3}")
    raw = b"".join(b"\x00" + pix[y * w * 3:(y + 1) * w * 3] for y in range(h))

    def chunk(tag, body):
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) \
        + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    open(dst, "wb").write(png)
    print(f"{dst}: {w}x{h}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
