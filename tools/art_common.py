# Strumenti comuni per generare gli asset di SNAKE REMASTERED: THE BETRAYAL
import numpy as np, math, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

W, H = 960, 544
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'assets')
FONTS = os.path.join(HERE, 'fonts')
os.makedirs(OUT, exist_ok=True)

# Posizioni condivise tra generatore e codice C (esportate in src/art_layout.h)
MOON = (790, 118)
CASTLE_DX = 110

def save(im, name):
    im.convert('RGBA').save(os.path.join(OUT, name + '.png'), optimize=True)

def smooth(t):
    return t * t * (3 - 2 * t)

def value_noise(w, h, cx, cy, seed, tile_x=False):
    r = np.random.default_rng(seed)
    g = r.random((cy + 2, cx + 2))
    if tile_x:
        g[:, cx] = g[:, 0]
    xs = np.linspace(0, cx, w, endpoint=False)
    ys = np.linspace(0, cy, h, endpoint=False)
    x0 = np.floor(xs).astype(int); y0 = np.floor(ys).astype(int)
    fx = smooth(xs - x0); fy = smooth(ys - y0)
    x1 = x0 + 1; y1 = y0 + 1
    a = g[np.ix_(y0, x0)]; b = g[np.ix_(y0, x1)]
    c = g[np.ix_(y1, x0)]; d = g[np.ix_(y1, x1)]
    top = a + (b - a) * fx[None, :]
    bot = c + (d - c) * fx[None, :]
    return top + (bot - top) * fy[:, None]

def fbm(w, h, cx, cy, seed, octaves=5, tile_x=False, gain=0.5):
    tot = np.zeros((h, w)); amp = 1.0; s = 0.0
    for o in range(octaves):
        tot += amp * value_noise(w, h, cx * (2 ** o), cy * (2 ** o), seed + o * 17, tile_x)
        s += amp; amp *= gain
    return tot / s

def arr_to_img(a, mode='RGB'):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), mode)

def radial_sprite(size, color, amax, power=2.0):
    y, x = np.mgrid[0:size, 0:size]
    c = (size - 1) / 2.0
    d = np.sqrt((x - c) ** 2 + (y - c) ** 2) / c
    a = np.clip(1 - d, 0, 1) ** power * amax
    out = np.zeros((size, size, 4))
    out[..., 0] = color[0]; out[..., 1] = color[1]; out[..., 2] = color[2]
    out[..., 3] = a * 255
    return arr_to_img(out, 'RGBA')

def font(name, size, var=None):
    f = ImageFont.truetype(os.path.join(FONTS, name), size)
    if var is not None:
        try:
            f.set_variation_by_axes([var])
        except Exception:
            pass
    return f

def composite_rgba(base, layer):
    return Image.alpha_composite(base, layer)
