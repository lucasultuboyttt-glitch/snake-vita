# Costruisce TUTTI gli asset del menu a partire dalla tua immagine di riferimento
# (tools/reference/menu_reference.jpg).  Uso:  cd tools && python3 build_from_reference.py
# Produce: assets/*.png, assets/sfx_*.wav, src/art_layout.h
import os, json, math, random
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'assets'); os.makedirs(OUT, exist_ok=True)
W, H = 960, 544

def save(im, name):
    im.convert('RGBA').save(os.path.join(OUT, name + '.png'), optimize=True)

ref = Image.open(os.path.join(HERE, 'reference', 'menu_reference.jpg')).convert('RGB').resize((W, H), Image.LANCZOS)
R = np.array(ref)                       # RGB uint8
bg = R.copy()

def inpaint(img, mask, rad=3):
    m = (mask > 0).astype(np.uint8) * 255
    bgr = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
    out = cv2.inpaint(bgr, m, rad, cv2.INPAINT_TELEA)
    return cv2.cvtColor(out, cv2.COLOR_BGR2RGB)

def dil(m, k):
    return cv2.dilate(m.astype(np.uint8), np.ones((k, k), np.uint8))

# ---------------------------------------------------------------- 1. fiamme (rimosse dallo sfondo, ridisegnate animate)
# (x, y dello stoppino, altezza fiamma dipinta, tipo)
FLAMES = [(46.8, 419, 26), (78, 452, 23), (106.6, 387, 9), (574.8, 434, 19), (615.4, 469, 18),
          (543.4, 386, 9), (529.4, 402, 10), (460.5, 294, 14), (558, 289, 19)]
fm = np.zeros((H, W), np.uint8)
Rf, Gf, Bf = R[..., 0].astype(int), R[..., 1].astype(int), R[..., 2].astype(int)
bright = ((Rf > 185) & (Gf > 105) & (Rf - Bf > 40)) | ((Rf + Gf + Bf) > 600)
for (x, y, h) in FLAMES:
    x0, x1 = int(x - 9), int(x + 9); y0, y1 = int(y - h - 6), int(y - 1)
    fm[y0:y1, x0:x1] = bright[y0:y1, x0:x1]
fm = dil(fm, 5)
bg = inpaint(bg, fm, 4)

# ---------------------------------------------------------------- 2. fulmine dipinto (rimosso: ne compaiono solo ogni tanto)
sub = bg[15:105, 490:560].astype(int).sum(2)
blur = cv2.GaussianBlur(sub.astype(np.float32), (0, 0), 6)
bm = np.zeros((H, W), np.uint8)
bm[15:105, 490:560] = ((sub - blur) > 38) & (R[15:105, 490:560, 2].astype(int) >= R[15:105, 490:560, 0].astype(int) + 2)   # solo bianco-azzurro: mai l'avorio del titolo
bg = inpaint(bg, dil(bm, 5), 4)

# ---------------------------------------------------------------- 3. targhe del menu
PX, PW, PH = 673, 190, 43
TOPS = [167 + 51 * k for k in range(6)]
LABELS = ['NEW RUN', 'CONTINUE', 'CHANGE SKIN', 'STATISTICS', 'SETTINGS', 'CREDITS']
plates = [R[t:t + PH, PX:PX + PW].copy() for t in TOPS]       # RGB
wm = np.zeros((H, W), np.uint8)
for k, t in enumerate(TOPS):
    wm[t - (9 if k == 0 else 3):t + PH + (9 if k == 0 else 3), PX - 3:PX + PW + 3] = 1
wm[168:208, 646:674] = 1                                      # freccia dipinta a sinistra
bg = inpaint(bg, wm, 3)
# un velo di grana per non lasciare zone troppo lisce
rng = np.random.default_rng(3)
g = rng.normal(0, 2.2, (H, W, 1))
bgf = bg.astype(float); bgf[wm > 0] += g[wm > 0]; bg = np.clip(bgf, 0, 255).astype(np.uint8)
save(Image.fromarray(bg), 'bg')

