"""Score + sound effects + mix for the short. Everything is placed on the same timeline as the picture.
Music: sampled piano / strings / harp (fetch_samples.sh) + synthesized choir, drones, risers. SFX: synthesized; `coo` is a generated clip."""
import os, re, glob, json, subprocess, sys
import numpy as np, soundfile as sf
from scipy import signal
from scipy.linalg import solve_toeplitz
from scipy.ndimage import minimum_filter1d, uniform_filter1d
A = os.path.dirname(os.path.abspath(__file__)); SR = 48000; DUR = 54.3; N = int(DUR * SR); rng = np.random.default_rng(11)
NT = {"C": 0, "C#": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}
def mid(n): m = re.match(r"([A-G][#b]?)(-?\d)", n); return NT[m[1]] + 12 * (int(m[2]) + 1)
hz = lambda n: 440 * 2 ** ((mid(n) - 69) / 12)
def load(p, ch=1): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout, np.float32).astype(float).reshape(-1, ch).T
T = lambda d: np.arange(int(d * SR)) / SR
def bp(x, lo, hi, o=2): return signal.sosfilt(signal.butter(o, [lo, hi], "bandpass", fs=SR, output="sos"), x)
def lp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, "lowpass", fs=SR, output="sos"), x)
def hp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, "highpass", fs=SR, output="sos"), x)
noise = lambda d: rng.standard_normal(int(d * SR))
def fade(x, a=0.005, r=0.02): x = x.copy(); n1, n2 = max(1, int(a * SR)), max(1, int(r * SR)); x[..., :n1] *= np.linspace(0, 1, n1); x[..., -n2:] *= np.linspace(1, 0, n2); return x
def sweep(x, fc, q=1.2, kind="bp", B=96):  # time-varying biquad
    y = np.zeros_like(x); zi = np.zeros(2)
    for s in range(0, len(x), B):
        w = 2 * np.pi * float(np.clip(fc[min(s + B // 2, len(x) - 1)], 30, SR * .45)) / SR; al = np.sin(w) / (2 * q); c = np.cos(w); b = np.array([al, 0, -al]) if kind == "bp" else np.array([(1 - c) / 2, 1 - c, (1 - c) / 2]); a = np.array([1 + al, -2 * c, 1 - al]); y[s:s + B], zi = signal.lfilter(b / a[0], a / a[0], x[s:s + B], zi=zi)
    return y
class Bus:
    def __init__(s): s.x = np.zeros((2, N + 6 * SR))
    def add(s, y, t, g=1.0, pan=0.0):
        if y.ndim == 1: y = np.stack([y * np.sqrt((1 - pan) / 2), y * np.sqrt((1 + pan) / 2)]) * 1.414
        if not np.isfinite(y).all(): raise ValueError(f'bad signal at {t:.2f}s')
        i = int(round(t * SR)); k = max(0, -i); e = min(y.shape[1], s.x.shape[1] - i); s.x[:, i + k:i + e] += g * y[:, k:e]
def ir(length, decay, cut, seed): r = np.random.default_rng(seed); n = int(length * SR); t = np.arange(n) / SR; h = np.stack([lp(r.standard_normal(n), cut) for _ in range(2)]) * np.exp(-t / decay); p = int(.016 * SR); h = np.concatenate([np.zeros((2, p)), h], 1); return h / np.sqrt((h ** 2).sum(1, keepdims=True))
HALL, ROOM = ir(3.2, .62, 5200, 3), ir(1.1, .2, 7000, 5)
rev = lambda x, h: np.stack([signal.fftconvolve(x[c], h[c])[: x.shape[1]] for c in range(2)])
class Samp:
    def __init__(s, d, suf="", ch=1): s.f = {}; s.c = {}; s.ch = ch; [s.f.setdefault(mid(os.path.basename(p)[: -4 - len(suf)].replace("s", "#")), p) for p in glob.glob(f"{A}/samples/{d}/*.mp3") if " " not in os.path.basename(p)]
    def __call__(s, n, dur, v=1.0, att=.003, rel=.35, off=0.0, cents=0.0):
        m = mid(n) if isinstance(n, str) else n; k = min(s.f, key=lambda q: abs(q - m)); 
        if k not in s.c: y = load(s.f[k], s.ch); s.c[k] = y / (np.abs(y).max() + 1e-9)
        y = s.c[k]; r = 2 ** ((m - k + cents / 100) / 12); L = min(int((dur + rel) * SR), int((y.shape[1] - off * SR) / r) - 2); pos = off * SR + np.arange(L) * r; o = np.stack([np.interp(pos, np.arange(y.shape[1]), c) for c in y]); e = np.ones(L); a, q = int(att * SR) + 1, min(L, int(rel * SR) + 1); e[:a] *= np.linspace(0, 1, a) ** 1.2; e[-q:] *= np.linspace(1, 0, q) ** 1.6; o = o * e * v; return o if s.ch == 2 else o[0]
pno, pnl, vio, bas, cel, hrp = Samp("pno5", "v5", 2), Samp("pno8", "v8", 2), Samp("violin"), Samp("bass"), Samp("cello"), Samp("harp")
M, S = Bus(), Bus()  # music, sfx (dry); wet sends
MW, SW = Bus(), Bus()
def P(n, t, v=.5, d=1.6, hard=0): y = (pnl if hard else pno)(n, d, v, rel=.7); y = np.stack([lp(c, 5200 if not hard else 8000) for c in y]); M.add(y, t, .62); MW.add(y, t, .34)
def H(n, t, v=.5, d=1.6): y = hrp(n, d, v, rel=.5); p = rng.uniform(-.4, .4); M.add(y, t, .3, p); MW.add(y, t, .3, p)
def pad(ns, t, d, v=.3, att=.7, rel=.9, trem=0, bright=4200):
    for n in ns:
        m = mid(n); q = vio if m >= 55 else bas
        for i in range(3):
            y = q(m, d, 1, att=att * rng.uniform(.8, 1.2), rel=rel, off=.25 + .5 * i, cents=(i - 1) * 8 + rng.uniform(-3, 3)); y = lp(y, bright if m >= 55 else 2400)
            if trem: y = y * (.62 + .38 * np.sin(2 * np.pi * trem * np.arange(len(y)) / SR + i * 2))
            p = (i - 1) * .55; M.add(y, t, v * .16, p); MW.add(y, t, v * .2, p)
def lead(n, t, d, v=.4, att=.16, rel=.45): 
    for c in (-5, 5): y = lp(vio(n, d, v, att=att, rel=rel, off=.2, cents=c), 5200); M.add(y, t, .13, c / 14); MW.add(y, t, .22, c / 14)
def choir(ns, t, d, v=.2):
    for n in ns:
        f = hz(n); x = T(d + 1.2); s0 = sum(signal.sawtooth(2 * np.pi * f * (1 + .003 * k) * x + 2.2 * np.sin(2 * np.pi * 5.1 * x + k) * .25 + k) for k in (-1, 0, 1)); y = sum(g * bp(s0, a, b) for a, b, g in ((560, 860, 1), (1000, 1280, .6), (2350, 2900, .22))); e = np.clip(x / .8, 0, 1) * np.clip((d + 1.2 - x) / 1.2, 0, 1); y = y * e; p = rng.uniform(-.5, .5); M.add(y, t, v * .05, p); MW.add(y, t, v * .11, p)
def drum(t, v=1.0, f=62, d=.9): x = T(d); y = np.sin(2 * np.pi * np.cumsum(f * (1 + 1.1 * np.exp(-x / .03))) / SR) * np.exp(-x / (d * .3)) + .25 * lp(noise(d), 500) * np.exp(-x / .05); M.add(np.tanh(1.5 * y), t, .5 * v); MW.add(y, t, .22 * v)
def drone(f0, t, d, v, f1=None): x = T(d); f = np.geomspace(f0, f1 or f0, len(x)); ph = 2 * np.pi * np.cumsum(f) / SR; y = np.tanh(1.4 * (np.sin(ph) + .5 * np.sin(2.006 * ph) + .25 * np.sin(3.01 * ph))); y *= .8 + .2 * np.sin(2 * np.pi * .7 * x); M.add(fade(y, min(.6, d / 3), min(.5, d / 3)), t, .2 * v)
# ================================================================ MUSIC
arp = lambda ns, t, st, v, f=P, d=1.5: [f(n, t + i * st, v * (.88 + .24 * ((i % 4) == 0)), d) for i, n in enumerate(ns)]
# 1 town: wistful
arp(["B2", "F#3", "C#4", "D4", "F#4"], 0, .375, .5); arp(["G2", "D3", "B3", "D4", "F#4"], 1.9, .375, .5); [P(n, t, v, 1.8) for n, t, v in (("F#5", 0, .5), ("E5", .75, .34), ("D5", 1.13, .36), ("B4", 1.9, .42), ("D5", 2.65, .38), ("A5", 3.02, .42))]; pad(["B2", "F#3", "D4"], 0, 1.8, .34, .25); pad(["G2", "D3", "B3", "F#4"], 1.85, 1.85, .4, .5)
# 2 sewer: playful plucks
arp(["D3", "A3", "F#4", "A3", "D4", "A4", "F#4", "D4"], 3.76, .33, .62, H, .5); arp(["D3", "F#4", "D4", "F#4"], 3.76, .66, .36, P, .7); pad(["D3", "A3", "F#4"], 3.7, 2.6, .26)
# 3 forest: airy
arp(["C#3", "A3", "E4", "A4", "C#5", "A4", "E4", "A3"], 6.4, .3275, .46); arp(["A5", "E5", "C#6", "A5"], 6.56, .655, .36, H); pad(["C#3", "E4", "A4"], 6.35, 2.7, .34); lead("E5", 6.9, 1.9, .3, .5)
# 4 volcano: weight
[(P("B1", 9.78 + .56 * k, .7, .9, 1), P("B2", 9.78 + .56 * k, .5, .8, 1), drum(9.78 + .56 * k, .55, 58, .7)) for k in range(4)]; arp(["B2", "D3", "F#3", "B3", "D4", "F#4", "D4", "B3"], 9.4, .3, .42); pad(["B2", "F#3", "D4"], 9.0, 2.9, .46, .3); drone(61.7, 9.1, 2.8, .5)
# 5 ocean: wide and slow
arp(["G2", "D3", "G3", "B3", "F#4", "A4", "D5", "F#5"], 11.95, .4, .46, P, 2.6); pad(["G2", "D3", "B3"], 11.8, 3.3, .5, 1.0, 1.2, 0, 2200); lead("A4", 12.9, 2.1, .3, .8, .8); drone(49, 11.9, 3.2, .5)
# 6 clouds: arrival
[H(n, 15.08 + i * .055, .5, 2) for i, n in enumerate(["D4", "E4", "F#4", "A4", "B4", "D5", "E5", "F#5", "A5", "B5", "D6"])]; pad(["D3", "A3", "D4", "F#4", "A4", "D5"], 15.1, 3.2, .5, .7, .7); choir(["D4", "F#4", "A4", "D5"], 15.2, 3.0, .5); [lead(*a) for a in (("F#5", 15.75, .9, .5), ("A5", 16.7, 1.7, .55, .25, .7))]; arp(["D3", "A3", "D4", "F#4", "A4", "D5", "F#5", "A5"], 15.6, .36, .4, P, 2.4)
# 7 the carving: dread
drum(18.62, 1.1, 40, 1.8); drone(36.7, 18.6, 7.9, .9); drone(38.9, 21.4, 5.0, .45); pad(["D2", "A2"], 18.9, 5.2, .5, 1.4, 1.4, 0, 1200); pad(["Eb4"], 20.0, 4.0, .2, 1.6, 1.2, 7.5, 2600); pad(["A5"], 21.4, 3.0, .12, 1.4, 1, 9, 5000); [P(n, t, v, 3, 1) for n, t, v in (("D2", 19.2, .5), ("Bb1", 21.4, .5), ("A1", 22.95, .45), ("Eb3", 22.98, .24), ("D2", 24.4, .6), ("Eb3", 24.42, .34))]; pad(["D3", "Eb3", "A3", "Bb3", "Eb4"], 24.3, 2.0, .5, 1.6, .2, 10, 3400)
# 8 my turn: pulse, build, blast
[P(n, 26.6 + i * .47, .34, .5) for i, n in enumerate(["B2", "F#3", "B2", "F#3"])]; [drum(26.6 + i * .94 + o, .28 - .1 * (o > 0), 50, .4) for i in range(2) for o in (0, .17)]; pad(["B2", "F#3", "B3"], 26.6, 2.0, .3); 
for i in range(16): t = 28.22 + 1.88 * (i / 16) ** .92; n = ["B2", "B2", "C#3", "D3"][i % 4] if i < 8 else ["D3", "E3", "F#3", "G3"][i % 4]; y = cel(n, .13, 1, att=.006, rel=.08, off=.03); M.add(y, t, .1 + .014 * i, -.2); MW.add(y, t, .08, .2)
pad(["B2", "D4", "F#4"], 28.2, 1.85, .5, 1.5, .05, 11); drum(30.1, 1.5, 44, 2.2); [P(n, 30.1, .9, 2.4, 1) for n in ("D2", "A2", "D3", "A3", "D4")]; pad(["D3", "A3", "D4", "F#4", "A4"], 30.08, 1.7, .9, .04, 1.6); choir(["D4", "A4"], 30.1, 1.5, .6); drone(36.7, 30.1, 1.8, .8)
# 9 the first one: wonder, then the swell
pad(["D3", "A3", "F#4"], 31.4, 1.8, .34, .8, .3); [H(n, 31.6 + i * .21, .34, 1.8) for i, n in enumerate(["A4", "D5", "F#5", "A5", "D6", "A5", "F#5", "D5"])]; [P(n, t, v, 2.2) for n, t, v in (("F#4", 32.0, .4), ("A4", 32.6, .42))]
pad(["G2", "D3", "B3", "D4", "G4"], 34.2, .95, .72, .22, .5); pad(["A2", "E3", "C#4", "E4", "A4"], 35.15, .95, .72, .2, .5); [lead(*a) for a in (("B4", 34.3, .42, .6), ("D5", 34.74, .42, .6), ("G5", 35.2, .5, .7), ("F#5", 35.68, .5, .6))]; arp(["G2", "D3", "G3", "B3", "D4", "G4"], 34.3, .15, .5); arp(["A2", "E3", "A3", "C#4", "E4", "A4"], 35.2, .15, .5)
# 10 best friend: warm and moving
arp(["D3", "A3", "D4", "F#4", "A4", "D5", "A4", "F#4"], 36.1, .19, .52, P, .9); arp(["G2", "D3", "G3", "B3", "D4", "G4", "D4", "B3"], 37.62, .19, .52, P, .9); pad(["D3", "A3", "F#4"], 36.05, 1.6, .44, .2, .4); pad(["G2", "D3", "B3", "D4"], 37.6, 1.6, .44, .2, .4); [lead(*a) for a in (("A5", 36.1, .7, .55), ("F#5", 36.86, .34, .5), ("D5", 37.24, .34, .5), ("B5", 37.62, .7, .55), ("A5", 38.38, .34, .5), ("G5", 38.76, .4, .5))]; [H(n, 36.1 + i * .38, .4, .4) for i, n in enumerate(["D4", "F#4", "D4", "A4", "B3", "G4", "D4", "G4"])]
arp(["A3", "E4", "G4", "C#5"], 39.15, .39, .46, H, 1.8); [P(n, t, v, 2) for n, t, v in (("F#5", 39.15, .36), ("E5", 39.93, .32), ("D5", 40.7, .32), ("B3", 40.7, .28), ("F#4", 41.15, .26), ("C#5", 41.75, .28))]; pad(["A2", "E3"], 39.1, 1.6, .26, .4, .8)
# 11 silence ... then the change
drum(44.11, 1.5, 38, 2.0); pad(["D2", "Eb2"], 44.09, 1.9, 1.0, .02, .3, 0, 1600); pad(["Eb5", "E5", "Bb5"], 44.09, .5, .5, .01, .5, 14, 6500); drone(36.7, 44.11, 1.95, 1.1, 41); [(drum(t, .8 + .25 * i, 46, .9), pad(["D3", "Eb3", "A3"], t - .02, .16, .7 + .2 * i, .01, .15)) for i, t in enumerate((44.72, 45.02, 45.38))]; pad(["D3", "Eb3", "G#3", "A3"], 45.3, .72, .7, .5, .05, 12, 3600)
# 12 hunted
for i in range(15): t = 46.0 + i * .236; n = ["D2", "D2", "Eb2", "D2", "D2", "F2", "Eb2", "D2"][i % 8]; y = cel(n, .16, 1, att=.004, rel=.09, off=.02) + .6 * bas(n, .16, 1, att=.004, rel=.09, off=.05); M.add(y, t, .17 + .012 * i); MW.add(y, t, .1); (i % 4 == 0) and drum(t, .5 + .02 * i, 52, .5)
drone(36.7, 46, 3.6, .9); pad(["A4", "Bb4"], 47.6, 2.0, .34, 1.6, .05, 13, 4200)
x = T(1.0); g = sum(signal.sawtooth(2 * np.pi * np.cumsum(hz(n) * 2 ** (x * .9)) / SR) for n in ("D4", "Eb4", "A4", "Bb4")); M.add(lp(g, 4200) * (x / 1.0) ** 2.4, 48.6, .05); MW.add(lp(g, 4200) * x ** 2.4, 48.6, .05)
drum(49.6, 1.7, 42, 1.2); pad(["D2", "Eb2", "A2", "D3", "Eb3"], 49.58, .9, 1.1, .01, .04, 0, 2600); pad(["Eb5", "E5", "A5", "Bb5"], 49.58, .9, .6, .01, .04, 15, 7000); drone(36.7, 49.6, .9, 1.3, 31)
# 13 logo: dark theme, unresolved
[(drum(t, v, 46, 1.0), pad(["D2", "D3"], t - .01, .16, .7 * v, .01, .3)) for t, v in ((51.16, .7), (51.42, .7), (51.8, 1.15))]; drone(36.7, 51.1, 2.9, .8); [P(n, t, v, 2, 1) for n, t, v in (("D3", 51.8, .5), ("D4", 52.2, .42), ("F4", 52.5, .42), ("A4", 52.8, .44), ("Bb3", 53.25, .5), ("C#5", 53.5, .5))]; pad(["D3", "A3"], 51.8, 1.4, .4, .3, .5)
sw = pno("B2", 1.3, 1)[:, : int(.62 * SR)] + pno("F#4", 1.3, .8)[:, : int(.62 * SR)] + pno("D5", 1.3, .7)[:, : int(.62 * SR)]; M.add(fade(sw[:, ::-1], .3, .004), DUR - .62, .55)
# ================================================================ SFX
def FX(y, t, g=1.0, pan=0.0, wet=.18): S.add(y, t, g, pan); SW.add(y, t, g * wet, pan)
def whoosh(t, d=.6, a=250, b=3800, g=.5, pk=.55, pan=(-.6, .6)): x = np.linspace(0, 1, int(d * SR)); y = sweep(rng.standard_normal(len(x)), a * (b / a) ** np.sin(np.pi * x * .5 / pk).clip(0, 1), .9); e = np.where(x < pk, (x / pk) ** 2, ((1 - x) / (1 - pk)) ** 1.6); y = y * e; p = np.linspace(pan[0], pan[1], len(x)); FX(np.stack([y * np.sqrt((1 - p) / 2), y * np.sqrt((1 + p) / 2)]) * 1.4, t, g)
def thump(t, g=.6, f=70, d=.4, wet=.12): x = T(d); FX(np.tanh(2 * np.sin(2 * np.pi * np.cumsum(f * (.55 + 1.3 * np.exp(-x / .035))) / SR) * np.exp(-x / (d * .3))) + .3 * lp(noise(d), 900) * np.exp(-x / .03), t, g, 0, wet)
def bub(t, n=8, d=1.0, g=.12, lo=260, hi=900):
    for i in range(n): f = rng.uniform(lo, hi); L = rng.uniform(.04, .1); x = T(L); FX(np.sin(2 * np.pi * np.cumsum(f * (1 + 1.1 * x / L)) / SR) * np.sin(np.pi * x / L) ** .7, t + rng.uniform(0, d), g * rng.uniform(.5, 1), rng.uniform(-.5, .5), .2)
def splash(t, g=.5): d = 1.1; x = T(d); y = 1.1 * lp(noise(d), 1300) * np.exp(-x / .045) + bp(noise(d), 900, 6500) * (np.exp(-x / .2) * (1 - np.exp(-x / .012))) * .8 + hp(noise(d), 4500) * np.exp(-x / .34) * .16; FX(y, t, g * .6); thump(t, g * .5, 92, .25); bub(t + .08, 12, .55, .1 * g / .5, 500, 2100)
def chirp(t, g=.16, k=2, pan=0): [FX(sum(a * np.sin(m * 2 * np.pi * np.cumsum(f0 * (1 + .34 * np.sin(np.pi * T(.075) / .075)) - 900 * T(.075) / .075) / SR) for m, a in ((1, 1), (2, .3))) * np.sin(np.pi * T(.075) / .075), t + i * .13, g, pan, .25) for i, f0 in enumerate(rng.uniform(3100, 3900, k))]
def pop(t, g=.3, f=520): x = T(.09); FX(np.sin(2 * np.pi * np.cumsum(f * (1 + 1.4 * x / .09)) / SR) * np.exp(-x / .025), t, g)
def spark(t, n=10, d=.8, g=.07): [FX(np.sin(2 * np.pi * f * T(.5)) * np.exp(-T(.5) / .11), t + rng.uniform(0, d), g * rng.uniform(.4, 1), rng.uniform(-.7, .7), .5) for f in rng.choice([1760, 2217, 2637, 2960, 3520, 4435, 5274], n)]
def crack(t, g=.6):
    d = .9; y = np.zeros(int(d * SR)); 
    for i in range(26): p = int((0 if i < 3 else rng.exponential(.13)) * SR) + int(rng.uniform(0, .02) * SR); L = int(.03 * SR); (p + L < len(y)) and y.__setitem__(slice(p, p + L), y[p:p + L] + bp(rng.standard_normal(L), rng.uniform(500, 1500), rng.uniform(2500, 7000)) * np.exp(-np.arange(L) / SR / .005) * rng.uniform(.3, 1) * (1.6 if i < 3 else .5))
    FX(y, t, g); thump(t, g * .8, 64, .4)
def flick(t, d=.25, g=.1): x = T(d); FX(np.tanh(5 * np.sin(2 * np.pi * 120 * x) + 2 * np.sin(2 * np.pi * 240 * x)) * (rng.uniform(size=len(x) // 900 + 1).repeat(900)[: len(x)] > .45) * .5 + hp(noise(d), 5000) * .1, t, g, rng.uniform(-.5, .5))
def coo(t, r=1.0, g=.5, pan=0): y = load(f"{A}/sfx/coo.mp3")[0]; i = np.arange(int(len(y) / r) - 2) * r; FX(fade(np.interp(i, np.arange(len(y)), y), .005, .1), t, g, pan, .25)
def beast(d, f0, f1, grit=1.0, open_=1.0):  # growl/roar: slowed coo + distorted bass + breath, through a moving throat
    n = int(d * SR); x = np.arange(n) / SR; u = x / d; c = load(f"{A}/sfx/coo.mp3")[0][int(.3 * SR):int(.72 * SR)]; r = .24 * (f0 / 60) * (1 + .35 * np.sin(np.pi * np.clip(u * 1.3, 0, 1))); pos = np.cumsum(r) % (2 * len(c) - 2); pos = np.where(pos < len(c), pos, 2 * len(c) - 2 - pos); a = np.interp(pos, np.arange(len(c)), c); a /= np.abs(a).max() + 1e-9
    ph = 2 * np.pi * np.cumsum(np.geomspace(f0, f1, n) * (1 + .3 * np.exp(-x / .07)) * (1 + .03 * lp(rng.standard_normal(n), 14) * 30)) / SR; s = signal.sawtooth(ph) + .7 * signal.sawtooth(ph * 1.498 + 1) + .5 * signal.sawtooth(ph * .5); am = .55 + .45 * np.sign(np.sin(2 * np.pi * np.cumsum(27 + 9 * lp(rng.standard_normal(n), 6) * 40) / SR)); am = lp(am, 160); y = np.tanh(3 * (s * am * .8 + 1.5 * a * (.6 + .4 * am))) + .55 * grit * bp(rng.standard_normal(n), 500, 5200) * am
    F1 = 330 + 620 * open_ * np.sin(np.pi * np.clip(u * 1.15 + .05, 0, 1)) ** .8; F2 = 820 + 1000 * open_ * np.sin(np.pi * np.clip(u * 1.1, 0, 1)); y = 1.3 * sweep(y, F1, 1.5) + .85 * sweep(y, F2, 1.8) + .4 * sweep(y, F2 * 1.9, 2) + .7 * lp(y, 190); return np.tanh(1.7 * y / (np.sqrt((y ** 2).mean()) * 3 + 1e-9)) + .5 * np.sin(2 * np.pi * np.cumsum(np.geomspace(f0 * .85, f1 * .7, n)) / SR)
def gasp(t, g=.5):
    for i in range(11):
        k = rng.uniform(1.12, 1.5); d = rng.uniform(.36, .52); x = T(d); u = x / d; q = noise(d); y = sum(a * bp(q, f * k * .86, min(f * k * 1.16, 20000)) for f, a in ((720, 1), (1480, .95), (2650, .7), (4100, .4))); v = signal.sawtooth(2 * np.pi * np.cumsum(np.linspace(300, 520, len(x)) * k) / SR); y = y * 1.6 + .16 * bp(v, 600 * k, 2300 * k) * np.exp(-((u - .55) / .2) ** 2); e = np.clip(u / .16, 0, 1) ** 1.4 * (.55 + .45 * u) * np.clip((1 - u) / .1, 0, 1); FX(y * e, t + rng.uniform(0, .1), g * rng.uniform(.5, 1) * .5, rng.uniform(-.85, .85), .4)
def whisper(t, a, b, g=.3, k=1.32, pan=0):  # noise through the narrator's own vocal-tract filter, shifted up to child size
    f = 16000; v = signal.resample_poly(sf.read(f"{A}/vo/take1.wav")[0][int(a * SR):int(b * SR)], 1, 3); L, h, o = 480, 160, 18; w = np.hanning(L); out = np.zeros(len(v) + L)
    for i in range(0, len(v) - L, h):
        fr = v[i:i + L] * w; e = np.sqrt((fr ** 2).mean()); 
        if e < 1e-4: continue
        R = np.correlate(fr, fr, "full")[L - 1:L + o]; R[0] *= 1.002; c = solve_toeplitz(R[:-1], R[1:]); y = signal.lfilter([1], np.r_[1, -c], rng.standard_normal(L)); out[i:i + L] += y / (np.sqrt((y ** 2).mean()) + 1e-9) * e * w
    y = hp(signal.resample_poly(out, 3, 1), 900); i = np.arange(int(len(y) / k) - 2) * k; y = np.interp(i, np.arange(len(y)), y); FX(y / (np.abs(y).max() + 1e-9), t, g, pan, .5)
# --- 1
chirp(.35, .13, 2, .1); chirp(1.05, .1, 2, .3); bub(0, 9, 3.4, .045); pop(2.52, .32); thump(3.02, .22, 120, .2); coo(3.0, .62, .32, -.35); thump(3.52, .5, 70); whoosh(3.42, .75, 180, 5200, .62, .5, (0, 0))
# --- 2
splash(4.07, .5); chirp(4.2, .15, 3); splash(4.77, .72); chirp(4.95, .12, 2, .5); whoosh(4.98, .44, 900, 300, .2, .5, (.7, .3)); splash(5.42, .5); splash(5.63, .42); splash(6.2, .6); chirp(5.7, .13, 3); [pop(3.95 + i * .47, .06, 1300 + 300 * (i % 3)) for i in range(6)]; bub(3.9, 22, 2.5, .06); whoosh(6.18, .5, 300, 5200, .6)
# --- 3
[thump(6.55 + i * .1282, .13, 120 + 20 * (i % 2), .12, .05) for i in range(11)]; whoosh(7.95, .5, 260, 1900, .3); thump(8.6, .4, 86, .25); spark(6.5, 16, 2.3, .045); [thump(8.7 + i * .1282, .13, 120, .12, .05) for i in range(3)]; whoosh(8.8, .46, 300, 5200, .6)
# --- 4
whoosh(9.02, .8, 2600, 140, .75, .75, (0, 0)); [(thump(9.78 + i * .56, 1.05 if i == 0 else .85, 52, .55), FX(lp(noise(.35), 700) * np.exp(-T(.35) / .07), 9.78 + i * .56, .3)) for i in range(4)]; FX(fade(lp(noise(2.9), 170), .4, .4), 9.4, .5); FX(fade(beast(.75, 74, 58, .5, .8), .03, .2), 10.92, .34); FX(bp(noise(1.0), 200, 2600) * np.exp(-T(1.0) / .3), 10.95, .28); [FX(hp(noise(.02), 2500) * np.exp(-T(.02) / .003), 9.6 + rng.uniform(0, 2.2), .12, rng.uniform(-.8, .8)) for _ in range(34)]; whoosh(11.62, .5, 300, 4200, .5, .5, (0, 0))
# --- 5
splash(11.86, .8); bub(11.9, 40, 1.3, .1, 180, 700); bub(13.2, 16, 1.9, .05, 200, 700); FX(fade(lp(noise(3.3), 260), .5, .4), 11.85, .5)
x = T(2.3); u = x / 2.3; f = 150 + 130 * np.sin(np.pi * u ** 1.4) + 70 * u + 5 * np.sin(2 * np.pi * 5 * x); w = sum(a * np.sin(m * 2 * np.pi * np.cumsum(f) / SR) for m, a in ((1, 1), (2, .5), (3, .28), (4.01, .12))); FX(lp(w, 1100) * np.sin(np.pi * u) ** .8, 12.75, .2, -.2, 1.6); f2 = 420 - 170 * u; FX(lp(np.sin(2 * np.pi * np.cumsum(f2) / SR), 1200) * np.sin(np.pi * u) ** 1.5, 13.7, .06, .5, 1.6); whoosh(14.84, .7, 260, 6500, .62, .55, (0, 0))
# --- 6
[FX(lp(noise(.55), 620) * np.sin(np.pi * T(.55) / .55) ** 2, 15.5 + i * 1.1636, .34, -.1) for i in range(3)]; spark(15.3, 26, 2.8, .05); FX(fade(bp(noise(3.3), 300, 1400), 1, .8), 15.2, .06); coo(17.0, .55, .16, .2)
# --- 7
[FX(hp(noise(.02), 1800) * np.exp(-T(.02) / .004), 18.8 + rng.uniform(0, 2.8), .1, rng.choice([-.8, .8])) for _ in range(40)]; x = T(.7); FX(lp(noise(.7), 900) * np.exp(-x / .16) * (1 - np.exp(-x / .02)) + .4 * np.sin(2 * np.pi * np.cumsum(60 + 90 * x) / SR) * np.exp(-x / .25), 19.96, .6, 0, .5); spark(20.0, 6, .4, .04); whoosh(21.55, .7, 1800, 200, .55, .3); whisper(22.2, 23.6, 25.3, .2, 1.36, -.45); whisper(22.45, 20.4, 22.7, .16, 1.5, -.15); [crack(t, g) for t, g in ((24.42, .62), (25.32, .66), (25.92, .8))]; whoosh(25.95, .62, 200, 6000, .6, .85, (0, 0))
# --- 8
bub(26.5, 30, 3.2, .08); up = lambda k: k; [thump(26.66 + 1.18 * v, .2, 190, .1, .1) for v in (.2, .38, .52, .66, .82)]; [(whoosh(t, .36, 400, 2200, .26, .4, (-.5, .3)), splash(t + .46, .36), pop(t + .46, .3, 340 + 90 * i)) for i, t in enumerate((28.22, 28.6, 28.98))]
rt = np.zeros(int(1.0 * SR)); t0 = 0.0
while t0 < .97: L = int(.12 * SR); i = int(t0 * SR); x = np.arange(L) / SR; y = sum(a * np.sin(2 * np.pi * f * x + rng.uniform(0, 6)) * np.exp(-x / q) for f, a, q in ((212, 1, .05), (563, .7, .035), (1130, .5, .025), (2410, .3, .012))); e = min(len(rt), i + L); rt[i:e] += y[: e - i] * (.2 + .8 * t0); t0 += rng.uniform(.045, .075) * (1.25 - .5 * t0)
FX(rt, 29.12, .34); bub(29.1, 46, 1.0, .13, 160, 600); x = T(1.05); FX(sweep(noise(1.05), 200 * 34 ** (x / 1.05), 1.6) * (x / 1.05) ** 2.4, 29.05, .85); FX(np.sin(2 * np.pi * np.cumsum(38 + 60 * (x / 1.05) ** 2) / SR) * (x / 1.05) ** 2, 29.05, .5)
x = T(2.6); FX(np.tanh(2.4 * (np.sin(2 * np.pi * np.cumsum(30 + 78 * np.exp(-x / .16)) / SR) * np.exp(-x / .62) + .9 * sweep(noise(2.6), 6500 * np.exp(-x / .3) + 180, .7, "lp") * np.exp(-x / .42))), 30.1, 1.05, 0, .5); FX(bp(noise(1.9), 1500, 7000) * np.exp(-T(1.9) / .6) * (.6 + .4 * np.sin(2 * np.pi * 21 * T(1.9))), 30.14, .16); spark(30.3, 34, 1.5, .07); FX(fade(np.tanh(2 * np.sin(2 * np.pi * 55 * T(1.8))) * (.7 + .3 * np.sin(2 * np.pi * 8 * T(1.8))), .05, .8), 30.15, .16)
# --- 9
bub(31.4, 30, 1.9, .08, 200, 800); spark(32.34, 9, .3, .08); coo(32.72, 1.25, .34); gasp(33.28, .95); whoosh(33.84, .5, 400, 2600, .36, .7, (.6, -.1)); thump(34.3, .42, 120, .22); pop(34.31, .28, 420); spark(34.32, 20, .9, .06); coo(34.62, 1.12, .46); coo(35.4, 1.32, .26, .1)
# --- 10
[thump(36.12 + i * .185, .13, 150 + 30 * (i % 2), .1, .05) for i in range(8)]; [pop(36.2 + i * .44, .16, 620) for i in range(4)]; coo(36.55, 1.3, .34, .3); chirp(36.9, .09, 2, -.6); whoosh(37.45, .42, 300, 5200, .42); whoosh(37.62, .5, 500, 2400, .2); thump(38.29, .3, 130, .2); coo(38.3, 1.4, .4); whoosh(38.56, .5, 500, 2400, .24); chirp(38.05, .12, 1, .5); FX(np.sin(2 * np.pi * np.cumsum(np.linspace(520, 300, int(.22 * SR))) / SR) * np.sin(np.pi * T(.22) / .22), 38.75, .06, .5); whoosh(38.98, .42, 300, 5000, .4)
for t in (39.5, 40.45, 41.4): x = T(.75); FX(bp(noise(.75), 240, 1100) * np.sin(np.pi * x / .75) ** 1.6 * (.5 + .5 * np.sin(2 * np.pi * 24 * x)), t, .13, -.15)
# --- 11: crickets fade into nothing
x = T(2.0); cr = sum(np.sin(2 * np.pi * f * x) * (np.sin(2 * np.pi * r * x + p).clip(0) ** 3) * (np.sin(2 * np.pi * q * x + p) > 0) for f, r, q, p in ((4350, 38, 1.7, 0), (4720, 43, 1.3, 2))); FX(fade(cr, .6, .8), 40.75, .035, .3); thump(42.52, .16, 95, .2)
x = T(1.3); FX(np.tanh(3 * np.sin(2 * np.pi * np.cumsum(34 + 90 * np.exp(-x / .09)) / SR) * np.exp(-x / .4)), 44.11, .9, 0, .4); FX(sweep(noise(.6), np.linspace(5200, 900, int(.6 * SR)), 3) * np.exp(-T(.6) / .16), 44.11, .5); [(crack(t, .42 + .1 * i), whoosh(t - .06, .34, 200, 1500, .34, .3, (0, 0))) for i, t in enumerate((44.72, 45.02, 45.38))]; FX(fade(beast(1.45, 46, 40, .5, .35), .3, .15), 44.6, .4, .15); 
# --- 12
gasp_one = lambda t, g: FX(bp(noise(.3), 900, 4200) * np.clip(T(.3) / .05, 0, 1) * np.clip((.3 - T(.3)) / .05, 0, 1), t, g, -.3); gasp_one(45.84, .3); gasp_one(46.9, .16); [flick(t, d) for t, d in ((46.15, .3), (46.6, .2), (46.95, .34), (47.4, .2), (47.8, .3), (48.3, .24), (48.75, .3), (49.15, .3))]; [thump(t, .85, 46, .6) for t in (46.75, 47.35, 47.98, 48.62)]; FX(fade(beast(1.2, 50, 44, .7, .3), .2, .3), 47.62, .3); x = T(.72); FX(bp(noise(.72), 260, 2200) * (x / .72) ** 1.6 * (.7 + .3 * np.sin(2 * np.pi * 31 * x)), 48.86, .5)
FX(fade(beast(1.5, 78, 47, 1.0, 1.0), .015, .5)[: int(1.5 * SR)], 49.58, .95, 0, .35); FX(fade(beast(1.4, 118, 66, .8, 1.0), .02, .5), 49.6, .34, -.3, .3); thump(49.6, 1.0, 44, .9); [FX(hp(noise(.05), 3000) * np.exp(-T(.05) / .012), 49.72 + rng.uniform(0, .55), .2, rng.uniform(-.8, .8)) for _ in range(16)]
# --- 13
bub(50.8, 26, 2.9, .06, 180, 600); [(thump(t, .5, 100, .2), spark(t, 2, .1, .06)) for t in (51.18, 51.24, 51.3, 51.36, 51.44, 51.58, 51.64, 51.7, 51.76)]; thump(51.82, .8, 54, .5); x = T(.8); FX(lp(noise(.8), 1100) * np.exp(-x / .2) * (1 - np.exp(-x / .05)), 52.18, .4, 0, .5); FX(np.tanh(2 * np.sin(2 * np.pi * np.cumsum(40 + 60 * np.exp(-x / .1)) / SR) * np.exp(-x / .3)), 53.32, .55); FX(fade(beast(.7, 50, 44, .6, .3), .1, .2), 53.32, .26); whoosh(53.72, .6, 220, 6500, .5, .92, (0, 0))
# ================================================================ MIX
def cut(x, t0, t1, r=.02, up=.01): e = np.ones(x.shape[1]); a, b = int(t0 * SR), int(t1 * SR); q = int(r * SR); e[a:a + q] = np.linspace(1, 0, q); e[a + q:b] = 0; k = int(up * SR); e[b:b + k] = np.linspace(0, 1, k); return x * e
mus = M.x + rev(MW.x, HALL) * .9; k = int(2.5 * SR); mus[:, :k] += mus[:, N:N + k] * np.linspace(1, 0, k)  # the tail wraps round the loop point
mus = cut(cut(mus[:, :N], 42.38, 44.08, .22, .01), 50.52, 51.05, .5, .05); fx = (S.x + rev(SW.x, ROOM) * .7 + rev(SW.x, HALL) * .35)[:, :N]; fx = cut(fx, 42.75, 43.98, .25, .05)
vo = sf.read(f"{A}/vo.wav")[0]; vo = np.pad(vo, (0, max(0, N - len(vo))))[:N]; V = np.stack([vo, vo]); V = V + .05 * rev(V, ROOM) + .035 * rev(V, HALL)
env = np.sqrt(uniform_filter1d(vo ** 2, int(.05 * SR)).clip(0)); act = np.clip(env / .05, 0, 1); act = np.maximum.reduce([np.roll(act, int(s * SR)) for s in (-.12, -.06, 0, .06, .12, .2)]); act = uniform_filter1d(act, int(.16 * SR)); dk = lambda db: 10 ** (-db * act / 20)
rms = lambda x, m: np.sqrt((x[:, m] ** 2).mean()); sp = env > .03; V *= .145 / rms(V, sp); mus *= .062 / rms(mus, np.ones(N, bool)); pk = np.sort(np.abs(fx).max(0))[int(.9995 * N)]; fx *= .62 / pk; fe = np.sqrt(uniform_filter1d((fx ** 2).mean(0), int(.06 * SR)).clip(1e-12)); fx *= np.clip((.085 / np.maximum(fe, .004)) ** .45, .82, 2.5)  # lift the small effects, hold the big ones
mix = V + mus * dk(6.5) + fx * dk(4.0); mix = np.stack([hp(c, 28) for c in mix])
def lufs(p): r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", p, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr; r = r[r.rfind("Summary:"):]; return float(re.search(r"I:\s+(-?[\d.]+)", r)[1]), float(re.search(r"Peak:\s+(-?[\d.]+)", r)[1])
def limit(x, c=10 ** (-2.6 / 20)): o = signal.resample_poly(x, 4, 1, axis=1); p = np.abs(o).max(0).reshape(-1, 4).max(1)[: x.shape[1]]; L = int(.005 * SR) | 1; g = uniform_filter1d(minimum_filter1d(np.minimum(1, c / np.maximum(p, 1e-9)), L), L); return x * minimum_filter1d(g, 3)
g = 1.0; out = f"{A}/mix.wav"
for _ in range(7):
    y = limit(np.tanh(mix * g * .9) / .9); sf.write(out, y.T.astype(np.float32), SR, subtype="PCM_24"); I, tp = lufs(out)
    if abs(I + 14) < .08: break
    g *= 10 ** ((-14 - I) / 20)
for n, x in (("music", mus), ("sfx", fx), ("voice", V)): sf.write(f"{A}/stem_{n}.wav", (x * g).T.astype(np.float32), SR, subtype="PCM_16")
print(f"mix {I:.1f} LUFS, true peak {tp:.1f} dBTP, {y.shape[1] / SR:.2f}s"); db = lambda v: 20 * np.log10(v + 1e-9)
for a, b, l in ((0, 3.7, "town"), (3.8, 6.4, "sewer"), (9.5, 11.8, "volcano"), (15.5, 18.5, "clouds"), (19, 26, "carving"), (30.1, 31, "blast"), (34.3, 36, "hug"), (36.2, 38.6, "friends"), (42.8, 43.4, "SILENCE"), (44.1, 44.5, "eyes"), (49.6, 50.4, "roar"), (50.7, 51.0, "black")): m = slice(int(a * SR), int(b * SR)); print(f"{l:8s} voice {db(rms(V * g, m)):6.1f}  music {db(rms(mus * dk(6.5) * g, m)):6.1f}  sfx {db(rms(fx * dk(4) * g, m)):6.1f}")
