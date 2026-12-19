#!/usr/bin/env python3
"""v29 "Descendo a serra de câmbio automático. Seu instinto manda colocar no N pra economizar. Não coloca." — ESTILO V2.
Serra (mundo 'serra': estrada reta descendo, grupo inclinado por s.serraInc), conversível embalado, alavanca P R N D L,
consumo (injeção corta em D x marcha lenta em N), disco de freio esquentando e o certo (D, manual ou L).
O vídeo corta em "...lembra:" e o começo fecha o loop.
Uso: python3 v29_cambio_serra.py [preview]   (TS="1 2 3" escolhe os tempos da prévia)"""
import os, sys, json, math, subprocess, re, random
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor")); sys.path.insert(0, AQUI)
import motor
from motor import (ease, lerp, cartao, colar_animado, palavra_grande, titulo, palavra_em, alinhar_roteiro, rotulo, font, F_BLACK,
                   F_XBOLD, PRETO, BRANCO, VERDE, VERMELHO, AMARELO_VIVO, W, H, FPS)
import grafico2 as g2
from PIL import Image, ImageDraw

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v29_cambio_automatico_n.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v29_narracao.mp3")
PAL_TODO = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v29_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
_ifim = [i for i, p in enumerate(PAL_TODO) if _n(p[0]) == "lembra"][-1]
PAL = PAL_TODO[:_ifim + 1]
DUR = PAL[-1][2] + 0.15
TMP = os.path.join(AQUI, "_tmp_v29"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "29_cambio_serra.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")
VERDE_CLARO = (74, 222, 128)
VERM_CLARO = (248, 113, 113)
AMARELO = (250, 204, 21)
CINZA = (55, 60, 68)


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


def _cl(x):
    return max(0.0, min(1.0, x))


M = {k: T(*v) if isinstance(v, tuple) else T(v) for k, v in {
    "cambio": "câmbio", "seu": "Seu", "n1": ("N", 1), "nao": ("Não", 1), "a": ("A", 1), "embalado": "embalado", "ideia": "ideia",
    "ponto": "ponto", "menos": "menos", "comenta": "Comenta", "e_": ("É", 1), "contrario": "contrário", "d1": ("D", 1),
    "tira": "tira", "injecao": "injeção", "corta": "corta", "nada": "nada", "n2": ("N", 2), "marcha": ("marcha", 1),
    "queimando": "queimando", "pior": "pior", "perde": ("perde", 1), "freio": ("freio", 1), "todo": "Todo", "peso": "peso",
    "esquenta": "esquenta", "forca": "força", "pedal": "pedal", "mole": "mole", "certo": "certo", "d2": ("D", 2),
    "forte": "forte", "manual": "manual", "l": ("L", 1), "segurar": "segurar", "baixa": "baixa", "desengrenado": "desengrenado",
    "infracao": "infração", "media": "média", "porque": "Porque"}.items()}
M["e_pior"] = M["pior"] - 0.4
M["a"] = T("descida", 1) - 0.16
M["e_"] = M["contrario"] - 0.2
M["e_inf"] = M["desengrenado"] - 0.36

# ------------------------------------------------------------------ cena (coordenadas da estrada -> mundo inclinado)
INC = 0.15                                            # inclinação da serra (rad)
CA, SA = math.cos(INC), math.sin(INC)
LDX = 1.8
VEL = 21.0                                            # embalado, ~75 km/h


def R(x, h, z):
    """ponto da estrada (x, altura, z ao longo) -> mundo (o grupo da serra gira -INC em x)"""
    return [x, h * CA + z * SA, -h * SA + z * CA]


def cena(t):
    for nome, a in (("loop", M["porque"]), ("infracao", M["e_inf"]), ("certo", M["certo"] - 0.1), ("pior", M["e_pior"]),
                    ("contrario", M["e_"]), ("comenta", M["comenta"]), ("descida", M["a"])):
        if t >= a:
            return nome
    return "gancho"


def zcarro(t):
    return 60 - VEL * t


