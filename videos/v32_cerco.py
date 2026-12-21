#!/usr/bin/env python3
"""v32 "Dois carros te cercaram na estrada: um na frente, outro do lado. Você freia ou não freia?" — ESTILO V2
(contorno, closes colados, corte a cada ~1,5 s, etiquetas amarelas). Rodovia duplicada à noite (mundo 'dupla', noite).
Você na faixa da direita (LD); o carro A entra na sua frente e freia, o carro B cola do seu lado (LE).
O vídeo termina em "...você freia?" e o começo fecha o loop (você já cercado).
Uso: python3 v32_cerco.py [preview]   (TS="1 2 3" escolhe os tempos da prévia)"""
import os, sys, json, math, subprocess, re
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor")); sys.path.insert(0, AQUI)
import motor
from motor import (ease, cartao, colar_animado, palavra_grande, titulo, palavra_em, alinhar_roteiro, rotulo,
                   PRETO, BRANCO, VERDE, VERMELHO, AMARELO_VIVO, W, H, FPS)
import grafico2 as g2
from PIL import Image, ImageDraw

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v32_cerco_estrada.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v32_narracao.mp3")
PAL = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v32_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
DUR = PAL[-1][2] + 0.2
TMP = os.path.join(AQUI, "_tmp_v32"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "32_cerco.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")
VERDE_CLARO = (74, 222, 128)
VERM_CLARO = (248, 113, 113)


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


def _cl(x):
    return max(0.0, min(1.0, x))


M = {k: T(*v) if isinstance(v, tuple) else T(v) for k, v in {
    "frente": "frente", "lado": "lado", "voce": "Você", "noite": "Noite", "o_da": "da", "diminui": "diminui",
    "outro2": ("outro", 2), "cola": "cola", "prendendo": "prendendo", "comenta": "Comenta", "nao": ("Não", 2),
    "exatamente": "exatamente", "pare": "pare", "carro_p": ("Carro", 1), "escuro": "escuro", "assaltar": "assaltar",
    "certo": "certo", "liga": ("Liga", 1), "buzina": "buzina", "viva": "viva-voz", "noventa": ("noventa", 1),
    "federal": "federal", "se": ("Se", 1), "sai": "sai", "posto": "posto", "luz": "luz", "gente": "gente",
    "entao": "Então", "cercarem": "cercarem", "voce_f": ("você", 4)}.items()}
M["o_da"] -= 0.12
M["buzina"] = 25.36                         # o alinhamento interpola; no áudio é 25,36

# ------------------------------------------------------------------ cinemática (pista dupla, mão única pra -z)
LE, LD = -1.8, 1.8
V = 80 / 3.6                 # 80 km/h
V2 = 50 / 3.6                # devagar, mas sem parar
ESCURO = "#1c1f26"           # os dois carros do golpe (escuros, sem farol)
CINZA = "#3a3f48"
PZ = -5000.0                 # posto
XP = 13.8


def cerco(t, z0=0.0, v=V, folga=0.0):
    """você cercado: A na frente freando, B colado do lado"""
    cz = z0 - v * t
    eu = {"x": LD, "z": cz}
    a = {"x": LD, "z": cz - 6.6 + 0.5 * math.sin(t * 2.1) - folga, "freio": True, "cor": ESCURO}
    b = {"x": LE + 0.45, "z": cz + 0.35, "cor": CINZA}
    return eu, a, b


def acontece(t):
    u = t - M["noite"]
    cz = -1000 - V * u
    eu = {"x": LD, "z": cz}
    # A: vem por trás na faixa da esquerda, entra na sua frente e freia de repente
    ua = t - M["o_da"]
    if ua < -0.8:
        za = cz + 2.0 - 14 * (ua + 0.8); xa = LE
    elif ua < 0:
        k = ease(_cl((ua + 0.8) / 0.8)); za = cz + 2.0 - 11.4 * k; xa = LE + (LD - LE) * k
    else:
        za = cz - 9.4 + 2.8 * ease(_cl((t - M["diminui"]) / 0.9)); xa = LD
    a = {"x": xa, "z": za, "freio": t >= M["diminui"], "cor": ESCURO,
         "yaw": 0.12 * math.sin(math.pi * _cl((ua + 0.8) / 0.8)) if -0.8 <= ua < 0 else 0.0}
    # B: chega pela esquerda e cola do seu lado
    zb = max(0.35, 45 - 12.5 * u)
    b = {"x": LE + 0.45 * ease(_cl((t - M["cola"]) / 0.6)), "z": cz + zb, "cor": CINZA}
    return eu, a, b


