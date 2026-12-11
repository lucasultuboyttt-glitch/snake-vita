from art_common import *
import random

# ------------------------------------------------------------------ CIELO
def make_sky():
    yy = np.linspace(0, 1, H)[:, None, None]
    top = np.array([3, 4, 10.]); mid = np.array([12, 18, 36.]); hor = np.array([56, 70, 100.])
    a = np.clip(yy / 0.55, 0, 1); b = np.clip((yy - 0.55) / 0.45, 0, 1)
    col = top + (mid - top) * a
    col = col + (hor - mid) * (b ** 1.4)
    img = np.broadcast_to(col, (H, W, 3)).copy()
    X, Y = np.meshgrid(np.arange(W), np.arange(H))
    mx, my = MOON
    d2 = (X - mx) ** 2 + (Y - my) ** 2
    img += np.array([70, 95, 140.]) * np.exp(-d2 / (2 * 170 ** 2))[..., None] * 0.55
    img += np.array([130, 160, 210.]) * np.exp(-d2 / (2 * 55 ** 2))[..., None] * 0.35
    # nuvole lontane
    n = fbm(W, H, 3, 2, 11, 6)
    band = np.exp(-((Y - 170) / 120.0) ** 2)
    dens = np.clip((n - 0.42) * 3.0, 0, 1) * band
    light = np.exp(-d2 / (2 * 280 ** 2))
    ccol = np.array([20, 28, 50.])[None, None, :] + np.array([70, 88, 122.])[None, None, :] * light[..., None]
    img = img * (1 - dens[..., None] * 0.65) + ccol * dens[..., None] * 0.65
    # stelle
    r = np.random.default_rng(5)
    for _ in range(190):
        x = int(r.integers(0, W)); y = int(r.random() ** 1.7 * 320)
        if (x - mx) ** 2 + (y - my) ** 2 < 120 ** 2:
            continue
        br = r.uniform(40, 170) * (1 - y / 380)
        img[y, x] += br
        if r.random() < 0.2:
            img[y, min(x + 1, W - 1)] += br * 0.5; img[min(y + 1, H - 1), x] += br * 0.5
    # luna
    R = 46
    ys, xs = np.mgrid[my - R - 3:my + R + 4, mx - R - 3:mx + R + 4]
    dd = np.sqrt((xs - mx) ** 2 + (ys - my) ** 2)
    mask = np.clip(R + 0.5 - dd, 0, 1)
    nm = fbm(xs.shape[1], xs.shape[0], 3, 3, 71, 4)
    limb = np.sqrt(np.clip(1 - (dd / R) ** 2, 0, 1)) * 0.35 + 0.65
    shade = (0.70 + 0.45 * nm) * limb
    moon = np.array([205, 218, 238.])[None, None, :] * shade[..., None]
    for (cx_, cy_, cr) in [(-14, -10, 9), (12, 8, 6), (-2, 20, 5), (18, -16, 4)]:
        cd = np.sqrt((xs - (mx + cx_)) ** 2 + (ys - (my + cy_)) ** 2)
        moon *= (1 - 0.22 * np.clip(1 - cd / cr, 0, 1))[..., None]
    sl = (slice(my - R - 3, my + R + 4), slice(mx - R - 3, mx + R + 4))
    img[sl] = img[sl] * (1 - mask[..., None]) + moon * mask[..., None]
    save(arr_to_img(img), 'sky')

def make_clouds():
    w, h = 960, 300
    n = fbm(w, h, 4, 3, 23, 5, tile_x=True)
    Y = np.mgrid[0:h, 0:w][0]
    prof = np.exp(-((Y - 120) / 95.0) ** 2)
    dens = np.clip((n - 0.46) * 3.4, 0, 1) * prof
    edge = np.clip(dens * (1 - dens) * 4, 0, 1)
    dark = np.array([16, 22, 40.]); lite = np.array([86, 106, 146.])
    col = dark[None, None, :] + (lite - dark)[None, None, :] * (edge[..., None] * 0.8)
    out = np.dstack([col, dens * 0.78 * 255])
    save(arr_to_img(out, 'RGBA'), 'clouds')