def marcha(t):
    """posição da alavanca (0 P, 1 R, 2 N, 3 D, 4 L) e cor do destaque"""
    nome = cena(t)
    if nome in ("gancho", "loop"):
        k = ease(_cl((t - M["n1"] + 0.25) / 0.35)) if nome == "gancho" else 0.0
        return 3 - k, VERMELHO if k > 0.5 else VERDE
    if nome == "descida":
        k = ease(_cl((t - M["ponto"] + 0.1) / 0.35))
        return 3 - k, VERMELHO
    if nome == "comenta":
        return 2, VERMELHO
    if nome == "contrario":
        if t < M["n2"] - 0.1:
            return 3 - (1 - ease(_cl((t - M["d1"] + 0.2) / 0.35))), VERDE
        return 3 - ease(_cl((t - M["n2"] + 0.1) / 0.35)), VERMELHO
    if nome == "pior":
        return 2, VERMELHO
    if nome == "certo":
        if t < M["l"] - 0.2:
            return 3, VERDE
        return 3 + ease(_cl((t - M["l"] + 0.2) / 0.35)), VERDE
    return 2, VERMELHO


def carro(t):
    nome = cena(t)
    z = zcarro(t)
    car = {"conv": True, "cara": "normal", "yaw": 0.0}
    x, y, zz = R(LDX, 0, z)
    car.update({"x": x, "y": y, "z": zz, "pitch": -INC})
    if nome in ("gancho", "loop", "descida"):
        car["cara"] = "nervoso" if (nome != "descida" or t < M["ideia"]) else "feliz"
    elif nome == "comenta":
        car["cara"] = "feliz"
    elif nome == "pior":
        car["freio"] = t >= M["todo"] - 0.3
        car["cara"] = "nervoso" if t < M["pedal"] else "susto"
    elif nome == "certo":
        car["cara"] = "feliz"
    return car


# ------------------------------------------------------------------ câmeras (em coordenadas da estrada)
CORTES_CAM = sorted([
    (0, "chase"), (M["a"], "drone"), (M["ideia"] - 0.1, "rosto"), (M["comenta"], "rosto"), (M["e_"], "chase"),
    (M["corta"] - 0.2, "drone"), (M["n2"] - 0.1, "chase"), (M["e_pior"], "drone"), (M["todo"] - 0.3, "roda"),
    (M["pedal"] - 0.25, "rosto"), (M["certo"] - 0.1, "chase"), (M["forte"] - 0.4, "drone"), (M["l"] - 0.3, "chase"),
    (M["e_inf"], "drone"), (M["porque"], "chase")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["a"], M["comenta"], M["e_"], M["e_pior"], M["certo"] - 0.1, M["e_inf"], M["porque"]]


def camera_nome(t):
    return [n for c, n in CORTES_CAM if c <= t][-1]


def camera(t):
    c0 = [c for c, _ in CORTES_CAM if c <= t][-1]
    nome = camera_nome(t); u = t - c0
    cz = zcarro(t); cx = LDX

    def cam(p, l, fov=50):
        a, b = R(*p), R(*l)
        return {"x": a[0], "y": a[1], "z": a[2], "lx": b[0], "ly": b[1], "lz": b[2], "fov": fov}
    if nome == "chase":
        return cam((cx + 1.1, 3.4, cz + 9.5 - 0.3 * min(u, 3)), (cx - 0.6, 0.6, cz - 30))
    if nome == "drone":                       # do lado do vale: a serra descendo
        return cam((cx + 4.0 - 0.2 * u, 12, cz + 15), (cx + 0.6, -2.0, cz - 22), 52)
    if nome == "rosto":
        return cam((cx - 0.45, 1.95, cz - 2.9), (cx - 0.4, 1.7, cz), 44)
    if nome == "lado":
        return cam((cx + 5.5, 1.5, cz - 3.5), (cx - 0.2, 0.8, cz + 0.8), 48)
    if nome == "roda":                        # roda dianteira direita (lado do guard-rail), freio sofrendo
        return cam((cx + 2.8, 0.8, cz - 3.4), (cx + 0.85, 0.35, cz - 1.3), 44)
    raise ValueError(nome)


def estado(t):
    car = carro(t)
    st = {"mundo": "serra", "serraInc": INC, "look": "v2", "contorno": True, "truck": None, "rig": None, "onc": None, "arrow": None,
          "zona": None, "xis": None, "pick": None, "tri": None, "trucks": {}, "placa": None, "fimFaixa": None, "moto": None,
          "fum": None, "tubo": None, "car": car, "peds": [], "freada": None, "cars": [], "cam": camera(t)}
    cz = zcarro(t)
    st["proj"] = [R(LDX - 0.35, 2.05, cz + 0.1),      # 0 sua cabeça
                  R(LDX + 0.85, 0.4, cz - 1.3),       # 1 roda dianteira direita
                  R(LDX, 1.0, cz)]                    # 2 carro
    return st


# ------------------------------------------------------------------ 2D
LETRAS = ["P", "R", "N", "D", "L"]


def alavanca(pos, cor):
    """painel da alavanca P R N D L com a posição (float) destacada"""
    w, h = 300, 640
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 16, w - 4, h - 4], radius=40, fill=(0, 0, 0, 110))
    d.rounded_rectangle([4, 4, w - 10, h - 10], radius=40, fill=(32, 35, 41), outline=PRETO, width=7)
    f = font(F_BLACK, 84)
    y0, dy = 70, 120
    yy = y0 + pos * dy
    d.rounded_rectangle([40, yy - 52, w - 46, yy + 52], radius=26, fill=cor, outline=BRANCO, width=5)
    for i, l in enumerate(LETRAS):
        y = y0 + i * dy
        sel = abs(pos - i) < 0.5
        tw = d.textlength(l, font=f)
        d.text(((w - 6) / 2 - tw / 2, y - 52), l, font=f, fill=BRANCO if sel else (120, 126, 136))
    return im


