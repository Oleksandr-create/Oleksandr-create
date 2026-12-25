"""Synthesised, royalty-free sound design for the INCON short (48 kHz stereo WAV).

Usage: python3 sound.py out.wav
"""
import sys, wave
import numpy as np

SR, DUR = 48000, 19.0
N = int(SR * DUR)
rng = np.random.default_rng(7)
L = np.zeros(N); R = np.zeros(N)

def add(sig, t, pan=0.0, gain=1.0):
    i = int(t * SR); j = min(N, i + len(sig)); s = sig[: j - i] * gain
    L[i:j] += s * np.sqrt(0.5 * (1 - pan)); R[i:j] += s * np.sqrt(0.5 * (1 + pan))

def env(n, a, d):  # attack / decay in seconds
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / d)

def lowpass(x, cutoff):  # one-pole, cutoff may be an array
    y = np.zeros_like(x); c = np.broadcast_to(np.atleast_1d(cutoff), x.shape)
    k = 1 - np.exp(-2 * np.pi * c / SR); acc = 0.0
    for i in range(len(x)): acc += k[i] * (x[i] - acc); y[i] = acc
    return y

def whoosh(length, f0, f1, rise=0.6):
    n = int(length * SR); t = np.linspace(0, 1, n)
    noise = rng.standard_normal(n)
    cut = f0 * (f1 / f0) ** t
    bp = lowpass(noise, cut) - lowpass(noise, cut * 0.35)
    shape = np.where(t < rise, (t / rise) ** 2, ((1 - t) / (1 - rise)) ** 1.5)
    return bp * shape / (np.abs(bp).max() + 1e-9)

def thump(f=58, length=0.6):
    n = int(length * SR); t = np.arange(n) / SR
    freq = f * (1 + 1.5 * np.exp(-t * 30))
    return np.sin(2 * np.pi * np.cumsum(freq) / SR) * env(n, 0.003, 0.18)

def tick(f=2200, length=0.06):
    n = int(length * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * env(n, 0.001, 0.012)

def pop(f=520, length=0.12):
    n = int(length * SR); t = np.arange(n) / SR
    freq = f * (1 + 0.8 * np.exp(-t * 60))
    return np.sin(2 * np.pi * np.cumsum(freq) / SR) * env(n, 0.002, 0.03)

def chime(fs=(880, 1318.5, 1760), length=1.6):
    n = int(length * SR); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * t) * (0.6 ** k) for k, f in enumerate(fs))
    return s * env(n, 0.004, 0.45)

def shimmer(length=0.8, f=1600):
    n = int(length * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * (f + 900 * t / length) * t) * (np.sin(2 * np.pi * 18 * t) * 0.5 + 0.5)
    return s * np.minimum(1, t / 0.5) * np.exp(-np.maximum(0, t - 0.5) / 0.15)

# --- soft pad bed: Am - F - C - G, slow attack, quiet ---
def pad(chord, start, length, gain=0.05):
    n = int(length * SR); t = np.arange(n) / SR
    s = np.zeros(n)
    for f in chord:
        for det in (-0.6, 0.6):
            s += np.sin(2 * np.pi * (f + det) * t) + 0.25 * np.sin(2 * np.pi * 2 * (f + det) * t)
    shape = np.minimum(1, t / 0.9) * np.minimum(1, (length - t) / 0.9)
    add(s * shape / len(chord), start, gain=gain)
chords = [(220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (196.0, 261.6, 329.6), (196.0, 246.9, 293.7)]
for k in range(5):
    pad(chords[k % 4], k * 3.8, 4.6 if k < 4 else 19.0 - k * 3.8)

# --- sound design synced to picture (seconds) ---
add(whoosh(0.7, 300, 5000, 0.5), 0.05, pan=-0.6, gain=0.35)      # finish line sweeps L->R
add(whoosh(0.7, 300, 5000, 0.5), 0.35, pan=0.6, gain=0.25)
add(tick(1800), 1.15, gain=0.3)                                    # digit starts to roll
add(thump(), 1.52, gain=0.9)                                       # 2027 lands
add(whoosh(0.55, 200, 7000, 0.75), 2.15, gain=0.6)                 # red flood
for k, t in enumerate([2.75, 2.86, 2.97, 3.08, 3.19]):             # words
    add(pop(480 + 40 * k), t, pan=-0.3 + 0.15 * k, gain=0.18)
add(whoosh(0.5, 6000, 400, 0.3), 5.2, pan=-0.5, gain=0.45)         # red collapses into rail
for t in (6.15, 7.45, 8.75):                                        # check marks
    add(tick(2400), t, gain=0.4); add(pop(700), t - 0.02, gain=0.25)
add(tick(1900), 10.0, gain=0.25)
add(whoosh(0.5, 500, 6000, 0.6), 10.95, gain=0.35)                 # programme exits
add(thump(70, 0.5), 11.5, gain=0.45)                               # photo
add(shimmer(), 11.55, gain=0.12)                                   # ring draws
add(whoosh(0.6, 400, 4000, 0.6), 14.15, gain=0.35)                 # hand-off
for t in (14.85, 15.05, 15.25):
    add(pop(600), t, gain=0.15)
add(pop(420, 0.18), 15.55, gain=0.35)                              # CTA pill
add(chime(), 15.9, gain=0.22)                                      # logo

mix = np.stack([L, R], 1)
fade = np.ones(N); fade[-int(1.2 * SR):] = np.linspace(1, 0, int(1.2 * SR)) ** 2
mix *= fade[:, None]
mix *= 0.89 / np.abs(mix).max()          # peak about -1 dBFS before loudness pass
pcm = (mix * 32767).astype(np.int16)
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
