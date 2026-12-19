#!/usr/bin/env python3
"""v28 "Seu carro caiu na água. Seu instinto manda abrir a porta. Não abre." — ESTILO V2.
Rio com ponte (mundo 'rio'), conversível com capota e vidros (s.car.capota / vidro / cinto / agua), câmera embaixo
d'água (s.sub), bolhas, splash e você nadando pra fora. O vídeo corta em "...lembra:" e o começo fecha o loop.
Uso: python3 v28_carro_agua.py [preview]   (TS="1 2 3" escolhe os tempos da prévia)"""
import os, sys, json, math, subprocess, re, random
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor")); sys.path.insert(0, AQUI)
import motor
from motor import (ease, lerp, cartao, colar_animado, palavra_grande, titulo, palavra_em, alinhar_roteiro, rotulo,
                   PRETO, BRANCO, VERDE, VERMELHO, AMARELO_VIVO, W, H, FPS)
import grafico2 as g2
import painel
from PIL import Image, ImageDraw, ImageFilter

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v28_carro_agua.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v28_narracao.mp3")
PAL_TODO = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v28_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
_ifim = [i for i, p in enumerate(PAL_TODO) if _n(p[0]) == "lembra"][-1]
PAL = PAL_TODO[:_ifim + 1]
DUR = PAL[-1][2] + 0.15
TMP = os.path.join(AQUI, "_tmp_v28"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "28_carro_agua.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")
VERDE_CLARO = (74, 222, 128)
VERM_CLARO = (248, 113, 113)
AZUL = (125, 211, 252)


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


def _cl(x):
    return max(0.0, min(1.0, x))


M = {k: T(*v) if isinstance(v, tuple) else T(v) for k, v in {
    "seu2": ("seu", 2), "porta": ("porta", 1), "nao": ("Não", 1), "uma": ("Uma", 1), "ponte": "ponte", "rio": "rio",
    "por": "Por", "comenta": "Comenta", "com": ("Com", 1), "pressao": "pressão", "fechada": "fechada", "gasta": "gasta",
    "segundos2": ("segundos", 2), "e_se": ("se", 1), "invade": "invade", "afunda": "afunda", "certo": "certo",
    "cinto": ("cinto", 1), "janela": ("janela", 1), "sai": ("sai", 1), "solta": ("Solta", 1), "cinto2": ("cinto", 2),
    "vidro": ("vidro", 1), "eletrico": "elétrico", "tem": "Tem", "solta2": ("Solta", 2), "velha": "velha",
    "se2": ("Se", 2), "quebra": "quebra", "canto": "canto", "nunca": "Nunca", "resistente": "resistente",
    "nao3": ("não", 3), "ligando": "ligando", "primeiro2": ("Primeiro", 2), "depois": ("depois", 2), "porque": "Porque"}.items()}
M["e_se"] -= 0.18                                   # "E se ela abrir"

# ------------------------------------------------------------------ cena (água em y = 0; ponte em y 3.2 ao longo de z)
FX, FZ = 12.0, -2.5                  # onde o carro boia
YB = -0.62                          # altura do carro boiando
TERRA = 3.2



def cena(t):
    for nome, a in (("loop", M["porque"]), ("sai", M["nao3"] - 0.12), ("parabrisa", M["nunca"] - 0.1), ("quebra", M["se2"]),
                    ("crianca", M["tem"]), ("janela", M["solta"]), ("certo", M["certo"] - 0.12), ("afunda", M["e_se"]),
                    ("pressao", M["com"]), ("comenta", M["comenta"]), ("boia", M["por"]), ("queda", M["uma"])):
        if t >= a:
            return nome
    return "gancho"


TQ = M["rio"] - 0.15                # impacto na água
TS = TQ - 0.9                       # sai da ponte


def boiando(t, extra_pitch=0.0):
    return {"x": FX, "y": YB + 0.05 * math.sin(t * 1.7), "z": FZ, "yaw": 0.35, "pitch": -0.1 + extra_pitch + 0.02 * math.sin(t * 1.3),
            "roll": 0.03 * math.sin(t * 1.1)}