def consumo(modo):
    """D: injeção corta, quase nada | N: marcha lenta queimando"""
    w, h = 620, 300
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 16, w - 4, h - 4], radius=34, fill=(0, 0, 0, 110))
    d.rounded_rectangle([4, 4, w - 10, h - 10], radius=34, fill=BRANCO, outline=PRETO, width=7)
    # bomba de combustível
    d.rounded_rectangle([40, 60, 140, 230], radius=12, fill=(239, 68, 68) if modo == "N" else (34, 197, 94), outline=PRETO, width=6)
    d.rectangle([58, 82, 122, 130], fill=BRANCO, outline=PRETO, width=4)
    d.line([(140, 100), (172, 100), (172, 200), (158, 214)], fill=PRETO, width=8)
    f = font(F_BLACK, 46); f2 = font(F_XBOLD, 34)
    d.text((205, 40), "CONSUMO", font=f2, fill=(90, 96, 106))
    nv = 0.06 if modo == "D" else 0.55
    d.rounded_rectangle([205, 92, 575, 142], radius=22, fill=(226, 230, 236), outline=PRETO, width=5)
    d.rounded_rectangle([205, 92, 205 + max(44, 370 * nv), 142], radius=22, fill=(34, 197, 94) if modo == "D" else (239, 68, 68),
                        outline=PRETO, width=5)
    txt = ["INJEÇÃO CORTA:", "QUASE NADA"] if modo == "D" else ["MARCHA LENTA:", "QUEIMANDO"]
    d.text((205, 162), txt[0], font=f2, fill=PRETO)
    d.text((205, 202), txt[1], font=f, fill=(22, 163, 74) if modo == "D" else (220, 38, 38))
    return im


