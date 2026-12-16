#!/usr/bin/env python3
"""v19 "A roda caiu do asfalto pro acostamento. Não puxa." — ESTILO V2 (marca/estilo_v2.md).
Rodovia de mão dupla com o asfalto mais alto que o acostamento de terra (mundo 'degrau' do cena.html).
O vídeo corta em "...lembra:" e o começo fecha o loop.
Uso: python3 v19_roda.py [preview]   (TS="1 2 3" escolhe os tempos da prévia)"""
import os, sys, json, math, subprocess, re
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor")); sys.path.insert(0, AQUI)
import motor
from motor import (ease, lerp, cartao, colar_animado, palavra_grande, titulo, palavra_em, alinhar_roteiro,
                   PRETO, BRANCO, VERDE, VERMELHO, AMARELO_VIVO, F_XBOLD, W, H, FPS)
import grafico2 as g2, painel
from PIL import Image, ImageDraw

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v19_roda_acostamento.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v19_narracao.mp3")
PAL_TODO = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v19_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
_ifim = [i for i, p in enumerate(PAL_TODO) if _n(p[0]) == "lembra"][-1]      # corta em "lembra:" -> loop
PAL = PAL_TODO[:_ifim + 1]
DUR = PAL[-1][2] + 0.15
TMP = os.path.join(AQUI, "_tmp_v19"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "19_roda_acostamento.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")
VERDE_CLARO = (74, 222, 128)


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


def _cl(x):
    return max(0.0, min(1.0, x))


M = {k: T(*v) if isinstance(v, tuple) else T(v) for k, v in {
    "caiu": "caiu", "seu": "Seu", "puxar": "puxar", "nao": "Não", "rodovia": "Rodovia", "cem": "cem", "voce": "Você",
    "segundo": "segundo", "rodas": "rodas", "degrau": "degrau", "treme": "treme", "comenta": "Comenta",
    "puxaria": "puxaria", "se": ("Se", 2), "tranco": "tranco", "bate": "bate", "sobe": "sobe", "jogado": "jogado",
    "direto": "Direto", "contramao": "contramão", "certo": "certo", "firme": "firme", "tira": "Tira",
    "sem": ("sem", 1), "freio": "freio", "deixa": "deixa", "quando": "Quando", "retrovisor": "retrovisor",
    "volta2": ("volta", 2), "suave": "suave", "degrau3": ("degrau", 3), "mas": "Mas", "entao": "Então", "lembra": "lembra"}.items()}
M["o_certo"] = M["certo"] - 0.18
M["o_deg"] = M["degrau3"] - 0.08

# ------------------------------------------------------------------ cinemática
HD = 0.2                       # altura do degrau (igual ao cena.html)
WH = 0.85                      # meia bitola do carro
ROLL = -math.atan(HD / (2 * WH))
XA, XS = 1.8, 3.15             # centro da faixa / carro com as rodas da direita no acostamento
V = 100 / 3.6


def jit(t, amp):
    return amp * (math.sin(t * 47) + 0.6 * math.sin(t * 83 + 1.3) + 0.4 * math.sin(t * 131 + 0.4))


def surto(t):
    """a tremedeira só aparece em surtos curtos (roda caindo, "treme todo", raspando no degrau); fora deles, parado"""
    jan = [(0.25, 0.85), (M["degrau"] - 0.05, M["degrau"] + 0.5), (M["treme"] - 0.15, M["treme"] + 0.85),
           (TY, TY + 0.5), (TS - 0.35, TS)]
    e = 0.0
    for a, b in jan:
        if a <= t < b:
            u = (t - a) / (b - a)
            e = max(e, min(1.0, u / 0.15, (1 - u) / 0.3))
    return e


def caido(t, x, k, treme=1.0, yaw=0.0):
    """carro com k (0..1) das rodas da direita caídas no acostamento"""
    treme *= surto(t)
    return {"x": x, "y": HD - HD / 2 * k + 0.012 * jit(t, treme * k), "roll": ROLL * k + 0.018 * jit(t + 0.7, treme * k),
            "pitch": 0.006 * jit(t + 2.1, treme * k), "yaw": yaw}


