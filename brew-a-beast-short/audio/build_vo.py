"""Place the narration phrases on the film's timeline (speed untouched) and export word timings for the captions."""
import json, os, numpy as np, soundfile as sf
from scipy import signal
HERE = os.path.dirname(os.path.abspath(__file__)); SR = 48000; DUR = 54.3
x, sr = sf.read(f"{HERE}/vo/take1.wav"); assert sr == SR
# (voice onset in take, voice end in take, onset in film)
PH = [(0.12, 3.43, 0.18), (4.38, 6.12, 4.12), (6.67, 8.44, 6.72), (8.94, 10.88, 9.42), (11.41, 13.74, 12.25), (14.55, 16.69, 15.55),
      (18.09, 19.77, 19.20), (20.44, 21.27, 21.40), (22.05, 22.67, 22.95), (23.63, 25.25, 24.40), (26.36, 27.69, 26.85),
      (28.73, 29.50, 32.10), (30.21, 31.35, 33.95), (32.29, 34.34, 36.40), (35.35, 36.62, 41.05), (37.18, 38.26, 43.45),
      (38.98, 42.16, 46.20), (43.08, 44.97, 51.05), (45.48, 45.98, 53.25)]
hp = lambda y, f: signal.sosfilt(signal.butter(2, f, "highpass", fs=SR, output="sos"), y)
def shelf(y, f0, g):  # gentle low warmth / air
    A = 10 ** (g / 40); w = 2 * np.pi * f0 / SR; al = np.sin(w) / 2 * np.sqrt(2); c = np.cos(w); s = 2 * np.sqrt(A) * al
    b = np.array([A*((A+1)-(A-1)*c+s), 2*A*((A-1)-(A+1)*c), A*((A+1)-(A-1)*c-s)]); a = np.array([(A+1)+(A-1)*c+s, -2*((A-1)+(A+1)*c), (A+1)+(A-1)*c-s])
    return signal.lfilter(b / a[0], a / a[0], y)
v = shelf(hp(x, 62), 170, 1.6)
# slow leveller: evens the takes without pumping
env = np.sqrt(signal.sosfiltfilt(signal.butter(1, 4, "lowpass", fs=SR, output="sos"), v ** 2).clip(1e-9)); tgt = 0.13
v = v * np.clip((tgt / np.maximum(env, 0.02)) ** 0.42, 0.7, 1.9)
out = np.zeros(int(DUR * SR) + SR)
for a, b, f in PH:
    pre, post = 0.07, 0.26; i0, i1 = int(max(0, a - pre) * SR), int(min(len(v) / SR, b + post) * SR); seg = v[i0:i1].copy()
    n1, n2 = int((a - i0 / SR) * SR * 0.9) + 1, int(post * 0.85 * SR); seg[:n1] *= np.linspace(0, 1, n1) ** 2; seg[-n2:] *= np.linspace(1, 0, n2) ** 1.5
    o = int(round((f - (a - i0 / SR)) * SR)); s = max(0, -o); out[o + s:o + len(seg)] += seg[s:]
out = out[: int(DUR * SR)]; out /= np.abs(out).max() / 0.8
sf.write(f"{HERE}/vo.wav", out.astype(np.float32), SR, subtype="PCM_24")
W = json.load(open(f"{HERE}/vo/words.json")); words = []
for w in W:
    for a, b, f in PH:
        if a - 0.25 <= w["start"] <= b + 0.05: words.append([w["text"], round(w["start"] - a + f, 3), round(min(w["end"], b + 0.05) - a + f, 3)]); break
    else: print("unplaced", w)
json.dump({"dur": DUR, "words": words, "phrases": [[f, round(f + b - a, 3)] for a, b, f in PH]}, open(f"{HERE}/timing.json", "w"), indent=0)
print(len(words), "words;", " | ".join(f"{t}@{s}" for t, s, _ in words))
