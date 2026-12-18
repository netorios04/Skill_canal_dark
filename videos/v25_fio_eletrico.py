#!/usr/bin/env python3
"""v25 "Um fio de alta tensão caiu em cima do seu carro. Seu instinto manda sair correndo. Não sai." — ESTILO V2.
Rua de bairro com chuva (mundo 'bairro'), poste que cai (s.posteQ), cabo (s.cabo) sobre o conversível, faíscas e fogo.
O vídeo corta em "...lembra:" e o começo fecha o loop.
Uso: python3 v25_fio_eletrico.py [preview]   (TS="1 2 3" escolhe os tempos da prévia)"""
import os, sys, json, math, subprocess, re, random
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor")); sys.path.insert(0, AQUI)
import motor
from motor import (ease, lerp, cartao, colar_animado, palavra_grande, titulo, palavra_em, alinhar_roteiro, rotulo,
                   PRETO, BRANCO, VERDE, VERMELHO, AMARELO_VIVO, W, H, FPS)
import grafico2 as g2
from PIL import Image, ImageDraw, ImageFilter

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v25_fio_eletrico.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v25_narracao.mp3")
PAL_TODO = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v25_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
_ifim = [i for i, p in enumerate(PAL_TODO) if _n(p[0]) == "lembra"][-1]
PAL = PAL_TODO[:_ifim + 1]
DUR = PAL[-1][2] + 0.15
TMP = os.path.join(AQUI, "_tmp_v25"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "25_fio_eletrico.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")
VERDE_CLARO = (74, 222, 128)
VERM_CLARO = (248, 113, 113)
AZUL_RAIO = (140, 210, 255)


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


def _cl(x):
    return max(0.0, min(1.0, x))


M = {k: T(*v) if isinstance(v, tuple) else T(v) for k, v in {
    "seu": ("Seu", 1), "nao": ("Não", 1), "tempestade": "Tempestade", "poste": "poste", "despenca": "despenca", "teto": "teto",
    "faisca": "faísca", "comenta": "Comenta", "eletricidade": "eletricidade", "lataria": "lataria", "chao": ("chão", 1),
    "enquanto": "Enquanto", "atinge": "atinge", "mas": "Mas", "pisa": "pisa", "mao": "mão", "corpo": "corpo", "certo": "certo",
    "ficar": ("ficar", 1), "metal": "metal", "ligar": "ligar", "companhia": "companhia", "alguem": "alguém", "grita": "grita",
    "metros": "metros", "chao2": ("chão", 3), "energizado": "energizado", "so": "Só", "fogo": "fogo", "abre": "abre",
    "pula": "pula", "juntos": "juntos", "tocar": "tocar", "afasta": "afasta", "passinhos": "passinhos",
    "arrastando": "arrastando", "porque": "Porque"}.items()}

# ------------------------------------------------------------------ cena
CX, CZ = 1.75, 0.0                 # seu carro, parado na faixa da direita
AX, AZ = -4.4, -4.5                # poste que cai (calçada esquerda), tomba pra +x atravessando a rua
BX, BZ = 4.3, 24.0                 # poste que fica de pé (calçada direita)
QUEDA = 1.47
TQ0, TQ1 = M["poste"] + 0.05, M["despenca"] + 0.05     # o poste cai
TC = M["teto"] - 0.05                                   # o cabo pousa no carro
TSTOP = TQ0 + 0.6
CONTATO = (CX, 1.62, CZ - 0.8)                          # cabo em cima do para-brisa
CHAO = (2.7, 0.06, -3.3)                                # cabo no asfalto


def cena(t):
    for nome, a in (("loop", M["porque"]), ("arrasta", M["afasta"] - 0.12), ("pulo", M["abre"] - 0.3), ("fogo", M["so"]),
                    ("ajuda", M["alguem"] - 0.12), ("certo", M["certo"] - 0.5), ("perigo", M["mas"]),
                    ("dentro", M["enquanto"]), ("explica", M["eletricidade"] - 0.12), ("comenta", M["comenta"]),
                    ("tempestade", M["tempestade"])):
        if t >= a:
            return nome
    return "gancho"