def parando(t):
    """o que eles querem: todo mundo freia até parar"""
    t0, TP = M["exatamente"], 2.6
    u = t - t0
    if u < 0:
        cz = -2000 - V * u
    elif u < TP:
        cz = -2000 - (V * u - V * u * u / (2 * TP))
    else:
        cz = -2000 - V * TP / 2
    eu = {"x": LD, "z": cz, "freio": u > 0}
    k = _cl(u / TP)
    a = {"x": LD + 0.3 * k, "z": cz - 6.6 + 1.6 * k, "freio": True, "cor": ESCURO, "yaw": 0.12 * k}
    b = {"x": LE + 0.45 + 0.6 * k, "z": cz + 0.35 - 0.8 * k, "cor": CINZA, "yaw": -0.15 * k, "freio": u > 0}
    return eu, a, b, u >= TP


def fuga(t):
    """abriu espaço: B fica pra trás, você troca de faixa e passa A"""
    u = t - M["se"]
    cz = -4000 - V2 * u - 6 * u * u / 2
    k = ease(_cl((t - M["sai"] + 0.2) / 1.1))
    eu = {"x": LD + (LE - LD) * k, "z": cz, "yaw": 0.12 * math.sin(math.pi * k), "pisca": "alerta", "on": int(t * 2.6) % 2 == 0}
    a = {"x": LD, "z": -4000 - 6.6 - V2 * u + 0.8 * u * u, "freio": True, "cor": ESCURO}
    b = {"x": LE + 0.45, "z": cz + 0.35 + 3.5 * u * u, "cor": CINZA}
    return eu, a, b


TD = M["entao"] - M["posto"] + 0.4


def no_posto(t):
    u = t - (M["posto"] - 0.4)
    z = PZ + (V2 * (TD - u) ** 2 / (2 * TD) if u < TD else 0.0)
    x = LD + (XP - LD) * ease(_cl((u - 0.3) / (TD - 0.5)))
    return {"x": x, "z": z, "yaw": -0.18 * math.sin(math.pi * _cl((u - 0.3) / (TD - 0.5))), "freio": True}


def cena(t):
    for nome, a in (("loop", M["entao"]), ("posto", M["posto"] - 0.4), ("fuga", M["se"]), ("certo", M["certo"] - 0.14),
                    ("parado", M["exatamente"] - 0.1), ("nao", M["nao"]), ("comenta", M["comenta"]),
                    ("acontece", M["noite"])):
        if t >= a:
            return nome
    return "gancho"