def disco(temp, t):
    """disco de freio esquentando (0 frio .. 1 em brasa) + termômetro"""
    w, h = 560, 560
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 16, w - 4, h - 4], radius=40, fill=(0, 0, 0, 110))
    d.rounded_rectangle([4, 4, w - 10, h - 10], radius=40, fill=BRANCO, outline=PRETO, width=7)
    cx, cy, r = 230, 290, 170
    c0, c1, c2 = (150, 156, 166), (249, 115, 22), (239, 30, 30)
    cor = tuple(int(lerp(a, b, _cl(temp * 2))) for a, b in zip(c0, c1)) if temp < 0.5 else \
        tuple(int(lerp(a, b, _cl(temp * 2 - 1))) for a, b in zip(c1, c2))
    if temp > 0.45:                                       # brilho
        g = int(90 * (temp - 0.45) / 0.55)
        for k in range(6, 0, -1):
            d.ellipse([cx - r - k * 6, cy - r - k * 6, cx + r + k * 6, cy + r + k * 6], fill=(255, 120, 40, 0))
        d.ellipse([cx - r - 18, cy - r - 18, cx + r + 18, cy + r + 18], fill=(255, 140, 60, g))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=cor, outline=PRETO, width=7)
    for i in range(10):
        a = i / 10 * 2 * math.pi + 0.3
        d.ellipse([cx + 118 * math.cos(a) - 10, cy + 118 * math.sin(a) - 10, cx + 118 * math.cos(a) + 10, cy + 118 * math.sin(a) + 10],
                  fill=PRETO)
    d.ellipse([cx - 62, cy - 62, cx + 62, cy + 62], fill=(90, 96, 106), outline=PRETO, width=6)
    for i in range(5):
        a = i / 5 * 2 * math.pi
        d.ellipse([cx + 34 * math.cos(a) - 9, cy + 34 * math.sin(a) - 9, cx + 34 * math.cos(a) + 9, cy + 34 * math.sin(a) + 9], fill=BRANCO)
    d.rounded_rectangle([cx - 60, cy - r - 26, cx + 60, cy - r + 40], radius=12, fill=(220, 38, 38), outline=PRETO, width=6)  # pinça
    if temp > 0.5:                                        # ondas de calor
        for j in range(3):
            x = cx - 60 + j * 60
            pts = [(x + 12 * math.sin(t * 9 + k * 0.9 + j), cy - r - 40 - k * 14) for k in range(6)]
            d.line(pts, fill=(249, 115, 22), width=6)
    # termômetro
    tx = 470
    d.rounded_rectangle([tx - 22, 70, tx + 22, 450], radius=22, fill=(226, 230, 236), outline=PRETO, width=6)
    hh = int(360 * _cl(temp))
    d.rounded_rectangle([tx - 12, 440 - hh, tx + 12, 440], radius=12, fill=cor if temp > 0.1 else (96, 165, 250))
    d.ellipse([tx - 40, 440, tx + 40, 520], fill=cor if temp > 0.1 else (96, 165, 250), outline=PRETO, width=6)
    return im


def colar(img, im, cx, cy, dt, dur=0.3):
    if dt < 0:
        return
    k = ease(_cl(dt / dur))
    esc = 0.6 + 0.4 * k
    im2 = im.resize((max(1, int(im.width * esc)), max(1, int(im.height * esc))))
    if k < 1:
        a = im2.split()[3].point(lambda v: int(v * k)); im2.putalpha(a)
    img.paste(im2, (int(cx - im2.width / 2), int(cy - im2.height / 2)), im2)


def _c(linhas, fundo, cor=BRANCO, tam=56):
    return cartao(linhas if isinstance(linhas, list) else [linhas], fundo=fundo, cor_txt=cor, tam=tam)


CARDS = {
    "embalado": _c("DESCIDA LONGA, CARRO EMBALADO", BRANCO, PRETO, 44), "pior": _c("E PIOR:", BRANCO, PRETO, 60),
    "semfm": _c("PERDE O FREIO MOTOR", VERMELHO, BRANCO, 56), "peso": _c("TODO O PESO NO FREIO", BRANCO, PRETO, 52),
    "forca": _c("ESQUENTA E PERDE A FORÇA", VERMELHO, BRANCO, 48),
    "certo": _c("O CERTO: DESCE EM D", VERDE, BRANCO, 58), "forte": _c("DESCIDA FORTE?", BRANCO, PRETO, 56),
    "manual": _c("MODO MANUAL OU POSIÇÃO L", BRANCO, PRETO, 48), "segura": _c("SEGURA NUMA MARCHA MAIS BAIXA", VERDE, BRANCO, 44),
    "desengr": _c("DESCER DESENGRENADO", BRANCO, PRETO, 56),
}
CORES = {"n": VERM_CLARO, "d": VERDE_CLARO, "l": VERDE_CLARO, "contrário": VERMELHO, "nada": VERDE_CLARO, "queimando": VERMELHO,
         "pior": VERMELHO, "esquenta": VERMELHO, "mole": VERMELHO, "força": VERMELHO, "manual": VERDE_CLARO, "infração": VERMELHO,
         "média": VERMELHO, "serra": AMARELO_VIVO, "economizar": AMARELO_VIVO, "menos": AMARELO_VIVO, "segurar": VERDE_CLARO}


def punch(img, t):
    c = max([c for c in CORTES if c <= t], default=-9)
    k = (t - c) / 0.3
    if k < 1:
        z = 1 + 0.07 * (1 - ease(k))
        w, h = img.size
        cw, ch = int(w / z), int(h / z)
        x0, y0 = (w - cw) // 2, (h - ch) // 2
        img = img.crop((x0, y0, x0 + cw, y0 + ch)).resize((w, h), Image.BILINEAR)
    return img


