#!/usr/bin/env python3
"""v22 "Uma árvore caiu em cima do seu carro estacionado na rua. Quem paga?" — ESTILO V2.
Rua de bairro (mundo 'bairro' do cena.html), árvore grande da calçada (s.arvQ) que tomba sobre o conversível estacionado.
O vídeo corta em "...fica a pergunta:" e o começo fecha o loop.
Uso: python3 v22_arvore.py [preview]   (TS="1 2 3" escolhe os tempos da prévia)"""
import os, sys, json, math, subprocess, re
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor")); sys.path.insert(0, AQUI)
import motor
from motor import (ease, lerp, cartao, colar_animado, palavra_grande, titulo, palavra_em, alinhar_roteiro, rotulo,
                   PRETO, BRANCO, VERDE, VERMELHO, AMARELO_VIVO, W, H, FPS)
import grafico2 as g2
from PIL import Image, ImageDraw

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v22_arvore_carro.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v22_narracao.mp3")
PAL_TODO = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v22_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
_ifim = [i for i, p in enumerate(PAL_TODO) if _n(p[0]) == "pergunta"][-1]      # corta em "fica a pergunta:" -> loop
PAL = PAL_TODO[:_ifim + 1]
DUR = PAL[-1][2] + 0.15
TMP = os.path.join(AQUI, "_tmp_v22"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "22_arvore_carro.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")
VERDE_CLARO = (74, 222, 128)
VERM_CLARO = (248, 113, 113)


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


def _cl(x):
    return max(0.0, min(1.0, x))


M = {k: T(*v) if isinstance(v, tuple) else T(v) for k, v in {
    "quem": "Quem", "choveu": "Choveu", "voce": "Você", "encontra": "encontra", "galho": "galho", "teto": "teto",
    "parabrisa": "para-brisa", "decide": "Decide", "na": ("Na", 2), "prefeitura": "prefeitura", "arvore": ("Árvore", 2),
    "calcada": "calçada", "justica": "Justiça", "falta": "falta", "excecao": "exceção", "vendaval": "vendaval",
    "evitar": "evitar", "entao": "Então", "foto": "foto", "boletim": "boletim", "registra": "registra",
    "tres": "três", "se": ("Se", 1), "juizado": "juizado", "seguro": "seguro", "paga2": ("paga", 3),
    "cobra": "cobra", "so": "Só", "remove": "remove", "foto2": ("foto", 2), "porque": "Porque", "prova": "prova"}.items()}
M["e_se"] = M["seguro"] - 0.36

# ------------------------------------------------------------------ cena (rua em z; seu carro estacionado à direita)
CX, CZ = 2.4, 0.0                    # seu conversível
YAW_A = 0.558                        # direção da queda: (-0.85, +0.53): atravessa o carro e a copa cai atrás, na rua
DX, DZ = -math.cos(YAW_A), math.sin(YAW_A)
AX, AZ = CX - 4.83 * DX, CZ - 4.83 * DZ  # árvore da calçada, na frente-direita do carro
GX, GZ = AX + 7.6 * DX, AZ + 7.6 * DZ   # onde a copa fica
TX, TZ = CX, CZ                      # tronco em cima do carro
REPOUSO = 1.31                        # ângulo da árvore deitada sobre o carro
QUEDAS = {"gancho": (0.25, 1.55), "noite": (M["choveu"] + 0.55, M["choveu"] + 1.45), "excecao": (M["evitar"] - 0.55, M["evitar"] + 0.35)}


def cena(t):
    for nome, a in (("loop", M["porque"]), ("final", M["so"]), ("seguro", M["e_se"]), ("passos", M["entao"]),
                    ("excecao", M["excecao"] - 0.1), ("regra", M["na"]), ("decide", M["decide"]), ("manha", M["voce"]),
                    ("noite", M["choveu"])):
        if t >= a:
            return nome
    return "gancho"


def noite(t):
    return cena(t) in ("noite", "excecao")