def derivando(t, t0, t1, x0=XA, x1=XS):
    """vai escorregando pra direita e cai no degrau quando a roda passa da beirada"""
    u = _cl((t - t0) / (t1 - t0))
    x = lerp(x0, x1, ease(u))
    k = _cl((x - (3.6 - WH)) / (XS - (3.6 - WH)))
    return caido(t, x, k, yaw=-0.05 * math.sin(math.pi * u))


TY = M["tranco"] + 0.45        # o tranco no volante
TS = M["sobe"] - 0.12          # a roda sobe de uma vez


def errado(t):
    """o jeito errado: tranco, roda raspa no degrau, sobe de uma vez e o carro vai pra contramão"""
    if t < TY:
        return caido(t, XS, 1.0)
    if t < TS:
        u = _cl((t - TY) / 0.5)
        c = caido(t, XS - 0.12 * u, 1.0, treme=1.8, yaw=0.16 * ease(u))
        return c
    u = (t - TS)
    hop = _cl(u / 0.45)
    yaw = 0.16 + 0.55 * ease(_cl(u / 0.6)) + 0.35 * ease(_cl((u - 0.6) / 1.4))
    x = lerp(XS - 0.12, -2.3, ease(_cl(u / 1.5)))
    rl = lerp(ROLL, 0.0, ease(hop)) + 0.16 * math.sin(math.pi * hop) * (1 if hop < 1 else 0) - 0.06 * math.sin(math.pi * _cl((u - 0.45) / 0.6))
    y = lerp(HD / 2, HD, ease(hop)) + 0.32 * math.sin(math.pi * hop)
    return {"x": x, "y": y, "roll": rl, "pitch": -0.06 * math.sin(math.pi * hop), "yaw": yaw}


T_CONG = M["contramao"] + 0.25        # congela antes da batida


def vel_certo(t):
    """km/h no jeito certo: tirou o pé, perde velocidade andando no acostamento"""
    return 100 - 62 * ease(_cl((t - M["tira"]) / (M["retrovisor"] - M["tira"])))


TRAF = [(-1.8, -140, math.pi), (-1.8, -320, math.pi)]          # mão contrária


def cena(t):
    """(nome da cena, t usado na cinemática)"""
    if t < M["rodovia"]:
        return "gancho"
    if t < M["se"]:
        return "acontece"
    if t < M["o_certo"]:
        return "errado"
    if t < M["o_deg"]:
        return "certo"
    if t < M["entao"]:
        return "degrau"
    return "loop"


def carro(t):
    nome = cena(t)
    z = -V * t
    if nome == "gancho":
        return {**derivando(t, -0.6, 0.55, x0=2.6), "z": z, "cara": cara(t)}
    if nome == "loop":                                   # mesmo começo do gancho: fecha o loop
        return {**derivando(t - DUR, -0.6, 0.55, x0=2.6), "z": z, "cara": cara(t)}
    if nome == "acontece":
        c = derivando(t, M["rodas"] - 0.3, M["degrau"] + 0.12) if t >= M["rodas"] - 0.3 else caido(t, XA, 0)
        if M["treme"] - 0.4 <= t:
            c = caido(t, XS, 1.0, treme=1.6)
        return {**c, "z": z, "cara": cara(t), "cel": M["voce"] <= t < M["degrau"] - 0.3}
    if nome == "errado":
        tt = min(t, T_CONG)
        u = max(0.0, tt - TS)
        zz = -V * tt + V * 0.35 * u * u / 2 if u < 2 else -V * tt + V * 0.35 * 2
        return {**errado(tt), "z": zz, "cara": cara(t)}
    if nome == "certo":
        # posição: integra a velocidade (a partir do "o certo")
        t0 = M["o_certo"]
        dist = sum(vel_certo(t0 + i * 0.05) / 3.6 * 0.05 for i in range(int((t - t0) / 0.05)))
        z = -V * t0 - dist
        v = vel_certo(t)
        if t < M["volta2"]:
            c = caido(t, XS, 1.0, treme=0.4 + 0.9 * v / 100)
        else:
            u = _cl((t - M["volta2"]) / 2.2)
            x = lerp(XS, XA, ease(u))
            k = _cl((x - (3.6 - WH)) / (XS - (3.6 - WH)))
            c = caido(t, x, k, treme=0.5, yaw=0.07 * math.sin(math.pi * u))
        return {**c, "z": z, "cara": cara(t), "v": v}
    # "degrau": o degrau de perto, depois o replay do jeito errado
    if t < M["mas"]:
        return {**caido(t, XS, 1.0, treme=0.5), "z": -V * M["o_deg"] - 4.5 - 1.5 * (t - M["o_deg"]), "cara": "nervoso"}
    tr = TY - 0.3 + (t - M["mas"]) * 1.25
    return {**errado(min(tr, T_CONG)), "z": -V * min(tr, T_CONG), "cara": "susto", "replay": True}


