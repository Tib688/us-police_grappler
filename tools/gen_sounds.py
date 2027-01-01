"""Synthesises all sounds of the mod (no recordings, no stock files). Needs numpy and ffmpeg.
Run: blender -b --python tools/gen_sounds.py      (Blender brings numpy)"""
import numpy as np, os, subprocess, wave, tempfile
SR = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vehicles", "common", "usgrappler_tib688", "sounds")
rng = np.random.default_rng(688)
T = lambda d: np.arange(int(SR * d)) / SR


def band(d, lo, hi, soft=.25):
    """Noise between lo and hi Hz."""
    n = int(SR * d); f = np.fft.rfft(rng.standard_normal(n)); k = np.fft.rfftfreq(n, 1 / SR)
    g = 1 / (1 + np.exp(-(k - lo) / (lo * soft + 1))) / (1 + np.exp((k - hi) / (hi * soft + 1))); a = np.fft.irfft(f * g, n); return a / np.abs(a).max()


def ring(d, modes, decay):
    """Struck metal: partials (Hz, gain), higher ones die faster."""
    t = T(d); return sum(g * np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t * decay * (f / modes[0][0]) ** .5) for f, g in modes)


def add(dst, src, at, gain=1.0):
    i = int(at * SR); n = min(len(src), len(dst) - i)
    if n > 0: dst[i:i + n] += src[:n] * gain
    return dst


def hit(d, lo, hi, decay): t = T(d); return band(d, lo, hi) * np.exp(-t * decay)


def save(name, a, peak=.85):
    os.makedirs(OUT, exist_ok=True); a = a / np.abs(a).max() * peak; e = min(len(a) // 4, 400); a[-e:] *= np.linspace(1, 0, e); a[:60] *= np.linspace(0, 1, 60)
    w = os.path.join(tempfile.gettempdir(), f"ug_{name}.wav")
    with wave.open(w, "wb") as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((a * 32767).astype("<i2").tobytes())
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", w, "-c:a", "libvorbis", "-q:a", "5", os.path.join(OUT, f"{name}.ogg")], check=True); os.remove(w)


STEEL = [(310, 1), (742, .7), (1290, .5), (2115, .3), (3380, .18)]
save("lock", add(add(np.zeros(int(SR * .45)), hit(.03, 900, 6000, 160), 0, .7), ring(.35, [(880, 1), (1730, .6), (3120, .4)], 22) + .6 * hit(.35, 300, 2500, 45), .055))
a = add(np.zeros(int(SR * .9)), hit(.04, 600, 5000, 120), 0, .5); add(a, ring(.8, STEEL, 9) + hit(.8, 120, 1500, 22), .05, .8); save("release", a)
t = T(1.1); save("strut", band(1.1, 1800, 7500) * np.minimum(1, t / .04) * np.exp(-t * 2.6) + .25 * band(1.1, 150, 500) * np.exp(-t * 4))
t = T(1.6); f = 190 + 55 * np.sin(2 * np.pi * .9 * t) + 14 * np.cumsum(rng.standard_normal(len(t))) / SR ** .5; ph = np.cumsum(f) / SR; stick = np.maximum(0, np.sin(2 * np.pi * 11 * t + 2 * np.sin(5 * t))) ** 3
save("hinge", (2 * (ph % 1) - 1) * stick * .25 + band(1.6, 400, 2400) * (.12 + .3 * stick), .6)
a = add(np.zeros(int(SR * 1.3)), ring(1.3, [(96, 1.4), (173, .9)] + STEEL, 5.5), 0, .7); add(a, hit(.5, 60, 2500, 24), 0, 1.2); add(a, ring(.6, STEEL, 12), .11, .25); add(a, ring(.5, STEEL, 14), .19, .12); save("stop", a)
t = T(.9); flap = .35 + .65 * np.maximum(0, np.sin(2 * np.pi * (9 * t + 6 * t * t))) ** 2; save("net", band(.9, 500, 5200) * flap * np.minimum(1, t / .08) * np.exp(-t * 2.2), .7)
t = T(1.1); a = hit(1.1, 50, 420, 9) * 1.4 + band(1.1, 700, 3200) * np.exp(-t * 7) * .6; cr = np.cumsum(240 + 260 * (1 - np.exp(-t * 3))) / SR; a += .22 * np.sin(2 * np.pi * cr) * (rng.random(len(t)) > .35) * np.exp(-t * 3); save("tension", a)
a = np.zeros(int(SR * .55)); k = 0
while k < .5: add(a, hit(.03, 900, 7000, 190), k, rng.uniform(.4, 1)); k += rng.uniform(.008, .016)   # stitches opening row by row
save("payout", a + .12 * band(.55, 200, 900), .8)
a = add(np.zeros(int(SR * .9)), hit(.9, 300, 9000, 26), 0, 1.5); add(a, hit(.5, 60, 500, 14), 0, 1); add(a, band(.35, 900, 5000) * np.exp(-T(.35) * 9), .07, .3); save("snap", a, .95)
a = np.zeros(int(SR * 2.4)); [add(a, hit(.05, 1200, 6000, 120) + .5 * ring(.05, [(1900, 1), (3300, .5)], 60), x, .7) for x in np.arange(.1, .9, .075)]
add(a, band(.5, 500, 4000) * np.hanning(int(SR * .5)), 1.0, .5); add(a, ring(.4, [(880, 1), (1730, .6)], 20) + hit(.4, 300, 2500, 40), 1.6, .8); add(a, hit(.05, 900, 6000, 120), 2.0, .8); save("reload", a, .7)
t = T(2.1); w = 2 * np.pi * 118 * t; a = (.5 * np.sin(w) + .3 * np.sin(2 * w + .4) + .18 * np.sin(5 * w)) * (1 + .12 * np.sin(2 * np.pi * 7.3 * t)) + .55 * band(2.1, 700, 3600) * (.7 + .3 * np.sin(2 * np.pi * 23.6 * t)); a *= np.minimum(1, t / .07) * np.minimum(1, (2.1 - t) / .12)
add(a, hit(.05, 300, 2200, 90), 1.97, .9); save("cylinder", a, .6)   # pump, oil flow and the stop at the end of the stroke
print("SOUNDS", {f: os.path.getsize(os.path.join(OUT, f)) for f in sorted(os.listdir(OUT))})
