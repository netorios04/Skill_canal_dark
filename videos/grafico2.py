"""Camada gráfica do estilo v2: medida dentro da cena, onomatopeia, carimbo, balão de fala.
Tudo desenha direto num PIL.Image RGB (1080x1920) e aceita dt (tempo desde que apareceu) pra animar a entrada."""
import math, os, sys, random
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "motor"))
from motor import F_BLACK, F_XBOLD, BRANCO, PRETO, VERMELHO, VERDE, AMARELO_VIVO, ease

TINTA = (20, 16, 12)


def _f(px, fonte=F_BLACK):
    return ImageFont.truetype(fonte, int(px))


def _pop(dt, dur=0.22, exc=0.18):
    """escala de entrada com leve passada do ponto (1+exc) e volta a 1"""
    if dt >= dur:
        return 1.0
    k = max(0.0, dt / dur)
    return (1 + exc) * ease(k) if k < 0.7 else 1 + exc * (1 - (k - 0.7) / 0.3)


def _texto_contorno(d, xy, s, fonte, cor, borda=TINTA, larg=8, anchor="mm"):
    d.text(xy, s, font=fonte, fill=cor, anchor=anchor, stroke_width=larg, stroke_fill=borda)


def _colar_escala(base, lay, cx, cy, esc, rot=0.0):
    if esc <= 0.02:
        return
    im = lay
    if rot:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    if abs(esc - 1) > 1e-3:
        im = im.resize((max(1, int(im.width * esc)), max(1, int(im.height * esc))), Image.BICUBIC)
    base.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)), im)


# ------------------------------------------------------------------ medida dentro da cena ("11 m" com seta dupla)
def medida(base, p1, p2, texto, dt, cor=BRANCO, larg=18, tam=88, lado=-1):
    """seta dupla entre dois pontos da tela (já projetados) + rótulo; cresce do meio pras pontas"""
    k = ease(min(1.0, max(0.0, dt / 0.3)))
    if k <= 0:
        return
    (x1, y1), (x2, y2) = p1, p2
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    a = (mx + (x1 - mx) * k, my + (y1 - my) * k)
    b = (mx + (x2 - mx) * k, my + (y2 - my) * k)
    lay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    ang = math.atan2(b[1] - a[1], b[0] - a[0])

    def ponta(p, sentido):
        L, A = 52, 0.55
        ax = p[0] - sentido * L * math.cos(ang - A), p[1] - sentido * L * math.sin(ang - A)
        bx = p[0] - sentido * L * math.cos(ang + A), p[1] - sentido * L * math.sin(ang + A)
        return [p, ax, bx]
    for w, c in ((larg + 10, TINTA), (larg, cor)):
        d.line([a, b], fill=c, width=w)
    for p, sg in ((b, 1), (a, -1)):
        tri = ponta(p, sg)
        d.polygon(tri, fill=cor, outline=TINTA, width=5)
    base.paste(lay, (0, 0), lay)
    if k > 0.6:
        nx, ny = -math.sin(ang), math.cos(ang)
        tx, ty = mx + lado * nx * (tam * 0.9), my + lado * ny * (tam * 0.9)
        t = Image.new("RGBA", (900, 220), (0, 0, 0, 0))
        _texto_contorno(ImageDraw.Draw(t), (450, 110), texto, _f(tam), cor, larg=9)
        _colar_escala(base, t, tx, ty, _pop(dt - 0.18, 0.2, 0.25))


# ------------------------------------------------------------------ onomatopeia em estouro de quadrinho
def _estrela(cx, cy, r1, r2, n, seed):
    rnd = random.Random(seed)
    pts = []
    for i in range(n * 2):
        a = i * math.pi / n + rnd.uniform(-0.08, 0.08)
        r = (r1 if i % 2 == 0 else r2) * rnd.uniform(0.88, 1.08)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def onomatopeia(base, texto, cx, cy, dt, tam=150, fundo=AMARELO_VIVO, cor=VERMELHO, rot=-8, seed=7, dur=0.9):
    if dt < 0 or dt > dur:
        return
    S = 760
    lay = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.polygon(_estrela(S / 2, S / 2, 330, 215, 13, seed), fill=fundo, outline=TINTA, width=14)
    _texto_contorno(d, (S / 2, S / 2), texto, _f(tam), cor, larg=10)
    esc = _pop(dt, 0.16, 0.3) * 0.62
    if dt > dur - 0.15:
        esc *= max(0.0, (dur - dt) / 0.15)
    _colar_escala(base, lay, cx, cy, esc, rot + 3 * math.sin(dt * 22) * (1 - min(1, dt / 0.4)))