def carro(t):
    nome = cena(t)
    base = {"conv": True, "capota": True, "cara": "normal", "cinto": True}
    if nome == "queda":
        if t < TS - 1.0:                                      # na pista, chegando na ponte
            z = 17 + 15 * (TS - 1.0 - t)
            return {**base, "x": 1.8, "y": TERRA, "z": z, "yaw": 0.0, "cara": "normal"}
        if t < TS:                                            # escorrega pra direita, passa a mureta
            u = (t - (TS - 1.0))
            return {**base, "x": 1.8 + 2.6 * u * u, "y": TERRA + 0.5 * math.sin(math.pi * _cl((u - 0.7) / 0.3)), "z": 17 - 15 * u,
                    "yaw": -0.45 * u, "cara": "susto"}
        if t < TQ:                                            # voando pra água
            u = (t - TS) / (TQ - TS)
            return {**base, "x": lerp(4.4, FX, u), "y": TERRA + 0.6 - (TERRA + 0.6 - YB) * u * u, "z": lerp(2.0, FZ, u),
                    "yaw": lerp(-0.45, 0.35, u), "pitch": -0.5 * u, "cara": "susto"}
        k = math.exp(-4 * (t - TQ))
        b = boiando(t)
        b["y"] += -0.6 * k * math.sin(9 * (t - TQ)); b["pitch"] += -0.4 * k
        return {**base, **b, "cara": "susto"}
    b = boiando(t)
    car = {**base, **b}
    if nome in ("gancho", "loop"):
        car["cara"] = "nervoso"
        if nome == "gancho" and M["seu2"] + 0.3 < t < M["nao"] + 0.2:
            car["porta"] = 0.06 * abs(math.sin(t * 14))       # empurra e não abre
            car["cara"] = "bravo"
    elif nome == "comenta":
        car["cara"] = "nervoso"
    elif nome == "pressao":
        car["cara"] = "bravo" if t >= M["gasta"] else "nervoso"
        if t >= M["gasta"] - 0.2:
            car["porta"] = 0.05 * abs(math.sin(t * 12))
    elif nome == "afunda":
        u = t - M["e_se"]
        ab = _cl((t - M["e_se"] - 0.3) / 0.35)
        car["porta"] = 0.9 * ab
        fl = _cl((t - M["invade"] + 0.1) / 1.3)
        car["agua"] = fl
        s = _cl((t - M["invade"] - 0.2) / 2.6)
        car["y"] = YB - 5.0 * s * s
        car["pitch"] = -0.1 - 0.35 * s
        car["cara"] = "susto"
    elif nome == "certo":
        car["cara"] = "normal"
    elif nome == "janela":
        car["cinto"] = t < M["cinto2"] + 0.1
        car["vidro"] = ease(_cl((t - M["vidro"] + 0.1) / 1.4))
        car["cara"] = "normal" if t < M["eletrico"] else "feliz"
    elif nome == "crianca":
        car["cinto"] = False; car["vidro"] = 1.0
        car["gira"] = 1.1 * ease(_cl((t - M["tem"]) / 0.5))
    elif nome in ("quebra", "parabrisa"):
        car["cinto"] = False; car["vidro"] = 0.0; car["cara"] = "bravo"
    elif nome == "sai":
        car["cinto"] = False; car["vidro"] = 1.0; car["semMot"] = True
    return car


def nadador(t):
    if cena(t) != "sai":
        return None
    u = t - (M["nao3"] - 0.12)
    k = _cl(u / 2.2)
    # sai pela janela do motorista (lado -x do carro girado) e sobe pra superfície
    x0, z0 = FX - 1.0 * math.cos(0.35) - 0.3, FZ + 1.0 * math.sin(0.35)
    return {"x": x0 - 3.2 * ease(k), "y": lerp(0.1, -0.95, ease(_cl(u / 1.0))), "z": z0 - 0.8 * ease(k), "yaw": 0.35 + math.pi / 2,
            "pitch": -0.55, "fase": u * 7}


