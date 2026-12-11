from art_common import *

BW, BH = 354, 70          # canvas pulsante
PX0, PY0, PX1, PY1 = 12, 12, 342, 58   # placca
LABELS = ['NEW RUN', 'CONTINUE', 'CHANGE SKIN', 'STATISTICS', 'SETTINGS', 'CREDITS']

def spaced(d, xy, text, f, fill, spacing=0.0, anchor_center=False):
    x, y = xy
    widths = [f.getlength(c) + spacing for c in text]
    total = sum(widths) - spacing
    if anchor_center:
        x -= total / 2
    for c, w in zip(text, widths):
        d.text((x, y), c, font=f, fill=fill)
        x += w
    return total

def text_mask(size, text, f, xy, spacing=0.0, center=False):
    m = Image.new('L', size, 0); d = ImageDraw.Draw(m)
    spaced(d, xy, text, f, 255, spacing, center)
    return m

def vgrad(size, top, bot):
    w, h = size
    t = np.linspace(0, 1, h)[:, None, None]
    a = np.array(top, float)[None, None, :]; b = np.array(bot, float)[None, None, :]
    return np.broadcast_to(a + (b - a) * t, (h, w, 3)).copy()

def stylize(mask, top, bot, outline=3, shadow=(0, 0, 0), glow=None, tex_seed=3):
    w, h = mask.size
    m = np.asarray(mask, dtype=float) / 255.0
    fill = vgrad((w, h), top, bot)
    n = fbm(w, h, 18, 6, tex_seed, 4)
    fill *= (0.78 + 0.5 * n)[..., None]
    # bordo chiaro sopra, scuro sotto
    up = m * (1 - np.roll(m, 2, axis=0)); dn = m * (1 - np.roll(m, -2, axis=0))
    fill += up[..., None] * 70 - dn[..., None] * 60
    out = np.zeros((h, w, 4))
    ol = np.asarray(mask.filter(ImageFilter.MaxFilter(outline * 2 + 1)), dtype=float) / 255.0
    out[..., :3] = np.array([6, 5, 9.])[None, None, :]
    out[..., 3] = ol * 255
    base = arr_to_img(out, 'RGBA')
    sh = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    sa = np.asarray(mask.filter(ImageFilter.MaxFilter(outline * 2 + 1)).filter(ImageFilter.GaussianBlur(3)), dtype=float) / 255.0
    sarr = np.zeros((h, w, 4)); sarr[..., :3] = shadow; sarr[..., 3] = sa * 200
    sh = arr_to_img(sarr, 'RGBA')
    layer = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    if glow:
        ga = np.asarray(mask.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(9)), dtype=float) / 255.0
        garr = np.zeros((h, w, 4)); garr[..., :3] = glow[:3]; garr[..., 3] = ga * glow[3]
        layer.alpha_composite(arr_to_img(garr, 'RGBA'))
    layer.alpha_composite(ImageChops.offset(sh, 2, 3))
    layer.alpha_composite(base)
    fa = np.dstack([np.clip(fill, 0, 255), m * 255])
    layer.alpha_composite(arr_to_img(fa, 'RGBA'))
    return layer