def make_fog(name, h, seed, cx, cy, color, amax, thr):
    w = 960
    n = fbm(w, h, cx, cy, seed, 5, tile_x=True)
    Y = np.mgrid[0:h, 0:w][0] / float(h)
    prof = np.sin(np.clip(Y, 0, 1) * math.pi) ** 1.3
    dens = np.clip((n - thr) * 2.4, 0, 1) * prof
    out = np.zeros((h, w, 4))
    out[..., 0] = color[0]; out[..., 1] = color[1]; out[..., 2] = color[2]
    out[..., 3] = dens * amax
    save(arr_to_img(out, 'RGBA'), name)

# ------------------------------------------------------------------ CASTELLO
S2 = 2
def S(v): return int(round(v * S2))
def poly(d, pts, fill=255): d.polygon([(S(x), S(y)) for x, y in pts], fill=fill)
def rct(d, x0, y0, x1, y1, fill=255): d.rectangle([S(x0), S(y0), S(x1), S(y1)], fill=fill)
def crenel(d, x0, x1, y, mw=9, mh=7, gap=7):
    x = x0
    while x < x1:
        rct(d, x, y - mh, min(x + mw, x1), y); x += mw + gap

def arch_pts(cx, top, w, bottom):
    spring = top + w * 0.7
    left = []; right = []
    for th in np.linspace(0, math.pi / 2, 9):
        left.append((cx - (w / 2) * (math.cos(th) ** 1.3), spring - (spring - top) * (math.sin(th) ** 0.85)))
    for (x, y) in reversed(left):
        right.append((2 * cx - x, y))
    return [(cx - w / 2, bottom)] + left + right[1:] + [(cx + w / 2, bottom)]

def stone_color(mask, color, seed, strength=0.18):
    h, w = mask.shape
    n = fbm(w, h, 24, 14, seed, 4)
    streak = value_noise(w, h, 60, 3, seed + 5)
    f = 1 + (n - 0.5) * strength * 2 + (streak - 0.5) * strength
    col = np.array(color, dtype=float)[None, None, :] * f[..., None]
    return col

def layer_rgba(mask_img, color, seed, rim=0.5, strength=0.18, fade_bottom=True):
    m = np.asarray(mask_img.resize((W, H), Image.LANCZOS), dtype=float) / 255.0
    col = stone_color(m, color, seed, strength)
    if fade_bottom:
        yy = (np.arange(H)[:, None] / H)
        col = col * (1.0 - 0.15 * yy)[..., None]
    # luce della luna da destra e dall'alto
    right = m * (1 - np.roll(m, -3, axis=1))
    top = m * (1 - np.roll(m, 2, axis=0))
    rimc = np.array([125, 150, 195.])
    col = col + rimc[None, None, :] * (np.clip(right, 0, 1) * rim + np.clip(top, 0, 1) * rim * 0.55)[..., None]
    return np.dstack([col, m * 255])

