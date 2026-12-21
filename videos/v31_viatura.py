#!/usr/bin/env python3
"""v31 "A viatura avançou o sinal vermelho e bateu em você. Quem tá errado?" — ESTILO V2 + novidades de 20/12:
closes colados, corte a cada ~1,5 s e etiquetas amarelas de contexto no topo (marca/estilo_v2.md).
Cruzamento de 4 vias (mundo 'cruz4'): você vem pela avenida (-z) no verde; a viatura vem da rua da esquerda (+x) no vermelho.
O vídeo termina em "...quem tá errado?" e o começo fecha o loop (a viatura chegando).
Uso: python3 v31_viatura.py [preview]   (TS="1 2 3" escolhe os tempos da prévia)"""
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
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v31_viatura_sinal_vermelho.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v31_narracao.mp3")
PAL = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v31_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
DUR = PAL[-1][2] + 0.2
TMP = os.path.join(AQUI, "_tmp_v31"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "31_viatura.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")
VERDE_CLARO = (74, 222, 128)
VERM_CLARO = (248, 113, 113)


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


def _cl(x):
    return max(0.0, min(1.0, x))


M = {k: T(*v) if isinstance(v, tuple) else T(v) for k, v in {
    "bateu": "bateu", "quem": "Quem", "voce2": ("Você", 2), "verde": "verde", "viatura2": ("viatura", 2),
    "sem": ("sem", 1), "sirene": "sirene", "luz": "luz", "acertou": "acertou", "lateral": "lateral", "decide": "Decide",
    "quem2": ("Quem", 2), "sem3": ("Sem", 3), "comum": "comum", "culpa": "culpa", "paga": "paga", "conserto": "conserto",
    "orgao": "órgão", "agora": "Agora", "prioridade": "prioridade", "abrir": "abrir", "mas": "Mas", "mesmo": "Mesmo",
    "cruzar": "cruzar", "devagar": "devagar", "cuidado": "cuidado", "entrou": "entrou", "rasgando": "rasgando",
    "culpa2": ("culpa", 2), "acontecer": "acontecer", "foto": "foto", "placa": "placa", "boletim": "boletim",
    "entao": "Então", "quem3": ("Quem", 4)}.items()}

# ------------------------------------------------------------------ geometria (mundo cruz4 do cena.html)
ZC = -100.0
LD = 1.8                                 # sua faixa (avenida, indo pra -z)
ZV = ZC + 1.8                            # faixa da viatura na rua transversal (indo pra +x)
ZH = ZV                                  # seu z na hora da batida (porta do motorista na frente da viatura)
XV_HIT = LD - 0.95 - 2.15                # x do centro da viatura encostando na sua lateral
V = 8.0                                  # você, ~30 km/h
SEM_POS = [{"x": 4.3, "z": ZC + 6.0, "yaw": 0},                  # o seu (avenida)
           {"x": -6.2, "z": ZC + 5.4, "yaw": -math.pi / 2}]      # o da viatura (rua da esquerda)
DEPOIS_EU = {"x": LD + 0.9, "z": ZH - 0.4, "yaw": -0.28}         # onde os carros param depois da batida
DEPOIS_VI = {"x": XV_HIT - 0.5, "z": ZV, "yaw": -math.pi / 2 + 0.12}


def batida(r, t_hit, vv, on):
    """r = tempo local; t_hit = instante da batida. Você cruza no verde, a viatura vem da esquerda e acerta sua porta."""
    if r < t_hit:
        eu = {"x": LD, "z": ZH + V * (t_hit - r), "yaw": 0.0}
        vi = {"x": XV_HIT - vv * (t_hit - r), "z": ZV, "yaw": -math.pi / 2}
        fum = None
    else:
        k = ease(_cl((r - t_hit) / 0.7))
        eu = {"x": LD + 0.9 * k, "z": ZH - 0.4 * k, "yaw": -0.28 * k, "roll": 0.06 * math.sin(min(1, (r - t_hit) / 0.5) * math.pi)}
        vi = {"x": XV_HIT - 0.5 * k, "z": ZV, "yaw": -math.pi / 2 + 0.12 * k}
        fum = {"x": LD - 1.0, "z": ZH, "k": _cl((r - t_hit) / 1.3)}
    vi.update(on=on, fase=r, freio=r > t_hit - 0.35)
    return eu, vi, fum