def cara(t):
    if t < M["puxar"]:
        return "susto"
    if t < M["rodovia"]:
        return "nervoso"
    if t < M["degrau"]:
        return "normal"
    if t < M["se"]:
        return "susto"
    if t < M["o_certo"]:
        return "bravo" if t < TS else "susto"
    if t < M["quando"]:
        return "nervoso"
    if t < M["o_deg"]:
        return "feliz"
    return "nervoso"


# ------------------------------------------------------------------ câmeras
CLOSES = [(M["seu"], M["nao"], "nervoso", "VOLTA, VOLTA!"),
          (M["voce"] + 0.2, M["rodas"] - 0.3, "normal", None),
          (M["treme"] - 0.1, M["comenta"], "susto", "EITA!"),
          (M["se"], TY + 0.05, "bravo", "SAI DAÍ!"),
          (M["o_certo"], M["tira"], "nervoso", "SEGURA FIRME!"),
          (M["retrovisor"] - 0.15, M["volta2"], "feliz", None)]
CORTES_CAM = sorted([
    (0, "tras_dir"), (M["nao"], "tras_dir"),
    (M["rodovia"], "drone"), (M["rodas"] - 0.3, "roda"), (M["comenta"], "orbita"),
    (TY + 0.05, "roda"), (TS - 0.05, "largo"), (M["contramao"] - 0.6, "frente"),
    (M["tira"], "tras"), (M["deixa"], "lado"), (M["quando"], "drone"), (M["volta2"], "tras"),
    (M["o_deg"], "beirada"), (M["mas"], "largo"),
    (M["entao"], "tras_dir")] + [(a, "rosto") for a, _, _, _ in CLOSES], key=lambda x: x[0])
CORTES_CAM = [c for c in CORTES_CAM if not any(a < c[0] < b for a, b, _, _ in CLOSES)]
for a, b, _, _ in CLOSES:
    depois = [n for c, n in CORTES_CAM if c <= b and n != "rosto"][-1]
    if not any(abs(c - b) < 0.05 for c, _ in CORTES_CAM):
        CORTES_CAM.append((b, depois))
CORTES_CAM.sort(key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["rodovia"], M["se"], M["o_certo"], M["o_deg"], M["entao"]]


def camera_nome(t):
    return [n for c, n in CORTES_CAM if c <= t][-1]


