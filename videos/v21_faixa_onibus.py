#!/usr/bin/env python3
"""v21 "Você entrou na faixa de ônibus pra virar à direita e o motorista atrás buzinou. Quem tá errado?" — ESTILO V2.
Avenida com faixa exclusiva de ônibus à direita (mundo 'onibus' do cena.html): linha contínua que vira tracejada perto
da rua transversal (ZRUA). O vídeo corta em "...muda de lado:" e o começo fecha o loop.
Uso: python3 v21_faixa_onibus.py [preview]   (TS="1 2 3" escolhe os tempos da prévia)"""
import os, sys, json, math, subprocess, re
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor")); sys.path.insert(0, AQUI)
import motor
from motor import (ease, lerp, cartao, colar_animado, palavra_grande, titulo, palavra_em, alinhar_roteiro, rotulo,
                   PRETO, BRANCO, VERDE, VERMELHO, AMARELO_VIVO, F_XBOLD, W, H, FPS)
import grafico2 as g2
from PIL import Image, ImageDraw

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v21_faixa_onibus.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v21_narracao.mp3")
PAL_TODO = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v21_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
_ifim = [i for i, p in enumerate(PAL_TODO) if _n(p[0]) == "lado"][-1]          # corta em "muda de lado:" -> loop
PAL = PAL_TODO[:_ifim + 1]
DUR = PAL[-1][2] + 0.15
TMP = os.path.join(AQUI, "_tmp_v21"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "21_faixa_onibus.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")
VERDE_CLARO = (74, 222, 128)
VERM_CLARO = (248, 113, 113)


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


def _cl(x):
    return max(0.0, min(1.0, x))


M = {k: T(*v) if isinstance(v, tuple) else T(v) for k, v in {
    "buzinou": "buzinou", "quem": "Quem", "avenida": "Avenida", "exclusiva": "exclusiva", "voce2": ("Você", 2),
    "proxima": "próxima", "voce3": ("Você", 3), "seta": "seta", "entra": "entra", "tras": "trás", "buzina": "buzina",
    "irritado": "irritado", "decide": "Decide", "pelo": "Pelo", "virar2": ("virar", 2), "ou": "ou", "garagem": "garagem",
    "entao": "Então", "nao": "não", "mas": "Mas", "perto": "perto", "maioria": "maioria", "tracejada": "tracejada",
    "se": ("Se", 1), "multa": "multa", "agora": "Agora", "corredor": "corredor", "separado": "separado",
    "nao2": ("não", 2), "seta2": ("Seta", 2), "tracejado": "tracejado", "vira": "vira", "porque": "Porque",
    "antes": "antes"}.items()}

# ------------------------------------------------------------------ cinemática (avenida em -z; ZRUA = rua à direita)
ZRUA, ZTRAC = -60.0, -25.0
XB, X0, XE = 3.6, 0.0, -3.6          # faixa de ônibus, faixa do meio, faixa da esquerda
V = 8.0                              # ~30 km/h
R = 5.0                              # raio da curva pra direita
ZC = ZRUA + 7.5                      # z onde a curva começa (termina na mão certa da transversal, z = ZRUA + 2.5)


def pisca_on(t):
    return int(t * 3.4) % 2 == 0


def virada(d):
    """posição na manobra certa: d = metros andados depois de z = ZC na faixa de ônibus (d < 0 = antes)"""
    if d < 0:
        return XB, ZC - d, 0.0
    arco = math.pi * R / 2
    if d < arco:
        f = d / R
        return XB + R * (1 - math.cos(f)), ZC - R * math.sin(f), -f
    return XB + R + (d - arco), ZC - R, -math.pi / 2


def troca(t, t0, dur, xa, xb):
    """troca de faixa suave (x e um pouco de yaw)"""
    u = _cl((t - t0) / dur)
    return lerp(xa, xb, ease(u)), -0.14 * math.sin(math.pi * u) * (1 if xb > xa else -1)


def cena(t):
    for nome, a in (("loop", M["porque"]), ("certo", M["seta2"]), ("corredor", M["agora"]), ("detalhe", M["mas"]),
                    ("regra", M["pelo"]), ("decide", M["decide"]), ("acontece", M["avenida"])):
        if t >= a:
            return nome
    return "gancho"


