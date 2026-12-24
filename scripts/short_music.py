"""ショート動画の音楽と効果音を計算で作る(素材は使わない)。拍は scripts/short.py と同じ 96 BPM、全体 54 拍 = 33.75 秒。

  /Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 scripts/short_music.py 出力.wav
"""
import sys
import wave

import numpy as np

SR = 48000
BT = 0.625                       # 1 拍の秒
TOTAL = 54 * BT
N = int(TOTAL * SR)
rng = np.random.default_rng(5)
NAMES = {"C": 0, "C#": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "Bb": 10, "B": 11}


def hz(n):
    return 440.0 * 2 ** ((NAMES[n[:-1]] + 12 * (int(n[-1]) + 1) - 69) / 12)


def bus():
    return np.zeros((N + SR * 4, 2))


def add(b, beat, x, gain=1.0, pan=0.0):
    i = int(round(beat * BT * SR))
    if i < 0:
        x, i = x[-i:], 0
    x = x[: len(b) - i]
    a = (pan + 1) * np.pi / 4
    if x.ndim == 1:
        x = np.stack([x * np.cos(a) * 1.414, x * np.sin(a) * 1.414], 1)
    b[i:i + len(x)] += x * gain


def band(x, lo, hi):
    """周波数の範囲だけ残す(端はなだらか)。"""
    F = np.fft.rfft(x, axis=0)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = 1 / (1 + (f / hi) ** 6) * (1 - 1 / (1 + (f / max(lo, 1e-3)) ** 6))
    return np.fft.irfft(F * (g if x.ndim == 1 else g[:, None]), len(x), axis=0)


def env(n, a, r, curve=1.0):
    """立ち上がり a 秒、終わり r 秒。"""
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) ** curve * np.clip((n / SR - t) / max(r, 1e-4), 0, 1)
    return e


def strings(f, beats, bright=9.0, a=0.35, r=0.6, voices=5):
    """弦の合奏: 少しずつ音の高さをずらした、倍音の多い音を重ねる。"""
    n = int((beats * BT + r) * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    for v in range(voices):
        d = 2 ** (((v - (voices - 1) / 2) * 5.5 + rng.normal(0, 1.2)) / 1200)
        ph = 2 * np.pi * (f * d * t + 0.0028 * f * np.sin(2 * np.pi * (5.1 + 0.3 * v) * t + v) / 5.1) + rng.random() * 6.28
        x = np.zeros(n)
        for h in range(1, 26):
            if f * h > 9000:
                break
            x += np.sin(h * ph + h * h * 0.7 * v) / h * np.exp(-h / bright)
        p = (v / (voices - 1) * 2 - 1) * 0.8
        out[:, 0] += x * (1 - p) / 2; out[:, 1] += x * (1 + p) / 2
    return out * env(n, a, r)[:, None] / voices


def spic(f, dur=0.26, bright=7.0):
    """短く刻む弦。"""
    n = int(dur * SR); t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * d * h * t + h) / h * np.exp(-h / bright) * np.exp(-t * (7 + h * 1.6)) for d in (0.997, 1.0, 1.004) for h in range(1, 18) if f * h < 10000)
    return x * np.minimum(1, t / 0.006) * np.clip((dur - t) / 0.03, 0, 1) / 3


def brass(f, beats, a=0.07, r=0.18, power=1.0):
    n = int((beats * BT + r) * SR); t = np.arange(n) / SR
    e = np.minimum(1, t / a) * np.clip((n / SR - t) / r, 0, 1)
    b = 2.2 + 5.5 * power * e * (0.75 + 0.25 * np.exp(-t * 3))
    vib = 0.004 * f * np.clip(t - 0.25, 0, 0.4) / 0.4 * np.sin(2 * np.pi * 5.2 * t) / 5.2
    x = np.zeros(n)
    for d in (0.9965, 1.0, 1.0035):
        ph = 2 * np.pi * (f * d * t + vib)
        for h in range(1, 20):
            if f * h > 11000:
                break
            x += np.sin(h * ph + d * 900 * h) / h ** 0.75 * np.exp(-h / b)
    return x * e / 3