def divider(d, y, x0, x1, col=(150, 128, 80)):
    mid = (x0 + x1) // 2
    for i in range(x0, x1):
        t = abs(i - mid) / float(mid - x0)
        a = int(210 * (1 - t) ** 0.8)
        d.point((i, y), fill=col + (a,)); d.point((i, y + 1), fill=col + (a // 2,))
    d.polygon([(mid - 6, y), (mid, y - 6), (mid + 6, y), (mid, y + 6)], fill=col + (255,))
    d.polygon([(mid - 3, y), (mid, y - 3), (mid + 3, y), (mid, y + 3)], fill=(20, 14, 10, 255))

def make_title():
    TW, TH = 610, 186
    S = 1
    canvas = Image.new('RGBA', (TW, TH), (0, 0, 0, 0))
    fp = 'PirataOne-Regular.ttf'
    size = 80
    while True:
        f1 = font(fp, size)
        wd = f1.getlength('SNAKE REMASTERED:') + 3 * 16
        if wd <= TW - 20 or size < 30:
            break
        size -= 1
    w1 = f1.getlength('SNAKE REMASTERED:') + 3 * 16
    m1 = text_mask((TW, TH), 'SNAKE REMASTERED:', f1, ((TW - w1) / 2, 4), 3, False)
    l1 = stylize(m1, (236, 230, 212), (150, 128, 98), 3, glow=(210, 150, 60, 110), tex_seed=3)
    canvas.alpha_composite(l1)
    f2 = font(fp, 62)
    w2 = f2.getlength('the betrayal') + 2 * 11
    y2 = 4 + int(size * 0.92)
    m2 = text_mask((TW, TH), 'the betrayal', f2, ((TW - w2) / 2, y2), 2, False)
    l2 = stylize(m2, (232, 70, 66), (110, 14, 22), 3, glow=(210, 30, 30, 150), tex_seed=8)
    canvas.alpha_composite(l2)
    d = ImageDraw.Draw(canvas)
    f3 = font('Cinzel[wght].ttf', 17, 600)
    y3 = TH - 24
    divider(d, y3 + 10, 40, 170); divider(d, y3 + 10, TW - 170, TW - 40)
    spaced(d, (TW / 2, y3), 'VITA EDITION', f3, (168, 186, 214, 255), 7, True)
    save(canvas, 'title')
    glow = canvas.copy()
    ga = np.asarray(glow.split()[3], dtype=float)
    save(Image.fromarray(np.dstack([np.full(ga.shape, 255.), np.full(ga.shape, 170.), np.full(ga.shape, 80.), ga * 0.5]).astype(np.uint8), 'RGBA').filter(ImageFilter.GaussianBlur(5)), 'title_glow')
    return TW, TH

# ------------------------------------------------------------- icone (maschere L)
def ic_sword(d):
    d.polygon([(50, 4), (58, 20), (58, 62), (42, 62), (42, 20)], fill=255)
    d.line([(50, 14), (50, 58)], fill=150, width=3)
    d.rounded_rectangle([24, 62, 76, 70], radius=3, fill=255)
    d.rectangle([46, 70, 54, 86], fill=255); d.ellipse([43, 85, 57, 99], fill=255)
def ic_hourglass(d):
    d.polygon([(28, 14), (72, 14), (53, 48), (47, 48)], fill=255)
    d.polygon([(47, 52), (53, 52), (72, 86), (28, 86)], fill=255)
    d.polygon([(40, 24), (60, 24), (51, 40), (49, 40)], fill=120)
    d.polygon([(38, 80), (62, 80), (54, 64), (46, 64)], fill=120)
    d.rounded_rectangle([22, 6, 78, 15], radius=3, fill=255); d.rounded_rectangle([22, 85, 78, 94], radius=3, fill=255)
def ic_snake(d):
    pts = [(50 + 24 * math.sin(t * 2 * math.pi * 1.1 + 0.4) * (0.5 + 0.5 * t), 96 - t * 86) for t in np.linspace(0, 1, 40)]
    for i in range(len(pts) - 1):
        w = 5 + 8 * (1 - abs(i / 39 - 0.55))
        d.line([pts[i], pts[i + 1]], fill=255, width=int(w))
        d.ellipse([pts[i][0] - w / 2, pts[i][1] - w / 2, pts[i][0] + w / 2, pts[i][1] + w / 2], fill=255)
    hx, hy = pts[-1]
    d.ellipse([hx - 12, hy - 8, hx + 12, hy + 10], fill=255); d.ellipse([hx - 2, hy - 3, hx + 5, hy + 4], fill=0)
def ic_skull(d):
    d.ellipse([20, 8, 80, 66], fill=255); d.rounded_rectangle([32, 54, 68, 88], radius=6, fill=255)
    d.ellipse([27, 31, 45, 50], fill=0); d.ellipse([55, 31, 73, 50], fill=0)
    d.polygon([(50, 50), (44, 62), (56, 62)], fill=0)
    for x in (41, 50, 59): d.line([(x, 70), (x, 88)], fill=0, width=2)
def ic_cog(d):
    c = 50
    d.ellipse([c - 30, c - 30, c + 30, c + 30], fill=255)
    for k in range(8):
        a = math.radians(k * 45)
        px, py = c + 36 * math.cos(a), c + 36 * math.sin(a)
        ca, sa = math.cos(a), math.sin(a)
        pts = [(px - 9 * (-sa) - 8 * ca, py - 9 * ca - 8 * sa), (px + 9 * (-sa) - 8 * ca, py + 9 * ca - 8 * sa), (px + 9 * (-sa) + 8 * ca, py + 9 * ca + 8 * sa), (px - 9 * (-sa) + 8 * ca, py - 9 * ca + 8 * sa)]
        d.polygon(pts, fill=255)
    d.ellipse([c - 12, c - 12, c + 12, c + 12], fill=0)
def ic_scroll(d):
    d.rectangle([24, 20, 76, 80], fill=255)
    d.ellipse([16, 10, 84, 30], fill=255); d.ellipse([16, 70, 84, 90], fill=255)
    d.ellipse([22, 14, 78, 26], fill=140); d.ellipse([22, 74, 78, 86], fill=140)
    for y in (38, 48, 58, 68): d.line([(34, y), (66, y)], fill=0, width=3)
ICONS = [ic_sword, ic_hourglass, ic_snake, ic_skull, ic_cog, ic_scroll]

def icon_layer(fn, size, color):
    S = 4
    m = Image.new('L', (100 * S, 100 * S), 0)
    class D:  # scala le coordinate
        def __init__(s): s.d = ImageDraw.Draw(m)
        def __getattr__(s, n):
            f = getattr(s.d, n)
            def w(*a, **k):
                a = list(a)
                a[0] = [v * S for v in a[0]] if isinstance(a[0][0], (int, float)) else [(x * S, y * S) for x, y in a[0]]
                if 'width' in k: k['width'] = int(k['width'] * S)
                if 'radius' in k: k['radius'] = int(k['radius'] * S)
                return f(*a, **k)
            return w
    fn(D())
    m = m.resize((size, size), Image.LANCZOS)
    arr = np.asarray(m, dtype=float) / 255.0
    out = np.zeros((size, size, 4)); out[..., 0] = color[0]; out[..., 1] = color[1]; out[..., 2] = color[2]; out[..., 3] = arr * 255
    return arr_to_img(out, 'RGBA')

def plaque_mask(scale=1):
    m = Image.new('L', (BW, BH), 0); d = ImageDraw.Draw(m)
    x0, y0, x1, y1 = PX0, PY0, PX1, PY1; c = 9
    pts = [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1 - 4, (y0 + y1) / 2), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0 + 4, (y0 + y1) / 2), (x0, y0 + c)]
    d.polygon(pts, fill=255)
    return m, pts