def sobrepor(img, t, proj):
    img = punch(img, t)
    nome, cn = cena(t), camera_nome(t)
    P = lambda i: tuple(proj[i][:2])

    def tit(linhas, t0, tam=110, fixo=False):
        titulo(img, linhas, 130, 9 if fixo else t - t0, tam=tam)

    def card(k, t0, y=120, x=None):
        colar_animado(img, CARDS[k], x or W / 2, y, t - t0)

    def ok(*i):
        return all(proj[j][2] for j in i)

    pos, cor = marcha(t)
    mostra_alav = nome in ("gancho", "descida", "contrario", "certo") or (nome == "loop")
    if nome == "descida" and t < M["ponto"] - 0.4:
        mostra_alav = False
    if mostra_alav:
        t0 = {"gancho": 0, "descida": M["ponto"] - 0.4, "contrario": M["d1"] - 0.3, "certo": M["certo"] - 0.1, "loop": M["porque"]}[nome]
        colar(img, alavanca(pos, cor), W * 0.83, 870, t - t0 + (0.3 if nome == "gancho" else 0))
    if nome in ("gancho", "loop"):
        if nome == "gancho":
            tit([[("CÂMBIO AUTOMÁTICO", BRANCO)], [("NA SERRA", VERMELHO)]], 0, fixo=True)
            if t >= M["n1"] - 0.2:
                g2.aponta(img, "EM N PRA ECONOMIZAR?", (W * 0.83 - 120, 870), (W * 0.42, 560), t - M["n1"] + 0.2, tam=62)
            if t >= M["nao"] - 0.1:
                g2.carimbo(img, ["NÃO COLOCA!"], W * 0.42, 1120, t - M["nao"] + 0.1, tam=120)
    elif nome == "descida":
        card("embalado", M["a"])
        if ok(0) and cn == "rosto" and t >= M["ideia"] - 0.1:
            g2.balao(img, "EM N GASTA MENOS!", (W * 0.36, P(0)[1]), t - M["ideia"] + 0.1, tam=56, lado=1, dy=-330)
    elif nome == "comenta":
        tit([[("VOCÊ JÁ", BRANCO)], [("FEZ ISSO?", VERMELHO)]], M["comenta"])
    elif nome == "contrario":
        if t < M["d1"] - 0.3:
            g2.carimbo(img, ["É O CONTRÁRIO"], W / 2, 560, t - M["e_"], tam=120)
        elif t < M["n2"] - 0.1:
            if t >= M["injecao"] - 0.15:
                colar(img, consumo("D"), W * 0.36, 400, t - M["injecao"] + 0.15)
        else:
            colar(img, consumo("N"), W * 0.36, 400, t - M["n2"] + 0.1)
    elif nome == "pior":
        if t < M["todo"] - 0.3:
            card("pior", M["e_pior"])
            if t >= M["perde"] - 0.15:
                card("semfm", M["perde"] - 0.15, 250)
        else:
            temp = _cl((t - M["todo"] + 0.3) / (M["forca"] - M["todo"] + 0.3))
            if cn == "roda":
                colar(img, disco(temp, t), W * 0.5, 560, t - M["todo"] + 0.3)
                card("peso", M["todo"] - 0.3)
                if t >= M["esquenta"] - 0.1:
                    g2.onomatopeia(img, "FSSSS!", W * 0.74, 860, t - M["esquenta"] + 0.1, tam=120, rot=8, dur=1.1)
                if t >= M["forca"] - 0.2:
                    card("forca", M["forca"] - 0.2, 980)
            else:
                g2.carimbo(img, ["PEDAL MOLE!"], W / 2, 560, t - M["mole"] + 0.2, tam=130)
    elif nome == "certo":
        card("certo", M["certo"] - 0.1)
        if t >= M["forte"] - 0.2:
            card("forte", M["forte"] - 0.2, 250)
        if t >= M["manual"] - 0.2:
            card("manual", M["manual"] - 0.2, 370)
        if t >= M["segurar"] - 0.2:
            card("segura", M["segurar"] - 0.2, 1180)
    elif nome == "infracao":
        card("desengr", M["e_inf"])
        if t >= M["infracao"] - 0.15:
            g2.carimbo(img, ["INFRAÇÃO", "MÉDIA"], W / 2, 560, t - M["infracao"] + 0.15, tam=130)
    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…"), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
    return img