# targa vuota (senza icona e testo) ricavata da CONTINUE
def luma(a): return a.astype(float) @ np.array([0.299, 0.587, 0.114])
p1 = plates[1]
tm = np.zeros((PH, PW), np.uint8)
lu = luma(p1)
tm[5:PH - 5, 12:PW - 14] = (lu[5:PH - 5, 12:PW - 14] > 125)
tm = dil(tm, 5)
blank = inpaint(p1, tm, 3)
# NEW RUN spenta: targa vuota + icona e testo della targa selezionata della foto
sel0 = plates[0].astype(float)
lm = np.clip((luma(plates[0]) - 105) / 70.0, 0, 1)
box = np.zeros((PH, PW)); box[4:PH - 4, 14:132] = 1          # solo icona+testo (non il teschio a destra)
lm *= box
newrun_n = (blank.astype(float) * (1 - lm[..., None]) + np.minimum(sel0 * 0.93, 255) * lm[..., None])
plates_n = [np.clip(newrun_n, 0, 255).astype(np.uint8)] + plates[1:]

BW, BH = 232, 59                 # canvas del pulsante: margine sinistro 26 (freccia), destro 16, alto/basso 8
OX, OY = 26, 8

def make_normal(p):
    im = Image.new('RGBA', (BW, BH), (0, 0, 0, 0)); im.paste(Image.fromarray(p), (OX, OY)); return im

def make_selected(p):
    a = p.astype(float)
    lu_ = luma(p)
    txt = np.clip((lu_ - 120) / 60.0, 0, 1)[..., None]
    a = a * np.array([1.10, 0.93, 0.80])                       # interno caldo
    yy = np.linspace(0, 1, PH)[:, None, None]
    a += np.array([190, 78, 18.])[None, None, :] * (np.clip((yy - 0.3) / 0.7, 0, 1) ** 1.3) * 0.30
    a = a * (1 - txt) + p.astype(float) * txt                  # il testo resta avorio originale
    pl = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')
    im = Image.new('RGBA', (BW, BH), (0, 0, 0, 0))
    # alone ambra attorno alla targa
    gl = Image.new('RGBA', (BW, BH), (0, 0, 0, 0)); gd = ImageDraw.Draw(gl)
    gd.rectangle([OX - 1, OY - 1, OX + PW, OY + PH], outline=(255, 128, 30, 255), width=4)
    gl = gl.filter(ImageFilter.GaussianBlur(3.2))
    ga = np.asarray(gl).astype(float); ga[..., 3] = np.clip(ga[..., 3] * 2.4, 0, 255)
    im.alpha_composite(Image.fromarray(ga.astype(np.uint8), 'RGBA'))
    im.alpha_composite(pl, (OX, OY))
    d = ImageDraw.Draw(im)
    d.rectangle([OX - 1, OY - 1, OX + PW, OY + PH], outline=(232, 148, 44, 255), width=2)    # bordo ambra caldo
    d.rectangle([OX + 1, OY + 1, OX + PW - 2, OY + PH - 2], outline=(255, 190, 100, 120), width=1)
    my = OY + PH // 2
    # cursore: punta di lancia/diamante d'argento nel margine sinistro
    pts = [(2, my), (12, my - 9), (OX + 2, my), (12, my + 9)]
    d.polygon(pts, fill=(60, 44, 20, 255))
    d.polygon([(5, my), (12, my - 6), (OX - 2, my), (12, my + 6)], fill=(206, 200, 186, 255))
    d.line([(7, my), (OX - 4, my)], fill=(120, 112, 100, 255), width=1)
    d.polygon(pts, outline=(226, 160, 56, 255))
    # piccolo teschio a destra
    kx, ky = OX + PW - 19, my
    ivory, dk = (190, 176, 150, 255), (28, 18, 12, 255)
    d.ellipse([kx - 6, ky - 7, kx + 6, ky + 4], fill=ivory); d.rectangle([kx - 4, ky + 2, kx + 4, ky + 7], fill=ivory)
    d.ellipse([kx - 4, ky - 3, kx - 1, ky + 1], fill=dk); d.ellipse([kx + 1, ky - 3, kx + 4, ky + 1], fill=dk)
    d.line([(kx - 1, ky + 3), (kx - 1, ky + 7)], fill=dk); d.line([(kx + 2, ky + 3), (kx + 2, ky + 7)], fill=dk)
    return im

