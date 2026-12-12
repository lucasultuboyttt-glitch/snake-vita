#!/usr/bin/env python3
"""Genera tutto cio' che serve alla cinematica (tranne le 8 illustrazioni finali e l'audio):
 - sottotitoli (PNG), texture FX (nebbia, vignetta), segnaposto delle illustrazioni
 - src/cutscene_data.h (tabella scene/tempi/effetti)
 - docs/anteprima_cutscene.png (anteprima di come apparira')
Uso:  python3 make_cutscene.py [cartella_assets_del_gioco_con_bg_sky_castle]  (serve solo per i segnaposto)
"""
import os, re, sys, glob, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'assets', 'cutscene')
GAME_ASSETS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'assets')
for d in ('sub', 'fx', 'audio', 'voice'):
    os.makedirs(os.path.join(OUT, d), exist_ok=True)

IMG_W, IMG_H = 1056, 600          # misura delle illustrazioni (margine per zoom/pan)
SUB_W, SUB_H = 960, 150
COL = {'N': (240, 232, 214), 'V': (170, 235, 200), 'K': (236, 202, 120)}
LABEL = {'N': None, 'V': 'VESPERA', 'K': 'IL RE'}

# ---------------------------------------------------------------- SCRIPT
# cam = (zoom0, zoom1, pan_x0, pan_y0, pan_x1, pan_y1)   tint = (rgb, alpha, flicker)
# fog = (alpha, velocita' px/s)   emb = (n, rgb, velocita')
# ev  = (frase_ancora, tipo, parametri...)   tipo: shake(mag,dur) flash(rgb,alpha,dur) sfx(id)
SC = [
 dict(id='1', nome='IL REGNO', img='scene1.png', cue=0, cam=(1.00, 1.08, -22, 4, 22, -6),
  tint=((255, 170, 70), 0.06, 0.00), fog=(0.10, 12), emb=(24, (255, 230, 170), 16), lead=1.6, tail=1.2,
  paras=[('N', "Un tempo esisteva un regno prospero, governato da un sovrano il cui potere sembrava non avere fine.")], ev=[]),
 dict(id='2', nome='SAUL', img='scene2.png', cue=1, cam=(1.00, 1.10, 18, 0, -6, -4),
  tint=((255, 150, 60), 0.07, 0.04), fog=(0.08, 8), emb=(12, (255, 190, 90), 12), lead=1.2, tail=1.0,
  paras=[('N', "Alla corte del re viveva un uomo di nome Saul. Era intelligente, ambizioso e convinto di essere sempre un passo avanti a chiunque."),
         ('N', "Aveva imparato a conoscere le debolezze delle persone e a sfruttarle a proprio vantaggio."),
         ('N', "Persino il sovrano, senza rendersene conto, era diventato una delle sue pedine.")], ev=[]),
 dict(id='3', nome="L'INGANNO", img='scene3.png', cue=1, cam=(1.06, 1.06, -24, 2, 24, -2),
  tint=((255, 140, 50), 0.08, 0.05), fog=(0.09, 7), emb=(10, (255, 180, 80), 10), lead=1.0, tail=1.0,
  paras=[('N', "Per anni Saul aveva tessuto le sue trame sotto gli occhi di tutti."),
         ('N', "Mentiva, manipolava e ingannava chiunque si mettesse sulla sua strada."),
         ('N', "E ogni volta riusciva a farla franca."),
         ('N', "Con il passare del tempo, iniziò a credere di essere intoccabile.")], ev=[]),
 dict(id='4a', nome='LA PROMESSA', img='scene4a.png', cue=1, cam=(1.00, 1.07, -10, 0, 12, -4),
  tint=((255, 200, 120), 0.05, 0.01), fog=(0.06, 6), emb=(20, (255, 225, 160), 9), lead=1.0, tail=0.8,
  paras=[('N', "Dopo anni di fiducia, il sovrano decise di fare a Saul una promessa: sarebbe stato lui il suo successore, quando fosse giunto il momento."),
         ('N', "Ma il re aveva cinquant'anni. Saul appena trenta."),
         ('N', "Avrebbe dovuto aspettare forse altri vent'anni prima di ottenere ciò che desiderava."),
         ('N', "E Saul non aveva intenzione di aspettare."),
         ('N', "L'ambizione prese il sopravvento. Decise che avrebbe anticipato la successione, liberandosi del sovrano con le proprie mani.")], ev=[]),
 dict(id='4b', nome='IL TRADIMENTO', img='scene4b.png', cue=2, cam=(1.00, 1.12, 0, 0, 0, -6),
  tint=((80, 110, 200), 0.10, 0.01), fog=(0.08, 5), emb=(8, (200, 210, 255), 8), lead=1.0, tail=1.0,
  paras=[('N', "Grazie alla nuova fiducia del re, Saul aveva ottenuto le chiavi delle stanze reali. Non perse tempo. Quella stessa notte, armato della propria spada, si introdusse nella camera del sovrano mentre dormiva."),
         ('N', "Ma prima che potesse avvicinarsi al letto, le porte si spalancarono."),
         ('N', "Un gruppo di guardie reali irruppe nella stanza, circondando Saul e costringendolo a lasciare cadere la spada."),
         ('N', "Il re si svegliò lentamente. Si alzò dal letto e guardò Saul, ormai privo di ogni possibilità di fuga."),
         ('N', "Poi pronunciò poche parole:"),
         ('K', "“Ti avevo affidato una parte del mio potere. Volevo vedere se fossi degno di riceverne ancora. Ora so che non lo sei mai stato.”"),
         ('N', "La promessa della successione era stata soltanto una prova di fiducia. E Saul l'aveva appena fallita.")],
  ev=[("le porte si spalancarono", 'shake', 9, 0.7), ("le porte si spalancarono", 'flash', (255, 190, 110), 0.45, 0.6), ("le porte si spalancarono", 'sfx', 0),
      ("lasciare cadere la spada", 'sfx', 1), ("lasciare cadere la spada", 'shake', 5, 0.5)]),
 dict(id='5', nome='VESPERA', img='scene5.png', cue=3, cam=(1.02, 1.10, 14, 2, -14, -4),
  tint=((90, 200, 150), 0.09, 0.03), fog=(0.12, 9), emb=(14, (150, 255, 190), 14), lead=1.2, tail=1.0,
  paras=[('N', "Il tradimento di Saul non poteva essere perdonato."),
         ('N', "Il sovrano, ormai certo della sua colpevolezza, non volle concedergli una morte rapida. Aveva deciso per lui una punizione ben peggiore."),
         ('N', "Saul sarebbe stato privato di tutto ciò che aveva desiderato: il potere, il prestigio e persino la sua stessa umanità."),
         ('N', "Per questo, il re ordinò di convocare una donna proveniente da un villaggio lontano."),
         ('N', "Una donna di cui si raccontavano storie oscure. Una donna che conosceva arti proibite e maledizioni dimenticate."),
         ('N', "Il suo nome era Vespera."),
         ('N', "Quando si presentò al cospetto del sovrano, non ebbe bisogno di spiegazioni. Le bastò uno sguardo a Saul per comprendere il motivo della sua convocazione."),
         ('N', "Davanti al re, Vespera pronunciò parole incomprensibili. Un'antica magia avvolse Saul, cancellando lentamente la sua forma umana."),
         ('N', "Da quel momento, l'uomo che aveva tanto desiderato il potere sarebbe stato condannato a strisciare sulla terra, prigioniero di un corpo che non gli apparteneva più.")],
  ev=[("Vespera pronunciò parole incomprensibili", 'sfx', 2), ("Vespera pronunciò parole incomprensibili", 'flash', (140, 255, 190), 0.30, 0.9)]),
 dict(id='6', nome='LA VERA NATURA', img='scene6.png', cue=3, cam=(1.00, 1.12, 0, 4, 0, -6),
  tint=((120, 255, 170), 0.10, 0.06), fog=(0.14, 10), emb=(40, (160, 255, 200), 26), lead=1.0, tail=1.2,
  paras=[('V', "Per anni hai ingannato, manipolato e tradito chiunque ti fosse vicino."),
         ('V', "Hai indossato il volto di un uomo rispettabile, nascondendo ciò che sei sempre stato."),
         ('V', "Ora non avrai più bisogno di fingere."),
         ('V', "Da questo momento, sarai condannato a vivere nella forma che ti appartiene davvero."),
         ('V', "Perché un uomo che ha trascorso la propria vita strisciando nell'ombra non merita altro che diventare ciò che è sempre stato."),
         ('V', "Un serpente."),
         ('N', "L'incantesimo si completa. Saul non è più un uomo.")],
  ev=[("Per anni hai ingannato", 'sfx', 2), ("Un serpente.", 'flash', (170, 255, 210), 0.55, 1.1), ("Un serpente.", 'shake', 7, 0.9),
      ("Saul non è più un uomo.", 'sfx', 4)]),
 dict(id='7', nome="L'INFERNO", img='scene7.png', cue=4, cam=(1.16, 1.00, 0, 8, 0, 0),
  tint=((255, 70, 30), 0.12, 0.06), fog=(0.12, 8), emb=(60, (255, 140, 60), 30), lead=1.2, tail=3.0,
  paras=[('V', "La tua nuova forma sarà soltanto l'inizio della tua condanna."),
         ('V', "Sarai condannato a vagare in luoghi dimenticati da ogni forma di vita, dove ogni passo sarà una tortura e ogni prova una nuova sofferenza."),
         ('V', "Non conoscerai riposo, non troverai conforto. Ogni luogo sarà peggiore del precedente e ogni tentativo di avanzare ti ricorderà la condanna che ti sei meritato."),
         ('V', "Questo sarà il tuo Inferno, Saul."),
         ('V', "E non ci sarà fine alla tua sofferenza.")],
  ev=[("Questo sarà il tuo Inferno", 'sfx', 3), ("Questo sarà il tuo Inferno", 'shake', 6, 1.6), ("Questo sarà il tuo Inferno", 'flash', (255, 90, 40), 0.35, 1.2)]),
]