def topo_a(ang):
    """topo do poste A dado o ângulo de queda (tomba pra +x)"""
    return (AX + 8.6 * math.sin(ang), 0.18 + 8.6 * math.cos(ang), AZ)


def poste_ang(t):
    if cena(t) != "tempestade":
        return QUEDA
    u = _cl((t - TQ0) / (TQ1 - TQ0))
    a = QUEDA * u * u
    if t > TQ1:
        a = QUEDA - 0.06 * math.exp(-7 * (t - TQ1)) * abs(math.sin(16 * (t - TQ1)))
    return a


def cabo(t):
    btop = (BX, 8.6, BZ)
    cai = [btop, (3.7, 5.6, 13), (2.6, 2.6, 4.5), (CX, 1.62, 1.2), CONTATO, (CX + 0.1, 1.15, -1.7), (2.1, 0.4, -2.6), CHAO,
           (3.6, 0.07, -4.0), topo_a(QUEDA)]
    if cena(t) != "tempestade":
        return cai
    at = topo_a(poste_ang(t))
    pe = []
    for i in range(len(cai)):                                    # cabo esticado entre os postes, com barriga
        f = i / (len(cai) - 1)
        x, y, z = lerp(btop[0], at[0], f), lerp(btop[1], at[1], f) - 1.2 * math.sin(math.pi * f), lerp(btop[2], at[2], f)
        pe.append((x, y, z))
    u = _cl((t - TQ1 + 0.25) / (TC - TQ1 + 0.25))
    u = u * u
    return [tuple(lerp(a, b, u) for a, b in zip(p, q)) for p, q in zip(pe, cai)]


def faiscas(t):
    nome = cena(t)
    if nome == "tempestade" and t < TC:
        return []
    rnd = random.Random(int(t * FPS) * 7 + 3)
    out = []
    pontos = [CHAO] if camera_nome(t) == "rosto" else [CONTATO, CHAO]
    for (x, y, z) in pontos:
        k = 0.6 + 0.4 * math.sin(t * 23)
        for j in range(4):
            out.append([x + rnd.uniform(-0.35, 0.35), y + rnd.uniform(0.0, 0.5), z + rnd.uniform(-0.35, 0.35),
                        rnd.uniform(0.2, 0.75) * k, rnd.random() < 0.45])
    if nome == "tempestade" and t < TC + 0.5:                       # chuva de faísca no contato
        u = (t - TC) / 0.5
        for j in range(8):
            out.append([CONTATO[0] + rnd.uniform(-1.2, 1.2) * u, CONTATO[1] + 0.8 * u - 1.6 * u * u + rnd.uniform(0, 0.4),
                        CONTATO[2] + rnd.uniform(-1.2, 1.2) * u, rnd.uniform(0.4, 1.0), False])
    return out


def carro(t):
    nome = cena(t)
    car = {"x": CX, "z": CZ, "yaw": 0.0, "conv": True, "cara": "normal"}
    if nome == "tempestade":
        if t < TSTOP:
            car["z"] = CZ + 3.8 * (TSTOP - t) ** 2
            car["freio"] = t > TQ0 - 0.1
        car["cara"] = "susto" if t > TQ0 else "normal"
        if t > TQ0 - 0.1 and t < TSTOP + 0.3:
            car["pitch"] = 0.035
    if nome in ("gancho", "loop", "comenta", "fogo"):
        car["cara"] = "susto" if nome != "comenta" else "nervoso"
    if nome == "gancho" and M["seu"] < t < M["nao"] + 0.1:       # o instinto: abrir a porta
        car["porta"] = 0.45 * _cl((t - M["seu"] - 0.3) / 0.6)
        car["cara"] = "nervoso"
    if nome in ("explica", "dentro", "certo", "ajuda"):
        car["cara"] = "feliz" if (nome == "dentro" and t > M["atinge"] - 0.4) else "normal"
    if nome == "certo" and t >= M["ligar"] - 0.2:
        car["cel"] = True
    if nome == "ajuda":
        car["cara"] = "bravo" if t >= M["grita"] - 0.1 else "normal"
    if nome in ("perigo", "pulo", "arrasta"):
        car["semMot"] = True
        car["porta"] = 1.05 if nome != "pulo" else 1.05 * _cl((t - M["abre"]) / 0.4)
    return car


