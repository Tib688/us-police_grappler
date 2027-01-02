"""Builds all sounds of the mod from real recordings (short CC0 excerpts in tools/sfx_src, sources in docs/SOUND_SOURCES.md).
Run: blender -b --python tools/gen_sounds.py      (Blender brings numpy; needs ffmpeg)"""
import numpy as np, os, subprocess, wave, tempfile
SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "vehicles", "common", "usgrappler_tib688", "sounds")


def clip(name, lo=40, hi=15000, speed=1.0, cut=None, fade=.02):
    """One excerpt: band limited, optionally slower/deeper (speed < 1), peak 1, soft ends."""
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(HERE, "sfx_src", name + ".flac"), "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"], check=True, capture_output=True).stdout
    a = np.frombuffer(raw, "<i2").astype(float)
    a = np.interp(np.arange(0, len(a) - 1, speed), np.arange(len(a)), a)
    if cut: a = a[int(cut[0] * SR):int(cut[1] * SR)]
    f = np.fft.rfft(a); k = np.fft.rfftfreq(len(a), 1 / SR); a = np.fft.irfft(f / (1 + (lo / (k + 1e-3)) ** 4) / (1 + (k / hi) ** 4), len(a))
    a /= np.abs(a).max(); n = int(fade * SR); m = min(60, n); a[:m] *= np.linspace(0, 1, m); a[-n:] *= np.linspace(1, 0, n)
    return a


def mix(length, *parts):
    """Parts are (clip, start in s, gain)."""
    out = np.zeros(int(SR * length))
    for a, at, g in parts:
        i = int(at * SR); n = min(len(a), len(out) - i); out[i:i + n] += a[:n] * g
    return out


def decay(a, k): return a * np.exp(-np.arange(len(a)) / SR * k)


def swell(a, up, down): n = len(a); t = np.arange(n) / SR; return a * np.minimum(1, t / up) * np.minimum(1, (n / SR - t) / down)


def save(name, a, peak=.85, drive=1.0):
    """drive > 1 rounds off single spikes, so the body of the sound is louder at the same peak."""
    os.makedirs(OUT, exist_ok=True); a = np.tanh(a / np.abs(a).max() * drive); a = a / np.abs(a).max() * peak; a[-300:] *= np.linspace(1, 0, 300)
    w = os.path.join(tempfile.gettempdir(), f"ug_{name}.wav")
    with wave.open(w, "wb") as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((a * 32767).astype("<i2").tobytes())
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", w, "-c:a", "libvorbis", "-q:a", "6", os.path.join(OUT, f"{name}.ogg")], check=True); os.remove(w)


# No excerpt may hold a voice or a vowel-like tone: tools/check_sounds.py measures it and fails. Nothing is played much slower than it was
# recorded, because that turns cloth and squeaks into something that sounds like speech (the net sound of 2.3 did).
save("lock", mix(.75, (clip("click_a", 150), 0, 1), (clip("case_latch", 180), .16, .55)), .75, 1.5)
save("release", mix(.9, (clip("click_b", 130), 0, .8), (clip("cabinet_latch", 130), .035, 1), (clip("click_a", 200), .19, .35)), .85, 1.6)
save("strut", mix(1.3, (decay(swell(clip("air", 900, 9000), .03, .5), 2.6), 0, 1)), .38)      # gas springs: a soft damped hiss, no burst
save("hinge", mix(1.5, (swell(clip("scrape", 300, 7000), .15, .5), 0, 1), (clip("chain", 400, 9000), .1, .35), (clip("chain", 400, 9000, 1.1), .75, .25)), .38)
save("stop", mix(1.3, (clip("steel_hit_a", 60, 10000, .94), 0, 1), (clip("steel_hit_b", 90, 8000), .012, .6), (clip("chain", 350, 9000), .09, .35), (clip("click_a", 200), .30, .18)), .9, 2)
save("net", mix(1.0, (clip("cloth", 260, 9000), 0, 1), (clip("canvas_a", 260, 9000), .05, .6), (clip("canvas_b", 300, 9000, 1.05), .22, .5)), .6, 1.5)
save("tension", mix(1.5, (decay(clip("coupling", 60, 3000), 2.2), 0, 1), (clip("canvas_b", 260, 6000), 0, .8), (clip("chain", 350, 8000), .05, .3)), .85, 1.6)
save("payout", mix(.6, (clip("zip_b", 250, 9000, .8, (.03, .6)), 0, 1), (clip("zip_a", 250, 9000, .8, (.05, .5)), .05, .6)), .75, 1.8)
save("snap", mix(.85, (clip("whip_crack", 90, 14000, 1, (0, .8)), 0, 1), (decay(clip("steel_hit_b", 90, 3000), 9), .015, .5)), .95, 2)
save("reload", mix(3.0, (clip("canvas_a", 260, 8000), 0, .55), (clip("ratchet", 200), .75, .8), (clip("case_latch", 150), 2.2, .9), (clip("click_b", 150), 2.6, .7)), .7, 1.4)
p = swell(clip("pump_motor", 60, 5000, 1, (.1, 2.2)), .12, .15)
save("cylinder", mix(2.1, (p, 0, 1), (swell(clip("oil_hiss", 600, 5500, 1, (0, 2.0)), .2, .2), 0, .25), (clip("steel_hit_b", 150, 5000), 1.9, .45)), .5, 1.3)   # pump, oil flow and the stop at the end of the stroke
print("SOUNDS", {f: os.path.getsize(os.path.join(OUT, f)) for f in sorted(os.listdir(OUT))})
