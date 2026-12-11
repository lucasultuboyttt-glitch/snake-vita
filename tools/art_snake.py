from art_common import *

SF = 16            # frame dell'animazione
SW, SHT = 380, 345 # dimensione frame
SS = 3             # supersampling
COIL_C = (170, 268)
RX, RY = 118, 56
LIGHT3 = np.array([0.55, -0.60, 0.58]); LIGHT3 /= np.linalg.norm(LIGHT3)

def bez(p0, p1, p2, p3, t):
    u = 1 - t
    return (u**3 * p0[0] + 3*u*u*t * p1[0] + 3*u*t*t * p2[0] + t**3 * p3[0],
            u**3 * p0[1] + 3*u*u*t * p1[1] + 3*u*t*t * p2[1] + t**3 * p3[1])

def spine(ph):
    pts = []  # (x, y, r)
    turns = 1.9; lift = 50.0
    th_end = -math.pi / 2
    th0 = th_end - turns * 2 * math.pi
    n = 230
    for i in range(n):
        s = i / (n - 1)
        th = th0 + s * turns * 2 * math.pi
        rf = 1.0 - 0.38 * s
        x = COIL_C[0] + RX * rf * math.cos(th)
        y = COIL_C[1] + RY * rf * math.sin(th) - lift * s
        r = 2.5 + 13.0 * smooth(min(1, s / 0.38)) + 1.0 * s
        pts.append([x, y, r])
    P0 = (pts[-1][0], pts[-1][1])
    breathe = 1 + 0.03 * math.sin(ph)
    P1 = (P0[0] - 16 + 8 * math.sin(ph), P0[1] - 70)
    P2 = (P0[0] - 40 + 12 * math.sin(ph + 0.9), P0[1] - 140 + 5 * math.sin(2 * ph))
    P3 = (P0[0] + 14 + 8 * math.sin(ph + 1.8), P0[1] - 132 + 6 * math.sin(ph + 0.5))
    m = 70
    for j in range(1, m + 1):
        u = j / m
        x, y = bez(P0, P1, P2, P3, u)
        pts.append([x, y, (15.5 - 3.0 * u) * breathe])
    return pts, P2, P3

def shade_color(v, nrm2, scale_dark, glow):
    # v in [-1,1] lateral offset; nrm2 = 2D normal of the strip
    z = math.sqrt(max(0.0, 1 - v * v))
    n3 = np.array([nrm2[0] * v, nrm2[1] * v, z])
    lam = max(0.0, float(n3 @ LIGHT3))
    alb = np.array([36, 66, 52.])
    col = alb * (0.16 + 1.05 * lam) + np.array([5, 9, 16.])
    rim = (abs(v) ** 5) * max(0.0, float(np.array([nrm2[0] * np.sign(v), nrm2[1] * np.sign(v)]) @ np.array([0.6, -0.8])))
    col += np.array([70, 120, 150.]) * rim * 0.9
    col *= scale_dark
    return col