def queda(t):
    """ângulo da árvore + balanço; e o instante do impacto (pra tremida)"""
    nome = cena(t)
    if nome not in QUEDAS:
        return REPOUSO, 0.0
    t0, t1 = QUEDAS[nome]
    if t < t0:
        ini = 0.28 if nome == "gancho" else 0.0
        bal = 0.05 * math.sin(t * 5.3) + 0.03 * math.sin(t * 8.1) if nome != "gancho" else 0.02 * math.sin(t * 9)
        return ini, bal
    u = _cl((t - t0) / (t1 - t0))
    ini = 0.28 if nome == "gancho" else 0.0
    a = lerp(ini, REPOUSO, u * u)
    if t > t1:
        a = REPOUSO - 0.05 * math.exp(-6 * (t - t1)) * abs(math.sin(14 * (t - t1)))
    return a, 0.0


def impacto(t):
    for nome, (t0, t1) in QUEDAS.items():
        if cena(t) == nome and t1 <= t < t1 + 0.45:
            return 1 - (t - t1) / 0.45
    return 0.0


def caido(t):
    nome = cena(t)
    if nome in QUEDAS:
        return t >= QUEDAS[nome][1]
    return True


def pedestre(t):
    """você, saindo de casa de manhã"""
    nome = cena(t)
    if nome == "manha":
        u = _cl((t - M["voce"] - 0.3) / 1.6)
        x, z = lerp(8.4, 4.8, ease(u)), lerp(-7.0, -5.2, ease(u))
        susto = _cl((t - M["encontra"] - 0.1) / 0.3)
        return {"x": x, "z": z, "yaw": 2.5, "anda": 1.0 if u < 1 else 0.0, "fase": t * 9, "susto": susto, "olha": 0}
    if nome in ("passos", "final"):
        if nome == "final":
            u = _cl((t - M["so"]) / 0.9)
            return {"x": lerp(4.0, 3.1, ease(u)), "z": -3.6, "yaw": 2.62, "anda": 1.0 if u < 1 else 0, "fase": t * 9, "susto": 0.5 * u}
        if camera_nome(t) == "foto":
            return None                      # você é quem tira a foto
        return {"x": 5.0, "z": -3.6, "yaw": 2.5, "anda": 0, "fase": 0, "susto": 0.55}
    return None


def estacionados():
    return [{"x": CX, "z": -15.5, "yaw": 0}, {"x": CX, "z": 17, "yaw": 0}, {"x": -CX, "z": 9, "yaw": math.pi},
            {"x": -CX, "z": -24, "yaw": math.pi}, {"x": CX, "z": -34, "yaw": 0}]