def pedestres(t):
    nome = cena(t)
    out = []
    if nome == "perigo":                                  # você do lado de fora, com a mão no carro
        k = _cl((t - M["mao"] + 0.5) / 0.5)
        out.append({"x": CX - 1.55, "z": CZ - 0.3, "yaw": -math.pi / 2, "anda": 0, "mao": k, "susto": 0})
    elif nome == "pulo":
        tp = M["pula"] - 0.05
        if t < tp:
            out.append({"x": CX - 1.0, "y": 0.42, "z": CZ - 0.2, "yaw": math.pi / 2, "anda": 0, "susto": 0.3})
        else:
            u = _cl((t - tp) / 0.55)
            out.append({"x": lerp(CX - 1.0, CX - 2.7, u), "y": 0.42 * (1 - u) + 0.7 * math.sin(math.pi * u), "z": CZ - 0.2, "yaw": math.pi / 2,
                        "anda": 0, "susto": 0.55})
    elif nome == "arrasta":
        u = t - (M["afasta"] - 0.12)
        x = CX - 2.7 - 0.85 * u
        out.append({"x": x, "y": 0.05 * abs(math.sin(u * 9)), "z": CZ - 0.2, "yaw": math.pi / 2, "anda": 0.12, "fase": u * 18, "susto": 0.15})
    if nome == "ajuda":                                    # alguém vindo ajudar
        u = _cl((t - M["alguem"] + 0.1) / 1.8)
        para = t >= M["grita"]
        x, z = lerp(-8.5, -5.0, ease(u)), lerp(9.0, 5.0, ease(u))
        out.append({"x": x, "z": z, "yaw": math.atan2(-(CX - x), -(CZ - z)) if False else 2.3, "anda": 0 if (u >= 1 or para) else 1.0,
                    "fase": t * 9, "susto": 0.6 if para else 0})
    return out


def fogo(t):
    nome = cena(t)
    if nome not in ("fogo", "pulo", "arrasta"):
        return None
    k = _cl((t - M["fogo"] + 0.6) / 0.6) if nome == "fogo" else 1.0
    return {"x": CX, "y": 1.0, "z": CZ - 1.5, "k": 0.3 + 0.9 * k, "fase": t}