def carros(t):
    """(você, o de trás, extras) -> dicts do estado"""
    nome = cena(t)
    on = pisca_on(t)
    eu = {"conv": True, "pisca": "dir", "on": on, "yaw": 0.0}
    tras = None
    if nome in ("gancho", "loop"):                   # entrou cedo, ainda na linha contínua; o de trás buzinando
        z = 5 - V * t if nome == "gancho" else 5 + V * (DUR - t)
        x, yw = (XB, 0.0) if nome == "gancho" else troca(t, M["porque"] + 0.1, 1.6, X0, XB)
        eu.update(x=x, z=z, yaw=yw)
        tras = {"x": X0, "z": z + 7.0, "yaw": 0}
    elif nome in ("acontece", "decide"):
        tt = min(t, M["decide"] + 0.2)
        z = -28 + V * (M["entra"] + 0.15 - tt)
        if tt > M["entra"]:
            z = -28 - 5.0 * (tt - M["entra"] - 0.15)           # reduz pra virar
        x, yw = troca(tt, M["entra"], 1.2, X0, XB)
        eu.update(x=x, z=z, yaw=yw, pisca="dir" if t >= M["seta"] else None)
        zt = -28 + V * (M["entra"] + 0.15 - tt) + 7.5 if tt <= M["entra"] else -28 + 7.5 + 1.2 * (tt - M["entra"])
        tras = {"x": X0, "z": z + 7.0, "yaw": 0}
    elif nome == "regra":
        d = min(11.0, 4.0 * (t - M["pelo"]) - 10)
        x, z, yw = virada(d)
        eu.update(x=x, z=z, yaw=yw)
    elif nome == "detalhe":
        if t < M["se"]:
            eu.update(x=X0, z=12 - 3.0 * (t - M["mas"]), pisca=None)
        else:                                        # rodando o quarteirão inteiro na faixa
            eu.update(x=XB, z=70 - 9.0 * (t - M["se"]), pisca=None)
    elif nome == "corredor":
        eu.update(x=XB, z=20 - V * (t - M["agora"]), pisca=None)
    elif nome == "certo":
        d = 7.5 * (t - M["seta2"]) - 18
        if d < -13:
            x, z, yw = X0, ZC - d, 0.0
            x2, yw2 = troca(t, M["seta2"] + 0.05, 0.6, X0, XB)
            x, yw = x2, yw2
        else:
            x, z, yw = virada(d)
        eu.update(x=x, z=z, yaw=yw)
    return eu, tras


def trafego(t, zc, nome):
    out = []
    for x, z0, dv in [(XE, -30, 1.4), (XE, 40, 1.1), (X0, -45, 0.9), (XE, -95, 1.3), (X0, 70, 1.0), (XE, 110, 1.2)]:
        zr = (z0 - dv * t + 130) % 260 - 130                 # um pouco mais rápidos que você, dando a volta
        out.append({"x": x, "z": zc + zr, "yaw": 0})
    if nome == "corredor":
        out = [c for c in out if c["x"] != X0]
    return out


def onibus(t, zc, nome):
    if nome == "corredor":
        return {"x": X0, "z": zc - 16 - 2 * (t - M["agora"]), "yaw": 0}
    if nome in ("acontece", "gancho", "loop", "decide"):
        return {"x": XB, "z": zc - 55, "yaw": 0}
    if nome == "detalhe" and t < M["se"]:
        return {"x": XB, "z": -120, "yaw": 0}
    return None