HS = 1.3
def draw_head(img, P2, P3, ph, f):
    ang = math.atan2(P3[1] - P2[1], P3[0] - P2[0]) + 0.05 * math.sin(ph)
    ca, sa = math.cos(ang), math.sin(ang)
    def T(x, y):
        x *= HS; y *= HS
        return ((P3[0] + x * ca - y * sa) * SS, (P3[1] + x * sa + y * ca) * SS)
    d = ImageDraw.Draw(img)
    # corna
    d.polygon([T(*p) for p in [(10, -15), (-6, -32), (22, -17)]], fill=(78, 70, 58, 255))
    d.polygon([T(*p) for p in [(24, -17), (12, -33), (34, -15)]], fill=(92, 84, 68, 255))
    top = [(0, -12), (10, -15), (22, -17), (34, -15), (46, -12), (58, -8), (68, -5), (75, -1), (74, 3)]
    low = [(70, 6), (60, 10), (46, 14), (30, 16), (14, 15), (0, 13)]
    d.polygon([T(*p) for p in top + low], fill=(26, 52, 42, 255))
    # luce sul dorso
    d.polygon([T(*p) for p in [(2, -11), (10, -14), (22, -16), (34, -14), (46, -11), (58, -7), (68, -4), (60, -4), (46, -6), (30, -8), (12, -8)]], fill=(60, 104, 82, 255))
    d.polygon([T(*p) for p in [(14, -15), (24, -16.5), (34, -14.5), (28, -13), (18, -13)]], fill=(120, 170, 140, 255))
    # mascella inferiore piu' scura
    d.polygon([T(*p) for p in [(72, 5), (60, 10), (46, 14), (30, 16), (14, 15), (0, 13), (0, 8), (30, 10), (60, 6)]], fill=(14, 28, 24, 255))
    # bocca e zanna
    d.line([T(74, 3), T(60, 6), T(44, 6.5), T(36, 9)], fill=(6, 8, 10, 255), width=int(1.6 * SS))
    d.polygon([T(*p) for p in [(58, 5), (61, 5.5), (59.5, 13)]], fill=(226, 218, 190, 255))
    # lingua
    ext = 0.0
    if 5 <= f <= 9:
        ext = math.sin(math.pi * (f - 5) / 4.0)
    if ext > 0.05:
        L = 8 + 26 * ext
        base = (74, 3.5)
        mid = (base[0] + L, 4 + 1.5 * math.sin(ph * 4))
        d.line([T(*base), T(*mid)], fill=(176, 30, 44, 255), width=int(1.7 * SS))
        d.line([T(*mid), T(mid[0] + 7, mid[1] - 4)], fill=(176, 30, 44, 255), width=int(1.4 * SS))
        d.line([T(*mid), T(mid[0] + 7, mid[1] + 4)], fill=(176, 30, 44, 255), width=int(1.4 * SS))
    # narice, arcata sopraccigliare
    nx, ny = T(70, -2); d.ellipse([nx - SS, ny - SS, nx + SS, ny + SS], fill=(4, 6, 8, 255))
    d.polygon([T(*p) for p in [(36, -12), (54, -9), (52, -6.5), (38, -8.5)]], fill=(14, 26, 22, 255))
    # occhio con alone
    glow = Image.new('RGBA', img.size, (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
    ex, ey = T(46, -5.5)
    pul = 0.75 + 0.25 * math.sin(ph)
    rg = 10 * SS
    g.ellipse([ex - rg, ey - rg, ex + rg, ey + rg], fill=(255, 140, 30, int(150 * pul)))
    glow = glow.filter(ImageFilter.GaussianBlur(4 * SS))
    img.alpha_composite(glow)
    d = ImageDraw.Draw(img)
    re = 4.2 * SS
    d.ellipse([ex - re, ey - re, ex + re, ey + re], fill=(255, 196, 64, 255))
    d.ellipse([ex - re * 0.7, ey - re * 0.7, ex + re * 0.7, ey + re * 0.7], fill=(255, 226, 120, 255))
    d.polygon([T(46, -10.3), T(47.1, -5.5), T(46, -0.8), T(44.9, -5.5)], fill=(8, 4, 2, 255))
    # corona spezzata (ambizione di Saul)
    gold = (214, 168, 66, 255); dark = (120, 84, 24, 255)
    d.polygon([T(*p) for p in [(16, -16.5), (44, -13), (44, -10), (16, -13.5)]], fill=gold)
    d.polygon([T(*p) for p in [(18, -16), (21, -26), (25, -16.4)]], fill=gold)
    d.polygon([T(*p) for p in [(27, -16), (31, -29), (35, -15)]], fill=gold)
    d.polygon([T(*p) for p in [(36, -14.6), (38, -21), (40, -19), (41, -14)]], fill=dark)
    gx, gy = T(31, -17.5); d.ellipse([gx - 1.6 * SS, gy - 1.6 * SS, gx + 1.6 * SS, gy + 1.6 * SS], fill=(190, 24, 38, 255))

def snake_frame(f):
    ph = 2 * math.pi * f / SF
    img = Image.new('RGBA', (SW * SS, SHT * SS), (0, 0, 0, 0))
    # ombra a terra
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    sd.ellipse([(COIL_C[0] - RX * 1.18) * SS, (COIL_C[1] + 14) * SS, (COIL_C[0] + RX * 1.18) * SS, (COIL_C[1] + 84) * SS], fill=(0, 0, 0, 190))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9 * SS)))
    d = ImageDraw.Draw(img)
    pts, P2, P3 = spine(ph)
    N = len(pts)
    M = 9
    tl = 0.0
    prev = None
    for i in range(N - 1):
        x0, y0, r0 = pts[i]; x1, y1, r1 = pts[i + 1]
        tx, ty = x1 - x0, y1 - y0
        L = math.hypot(tx, ty) or 1.0
        tx /= L; ty /= L
        nx, ny = -ty, tx
        tl += L
        # scaglie: righe romboidali sfalsate
        for k in range(M):
            va = -1 + 2 * k / M; vb = -1 + 2 * (k + 1) / M
            vm = (va + vb) / 2
            phase = (tl / 7.0 + (k % 2) * 0.5) % 1.0
            sd_ = 0.80 if phase < 0.16 else 1.0
            col = shade_color(vm, (nx, ny), sd_, 0)
            # marcature runiche luminose sul dorso
            mark = 0.0
            seg = (tl % 30.0) / 30.0
            if abs(vm) < 0.30 and 0.30 < seg < 0.62 and i > 40:
                pulse = 0.5 + 0.5 * math.sin(ph - i * 0.045)
                mark = (1 - abs(vm) / 0.30) * (0.35 + 0.65 * pulse)
                col = col * (1 - 0.7 * mark) + np.array([70, 230, 170.]) * (0.7 * mark)
            c = tuple(int(max(0, min(255, v))) for v in col) + (255,)
            q = [((x0 + nx * r0 * va) * SS, (y0 + ny * r0 * va) * SS), ((x0 + nx * r0 * vb) * SS, (y0 + ny * r0 * vb) * SS),
                 ((x1 + nx * r1 * vb) * SS, (y1 + ny * r1 * vb) * SS), ((x1 + nx * r1 * va) * SS, (y1 + ny * r1 * va) * SS)]
            d.polygon(q, fill=c)
    draw_head(img, P2, P3, ph, f)
    return img.resize((SW, SHT), Image.LANCZOS)