# ---------------------------------------------------------------- testo -> segmenti
FONT_DIR = glob.glob('/usr/share/fonts/truetype/google-fonts/ofl/cardo')
def font(italic, size):
    cand = []
    for d in FONT_DIR:
        cand += glob.glob(os.path.join(d, '*Italic*.ttf' if italic else '*Regular*.ttf'))
    cand += ['/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf' if italic else '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf']
    return ImageFont.truetype(cand[0], size)

def split_text(text, maxc=112):
    sents = re.split(r'(?<=[.!?:”])\s+', text.strip())
    out, cur = [], ''
    for s in sents:
        if len(s) > maxc:                       # frase lunga: spezza alle virgole
            parts = re.split(r'(?<=[,;])\s+', s)
        else:
            parts = [s]
        for p in parts:
            if cur and len(cur) + 1 + len(p) > maxc:
                out.append(cur); cur = p
            else:
                cur = (cur + ' ' + p).strip()
    if cur: out.append(cur)
    return out

def wrap(draw, text, f, maxw):
    words, lines, cur = text.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if draw.textlength(t, font=f) <= maxw: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def render_sub(text, role, path):
    im = Image.new('RGBA', (SUB_W, SUB_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = font(role != 'N', 29)
    lines = wrap(d, text, f, 840)
    lh = 36
    label = LABEL[role]
    total = len(lines) * lh + (22 if label else 0)
    y0 = SUB_H - 18 - total
    mask = Image.new('L', (SUB_W, SUB_H), 0)
    md = ImageDraw.Draw(mask)
    y = y0
    items = []
    if label:
        lf = font(False, 15)
        items.append((label, lf, y, True)); y += 22
    for ln in lines:
        items.append((ln, f, y, False)); y += lh
    for txt, ff, yy, small in items:
        w = md.textlength(txt, font=ff) + (len(txt) * 3 if small else 0)
        x = (SUB_W - w) / 2
        if small:
            for ch in txt:
                md.text((x, yy), ch, font=ff, fill=255); x += md.textlength(ch, font=ff) + 3
        else:
            md.text((x, yy), txt, font=ff, fill=255)
    shadow = mask.filter(ImageFilter.GaussianBlur(5)).point(lambda v: min(255, int(v * 1.6)))
    im.paste((0, 0, 0, 255), (0, 0), shadow)
    tl = Image.new('RGBA', (SUB_W, SUB_H), (0, 0, 0, 0)); td = ImageDraw.Draw(tl)
    col = COL[role] + (255,)
    for txt, ff, yy, small in items:
        w = td.textlength(txt, font=ff) + (len(txt) * 3 if small else 0)
        x = (SUB_W - w) / 2
        c = tuple(int(v * 0.75) for v in COL[role]) + (255,) if small else col
        if small:
            for ch in txt:
                td.text((x, yy), ch, font=ff, fill=c, stroke_width=2, stroke_fill=(0, 0, 0, 255)); x += td.textlength(ch, font=ff) + 3
        else:
            td.text((x, yy), txt, font=ff, fill=c, stroke_width=2, stroke_fill=(0, 0, 0, 255))
    im = Image.alpha_composite(im, tl)
    im.save(path, optimize=True)

# ---------------------------------------------------------------- FX
def tileable_noise(w, h, sig, seed):
    r = np.random.RandomState(seed).rand(h, w)
    n = gaussian_filter(r, sig, mode='wrap')
    n = (n - n.min()) / (n.max() - n.min())
    return n

def make_fx():
    w, h = 1024, 300
    n = 0.6 * tileable_noise(w, h, 38, 1) + 0.4 * tileable_noise(w, h, 14, 2)
    n = np.clip((n - 0.38) * 2.4, 0, 1)
    yy = np.linspace(0, 1, h)[:, None]
    fade = np.clip(np.sin(yy * math.pi), 0, 1) ** 0.8
    a = (n * fade * 255).astype(np.uint8)
    rgba = np.zeros((h, w, 4), np.uint8); rgba[..., 0:3] = (185, 195, 205); rgba[..., 3] = a
    Image.fromarray(rgba, 'RGBA').save(os.path.join(OUT, 'fx', 'fog.png'), optimize=True)
    sk = Image.new('RGBA', (326, 34), (0, 0, 0, 0)); sd = ImageDraw.Draw(sk)
    sd.rounded_rectangle((0, 0, 325, 33), 8, fill=(8, 8, 12, 190), outline=(150, 130, 90, 220), width=2)
    sd.text((163, 17), 'premi START di nuovo per saltare', font=font(True, 17), fill=(235, 225, 200, 255), anchor='mm')
    sk.save(os.path.join(OUT, 'fx', 'skip.png'), optimize=True)
    W, H = 960, 544
    y, x = np.mgrid[0:H, 0:W]
    d = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2)
    a = np.clip((d - 0.45) / 0.95, 0, 1) ** 1.7 * 235
    rgba = np.zeros((H, W, 4), np.uint8); rgba[..., 3] = a.astype(np.uint8)
    Image.fromarray(rgba, 'RGBA').save(os.path.join(OUT, 'fx', 'vignette.png'), optimize=True)

# ---------------------------------------------------------------- segnaposto illustrazioni
def make_placeholders():
    def L(n):
        p = os.path.join(GAME_ASSETS, n + '.png')
        return Image.open(p).convert('RGBA') if os.path.exists(p) else None
    base = Image.new('RGBA', (960, 544), (10, 12, 20, 255))
    for n in ('sky', 'clouds', 'castle', 'ground', 'foreground'):
        im = L(n)
        if im is None: continue
        if n == 'clouds': base.alpha_composite(im, (0, 0))
        else: base.alpha_composite(im)
    base = base.resize((IMG_W, IMG_H), Image.LANCZOS)
    f = font(False, 30); f2 = font(True, 20)
    grades = {'1': (255, 190, 90), '2': (255, 140, 60), '3': (255, 120, 50), '4a': (255, 210, 140), '4b': (70, 100, 200),
              '5': (80, 200, 140), '6': (110, 255, 170), '7': (255, 70, 30)}
    for i, s in enumerate(SC):
        crop = base.crop((i * 9, i * 4, IMG_W, IMG_H)).resize((IMG_W, IMG_H))
        g = Image.new('RGBA', (IMG_W, IMG_H), grades[s['id']] + (70,))
        im = Image.alpha_composite(crop, g)
        d = ImageDraw.Draw(im)
        d.text((IMG_W // 2, 70), f"SEGNAPOSTO - SCENA {s['id'].upper()}: {s['nome']}", font=f, fill=(255, 255, 255, 230), anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0, 255))
        d.text((IMG_W // 2, 108), "(sostituire con l'illustrazione definitiva: stesso nome file)", font=f2, fill=(230, 230, 230, 220), anchor='mm', stroke_width=2, stroke_fill=(0, 0, 0, 255))
        im.convert('RGB').save(os.path.join(OUT, s['img']), optimize=True)

# ---------------------------------------------------------------- tabella dati C
def cstr(s): return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'
def packrgb(c, a=255): return '0x%02X%02X%02X%02X' % (a, c[2], c[1], c[0])   # formato RGBA8 di vita2d (ABGR)

def build():
    make_fx(); make_placeholders()
    for f in glob.glob(os.path.join(OUT, 'sub', '*.png')): os.remove(f)
    H = ['/* GENERATO da tools/cutscene/make_cutscene.py - non modificare a mano */', '#ifndef CUTSCENE_DATA_H', '#define CUTSCENE_DATA_H', '']
    meta = []
    for s in SC:
        full = ' '.join(t for _, t in s['paras'])
        segs = []
        for role, text in s['paras']:
            for part in split_text(text):
                segs.append((role, part))
        s['segs'] = segs
        assert len(segs) <= 16 and len(s['ev']) <= 16, ('troppi segmenti/eventi', s['id'], len(segs))
        H.append('static const CsSeg SEG_%s[] = {' % s['id'])
        for k, (role, part) in enumerate(segs):
            fn = 'sub/s%s_%02d.png' % (s['id'], k + 1)
            render_sub(part, role, os.path.join(OUT, fn))
            base = max(2.6, len(part) / 13.0) + 0.35
            H.append('  { %s, %d, %.1f, %.2f },' % (cstr('app0:assets/cutscene/' + fn), 'NVK'.index(role), len(part), base))
        H.append('};')
        evs = []
        for e in s['ev']:
            pos = full.find(e[0])
            assert pos >= 0, ('ancora non trovata', e[0])
            frac = min(0.98, (pos + len(e[0])) / len(full))
            typ = e[1]
            if typ == 'shake': evs.append('  { %.3f, 1, 0, %.1f, %.2f },' % (frac, e[2], e[3]))
            elif typ == 'flash': evs.append('  { %.3f, 2, %s, %.2f, %.2f },' % (frac, packrgb(e[2], 255), e[3], e[4]))
            elif typ == 'sfx': evs.append('  { %.3f, 3, 0, %d, 0 },' % (frac, e[2]))
        if not evs: evs = ['  { 2.0, 0, 0, 0, 0 },']
        H.append('static const CsEvent EV_%s[] = {' % s['id']); H += evs; H.append('};')
        H.append('')
        meta.append(len(segs))
    H.append('static const CsScene SCENES[] = {')
    for s, n in zip(SC, meta):
        c = s['cam']; t = s['tint']; fg = s['fog']; em = s['emb']
        nev = len([e for e in s['ev']])
        H.append('  { %s, %s, %d, %d, SEG_%s, %d, EV_%s, %.2ff,%.2ff,%.1ff,%.1ff,%.1ff,%.1ff, %s,%.3ff,%.3ff, %.3ff,%.1ff, %d,%s,%.1ff, %.2ff,%.2ff },' % (
            cstr('app0:assets/cutscene/' + s['img']), cstr('app0:assets/cutscene/voice/scene%s.wav' % s['id']), s['cue'], n, s['id'], nev, s['id'],
            c[0], c[1], c[2], c[3], c[4], c[5], packrgb(t[0], 255), t[1], t[2], fg[0], fg[1], em[0], packrgb(em[1], 255), em[2], s['lead'], s['tail']))
    H.append('};')
    H.append('#define N_SCENES %d' % len(SC))
    H.append('#endif')
    with open(os.path.join(ROOT, 'src', 'cutscene_data.h'), 'w') as fh: fh.write('\n'.join(H) + '\n')
    tot = sum(sum(float(l.split(',')[-1].strip(' },')) for l in []) for _ in [0])
    return SC

# ---------------------------------------------------------------- anteprima
def preview():
    from PIL import ImageEnhance
    fog = Image.open(os.path.join(OUT, 'fx', 'fog.png')); vig = Image.open(os.path.join(OUT, 'fx', 'vignette.png'))
    picks = [('1', 0.4, 0), ('2', 0.5, 1), ('4b', 0.55, 3), ('6', 0.8, 5)]
    tiles = []
    rng = np.random.RandomState(4)
    for sid, u, k in picks:
        s = [x for x in SC if x['id'] == sid][0]
        im = Image.open(os.path.join(OUT, s['img'])).convert('RGBA')
        z0, z1, px0, py0, px1, py1 = s['cam']
        z = z0 + (z1 - z0) * u; px = px0 + (px1 - px0) * u; py = py0 + (py1 - py0) * u
        w, h = int(IMG_W * z), int(IMG_H * z)
        im = im.resize((w, h), Image.LANCZOS)
        x0 = int((w - 960) / 2 - px); y0 = int((h - 544) / 2 - py)
        frame = im.crop((x0, y0, x0 + 960, y0 + 544))
        tint = Image.new('RGBA', (960, 544), s['tint'][0] + (int(255 * s['tint'][1]),))
        frame = Image.alpha_composite(frame, tint)
        fg = fog.copy(); fg.putalpha(fg.getchannel('A').point(lambda v: int(v * s['fog'][0] * 3.2)))
        canvas = Image.new('RGBA', (960, 544), (0, 0, 0, 0)); canvas.alpha_composite(fg, (-120, 280)); canvas.alpha_composite(fg, (904, 280))
        frame = Image.alpha_composite(frame, canvas)
        n, rgb, sp = s['emb']
        d = ImageDraw.Draw(frame)
        for _ in range(n):
            ex, ey = rng.randint(0, 960), rng.randint(60, 540); r = rng.choice([1, 2, 2, 3])
            d.ellipse((ex - r, ey - r, ex + r, ey + r), fill=rgb + (200,))
        frame = Image.alpha_composite(frame, vig)
        grad = Image.new('RGBA', (960, 544), (0, 0, 0, 0)); gd = ImageDraw.Draw(grad)
        for yy in range(340, 544): gd.line((0, yy, 960, yy), fill=(0, 0, 0, int(190 * ((yy - 340) / 204) ** 1.3)))
        frame = Image.alpha_composite(frame, grad)
        sub = Image.open(os.path.join(OUT, 'sub', 's%s_%02d.png' % (sid, k + 1))).convert('RGBA')
        frame.alpha_composite(sub, (0, 544 - 150 - 8))
        tiles.append(frame.convert('RGB'))
    sheet = Image.new('RGB', (1920, 1088))
    for i, t in enumerate(tiles): sheet.paste(t, ((i % 2) * 960, (i // 2) * 544))
    os.makedirs(os.path.join(ROOT, 'docs'), exist_ok=True)
    sheet.resize((1440, 816), Image.LANCZOS).save(os.path.join(ROOT, 'docs', 'anteprima_cutscene.png'))

if __name__ == '__main__':
    build(); preview()
    n = sum(len(glob.glob(os.path.join(OUT, 'sub', 's%s_*.png' % s['id']))) for s in SC)
    chars = sum(len(t) for s in SC for _, t in s['paras'])
    print('sottotitoli:', n, 'caratteri totali:', chars, 'durata stimata senza voce: %.0f s' % (sum(max(2.6, len(p) / 13.0) + 0.35 for s in SC for r, t in s['paras'] for p in split_text(t)) + sum(s['lead'] + s['tail'] for s in SC)))
