"""The soundtrack, synthesized from nothing (numpy): music bed + mechanical effects synced to the edit timeline.
   python3 audio.py  ->  out/soundtrack.wav (48 kHz stereo)"""
import os

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter

import edit

SR = 48000
LENGTHS = {"s01_open": 300, "s02_how": 720, "s03_family": 420, "s04_structure": 660, "s05_forget": 480,
           "s06_transformers": 900, "s07_memjar": 480, "s08_memrecall": 480, "s09_next": 270, "s10_outro": 240}
rng = np.random.default_rng(7)


def t_of(frame):
    return frame / edit.FPS


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def lowpass(x, fc, order=2):
    b, a = butter(order, fc / (SR / 2), "low")
    return lfilter(b, a, x)


def highpass(x, fc, order=2):
    b, a = butter(order, fc / (SR / 2), "high")
    return lfilter(b, a, x)


def bandpass(x, lo, hi, order=2):
    b, a = butter(order, [lo / (SR / 2), hi / (SR / 2)], "band")
    return lfilter(b, a, x)


def env_ad(n, attack, decay):
    t = np.arange(n) / SR
    return np.minimum(1.0, t / max(attack, 1e-4)) * np.exp(-np.maximum(0, t - attack) / max(decay, 1e-4))


def tail(sig, ms=12):
    """Ramp the last ms milliseconds to zero (no clicks at a note's end)."""
    m = min(len(sig), int(ms * SR / 1000))
    if m > 1:
        sig = sig.copy()
        sig[-m:] *= np.linspace(1, 0, m)
    return sig


def place(buf, sig, t, gain=1.0, pan=0.0):
    sig = tail(np.asarray(sig, float))
    i = int(t * SR)
    if i >= buf.shape[1] or i + len(sig) <= 0:
        return
    j0 = max(0, -i)
    sig = sig[j0:]
    i = max(0, i)
    n = min(len(sig), buf.shape[1] - i)
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    buf[0, i:i + n] += sig[:n] * gain * l * 1.414
    buf[1, i:i + n] += sig[:n] * gain * r * 1.414


# ------------------------------------------------------------------------------------------------ effects
def whoosh(dur=0.7, lo=300, hi=4000):
    """Noise whose pitch sweeps from lo to hi: fixed band-passed noise bands, crossfaded smoothly along the sweep."""
    n = int(dur * SR)
    x = rng.standard_normal(n + 2048)
    centers = np.geomspace(min(lo, hi) * 0.8, max(lo, hi) * 1.25, 9)
    bands = [bandpass(x, c / 1.35, min(SR / 2 - 200, c * 1.35))[2048:] for c in centers]
    u = np.linspace(0, 1, n)
    fc = lo * (hi / lo) ** u
    pos = np.interp(np.log(fc), np.log(centers), np.arange(len(centers)))
    out = np.zeros(n)
    for k, b in enumerate(bands):
        w = np.clip(1 - np.abs(pos - k), 0, 1)
        out += b * w
    e = np.sin(np.pi * u) ** 1.5
    return out * e * 0.8


def riser(dur=1.2):
    return whoosh(dur, 200, 6000) * np.linspace(0.2, 1.0, int(dur * SR)) * 0.6


def clank(f0=180.0, dur=0.6):
    n = int(dur * SR)
    t = np.arange(n) / SR
    parts = [(1.0, 1.0, 0.25), (2.71, 0.6, 0.18), (4.88, 0.45, 0.12), (7.3, 0.3, 0.08), (11.2, 0.2, 0.05)]
    y = sum(a * np.sin(2 * np.pi * f0 * m * t + rng.uniform(0, 6)) * np.exp(-t / d) for m, a, d in parts)
    click = highpass(rng.standard_normal(n), 2000) * np.exp(-t / 0.01) * 0.6
    return (y * 0.5 + click) * 0.8