def camera(t, c):
    c0 = [c_ for c_, _ in CORTES_CAM if c_ <= t][-1]
    nome = camera_nome(t); u = t - c0
    cx, cz, cy = c["x"], c["z"], c.get("y", 0)
    if nome == "tras_dir":                  # atrás e à direita, por cima do acostamento: o carro inclinado e o degrau
        return {"x": cx + 2.8, "y": 3.6, "z": cz + 9.0, "lx": cx - 0.1, "ly": 0.4, "lz": cz - 1.5, "fov": 44}
    if nome == "tras_alto":                 # atrás e à esquerda: o carro e o degrau na mesma imagem
        return {"x": cx - 1.6, "y": 4.6, "z": cz + 9.5, "lx": cx + 0.7, "ly": 0.4, "lz": cz - 7, "fov": 46}
    if nome == "rosto":
        k = ease(_cl(u / 1.2))
        return {"x": cx - 0.35, "y": 2.35 + cy, "z": cz - 3.3 + 0.5 * k, "lx": cx - 0.4, "ly": 2.05 + cy, "lz": cz, "fov": 40}
    if nome == "drone":
        a = 0.5 + 0.1 * u
        return {"x": cx - 11 * math.sin(a), "y": 13, "z": cz + 11 * math.cos(a), "lx": cx, "ly": 0, "lz": cz - 5, "fov": 44}
    if nome == "roda":                      # rente ao chão, no acostamento, atrás da roda traseira direita
        return {"x": cx + 2.6, "y": 1.3, "z": cz + 10.0, "lx": cx + 0.5, "ly": 0.3, "lz": cz - 1.5, "fov": 40}
    if nome == "orbita":
        a = 0.6 + 0.25 * u
        return {"x": cx + 8 * math.sin(a), "y": 4.2, "z": cz + 8 * math.cos(a), "lx": cx, "ly": 0.8, "lz": cz, "fov": 44}
    if nome == "largo":                     # alto, pegando as duas mãos: o carro atravessa a pista
        zr = cz if not c.get("replay") else cz
        return {"x": 1.0, "y": 10.5, "z": zr + 15, "lx": 0.2, "ly": 0, "lz": zr - 8, "fov": 48}
    if nome == "frente":                    # de frente, alto: o carro atravessado e o caminhão vindo
        return {"x": 4.0, "y": 9.5, "z": cz + 11.0, "lx": -1.6, "ly": 0.3, "lz": cz - 4, "fov": 50}
    if nome == "tras":
        return {"x": cx - 1.0, "y": 3.2, "z": cz + 8.0, "lx": cx + 0.3, "ly": 0.9, "lz": cz - 12, "fov": 42}
    if nome == "lado":                      # do acostamento, de lado: o carro inclinado andando na terra
        return {"x": cx + 9.0, "y": 2.4, "z": cz - 4.5, "lx": cx, "ly": 0.6, "lz": cz + 0.3, "fov": 42}
    if nome == "beirada":                   # o degrau bem de perto
        zb = -V * M["o_deg"]
        return {"x": 5.4, "y": 0.7, "z": zb + 2.6 - 0.3 * u, "lx": 3.6, "ly": 0.2, "lz": zb - 1.2, "fov": 44}
    raise ValueError(nome)


def caminhao(t, c):
    """caminhão na contramão, vindo de frente na faixa da esquerda (só no jeito errado)"""
    if cena(t) == "errado" and t >= TS - 0.05:
        tt = min(t, T_CONG)
        return {"x": -1.8, "z": c["z"] - 13 - 26 * (T_CONG - tt), "yaw": math.pi}
    if cena(t) == "degrau" and c.get("replay"):
        return {"x": -1.8, "z": c["z"] - 30, "yaw": math.pi}
    return None


def trajeto(t, c):
    nome = cena(t)
    if nome == "errado" and t >= TS - 0.05:
        z0 = -V * TY
        pts = [[XS, z0 + 6], [XS - 0.1, z0 - 12], [XS - 0.6, z0 - 22], [0.5, z0 - 32], [-2.4, z0 - 40]]
        return {"pts": pts, "prog": _cl((t - TS + 0.05) / 0.9), "cor": "#ef4444", "r": 0.16}
    if nome == "certo" and t >= M["firme"]:
        if t < M["volta2"]:
            return {"pts": [[XS, c["z"] + 2], [XS, c["z"] - 10], [XS, c["z"] - 26]], "prog": _cl((t - M["firme"]) / 0.8),
                    "cor": "#22c55e", "r": 0.16}
        z0 = -V * M["o_certo"] - 0  # aproximado: posição do carro quando começa a voltar
        zc = c["z"] + (t - M["volta2"]) * c["v"] / 3.6
        return {"pts": [[XS, zc + 3], [XS, zc - 6], [2.6, zc - 16], [XA, zc - 26], [XA, zc - 34]],
                "prog": _cl((t - M["volta2"]) / 1.0), "cor": "#22c55e", "r": 0.16}
    return None