# ------------------------------------------------------------------ carimbo (bate de cima e fica torto)
def carimbo(base, linhas, cx, cy, dt, cor=VERMELHO, tam=92, rot=-11):
    if dt < 0:
        return
    f = _f(tam)
    larg = max(f.getlength(l) for l in linhas) + 90
    alt = len(linhas) * tam * 1.08 + 70
    lay = Image.new("RGBA", (int(larg), int(alt)), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([6, 6, larg - 6, alt - 6], radius=22, fill=(255, 255, 255, 225), outline=cor + (255,), width=12)
    d.rounded_rectangle([20, 20, larg - 20, alt - 20], radius=14, outline=cor + (255,), width=4)
    for i, l in enumerate(linhas):
        d.text((larg / 2, 35 + tam * 0.54 + i * tam * 1.08), l, font=f, fill=cor + (255,), anchor="mm")
    # textura de tinta falhada
    rnd = random.Random(len(linhas[0]))
    px = lay.load()
    for _ in range(int(larg * alt / 55)):
        x, y = rnd.randrange(lay.width), rnd.randrange(lay.height)
        r, g, b, a = px[x, y]
        if a and (r, g, b) == cor:
            px[x, y] = (255, 255, 255, 225)
    if dt < 0.14:
        esc = 1.9 - 0.9 * ease(dt / 0.14)
    else:
        esc = 1.0 - 0.05 * math.exp(-(dt - 0.14) * 18) * math.cos((dt - 0.14) * 40)
    _colar_escala(base, lay, cx, cy, esc, rot)


# ------------------------------------------------------------------ balão de fala apontando pra cabeça do motorista
def balao(base, texto, ancora, dt, tam=64, lado=1, dy=-230):
    if dt < 0:
        return
    f = _f(tam)
    tw = f.getlength(texto)
    bw, bh = tw + 80, tam + 64
    ax, ay = ancora
    bx, by = ax + lado * (bw / 2 + 30), ay + dy
    S = int(max(bw, bh) * 2 + 400)
    lay = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    o = S / 2
    # rabicho
    rb = [(o - lado * bw * 0.18, o + bh / 2 - 8), (o - lado * bw * 0.02, o + bh / 2 - 8),
          (o + (ax - bx) * 0.75, o + (ay - by) * 0.75)]
    d.polygon(rb, fill=BRANCO, outline=TINTA, width=9)
    d.rounded_rectangle([o - bw / 2, o - bh / 2, o + bw / 2, o + bh / 2], radius=int(bh / 2.2), fill=BRANCO, outline=TINTA, width=9)
    d.polygon([(rb[0][0] + lado * 8, rb[0][1] - 9), (rb[1][0] - lado * 8, rb[1][1] - 9), (rb[2][0] * 0.0 + (rb[0][0] + rb[1][0]) / 2, rb[0][1] + 6)], fill=BRANCO)
    d.text((o, o + 2), texto, font=f, fill=TINTA, anchor="mm")
    _colar_escala(base, lay, bx, by, _pop(dt, 0.2, 0.2))


def aponta(base, texto, alvo, de, dt, cor=AMARELO_VIVO, tam=84):
    """rótulo com seta grossa apontando pra um ponto da cena (de = onde fica o texto)"""
    if dt < 0:
        return
    W = base.size[0]
    k = ease(min(1.0, max(0.0, dt / 0.3)))
    lay = Image.new("RGBA", base.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    (ax, ay), (bx, by) = de, alvo
    ax = max(260, min(W - 260, ax))
    ex, ey = ax + (bx - ax) * k, ay + (by - ay) * k
    ang = math.atan2(ey - ay, ex - ax)
    for w, cc in ((30, TINTA), (18, cor)):
        d.line([(ax, ay), (ex - 30 * math.cos(ang), ey - 30 * math.sin(ang))], fill=cc, width=w)
    tri = [(ex, ey), (ex - 62 * math.cos(ang - 0.5), ey - 62 * math.sin(ang - 0.5)), (ex - 62 * math.cos(ang + 0.5), ey - 62 * math.sin(ang + 0.5))]
    d.polygon(tri, fill=cor, outline=TINTA, width=6)
    base.paste(lay, (0, 0), lay)
    t = Image.new("RGBA", (1000, 240), (0, 0, 0, 0))
    _texto_contorno(ImageDraw.Draw(t), (500, 120), texto, _f(tam), cor, larg=10)
    _colar_escala(base, t, ax, ay - tam * 0.75, _pop(dt, 0.22, 0.25))


# ------------------------------------------------------------------ etiqueta amarela de contexto (topo da tela; só visual)
def etiqueta(base, texto, cx, cy, dt, tam=58, rot=-2.5, fundo=(255, 214, 10), cor=TINTA):
    """plaquinha amarela com borda preta e sombra dura, entra com um 'pop'. Conta a história sem narração."""
    if dt < 0:
        return
    f = _f(tam)
    larg = f.getlength(texto) + 70
    alt = tam * 1.25 + 34
    lay = Image.new("RGBA", (int(larg) + 14, int(alt) + 14), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([10, 10, larg + 10, alt + 10], radius=16, fill=(20, 20, 24, 255))          # sombra dura
    d.rounded_rectangle([2, 2, larg, alt], radius=16, fill=fundo + (255,), outline=(20, 20, 24, 255), width=7)
    d.text((larg / 2 + 1, alt / 2 + 3), texto, font=f, fill=cor + (255,) if len(cor) == 3 else cor, anchor="mm")
    _colar_escala(base, lay, cx, cy, _pop(dt), rot)