def make_snake():
    for f in range(SF):
        save(snake_frame(f), 'snake_%02d' % f)

def make_rune():
    S_ = 800
    im = Image.new('RGBA', (S_, S_), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = S_ // 2
    col = (90, 230, 180, 255)
    for r, w in [(392, 8), (360, 3), (268, 3), (250, 6), (140, 3)]:
        d.ellipse([c - r, c - r, c + r, c + r], outline=col, width=w)
    # triangoli sovrapposti
    for rot in (0, 60):
        pts = [(c + 250 * math.cos(math.radians(rot - 90 + k * 120)), c + 250 * math.sin(math.radians(rot - 90 + k * 120))) for k in range(3)]
        d.polygon(pts, outline=col, width=4)
    # glifi tra gli anelli
    import random
    rg = random.Random(4)
    for k in range(24):
        a = math.radians(k * 15)
        r0, r1 = 282, 346
        cx_, cy_ = c + (r0 + r1) / 2 * math.cos(a), c + (r0 + r1) / 2 * math.sin(a)
        t = (-math.sin(a), math.cos(a)); n_ = (math.cos(a), math.sin(a))
        for _ in range(rg.randint(2, 4)):
            u0 = rg.uniform(-22, 22); v0 = rg.uniform(-26, 26)
            u1 = rg.uniform(-22, 22); v1 = rg.uniform(-26, 26)
            if rg.random() < 0.5: u1 = u0
            else: v1 = v0
            d.line([(cx_ + t[0] * u0 + n_[0] * v0, cy_ + t[1] * u0 + n_[1] * v0), (cx_ + t[0] * u1 + n_[0] * v1, cy_ + t[1] * u1 + n_[1] * v1)], fill=col, width=5)
    for k in range(12):
        a = math.radians(k * 30 + 15)
        d.line([(c + 140 * math.cos(a), c + 140 * math.sin(a)), (c + 250 * math.cos(a), c + 250 * math.sin(a))], fill=col, width=2)
    glow = im.filter(ImageFilter.GaussianBlur(10))
    im = Image.alpha_composite(glow, im)
    im = im.resize((380, 112), Image.LANCZOS)
    save(im, 'rune')

if __name__ == '__main__':
    make_snake(); make_rune()