def estado(t):
    c = carro(t)
    car = {"x": c["x"], "y": c["y"], "z": c["z"], "roll": c["roll"], "pitch": c["pitch"], "yaw": c["yaw"],
           "conv": True, "cara": c.get("cara", "normal"), "cel": c.get("cel", False)}
    cam = camera(t, c)
    zc = c["z"]
    cars = [{"x": x, "y": HD, "z": zc + z0 + 14 * t, "yaw": yw} for x, z0, yw in TRAF]
    st = {"mundo": "degrau", "look": "v2", "contorno": True, "truck": None, "rig": None, "onc": None, "arrow": None,
          "zona": None, "xis": None, "pick": None, "tri": None, "placa": None, "fimFaixa": None, "moto": None,
          "fum": None, "tubo": trajeto(t, c), "car": car, "peds": [], "freada": None, "cars": [], "cam": cam, "pedras": []}
    tk = caminhao(t, c)
    if tk:
        st["trucks"] = {"azul": {**tk, "y": HD, "farol": False}}
        st["cars"] = []
    else:
        st["cars"] = [cc for cc in cars if abs(cc["z"] - zc) > 25]
    zb = -V * M["o_deg"]
    st["proj"] = [[c["x"] - 0.4, 2.15 + c["y"], c["z"] + 0.12],          # cabeça (balão)
                  [3.6, HD, c["z"] - 0.6], [3.6, 0.0, c["z"] - 0.6],    # o degrau do lado do carro
                  [3.6, HD, zb - 1.2], [3.6, 0.0, zb - 1.2],            # o degrau no close
                  [c["x"], 0.4 + c["y"], c["z"]]]                        # o carro
    return st


# ------------------------------------------------------------------ sobreposições
def _c(txt, fundo, cor=BRANCO, tam=56, **kw):
    return cartao([txt], fundo=fundo, cor_txt=cor, tam=tam, **kw)


CARDS = {
    "cem": _c("RODOVIA · 100 KM/H", BRANCO, PRETO, 54),
    "certo": _c("O CERTO É:", VERDE, tam=60),
    "firme": _c("VOLANTE FIRME E RETO", BRANCO, PRETO, 52),
    "pe": _c("TIRA O PÉ DO ACELERADOR", BRANCO, PRETO, 48),
    "freio": _c("SEM PISAR FUNDO NO FREIO", BRANCO, PRETO, 46),
    "retro": _c("OLHA O RETROVISOR", BRANCO, PRETO, 52),
    "suave": _c("VOLTA SUAVE", VERDE, tam=60),
}
CORES = {"caiu": VERMELHO, "acostamento": AMARELO_VIVO, "puxar": VERMELHO, "não": VERMELHO, "puxa": VERMELHO,
         "degrau": AMARELO_VIVO, "treme": VERMELHO, "tranco": VERMELHO, "jogado": VERMELHO, "contramão": VERMELHO,
         "firme": VERDE, "reto": VERDE, "tira": VERDE, "freio": VERMELHO, "suave": VERDE, "retrovisor": VERDE,
         "segundo": AMARELO_VIVO, "puxaria": AMARELO_VIVO, "mão": VERMELHO}


def punch(img, t):
    c = max([c for c in CORTES if c <= t], default=-9)
    k = (t - c) / 0.3
    if k >= 1:
        return img
    z = 1 + 0.07 * (1 - ease(k))
    w, h = img.size
    cw, ch = int(w / z), int(h / z)
    x0, y0 = (w - cw) // 2, (h - ch) // 2
    return img.crop((x0, y0, x0 + cw, y0 + ch)).resize((w, h), Image.BILINEAR)