def boom(dur=1.6, f0=58.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (1 + 1.5 * np.exp(-t / 0.05))
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.tanh(2.2 * np.sin(ph)) * np.exp(-t / 0.55)
    return y * 0.9


def hiss(dur=0.55):
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = bandpass(rng.standard_normal(n), 2500, 9000) * np.exp(-t / 0.22) * np.minimum(1, t / 0.02)
    return y * 0.5


def servo(dur=0.4, f0=320, f1=960):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 + (f1 - f0) * (t / dur) ** 0.7
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = (np.sin(ph) + 0.35 * np.sign(np.sin(ph * 2))) * np.sin(np.pi * t / dur) ** 0.6
    return lowpass(y, 3000) * 0.18


def shimmer(dur=1.2, base=1318.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = sum(np.sin(2 * np.pi * base * m * t) * np.exp(-t / (0.5 / m)) for m in (1, 1.5, 2, 3))
    return y * 0.06


def tick():
    n = int(0.03 * SR)
    t = np.arange(n) / SR
    return highpass(rng.standard_normal(n), 3000) * np.exp(-t / 0.004) * 0.25


# ------------------------------------------------------------------------------------------------ music
CHORDS = [[45, 52, 57, 60], [41, 48, 53, 57], [48, 55, 60, 64], [43, 50, 55, 59]]   # Am F C G
BPM = 100
BEAT = 60 / BPM


def saw(f, n, phase=0.0):
    t = np.arange(n) / SR
    return 2 * ((f * t + phase) % 1.0) - 1


def music(total, intensity):
    """intensity(t) -> dict(pad, bass, kick, hat, arp) gains in 0..1."""
    n = int(total * SR)
    out = np.zeros((2, n))
    bar = 4 * BEAT
    chord_len = 2 * bar
    t = np.arange(n) / SR
    # pad: per chord segment, detuned saws, low-passed, crossfaded
    pad = np.zeros((2, n))
    k = 0
    seg_t = 0.0
    while seg_t < total:
        notes = CHORDS[k % 4]
        i0, i1 = int(seg_t * SR), min(n, int((seg_t + chord_len + 0.8) * SR))
        m = i1 - i0
        for side in (0, 1):
            y = np.zeros(m)
            for note in notes:
                for d in (-7, 0, 7):
                    f = midi(note + 12) * 2 ** ((d + (3 if side else -3)) / 1200)
                    y += saw(f, m, rng.uniform(0, 1))
            y = lowpass(y, 1100) / 12
            e = np.minimum(1, np.arange(m) / (0.9 * SR)) * np.minimum(1, (m - np.arange(m)) / (0.8 * SR))
            pad[side, i0:i1] += y * e
        k += 1
        seg_t += chord_len
    # bass and drums on the beat grid
    bass = np.zeros(n)
    kick = np.zeros(n)
    hat = np.zeros(n)
    arp = np.zeros(n)
    nb = int(total / BEAT) + 1
    kick_sig = tail(boom(0.35, 48) * 0.9, 40)
    for b in range(nb):
        tb = b * BEAT
        ib = int(tb * SR)
        root = CHORDS[int(tb // chord_len) % 4][0] - 12
        m = int(BEAT * SR)
        e = env_ad(m, 0.005, 0.32)
        y = tail(np.tanh(1.6 * np.sin(2 * np.pi * midi(root) * np.arange(m) / SR)) * e, 20)
        bass[ib:ib + m] += y[:max(0, min(m, n - ib))]
        if b % 2 == 0:
            j = min(len(kick_sig), n - ib)
            if j > 0:
                kick[ib:ib + j] += kick_sig[:j]
        for h in (0, 0.5):
            ih = int((tb + h * BEAT) * SR)
            hs = tail(tick() * (1.0 if h else 0.6), 3)
            j = min(len(hs), n - ih)
            if j > 0:
                hat[ih:ih + j] += hs[:j]
        notes = CHORDS[int(tb // chord_len) % 4]
        for q in range(4):
            iq = int((tb + q * BEAT / 4) * SR)
            mq = int(BEAT / 4 * SR)
            f = midi(notes[(b * 4 + q) % 4] + 24)
            yq = tail(np.sin(2 * np.pi * f * np.arange(mq) / SR) * env_ad(mq, 0.003, 0.06), 8)
            j = min(mq, n - iq)
            if j > 0:
                arp[iq:iq + j] += yq[:j]
    g = np.array([intensity(x) for x in np.arange(0, total, 0.05)])
    gi = lambda key: np.interp(t, np.arange(len(g)) * 0.05, [d[key] for d in g])
    out += pad * gi("pad") * 0.55
    for side in (0, 1):
        out[side] += bass * gi("bass") * 0.38 + kick * gi("kick") * 0.5 + hat * gi("hat") * 0.35
        out[side] += np.roll(arp, int((0.012 if side else 0.0) * SR)) * gi("arp") * 0.12
    return out


def main():
    frames, ev = edit.timeline(LENGTHS)
    total = ev["total"] / edit.FPS + 0.5
    starts = {s["scene"]: t_of(s["start"]) for s in ev["scenes"]}
    walls = [(t_of(w["close"]), t_of(w["lock"]), t_of(w["title"]), t_of(w["open"])) for w in ev["walls"]]

    def intensity(t):
        d = dict(pad=1.0, bass=0.0, kick=0.0, hat=0.0, arp=0.0)
        if t < starts["s02_how"] - 2:
            d["pad"] = min(1.0, t / 3.0)
            d["bass"] = 0.5 if t > 3.5 else 0.0
        elif t < starts["s04_structure"] - 2:
            d.update(bass=0.8, kick=0.6, hat=0.4)
        elif t < starts["s07_memjar"] - 2:
            d.update(bass=1.0, kick=0.9, hat=0.7, arp=0.8)
        elif t < starts["s09_next"] - 2:
            d.update(bass=0.9, kick=0.7, hat=0.5, arp=0.4)
        elif t < starts["s10_outro"]:
            d.update(bass=0.6, kick=0.0, hat=0.2, arp=0.0)
        else:
            d.update(pad=1.0, bass=0.7, kick=0.0, hat=0.0, arp=0.3)
        for c, lock, title, op in walls:                                  # duck the beat under each wall hold
            if lock - 0.2 < t < op:
                d["kick"] *= 0.3
                d["hat"] *= 0.3
        return d

    mix = music(total, intensity)
    fx = np.zeros_like(mix)
    for c, lock, title, op in walls:
        place(fx, riser(1.0), c - 1.0 + 0.3, 0.5)
        place(fx, whoosh(0.6, 400, 5000), c, 0.8, -0.3)
        for k in range(5):
            place(fx, clank(150 + 40 * k, 0.5), c + 0.25 + 0.06 * k, 0.35, rng.uniform(-0.7, 0.7))
        place(fx, boom(1.8), lock, 1.0)
        place(fx, clank(110, 0.9), lock, 0.7)
        place(fx, shimmer(1.4), title, 1.0, 0.2)
        place(fx, hiss(0.6), op - 0.1, 0.7, -0.4)
        place(fx, servo(0.45), op - 0.05, 1.0, 0.4)
        place(fx, whoosh(0.7, 3000, 400), op + 0.05, 0.7, 0.3)
    s = starts["s01_open"]
    for k in range(18):                                                   # the jar's plates locking in the cold open
        place(fx, clank(rng.uniform(170, 330), 0.45), s + rng.uniform(0.9, 2.9), 0.28, rng.uniform(-0.8, 0.8))
    place(fx, whoosh(1.4, 200, 3000), s + 0.4, 0.5)
    place(fx, boom(1.6, 52), s + 3.5, 0.8)
    place(fx, shimmer(1.6, 987.8), s + 3.6, 1.3)
    s = starts["s03_family"]
    for t0 in (0.2, 3.3, 6.7):                                            # each family jar assembling
        place(fx, whoosh(0.9, 250, 3500), s + t0, 0.35)
        for k in range(8):
            place(fx, clank(rng.uniform(180, 320), 0.4), s + t0 + 0.4 + rng.uniform(0, 1.1), 0.2, rng.uniform(-0.8, 0.8))
    s = starts["s10_outro"]
    place(fx, boom(2.5, 45), s + 1.0, 0.7)
    place(fx, shimmer(2.5, 880), s + 1.0, 1.4)
    out = mix + fx
    out = highpass(out, 25)
    peak = np.max(np.abs(out))
    out = np.tanh(out / peak * 1.2) / np.tanh(1.2) * 0.89
    fade = np.ones(out.shape[1])
    m = int(1.5 * SR)
    fade[-m:] = np.linspace(1, 0, m)
    out *= fade
    os.makedirs(os.path.join(edit.HERE, "out"), exist_ok=True)
    path = os.path.join(edit.HERE, "out", "soundtrack.wav")
    wavfile.write(path, SR, (out.T * 32767).astype(np.int16))
    print(f"wrote {path}: {out.shape[1] / SR:.1f} s, walls at", [round(w[0], 1) for w in walls])


if __name__ == "__main__":
    main()
