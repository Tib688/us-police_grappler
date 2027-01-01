"""Writes the mod's small tiling textures (own work, no photos, no brand marks)."""
import math, os, random, struct, zlib
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mod", "vehicles", "common", "usgrappler_tib688")


def png(name, w, h, fn):
    raw = b"".join(b"\0" + bytes(c for x in range(w) for c in fn(x, y)) for y in range(h))
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    with open(os.path.join(OUT, name), "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw, 9)) + ch(b"IEND", b""))


clamp = lambda v: max(0, min(255, int(v)))


def perf(x, y, w=128, h=222):        # one cell of a 60-degree staggered hole pattern
    best = min(math.hypot(x - cx, y - cy) for cx in (0, w) for cy in (0, h))
    best = min(best, math.hypot(x - w / 2, y - h / 2))
    v = clamp((best - 51) * 128 + 128)
    return v, v, v


random.seed(4)
N = [[random.random() for _ in range(256)] for _ in range(256)]


def weave(base, edge=None):
    def f(x, y):
        k = 0.78 + 0.22 * math.sin(2 * math.pi * (x + (8 if (y // 8) % 2 else 0)) / 16) * math.sin(2 * math.pi * y / 16)
        k *= 0.9 + 0.2 * N[y][x]
        c = edge if edge and (20 <= x < 30 or 226 <= x < 236) else base
        return tuple(clamp(v * k) for v in c)
    return f


def weave_n(x, y):
    def hgt(a, b):
        a %= 256; b %= 256
        return math.sin(2 * math.pi * (a + (8 if (b // 8) % 2 else 0)) / 16) * math.sin(2 * math.pi * b / 16)
    dx, dy = hgt(x + 1, y) - hgt(x - 1, y), hgt(x, y + 1) - hgt(x, y - 1)
    l = math.sqrt(dx * dx + dy * dy + 1)
    return clamp(127.5 - 127.5 * dx / l), clamp(127.5 + 127.5 * dy / l), clamp(127.5 + 127.5 / l)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    png("usgrappler_tib688_perf_o.data.png", 128, 256, lambda x, y: perf(x, y * 222 / 256))
    png("usgrappler_tib688_net_b.color.png", 256, 256, weave((34, 34, 36)))
    png("usgrappler_tib688_tether_b.color.png", 256, 256, weave((226, 190, 22), (120, 96, 10)))
    png("usgrappler_tib688_web_n.normal.png", 256, 256, weave_n)
    print(os.listdir(OUT))