def estado_cena(t):
    """(você, A, B, extra)"""
    nome = cena(t)
    if nome == "gancho":
        return (*cerco(t), {})
    if nome == "loop":
        return (*cerco(t - DUR), {})
    if nome == "acontece":
        return (*acontece(t), {})
    if nome in ("comenta", "nao"):
        return (*cerco(t, -1500), {})
    if nome == "parado":
        eu, a, b, parou = parando(t)
        extra = {}
        if t >= M["carro_p"]:                    # dois saem dos carros e vêm na sua direção
            u = t - M["carro_p"]
            extra["peds"] = [
                {"x": a["x"] - 1.3, "z": a["z"] + 1.5 + min(u, 2.6) * 1.2, "yaw": 0.0, "anda": 1 if u < 2.6 else 0, "fase": u * 9},
                {"x": b["x"] - 1.4 + min(u, 2.6) * 0.5, "z": b["z"] + 0.2, "yaw": math.pi / 2, "anda": 1 if u < 2.6 else 0,
                 "fase": u * 9 + 1}]
        return eu, a, b, extra
    if nome == "certo":                          # não para: mais devagar, alerta piscando, buzina
        eu, a, b = cerco(t - M["certo"], -3000, V2)
        if t >= M["liga"]:
            eu.update(pisca="alerta", on=int(t * 2.6) % 2 == 0)
        return eu, a, b, {}
    if nome == "fuga":
        return (*fuga(t), {})
    if nome == "posto":
        eu = no_posto(t)
        u = t - M["posto"]
        peds = [{"x": 19.0, "z": PZ - 3.0, "yaw": -math.pi / 2, "anda": 0},
                {"x": 17.6, "z": PZ + 6.5, "yaw": math.pi, "anda": 1, "fase": u * 8},
                {"x": 21.5, "z": PZ + 1.0, "yaw": -math.pi / 2 + 0.4, "anda": 0}]
        return eu, None, None, {"posto": {"z": PZ, "x": 15.2}, "peds": peds}
    raise ValueError(nome)


