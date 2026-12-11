# Effetti sonori sintetizzati (nessun diritto d'autore): WAV 16 bit mono 48 kHz
import numpy as np, wave, os
from art_common import OUT
SR = 48000

def write(name, x):
    x = np.clip(x, -1, 1)
    w = wave.open(os.path.join(OUT, name + '.wav'), 'wb')
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((x * 32000).astype('<i2').tobytes()); w.close()

def lowpass(x, k):
    c = np.cumsum(np.insert(x, 0, 0)); y = (c[k:] - c[:-k]) / k
    return np.concatenate([y, np.zeros(k - 1)])

def make_all():
    r = np.random.default_rng(4)
    # click di pietra/ferro pesante
    t = np.arange(int(SR * 0.16)) / SR
    noise = lowpass(r.standard_normal(t.size), 6) * np.exp(-t * 90)
    thump = np.sin(2 * np.pi * (140 - 400 * t) * t) * np.exp(-t * 38)
    tick = np.sin(2 * np.pi * 900 * t) * np.exp(-t * 160) * 0.35
    write('sfx_navigate', 0.55 * (0.8 * noise + thump + tick))
    # tintinnio metallico di lama
    t = np.arange(int(SR * 0.65)) / SR
    x = np.zeros_like(t)
    for f, a, dc in [(1760, 1.0, 7), (2637, 0.7, 9), (3951, 0.5, 12), (5320, 0.3, 16)]:
        x += a * np.sin(2 * np.pi * f * t) * np.exp(-t * dc)
    x += 0.8 * r.standard_normal(t.size) * np.exp(-t * 120)
    x += 0.6 * np.sin(2 * np.pi * 180 * t) * np.exp(-t * 30)
    write('sfx_confirm', 0.35 * x / np.max(np.abs(x)) * 1.4)