def bolhas(t):
    nome = cena(t)
    rnd = random.Random(int(t * FPS))
    out = []
    base = random.Random(3)
    if nome == "afunda":
        car = carro(t)
        for j in range(26):
            ph = (t * 0.7 + base.random()) % 1
            out.append([car["x"] + base.uniform(-1.2, 1.2), car["y"] + 0.6 + ph * 5.5, car["z"] + base.uniform(-2, 2), 0.12 + 0.2 * base.random()])
    if nome in ("gancho", "loop", "boia", "pressao", "comenta"):
        for j in range(8):
            ph = (t * 0.5 + base.random()) % 1
            out.append([FX + base.uniform(-1.4, 1.4), -0.15 - 1.2 * (1 - ph), FZ + base.uniform(-2.2, 2.2), 0.1 + 0.1 * base.random()])
    if nome == "sai":
        n = nadador(t)
        for j in range(10):
            ph = (t * 0.9 + base.random()) % 1
            out.append([n["x"] + base.uniform(-0.4, 0.4), n["y"] + 0.4 + ph * 1.2, n["z"] + base.uniform(-0.4, 0.4), 0.08 + 0.1 * base.random()])
    return [b for b in out if b[1] < -0.12]


# ------------------------------------------------------------------ câmeras
CORTES_CAM = sorted([
    (0, "gancho"), (M["uma"], "ponte"), (TS - 0.05, "queda"), (M["por"], "boia"), (M["comenta"], "rosto"),
    (M["com"], "porta"), (M["gasta"], "porta_perto"), (M["e_se"], "porta"), (M["invade"] + 0.3, "fundo"),
    (M["certo"] - 0.12, "drone"), (M["solta"], "janela"), (M["eletrico"], "janela_fora"), (M["tem"], "janela"),
    (M["se2"], "janela_fora"), (M["nunca"] - 0.1, "frente"), (M["nao3"] - 0.12, "sai"), (M["primeiro2"], "sai_cima"),
    (M["porque"], "gancho")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["uma"], M["por"], M["comenta"], M["com"], M["e_se"], M["certo"] - 0.12, M["solta"], M["tem"], M["se2"],
         M["nunca"] - 0.1, M["nao3"] - 0.12, M["porque"]]


def camera_nome(t):
    return [n for c, n in CORTES_CAM if c <= t][-1]


def camera(t, car):
    c0 = [c for c, _ in CORTES_CAM if c <= t][-1]
    nome = camera_nome(t); u = t - c0
    cx, cy, cz = car["x"], car.get("y", 0), car["z"]
    if nome == "gancho":                     # rente à água, do lado da porta do motorista
        k = 0.15 * min(u, 4) if t < M["porque"] else 0.15 * (DUR - t)
        return {"x": FX - 7.0 + k, "y": 1.2, "z": FZ - 5.0, "lx": FX - 0.2, "ly": 0.55, "lz": FZ + 0.2, "fov": 50}
    if nome == "ponte":
        return {"x": -5.5, "y": 7.5, "z": 40 - 1.0 * u, "lx": 3, "ly": 2.5, "lz": 8, "fov": 52}
    if nome == "queda":
        return {"x": FX + 5, "y": 3.0, "z": FZ - 9 + 0.3 * u, "lx": 6.0, "ly": 1.6, "lz": 2.0, "fov": 56}
    if nome == "boia":
        return {"x": FX + 7.0, "y": 2.8 - 0.2 * u, "z": FZ + 6.0, "lx": FX, "ly": 0.3, "lz": FZ, "fov": 46}
    if nome == "rosto":
        return {"x": cx - 0.35 + 0.8 * math.sin(0.35) * 0, "y": cy + 2.3, "z": cz - 3.4, "lx": cx - 0.4, "ly": cy + 2.0, "lz": cz, "fov": 42}
    if nome in ("porta", "porta_perto"):
        d = 6.0 if nome == "porta" else 4.2
        return {"x": cx - d, "y": 0.75, "z": cz - 1.2, "lx": cx - 0.6, "ly": 0.45, "lz": cz + 0.3, "fov": 48}
    if nome == "fundo":                      # embaixo d'água, acompanhando o carro afundando
        return {"x": cx - 7.0, "y": max(-4.6, cy + 0.2), "z": cz - 5.0, "lx": cx, "ly": cy + 0.6, "lz": cz, "fov": 52, "sub": True}
    if nome == "drone":
        return {"x": FX + 5, "y": 5.0, "z": FZ - 8, "lx": FX, "ly": 0.2, "lz": FZ, "fov": 48}
    if nome == "janela":                     # de fora, colado no vidro do motorista
        return {"x": cx - 2.5, "y": cy + 1.95, "z": cz - 1.6, "lx": cx - 0.5, "ly": cy + 1.7, "lz": cz + 0.1, "fov": 46}
    if nome == "janela_fora":
        return {"x": cx - 4.8, "y": 1.6, "z": cz - 2.6, "lx": cx - 0.4, "ly": 0.9, "lz": cz, "fov": 46}
    if nome == "frente":
        return {"x": cx - 1.6, "y": cy + 2.2, "z": cz - 6.0, "lx": cx, "ly": cy + 1.5, "lz": cz, "fov": 44}
    if nome == "sai":
        return {"x": cx - 7.5, "y": -0.7, "z": cz - 4.5, "lx": cx - 2.5, "ly": -0.1, "lz": cz, "fov": 54, "sub": True}
    if nome == "sai_cima":
        nd = nadador(t)
        return {"x": nd["x"] - 3.2, "y": 2.0, "z": nd["z"] - 5.5, "lx": nd["x"] - 0.4, "ly": 0.4, "lz": nd["z"], "fov": 52}
    raise ValueError(nome)


def estado(t):
    nome = cena(t)
    car = carro(t)
    cam = camera(t, car)
    sub = cam.pop("sub", False)
    sp = None
    if nome == "queda" and TQ <= t < TQ + 1.0:
        sp = {"x": FX - 0.5, "z": FZ + 0.6, "k": (t - TQ) / 1.0}
    st = {"mundo": "rio", "look": "v2", "contorno": True, "noite": False, "truck": None, "rig": None, "onc": None, "arrow": None,
          "zona": None, "xis": None, "pick": None, "tri": None, "placa": None, "fimFaixa": None, "moto": None, "fum": None,
          "tubo": None, "car": car, "peds": [], "freada": None, "cars": [], "pedras": [], "cam": cam, "sub": sub,
          "bolhas": bolhas(t), "splash": sp, "nadador": nadador(t)}
    cx, cy, cz, yw = car["x"], car.get("y", 0), car["z"], car.get("yaw", 0)
    ex, ez = -math.cos(yw), math.sin(yw)                     # direção "pra esquerda" do carro (lado do motorista)
    fx, fz = -math.sin(yw), -math.cos(yw)                    # frente do carro
    pt = lambda lat, y, fr: [cx + ex * lat + fx * fr, cy + y, cz + ez * lat + fz * fr]
    nd = nadador(t) or {"x": 0, "y": 0, "z": 0}
    st["proj"] = [pt(0.4, 2.15, -0.12),                     # 0 cabeça do motorista
                  pt(1.0, 0.75, 0.1),                       # 1 porta do motorista
                  pt(0.9, 1.25, 0.5),                       # 2 canto da janela (frente-baixo)
                  pt(0.0, 1.5, 0.9),                        # 3 para-brisa
                  [cx, cy + 1.0, cz],                       # 4 carro
                  [nd["x"], nd["y"] + 0.3, nd["z"]],        # 5 você nadando
                  pt(0.9, 1.6, 0.0)]                        # 6 vidro do motorista
    return st


# ------------------------------------------------------------------ 2D
def setas_pressao(img, alvo, t, n=4):
    """setas azuis grossas empurrando a porta de fora pra dentro"""
    d = ImageDraw.Draw(img)
    ax, ay = alvo
    for i in range(n):
        y = ay - 150 + i * 100
        pul = 18 * math.sin(t * 8 + i)
        x1 = ax - 90 + pul
        x0 = x1 - 230
        d.line([x0, y, x1 - 40, y], fill=AZUL, width=30)
        d.polygon([(x1, y), (x1 - 60, y - 42), (x1 - 60, y + 42)], fill=AZUL)
        d.line([x0, y, x1 - 40, y], fill=PRETO, width=4)


def trinca(img, c, k):
    d = ImageDraw.Draw(img)
    cx, cy = c
    rnd = random.Random(4)
    for i in range(16):
        a = i / 16 * 2 * math.pi
        L = (60 + rnd.random() * 120) * k
        px, py = cx, cy
        pts = [(px, py)]
        for j in range(3):
            px += math.cos(a + rnd.uniform(-0.3, 0.3)) * L / 3; py += math.sin(a + rnd.uniform(-0.3, 0.3)) * L / 3
            pts.append((px, py))
        d.line(pts, fill=BRANCO, width=6)
    d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=BRANCO)