# ------------------------------------------------------------------ câmeras (corte a cada ~1,5 s, closes colados)
CORTES_CAM = sorted([
    (0, "heroi"), (1.25, "rosto"), (M["frente"] - 0.15, "para_brisa"), (M["lado"] - 0.45, "lado"), (4.3, "heroi"),
    (M["noite"], "drone"), (7.45, "tras"), (M["diminui"] - 0.1, "para_brisa"), (M["cola"] - 0.35, "lado"),
    (M["prendendo"] - 0.2, "drone_top"),
    (M["comenta"], "heroi"),
    (M["nao"], "rosto"), (M["exatamente"] - 0.1, "heroi"), (17.5, "drone_top"), (M["carro_p"], "lado_baixo"),
    (M["escuro"] + 0.6, "rosto"),
    (M["certo"] - 0.14, "tras"), (M["liga"], "traseira"), (M["buzina"] - 0.05, "rosto"), (M["viva"] - 0.1, "heroi"),
    (28.5, "drone_top"), (M["federal"] - 0.4, "para_brisa"),
    (M["se"], "drone"), (M["sai"] + 0.6, "tras"),
    (M["posto"] - 0.4, "posto"), (M["gente"] - 0.4, "posto_perto"),
    (M["entao"], "heroi"), (M["voce_f"] - 0.5, "rosto")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["noite"], M["comenta"], M["nao"], M["exatamente"] - 0.1, M["certo"] - 0.14, M["se"], M["posto"] - 0.4, M["entao"]]


def camera_nome(t):
    return [n for c, n in CORTES_CAM if c <= t][-1]


def camera(t, eu):
    c0 = [c for c, _ in CORTES_CAM if c <= t][-1]
    nome = camera_nome(t); u = t - c0
    cx, cz = eu["x"], eu["z"]
    if nome == "heroi":                  # alto, atrás e à direita: os três carros no quadro
        return {"x": cx + 3.0, "y": 7.0, "z": cz + 12.5 - 0.4 * u, "lx": cx - 1.2, "ly": 0.6, "lz": cz - 4.5, "fov": 50}
    if nome == "rosto":                  # no capô, olhando seu rosto (o B colado aparece atrás)
        return {"x": cx + 0.5, "y": 2.55, "z": cz - 2.1, "lx": cx - 0.55, "ly": 1.7, "lz": cz + 0.3, "fov": 56, "pov": True}
    if nome == "para_brisa":             # do banco de trás: as luzes de freio do A na sua cara
        return {"x": cx + 0.45, "y": 2.35, "z": cz + 1.9, "lx": cx - 0.1, "ly": 1.0, "lz": cz - 8, "fov": 58, "pov": True}
    if nome == "lado":                   # do lado direito, olhando você e o B colado
        return {"x": cx + 3.6, "y": 1.95, "z": cz - 1.2, "lx": cx - 3.2, "ly": 1.25, "lz": cz + 0.4, "fov": 50, "pov": True}
    if nome == "tras":
        return {"x": cx + 1.1, "y": 2.8, "z": cz + 9.5, "lx": cx - 1.0, "ly": 1.0, "lz": cz - 18, "fov": 50}
    if nome == "drone":
        return {"x": 0.0, "y": 21, "z": cz + 17, "lx": 0.0, "ly": 0, "lz": cz - 3, "fov": 50}
    if nome == "drone_top":              # de cima: você na caixa
        return {"x": 0.2, "y": 15, "z": cz + 4.5, "lx": 0.2, "ly": 0, "lz": cz - 2.2, "fov": 50}
    if nome == "lado_baixo":             # baixo, do acostamento: os dois vindo a pé
        return {"x": cx + 3.0, "y": 4.5, "z": cz - 14, "lx": cx - 0.8, "ly": 1.0, "lz": cz - 1.5, "fov": 50, "pov": True}
    if nome == "traseira":               # pisca-alerta
        return {"x": cx + 0.9, "y": 1.35, "z": cz + 4.6, "lx": cx - 0.1, "ly": 0.85, "lz": cz + 1.4, "fov": 50}
    if nome == "posto":
        return {"x": 2.5 - 0.3 * u, "y": 5.5, "z": PZ + 24, "lx": 14.5, "ly": 1.6, "lz": PZ - 2, "fov": 50}
    if nome == "posto_perto":
        return {"x": cx - 4.2, "y": 2.6, "z": cz + 6.5, "lx": cx + 2.0, "ly": 1.3, "lz": cz - 2.0, "fov": 50}
    raise ValueError(nome)


def cara(t):
    nome = cena(t)
    if nome == "acontece":
        return "normal" if t < M["diminui"] else "susto" if t < M["cola"] else "nervoso"
    if nome == "parado":
        return "susto" if t >= M["carro_p"] else "nervoso"
    if nome == "certo":
        return "bravo" if M["buzina"] - 0.1 <= t < M["viva"] else "nervoso"
    if nome == "posto":
        return "feliz"
    return "nervoso"


def estado(t):
    nome = cena(t)
    eu, a, b, extra = estado_cena(t)
    car = {"x": eu["x"], "z": eu["z"], "yaw": eu.get("yaw", 0.0), "conv": True, "farol": True, "cara": cara(t),
           "freio": eu.get("freio", False), "pisca": eu.get("pisca"), "on": eu.get("on", False)}
    cars = [c for c in (a, b) if c]
    st = {"mundo": "dupla", "noite": True, "look": "v2", "contorno": True, "truck": None, "rig": None, "onc": None,
          "arrow": None, "zona": None, "xis": None, "pick": None, "tri": None, "trucks": {}, "placa": None, "fimFaixa": None,
          "moto": None, "fum": None, "tubo": None, "car": car, "peds": [], "freada": None, "cars": cars, "cam": camera(t, eu),
          "pedras": [], **extra}
    a = a or {"x": 0, "z": 0}; b = b or {"x": 0, "z": 0}
    st["proj"] = [[eu["x"] - 0.4, 2.15, eu["z"] + 0.12],     # 0 sua cabeça
                  [a["x"], 1.7, a["z"]],                     # 1 carro A (frente)
                  [b["x"], 1.7, b["z"]],                     # 2 carro B (lado)
                  [eu["x"], 1.4, eu["z"]],                   # 3 você
                  [15.2, 5.6, PZ]]                           # 4 posto
    return st


# ------------------------------------------------------------------ sobreposições
def _c(txt, fundo, cor=BRANCO, tam=56, **kw):
    return cartao([txt], fundo=fundo, cor_txt=cor, tam=tam, **kw)


CARDS = {
    "querem": _c("O PLANO DELES: TE FAZER PARAR", BRANCO, PRETO, 42),
    "alvo": _c("PARADO NO ESCURO = ALVO FÁCIL", VERMELHO, tam=46),
    "certo": _c("O CERTO É: NÃO PARAR", VERDE, tam=58),
    "alerta": _c("PISCA-ALERTA + BUZINA", BRANCO, PRETO, 52),
    "190": _c("VIVA-VOZ: 190", BRANCO, PRETO, 60),
    "191": _c("RODOVIA FEDERAL: 191", BRANCO, PRETO, 52),
    "sai": _c("ABRIU ESPAÇO? SAI", VERDE, tam=58),
    "posto": _c("SÓ PARA COM LUZ E GENTE", VERDE, tam=54),
}
CORES = {"cercaram": VERMELHO, "frente": AMARELO_VIVO, "lado": AMARELO_VIVO, "freia": VERMELHO, "noite": AMARELO_VIVO,
         "diminui": VERMELHO, "cola": VERMELHO, "prendendo": VERMELHO, "frearia": VERMELHO, "não": VERMELHO,
         "pare": VERMELHO, "parado": VERMELHO, "escuro": VERMELHO, "assaltar": VERMELHO, "certo": VERDE, "parar": VERDE,
         "piscaalerta": VERDE, "buzina": VERDE, "noventa": VERDE, "federal": VERDE, "espaço": VERDE, "sai": VERDE, "posto": VERDE,
         "luz": VERDE, "gente": VERDE, "cercarem": VERMELHO}

ETIQ = [  # (início, fim, texto) — fatos curtos no topo, só visual
    (M["noite"], M["o_da"], "NOITE · RODOVIA VAZIA"),
    (M["o_da"], M["outro2"] - 0.1, "ENTRA NA FRENTE E FREIA"),
    (M["outro2"] - 0.1, M["prendendo"] - 0.2, "O OUTRO COLA DO LADO"),
    (M["prendendo"] - 0.2, M["comenta"], "PRESO NA FAIXA"),
]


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

    def tit(fixo=True):
        titulo(img, [[("VOCÊ", BRANCO)], [("FREIA?", VERMELHO)]], 130, 9, tam=150)

    def card(k, t0, y=120):
        colar_animado(img, CARDS[k], W / 2, y, t - t0)

    def ok(*i):
        return all(proj[j][2] for j in i)

    if nome in ("gancho", "comenta") or (nome == "loop" and t >= M["voce_f"] - 0.05):
        tit()
    if nome == "gancho":
        if ok(1) and cn == "heroi" and t < 1.25:
            g2.aponta(img, "NA FRENTE", proj[1][:2], (W * 0.8, proj[1][1] - 200), t + 0.6, cor=VERM_CLARO, tam=72)
        if ok(2) and cn == "heroi" and t >= 4.3:
            g2.aponta(img, "DO LADO", proj[2][:2], (W * 0.28, proj[2][1] - 300), t - 4.3, cor=VERM_CLARO, tam=72)
        if cn == "para_brisa":
            g2.onomatopeia(img, "FREOU!", W * 0.5, 820, t - M["frente"] + 0.15, tam=120, rot=-6)
        if cn == "lado" and ok(2):
            g2.aponta(img, "COLADO", proj[2][:2], (W * 0.3, proj[2][1] - 230), t - M["lado"] + 0.45, cor=VERM_CLARO, tam=72)
    elif nome == "acontece":
        if cn == "para_brisa" and t >= M["diminui"]:
            g2.onomatopeia(img, "FREOU!", W * 0.5, 820, t - M["diminui"], tam=120, rot=-6)
        if cn == "lado" and t >= M["cola"]:
            g2.balao(img, "EITA!", proj[0][:2], t - M["cola"] - 0.2, tam=64, lado=1, dy=-240)
    elif nome == "comenta":
        if ok(1):
            rotulo(img, "ELES", proj[1][0], proj[1][1] - 110, VERMELHO, t - M["comenta"] - 0.3, tam=70)
        if ok(2):
            rotulo(img, "ELES", proj[2][0], proj[2][1] - 110, VERMELHO, t - M["comenta"] - 0.6, tam=70)
        if ok(3):
            rotulo(img, "VOCÊ", proj[3][0], proj[3][1] - 120, VERDE, t - M["comenta"], tam=70)
    elif nome == "nao":
        g2.carimbo(img, ["NÃO", "FREIA!"], W / 2, 430, t - M["nao"], tam=120)
    elif nome == "parado":
        card("querem", M["exatamente"])
        if t >= M["carro_p"]:
            card("alvo", M["carro_p"], 250)
        if t >= M["assaltar"]:
            g2.carimbo(img, ["ALVO", "FÁCIL"], W / 2, 860, t - M["assaltar"], tam=110)
    elif nome == "certo":
        card("certo", M["certo"] - 0.14)
        if t >= M["liga"]:
            card("alerta", M["liga"], 250)
        if t >= M["noventa"] - 0.3:
            card("190", M["noventa"] - 0.3, 375)
        if t >= M["federal"] - 0.6:
            card("191", M["federal"] - 0.6, 510)
        if cn == "rosto" and t >= M["buzina"]:
            g2.onomatopeia(img, "BIIII!", W * 0.62, 900, t - M["buzina"], tam=140, rot=8)
    elif nome == "fuga":
        card("sai", M["se"] + 0.1)
    elif nome == "posto":
        card("posto", M["luz"] - 0.2)
        if ok(4) and cn == "posto":
            g2.aponta(img, "POSTO", proj[4][:2], (W * 0.32, proj[4][1] - 300), t - M["posto"], cor=VERDE_CLARO, tam=80)
    for t0, t1, txt in ETIQ:
        if t0 <= t < t1:
            g2.etiqueta(img, txt, W / 2, 470 if nome in ("gancho", "comenta") else 130, t - t0)
    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…"), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
    return img


# ------------------------------------------------------------------ som (ambiente só na abertura e nos acontecimentos; ≤ 6 pops)
def trilha_sfx(caminho):
    import sfx
    import numpy as np

    def janela(x, fade=0.4):
        n = int(sfx.SR * fade); e = np.ones(len(x)); r = np.linspace(0, 1, n)
        e[:n] = r; e[-n:] = r[::-1]; return x * e

    tr = sfx.Trilha(DUR)
    tr.add(0, janela(sfx.estrada(2.6)), 0.045)
    tr.add(M["noite"], janela(sfx.estrada(2.2)), 0.04)
    tr.add(M["diminui"] - 0.1, sfx.freada(0.6), 0.25)
    tr.add(M["exatamente"], sfx.freada(1.2), 0.22)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.32)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.1, sfx.whoosh(0.22), 0.12)
    tr.add(M["nao"], sfx.errado(), 0.35)
    tr.add(M["assaltar"], sfx.errado(), 0.3)
    for k in range(4):
        tr.add(M["liga"] + 0.1 + k * 0.385, sfx.pisca_tic(), 0.25)
    tr.add(M["buzina"], sfx.buzina_carro(0.9), 0.35)
    tr.add(M["luz"] - 0.2, sfx.certo(), 0.3)
    for i, p in enumerate([M["comenta"], M["exatamente"], M["certo"] - 0.14, M["noventa"] - 0.3, M["federal"] - 0.6, M["se"] + 0.1]):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.3)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    prev = sys.argv[1:] and sys.argv[1] == "preview"
    ts = ([float(x) for x in os.environ.get("TS", "0 0.7 1.5 2.6 3.5 4.8 6.3 7.0 7.8 9.0 10.4 11.5 12.9 13.8 15.2 16.5 18.0 19.5 20.6 21.9 22.8 24.5 25.6 27.3 29.0 30.5 31.6 33.0 34.0 35.3 36.3 37.2 38.0 39.0").split()]
          if prev else [i / FPS for i in range(int(math.ceil(DUR * FPS)))])
    estados = [estado(t) for t in ts]
    json.dump(estados, open(os.path.join(TMP, "e.json"), "w"))
    fr = os.path.join(TMP, "fr_prev" if prev else "fr")
    subprocess.run(["node", os.path.join(MOTOR3D, "render3d.js"), os.path.join(TMP, "e.json"), fr], check=True,
                   stdout=subprocess.DEVNULL)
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