# ------------------------------------------------------------------ câmeras
CORTES_CAM = sorted([
    (0, "gancho"), (M["tempestade"], "largo"), (M["teto"] - 0.15, "teto"), (M["faisca"] - 0.1, "faisca"),
    (M["comenta"], "rosto"), (M["eletricidade"] - 0.12, "explica"), (M["enquanto"], "dentro"),
    (M["mas"], "lado"), (M["certo"] - 0.5, "medio"), (M["ligar"] - 0.2, "rosto"), (M["alguem"] - 0.12, "drone"),
    (M["so"], "fogo"), (M["abre"] - 0.3, "pulo"), (M["afasta"] - 0.12, "arrasta"), (M["porque"], "gancho")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["tempestade"], M["comenta"], M["eletricidade"] - 0.12, M["mas"], M["certo"] - 0.5, M["alguem"] - 0.12, M["so"],
         M["abre"] - 0.3, M["afasta"] - 0.12, M["porque"]]


def camera_nome(t):
    return [n for c, n in CORTES_CAM if c <= t][-1]


def camera(t, car, peds):
    c0 = [c for c, _ in CORTES_CAM if c <= t][-1]
    nome = camera_nome(t); u = t - c0
    cz = car["z"]
    if nome == "gancho":
        k = 0.2 * min(u, 4) if t < M["porque"] else 0.2 * (DUR - t)
        cam = {"x": -3.2, "y": 2.5, "z": -9.0 + k, "lx": CX, "ly": 1.6, "lz": -0.6, "fov": 50}
    elif nome == "largo":
        cam = {"x": -6.5, "y": 6.0, "z": 21 - 0.6 * u, "lx": 0.5, "ly": 3.2, "lz": -3, "fov": 56}
    elif nome == "teto":
        cam = {"x": -3.2, "y": 3.6, "z": 5.5 - 0.3 * u, "lx": CX, "ly": 1.3, "lz": -1.0, "fov": 48}
    elif nome == "faisca":
        cam = {"x": -0.6, "y": 2.4, "z": -4.6 + 0.2 * u, "lx": CX, "ly": 1.3, "lz": -1.2, "fov": 46}
    elif nome == "rosto":
        k = ease(_cl(u / 1.2))
        cam = {"x": CX - 0.35, "y": 2.35, "z": cz - 3.3 + 0.5 * k, "lx": CX - 0.4, "ly": 2.05, "lz": cz, "fov": 40}
    elif nome == "explica":
        cam = {"x": -4.6, "y": 6.5, "z": -7.0 + 0.25 * u, "lx": CX, "ly": 0.5, "lz": -0.3, "fov": 46}
    elif nome == "dentro":
        cam = {"x": -3.0, "y": 3.4, "z": -4.8 + 0.2 * u, "lx": CX - 0.3, "ly": 1.3, "lz": 0, "fov": 46}
    elif nome == "lado":
        cam = {"x": -4.5, "y": 2.6, "z": 3.2 - 0.2 * u, "lx": CX - 0.9, "ly": 1.0, "lz": -0.6, "fov": 48}
    elif nome == "medio":
        cam = {"x": -2.6, "y": 2.8, "z": -5.0 + 0.2 * u, "lx": CX - 0.2, "ly": 1.5, "lz": 0, "fov": 46}
    elif nome == "drone":
        cam = {"x": -3.0, "y": 27, "z": 15, "lx": CX - 1, "ly": 0, "lz": -1.5, "fov": 54}
    elif nome == "fogo":
        cam = {"x": -4.0, "y": 2.6, "z": -8.0 + 0.3 * u, "lx": CX, "ly": 1.2, "lz": -1.0, "fov": 48}
    elif nome == "pulo":
        cam = {"x": -2.0, "y": 2.0, "z": -7.2, "lx": CX - 1.6, "ly": 0.8, "lz": 0, "fov": 48}
    elif nome == "arrasta":
        px = peds[0]["x"] if peds else -2
        cam = {"x": px - 0.6, "y": 2.0, "z": 6.8, "lx": px + 0.7, "ly": 0.7, "lz": 0, "fov": 50}
    else:
        raise ValueError(nome)
    if nome == "largo" and TQ1 <= t < TQ1 + 0.4:            # tremida curta no impacto do poste
        k = 1 - (t - TQ1) / 0.4
        cam["x"] += 0.18 * k * math.sin(t * 61); cam["y"] += 0.14 * k * math.sin(t * 47 + 1)
    return cam


def estado(t):
    nome = cena(t)
    car = carro(t)
    peds = pedestres(t)
    fg = fogo(t)
    rel = 0.0
    tl = M["tempestade"] + 0.15
    if 0 <= t - tl < 0.25:
        rel = 1.0 if (t - tl) < 0.08 or 0.14 < (t - tl) < 0.2 else 0.35
    tubo = None
    if nome == "ajuda" and t >= M["metros"] - 0.4:
        pts = [[CX + 10 * math.cos(a / 24 * 2 * math.pi), CZ + 10 * math.sin(a / 24 * 2 * math.pi)] for a in range(25)]
        tubo = {"pts": pts, "prog": _cl((t - M["metros"] + 0.4) / 1.0), "cor": "#facc15", "r": 0.2}
    st = {"mundo": "bairro", "look": "v2", "contorno": True, "noite": False, "truck": None, "rig": None, "onc": None, "arrow": None,
          "zona": None, "xis": None, "pick": None, "tri": None, "placa": None, "fimFaixa": None, "moto": None, "fum": None,
          "tubo": tubo, "car": car, "peds": peds, "freada": None, "cars": [{"x": -1.75, "z": 26, "yaw": math.pi}],
          "pedras": [], "chuva": 0.7, "chuvaFase": t, "vento": 0.6, "relampago": rel,
          "posteQ": {"x": AX, "z": AZ, "yaw": math.pi, "queda": poste_ang(t)}, "posteB": {"x": BX, "z": BZ, "yaw": 0},
          "cabo": cabo(t), "faiscas": faiscas(t), "fogo": fg}
    st["cam"] = camera(t, car, peds)
    p0 = peds[0] if peds else {"x": 0, "z": 0}
    p1 = peds[-1] if peds else {"x": 0, "z": 0}
    py = p0.get("y", 0)
    st["proj"] = [[CX - 0.4, 2.15, car["z"] + 0.12],                                     # 0 cabeça do motorista
                  list(CONTATO),                                                         # 1 cabo no carro
                  [CX - 0.9, 1.05, car["z"] - 2.0], [CX - 0.95, 1.1, car["z"] + 2.0],    # 2,3 lataria (esq frente/trás)
                  [CX + 0.9, 1.05, car["z"] - 2.0], [CX + 0.95, 1.1, car["z"] + 2.0],    # 4,5 lataria (dir)
                  [CX - 0.95, 0.03, car["z"] - 1.35], [CX - 0.95, 0.03, car["z"] + 1.35],  # 6,7 rodas esq
                  [CX + 0.95, 0.03, car["z"] - 1.35], [CX + 0.95, 0.03, car["z"] + 1.35],  # 8,9 rodas dir
                  [p0["x"], 1.66 + py, p0["z"]], [p0["x"], 0.03 + py, p0["z"]],         # 10 cabeça, 11 pés (você fora)
                  [p0["x"] + 0.62, 1.38 + py, p0["z"] + 0.1],                           # 12 mão
                  [p1["x"], 1.7, p1["z"]],                                               # 13 quem vem ajudar
                  [CX - 10, 0.05, CZ],                                                   # 14 borda dos 10 m
                  list(CHAO),                                                            # 15 cabo no chão
                  [CX, 1.2, car["z"]],                                                   # 16 carro
                  [CX - 0.95, 0.9, car["z"] - 0.2]]                                      # 17 lateral do carro (tronco/mão)
    return st


# ------------------------------------------------------------------ raios 2D
def raio(img, pts, t, cor=AZUL_RAIO, larg=10, seed=0):
    """linha de choque em zigue-zague entre pontos projetados, com brilho"""
    if len(pts) < 2:
        return
    rnd = random.Random(int(t * FPS) * 13 + seed)
    linha = []
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        n = max(3, int(math.hypot(x1 - x0, y1 - y0) / 45))
        for i in range(n):
            f = i / n
            off = 0 if i == 0 else rnd.uniform(-1, 1) * 18
            dx, dy = x1 - x0, y1 - y0
            L = math.hypot(dx, dy) or 1
            linha.append((x0 + dx * f - dy / L * off, y0 + dy * f + dx / L * off))
    linha.append(pts[-1])
    cam = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(cam)
    d.line(linha, fill=cor + (150,), width=larg * 3, joint="curve")
    cam = cam.filter(ImageFilter.GaussianBlur(9))
    d = ImageDraw.Draw(cam)
    d.line(linha, fill=cor + (255,), width=larg, joint="curve")
    d.line(linha, fill=(255, 255, 255, 255), width=max(2, larg // 3), joint="curve")
    img.paste(cam, (0, 0), cam)


# ------------------------------------------------------------------ sobreposições
def _c(txt, fundo, cor=BRANCO, tam=56, **kw):
    return cartao([txt], fundo=fundo, cor_txt=cor, tam=tam, **kw)


CARDS = {
    "certo": _c("O CERTO É:", VERDE, tam=60),
    "dentro": _c("FICA DENTRO", BRANCO, PRETO, 56),
    "metal": _c("NÃO ENCOSTA EM METAL", BRANCO, PRETO, 52),
    "liga": _c("LIGA 193 + COMPANHIA DE ENERGIA", BRANCO, PRETO, 42),
    "longe": _c("NINGUÉM CHEGA PERTO", BRANCO, PRETO, 52),
    "juntos": _c("PULA COM OS PÉS JUNTOS", BRANCO, PRETO, 52),
    "nunca": _c("NUNCA CARRO E CHÃO JUNTOS", VERMELHO, BRANCO, 48),
    "passinhos": _c("PASSINHOS CURTOS", BRANCO, PRETO, 56),
    "arrasta": _c("ARRASTANDO, PÉS COLADOS", BRANCO, PRETO, 50),
}
CORES = {"tensão": AMARELO_VIVO, "sai": VERMELHO, "correndo": VERMELHO, "faísca": AMARELO_VIVO, "lataria": AMARELO_VIVO,
         "chão": AMARELO_VIVO, "dentro": VERDE, "atinge": VERDE, "corpo": VERMELHO, "caminho": VERMELHO, "metal": VERMELHO,
         "193": VERDE, "energia": VERDE, "longe": VERMELHO, "metros": AMARELO_VIVO, "energizado": AMARELO_VIVO,
         "fogo": VERMELHO, "juntos": VERDE, "curtos": VERDE, "arrastando": VERDE, "poste": AMARELO_VIVO, "cabo": AMARELO_VIVO}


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
    P = lambda i: tuple(proj[i][:2])

    def tit(linhas, t0, tam=110, fixo=False):
        titulo(img, linhas, 130, 9 if fixo else t - t0, tam=tam)

    def card(k, t0, y=120):
        colar_animado(img, CARDS[k], W / 2, y, t - t0)

    def ok(*i):
        return all(proj[j][2] for j in i)

    if nome in ("gancho", "loop"):
        if nome == "gancho":
            tit([[("FIO DE ALTA TENSÃO", BRANCO)], [("NO SEU CARRO", VERMELHO)]], 0, tam=96, fixo=True)
        if nome == "gancho" and t < 0.9 and ok(1):
            g2.onomatopeia(img, "BZZZT!", proj[1][0] + 60, proj[1][1] - 300, t + 0.3, tam=130, rot=-8, dur=1.2)
        if nome == "gancho" and M["seu"] + 0.2 <= t < M["nao"] and ok(0):
            g2.balao(img, "SAI CORRENDO?!", (min(P(0)[0], W * 0.45), P(0)[1]), t - M["seu"] - 0.2, tam=58, lado=1, dy=-280)
        if nome == "gancho" and t >= M["nao"] - 0.1:
            g2.carimbo(img, ["NÃO SAI!"], W / 2, 600, t - M["nao"] + 0.1, tam=140)
    elif nome == "tempestade":
        if t >= TC and ok(1):
            g2.onomatopeia(img, "BZZZT!", proj[1][0], proj[1][1] - 320, t - TC, tam=140, rot=8, dur=1.4)
        if camera_nome(t) == "largo" and ok(16) and t < TQ0 + 0.2 and t > M["tempestade"] + 0.3:
            rotulo(img, "VOCÊ", P(16)[0], P(16)[1] - 120, VERMELHO, t - M["tempestade"] - 0.3, tam=70)
    elif nome == "comenta":
        tit([[("VOCÊ", BRANCO)], [("SAIRIA?", VERMELHO)]], M["comenta"], tam=140)
        g2.balao(img, "E AGORA?!", (W * 0.42, proj[0][1]), t - M["comenta"] - 0.1, tam=60, lado=1, dy=-300)
    elif nome == "explica":
        if t >= M["eletricidade"] and ok(1, 2, 3, 4, 5):
            u = _cl((t - M["eletricidade"]) / 1.2)
            caminho = [P(1), P(2), P(3)] if u < 0.5 else [P(1), P(2), P(3), P(5), P(4), P(2)]
            raio(img, caminho, t, larg=9, seed=1)
        if t >= M["lataria"] - 0.1:
            g2.aponta(img, "PELA LATARIA", P(2), (W * 0.32, P(2)[1] - 420), t - M["lataria"] + 0.1, cor=AZUL_RAIO)
        if t >= M["chao"] - 0.2 and ok(6, 7, 8, 9):
            for i, (a, b) in enumerate(((2, 6), (3, 7), (4, 8), (5, 9))):
                raio(img, [P(a), P(b)], t, larg=8, seed=10 + i)
            g2.aponta(img, "PRO CHÃO", P(6), (W * 0.72, min(P(6)[1] - 380, 1150)), t - M["chao"] + 0.2, cor=AMARELO_VIVO)
    elif nome == "dentro":
        if ok(1, 2, 3, 4, 5, 6, 7, 8, 9):
            raio(img, [P(1), P(2), P(6)], t, larg=8, seed=2); raio(img, [P(1), P(4), P(8)], t, larg=8, seed=3)
            raio(img, [P(3), P(7)], t, larg=7, seed=4); raio(img, [P(5), P(9)], t, larg=7, seed=5)
        if t >= M["atinge"] - 0.4:
            g2.carimbo(img, ["DENTRO:", "PROTEGIDO"], W / 2, 560, t - M["atinge"] + 0.4, cor=(22, 163, 74), tam=104)
        elif ok(0):
            g2.aponta(img, "VOCÊ", P(0), (W * 0.36, P(0)[1] - 380), t - M["enquanto"] - 0.1, cor=VERDE_CLARO)
    elif nome == "perigo":
        if t >= M["mao"] - 0.1 and ok(1, 12, 10, 11):
            raio(img, [P(1), P(17), P(12), P(10)], t, cor=(255, 90, 70), larg=11, seed=6)
            raio(img, [P(10), P(11)], t, cor=(255, 90, 70), larg=11, seed=7)
        if t >= M["corpo"] - 0.1:
            g2.carimbo(img, ["SEU CORPO", "VIRA O CAMINHO"], W / 2, 560, t - M["corpo"] + 0.1, tam=96)
        elif ok(12) and t >= M["mao"] - 0.1:
            g2.aponta(img, "MÃO NO CARRO", P(12), (W * 0.36, P(12)[1] - 420), t - M["mao"] + 0.1, cor=VERM_CLARO)
    elif nome == "certo":
        card("certo", M["certo"] - 0.5)
        if t >= M["ficar"] - 0.1:
            card("dentro", M["ficar"] - 0.1, 250)
        if t >= M["metal"] - 0.5:
            card("metal", M["metal"] - 0.5, 375)
        if t >= M["ligar"] - 0.1:
            card("liga", M["ligar"] - 0.1, 500)
    elif nome == "ajuda":
        if ok(0) and t >= M["grita"] - 0.1:
            g2.balao(img, "FICA LONGE!", (max(W * 0.35, min(P(0)[0], W * 0.62)), P(0)[1]), t - M["grita"] + 0.1, tam=60, lado=1, dy=-240)
        if ok(16, 14) and t >= M["metros"] - 0.3:
            g2.medida(img, P(16), P(14), "10 m", t - M["metros"] + 0.3, cor=AMARELO_VIVO)
        if t >= M["chao2"] - 0.1 and ok(15, 6, 8):
            for i, ang in enumerate(range(0, 360, 60)):
                cx, cy = P(15)
                raio(img, [P(15), (cx + 230 * math.cos(math.radians(ang + 20 * math.sin(t * 3))), cy + 90 * math.sin(math.radians(ang)))], t, cor=AMARELO_VIVO, larg=6, seed=20 + i)
        if t >= M["energizado"] - 0.2:
            card("longe", M["energizado"] - 0.2, 120)
    elif nome == "fogo":
        g2.carimbo(img, ["SÓ SE", "PEGAR FOGO"], W / 2, 560, t - M["so"] - 0.2, cor=(234, 88, 12), tam=110)
    elif nome == "pulo":
        if t >= M["pula"] - 0.1:
            card("juntos", M["pula"] - 0.1)
        if t >= M["tocar"] - 0.1:
            card("nunca", M["tocar"] - 0.1, 250)
        if ok(11) and M["juntos"] - 0.2 <= t < M["tocar"]:
            g2.aponta(img, "PÉS JUNTOS", P(11), (W * 0.74, P(11)[1] - 230), t - M["juntos"] + 0.2, cor=VERDE_CLARO)
    elif nome == "arrasta":
        card("passinhos", M["passinhos"] - 0.1)
        if t >= M["arrastando"] - 0.1:
            card("arrasta", M["arrastando"] - 0.1, 250)
    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…"), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
    return img


# ------------------------------------------------------------------ som
def trilha_sfx(caminho):
    import sfx
    import numpy as np
    tr = sfx.Trilha(DUR)
    d = DUR + 0.5
    chuva = sfx._bp(sfx._ruido(d), 250, 2800); chuva = chuva / np.abs(chuva).max()   # chuva grave e baixa (sem chiado)
    tr.add(0, chuva, 0.022)
    tt = np.arange(int(sfx.SR * d)) / sfx.SR                  # zumbido elétrico (só com o cabo no carro)
    zum = (np.sin(2 * np.pi * 60 * tt) + 0.5 * np.sin(2 * np.pi * 120 * tt)) * 0.3
    env = np.clip((tt - TC) / 0.3, 0, 1) * np.clip((TC + 6.0 - tt) / 1.5, 0, 1)   # só logo depois do cabo cair, e some
    tr.add(0, zum * env, 0.07)
    rnd = random.Random(5)
    for t0 in [x / 10 for x in range(0, int(DUR * 10))]:      # estalos de faísca
        if not (t0 < 1.5 or TC <= t0 < TC + 3.5):              # só na abertura e quando o cabo cai
            continue
        if rnd.random() < 0.3:
            tr.add(t0, sfx.vidro_trinca(0.15) * 0.5, 0.18)
    x = sfx._lp(sfx._lp(sfx._ruido(2.2), 160), 160); x = x / np.abs(x).max() * sfx._env(len(x), 0.03, 1.6)
    tr.add(M["tempestade"] + 0.15, x, 0.6)                    # trovão
    tr.add(TQ0, sfx.whoosh(0.7), 0.35)
    tr.add(TQ1 - 0.03, sfx.batida(1.0), 0.6)
    tr.add(TSTOP - 0.9, sfx.freada(0.9), 0.3)
    tr.add(TC - 0.02, sfx.vidro_trinca(0.5), 0.6)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.35)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.12, sfx.whoosh(0.25), 0.16)
    tr.add(M["nao"] - 0.1, sfx.errado(), 0.4)
    tr.add(M["atinge"] - 0.4, sfx.certo(), 0.4)
    tr.add(M["corpo"] - 0.1, sfx.errado(), 0.4)
    tr.add(M["so"] - 0.2, sfx.errado(), 0.3)
    for i, p in enumerate([M["certo"] - 0.5, M["ficar"] - 0.1, M["metal"] - 0.5, M["ligar"] - 0.1, M["energizado"] - 0.2,
                           M["pula"] - 0.1, M["tocar"] - 0.1, M["passinhos"] - 0.1, M["arrastando"] - 0.1]):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.35)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    prev = sys.argv[1:] and sys.argv[1] == "preview"
    ts = ([float(x) for x in os.environ.get("TS", "0 0.5 3.8 5.4 6.8 7.6 8.6 9.3 10.4 11.5 13.6 15.5 17.0 18.9 21.5 23.0 25.5 28.5 31.5 33.5 35.8 37.5 39.6 40.2 42.0 44.5 46.5 48.6").split()]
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