def piano(f, dur=2.6, g=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    x = np.zeros(n)
    for h in range(1, 14):
        fh = f * h * np.sqrt(1 + 0.0004 * h * h)
        if fh > 12000:
            break
        x += np.sin(2 * np.pi * fh * t + h) / h ** 1.25 * np.exp(-t * (1.1 + 0.55 * h) * (f / 440) ** 0.4)
    return x * np.minimum(1, t / 0.003) * np.clip((dur - t) / 0.3, 0, 1) * g


def taiko(big=1.0):
    n = int(1.6 * SR); t = np.arange(n) / SR
    f = 46 + 70 * np.exp(-t * 22)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * (4.2 / big))
    x += 0.45 * np.sin(2 * np.pi * np.cumsum(f * 1.62) / SR) * np.exp(-t * 11)
    x += 0.5 * band(rng.normal(0, 1, n), 90, 1600) * np.exp(-t * 42)
    return np.tanh(x * 1.6)


def boom():
    n = int(4.0 * SR); t = np.arange(n) / SR
    f = 30 + 34 * np.exp(-t * 5)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.25)
    x += 0.9 * band(rng.normal(0, 1, n), 25, 420) * np.exp(-t * 4.5)
    return np.tanh(x * 1.5)


def noise(sec, lo, hi):
    x = band(rng.normal(0, 1, (int(sec * SR), 2)), lo, hi)
    return x / (np.abs(x).max() + 1e-9)


def swell(beats, lo=250, hi=7000, p=2.6):
    """だんだん大きく、明るくなる風の音。"""
    sec = beats * BT; n = int(sec * SR); u = (np.arange(n) / n)[:, None]
    a, b = noise(sec, lo, hi * 0.35)[:n], noise(sec, hi * 0.3, hi)[:n]
    return (a * u ** p + b * u ** (p * 1.8) * 0.8) * np.clip((1 - u) * sec / 0.03, 0, 1)


def reverb(x, sec=2.8, pre=0.02, bright=5200):
    n = int(sec * SR); t = np.arange(n) / SR
    ir = band(rng.normal(0, 1, (n, 2)), 160, bright) * np.exp(-t * 6.9 / sec)[:, None]
    ir /= np.sqrt((ir ** 2).sum(0))
    m = len(x) + n
    y = np.fft.irfft(np.fft.rfft(x, m, axis=0) * np.fft.rfft(ir, m, axis=0), m, axis=0)
    k = int(pre * SR)
    return np.concatenate([np.zeros((k, 2)), y])[: len(x)]


dry, wet, drums, sfx = bus(), bus(), bus(), bus()     # wet に入れた音は残響を多く付ける

# ---------------------------------------------------------------- 和音(3 拍ごと): 始まりの拍 → (低音, 上の音)
CH = {"Dm": ("D2", ["D3", "A3", "D4", "F4"]), "Bb": ("Bb1", ["D3", "F3", "Bb3", "D4"]), "F": ("F2", ["C3", "A3", "C4", "F4"]), "C": ("C2", ["C3", "G3", "C4", "E4"]),
      "Gm": ("G1", ["D3", "G3", "Bb3", "D4"]), "A": ("A1", ["E3", "A3", "D4", "E4"]), "D": ("D2", ["D3", "A3", "D4", "F#4", "A4"])}
SEQ = [(12, "Dm"), (15, "Bb"), (18, "F"), (21, "C"), (24, "Dm"), (27, "Bb"), (30, "Gm"), (33, "A"), (42, "Bb"), (45, "C"), (48, "Dm"), (51, "D")]
for b, c in SEQ:
    lo, up = CH[c]
    full = b < 24 or b >= 42
    g = 0.16 if full else 0.10
    d = 3.0
    for k, nn in enumerate(up):
        add(wet, b, strings(hz(nn), d, bright=9 if full else 5, a=0.10 if full else 0.45), g)
    add(dry, b, strings(hz(lo), d, bright=6, a=0.06 if full else 0.4, voices=3), 0.30 if full else 0.2)
    if full:
        add(wet, b, brass(hz(lo) * 2, d - 0.2, power=0.7), 0.13)
        for k in range(6 if c != "D" else 0):                                   # 8 分の刻み
            nn = [up[0], up[2], up[1], up[3], up[1], up[2]][k]
            add(dry, b + k * 0.5, spic(hz(nn) * 2), 0.17, 0.35 if k % 2 else -0.35)
            add(dry, b + k * 0.5 + 0.25, spic(hz(nn), bright=5), 0.10, -0.2)
    else:
        for k in range(6):                                                       # 静かな所はピアノの分散和音
            nn = [up[0], up[1], up[2], up[3], up[2], up[1]][k]
            add(wet, b + k * 0.5, piano(hz(nn) * 2, g=0.8), 0.10, -0.3 + 0.12 * k)