def cena(t):
    for nome, a in (("loop", M["entao"]), ("certo", M["acontecer"] - 0.1), ("rasgando", M["entrou"] - 0.4),
                    ("devagar", M["mas"]), ("prioridade", M["agora"]), ("regra", M["sem3"]), ("decide", M["decide"]),
                    ("acontece", M["voce2"])):
        if t >= a:
            return nome
    return "gancho"


def estado_cena(t):
    """(você, viatura, fumaça, cor do seu sinal, cor do sinal dela)"""
    nome = cena(t)
    if nome == "gancho":
        eu, vi, fum = batida(t, M["bateu"], 6.0, False)
        return eu, vi, fum, "green", "red"
    if nome == "loop":                                   # volta pro quadro 0: tudo chegando de novo
        r = (t - DUR) * 0.35                             # câmera lenta; termina exatamente no quadro 0
        eu, vi, fum = batida(r, M["bateu"], 6.0, False)
        return eu, vi, None, "green", "red"
    if nome == "acontece":                               # replay: você no verde, ela no vermelho, batida no "acertou"
        eu, vi, fum = batida(t, M["acertou"] + 0.25, 7.0, False)
        return eu, vi, fum, "green", "red"
    if nome in ("decide", "certo"):
        vi = {**DEPOIS_VI, "on": False, "fase": t}
        if nome == "certo" and t >= M["placa"] - 0.2:
            vi["on"] = False
        return dict(DEPOIS_EU), vi, None, "green", "red"
    if nome == "regra":
        if t < M["culpa"] - 0.1:                         # viatura rodando normal, sem sirene: carro comum
            vi = {"x": -40 + 7.0 * (t - M["sem3"]), "z": ZV, "yaw": -math.pi / 2, "on": False, "fase": t}
            eu = {"x": LD, "z": ZC + 12.0, "yaw": 0.0}
            return eu, vi, None, "green", "red"
        return dict(DEPOIS_EU), {**DEPOIS_VI, "on": False, "fase": t}, None, "green", "red"
    if nome == "prioridade":                             # sirene e luz: você para e abre caminho, ela passa
        vx = -30 + 7.0 * (t - M["agora"])
        vi = {"x": vx, "z": ZV, "yaw": -math.pi / 2, "on": True, "fase": t}
        zpara = ZC + 9.0
        eu = {"x": LD, "z": max(zpara, ZC + 22 - V * (t - M["agora"])), "yaw": 0.0}
        return eu, vi, None, "green", "red"
    if nome == "devagar":                                # com sirene, mas cruzando devagar e olhando
        u = t - M["mas"]
        vx = -26 + 9.0 * min(u, 1.6) + 2.2 * max(0.0, u - 1.6)
        vi = {"x": vx, "z": ZV, "yaw": -math.pi / 2, "on": True, "fase": t, "freio": 1.6 < u < 3.5}
        eu = {"x": LD, "z": ZC + 9.0, "yaw": 0.0}
        return eu, vi, None, "green", "red"
    if nome == "rasgando":                               # com sirene, mas entrando rasgando: batida de novo
        eu, vi, fum = batida(t, M["rasgando"] + 0.35, 13.0, True)
        return eu, vi, fum, "green", "red"
    raise ValueError(nome)


