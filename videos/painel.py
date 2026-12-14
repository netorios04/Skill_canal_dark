"""Painéis 2D (HUD) desenhados por cima do 3D: velocímetro, chave, câmbio, tapete."""
import math
from PIL import Image, ImageDraw
from motor import _font, F_BLACK, F_XBOLD, texto_tam, BRANCO, PRETO, VERMELHO, VERDE, AMARELO_VIVO, colar_animado

FUNDO = (22, 24, 31, 235)


def _base(w, h):
    im = Image.new("RGBA", (w + 24, h + 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([12, 18, w + 12, h + 18], radius=46, fill=(0, 0, 0, 110))
    d.rounded_rectangle([6, 6, w + 6, h + 6], radius=46, fill=FUNDO, outline=BRANCO, width=6)
    return im, d


def _txt(d, x, y, s, px, cor, fonte=F_BLACK, contorno=0):
    f = _font(fonte, px)
    w, h, off = texto_tam(s, f)
    d.text((x - w / 2 - off[0], y - h / 2 - off[1]), s, font=f, fill=cor, stroke_width=contorno, stroke_fill=PRETO)


def _xis(d, cx, cy, r, larg=26):
    for a in (1, -1):
        d.line([cx - r, cy - a * r, cx + r, cy + a * r], fill=VERMELHO, width=larg)


def _check(d, cx, cy, r, larg=24):
    d.line([cx - r, cy, cx - r * 0.3, cy + r * 0.7, cx + r, cy - r * 0.7], fill=VERDE, width=larg, joint="curve")


def velocimetro(kmh, maximo=180, rotulo="KM/H", alerta=100, escala=1):
    """mostrador redondo; ponteiro e número"""
    w = h = 460
    im, d = _base(w, h)
    cx, cy, r = 6 + w / 2, 6 + h / 2 + 20, 175
    a0, a1 = 135, 405
    d.arc([cx - r, cy - r, cx + r, cy + r], a0, a1, fill=(80, 84, 96), width=20)
    frac_al = alerta / maximo
    d.arc([cx - r, cy - r, cx + r, cy + r], a0 + (a1 - a0) * frac_al, a1, fill=VERMELHO, width=20)
    passo = maximo / 9
    for j in range(10):
        i = j * passo
        a = math.radians(a0 + (a1 - a0) * i / maximo)
        d.line([cx + (r - 36) * math.cos(a), cy + (r - 36) * math.sin(a), cx + (r - 14) * math.cos(a), cy + (r - 14) * math.sin(a)],
               fill=BRANCO, width=6)
    v = max(0.0, min(maximo, kmh))
    a = math.radians(a0 + (a1 - a0) * v / maximo)
    cor = VERMELHO if kmh > alerta else AMARELO_VIVO
    d.line([cx, cy, cx + (r - 30) * math.cos(a), cy + (r - 30) * math.sin(a)], fill=cor, width=14)
    d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=cor)
    _txt(d, cx, cy + 95, f"{kmh / escala:.0f}" if escala == 1 else f"{kmh / escala:.1f}", 96, cor, contorno=4)
    _txt(d, cx, cy + 160, rotulo, 34, BRANCO, F_XBOLD)
    return im


def chave(ligada=True, xis=False, ok=False, giro=0.0):
    """ignição: miolo com a chave; giro 0 = ligada (ON), 1 = desligada (OFF)"""
    w = h = 400
    im, d = _base(w, h)
    cx, cy, r = 6 + w / 2, 6 + h / 2 - 10, 120
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(60, 64, 74), outline=(150, 154, 164), width=10)
    _txt(d, cx - 130, cy - 135, "OFF", 34, BRANCO, F_XBOLD)
    _txt(d, cx + 130, cy - 135, "ON", 34, VERDE, F_XBOLD)
    a = math.radians(-45 - 90 * giro)                      # ON aponta pra cima-direita, OFF pra cima-esquerda
    ux, uy = math.cos(a), math.sin(a)
    px, py = -uy, ux
    L, Lw = 105, 22
    pts = [(cx - ux * L - px * Lw, cy - uy * L - py * Lw), (cx + ux * L - px * Lw, cy + uy * L - py * Lw),
           (cx + ux * L + px * Lw, cy + uy * L + py * Lw), (cx - ux * L + px * Lw, cy - uy * L + py * Lw)]
    d.polygon(pts, fill=(215, 218, 224), outline=PRETO)
    d.ellipse([cx + ux * L - 40, cy + uy * L - 40, cx + ux * L + 40, cy + uy * L + 40], fill=(215, 218, 224), outline=PRETO, width=4)
    _txt(d, cx, cy + 165, "CHAVE", 40, BRANCO, F_XBOLD)
    if xis:
        _xis(d, cx, cy, 150, 30)
    if ok:
        _check(d, cx + 120, cy + 110, 60)
    return im