# ---------------------------------------------------------------- 旋律
MEL = {12: [("A4", 1), ("D5", 1), ("E5", .5), ("F5", .5)], 15: [("F5", 1.5), ("E5", .5), ("D5", 1)], 18: [("C5", 1), ("F5", 1), ("G5", .5), ("A5", .5)], 21: [("G5", 2), ("E5", 1)],
       42: [("D5", 1), ("F5", 1), ("Bb5", 1)], 45: [("G5", 1.5), ("A5", .5), ("C6", 1)], 48: [("A5", 1.5), ("G5", .5), ("A5", 1)], 51: [("D6", 2.6)]}
for b, seq in MEL.items():
    p = b
    for nn, d in seq:
        f = hz(nn)
        add(wet, p, brass(f / 2, d * 0.96, power=1.0), 0.20, -0.12)
        add(wet, p, strings(f, d, bright=8, a=0.06, r=0.25), 0.22)
        if b >= 42:
            add(wet, p, brass(f, d * 0.96, power=0.8), 0.10, 0.2)
        p += d
for b, seq in {24: [("A5", 1.5), ("F5", .5), ("D5", 1)], 27: [("F5", 1.5), ("E5", .5), ("D5", 1)], 30: [("Bb4", 1), ("D5", 1), ("G5", 1)], 33: [("A5", 3)]}.items():
    p = b
    for nn, d in seq:
        add(wet, p, piano(hz(nn), 3.0), 0.26, 0.1)
        p += d

# ---------------------------------------------------------------- 1. 組み上がる(0〜12 拍)
for b, d, nn in ((0, 12, "D2"), (0, 12, "D1"), (4, 8, "A2"), (8, 4, "D3")):
    add(wet, b, strings(hz(nn), d, bright=5, a=1.6 if b == 0 else 0.8, r=0.1, voices=3), 0.22)
for k in range(24):                                                              # 時計のような 8 分の刻み。だんだん大きく
    b = k * 0.5
    add(dry, b, spic(hz(["D3", "A3", "D4", "A3", "F3", "A3"][k % 6]), bright=3 + k * 0.2), 0.10 + 0.007 * k, 0.4 if k % 2 else -0.4)
    if k >= 16:
        add(dry, b + 0.25, spic(hz("D4"), bright=5), 0.07 + 0.006 * (k - 16))
for b, g in ((2.0, 0.55), (3.0, 0.65), (3.5, 0.6), (4.0, 0.75), (6.5, 0.7), (7.0, 0.5), (10.0, 0.7), (10.5, 0.45), (11.0, 0.55), (11.25, 0.5), (11.5, 0.6), (11.75, 0.7)):
    add(drums, b, taiko(1.1), g)                                                 # スタンド・上の階・記者席・照明塔が着く所
add(drums, 8.0, boom(), 1.0); add(drums, 8.0, taiko(1.6), 0.9)                   # 屋根が載る
add(sfx, 0.4, noise(3.8 * BT, 28, 150) * env(int(3.8 * BT * SR), 0.6, 0.6)[:, None], 0.34)   # せり上がる地鳴り
add(sfx, 5.8, swell(2.2, 120, 2600, 1.6), 0.32)                                     # 屋根が降りてくる
add(sfx, 9.2, noise(2.3 * BT, 900, 6500) * (np.sin(np.linspace(0, np.pi, int(2.3 * BT * SR))) ** 1.5)[:, None], 0.10)   # 木が広がる
add(sfx, 9.0, swell(3.0), 0.34)
n = int(0.05 * SR); t = np.arange(n) / SR                                        # 座席が 1 席ずつ着く、細かい音
u = rng.random(6000)
for k in range(6000):
    c = np.sin(2 * np.pi * rng.uniform(1500, 5200) * t) * np.exp(-t * rng.uniform(160, 420))
    add(sfx, 3.4 + 0.95 + 4.0 * u[k] + rng.random() * 0.75, c, rng.uniform(0.006, 0.030), np.sin(u[k] * 2 * np.pi - 1.2) * 0.8)

