#!/usr/bin/env python3
"""Sintetizza la colonna sonora (5 loop) e gli effetti della cinematica. WAV mono 16 bit 24000 Hz.
Uso: python3 make_audio.py   (scrive in assets/cutscene/audio)"""
import os, math, wave
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

SR = 24000
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'assets', 'cutscene', 'audio')
os.makedirs(OUT, exist_ok=True)
rng = np.random.RandomState(7)

def hz(n):  # nota MIDI -> Hz
    return 440.0 * 2 ** ((n - 69) / 12.0)
def lp(x, f, o=2): return sosfilt(butter(o, min(f, SR * 0.45), 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def bp(x, f0, f1, o=2): return sosfilt(butter(o, [f0, min(f1, SR * 0.45)], 'band', fs=SR, output='sos'), x)
def tt(d): return np.arange(int(d * SR)) / SR
def env(n, a, r, curve=1.0):
    e = np.ones(n); na, nr = int(a * SR), int(r * SR)
    if na > 0: e[:na] = np.linspace(0, 1, na) ** curve
    if nr > 0: e[-nr:] *= np.linspace(1, 0, nr) ** curve
    return e
def saw(f, d, ph=0.0):
    t = tt(d); return 2 * ((f * t + ph) % 1.0) - 1
def pad(notes, d, a=2.0, r=2.5, cut=1400, det=0.004, lfo=0.1):
    x = np.zeros(int(d * SR))
    for n in notes:
        for k in (-1, 0, 1):
            x += saw(hz(n) * (1 + k * det), d, rng.rand())
    x = lp(x, cut, 3) / (len(notes) * 3)
    t = tt(d); x *= (0.8 + 0.2 * np.sin(2 * np.pi * lfo * t + rng.rand() * 6))
    return x * env(len(x), a, r, 1.5)
def pluck(f, d=2.0, decay=0.996):
    n = int(SR / f); buf = rng.uniform(-1, 1, n); out = np.zeros(int(d * SR))
    for i in range(len(out)):
        out[i] = buf[i % n]; buf[i % n] = decay * 0.5 * (buf[i % n] + buf[(i + 1) % n])
    return lp(out, 3500) * env(len(out), 0.002, 0.2)
def bell(f, d=4.0, amp=1.0):
    t = tt(d); x = np.zeros_like(t)
    for r_, a_, dk in [(1, 1, 1.0), (2.01, 0.5, 1.3), (2.76, 0.4, 1.6), (4.07, 0.25, 2.2), (5.43, 0.15, 3.0), (0.5, 0.45, 0.7)]:
        x += a_ * np.sin(2 * np.pi * f * r_ * t) * np.exp(-t * (1.1 * dk) / (d / 4))
    return x / 2.2 * amp * env(len(t), 0.001, 0.05)
def vowel(f, d, v='a', vib=5.0):
    t = tt(d); fv = f * (1 + 0.006 * np.sin(2 * np.pi * vib * t + rng.rand() * 6))
    ph = np.cumsum(fv) / SR; src = np.zeros_like(t)
    for h in range(1, 18): src += np.sin(2 * np.pi * h * ph) / h
    forms = {'a': [(800, 90), (1150, 110), (2900, 150)], 'o': [(450, 80), (800, 90), (2830, 150)], 'u': [(325, 70), (700, 80), (2530, 150)]}[v]
    y = sum(bp(src, max(60, c - w), c + w, 2) * g for (c, w), g in zip(forms, (1.0, 0.6, 0.25)))
    return y * env(len(t), 1.5, 2.0, 1.4) * 0.6
def drum(d=1.4, f0=95, f1=38, amp=1.0):
    t = tt(d); fr = f1 + (f0 - f1) * np.exp(-t * 14); ph = 2 * np.pi * np.cumsum(fr) / SR
    x = np.sin(ph) * np.exp(-t * 4.2) + 0.25 * lp(rng.randn(len(t)), 300) * np.exp(-t * 30)
    return x * amp
def noise_swell(d, f0, f1, amp=0.3, peak=0.6):
    t = tt(d); n = rng.randn(len(t)); out = np.zeros_like(t); seg = 8
    for i in range(seg):
        a, b = int(i * len(t) / seg), int((i + 1) * len(t) / seg)
        fc = f0 * (f1 / f0) ** (i / (seg - 1)); out[a:b] = bp(n[a:b], fc * 0.7, fc * 1.4, 2)
    x = np.sin(np.linspace(0, math.pi, len(t)) ** 1.0) ** 2 if peak == 0.5 else np.interp(np.linspace(0, 1, len(t)), [0, peak, 1], [0, 1, 0])
    return out * x * amp
def reverb(x, sec=2.6, wet=0.35, damp=2500):
    n = int(sec * SR); ir = rng.randn(n) * np.exp(-np.arange(n) / SR * (6.9 / sec)); ir = lp(ir, damp, 1)
    ir /= np.sqrt(np.sum(ir ** 2)); y = fftconvolve(x, ir)[:len(x) + n]
    out = np.zeros(len(y)); out[:len(x)] += x * (1 - wet); out += y * wet * 1.0
    return out
def put(dst, src, at):
    i = int(at * SR)
    if i < 0: src = src[-i:]; i = 0
    j = min(len(dst), i + len(src))
    if i < len(dst) and j > i: dst[i:j] += src[:j - i]
def loopify(x, total, xf=2.0):
    n = int(total * SR); xf_n = int(xf * SR)
    head, tail = x[:n].copy(), x[n:n + xf_n]
    tail = np.pad(tail, (0, max(0, xf_n - len(tail))))
    head[:xf_n] += tail           # la coda del riverbero rientra all'inizio
    return head
def norm(x, peak=0.85):
    x = x - np.mean(x); m = np.max(np.abs(x)) + 1e-9; return x / m * peak
def save(name, x):
    x = np.clip(x, -1, 1); a = (x * 32767).astype(np.int16)
    with wave.open(os.path.join(OUT, name), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(a.tobytes())
    return len(a) / SR

def finish(x):
    # gli altoparlanti della Vita non riproducono i bassi: sposta energia sulle medie
    return hp(x, 60) + 1.6 * bp(x, 220, 4200)
def cue(total, tail=3.0):
    return np.zeros(int((total + tail) * SR))

# ---------------- CUE 0: il regno (Re minore/dorico, caldo e malinconico)
def c0():
    T = 40; x = cue(T)
    ch = [[50, 57, 62, 65], [46, 53, 58, 62], [41, 48, 57, 60], [48, 55, 60, 64]]   # Dm, Bb, F, C
    for i, c in enumerate(ch): put(x, pad(c, 12, 3, 3.5, 1100) * 0.5, i * 10)
    mel = [74, 77, 76, 72, 74, 69, 70, 67, 69, 72, 74, 77, 76, 74, 69, 62]
    for i, n in enumerate(mel): put(x, bell(hz(n + 12), 3.5, 0.22) if i % 4 == 0 else pluck(hz(n), 2.2) * 0.28, 1.5 + i * 2.4)
    put(x, noise_swell(14, 300, 900, 0.05, 0.5), 5); put(x, noise_swell(14, 300, 900, 0.05, 0.5), 25)
    return norm(finish(loopify(reverb(x, 3.0, 0.32), T)))
# ---------------- CUE 1: intrigo (drone, pizzicati striscianti, battito)
def c1():
    T = 40; x = cue(T)
    put(x, pad([26, 33, 38], 44, 3, 3, 500) * 0.8, 0); put(x, pad([50, 57, 63], 44, 4, 4, 900, 0.006, 0.07) * 0.22, 0)
    motif = [62, 63, 62, 60, 62, 59, 57, 58]
    for r_ in range(5):
        for i, n in enumerate(motif): put(x, pluck(hz(n), 1.6) * 0.30, 2 + r_ * 8 + i * 0.75 + (0.2 if i % 3 == 2 else 0))
    for k in range(20): put(x, drum(1.0, 70, 40, 0.30), k * 2.0); put(x, drum(1.0, 70, 40, 0.18), k * 2.0 + 0.32)
    for s in (4, 14, 26, 34): put(x, noise_swell(7, 800, 3000, 0.045, 0.5), s)
    return norm(finish(loopify(reverb(x, 2.4, 0.30), T)))
# ---------------- CUE 2: tradimento (archi tremolo, timpani, tensione crescente)
def c2():
    T = 36; x = cue(T)
    for i, c in enumerate([[38, 45, 50, 53], [38, 45, 51, 56], [37, 44, 49, 54], [38, 45, 50, 57]]):
        p = pad(c, 11, 1.5, 2.5, 1600, 0.006, 0.2); t = tt(11); p *= (0.65 + 0.35 * np.sin(2 * np.pi * 6.0 * t)); put(x, p * 0.6, i * 9)
    for k in range(9): put(x, drum(1.6, 85, 34, 0.9), k * 4.0)
    for k in range(6):
        put(x, bell(hz(50), 5, 0.20), 3 + k * 6)
    put(x, noise_swell(30, 400, 6000, 0.06, 0.9), 2)
    return norm(finish(loopify(reverb(x, 2.8, 0.34), T)))
# ---------------- CUE 3: maledizione (coro, campane, sub, risalita)
def c3():
    T = 48; x = cue(T)
    prog = [[50, 57, 62], [50, 56, 62], [48, 55, 60, 63], [47, 54, 59]]
    for i, c in enumerate(prog):
        for n in c: put(x, vowel(hz(n + 12), 14, 'a' if i % 2 == 0 else 'o', 4.8 + 0.3 * i) * 0.20, i * 12 - 1)
    put(x, pad([26, 33], 52, 4, 4, 400) * 0.9, 0)
    for k in range(8): put(x, bell(hz(38), 6, 0.30), 2 + k * 6)
    for s in (8, 22, 36): put(x, noise_swell(9, 500, 5000, 0.08, 0.85), s)
    for s in (0, 12, 24, 36): put(x, np.sin(2 * np.pi * hz(86) * tt(1.0)) * np.exp(-tt(1.0) * 3) * 0.05, s + 5)
    return norm(finish(loopify(reverb(x, 3.4, 0.38), T)))
# ---------------- CUE 4: inferno (sub, ottoni gravi, metallo, crepitio)
def c4():
    T = 48; x = cue(T)
    t = tt(T + 3); x += 0.6 * lp(rng.randn(len(t)), 90, 3) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.11 * t))
    for i, n in enumerate([26, 26, 29, 25, 26, 31]):
        put(x, pad([n, n + 7, n + 12], 12, 4, 4, 380, 0.01, 0.15) * 0.8, i * 8 - 1)
    for k in range(12): put(x, drum(2.0, 65, 28, 1.0), k * 4.0)
    for s in (6, 20, 34): put(x, noise_swell(5, 1200, 5000, 0.10, 0.3), s)
    cr = np.zeros(len(t)); idx = rng.randint(0, len(t), 420); cr[idx] = rng.randn(len(idx))
    x += hp(lp(cr, 6000), 1500) * 0.5
    for s in (10, 28): put(x, bell(hz(50), 6, 0.25), s)
    return norm(finish(loopify(reverb(x, 3.6, 0.36, 1800), T)))

def s_door():
    x = np.zeros(int(2.0 * SR)); put(x, drum(1.8, 120, 30, 1.2), 0)
    put(x, hp(rng.randn(int(0.5 * SR)), 300) * np.exp(-tt(0.5) * 14) * 0.7, 0); put(x, bp(rng.randn(int(0.3 * SR)), 900, 4000) * np.exp(-tt(0.3) * 20) * 0.6, 0.03)
    return norm(reverb(x, 1.2, 0.3), 0.95)
def s_clang():
    x = np.zeros(int(2.5 * SR)); put(x, bell(hz(88), 2.5, 0.8), 0); put(x, bell(hz(93), 2.0, 0.5), 0.0)
    put(x, hp(rng.randn(int(0.12 * SR)), 2500) * np.exp(-tt(0.12) * 40) * 0.8, 0)
    put(x, bell(hz(91), 1.2, 0.35), 0.28); put(x, bell(hz(95), 0.8, 0.22), 0.55)
    return norm(reverb(x, 1.0, 0.25), 0.9)
def s_whoosh():
    x = noise_swell(3.5, 200, 7000, 1.0, 0.6) + 0.5 * pad([38, 45, 50, 56], 3.5, 1.2, 1.5, 1500) 
    return norm(reverb(x, 2.0, 0.4), 0.9)
def s_rumble():
    d = 5.0; t = tt(d); x = lp(rng.randn(len(t)), 120, 3) * np.interp(t, [0, 1.2, 3.2, d], [0, 1, 0.8, 0])
    put(x, drum(2.5, 55, 24, 1.2), 0.2); put(x, drum(2.5, 50, 22, 1.0), 1.6)
    x += 0.9 * bp(rng.randn(len(t)), 150, 1200) * np.interp(t, [0, 0.8, 3.5, d], [0, 1, 0.6, 0])
    return norm(reverb(x, 2.0, 0.25, 1500), 0.95)
def s_crown():
    x = np.zeros(int(3.0 * SR))
    for i, (n, at) in enumerate([(100, 0.0), (96, 0.16), (103, 0.30), (98, 0.42), (105, 0.50), (101, 0.56)]):
        put(x, bell(hz(n), 1.6 - i * 0.15, 0.6 - i * 0.05), at)
    return norm(reverb(x, 1.4, 0.3), 0.85)

if __name__ == '__main__':
    for name, fn in [('music_0_regno.wav', c0), ('music_1_intrigo.wav', c1), ('music_2_tradimento.wav', c2), ('music_3_maledizione.wav', c3), ('music_4_inferno.wav', c4),
                     ('sfx_0_porta.wav', s_door), ('sfx_1_spada.wav', s_clang), ('sfx_2_magia.wav', s_whoosh), ('sfx_3_rombo.wav', s_rumble), ('sfx_4_corona.wav', s_crown)]:
        x = fn(); d = save(name, x); print('%-28s %5.1f s  peak %.2f  rms %.3f' % (name, d, np.max(np.abs(x)), np.sqrt(np.mean(x ** 2))))
