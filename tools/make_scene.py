#!/usr/bin/env python3
"""Turns scene.json into the binary scene file that Rattle's ray_tracer `claim` program reads on stdin.

Format = rattle/examples/ray_tracer/demo/src/save.rs (writer) and claim/src/files.rt (reader),
upstream commit 3237c1496bb7566637d2bacf51c67d8c984d4e56. Little endian:
  u16 width, u16 height
  camera: eye, corner, right, down          (4 points, each 3 x i16; corner is measured from the eye)
  sun: center (point), i16 radius, rgb u8x3
  sky: rgb
  u32 thing count, u32 noise count
  things (20 bytes each): rgb, u8 gloss, glow rgb, u8 kind (0 ball, 1 block), point A, point B
        ball: A = centre, B = (radius, 0, 0);  block: A = low corner, B = high corner
  noise: per throw 16 x u16
The noise reproduces upstream's `Random(0).throws()` (scenes/src/tools/random.rs): 65521 throws.

This script is plain Python 3 (standard library only). It is NOT Rattle code: the scene's content and this
byte layout are authored here; only the rendering of the bytes is done by Rattle.
Usage: make_scene.py scene.json out.bin
"""
import json, struct, sys

M64 = (1 << 64) - 1


def scramble(n):
    def stir(n):
        return (((n ^ (n >> 32)) & M64) * 0x9E3779B97F4A7C15) & M64
    return stir(stir(stir(n & M64)))


def hash01(n):  # (scramble >> 40) as i32 as f64 / 2^24  -> [0,1)
    return (scramble(n) >> 40) / 16777216.0


def throws(seed=0, count=65521):
    counter = seed
    out = []
    for _ in range(count):
        row = []
        for _ in range(16):
            counter += 1
            row.append(int(65536.0 * hash01(counter)) & 0xFFFF)  # pick(0,65536) as u16
        out.append(row)
    return out


def i16(v, what):
    if not isinstance(v, int) or not -32768 <= v <= 32767:
        raise SystemExit(f"{what}: {v!r} is not an i16")
    return v


def point(p, what):
    if len(p) != 3:
        raise SystemExit(f"{what}: need 3 numbers")
    return struct.pack("<3h", *[i16(v, what) for v in p])


def rgb(c, what):
    if len(c) != 3 or not all(isinstance(v, int) and 0 <= v <= 255 for v in c):
        raise SystemExit(f"{what}: need 3 bytes")
    return bytes(c)


def main(src, dst):
    s = json.load(open(src))
    w, h = s["width"], s["height"]
    cam = s["camera"]
    # Square pixels: |right|/width must equal |down|/height (here both axis-aligned).
    rl = sum(v * v for v in cam["right"]) ** 0.5
    dl = sum(v * v for v in cam["down"]) ** 0.5
    if abs(rl / w - dl / h) > 1e-6 * max(rl / w, 1):
        raise SystemExit(f"pixels are not square: {rl}/{w} != {dl}/{h}")
    eye = cam["eye"]
    out = bytearray(struct.pack("<2H", w, h))
    for k in ("eye", "corner", "right", "down"):
        out += point(cam[k], "camera." + k)
    sun = s["sun"]
    out += point(sun["center"], "sun.center") + struct.pack("<h", i16(sun["radius"], "sun.radius")) + rgb(sun["color"], "sun.color")
    out += rgb(s["sky"], "sky")
    noise = throws(s.get("noise_seed", 0))
    out += struct.pack("<2I", len(s["things"]), len(noise))
    for i, t in enumerate(s["things"]):
        out += rgb(t["color"], f"thing {i} color") + bytes([t["gloss"]]) + rgb(t["glow"], f"thing {i} glow")
        if t["kind"] == "ball":
            c, r = t["center"], t["radius"]
            if r <= 0:
                raise SystemExit(f"thing {i}: radius")
            if sum((a - b) ** 2 for a, b in zip(c, eye)) <= r * r:
                raise SystemExit(f"thing {i}: camera inside ball")
            out += bytes([0]) + point(c, "center") + point([r, 0, 0], "radius")
        elif t["kind"] == "block":
            lo, hi = t["low"], t["high"]
            if not all(a < b for a, b in zip(lo, hi)):
                raise SystemExit(f"thing {i}: block low/high")
            if all(a < e < b for a, e, b in zip(lo, eye, hi)):
                raise SystemExit(f"thing {i}: camera inside block")
            out += bytes([1]) + point(lo, "low") + point(hi, "high")
        else:
            raise SystemExit(f"thing {i}: kind")
    for row in noise:
        out += struct.pack("<16H", *row)
    expected = 50 + 20 * len(s["things"]) + 32 * len(noise)
    assert len(out) == expected, (len(out), expected)
    open(dst, "wb").write(out)
    print(f"{dst}: {len(out)} bytes, {len(s['things'])} things, {w}x{h}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