# ---------------------------------------------------------------- 2〜3. 主題、7. 終わり: 太鼓
for s, e in ((12, 24), (42, 51)):
    b = s
    while b < e:
        for o, g in ((0, 0.95), (1.0, 0.42), (1.5, 0.5), (2.0, 0.62), (2.5, 0.42), (2.75, 0.36)):
            add(drums, b + o, taiko(1.25 if o == 0 else 0.8), g, 0 if o == 0 else (-0.35 if o in (1.0, 2.0) else 0.35))
        for k in range(12):
            x = noise(0.07, 6000, 15000) * np.exp(-np.arange(int(0.07 * SR)) / SR * 70)[:, None]
            add(drums, b + k * 0.25, x, 0.07 if k % 2 else 0.12)
        b += 3
for b in (12, 42, 51):
    add(drums, b, boom(), 0.95)
    add(sfx, b, noise(3.0, 3500, 14000) * np.exp(-np.arange(int(3.0 * SR)) / SR * 1.7)[:, None], 0.20)     # シンバル
add(drums, 24, taiko(1.5), 0.6); add(drums, 30, taiko(1.5), 0.45)
add(sfx, 33.0, swell(3.0, 200, 6000, 3.0), 0.24)

# ---------------------------------------------------------------- 6. 点灯: 静けさ → 38、38.5、39 拍で点く → 広がる
add(wet, 36, strings(hz("D2"), 3, bright=3, a=0.3, voices=3), 0.26)
for b in (36.0, 36.35, 37.0, 37.35):
    add(drums, b, taiko(1.3), 0.34)
for b, g in ((38.0, 0.75), (38.5, 0.85), (39.0, 1.0)):
    n = int(0.5 * SR); t = np.arange(n) / SR
    c = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * q) * a for f, q, a in ((210, 26, 1), (455, 34, .7), (1130, 55, .5), (2410, 80, .35)))
    c += band(rng.normal(0, 1, n), 700, 8000) * np.exp(-t * 95) * 1.2
    add(wet, b, c, 0.45 * g, {38.0: -0.4, 38.5: 0.4}.get(b, 0)); add(sfx, b, c, 0.85 * g)
    add(drums, b, boom(), 0.95 * g)
    m = int((42 - b) * BT * SR); tm = np.arange(m) / SR
    add(sfx, b, sum(np.sin(2 * np.pi * 100 * h * tm + h) / h for h in (1, 2, 3, 5)) * env(m, 0.05, 0.4), 0.018)
for nn, g in (("A2", .22), ("E3", .16), ("A3", .16), ("D4", .16), ("E4", .14), ("A4", .12)):
    x = strings(hz(nn), 3, bright=9, a=1.6, r=0.1)
    add(wet, 39, x, g * 1.2)
add(sfx, 40.0, swell(2.0, 300, 9000, 2.2), 0.34)
for k, b in enumerate((40.5, 41.0, 41.25, 41.5, 41.625, 41.75, 41.875)):
    add(drums, b, taiko(0.9), 0.35 + 0.07 * k)

# ---------------------------------------------------------------- まとめ
mix = dry * 0.95 + wet * 0.72 + reverb(wet, 3.0) * 0.62 + reverb(dry, 1.6) * 0.18 + drums * 0.62 + reverb(drums, 2.2, bright=2600) * 0.16 + sfx * 0.85 + reverb(sfx, 2.0) * 0.18
mix = mix[:N]
mix = band(mix, 26, 18000)
mix = np.tanh(mix / np.percentile(np.abs(mix), 99.7) * 0.95)
t = np.arange(N) / SR
mix *= (np.clip(t / 0.02, 0, 1) * np.clip((TOTAL - t) / 1.1, 0, 1) ** 1.3)[:, None]
mix *= 0.92 / np.abs(mix).max()
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype("<i2").tobytes())
print("[music] 保存 %s(%.2f 秒)" % (sys.argv[1], TOTAL))