def aponta(img, texto, alvo, de, dt, cor=AMARELO_VIVO, tam=84):
    """rótulo com seta grossa apontando pra um ponto da cena"""
    if dt < 0:
        return
    k = ease(_cl(dt / 0.3))
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    (ax, ay), (bx, by) = de, alvo
    ax = max(260, min(W - 260, ax))
    ex, ey = lerp(ax, bx, k), lerp(ay, by, k)
    ang = math.atan2(ey - ay, ex - ax)
    for w, cc in ((30, g2.TINTA), (18, cor)):
        d.line([(ax, ay), (ex - 30 * math.cos(ang), ey - 30 * math.sin(ang))], fill=cc, width=w)
    tri = [(ex, ey), (ex - 62 * math.cos(ang - 0.5), ey - 62 * math.sin(ang - 0.5)), (ex - 62 * math.cos(ang + 0.5), ey - 62 * math.sin(ang + 0.5))]
    d.polygon(tri, fill=cor, outline=g2.TINTA, width=6)
    img.paste(lay, (0, 0), lay)
    t = Image.new("RGBA", (1000, 240), (0, 0, 0, 0))
    g2._texto_contorno(ImageDraw.Draw(t), (500, 120), texto, g2._f(tam), cor, larg=10)
    g2._colar_escala(img, t, ax, ay - tam * 0.75, g2._pop(dt, 0.22, 0.25))


TOPO_P = 860


def sobrepor(img, t, proj):
    img = punch(img, t)
    nome, cn = cena(t), camera_nome(t)
    if nome == "errado" and t >= T_CONG:                                     # congelou: tela levemente vermelha
        img = Image.blend(img, Image.new("RGB", img.size, (190, 20, 20)), 0.18)

    def tit(linhas, t0, tam=110, fixo=False):
        titulo(img, linhas, 130, 9 if fixo else t - t0, tam=tam)

    def card(k, t0, y=120):
        colar_animado(img, CARDS[k], W / 2, y, t - t0)

    def ok(*i):
        return all(proj[j][2] for j in i)

    if nome == "gancho" or nome == "loop":
        if (cn == "tras_dir" and t < M["seu"]) or nome == "loop":
            if ok(1):
                aponta(img, "DEGRAU", proj[1][:2], (proj[1][0] + 250, proj[1][1] + 250), 9 if t < 1 else t - M["entao"])
        if nome == "gancho":
            if t < M["nao"]:
                tit([[("A RODA CAIU NO", BRANCO)], [("ACOSTAMENTO", VERMELHO)]], 0, tam=104, fixo=True)
            else:
                tit([[("NÃO", BRANCO)], [("PUXA!", VERMELHO)]], M["nao"], tam=150)
        else:
            tit([[("A RODA CAIU NO", BRANCO)], [("ACOSTAMENTO", VERMELHO)]], M["entao"], tam=104)
    elif nome == "acontece":
        if t < M["voce"]:
            card("cem", M["cem"] - 0.2)
            painel.colar(img, painel.velocimetro(100).resize((340, 340)), W * 0.82, 1560, t - M["cem"] + 0.2)
        elif t < M["rodas"] - 0.3:
            painel.colar(img, painel.cronometro(min(1.0, max(0.0, t - M["segundo"] + 0.6))), W * 0.8, 260, t - M["voce"] - 0.2)
        elif t < M["treme"] - 0.1:
            if ok(1) and t >= M["degrau"] - 0.25:
                aponta(img, "DEGRAU", proj[1][:2], (W * 0.5, proj[1][1] - 420), t - M["degrau"] + 0.25)
        if cn == "rosto" and t >= M["treme"] - 0.1:
            g2.onomatopeia(img, "TREC TREC!", W * 0.7, 1150, t - M["treme"] + 0.1, tam=118, rot=8, dur=1.3)
        if t >= M["comenta"]:
            tit([[("VOCÊ", BRANCO)], [("PUXARIA?", VERMELHO)]], M["comenta"], tam=140)
    elif nome == "errado":
        if cn == "roda" and t < TS and ok(1):
            aponta(img, "BATE NO DEGRAU", proj[1][:2], (W * 0.42, proj[1][1] - 460), t - M["bate"] + 0.1, cor=(248, 113, 113), tam=74)
        if cn == "largo" and t >= TS:
            g2.onomatopeia(img, "TÁC!", W * 0.7, 640, t - TS, tam=140, rot=-10, dur=0.8)
        if t >= M["contramao"]:
            g2.carimbo(img, ["CONTRAMÃO"], W / 2, 460, t - M["contramao"], tam=110)
    elif nome == "certo":
        card("certo", M["o_certo"])
        if t < M["tira"]:
            if t >= M["firme"]:
                card("firme", M["firme"], 250)
        elif t < M["volta2"]:
            card("pe", M["tira"], 250)
            if t >= M["sem"]:
                card("freio", M["sem"], 375)
            if t >= M["tira"] + 0.3 and cn != "rosto":
                v = carro(t).get("v", 100)
                painel.colar(img, painel.velocimetro(v).resize((340, 340)), W * 0.82, 1560, t - M["tira"] - 0.3)
            if t >= M["retrovisor"] - 0.15:
                card("retro", M["retrovisor"] - 0.15, 500)
        else:
            card("suave", M["volta2"], 250)
    elif nome == "degrau":
        if t < M["mas"] and ok(3, 4):
            aponta(img, "O DEGRAU", ((proj[3][0] + proj[4][0]) / 2, (proj[3][1] + proj[4][1]) / 2), (W * 0.72, 1290), t - M["o_deg"] - 0.1)
        if t >= M["mas"]:
            tit([[("É ELE QUE TIRA", BRANCO)], [("O CARRO DA SUA MÃO", VERMELHO)]], M["mas"], tam=96)
    if cn == "rosto":
        for a, b, _, fala in CLOSES:
            if a <= t < b and fala:
                g2.balao(img, fala, (W * 0.4, proj[0][1]), t - a - 0.15, tam=56, lado=1, dy=-300)
    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…"), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
    return img


