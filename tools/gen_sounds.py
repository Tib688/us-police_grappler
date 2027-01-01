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


save("lock", mix(.8, (clip("latch_a", 120), 0, 1), (clip("metal_latch", 150, 6000, .9), .48, .35)), .8, 1.5)
save("release", mix(.9, (clip("metal_latch", 100), 0, .9), (clip("latch_b", 150), .03, .5), (decay(clip("steel_hit_b", 90, 6000, .8), 6), .09, .45)), .85, 1.6)
save("strut", mix(1.0, (decay(clip("gas_burst", 500, 9000), 3.5), 0, 1)), .6)
save("hinge", mix(1.6, (swell(clip("hinge_squeak", 250, 5000, .8, (.3, 1.9)), .1, .4), 0, 1), (swell(clip("steel_creak", 60, 1200, .8, (0, 1.6)), .1, .4), 0, .5)), .5)
save("stop", mix(1.4, (clip("steel_hit_a", 50, 9000, .62), 0, 1), (clip("steel_drop", 60, 7000, .7), .02, .5), (decay(clip("steel_hit_b", 200, 7000, .8), 5), .13, .22)), .9, 2)
save("net", mix(.95, (swell(clip("heavy_cloth", 120, 8000, 1, (0, .93)), .02, .4), 0, 1)), .65, 1.6)
save("tension", mix(1.6, (decay(clip("coupling", 45, 2600, .8), 1.5), 0, 1), (clip("heavy_cloth", 90, 2500, .7, (0, .5)), 0, .7), (swell(clip("steel_creak", 80, 2500, .9, (.1, 1.5)), .2, .6), .1, .35)), .85, 1.6)
save("payout", mix(.6, (clip("zip_b", 200, 8000, .6, (.05, .6)), 0, 1), (clip("zip_a", 200, 6000, .5, (.1, .6)), .03, .6)), .75, 1.8)
save("snap", mix(.85, (clip("whip_crack", 70, 14000, .85, (0, .78)), 0, 1), (decay(clip("coupling", 45, 900), 8), .02, .6)), .95, 2)
save("reload", mix(3.0, (clip("heavy_cloth", 150, 7000, 1, (0, .7)), 0, .5), (clip("ratchet", 200), .55, .8), (clip("latch_a", 120), 2.1, .9), (clip("latch_b", 120), 2.6, .7)), .7, 1.4)
p = swell(clip("pump_motor", 50, 5000, .9, (.1, 2.2)), .12, .15)
save("cylinder", mix(2.1, (p, 0, 1), (swell(clip("oil_hiss", 500, 4500, 1, (0, 2.0)), .2, .2), 0, .22), (clip("metal_latch", 60, 4000, .6), 1.93, .8)), .55, 1.3)   # pump, oil flow and the stop at the end of the stroke
print("SOUNDS", {f: os.path.getsize(os.path.join(OUT, f)) for f in sorted(os.listdir(OUT))})