def cambio(sel="D"):
    """automático P R N D, com a letra escolhida acesa"""
    w, h = 300, 560
    im, d = _base(w, h)
    cx = 6 + w / 2
    for i, l in enumerate("PRND"):
        y = 6 + 90 + i * 115
        if l == sel:
            d.rounded_rectangle([cx - 85, y - 50, cx + 85, y + 50], radius=24, fill=VERDE if l == "N" else (80, 84, 96))
        _txt(d, cx, y, l, 92, BRANCO if l == sel else (120, 124, 134))
    return im


def tapete(modo="solto", k=1.0):
    """pedal + tapete: 'solto' (tapete subiu e prende o pedal), 'preso' (ganchos), 'dois' (um em cima do outro)"""
    w, h = 460, 460
    im, d = _base(w, h)
    ox, oy = 6, 6
    chao = oy + 380
    d.rectangle([ox + 40, chao, ox + w - 40, chao + 20], fill=(60, 64, 74))
    # pedal do acelerador (de pé, inclinado)
    px0 = ox + 250
    d.line([px0 + 40, oy + 90, px0 + 10, oy + 200], fill=(150, 154, 164), width=16)        # haste
    d.rounded_rectangle([px0 - 40, oy + 190, px0 + 40, oy + 330], radius=16, fill=(40, 42, 48), outline=(170, 174, 184), width=6)
    if modo == "solto":
        sobe = 120 * k
        d.polygon([(ox + 60, chao), (px0 + 70, chao), (px0 + 70, chao - sobe), (px0 - 20, chao - sobe - 20 * k), (ox + 60, chao - 10)],
                  fill=(150, 70, 40), outline=PRETO)
        d.ellipse([px0 - 70, oy + 200, px0 + 90, oy + 360], outline=VERMELHO, width=12)
    elif modo == "preso":
        d.rectangle([ox + 60, chao - 18, px0 + 110, chao], fill=(150, 70, 40), outline=PRETO)
        for gx in (ox + 100, px0 + 60):
            d.ellipse([gx - 16, chao - 26, gx + 16, chao + 6], fill=(240, 240, 240), outline=PRETO, width=4)
        _check(d, ox + 120, oy + 110, 60)
    elif modo == "dois":
        d.rectangle([ox + 60, chao - 18, px0 + 110, chao], fill=(150, 70, 40), outline=PRETO)
        d.polygon([(ox + 80, chao - 18), (px0 + 100, chao - 18), (px0 + 100, chao - 18 - 70 * k), (px0 + 30, chao - 30 - 80 * k),
                   (ox + 80, chao - 34)], fill=(70, 90, 160), outline=PRETO)
        _xis(d, ox + 120, oy + 110, 60, 22)
    _txt(d, ox + w / 2, oy + 40, "TAPETE", 40, BRANCO, F_XBOLD)
    return im


def colar(base, im, cx, top, dt):
    colar_animado(base, im, cx, top, dt, dur=0.3)


