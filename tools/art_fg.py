from art_common import *
import random

CANDLES = []   # (x, y_base_flame) coordinate dello stoppino

def skull_mask(d, ox, oy, s, fill=255, hole=0):
    def P(x, y): return (ox + x * s, oy + y * s)
    d.ellipse([*P(22, 10), *P(78, 64)], fill=fill)
    d.rounded_rectangle([*P(32, 54), *P(68, 82)], radius=int(6 * s), fill=fill)
    d.ellipse([*P(27, 31), *P(45, 49)], fill=hole)
    d.ellipse([*P(55, 31), *P(73, 49)], fill=hole)
    d.polygon([P(50, 50), P(44, 62), P(56, 62)], fill=hole)
    for x in (41, 50, 59):
        d.line([P(x, 68), P(x, 82)], fill=hole, width=max(1, int(2 * s)))

def make_foreground():
    rg = random.Random(12)
    S = 2
    im = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    def P(x, y): return (x * S, y * S)
    # ---- pavimento in prospettiva
    top = 452
    ground = [(0, top + 6)]
    for x in range(0, W + 40, 40):
        ground.append((x, top + rg.randint(-6, 6)))
    ground += [(W, H), (0, H)]
    gm = Image.new('L', (W * S, H * S), 0)
    ImageDraw.Draw(gm).polygon([P(x, y) for x, y in ground], fill=255)
    n = fbm(W * S, H * S, 22, 12, 41, 4)
    base = np.array([24, 27, 38.])
    yy = (np.arange(H * S)[:, None] / (H * S) - 0.83) / 0.17
    yy = np.clip(yy, 0, 1)
    gcol = base[None, None, :] * (0.55 + 0.9 * yy[..., None]) * (0.8 + 0.5 * (n - 0.5) * 2)[..., None] + 3
    gl = Image.fromarray(np.dstack([np.clip(gcol, 0, 255), np.asarray(gm, dtype=float)]).astype(np.uint8), 'RGBA')
    im.alpha_composite(gl)
    d = ImageDraw.Draw(im)
    vx, vy = 480, 250
    for yb in [452, 462, 476, 494, 518, 548]:
        d.line([P(0, yb), P(W, yb)], fill=(8, 9, 14, 220), width=3)
        d.line([P(0, yb + 1.5), P(W, yb + 1.5)], fill=(70, 78, 100, 70), width=1)
    for xb in range(-700, W + 700, 130):
        x0 = vx + (xb - vx) * (452 - vy) / (544 - vy)
        d.line([P(x0, 452), P(xb, 548)], fill=(8, 9, 14, 220), width=3)
    # crepe e muschio
    for _ in range(14):
        x = rg.randint(0, W); y = rg.randint(456, 540)
        pts = [P(x, y)]
        for k in range(rg.randint(3, 6)):
            x += rg.randint(-28, 28); y += rg.randint(-6, 12); pts.append(P(x, y))
        d.line(pts, fill=(4, 5, 8, 230), width=2)
    moss = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0)); md = ImageDraw.Draw(moss)
    for _ in range(26):
        x = rg.randint(0, W); y = rg.randint(458, 544); r = rg.randint(10, 34)
        md.ellipse([*P(x - r, y - r * 0.3), *P(x + r, y + r * 0.3)], fill=(34, 62, 46, 120))
    moss = moss.filter(ImageFilter.GaussianBlur(7))
    mm = Image.composite(moss, Image.new('RGBA', moss.size, (0, 0, 0, 0)), gm)
    im.alpha_composite(mm)
    d = ImageDraw.Draw(im)
    # ---- macerie
    for (x, y, w_, h_) in [(24, 506, 52, 28), (96, 528, 40, 18), (330, 520, 56, 22), (640, 512, 46, 24), (560, 534, 34, 14), (880, 520, 60, 26), (770, 534, 40, 16)]:
        pts = [(x, y + h_), (x + w_ * 0.1, y + h_ * 0.3), (x + w_ * 0.4, y), (x + w_ * 0.8, y + h_ * 0.15), (x + w_, y + h_ * 0.6), (x + w_ * 0.9, y + h_)]
        d.polygon([P(*p) for p in pts], fill=(30, 34, 48, 255))
        d.polygon([P(*p) for p in [pts[1], pts[2], pts[3], (pts[3][0] - 4, pts[3][1] + 6), (pts[2][0], pts[2][1] + 7)]], fill=(78, 90, 118, 255))
        d.line([P(*pts[0]), P(*pts[5])], fill=(6, 7, 12, 255), width=3)
    save(im.resize((W, H), Image.LANCZOS), 'ground')
    im = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    # ---- teschio con candele (sulla destra del serpente)
    sk = Image.new('L', (W * S, H * S), 0); sd = ImageDraw.Draw(sk)
    skull_mask(sd, 512 * S, 452 * S, 0.62 * S)
    skm = np.asarray(sk, dtype=float) / 255
    holes = Image.new('L', (W * S, H * S), 0)
    skull_col = np.dstack([np.full(skm.shape, 190.), np.full(skm.shape, 182.), np.full(skm.shape, 158.), skm * 255])
    im.alpha_composite(Image.fromarray(skull_col.astype(np.uint8), 'RGBA'))
    d = ImageDraw.Draw(im)
        # occhi e naso scuri
    def Q(x, y): return (512 * S + x * 0.62 * S, 452 * S + y * 0.62 * S)
    d.ellipse([*Q(27, 31), *Q(45, 49)], fill=(6, 6, 10, 255)); d.ellipse([*Q(55, 31), *Q(73, 49)], fill=(6, 6, 10, 255))
    d.polygon([Q(50, 50), Q(44, 62), Q(56, 62)], fill=(6, 6, 10, 255))
    for x in (41, 50, 59): d.line([Q(x, 68), Q(x, 82)], fill=(60, 56, 46, 255), width=2)
    # candele
    def candle(cx, base_y, h, w=8):
        x0, x1 = cx - w / 2, cx + w / 2
        for k in range(int(w * S)):
            t = k / (w * S)
            shade = 0.55 + 0.6 * t
            col = (int(214 * shade), int(204 * shade), int(170 * shade), 255)
            d.line([((x0 * S) + k, (base_y - h) * S), ((x0 * S) + k, base_y * S)], fill=col, width=1)
        d.ellipse([*P(x0, base_y - h - 2), *P(x1, base_y - h + 2)], fill=(236, 224, 190, 255))
        d.polygon([P(x0 + 1, base_y - h), P(x0 + 1, base_y - h + 12), P(x0 + 3, base_y - h + 8), P(x0 + 3, base_y - h)], fill=(250, 244, 220, 255))
        d.ellipse([*P(x0 - 3, base_y - 3), *P(x1 + 3, base_y + 3)], fill=(190, 178, 146, 255))
        d.line([P(cx, base_y - h - 1), P(cx, base_y - h - 4)], fill=(20, 14, 10, 255), width=2)
        CANDLES.append((int(cx), int(base_y - h - 5)))
    candle(548, 470, 30, 10); candle(584, 492, 20, 9); candle(500, 498, 40, 12); candle(462, 520, 18, 9)
    # ---- secondo teschio piccolo e ossa spezzate
    def small_skull(ox, oy, s_, tilt_col=(176, 168, 146)):
        m2 = Image.new('L', (W * S, H * S), 0); skull_mask(ImageDraw.Draw(m2), ox * S, oy * S, s_ * S)
        a2 = np.asarray(m2, dtype=float) / 255
        im.alpha_composite(Image.fromarray(np.dstack([np.full(a2.shape, float(tilt_col[0])), np.full(a2.shape, float(tilt_col[1])), np.full(a2.shape, float(tilt_col[2])), a2 * 255]).astype(np.uint8), 'RGBA'))
        dd = ImageDraw.Draw(im)
        def Q2(x, y): return ((ox + x * s_) * S, (oy + y * s_) * S)
        dd.ellipse([*Q2(27, 31), *Q2(45, 49)], fill=(6, 6, 10, 255)); dd.ellipse([*Q2(55, 31), *Q2(73, 49)], fill=(6, 6, 10, 255))
        dd.polygon([Q2(50, 50), Q2(44, 62), Q2(56, 62)], fill=(6, 6, 10, 255))
    small_skull(626, 508, 0.34)
    small_skull(412, 500, 0.30, (150, 144, 126))
    def bone(x0, y0, x1, y1, w=5):
        dd = ImageDraw.Draw(im)
        dd.line([P(x0, y0), P(x1, y1)], fill=(6, 6, 10, 255), width=int((w + 2) * S))
        dd.line([P(x0, y0), P(x1, y1)], fill=(196, 185, 163, 255), width=int(w * S))
        dd.line([P(x0, y0 - 1), P(x1, y1 - 1)], fill=(226, 216, 192, 255), width=max(1, S))
        for (kx, ky) in ((x0, y0), (x1, y1)):
            for off in (-3, 3):
                dd.ellipse([*P(kx - 4, ky + off - 4), *P(kx + 4, ky + off + 4)], fill=(6, 6, 10, 255))
            for off in (-3, 3):
                dd.ellipse([*P(kx - 3, ky + off - 3), *P(kx + 3, ky + off + 3)], fill=(196, 185, 163, 255))
    bone(566, 530, 602, 537); bone(574, 540, 600, 524); bone(402, 528, 436, 535)
    bone(520, 534, 538, 526, 4); bone(300, 530, 330, 538, 4)
    # ---- colonna sinistra
    for k in range(S * 62):
        t = k / (S * 62.0)
        shade = 0.45 + 0.75 * t
        d.line([(k, 0), (k, H * S)], fill=(int(40 * shade), int(44 * shade), int(60 * shade), 255), width=1)
    for y in range(0, H, 46):
        d.line([P(0, y), P(62, y)], fill=(6, 7, 11, 255), width=3)
        d.line([P(0, y + 1.5), P(62, y + 1.5)], fill=(88, 98, 128, 90), width=1)
        off = 24 if (y // 46) % 2 else 40
        d.line([P(off, y), P(off, y + 46)], fill=(6, 7, 11, 255), width=3)
    d.rectangle([*P(-4, 116), *P(76, 128)], fill=(44, 48, 64, 255)); d.rectangle([*P(-4, 128), *P(70, 140)], fill=(30, 33, 46, 255))
    d.line([P(-4, 116), P(76, 116)], fill=(110, 124, 160, 255), width=2)
    d.rectangle([*P(-4, 506), *P(78, 544)], fill=(34, 37, 52, 255)); d.line([P(-4, 506), P(78, 506)], fill=(100, 112, 146, 255), width=2)
    # stendardo lacero
    ban = [(78, 0), (122, 0), (122, 186), (112, 168), (104, 198), (96, 170), (88, 190), (78, 176)]
    d.polygon([P(*p) for p in ban], fill=(96, 14, 22, 255))
    for k in range(3):
        d.line([P(86 + k * 14, 0), P(88 + k * 14, 170)], fill=(60, 8, 14, 255), width=3)
    d.line([P(122, 0), P(122, 186)], fill=(170, 44, 52, 255), width=2)
    d.rectangle([*P(72, 0), *P(128, 7)], fill=(26, 24, 30, 255))
    # simbolo sul vessillo: serpente stilizzato
    pts = [P(100 + 9 * math.sin(t * 5.2), 28 + t * 96) for t in np.linspace(0, 1, 30)]
    d.line(pts, fill=(212, 170, 70, 255), width=5)
    cx_, cy_ = P(100, 26); d.ellipse([cx_ - 7, cy_ - 7, cx_ + 7, cy_ + 7], fill=(212, 170, 70, 255))
    # ---- moncone colonna destra
    for k in range(S * 40):
        t = k / (S * 40.0)
        shade = 0.5 + 0.7 * (1 - t)
        d.line([(W * S - k, 330 * S), (W * S - k, H * S)], fill=(int(34 * shade), int(38 * shade), int(52 * shade), 255), width=1)
    poly = [P(920, 340), P(932, 326), P(944, 338), P(960, 322), P(960, 344)]
    d.polygon(poly, fill=(40, 44, 60, 255))
    d.line([P(920, 540), P(920, 340)], fill=(100, 112, 146, 200), width=2)
    out = im.resize((W, H), Image.LANCZOS)
    save(out, 'foreground')

def make_flames_and_glows():
    for i in range(3):
        w, h = 22, 38
        S = 6
        fl = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(fl)
        sway = [-2.2, 0.0, 2.4][i]
        for layer, (rw, rh, col) in enumerate([(7.0, 30, (255, 110, 30, 235)), (5.0, 24, (255, 170, 60, 255)), (3.0, 16, (255, 236, 170, 255))]):
            pts = []
            cx = w / 2; by = h - 3
            for t in np.linspace(0, 1, 18):
                y = by - rh * t
                half = rw * math.sin(math.pi * (t ** 0.7)) * (1 - 0.15 * t)
                pts.append((cx - half + sway * t ** 2 * (layer * 0 + 1), y))
            for t in np.linspace(1, 0, 18):
                y = by - rh * t
                half = rw * math.sin(math.pi * (t ** 0.7)) * (1 - 0.15 * t)
                pts.append((cx + half + sway * t ** 2, y))
            d.polygon([(x * S, y * S) for x, y in pts], fill=col)
        fl = fl.filter(ImageFilter.GaussianBlur(S * 0.5)).resize((w, h), Image.LANCZOS)
        save(fl, 'flame_%d' % i)
    save(radial_sprite(128, (255, 150, 60), 0.55, 2.2), 'glow')
    save(radial_sprite(512, (120, 155, 215), 0.28, 2.0), 'moonglow')
    for name, sz in (('ember_s', 6), ('ember_m', 10), ('ember_l', 16)):
        save(radial_sprite(sz, (255, 255, 255), 1.0, 1.4), name)

def make_vignette_shade():
    w, h = 240, 136
    y, x = np.mgrid[0:h, 0:w]
    nx = (x - w / 2) / (w / 2); ny = (y - h / 2) / (h / 2)
    d = np.sqrt(nx ** 2 * 0.9 + ny ** 2 * 1.1)
    a = np.clip((d - 0.55) / 0.85, 0, 1) ** 1.6 * 0.88
    out = np.zeros((h, w, 4)); out[..., 0] = 2; out[..., 1] = 3; out[..., 2] = 8; out[..., 3] = a * 255
    save(arr_to_img(out, 'RGBA'), 'vignette')
    # ombra del pannello menu (a destra)
    sw, sh = 240, 136
    x = np.arange(sw)[None, :] / sw
    y = np.arange(sh)[:, None] / sh
    a = np.clip((x - 0.52) / 0.12, 0, 1) * 0.62
    a = a * (0.55 + 0.45 * np.clip(y * 3, 0, 1))
    out = np.zeros((sh, sw, 4)); out[..., 0] = 2; out[..., 1] = 3; out[..., 2] = 9; out[..., 3] = a * 255
    save(arr_to_img(out, 'RGBA'), 'shade')

if __name__ == '__main__':
    make_foreground(); make_flames_and_glows(); make_vignette_shade()
    print(CANDLES)