def make_button(label, icon_fn, selected, seed):
    m, pts = plaque_mask()
    ma = np.asarray(m, dtype=float) / 255.0
    n = fbm(BW, BH, 14, 4, seed, 4)
    if selected:
        top, bot = np.array([70, 52, 46.]), np.array([36, 22, 22.])
    else:
        top, bot = np.array([44, 47, 60.]), np.array([26, 28, 38.])
    t = np.linspace(0, 1, BH)[:, None, None]
    fill = (top + (bot - top) * t) * (0.82 + 0.4 * n)[..., None]
    fill = np.broadcast_to(fill, (BH, BW, 3)).copy()
    if selected:
        yy = np.linspace(0, 1, BH)[:, None]
        fill += (np.array([200, 90, 30.])[None, None, :] * (np.clip((yy - 0.45) / 0.55, 0, 1) ** 1.5 * 0.45)[..., None])
    alpha = ma * (255 if selected else 236)
    layer = Image.new('RGBA', (BW, BH), (0, 0, 0, 0))
    if selected:
        gm = m.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(7))
        ga = np.asarray(gm, dtype=float) / 255.0
        garr = np.zeros((BH, BW, 4)); garr[..., 0] = 255; garr[..., 1] = 150; garr[..., 2] = 50; garr[..., 3] = ga * 150
        layer.alpha_composite(arr_to_img(garr, 'RGBA'))
    layer.alpha_composite(arr_to_img(np.dstack([np.clip(fill, 0, 255), alpha]), 'RGBA'))
    d = ImageDraw.Draw(layer)
    edge = (218, 172, 74, 255) if selected else (120, 104, 76, 255)
    inner = (255, 214, 130, 150) if selected else (150, 154, 176, 90)
    d.line(pts + [pts[0]], fill=edge, width=2)
    ip = [(x + (3 if x < BW / 2 else -3) * 1.0, y + (3 if y < BH / 2 else -3) * 1.0) for x, y in pts]
    d.line(ip + [ip[0]], fill=inner, width=1)
    # rivetti
    for (rx, ry) in [(PX0 + 7, PY0 + 6), (PX1 - 7, PY0 + 6), (PX0 + 7, PY1 - 6), (PX1 - 7, PY1 - 6)]:
        d.ellipse([rx - 2, ry - 2, rx + 2, ry + 2], fill=(150, 130, 90, 255) if not selected else (255, 220, 140, 255))
        d.point((rx - 1, ry - 1), fill=(255, 255, 240, 255))
    # medaglione
    mx, my = PX0 + 29, (PY0 + PY1) // 2
    d.ellipse([mx - 18, my - 18, mx + 18, my + 18], fill=(12, 12, 18, 255), outline=(190, 148, 70, 255) if selected else (110, 92, 62, 255), width=2)
    d.ellipse([mx - 14, my - 14, mx + 14, my + 14], outline=(70, 56, 40, 255), width=1)
    ic = icon_layer(icon_fn, 24, (255, 220, 140) if selected else (170, 164, 148))
    layer.alpha_composite(ic, (mx - 12, my - 12))
    # etichetta
    f = font('Cinzel[wght].ttf', 21, 700)
    tm = text_mask((BW, BH), label, f, (PX0 + 58, my - 14), 1.6)
    col_top, col_bot = ((255, 240, 190), (228, 170, 80)) if selected else ((196, 192, 178), (140, 136, 124))
    tl = stylize(tm, col_top, col_bot, 1, glow=(255, 150, 50, 90) if selected else None, tex_seed=seed + 2)
    layer.alpha_composite(tl)
    if selected:
        # ornamenti ai lati
        for sx in (PX1 - 16, ):
            d.polygon([(sx - 6, my), (sx, my - 6), (sx + 6, my), (sx, my + 6)], fill=(255, 210, 120, 255))
            d.polygon([(sx - 3, my), (sx, my - 3), (sx + 3, my), (sx, my + 3)], fill=(60, 20, 10, 255))
    return layer