def som(k=1.0, xis=False):
    """alto-falante com o volume subindo (k 0..1)"""
    w = h = 400
    im, d = _base(w, h)
    cx, cy = 6 + w / 2 - 50, 6 + h / 2 - 10
    d.polygon([(cx - 90, cy - 40), (cx - 40, cy - 40), (cx + 20, cy - 100), (cx + 20, cy + 100), (cx - 40, cy + 40), (cx - 90, cy + 40)], fill=BRANCO)
    for i in range(3):
        if k > i / 3:
            r = 70 + 45 * i
            d.arc([cx + 20 - r, cy - r, cx + 20 + r, cy + r], -45, 45, fill=AMARELO_VIVO, width=18)
    _txt(d, 6 + w / 2, 6 + h - 48, "SOM", 40, BRANCO, F_XBOLD)
    if xis:
        _xis(d, 6 + w / 2, 6 + h / 2, 140)
    return im


def janela(k=1.0, xis=False):
    """janela do carro abrindo (vidro desce, k 0..1) e vento entrando"""
    w = h = 400
    im, d = _base(w, h)
    x0, y0, x1, y1 = 70, 90, 340, 290
    d.polygon([(x0 + 60, y0), (x1, y0), (x1, y1), (x0, y1)], outline=BRANCO, fill=(40, 44, 56), width=10)
    topo = y0 + 12 + (y1 - y0 - 24) * k
    d.polygon([(x0 + 60 + 50 * (topo - y0) / (y1 - y0) - 40 * 0, topo), (x1 - 10, topo), (x1 - 10, y1 - 10), (x0 + 16, y1 - 10)], fill=(140, 190, 230))
    for i in range(3):
        if k > 0.3:
            yy = y0 + 30 + 45 * i
            d.line([x0 + 80 + 30 * i, yy, x0 + 210 + 30 * i, yy], fill=BRANCO, width=8)
    _txt(d, 6 + w / 2, 6 + h - 48, "JANELA", 40, BRANCO, F_XBOLD)
    if xis:
        _xis(d, 6 + w / 2, 6 + h / 2, 140)
    return im


def cafe(fumaca=0.0):
    """xícara de café com vapor"""
    w = h = 400
    im, d = _base(w, h)
    cx, cy = 6 + w / 2 - 20, 6 + h / 2 + 40
    d.rounded_rectangle([cx - 90, cy - 70, cx + 80, cy + 70], radius=30, fill=BRANCO)
    d.ellipse([cx + 55, cy - 40, cx + 135, cy + 40], outline=BRANCO, width=18)
    d.ellipse([cx - 80, cy - 82, cx + 70, cy - 52], fill=(110, 62, 30))
    for i, dx in enumerate((-45, 0, 45)):
        off = 10 * math.sin(fumaca * 6 + i)
        d.line([cx + dx + off, cy - 100, cx + dx - off, cy - 140, cx + dx + off, cy - 175], fill=(220, 220, 220), width=10, joint="curve")
    _txt(d, 6 + w / 2, 6 + h - 40, "CAFÉ", 40, BRANCO, F_XBOLD)
    return im


def relogio(texto="20 MIN", frac=1.0, cor=VERDE):
    """relógio com arco preenchendo e o tempo no meio"""
    w = h = 400
    im, d = _base(w, h)
    cx, cy, r = 6 + w / 2, 6 + h / 2 - 15, 140
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(80, 84, 96), width=22)
    if frac > 0:
        d.arc([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * min(1.0, frac), fill=cor, width=22)
    _txt(d, cx, cy, texto, 62 if len(texto) > 4 else 84, BRANCO, contorno=3)
    return im


def cronometro(seg, maximo=3.0, rotulo="O SEGUNDO ERRADO"):
    """a assinatura do canal: cronômetro vermelho contando o segundo errado"""
    w, h = 460, 470
    im, d = _base(w, h)
    cx, cy, r = 6 + w / 2, 6 + 200, 150
    d.rounded_rectangle([cx - 30, cy - r - 46, cx + 30, cy - r - 14], radius=8, fill=VERMELHO)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(80, 84, 96), width=20)
    d.arc([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * min(1.0, seg / maximo), fill=VERMELHO, width=20)
    _txt(d, cx, cy, f"{seg:.1f}s".replace(".", ","), 96, VERMELHO, contorno=4)
    _txt(d, cx, 6 + h - 48, rotulo, 40, BRANCO, F_XBOLD)
    return im