LIT_WINDOWS = []
def make_castle():
    dx = CASTLE_DX
    far = Image.new('L', (S(W), S(H)), 0); dF = ImageDraw.Draw(far)
    mid = Image.new('L', (S(W), S(H)), 0); dM = ImageDraw.Draw(mid)
    near = Image.new('L', (S(W), S(H)), 0); dN = ImageDraw.Draw(near)
    X = lambda v: v + dx
    # ---- strato lontano
    poly(dF, [(X(88), 372), (X(88), 236), (X(103), 168), (X(118), 236), (X(118), 372)])
    poly(dF, [(X(94), 236), (X(98), 214), (X(102), 236)]); poly(dF, [(X(104), 236), (X(108), 214), (X(112), 236)])
    rct(dF, X(40), 282, X(210), 372); poly(dF, [(X(40), 282), (X(125), 238), (X(210), 282)])
    poly(dF, [(X(545), 372), (X(545), 250), (X(560), 186), (X(575), 250), (X(575), 372)])
    rct(dF, X(575), 304, X(700), 372); crenel(dF, X(575), X(700), 304, 8, 6, 6)
    rct(dF, X(700), 322, X(960), 384); crenel(dF, X(700), X(960), 322, 10, 7, 12)
    poly(dF, [(X(640), 322), (X(640), 246), (X(652), 220), (X(664), 246), (X(664), 322)])
    # ---- strato medio: mastio principale
    rct(dM, X(262), 236, X(398), 392); crenel(dM, X(262), X(398), 236)
    poly(dM, [(X(300), 236), (X(333), 192), (X(366), 236)])
    poly(dM, [(X(362), 190), (X(369), 244), (X(358), 252), (X(373), 262), (X(367), 277), (X(385), 286), (X(399), 279), (X(399), 188)], fill=0)
    rct(dM, X(208), 262, X(264), 392); poly(dM, [(X(202), 262), (X(236), 194), (X(270), 262)])
    rct(dM, X(236), 176, X(238), 196)
    poly(dM, [(X(238), 178), (X(256), 184), (X(238), 192)])
    poly(dM, [(X(424), 392), (X(424), 232), (X(432), 214), (X(441), 228), (X(451), 198), (X(459), 224), (X(469), 208), (X(482), 234), (X(482), 392)])
    rct(dM, X(398), 312, X(424), 392)
    rct(dM, X(140), 300, X(208), 392); poly(dM, [(X(134), 300), (X(174), 258), (X(214), 300)])
    rct(dM, X(116), 318, X(142), 392); poly(dM, [(X(112), 318), (X(129), 286), (X(146), 318)])
    rct(dM, X(482), 330, X(560), 392); crenel(dM, X(482), X(560), 330, 9, 7, 8)
    for cxm in (X(330), X(262)):
        pass
    dM.arc([S(X(398) - 4), S(262), S(X(424) + 4), S(330)], 180, 360, fill=255, width=S(6))
    # ---- strato vicino: roccia e mura spezzate
    poly(dN, [(0, 430), (60, 398), (120, 376), (200, 366), (X(160), 356), (X(300), 350), (X(420), 356), (X(520), 372), (X(600), 384),
              (X(720), 398), (960, 406), (960, 544), (0, 544)])
    rct(dN, X(560), 356, X(700), 436)
    poly(dN, [(X(560), 356), (X(572), 344), (X(584), 358), (X(600), 340), (X(612), 352), (X(628), 336), (X(650), 354), (X(668), 342), (X(700), 358), (X(700), 356)])
    poly(dN, arch_pts(X(630), 376, 62, 440), fill=0)
    xx = X(700)
    while xx < 960:
        top = 388 + random.Random(int(xx)).randint(-9, 12)
        rct(dN, xx, top, xx + 15, 440); xx += 15
    poly(dN, [(0, 400), (0, 300), (22, 262), (40, 300), (70, 330), (70, 400)])
    # ---- composizione
    far_a = layer_rgba(far, (36, 47, 74), 3, 0.30, 0.14)
    mid_a = layer_rgba(mid, (21, 28, 48), 5, 0.50, 0.18)
    near_a = layer_rgba(near, (11, 15, 28), 9, 0.40, 0.22)
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for a in (far_a, mid_a, near_a):
        out = Image.alpha_composite(out, arr_to_img(a, 'RGBA'))
    # finestre
    win = Image.new('RGBA', (S(W), S(H)), (0, 0, 0, 0)); dw = ImageDraw.Draw(win)
    def window(cx, top, w, h, lit):
        pts = [(S(x), S(y)) for x, y in arch_pts(cx, top, w, top + h)]
        dw.polygon(pts, fill=(255, 176, 78, 255) if lit else (3, 4, 9, 255))
        if lit:
            LIT_WINDOWS.append((int(cx), int(top + h * 0.55)))
            dw.line([(S(cx), S(top + w * 0.5)), (S(cx), S(top + h))], fill=(70, 30, 10, 255), width=2)
            dw.line([(S(cx - w / 2), S(top + h * 0.55)), (S(cx + w / 2), S(top + h * 0.55))], fill=(70, 30, 10, 255), width=2)
    for cxw, t, w_, h_, lit in [
        (X(288), 280, 13, 28, False), (X(320), 280, 13, 28, True), (X(350), 280, 13, 28, False),
        (X(296), 336, 13, 30, False), (X(344), 336, 13, 30, True),
        (X(236), 296, 12, 26, True), (X(236), 336, 12, 26, False),
        (X(453), 250, 12, 26, True), (X(453), 304, 12, 26, False),
        (X(160), 326, 12, 46, False), (X(174), 326, 12, 46, True), (X(188), 326, 12, 46, False),
        (X(521), 342, 30, 50, False), (X(129), 340, 9, 22, False)]:
        window(cxw, t, w_, h_, lit)
    win = win.resize((W, H), Image.LANCZOS)
    out = Image.alpha_composite(out, win)
    # nebbia di base sul castello (sfuma verso il basso)
    save(out, 'castle')

if __name__ == '__main__':
    make_sky(); make_clouds(); make_castle()