def make_buttons():
    for i, (lab, fn) in enumerate(zip(LABELS, ICONS)):
        save(make_button(lab, fn, False, 10 + i), 'btn_%d_n' % i)
        save(make_button(lab, fn, True, 40 + i), 'btn_%d_s' % i)
    # barra di luce di selezione
    w, h = BW, BH
    y, x = np.mgrid[0:h, 0:w]
    nx = (x - w / 2) / (w / 2); ny = (y - h / 2) / (h / 2)
    a = np.clip(1 - (nx ** 2 * 0.8 + ny ** 2 * 1.6), 0, 1) ** 1.6
    out = np.zeros((h, w, 4)); out[..., 0] = 255; out[..., 1] = 120; out[..., 2] = 40; out[..., 3] = a * 150
    save(arr_to_img(out, 'RGBA'), 'selector')

def make_hint():
    w, h = 340, 24
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = font('Cinzel[wght].ttf', 13, 600)
    col = (150, 156, 176, 255)
    # croce direzionale
    cx, cy = 14, 12
    d.rectangle([cx - 2, cy - 7, cx + 2, cy + 7], fill=col); d.rectangle([cx - 7, cy - 2, cx + 7, cy + 2], fill=col)
    spaced(d, (28, 5), 'SELECT', f, col, 2)
    # X
    x0 = 150
    d.ellipse([x0 - 9, cy - 9, x0 + 9, cy + 9], outline=col, width=2)
    d.line([x0 - 4, cy - 4, x0 + 4, cy + 4], fill=col, width=2); d.line([x0 - 4, cy + 4, x0 + 4, cy - 4], fill=col, width=2)
    spaced(d, (x0 + 16, 5), 'CONFIRM', f, col, 2)
    save(im, 'hint')

if __name__ == '__main__':
    make_title(); make_buttons(); make_hint()