# ------------------------------------------------------------------ câmeras
CORTES_CAM = sorted([
    (0, "tras_alto"), (M["avenida"], "drone"), (M["exclusiva"] - 0.2, "faixa"), (M["voce2"], "rua"),
    (M["voce3"], "pisca"), (M["entra"], "tras_alto"), (M["irritado"] - 0.15, "rosto"),
    (M["decide"], "tras_alto"),
    (M["pelo"], "drone_virada"),
    (M["mas"], "linha"), (M["se"], "drone_quarteirao"),
    (M["agora"], "corredor"),
    (M["seta2"], "drone_virada"),
    (M["porque"], "tras_alto")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["avenida"], M["decide"], M["pelo"], M["mas"], M["agora"], M["seta2"], M["porque"]]


def camera_nome(t):
    return [n for c, n in CORTES_CAM if c <= t][-1]


def camera(t, eu):
    c0 = [c for c, _ in CORTES_CAM if c <= t][-1]
    nome = camera_nome(t); u = t - c0
    cx, cz = eu["x"], eu["z"]
    if nome == "tras_alto":                 # atrás e à esquerda, alto: você na faixa vermelha, o de trás e a rua lá na frente
        return {"x": cx - 1.4, "y": 9.5, "z": cz + 24.0 - 1.0 * min(u, 4), "lx": cx - 2.0, "ly": 0.5, "lz": cz - 6, "fov": 46}
    if nome == "drone":
        return {"x": -16, "y": 30 - 2 * u, "z": cz + 6, "lx": 2, "ly": 0, "lz": cz - 30, "fov": 46}
    if nome == "faixa":                     # a faixa vermelha com o ônibus lá na frente
        return {"x": 6.2, "y": 3.2, "z": cz + 4, "lx": XB, "ly": 0.6, "lz": cz - 40, "fov": 44}
    if nome == "rua":                       # a próxima rua à direita
        return {"x": -0.5, "y": 9.0, "z": ZRUA + 28, "lx": 7, "ly": 0, "lz": ZRUA - 2, "fov": 46}
    if nome == "pisca":                     # a seta piscando, por trás e à direita
        return {"x": cx + 3.0, "y": 2.2, "z": cz + 9.0, "lx": cx + 0.3, "ly": 0.8, "lz": cz - 2, "fov": 40}
    if nome == "rosto":
        k = ease(_cl(u / 1.2))
        return {"x": cx - 0.35, "y": 2.35, "z": cz - 3.3 + 0.5 * k, "lx": cx - 0.4, "ly": 2.05, "lz": cz, "fov": 40}
    if nome == "orbita":
        a = 0.9 + 0.22 * u
        return {"x": cx - 2 - 11 * math.sin(a), "y": 6.0, "z": cz + 3 + 11 * math.cos(a), "lx": cx - 1.5, "ly": 0.8, "lz": cz + 3, "fov": 46}
    if nome == "drone_virada":              # de cima: a conversão inteira
        return {"x": -3, "y": 27, "z": ZRUA + 30, "lx": 8, "ly": 0, "lz": ZRUA - 3, "fov": 50}
    if nome == "tras":
        return {"x": cx - 3.5, "y": 3.6, "z": cz + 7.5, "lx": cx + 2, "ly": 0.8, "lz": cz - 6, "fov": 44}
    if nome == "linha":                     # a divisa de cima: contínua lá atrás, tracejada perto da rua
        return {"x": -9, "y": 24, "z": 18, "lx": 2.5, "ly": 0, "lz": -42, "fov": 50}
    if nome == "drone_quarteirao":
        return {"x": -3, "y": 26, "z": cz + 24, "lx": 3, "ly": 0, "lz": cz - 20, "fov": 48}
    if nome == "corredor":
        return {"x": -2.5, "y": 16, "z": cz + 18, "lx": 1.0, "ly": 0, "lz": cz - 22, "fov": 48}
    raise ValueError(nome)


def trajeto(t, eu):
    nome = cena(t)
    if nome == "regra":
        pts = [list(virada(d)[:2]) for d in (-14, -4, 2, 5, 8, 14, 22)]
        return {"pts": pts, "prog": _cl((t - M["pelo"] - 0.2) / 1.2), "cor": "#22c55e", "r": 0.22}
    if nome == "certo":
        pts = [[X0, ZTRAC - 2], [1.8, ZTRAC - 8], [XB, ZTRAC - 14]] + [list(virada(d)[:2]) for d in (2, 5, 8, 14, 22)]
        return {"pts": pts, "prog": _cl((t - M["seta2"]) / 1.6), "cor": "#22c55e", "r": 0.22}
    if nome == "detalhe" and t >= M["se"]:
        pts = [[XB, z] for z in (75, 40, 5, -30, ZRUA + 9)]
        return {"pts": pts, "prog": _cl((t - M["se"]) / 1.6), "cor": "#ef4444", "r": 0.22}
    return None


def estado(t):
    nome = cena(t)
    eu, tras = carros(t)
    car = {**eu, "cara": cara(t)}
    cars = [c for c in trafego(t, eu["z"], nome) if abs(c["z"] - eu["z"]) > 9 or abs(c["x"] - eu["x"]) > 2]
    if tras:
        tras = {**tras, "freio": False}
        cars = [tras] + [c for c in cars if abs(c["z"] - tras["z"]) > 8 or c["x"] != tras["x"]]
    st = {"mundo": "onibus", "look": "v2", "contorno": True, "corredor": nome == "corredor", "truck": None, "rig": None,
          "onc": None, "arrow": None, "zona": None, "xis": None, "pick": None, "tri": None, "placa": None, "fimFaixa": None,
          "moto": None, "fum": None, "tubo": trajeto(t, eu), "car": car, "peds": [], "freada": None, "cars": cars,
          "cam": camera(t, eu), "pedras": [], "onibus": onibus(t, eu["z"], nome)}
    tz = tras["z"] if tras else eu["z"] + 7
    st["proj"] = [[eu["x"] - 0.4, 2.15, eu["z"] + 0.12],          # 0 sua cabeça
                  [X0, 1.6, tz],                                  # 1 o de trás
                  [eu["x"], 1.4, eu["z"]],                        # 2 você
                  [XB, 0.05, eu["z"] - 22],                       # 3 a faixa vermelha à frente
                  [9.0, 0.05, ZRUA],                              # 4 a rua à direita
                  [1.8, 0.05, -14.0], [1.8, 0.05, ZTRAC - 14],      # 5 contínua / 6 tracejada
                  [X0, 0.4, eu["z"] - 16]]                        # 7 corredor
    return st


def cara(t):
    if t < M["avenida"]:
        return "nervoso"
    if M["irritado"] - 0.15 <= t < M["decide"]:
        return "nervoso"
    if M["entao"] <= t < M["mas"]:
        return "feliz"
    return "normal"


# ------------------------------------------------------------------ sobreposições
def _c(txt, fundo, cor=BRANCO, tam=56, **kw):
    return cartao([txt], fundo=fundo, cor_txt=cor, tam=tam, **kw)


CARDS = {
    "garagem": _c("OU PRA ENTRAR NUMA GARAGEM", BRANCO, PRETO, 46),
    "perto": _c("SÓ PERTO DA CONVERSÃO", BRANCO, PRETO, 52),
    "certo": _c("O CERTO É:", VERDE, tam=60),
    "seta": _c("SETA LIGADA", BRANCO, PRETO, 56),
    "trac": _c("ENTRA NO TRACEJADO", BRANCO, PRETO, 54),
    "vira": _c("E VIRA", VERDE, tam=60),
    "corr": _c("CORREDOR NO MEIO, SEPARADO", BRANCO, PRETO, 46),
}
CORES = {"ônibus": AMARELO_VIVO, "buzinou": VERMELHO, "errado": AMARELO_VIVO, "exclusiva": AMARELO_VIVO,
         "seta": VERDE, "buzina": VERMELHO, "irritado": VERMELHO, "direita": AMARELO_VIVO, "garagem": VERDE,
         "infração": VERDE, "tracejada": VERDE, "tracejado": VERDE, "multa": VERMELHO, "corredor": AMARELO_VIVO,
         "nenhum": VERMELHO, "vira": VERDE, "antes": VERMELHO, "perto": VERDE, "conversão": VERDE, "inteiro": VERMELHO}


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


def sobrepor(img, t, proj):
    img = punch(img, t)
    nome, cn = cena(t), camera_nome(t)

    def tit(linhas, t0, tam=110, fixo=False):
        titulo(img, linhas, 130, 9 if fixo else t - t0, tam=tam)

    def card(k, t0, y=120):
        colar_animado(img, CARDS[k], W / 2, y, t - t0)

    def ok(*i):
        return all(proj[j][2] for j in i)

    if nome == "gancho":
        if t < M["quem"]:
            tit([[("ENTROU NA FAIXA", BRANCO)], [("DE ÔNIBUS PRA VIRAR", VERMELHO)]], 0, tam=96, fixo=True)
        else:
            tit([[("QUEM TÁ", BRANCO)], [("ERRADO?", VERMELHO)]], M["quem"], tam=140)
        if ok(1):
            g2.onomatopeia(img, "BIII!", proj[1][0] - 60, proj[1][1] - 230, t - M["buzinou"] + 0.1, tam=130, rot=-8, dur=1.1)
            if t >= M["buzinou"] + 0.6:
                g2.balao(img, "SAI DA FAIXA!", (proj[1][0], proj[1][1] - 40), t - M["buzinou"] - 0.6, tam=56, lado=1 if proj[1][0] < W / 2 else -1, dy=-260)
    elif nome == "acontece":
        if cn == "faixa" and ok(3):
            g2.aponta(img, "SÓ ÔNIBUS", proj[3][:2], (W * 0.3, proj[3][1] - 330), t - M["exclusiva"] + 0.1)
        if cn == "rua" and ok(4):
            g2.aponta(img, "SUA RUA", proj[4][:2], (W * 0.4, proj[4][1] + 380), t - M["proxima"] + 0.1, cor=VERDE_CLARO)
        if t >= M["tras"] and cn != "rosto" and ok(1):
            g2.onomatopeia(img, "BIII!", proj[1][0] - 60, proj[1][1] - 220, t - M["buzina"] + 0.05, tam=120, rot=8, dur=1.0)
        if cn == "rosto":
            g2.balao(img, "UÉ?!", (W * 0.42, proj[0][1]), t - M["irritado"] - 0.05, tam=60, lado=1, dy=-300)
    elif nome == "decide":
        tit([[("QUEM TÁ", BRANCO)], [("ERRADO?", VERMELHO)]], M["decide"], tam=140)
        if ok(2):
            rotulo(img, "VOCÊ", proj[2][0], proj[2][1] - 120, VERMELHO, t - M["decide"] - 0.3, tam=78)
        if ok(1):
            rotulo(img, "O DE TRÁS", proj[1][0], proj[1][1] - 110, AMARELO_VIVO, t - M["decide"] - 0.6, tam=70)
    elif nome == "regra":
        if t >= M["ou"]:
            card("garagem", M["ou"])
        if t >= M["nao"] - 0.2:
            g2.carimbo(img, ["NÃO É", "INFRAÇÃO"], W / 2, 520, t - M["nao"] + 0.2, cor=(22, 163, 74), tam=96)
    elif nome == "detalhe":
        if t < M["se"]:
            if t >= M["perto"]:
                card("perto", M["perto"])
            if ok(5) and t >= M["maioria"]:
                g2.aponta(img, "CONTÍNUA", proj[5][:2], (proj[5][0] - 220, min(1200, proj[5][1] + 260)), t - M["maioria"], cor=VERM_CLARO)
            if ok(6) and t >= M["tracejada"] - 0.2:
                g2.aponta(img, "TRACEJADA", proj[6][:2], (proj[6][0] + 120, proj[6][1] - 330), t - M["tracejada"] + 0.2, cor=VERDE_CLARO)
        if t >= M["multa"] - 0.1:
            g2.carimbo(img, ["MULTA!"], W / 2, 560, t - M["multa"] + 0.1, tam=130)
    elif nome == "corredor":
        if t >= M["corredor"]:
            card("corr", M["corredor"])
        if ok(7) and t >= M["separado"]:
            g2.aponta(img, "SÓ ÔNIBUS", proj[7][:2], (W * 0.3, proj[7][1] - 320), t - M["separado"], cor=AMARELO_VIVO)
        if t >= M["nao2"] - 0.1:
            g2.carimbo(img, ["NUNCA", "ENTRA"], W / 2, 520, t - M["nao2"] + 0.1, tam=120)
    elif nome == "certo":
        card("certo", M["seta2"])
        card("seta", M["seta2"] + 0.15, 250)
        if t >= M["tracejado"] - 0.3:
            card("trac", M["tracejado"] - 0.3, 375)
        if t >= M["vira"] - 0.1:
            card("vira", M["vira"] - 0.1, 500)
    elif nome == "loop":
        if ok(5) and t >= M["antes"] - 0.1:
            g2.aponta(img, "ANTES DA HORA", (proj[2][0], proj[2][1] - 60), (proj[2][0] - 200, proj[2][1] - 420), t - M["antes"] + 0.1, cor=VERM_CLARO, tam=74)
    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…"), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
    return img


# ------------------------------------------------------------------ som
def trilha_sfx(caminho):
    import sfx
    tr = sfx.Trilha(DUR)
    tr.add(0, sfx.estrada(DUR + 1), 0.04)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.4)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.12, sfx.whoosh(0.25), 0.18)
    tr.add(M["buzinou"] - 0.1, sfx.buzina_carro(1.0), 0.5)
    tr.add(M["buzina"] - 0.05, sfx.buzina_carro(0.9), 0.5)
    for i in range(8):                                               # seta piscando
        tr.add(M["seta"] - 0.4 + i * 0.29, sfx.pisca_tic(), 0.35)
    tr.add(M["nao"] - 0.2, sfx.certo(), 0.4)
    tr.add(M["multa"] - 0.1, sfx.errado(), 0.4)
    tr.add(M["nao2"] - 0.1, sfx.errado(), 0.35)
    tr.add(M["vira"] - 0.1, sfx.certo(), 0.4)
    for i, p in enumerate([M["exclusiva"] - 0.1, M["proxima"] - 0.1, M["ou"], M["perto"], M["corredor"], M["seta2"] + 0.15, M["tracejado"] - 0.3]):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.35)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    prev = sys.argv[1:] and sys.argv[1] == "preview"
    ts = ([float(x) for x in os.environ.get("TS", "0 2 3.8 4.6 6 7.8 10 11.6 12.8 13.9 14.6 16.3 19 21 23 25.5 28 30.5 32.9 34.5 36.5 38.5 40.5 41.5 43.5 45 46.5 47.8").split()]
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