# ------------------------------------------------------------------ som
def trilha_sfx(caminho):
    import sfx
    tr = sfx.Trilha(DUR)
    tr.add(0, sfx.estrada(DUR + 0.3), 0.045)   # fundo bem baixo (sem chiado)
    tr.add(0, sfx.motor_ronco(DUR + 0.3, 50, 80), 0.03)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.35)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.12, sfx.whoosh(0.25), 0.16)
    for t0 in (M["n1"] - 0.25, M["ponto"] - 0.1, M["d1"] - 0.2, M["n2"] - 0.1, M["l"] - 0.2):
        tr.add(t0, sfx.clique(), 0.6)
    tr.add(M["nao"] - 0.1, sfx.errado(), 0.4)
    tr.add(M["e_"], sfx.errado(), 0.3)
    tr.add(M["injecao"] - 0.15, sfx.certo(), 0.3)
    tr.add(M["n2"] - 0.1, sfx.errado(), 0.3)
    tr.add(M["todo"] - 0.3, sfx.freada(1.6), 0.18)
    tr.add(M["esquenta"] - 0.1, sfx._bp(sfx._ruido(1.2), 2500, 7000) * sfx._env(int(sfx.SR * 1.2), 0.05, 2.0), 0.25)
    tr.add(M["mole"] - 0.2, sfx.errado(), 0.4)
    tr.add(M["certo"] - 0.1, sfx.certo(), 0.35)
    tr.add(M["infracao"] - 0.15, sfx.errado(), 0.4)
    for i, p in enumerate([M["a"], M["e_pior"], M["perde"] - 0.15, M["forca"] - 0.2, M["forte"] - 0.2, M["manual"] - 0.2,
                           M["segurar"] - 0.2, M["e_inf"]]):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.32)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    prev = sys.argv[1:] and sys.argv[1] == "preview"
    ts = ([float(x) for x in os.environ.get("TS", "0.5 2.5 4.3 5.6 7.5 9.5 11.0 13.0 15.0 17.0 19.5 22.5 24.0 25.8 27.6 29.0 31.0 32.6 34.0 35.5 37.0 38.5 40.0 41.5 42.6 44.2 45.2 46.3").split()]
          if prev else [i / FPS for i in range(int(math.ceil(DUR * FPS)))])
    estados = [estado(t) for t in ts]
    json.dump(estados, open(os.path.join(TMP, "e.json"), "w"))
    fr = os.path.join(TMP, "fr_prev" if prev else "fr")
    subprocess.run(["node", os.path.join(MOTOR3D, "render3d.js"), os.path.join(TMP, "e.json"), fr], check=True)
    projs = json.load(open(os.path.join(fr, "proj.json")))
    if prev:
        ims = [sobrepor(Image.open(os.path.join(fr, f"{i+1:06d}.jpg")).convert("RGB"), t, projs[i]).resize((270, 480)) for i, t in enumerate(ts)]
        cols = 7
        sh = Image.new("RGB", (270 * cols, 480 * math.ceil(len(ims) / cols)))
        dr = ImageDraw.Draw(sh)
        for i, (im, t) in enumerate(zip(ims, ts)):
            sh.paste(im, ((i % cols) * 270, (i // cols) * 480)); dr.text(((i % cols) * 270 + 6, (i // cols) * 480 + 4), f"{t:.1f}", fill=(255, 255, 0))
        sh.save(os.path.join(TMP, "contato.png")); print("preview ok"); sys.exit()
    SFX = os.path.join(TMP, "sfx.wav"); trilha_sfx(SFX)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", AUDIO, "-i", SFX, "-filter_complex", "[1:a]" + MIX.format(s=2) + f",afade=t=out:st={DUR - 0.06:.3f}:d=0.06[a]",
           "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-t", f"{DUR:.2f}", "-movflags", "+faststart", SAIDA]
    pp = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i, t in enumerate(ts):
        pp.stdin.write(sobrepor(Image.open(os.path.join(fr, f"{i+1:06d}.jpg")).convert("RGB"), t, projs[i]).tobytes())
    pp.stdin.close(); pp.wait()
    subprocess.run(["rm", "-rf", fr])
    print("OK", SAIDA)