# ------------------------------------------------------------------ som
def trilha_sfx(caminho):
    import sfx
    tr = sfx.Trilha(DUR)
    tr.add(0, sfx.estrada(DUR + 1), 0.05)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.4)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.12, sfx.whoosh(0.25), 0.18)
    for t0 in (0.3, M["degrau"]):                                    # roda caindo no degrau
        tr.add(t0, sfx.batida(0.35), 0.45)
    for i in range(10):                                              # trepidação na terra
        tr.add(M["treme"] - 0.2 + 0.13 * i, sfx.clique(0.05), 0.35)
    tr.add(TS, sfx.batida(0.8), 0.7)                                 # TÁC: a roda sobe
    tr.add(TS + 0.2, sfx.freada(1.4), 0.45)
    tr.add(M["direto"], sfx.buzina_caminhao(1.4), 0.55)
    tr.add(M["contramao"], sfx.errado(), 0.4)
    tr.add(M["o_certo"], sfx.certo(), 0.4)
    tr.add(M["suave"], sfx.certo(), 0.35)
    for i, p in enumerate([M["cem"] - 0.2, M["firme"], M["tira"], M["sem"], M["retrovisor"] - 0.15, M["volta2"]]):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.35)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    print([(round(c, 2), n) for c, n in CORTES_CAM])
    prev = sys.argv[1:] and sys.argv[1] == "preview"
    ts = ([float(x) for x in os.environ.get("TS", "0 1 3 5.3 6.5 8.5 10.3 11.4 12.8 14.3 16.5 18.3 19.4 20.3 21.5 22.9 24.5 26.5 28.5 30 31.5 33 34.5 36.5 38.3 40 41.2").split()]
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
