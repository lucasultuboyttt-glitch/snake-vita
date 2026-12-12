# Simula lo stesso disegno del gioco (scene_bg.c + menu.c) per produrre anteprime PNG.
# Uso: python3 preview_sim.py   -> /home/claude/prev_*.png
import math, re, sys
import numpy as np
from PIL import Image
A = '../assets/'
def ld(n): return Image.open(A + n + '.png').convert('RGBA')
hdr = open('../src/art_layout.h').read()
def arr(name):
    m = re.search(name + r'[^=]*=\s*\{(.*?)\};', hdr, re.S); return [[float(v) for v in re.findall(r'-?[\d.]+', row)] for row in re.findall(r'\{([^{}]*)\}', m.group(1))]
def const(n): return float(re.search(r'#define %s ([\d.\-]+)' % n, hdr).group(1))
OFF = arr('ART_SNAKE_OFF'); FL = arr('ART_FLAMES'); BO = arr('ART_BOLTS'); TOPS = [int(v) for v in re.search(r'ART_PLATE_TOPS\[6\] = \{(.*?)\}', hdr).group(1).split(',')]
SX, SY, N = int(const('ART_SNAKE_X')), int(const('ART_SNAKE_Y')), int(const('ART_SNAKE_FRAMES'))
MX, MY, EX, EY = const('ART_MOUTH_X'), const('ART_MOUTH_Y'), const('ART_EYE_X'), const('ART_EYE_Y')
TAX, TAY = const('ART_TONGUE_AX'), const('ART_TONGUE_AY')
BTN_X, BTN_Y0, BTN_PITCH, POP = 647, TOPS[0] - 8, 51, 7
cache = {}
def T(n):
    if n not in cache: cache[n] = ld(n)
    return cache[n]
def put(dst, im, x, y, alpha=1.0, sx=1.0, sy=1.0, tint=None):
    if alpha <= 0.003: return
    if sx != 1.0 or sy != 1.0: im = im.resize((max(1, int(im.width * sx)), max(1, int(im.height * sy))), Image.BILINEAR)
    a = np.asarray(im).astype(float).copy()
    if tint: a[..., :3] = a[..., :3] * np.array(tint) / 255.0
    a[..., 3] *= alpha
    dst.alpha_composite(Image.fromarray(a.astype(np.uint8), 'RGBA'), (int(round(x)), int(round(y))), ) if (x >= 0 and y >= 0) else dst.alpha_composite(Image.fromarray(a.astype(np.uint8), 'RGBA').crop((max(0, -int(round(x))), max(0, -int(round(y))), im.width, im.height)), (max(0, int(round(x))), max(0, int(round(y)))))
def flick(t, seed, sp): return 0.72 + 0.28 * math.sin(t * sp + seed) * math.sin(t * sp * 0.61 + seed * 2.3 + 1.0)
def render(t, sel=0, strike=-1.0, hl=None):
    im = T('bg').copy()
    put(im, T('fog'), -((t * 7) % 960), 300, 0.55); put(im, T('fog'), 960 - ((t * 7) % 960), 300, 0.55)
    put(im, T('fog'), -((t * 14) % 960), 410, 0.45); put(im, T('fog'), 960 - ((t * 14) % 960), 410, 0.45)
    fp = t * 5.0; f0 = int(fp) % N; f1 = (f0 + 1) % N; fr = fp - math.floor(fp)
    put(im, T('snake_%02d' % f0), SX, SY); put(im, T('snake_%02d' % f1), SX, SY, fr)
    o = OFF[f0]; o1 = OFF[f1]; ox = [o[i] + (o1[i] - o[i]) * fr for i in range(4)]
    g = T('glow'); s = 0.2
    put(im, g, EX + ox[2] - 64 * s, EY + ox[3] - 64 * s, 0.45 + 0.3 * math.sin(t * 2.1), s, s, (255, 190, 60))
    tt = t % 3.4
    if tt < 0.9: put(im, T('tongue_%d' % min(7, int(tt / 0.9 * 8))), MX + ox[0] - TAX, MY + ox[1] - TAY)
    for i, (x, y, h) in enumerate(FL):
        fl = flick(t, 2.9 * i, 9.0); sc = h / 31.0
        gs = (40 + 3 * h) / 128.0
        put(im, g, x - 64 * gs, y - h * 0.5 - 64 * gs, 0.5 * fl, gs, gs)
        put(im, T('flame_%d' % (int(t * 9 + i * 1.7) % 3)), x - 11 * sc + math.sin(t * 7 + i * 1.9) * 0.6, y - 35 * sc, 0.7 + 0.3 * fl, sc, sc)
    put(im, g, 527 - 64 * 0.55, 181 - 64 * 0.7, 0.22 * flick(t, 5.0, 3.1), 0.55, 0.7)
    if strike >= 0:
        e = 0.0
        if strike < 0.07: e = 0.6
        elif strike < 0.14: e = 0.15
        elif strike < 0.22: e = 1.0
        elif strike < 1.0: e = math.exp(-(strike - 0.22) * 4.5)
        b = BO[int(t * 0 + (strike_id % len(BO)))]
        if strike < 0.30: put(im, T('bolt_%d' % (strike_id % len(BO))), b[0], b[1], 1.0 if (strike < 0.07 or strike >= 0.14) else 0.0)
        put(im, T('flash_glow'), b[0] + b[2] / 2 - 300, b[1] - 200, e * 0.5, 600 / 256.0, 600 / 256.0)
        put(im, T('flash_glow'), b[0] + b[2] / 2 - 512, b[1] - 330, e * 0.30, 4.0, 4.0)
    for k in range(6):
        h_ = (1.0 if k == sel else 0.0) if hl is None else hl[k]
        x = BTN_X - h_ * POP; y = BTN_Y0 + k * BTN_PITCH
        put(im, T('btn_%d_n' % k), x, y)
        put(im, T('btn_%d_s' % k), x, y, h_ * (0.93 + 0.07 * math.sin(t * 5 + k)))
    return im
strike_id = 0
if __name__ == '__main__':
    render(1.0).convert('RGB').save('/home/claude/prev_a.png')
    render(2.2, sel=2).convert('RGB').save('/home/claude/prev_b.png')
    strike_id = 0
    render(3.0, sel=0, strike=0.19).convert('RGB').save('/home/claude/prev_c.png')
    # confronto con la foto
    ref = Image.open('/home/claude/ref960.png').convert('RGB'); a = render(1.0).convert('RGB')
    cmp = Image.new('RGB', (960, 1088)); cmp.paste(ref, (0, 0)); cmp.paste(a, (0, 544)); cmp.save('/home/claude/prev_cmp.png')
