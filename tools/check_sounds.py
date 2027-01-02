"""Measures every sound and every excerpt for voice-like parts: voiced frames (a clear pitch from 80 to 350 Hz) and steady tones from
150 to 1400 Hz. Run: blender -b --python tools/check_sounds.py      (Blender brings numpy; needs ffmpeg)"""
import numpy as np, os, subprocess, sys
SR, HERE = 22050, os.path.dirname(os.path.abspath(__file__))
LIMIT = .07                             # s in one piece. A spoken vowel lasts about 0.1 s or more


def frames(a, n, h=256): return np.stack([a[i:i + n] for i in range(0, max(1, len(a) - n), h)])


def longest(flags):
    best = run = 0
    for f in flags: run = run + 1 if f else 0; best = max(best, run)
    return best * 256 / SR


def measure(path):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"], check=True, capture_output=True).stdout
    a = np.frombuffer(raw, "<i2") / 32768.; a = np.pad(a, (0, 2048))
    f = frames(a, 1024); f = f - f.mean(1, keepdims=True); w = np.hanning(1024); e = np.sqrt((f ** 2).mean(1)); on = e > e.max() * .08
    ac, wc = (np.fft.irfft(np.abs(np.fft.rfft(x, 2048)) ** 2) for x in (f * w, w)); lo, hi = SR // 350, SR // 80
    voiced = (ac[:, lo:hi] / (ac[:, :1] + 1e-12) / (wc[lo:hi] / wc[0])).max(1) > .55
    g = frames(a, 2048); s = 20 * np.log10(np.abs(np.fft.rfft(g * np.hanning(2048))) + 1e-9); k = np.fft.rfftfreq(2048, 1 / SR); s = s[:, (k > 150) & (k < 1400)]
    e2 = np.sqrt((g ** 2).mean(1)); tone = (s.max(1) - np.median(s, 1) > 24) & (e2 > e2.max() * .1)
    return longest(voiced & on), longest(tone)


bad = 0
for d in ("sfx_src", "../vehicles/common/usgrappler_tib688/sounds"):
    d = os.path.join(HERE, d)
    for n in sorted(os.listdir(d)):
        v, t = measure(os.path.join(d, n)); fail = max(v, t) > LIMIT; bad += fail
        print(f"{'FAIL' if fail else 'ok  '} {n:20s} voiced {v:.2f} s  tone {t:.2f} s")
print("SOUND CHECK", "FAIL" if bad else "PASS")
sys.exit(bool(bad))