# ------------------------------------------------------------------ câmeras
CORTES_CAM = sorted([
    (0, "gancho"), (M["choveu"], "noite"), (M["voce"], "manha"), (M["encontra"] - 0.1, "ombro"), (M["galho"] - 0.1, "galho"),
    (M["parabrisa"] - 0.2, "vidro"), (M["decide"], "drone"),
    (M["na"], "lateral"), (M["arvore"] - 0.1, "calcada"), (M["justica"], "orbita"), (M["falta"] - 0.4, "toco"),
    (M["excecao"] - 0.1, "noite"),
    (M["entao"], "foto"), (M["boletim"] - 0.1, "drone2"), (M["registra"], "orbita"), (M["tres"] - 0.2, "vidro"),
    (M["se"], "drone"),
    (M["e_se"], "orbita2"), (M["paga2"] - 0.2, "lateral"),
    (M["so"], "galho2"), (M["porque"], "gancho")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["choveu"], M["voce"], M["decide"], M["na"], M["excecao"] - 0.1, M["entao"], M["e_se"], M["so"], M["porque"]]


def camera_nome(t):
    return [n for c, n in CORTES_CAM if c <= t][-1]


def camera(t):
    c0 = [c for c, _ in CORTES_CAM if c <= t][-1]
    nome = camera_nome(t); u = t - c0
    if nome == "gancho":                    # da rua, baixa: carro e árvore inteira tombando na sua direção
        k = 0.25 * min(u, 4) if t < M["porque"] else 0.25 * (DUR - t)
        cam = {"x": -4.2, "y": 2.8, "z": -14.5 + k, "lx": 3.4, "ly": 3.9, "lz": 0.5, "fov": 58}
    elif nome == "noite":
        cam = {"x": -5.5, "y": 3.4, "z": -15.5 + 0.3 * u, "lx": 3.6, "ly": 3.9, "lz": 0.5, "fov": 58}
    elif nome == "manha":
        cam = {"x": -3.0, "y": 3.0, "z": -13 + 0.4 * u, "lx": 4.5, "ly": 1.4, "lz": -1.5, "fov": 48}
    elif nome == "ombro":                   # atrás de você, na calçada, olhando o carro
        cam = {"x": 6.4, "y": 2.7, "z": -8.6 + 0.2 * u, "lx": 2.4, "ly": 1.0, "lz": 0.5, "fov": 50}
    elif nome == "galho":
        cam = {"x": -3.8, "y": 4.6, "z": -4.5 + 0.2 * u, "lx": TX, "ly": 1.4, "lz": TZ, "fov": 46}
    elif nome == "galho2":
        cam = {"x": -2.5, "y": 3.6, "z": -7.0, "lx": TX, "ly": 1.5, "lz": TZ - 0.3, "fov": 48}
    elif nome == "vidro":                   # de frente: para-brisa estourado
        cam = {"x": 1.4, "y": 2.2, "z": -5.6 + 0.25 * u, "lx": 2.4, "ly": 1.25, "lz": -0.6, "fov": 40}
    elif nome == "drone":
        cam = {"x": -8, "y": 15 - 0.4 * u, "z": -12, "lx": 3, "ly": 0.5, "lz": 2.5, "fov": 50}
    elif nome == "drone2":
        cam = {"x": 11, "y": 16, "z": -10, "lx": 2.5, "ly": 0.5, "lz": 2, "fov": 50}
    elif nome == "lateral":
        cam = {"x": 0.6, "y": 3.6, "z": -9.5 + 0.3 * u, "lx": 2.6, "ly": 1.4, "lz": 0.8, "fov": 50}
    elif nome == "calcada":                 # a calçada e a base da árvore
        cam = {"x": 1.4, "y": 3.4, "z": AZ - 4.5 + 0.3 * u, "lx": AX, "ly": 0.6, "lz": AZ, "fov": 48}
    elif nome == "toco":                    # o toco oco
        cam = {"x": 2.8, "y": 2.7, "z": AZ - 4.6 + 0.15 * u, "lx": AX, "ly": 0.5, "lz": AZ, "fov": 44}
    elif nome in ("orbita", "orbita2"):
        a = (-0.62 if nome == "orbita" else -1.15) + 0.12 * u
        cam = {"x": 3 - 13 * math.cos(a), "y": 6.5, "z": 1 + 13 * math.sin(a), "lx": 3.2, "ly": 1.4, "lz": 1.0, "fov": 48}
    elif nome == "foto":                    # enquadramento de foto (você tirando foto do lado da rua)
        cam = {"x": 0.3, "y": 1.9, "z": -8.5, "lx": 2.4, "ly": 1.4, "lz": 0.5, "fov": 52}
    else:
        raise ValueError(nome)
    k = impacto(t)
    if k > 0:                               # tremida curta só no impacto
        cam["x"] += 0.16 * k * math.sin(t * 61); cam["y"] += 0.12 * k * math.sin(t * 47 + 1)
    return cam


def estado(t):
    nome = cena(t)
    a, bal = queda(t)
    cai = caido(t)
    car = {"x": CX, "z": CZ, "yaw": 0.0, "conv": True, "semMot": True, "trinca": 1.0 if cai else 0.0,
           "amassa": 1.0 if cai else 0.0}
    if nome == "gancho" and not cai:
        car["amassa"] = 0
    ped = pedestre(t)
    n = noite(t)
    rel = 0.0
    if n:
        for tl in ((M["choveu"] + 0.2), (M["vendaval"] + 0.1), (M["evitar"] - 0.9)):
            if 0 <= t - tl < 0.25:
                rel = 1.0 if (t - tl) < 0.08 or 0.14 < (t - tl) < 0.2 else 0.35
    st = {"mundo": "bairro", "look": "v2", "contorno": True, "noite": n, "truck": None, "rig": None, "onc": None, "arrow": None,
          "zona": None, "xis": None, "pick": None, "tri": None, "placa": None, "fimFaixa": None, "moto": None, "fum": None,
          "tubo": None, "car": car, "peds": [ped] if ped else [], "freada": None, "cars": estacionados(), "cam": camera(t),
          "pedras": [], "arvQ": {"x": AX, "z": AZ, "yaw": YAW_A, "queda": a, "balanco": bal},
          "folhas": {"x": 2.6, "z": 1.0} if cai else None,
          "chuva": (1.0 if nome == "excecao" else 0.8) if n else 0, "chuvaFase": t, "vento": (2.2 if nome == "excecao" else 1.0) if n else 0,
          "relampago": rel}
    st["proj"] = [[CX, 1.2, CZ],                      # 0 seu carro
                  [AX, 0.8, AZ],                      # 1 base da árvore / toco
                  [TX - 0.2, 1.7, TZ],                # 2 tronco em cima do carro
                  [CX, 1.3, CZ - 0.9],                # 3 para-brisa
                  [ped["x"] if ped else 0, 1.9, ped["z"] if ped else 0],   # 4 sua cabeça
                  [AX - 0.3, 0.18, AZ - 3.0]]         # 5 calçada
    return st


# ------------------------------------------------------------------ sobreposições
def _c(txt, fundo, cor=BRANCO, tam=56, **kw):
    return cartao([txt], fundo=fundo, cor_txt=cor, tam=tam, **kw)


CARDS = {
    "prefeitura": _c("NA MAIORIA DOS CASOS: A PREFEITURA", BRANCO, PRETO, 44),
    "justica": _c("A JUSTIÇA MANDA O MUNICÍPIO PAGAR", BRANCO, PRETO, 44),
    "vendaval": _c("VENDAVAL MUITO FORA DO NORMAL", BRANCO, PRETO, 46),
    "evitar": _c("\"NÃO TINHA COMO EVITAR\"", AMARELO_VIVO, PRETO, 50),
    "p1": _c("1. FOTO DE TUDO", BRANCO, PRETO, 54),
    "p2": _c("2. BOLETIM DE OCORRÊNCIA", BRANCO, PRETO, 50),
    "p3": _c("3. PROTOCOLO NA PREFEITURA", BRANCO, PRETO, 48),
    "p4": _c("4. TRÊS ORÇAMENTOS", BRANCO, PRETO, 52),
    "seguro": _c("SEGURO COBRE QUEDA DE OBJETOS?", BRANCO, PRETO, 46),
    "cobra": _c("E DEPOIS COBRA DA PREFEITURA", VERDE, tam=48),
}
CORES = {"árvore": AMARELO_VIVO, "paga": VERMELHO, "prefeitura": VERDE, "calçada": VERDE, "justiça": VERDE,
         "cuidado": AMARELO_VIVO, "exceção": AMARELO_VIVO, "vendaval": AMARELO_VIVO, "foto": VERDE, "boletim": VERDE,
         "orçamentos": VERDE, "juizado": AMARELO_VIVO, "seguro": VERDE, "galho": VERMELHO, "estourado": VERMELHO,
         "prova": VERMELHO, "remove": VERMELHO, "noite": AMARELO_VIVO, "manhã": AMARELO_VIVO, "enorme": VERMELHO}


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


def visor(img, t, flashes):
    """moldura de câmera de celular + flash branco"""
    d = ImageDraw.Draw(img)
    m, L, e = 90, 120, 12
    for (x, y, sx, sy) in ((m, 330, 1, 1), (W - m, 330, -1, 1), (m, 1330, 1, -1), (W - m, 1330, -1, -1)):
        d.line([(x, y), (x + sx * L, y)], fill=BRANCO, width=e); d.line([(x, y), (x, y + sy * L)], fill=BRANCO, width=e)
    d.ellipse([W / 2 - 50, 1180, W / 2 + 50, 1280], outline=BRANCO, width=10)
    for f in flashes:
        if 0 <= t - f < 0.22:
            a = int(230 * (1 - (t - f) / 0.22))
            img.paste(Image.new("RGB", img.size, (255, 255, 255)), (0, 0), Image.new("L", img.size, a))
    return img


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
            tit([[("UMA ÁRVORE CAIU", BRANCO)], [("NO SEU CARRO", VERMELHO)]], 0, tam=104, fixo=True)
        else:
            tit([[("QUEM", BRANCO)], [("PAGA?", VERMELHO)]], M["quem"], tam=150)
        t1 = QUEDAS["gancho"][1]
        if t >= t1 - 0.05 and ok(0):
            g2.onomatopeia(img, "CRAAASH!", W / 2, proj[0][1] - 360, t - t1 + 0.05, tam=140, rot=-7, dur=1.3)
    elif nome == "noite":
        tit([[("DE NOITE,", BRANCO)], [("TEMPESTADE", AMARELO_VIVO)]], M["choveu"], tam=100)
        t1 = QUEDAS["noite"][1]
        if t >= t1 - 0.05 and ok(0):
            g2.onomatopeia(img, "CRAC!", W * 0.55, proj[0][1] - 330, t - t1 + 0.05, tam=150, rot=8, dur=0.7)
    elif nome == "manha":
        tit([[("DE MANHÃ...", BRANCO)]], M["voce"], tam=100)
    elif nome == "decide" or (nome == "manha" and False):
        pass
    if nome == "manha" or (cn in ("ombro", "galho", "vidro") and nome == "manha"):
        if cn == "ombro" and ok(4):
            g2.balao(img, "MEU CARRO!!", (max(W * 0.3, min(proj[4][0], W * 0.62)), proj[4][1]), t - M["encontra"] - 0.15, tam=62, lado=-1 if proj[4][0] > W / 2 else 1, dy=-260)
        if cn == "galho" and ok(2):
            g2.aponta(img, "GALHO ENORME", proj[2][:2], (W * 0.35, proj[2][1] - 380), t - M["galho"] + 0.05, cor=VERM_CLARO)
        if cn == "vidro" and ok(3):
            g2.aponta(img, "PARA-BRISA", proj[3][:2], (W * 0.5, proj[3][1] - 420), t - M["parabrisa"] + 0.1, cor=VERM_CLARO)
    elif nome == "decide":
        tit([[("QUEM", BRANCO)], [("PAGA?", VERMELHO)]], M["decide"], tam=150)
        if ok(1):
            rotulo(img, "PREFEITURA?", proj[1][0], proj[1][1] - 120, AMARELO_VIVO, t - M["decide"] - 0.3, tam=66)
        if ok(0):
            rotulo(img, "VOCÊ?", proj[0][0] - 60, proj[0][1] + 110, VERMELHO, t - M["decide"] - 0.6, tam=74)
        rotulo(img, "SEGURO?", W * 0.62, 760, VERDE, t - M["decide"] - 0.9, tam=70)
    elif nome == "regra":
        if M["prefeitura"] - 0.15 <= t < M["arvore"] - 0.1:
            g2.carimbo(img, ["PREFEITURA"], W / 2, 560, t - M["prefeitura"] + 0.15, cor=(22, 163, 74), tam=120)
        if cn == "calcada" and ok(1):
            g2.aponta(img, "CALÇADA = PREFEITURA", (proj[1][0], proj[1][1] + 40), (W * 0.5, proj[1][1] - 420), t - M["calcada"] + 0.1, cor=VERDE_CLARO, tam=72)
        if t >= M["justica"]:
            card("justica", M["justica"])
        if cn == "toco" and ok(1):
            g2.aponta(img, "TRONCO PODRE", proj[1][:2], (W * 0.4, proj[1][1] - 400), t - M["falta"] + 0.3, cor=AMARELO_VIVO)
    elif nome == "excecao":
        g2.carimbo(img, ["EXCEÇÃO"], W / 2, 520, t - M["excecao"] + 0.1, cor=(202, 138, 4), tam=130)
        if t >= M["vendaval"]:
            card("vendaval", M["vendaval"], 720)
        if t >= M["evitar"] - 1.4:
            card("evitar", M["evitar"] - 1.4, 860)
    elif nome == "passos":
        if cn == "foto":
            visor(img, t, [M["foto"], M["foto"] + 0.55, M["foto"] + 1.1])
        card("p1", M["foto"] - 0.2)
        if t >= M["boletim"] - 0.1:
            card("p2", M["boletim"] - 0.1, 240)
        if t >= M["registra"]:
            card("p3", M["registra"], 360)
        if t >= M["tres"] - 0.1:
            card("p4", M["tres"] - 0.1, 480)
        if t >= M["juizado"] - 0.1:
            g2.carimbo(img, ["JUIZADO"], W / 2, 760, t - M["juizado"] + 0.1, cor=(202, 138, 4), tam=120)
    elif nome == "seguro":
        card("seguro", M["seguro"])
        if t >= M["paga2"] - 0.1:
            g2.carimbo(img, ["ELE PAGA"], W / 2, 520, t - M["paga2"] + 0.1, cor=(22, 163, 74), tam=120)
        if t >= M["cobra"]:
            card("cobra", M["cobra"], 700)
    elif nome == "final":
        if ok(2):
            g2.aponta(img, "GALHO", proj[2][:2], (W * 0.35, proj[2][1] - 380), t - M["so"] - 0.1, cor=VERM_CLARO)
        if t >= M["foto2"] - 0.5:
            g2.carimbo(img, ["SÓ DEPOIS", "DA FOTO!"], W / 2, 560, t - M["foto2"] + 0.5, tam=110)
    elif nome == "loop":
        if t >= M["prova"]:
            g2.carimbo(img, ["SEM PROVA?"], W / 2, 560, t - M["prova"], tam=120)
    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…"), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
    return img


# ------------------------------------------------------------------ som
def trilha_sfx(caminho):
    import sfx
    import numpy as np
    tr = sfx.Trilha(DUR)
    for a, b in ((M["choveu"], M["voce"]), (M["excecao"] - 0.1, M["entao"])):
        d = b - a + 0.3
        chuva = sfx._bp(sfx._ruido(d), 250, 2800)   # chuva grave (sem chiado)
        chuva = chuva / np.abs(chuva).max()
        env = np.clip(np.minimum(np.arange(len(chuva)) / (0.15 * sfx.SR), (len(chuva) - np.arange(len(chuva))) / (0.25 * sfx.SR)), 0, 1)
        tr.add(a - 0.05, chuva * env, 0.11)
        vento = sfx._lp(sfx._lp(sfx._ruido(d), 400), 400)
        vento = vento / np.abs(vento).max() * (0.6 + 0.4 * np.sin(np.arange(len(vento)) / sfx.SR * 2.1))
        tr.add(a - 0.05, vento * env, 0.3)
    for tl in ((M["choveu"] + 0.2), (M["vendaval"] + 0.1)):     # trovão
        d = 2.2
        x = sfx._lp(sfx._lp(sfx._ruido(d), 160), 160)
        x = x / np.abs(x).max() * sfx._env(len(x), 0.03, 1.6)
        tr.add(tl, x, 0.7)
    for nome, (t0, t1) in QUEDAS.items():
        tr.add(t0 - 0.05, sfx.whoosh(0.6), 0.35)
        tr.add(t1 - 0.03, sfx.batida(1.0), 0.75 if nome == "gancho" else 0.55)
        tr.add(t1, sfx.vidro_trinca(), 0.45)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.35)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.12, sfx.whoosh(0.25), 0.16)
    for f in (M["foto"], M["foto"] + 0.55, M["foto"] + 1.1):
        tr.add(f - 0.02, sfx.clique(0.06), 0.6)
    tr.add(M["prefeitura"] - 0.15, sfx.certo(), 0.4)
    tr.add(M["paga2"] - 0.1, sfx.certo(), 0.4)
    tr.add(M["foto2"] - 0.5, sfx.errado(), 0.35)
    for i, p in enumerate([M["justica"], M["vendaval"], M["boletim"] - 0.1, M["registra"], M["tres"] - 0.1, M["juizado"] - 0.1,
                           M["seguro"], M["cobra"]]):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.35)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    prev = sys.argv[1:] and sys.argv[1] == "preview"
    ts = ([float(x) for x in os.environ.get("TS", "0 0.9 1.7 3.6 4.7 5.6 6.1 6.6 7.6 8.6 10.5 12.5 14.8 17.3 20.5 23.5 25 27.5 29 31 33.9 35.2 37.5 39.6 41.5 43.4 45.5 47 48.5").split()]
          if prev else [i / FPS for i in range(int(math.ceil(DUR * FPS)))])
    estados = [estado(t) for t in ts]
    json.dump(estados, open(os.path.join(TMP, "e.json"), "w"))
    fr = os.path.join(TMP, "fr_prev" if prev else "fr")
    subprocess.run(["node", os.path.join(MOTOR3D, "render3d.js"), os.path.join(TMP, "e.json"), fr], check=True)
    projs = json.load(open(os.path.join(fr, "proj.json")))
    if prev:
        ims = [sobrepor(Image.open(os.path.join(fr, f"{i+1:06d}.jpg")).convert("RGB"), t, projs[i]).resize((270, 480)) for i, t in enumerate(ts)]
        cols = 8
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