# ------------------------------------------------------------------ câmeras (corte a cada ~1,5 s, closes colados)
CORTES_CAM = sorted([
    (0, "heroi"), (0.95, "rosto"), (M["bateu"] - 0.1, "impacto"), (M["quem"] - 0.05, "drone"),
    (M["voce2"], "semaforo"), (M["viatura2"] - 0.05, "viat_vem"), (M["sirene"] - 0.1, "barra"), (M["luz"] + 0.5, "esq34"),
    (M["acertou"] - 0.1, "impacto"), (M["lateral"] + 0.3, "porta"),
    (M["decide"], "drone"),
    (M["sem3"], "viat_lado"), (M["comum"] + 0.1, "barra"), (M["culpa"] - 0.1, "drone"), (M["conserto"] - 0.2, "porta"),
    (M["orgao"], "viat_frente"),
    (M["agora"], "barra"), (M["prioridade"] - 0.2, "tras"), (M["abrir"] - 0.4, "rosto_parado"),
    (M["mas"], "drone_cruz"), (M["cruzar"] - 0.1, "viat_lado"), (M["cuidado"] - 0.3, "tras"),
    (M["entrou"] - 0.4, "viat_vem"), (M["rasgando"] + 0.2, "impacto"), (M["culpa2"], "drone"),
    (M["acontecer"] - 0.1, "rosto_foto"), (M["placa"] - 0.2, "placa"), (M["boletim"] - 0.1, "drone"),
    (M["entao"], "heroi"), (M["quem3"] - 0.6, "rosto")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["voce2"], M["decide"], M["sem3"], M["agora"], M["mas"], M["entrou"] - 0.4, M["acontecer"] - 0.1, M["entao"]]


def camera_nome(t):
    return [n for c, n in CORTES_CAM if c <= t][-1]


def camera(t, eu, vi):
    c0 = [c for c, _ in CORTES_CAM if c <= t][-1]
    nome = camera_nome(t); u = t - c0
    cx, cz, vx = eu["x"], eu["z"], vi["x"]
    if nome == "heroi":                    # alto, atrás de você: você embaixo, a viatura vindo da esquerda, os dois sinais
        return {"x": cx - 0.8, "y": 9.0, "z": cz + 16, "lx": cx - 6.8, "ly": 0, "lz": cz - 16, "fov": 55}
    if nome == "esq34":                    # esquina da frente à esquerda: você vindo, a viatura vindo da esquerda
        return {"x": -8.5 + 0.3 * u, "y": 4.2, "z": ZC - 8.5, "lx": 0.2, "ly": 0.9, "lz": ZC + 3.5, "fov": 50}
    if nome == "rosto":                    # close no seu rosto, de frente (a viatura chega pela esquerda do quadro)
        k = ease(_cl(u / 1.0))
        return {"x": cx + 0.55, "y": 2.3, "z": cz - 3.1 + 0.4 * k, "lx": cx - 0.75, "ly": 1.95, "lz": cz + 0.2, "fov": 50}
    if nome == "rosto_parado":
        return {"x": cx + 0.4, "y": 2.3, "z": cz - 3.0, "lx": cx - 0.5, "ly": 1.95, "lz": cz + 0.2, "fov": 46}
    if nome == "rosto_foto":               # você com o celular na mão, fotografando
        return {"x": cx + 0.9, "y": 2.4, "z": cz - 2.6, "lx": cx - 0.4, "ly": 1.8, "lz": cz + 0.2, "fov": 48}
    if nome == "impacto":                  # rente ao chão, atrás e à esquerda: o bico da viatura na sua porta
        return {"x": LD - 5.2, "y": 0.75, "z": ZH + 4.6, "lx": LD - 1.2, "ly": 0.85, "lz": ZH - 0.3, "fov": 52}
    if nome == "porta":                    # close na porta amassada
        return {"x": cx - 4.5, "y": 1.8, "z": cz - 3.0, "lx": cx - 0.9, "ly": 0.85, "lz": cz + 0.1, "fov": 50}
    if nome == "drone":
        return {"x": -1.0, "y": 24 - 1.5 * min(u, 3), "z": ZC + 15, "lx": 0.3, "ly": 0, "lz": ZC + 0.5, "fov": 46}
    if nome == "drone_cruz":
        return {"x": -12, "y": 17, "z": ZC + 13, "lx": -10, "ly": 0, "lz": ZC, "fov": 52}
    if nome == "semaforo":                 # o seu sinal verde, de baixo, com você chegando
        return {"x": 6.4, "y": 1.6, "z": ZC + 13.5, "lx": 3.6, "ly": 3.4, "lz": ZC + 5.0, "fov": 50}
    if nome == "viat_vem":                 # atrás da viatura, na rua dela: o sinal dela vermelho lá na frente
        return {"x": vx - 8, "y": 3.2, "z": ZV - 1.0, "lx": vx + 10, "ly": 1.0, "lz": ZV + 1.0, "fov": 50}
    if nome == "barra":                    # close no teto da viatura (giroflex)
        return {"x": vx + 1.8, "y": 2.55, "z": ZV + 3.2, "lx": vx, "ly": 1.75, "lz": ZV, "fov": 44}
    if nome == "viat_lado":
        return {"x": vx + 1.0, "y": 1.6, "z": ZV + 6.0, "lx": vx + 0.5, "ly": 1.0, "lz": ZV, "fov": 50}
    if nome == "viat_frente":
        return {"x": vx + 4.2, "y": 1.7, "z": ZV - 1.6, "lx": vx, "ly": 1.0, "lz": ZV, "fov": 48}
    if nome == "tras":                     # atrás de você: a viatura cruzando na sua frente
        return {"x": cx - 1.3, "y": 3.0, "z": cz + 8.5, "lx": cx - 1.0, "ly": 1.0, "lz": cz - 9, "fov": 50}
    if nome == "placa":                    # a traseira da viatura: a placa
        return {"x": vx - 3.0, "y": 0.95, "z": ZV + 1.0, "lx": vx - 2.1, "ly": 0.62, "lz": ZV, "fov": 42}
    raise ValueError(nome)


def cara(t):
    nome = cena(t)
    if nome in ("gancho", "loop"):
        return "susto"
    if nome == "acontece":
        return "susto" if t >= M["acertou"] - 0.3 else "normal"
    if nome == "regra" and t >= M["culpa"] - 0.1:
        return "feliz"
    if nome == "prioridade":
        return "nervoso"
    if nome == "rasgando":
        return "susto" if t >= M["rasgando"] else "nervoso"
    if nome == "decide":
        return "bravo"
    return "normal"


def trajeto(t):
    if cena(t) == "devagar" and t < M["entrou"] - 0.4:
        pts = [[x, ZV] for x in (-26, -16, -9, -4, 0, 6, 14)]
        return {"pts": pts, "prog": _cl((t - M["mesmo"]) / 1.4), "cor": "#22c55e", "r": 0.22}
    return None


def estado(t):
    nome = cena(t)
    eu, vi, fum, cor_eu, cor_vi = estado_cena(t)
    car = {**eu, "conv": True, "cara": cara(t), "cel": nome == "certo" and t < M["boletim"]}
    sem = [{**SEM_POS[0], "cor": cor_eu}, {**SEM_POS[1], "cor": cor_vi}]
    st = {"mundo": "cruz4", "look": "v2", "contorno": True, "truck": None, "rig": None, "onc": None, "arrow": None,
          "zona": None, "xis": None, "pick": None, "tri": None, "placa": None, "fimFaixa": None, "moto": None, "fum": fum,
          "tubo": trajeto(t), "car": car, "peds": [], "freada": None, "cars": [], "cam": camera(t, eu, vi), "pedras": [],
          "semaforos": sem, "viat": vi, "amb": None}
    st["proj"] = [[eu["x"] - 0.4, 2.15, eu["z"] + 0.12],          # 0 sua cabeça
                  [vi["x"], 1.9, vi["z"]],                        # 1 viatura (teto)
                  [eu["x"], 1.4, eu["z"]],                        # 2 você
                  [SEM_POS[0]["x"], 4.05, SEM_POS[0]["z"]],       # 3 seu semáforo
                  [SEM_POS[1]["x"], 4.05, SEM_POS[1]["z"]],       # 4 semáforo dela
                  [eu["x"] - 0.95, 0.85, eu["z"] + 0.1],          # 5 sua porta
                  [vi["x"] - 2.15 * 0 - 2.17, 0.6, vi["z"]]]      # 6 placa da viatura (traseira, -x)
    return st


# ------------------------------------------------------------------ sobreposições
def _c(txt, fundo, cor=BRANCO, tam=56, **kw):
    return cartao([txt], fundo=fundo, cor_txt=cor, tam=tam, **kw)


CARDS = {
    "comum": _c("SEM SIRENE + SEM LUZ = CARRO COMUM", BRANCO, PRETO, 40),
    "paga": _c("QUEM PAGA: O ÓRGÃO DONO DA VIATURA", BRANCO, PRETO, 40),
    "prior": _c("COM SIRENE E LUZ: PRIORIDADE", BRANCO, PRETO, 44),
    "abre": _c("VOCÊ ABRE CAMINHO", VERDE, tam=56),
    "devagar": _c("MESMO ASSIM: DEVAGAR E COM CUIDADO", BRANCO, PRETO, 40),
    "certo": _c("SE ACONTECER:", VERDE, tam=60),
    "foto": _c("FOTO DE TUDO", BRANCO, PRETO, 56),
    "placa": _c("PLACA DA VIATURA", BRANCO, PRETO, 56),
    "bo": _c("BOLETIM DE OCORRÊNCIA", BRANCO, PRETO, 50),
}
CORES = {"viatura": AMARELO_VIVO, "vermelho": VERMELHO, "bateu": VERMELHO, "errado": AMARELO_VIVO, "verde": VERDE,
         "sirene": AMARELO_VIVO, "luz": AMARELO_VIVO, "acertou": VERMELHO, "comum": AMARELO_VIVO, "culpa": VERMELHO,
         "dela": VERMELHO, "conserto": AMARELO_VIVO, "prioridade": VERDE, "abrir": VERDE, "caminho": VERDE,
         "devagar": VERDE, "cuidado": VERDE, "rasgando": VERMELHO, "foto": VERDE, "placa": VERDE, "boletim": VERDE}

ETIQ = [  # (início, fim, texto) — fatos curtos no topo, só visual
    (M["voce2"], M["viatura2"], "SINAL VERDE PRA VOCÊ"),
    (M["viatura2"], M["sirene"] - 0.1, "VIATURA NO VERMELHO"),
    (M["sirene"] - 0.1, M["decide"], "SEM SIRENE · SEM LUZ"),
    (M["entrou"] - 0.4, M["culpa2"], "COM SIRENE · A 50 KM/H"),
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


def tremor(img, t):
    for th in (M["bateu"], M["acertou"] + 0.25, M["rasgando"] + 0.35):
        u = t - th
        if 0 <= u < 0.35:
            a = 22 * (1 - u / 0.35)
            dx, dy = int(a * math.sin(u * 90)), int(a * 0.6 * math.cos(u * 70))
            return img.transform(img.size, Image.AFFINE, (1, 0, dx, 0, 1, dy), resample=Image.BILINEAR)
    return img


def sobrepor(img, t, proj):
    img = tremor(punch(img, t), t)
    nome, cn = cena(t), camera_nome(t)

    def tit(linhas, t0, tam=140, fixo=False):
        titulo(img, linhas, 130, 9 if fixo else t - t0, tam=tam)

    def card(k, t0, y=120):
        colar_animado(img, CARDS[k], W / 2, y, t - t0)

    def ok(*i):
        return all(proj[j][2] for j in i)

    if nome in ("gancho", "decide") or (nome == "loop" and t >= M["quem3"] - 0.05):
        tit([[("QUEM TÁ", BRANCO)], [("ERRADO?", VERMELHO)]], 0, fixo=True)
    if nome == "gancho":
        if t >= M["bateu"]:
            g2.onomatopeia(img, "CRÁS!", W * 0.36, 760, t - M["bateu"], tam=150, rot=-9)
        elif ok(1) and cn == "heroi":
            g2.aponta(img, "NO VERMELHO", proj[1][:2], (W * 0.3, proj[1][1] - 360), t + 0.6, cor=VERM_CLARO, tam=70)
    elif nome == "acontece":
        if cn == "semaforo" and ok(3):
            g2.aponta(img, "VERDE", proj[3][:2], (W * 0.32, proj[3][1] + 360), t - M["voce2"], cor=VERDE_CLARO, tam=80)
        if cn == "viat_vem" and ok(4):
            g2.aponta(img, "VERMELHO", proj[4][:2], (W * 0.62, proj[4][1] - 330), t - M["viatura2"], cor=VERM_CLARO, tam=80)
        if cn == "barra":
            g2.carimbo(img, ["DESLIGADO"], W / 2, 900, t - M["sirene"] - 0.1, cor=(60, 60, 60), tam=96)
        if t >= M["acertou"] + 0.25:
            g2.onomatopeia(img, "CRÁS!", W * 0.4, 760, t - M["acertou"] - 0.25, tam=150, rot=8)
        if cn == "porta" and ok(0):
            g2.balao(img, "EITA!", proj[0][:2], t - M["lateral"] - 0.4, tam=64, lado=1, dy=-240)
    elif nome == "decide":
        if ok(2):
            rotulo(img, "VOCÊ", proj[2][0], proj[2][1] - 120, VERDE, t - M["decide"] - 0.3, tam=78)
        if ok(1):
            rotulo(img, "VIATURA", proj[1][0], proj[1][1] - 120, AMARELO_VIVO, t - M["decide"] - 0.6, tam=72)
    elif nome == "regra":
        if t < M["culpa"] - 0.1:
            card("comum", M["sem3"])
        else:
            g2.carimbo(img, ["CULPA DA", "VIATURA"], W / 2, 620, t - M["culpa"] + 0.1, tam=100)
            if t >= M["orgao"]:
                card("paga", M["orgao"], 1180)
    elif nome == "prioridade":
        card("prior", M["agora"] + 0.3)
        if t >= M["abrir"] - 0.4:
            card("abre", M["abrir"] - 0.4, 250)
    elif nome == "devagar":
        card("devagar", M["mesmo"])
        if ok(1) and t >= M["devagar"]:
            g2.aponta(img, "DEVAGAR", proj[1][:2], (W * 0.62, proj[1][1] - 340), t - M["devagar"], cor=VERDE_CLARO, tam=80)
    elif nome == "rasgando":
        if t >= M["rasgando"] + 0.35:
            g2.onomatopeia(img, "CRÁS!", W * 0.38, 760, t - M["rasgando"] - 0.35, tam=150, rot=-7)
        if t >= M["culpa2"]:
            g2.carimbo(img, ["A CULPA PODE", "SER DELA"], W / 2, 620, t - M["culpa2"], tam=92)
    elif nome == "certo":
        card("certo", M["acontecer"] - 0.1)
        card("foto", M["foto"] - 0.1, 250)
        if t >= M["placa"] - 0.2:
            card("placa", M["placa"] - 0.2, 375)
        if t >= M["boletim"] - 0.1:
            card("bo", M["boletim"] - 0.1, 500)
        if cn == "placa" and ok(6):
            g2.aponta(img, "ANOTA A PLACA", proj[6][:2], (W * 0.5, proj[6][1] - 380), t - M["placa"] + 0.1, cor=AMARELO_VIVO, tam=70)
    elif nome == "loop" and t < M["quem3"] - 0.05:
        if ok(1):
            g2.aponta(img, "NO VERMELHO", proj[1][:2], (W * 0.3, proj[1][1] - 360), t - M["viatura2"] * 0 - M["entao"] - 0.3, cor=VERM_CLARO, tam=70)
    for t0, t1, txt in ETIQ:
        if t0 <= t < t1:
            g2.etiqueta(img, txt, W / 2, 470 if nome in ("gancho", "decide") else 130, t - t0)
    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…"), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
    return img


# ------------------------------------------------------------------ som (regra 19/12: ambiente só na abertura e nos acontecimentos; ≤ 6 pops)
def trilha_sfx(caminho):
    import sfx
    import numpy as np

    def janela(x, fade=0.4):
        n = int(sfx.SR * fade); e = np.ones(len(x)); r = np.linspace(0, 1, n)
        e[:n] = r; e[-n:] = r[::-1]; return x * e

    tr = sfx.Trilha(DUR)
    tr.add(0, janela(sfx.estrada(2.6)), 0.04)
    for th in (M["bateu"], M["acertou"] + 0.25, M["rasgando"] + 0.35):
        tr.add(th - 0.55, sfx.freada(0.6), 0.3)
        tr.add(th, sfx.batida(), 0.55)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.32)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.1, sfx.whoosh(0.22), 0.12)
    if hasattr(sfx, "sirene"):
        tr.add(M["agora"] + 0.2, janela(sfx.sirene(3.6)), 0.12)
        tr.add(M["entrou"] - 0.6, janela(sfx.sirene(1.8)), 0.12)
    tr.add(M["culpa"] - 0.1, sfx.errado(), 0.35)
    tr.add(M["culpa2"], sfx.errado(), 0.35)
    tr.add(M["abrir"] - 0.4, sfx.certo(), 0.3)
    for i, p in enumerate([M["sem3"], M["orgao"], M["agora"] + 0.3, M["foto"] - 0.1, M["placa"] - 0.2, M["boletim"] - 0.1]):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.3)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    prev = sys.argv[1:] and sys.argv[1] == "preview"
    ts = ([float(x) for x in os.environ.get("TS", "0 0.6 1.2 1.95 2.5 3.4 4.3 5.6 6.5 7.6 8.6 9.6 10.5 12 13.2 15 16 17.3 18.5 19.8 21.5 23.2 24 25 26.5 27.8 29.6 30.3 31 32.8 34.7 35.8 37.3 38.5 39.5").split()]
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