def tinta_sub(img):
    """filtro azul de embaixo d'água + raios de luz"""
    ov = Image.new("RGB", img.size, (20, 90, 120))
    img = Image.blend(img, ov, 0.28)
    return img


def _c(txt, fundo, cor=BRANCO, tam=56, **kw):
    return cartao([txt], fundo=fundo, cor_txt=cor, tam=tam, **kw)


CARDS = {
    "um": _c("1. CINTO", BRANCO, PRETO, 64), "dois": _c("2. JANELA", BRANCO, PRETO, 64), "tres": _c("3. SAI", VERDE, tam=64),
    "eletrico": _c("VIDRO ELÉTRICO AINDA FUNCIONA", BRANCO, PRETO, 44),
    "crianca": _c("TEM CRIANÇA?", BRANCO, PRETO, 60), "velha": _c("A MAIS VELHA PRIMEIRO", VERDE, tam=54),
    "ajuda": _c("ELA AJUDA COM AS OUTRAS", BRANCO, PRETO, 48),
    "ligando": _c("NÃO PERDE TEMPO LIGANDO", VERMELHO, BRANCO, 48),
    "primeiro": _c("PRIMEIRO SAI", VERDE, tam=58), "depois": _c("DEPOIS PEDE AJUDA", BRANCO, PRETO, 54),
    "segundos": _c("SEGUNDOS PRECIOSOS", VERMELHO, BRANCO, 52),
}
CORES = {"água": AZUL, "porta": VERMELHO, "abre": VERMELHO, "rio": AZUL, "boia": AZUL, "pressão": AZUL, "fechada": VERMELHO,
         "afunda": VERMELHO, "invade": VERMELHO, "cinto": VERDE, "janela": VERDE, "sai": VERDE, "vidro": VERDE,
         "elétrico": VERDE, "criança": AMARELO_VIVO, "velha": VERDE, "canto": VERDE, "lateral": VERDE,
         "nunca": VERMELHO, "resistente": VERMELHO, "ligando": VERMELHO, "preciosos": VERMELHO, "força": VERMELHO}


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
    if cn in ("fundo", "sai"):
        img = tinta_sub(img)
    P = lambda i: tuple(proj[i][:2])

    def tit(linhas, t0, tam=110, fixo=False):
        titulo(img, linhas, 130, 9 if fixo else t - t0, tam=tam)

    def card(k, t0, y=120):
        colar_animado(img, CARDS[k], W / 2, y, t - t0)

    def ok(*i):
        return all(proj[j][2] for j in i)

    if nome in ("gancho", "loop"):
        if nome == "gancho":
            tit([[("SEU CARRO", BRANCO)], [("CAIU NA ÁGUA", VERMELHO)]], 0, tam=110, fixo=True)
            if M["seu2"] + 0.3 <= t < M["nao"] - 0.1 and ok(1):
                g2.aponta(img, "ABRIR A PORTA?", P(1), (W * 0.36, P(1)[1] - 420), t - M["seu2"] - 0.3, cor=AMARELO_VIVO, tam=70)
            if t >= M["nao"] - 0.1:
                g2.carimbo(img, ["NÃO ABRE!"], W / 2, 620, t - M["nao"] + 0.1, tam=140)
    elif nome == "queda":
        if t >= TQ - 0.05 and ok(4):
            g2.onomatopeia(img, "SPLASH!", W * 0.5, max(380, P(4)[1] - 380), t - TQ + 0.05, tam=150, rot=-8, dur=1.3)
    elif nome == "boia":
        crono = painel.cronometro(min(9.9, (t - M["por"]) * 1.0 + 0.0), maximo=10, rotulo="AINDA BOIA")
        crono = crono.resize((470, int(crono.height * 470 / crono.width)))
        painel.colar(img, crono, W * 0.76, 330, t - M["por"])
    elif nome == "comenta":
        tit([[("VOCÊ TENTARIA", BRANCO)], [("A PORTA?", VERMELHO)]], M["comenta"], tam=110)
        g2.balao(img, "ABRE! ABRE!", (W * 0.42, proj[0][1]), t - M["comenta"] - 0.1, tam=58, lado=1, dy=-300)
    elif nome == "pressao":
        if ok(1) and t >= M["pressao"] - 0.2:
            setas_pressao(img, P(1), t)
        if ok(1) and M["pressao"] - 0.2 <= t < M["fechada"] - 0.1:
            g2.aponta(img, "PRESSÃO DA ÁGUA", (P(1)[0] - 200, P(1)[1] - 180), (W * 0.4, P(1)[1] - 520), t - M["pressao"] + 0.2, cor=AZUL, tam=70)
        if t >= M["fechada"] - 0.1 and t < M["gasta"]:
            g2.carimbo(img, ["PORTA TRAVADA"], W / 2, 560, t - M["fechada"] + 0.1, tam=110)
        if t >= M["segundos2"] - 0.1:
            card("segundos", M["segundos2"] - 0.1)
    elif nome == "afunda":
        if ok(1) and M["e_se"] + 0.3 <= t < M["invade"] + 0.3:
            g2.aponta(img, "A PORTA ABRIU...", P(1), (W * 0.42, P(1)[1] - 430), t - M["e_se"] - 0.3, cor=AMARELO_VIVO, tam=70)
        if t >= M["afunda"] - 0.1:
            g2.carimbo(img, ["AFUNDA", "NA HORA"], W / 2, 560, t - M["afunda"] + 0.1, tam=120)
    elif nome == "certo":
        card("um", M["cinto"] - 0.1)
        if t >= M["janela"] - 0.1:
            card("dois", M["janela"] - 0.1, 260)
        if t >= M["sai"] - 0.1:
            card("tres", M["sai"] - 0.1, 400)
    elif nome == "janela":
        if ok(0) and M["cinto2"] - 0.2 <= t < M["vidro"] - 0.2:
            g2.aponta(img, "SOLTA O CINTO", (P(0)[0] + 40, P(0)[1] + 160), (W * 0.62, P(0)[1] - 380), t - M["cinto2"] + 0.2, cor=VERDE_CLARO, tam=70)
        if ok(6) and M["vidro"] - 0.2 <= t < M["eletrico"]:
            g2.aponta(img, "ABRE O VIDRO", P(6), (W * 0.36, P(6)[1] - 420), t - M["vidro"] + 0.2, cor=VERDE_CLARO, tam=70)
        if t >= M["eletrico"] - 0.1:
            card("eletrico", M["eletrico"] - 0.1)
    elif nome == "crianca":
        card("crianca", M["tem"])
        if t >= M["solta2"]:
            card("velha", M["solta2"], 250)
        if t >= M["velha"] + 0.8:
            card("ajuda", M["velha"] + 0.8, 380)
    elif nome == "quebra":
        if ok(2) and t >= M["quebra"] - 0.1:
            trinca(img, P(2), _cl((t - M["quebra"] + 0.1) / 0.3))
            g2.aponta(img, "AQUI: NO CANTO", P(2), (W * 0.36, P(2)[1] - 440), t - M["canto"] + 0.2, cor=VERDE_CLARO, tam=70)
    elif nome == "parabrisa":
        if t < M["resistente"] - 0.3:
            g2.carimbo(img, ["NUNCA O", "PARA-BRISA"], W / 2, 560, t - M["nunca"], tam=110)
        elif ok(3):
            g2.aponta(img, "MUITO MAIS RESISTENTE", P(3), (W * 0.5, 480), t - M["resistente"] + 0.3, cor=VERM_CLARO, tam=66)
    elif nome == "sai":
        card("ligando", M["nao3"] - 0.12)
        if t >= M["primeiro2"] - 0.1:
            card("primeiro", M["primeiro2"] - 0.1, 250)
        if t >= M["depois"] - 0.1:
            card("depois", M["depois"] - 0.1, 380)
        if ok(5) and cn == "sai":
            rotulo(img, "VOCÊ", P(5)[0], P(5)[1] - 110, VERMELHO, t - M["nao3"], tam=70)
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
    agua = sfx._lp(sfx._ruido(d), 500); agua = agua / np.abs(agua).max()
    tt = np.arange(len(agua)) / sfx.SR
    env = np.clip((tt - TQ) / 0.1, 0, 1) * np.clip((TQ + 3.5 - tt) / 1.5, 0, 1)   # só logo depois da queda (sem chiado no gancho)
    tr.add(0, agua * env, 0.06)
    tr.add(M["uma"], sfx.estrada(TQ - M["uma"]), 0.05)
    tr.add(TS - 0.5, sfx.freada(0.8), 0.35)
    tr.add(TS - 0.05, sfx.batida(0.7), 0.35)
    tr.add(TQ - 0.02, sfx.splash(0.9), 0.9)
    tr.add(TQ, sfx.batida(0.6), 0.3)
    for t0 in (M["invade"], M["invade"] + 0.4):
        tr.add(t0, sfx.splash(0.7), 0.5)
    rnd = random.Random(2)
    for t0 in [x / 8 for x in range(int(DUR * 8))]:                       # bolhinhas embaixo d'água
        if cena(t0) == "afunda" and rnd.random() < 0.4:
            ttt = np.arange(int(sfx.SR * 0.08)) / sfx.SR
            f = rnd.uniform(500, 1200)
            tr.add(t0, np.sin(2 * np.pi * (f + 3000 * ttt) * ttt) * np.exp(-ttt * 40), 0.12)
    rb = random.Random(11)                                                  # bolhas suaves no gancho (carro boiando)
    t0 = 0.15
    while t0 < M["uma"] - 0.2:
        ttt = np.arange(int(sfx.SR * 0.1)) / sfx.SR
        f = rb.uniform(220, 420)
        blub = np.sin(2 * np.pi * (f + 1400 * ttt) * ttt) * np.exp(-ttt * 30)
        tr.add(t0, blub, 0.16)
        t0 += rb.uniform(0.28, 0.6)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.35)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.12, sfx.whoosh(0.25), 0.16)
    for i in range(6):                                                     # empurrando a porta
        tr.add(M["seu2"] + 0.4 + i * 0.22, sfx.batida(0.15), 0.12)
    tr.add(M["nao"] - 0.1, sfx.errado(), 0.4)
    tr.add(M["fechada"] - 0.1, sfx.errado(), 0.3)
    tr.add(M["afunda"] - 0.1, sfx.errado(), 0.35)
    tr.add(M["quebra"] - 0.1, sfx.vidro_trinca(), 0.5)
    tr.add(M["nunca"], sfx.errado(), 0.35)
    tr.add(M["cinto2"], sfx.clique(), 0.5)
    for i, p in enumerate([M["cinto"] - 0.1, M["janela"] - 0.1, M["sai"] - 0.1]):   # só a regra "cinto, janela, sai"
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.3)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    prev = sys.argv[1:] and sys.argv[1] == "preview"
    ts = ([float(x) for x in os.environ.get("TS", "0 2.8 4.2 5.2 6.5 7.0 7.6 8.0 9.0 11.0 13.5 15.6 17.6 19.9 21.0 22.4 24.8 26.7 28.0 30.5 33.8 35.8 38.6 40.6 42.0 43.5 45.6 48.0").split()]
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