for k in range(6):
    save(make_normal(plates_n[k]), 'btn_%d_n' % k)
    save(make_selected(plates_n[k]), 'btn_%d_s' % k)

# ---------------------------------------------------------------- 4. serpente: 20 fotogrammi deformati (respiro, ondeggio del collo, testa)
SX, SY, SW, SH = 120, 198, 322, 302
N = 20
MOUTH = (321.0, 323.0)     # punta del muso (dove nasce la lingua)
EYE = (288.0, 293.0)
tg = np.zeros((H, W), np.uint8)
rr, gg, bb = R[..., 0].astype(int), R[..., 1].astype(int), R[..., 2].astype(int)
tg[316:360, 314:346] = ((rr - gg > 22) & (rr - bb > 18))[316:360, 314:346]
bg_s = inpaint(bg, dil(tg, 5), 3)                 # lingua dipinta rimossa (ci pensa lo sprite animato)
src = bg_s[SY:SY + SH, SX:SX + SW].astype(np.float32)
ys, xs = np.mgrid[0:SH, 0:SW].astype(np.float32)
GX, GY = xs + SX, ys + SY
def sstep(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
wh = sstep((445 - GY) / 210.0) ** 1.4                      # 0 alla base, 1 alla testa
nm = np.exp(-(((GX - 268) / 98.0) ** 2) - (((GY - 320) / 125.0) ** 2))   # zona collo+testa
edge = sstep(np.minimum.reduce([xs, SW - 1 - xs, ys, SH - 1 - ys]) / 22.0)
coil = sstep((GY - 380) / 55.0) * sstep((500 - GY) / 40.0)
def field(ph, X, Y):
    """spostamento (dx,dy) in un punto, fase ph"""
    whp = sstep((445 - Y) / 210.0) ** 1.4
    nmp = math.exp(-(((X - 268) / 98.0) ** 2) - (((Y - 320) / 125.0) ** 2))
    dx = 3.6 * whp * nmp * math.sin(ph) + 1.0 * whp * nmp * math.sin(2 * ph + 0.7)
    dy = 2.2 * whp * nmp * math.sin(2 * ph + 0.9) - 1.3 * sstep((Y - 380) / 55.0) * math.sin(ph)
    return dx, dy
offs = []
for f in range(N):
    ph = 2 * math.pi * f / N
    dx = (3.6 * wh * nm * math.sin(ph) + 1.0 * wh * nm * math.sin(2 * ph + 0.7)) * edge
    dy = (2.2 * wh * nm * math.sin(2 * ph + 0.9) - 1.3 * coil * math.sin(ph)) * edge
    out = cv2.remap(src, (xs - dx).astype(np.float32), (ys - dy).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    save(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), 'snake_%02d' % f)
    mo = field(ph, *MOUTH); ey = field(ph, *EYE)
    offs.append((mo[0], mo[1], ey[0], ey[1]))

# ---------------------------------------------------------------- 5. lingua biforcuta animata (8 fotogrammi)
TFN = 8
TW_, TH_ = 40, 48
TAX, TAY = 6, 5                    # punto d'ancoraggio nello sprite (= punta del muso)
EXT = [0.30, 0.60, 0.90, 1.00, 1.00, 0.95, 0.70, 0.35]
BEND = [0.0, 0.5, 1.0, -1.0, 1.0, -1.0, 0.5, 0.0]
for i in range(TFN):
    S = 6
    im = Image.new('RGBA', (TW_ * S, TH_ * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    L = 30 * EXT[i]
    def path(wid, col, spread=0.0):
        pts = []
        for t in np.linspace(0, 1, 14):
            x = TAX + 9 * t * EXT[i] + BEND[i] * 2.5 * math.sin(math.pi * t) * (1 if t < 1 else 0)
            y = TAY + (L - 7 * EXT[i]) * t
            pts.append((x * S, y * S))
        d.line(pts, fill=col, width=int(wid * S), joint='curve')
        return pts
    pts = path(2.8, (22, 7, 9, 255))
    pts = path(1.7, (112, 30, 38, 255))
    ex, ey = pts[-1][0] / S, pts[-1][1] / S
    for sgn in (-1, 1):
        fx, fy = ex + sgn * (3.2 + BEND[i] * 0.8) * EXT[i], ey + 7 * EXT[i]
        d.line([(ex * S, ey * S), (fx * S, fy * S)], fill=(22, 7, 9, 255), width=int(2.4 * S))
        d.line([(ex * S, ey * S), (fx * S, fy * S)], fill=(124, 34, 42, 255), width=int(1.3 * S))
    save(im.resize((TW_, TH_), Image.LANCZOS), 'tongue_%d' % i)

# ---------------------------------------------------------------- 6. fiamme, aloni, braci, nebbia
def radial(size, col, peak, power):
    y, x = np.mgrid[0:size, 0:size].astype(float)
    r = np.sqrt(((x - size / 2) / (size / 2)) ** 2 + ((y - size / 2) / (size / 2)) ** 2)
    a = np.clip(1 - r, 0, 1) ** power * peak
    o = np.zeros((size, size, 4)); o[..., 0], o[..., 1], o[..., 2], o[..., 3] = col[0], col[1], col[2], a * 255
    return Image.fromarray(o.astype(np.uint8), 'RGBA')
save(radial(128, (255, 150, 60), 0.55, 2.2), 'glow')
save(radial(256, (190, 210, 255), 0.9, 1.6), 'flash_glow')
for i in range(3):
    w, h = 22, 38; S = 6
    fl = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(fl)
    sway = [-2.2, 0.0, 2.4][i]
    for (rw, rh, col) in [(6.0, 31, (255, 120, 34, 235)), (4.3, 25, (255, 176, 66, 255)), (2.6, 17, (255, 238, 176, 255))]:
        pts = []; cx = w / 2; by = h - 3
        for t in np.linspace(0, 1, 18):
            pts.append((cx - rw * math.sin(math.pi * (t ** 0.7)) * (1 - 0.15 * t) + sway * t ** 2, by - rh * t))
        for t in np.linspace(1, 0, 18):
            pts.append((cx + rw * math.sin(math.pi * (t ** 0.7)) * (1 - 0.15 * t) + sway * t ** 2, by - rh * t))
        d.polygon([(x * S, y * S) for x, y in pts], fill=col)
    save(fl.filter(ImageFilter.GaussianBlur(S * 0.5)).resize((w, h), Image.LANCZOS), 'flame_%d' % i)
for name, sz in (('ember_s', 6), ('ember_m', 10), ('ember_l', 16)):
    save(radial(sz, (255, 255, 255), 1.0, 1.2), name)
# nebbia grigia orizzontale che scorre senza cuciture
def tile_noise(w, h, cx, cy, seed):
    r = np.random.default_rng(seed); g = r.random((cy + 1, cx + 1)); g[:, cx] = g[:, 0]; g[cy, :] = g[0, :]
    xs_ = np.linspace(0, cx, w, endpoint=False); ys_ = np.linspace(0, cy, h, endpoint=False)
    x0 = xs_.astype(int); y0 = ys_.astype(int); fx = sstep(xs_ - x0); fy = sstep(ys_ - y0)
    a = g[np.ix_(y0, x0)]; b = g[np.ix_(y0, (x0 + 1))]; c = g[np.ix_((y0 + 1), x0)]; d_ = g[np.ix_((y0 + 1), (x0 + 1))]
    t = a + (b - a) * fx[None, :]; bt = c + (d_ - c) * fx[None, :]
    return t + (bt - t) * fy[:, None]
n = sum(tile_noise(W, 140, 4 * 2 ** o, 2 * 2 ** o, 11 + o) * (0.5 ** o) for o in range(4)); n = (n - n.min()) / (n.max() - n.min())
yy = np.linspace(0, 1, 140)[:, None]
fa = np.clip((n - 0.35) * 1.6, 0, 1) * np.sin(np.pi * yy) ** 1.2
fo = np.zeros((140, W, 4)); fo[..., 0], fo[..., 1], fo[..., 2], fo[..., 3] = 150, 156, 164, fa * 150
save(Image.fromarray(fo.astype(np.uint8), 'RGBA'), 'fog')

# ---------------------------------------------------------------- 7. fulmini
def bolt(wid, hei, seed, x_start, x_end):
    rg = random.Random(seed)
    def jag(p0, p1, depth, disp):
        if depth == 0: return [p0, p1]
        mx, my = (p0[0] + p1[0]) / 2 + rg.uniform(-disp, disp), (p0[1] + p1[1]) / 2 + rg.uniform(-disp * 0.4, disp * 0.4)
        a = jag(p0, (mx, my), depth - 1, disp / 2); b = jag((mx, my), p1, depth - 1, disp / 2)
        return a[:-1] + b
    S = 3
    main = jag((x_start, 4), (x_end, hei - 6), 5, wid * 0.22)
    segs = [main]
    for _ in range(3):
        i = rg.randint(len(main) // 4, 3 * len(main) // 4); sx, sy = main[i]
        ex = sx + rg.choice([-1, 1]) * rg.uniform(wid * 0.18, wid * 0.4); ey = sy + rg.uniform(hei * 0.15, hei * 0.3)
        segs.append(jag((sx, sy), (ex, min(ey, hei - 2)), 3, wid * 0.1))
    layers = []
    base = Image.new('RGBA', (wid * S, hei * S), (0, 0, 0, 0))
    for width, col, blur in [(9, (120, 150, 255, 150), 7), (4.2, (190, 212, 255, 220), 2.5), (1.8, (255, 255, 255, 255), 0.6)]:
        L = Image.new('RGBA', (wid * S, hei * S), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
        for k, sg in enumerate(segs):
            wdt = width * (1 if k == 0 else 0.6)
            d.line([(x * S, y * S) for x, y in sg], fill=col, width=max(1, int(wdt * S / 1.5)), joint='curve')
        if blur: L = L.filter(ImageFilter.GaussianBlur(blur * S / 2))
        base.alpha_composite(L)
    return base.resize((wid, hei), Image.LANCZOS)
BOLTS = [(470, 6, 150, 150, 74, 72), (560, 0, 110, 120, 36, 60), (300, 168, 120, 84, 50, 60)]
for i, (bx, by, bwid, bhei, xs_, xe_) in enumerate(BOLTS):
    save(bolt(bwid, bhei, 40 + i * 7, xs_, xe_), 'bolt_%d' % i)

# ---------------------------------------------------------------- 8. suoni sintetici
import wave
SR = 48000
def wr(name, x):
    x = np.clip(x, -1, 1); w = wave.open(os.path.join(OUT, name + '.wav'), 'wb')
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32000).astype('<i2').tobytes()); w.close()
def lp(x, k):
    c = np.cumsum(np.insert(x, 0, 0)); y = (c[k:] - c[:-k]) / k; return np.concatenate([y, np.zeros(k - 1)])
r_ = np.random.default_rng(4)
t = np.arange(int(SR * 0.16)) / SR
wr('sfx_navigate', 0.55 * (0.8 * lp(r_.standard_normal(t.size), 6) * np.exp(-t * 90) + np.sin(2 * np.pi * (140 - 400 * t) * t) * np.exp(-t * 38) + 0.35 * np.sin(2 * np.pi * 900 * t) * np.exp(-t * 160)))
t = np.arange(int(SR * 0.65)) / SR; x = np.zeros_like(t)
for f, a, dc in [(1760, 1.0, 7), (2637, 0.7, 9), (3951, 0.5, 12), (5320, 0.3, 16)]: x += a * np.sin(2 * np.pi * f * t) * np.exp(-t * dc)
x += 0.8 * r_.standard_normal(t.size) * np.exp(-t * 120) + 0.6 * np.sin(2 * np.pi * 180 * t) * np.exp(-t * 30)
wr('sfx_confirm', 0.49 * x / np.max(np.abs(x)))
t = np.arange(int(SR * 3.2)) / SR
nz = lp(lp(r_.standard_normal(t.size), 40), 30)
env = (1 - np.exp(-t * 14)) * np.exp(-t * 1.1) * (0.7 + 0.3 * np.sin(t * 9) ** 2)
th = nz / np.max(np.abs(nz)) * env + 0.25 * np.sin(2 * np.pi * 46 * t) * env
wr('sfx_thunder', 0.8 * th / np.max(np.abs(th)))

# ---------------------------------------------------------------- 9. src/art_layout.h
L = ['/* GENERATO da tools/build_from_reference.py - non modificare a mano */', '#ifndef ART_LAYOUT_H', '#define ART_LAYOUT_H', '']
L.append('#define ART_SNAKE_FRAMES %d\n#define ART_SNAKE_X %d\n#define ART_SNAKE_Y %d\n#define ART_SNAKE_W %d\n#define ART_SNAKE_H %d' % (N, SX, SY, SW, SH))
L.append('#define ART_MOUTH_X %.1ff\n#define ART_MOUTH_Y %.1ff\n#define ART_EYE_X %.1ff\n#define ART_EYE_Y %.1ff' % (MOUTH + EYE))
L.append('/* spostamento di bocca (dx,dy) e occhio (dx,dy) per ogni fotogramma del serpente */')
L.append('static const float ART_SNAKE_OFF[ART_SNAKE_FRAMES][4] = {%s};' % ', '.join('{%.2ff, %.2ff, %.2ff, %.2ff}' % o for o in offs))
L.append('#define ART_TONGUE_FRAMES %d\n#define ART_TONGUE_AX %d\n#define ART_TONGUE_AY %d' % (TFN, TAX, TAY))
L.append('/* fiamme: x, y dello stoppino, altezza in pixel */')
L.append('#define ART_FLAME_COUNT %d' % len(FLAMES))
L.append('static const float ART_FLAMES[][3] = {%s};' % ', '.join('{%.1ff, %.1ff, %.1ff}' % f for f in FLAMES))
L.append('#define ART_BOLT_COUNT %d' % len(BOLTS))
L.append('/* fulmini: x, y, larghezza, altezza */')
L.append('static const int ART_BOLTS[][4] = {%s};' % ', '.join('{%d, %d, %d, %d}' % b[:4] for b in BOLTS))
L.append('#define ART_BTN_W %d\n#define ART_BTN_H %d\n#define ART_PLATE_X %d\n#define ART_PLATE_W %d' % (BW, BH, PX, PW))
L.append('static const int ART_PLATE_TOPS[6] = {%s};' % ', '.join(str(t) for t in TOPS))
L += ['', '#endif', '']
open(os.path.join(HERE, '..', 'src', 'art_layout.h'), 'w').write('\n'.join(L))
print('ok')
