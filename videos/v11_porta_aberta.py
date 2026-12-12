#!/usr/bin/env python3
"""Vídeo "Você abriu a porta do carro e a moto bateu nela: quem paga?".
Avenida urbana (mundo 'av'); você (conversível vermelho) estaciona na faixa da direita (x=4.8), abre a porta do
motorista sem olhar e a moto que vinha colada nos carros estacionados (x=3.25) acerta a porta.
Narração: audios/v11_narracao.mp3 (o vídeo corta em "...a pergunta volta:", o começo fecha o loop).
Uso: python3 v11_porta_aberta.py [preview]   (TS="1 2 3" escolhe os tempos; SO_AUDIO=1 só mixa o áudio)"""
import os, sys, json, math, subprocess, re
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor"))
import motor
from motor import (ease, lerp, cartao, colar_animado, palavra_grande, rotulo, titulo, palavra_em, alinhar_roteiro,
                   AMARELO, PRETO, BRANCO, VERDE, VERMELHO, AZUL_VIVO, AMARELO_VIVO, F_XBOLD, W, H, FPS)
from PIL import Image, ImageOps

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v11_porta_aberta.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v11_narracao.mp3")
PAL_TODO = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v11_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
_ifim = [i for i, p in enumerate(PAL_TODO) if _n(p[0]) == "volta"][0]       # "...só sobra a pergunta:" -> o loop corta aqui
PAL = PAL_TODO[:_ifim + 1]
DUR = PAL[-1][2] + 0.12
TMP = os.path.join(AQUI, "_tmp_v11"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "11_porta_aberta.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


M = {
    "porta": T("porta"), "bateu": T("bateu"), "quem": T("Quem"), "voce2": T("Você", 2), "moto2": T("moto", 2),
    "rua": T("Rua"), "estacionado": T("estacionado"), "para": T("para"), "abre": T("abre"), "retrovisor": T("retrovisor"),
    "uma": T("Uma"), "colada": T("colada"), "acerta": T("acerta"), "cheio": T("cheio"), "decide": T("Decide"),
    "quem2": T("Quem", 2), "voce5": T("Você", 5), "moto4": T("moto", 4), "maioria": T("maioria"), "codigo": T("código"),
    "antes": T("Antes"), "motorista": T("motorista"), "perigo": T("perigo"), "abriu3": T("Abriu", 3),
    "responsabilidade": T("responsabilidade"), "mas": T("Mas"), "voando": T("voando"), "colada2": T("colada", 2),
    "se": T("Se"), "rapido": T("rápido"), "culpa": T("culpa"), "entao": T("Então"), "retrovisor2": T("retrovisor", 2),
    "holandeses": T("holandeses"), "abre2": T("Abre", 2), "mao": T("mão"), "seu": T("Seu"), "gira": T("gira"),
    "olha": T("olha", 2), "porque": T("Porque"),
}
M["E"] = next(PAL[i][1] for i in range(len(PAL) - 1) if _n(PAL[i][0]) == "e" and _n(PAL[i + 1][0]) == "tem")

# ------------------------------------------------------------------ geometria e física (r = tempo local do acidente)
XC, ZCAR = 4.8, 0.0                                 # você estacionado
XM = 3.25                                           # moto passando colada nos estacionados
VM = 9.0                                            # ~32 km/h
R_HIT = 0.9                                         # porta começa a abrir em r=0, moto bate em r=R_HIT
ZM_HIT = 0.7                                        # centro da moto no contato
PORTA_AB = 1.15
PARK = [-6.6, 6.7, -13.2, 13.4, -19.8, 21.5, 28.0, -26.4, -33.0]   # outros estacionados (x=4.8); buraco em z=0
H0 = M["bateu"] - R_HIT                             # gancho: r = t - H0
LD = 1.8


def porta(r, fresta=0.0):
    if r < 0:
        return fresta
    if r < R_HIT:
        return lerp(fresta, PORTA_AB, ease(min(1.0, r / 0.55)))
    return PORTA_AB + 0.45 * ease(min(1.0, (r - R_HIT) / 0.15))      # pancada empurra a porta


def moto(r):
    if r < R_HIT:
        return {"x": XM, "z": ZM_HIT + VM * (R_HIT - r), "yaw": 0, "roll": 0}
    u = r - R_HIT
    k = 1 - math.exp(-3.0 * u)
    return {"x": XM - 0.8 * k, "z": ZM_HIT - 2.2 * k, "yaw": 0.45 * k, "roll": 1.35 * ease(min(1.0, u / 0.45))}


def acidente(r, fresta=0.0):
    car = {"x": XC, "z": ZCAR, "conv": True, "porta": porta(r, fresta)}
    fum = None                                       # sem fumaça: o flash marca a pancada
    return car, moto(r), fum


def mapa(t, pts):
    for (t0, r0), (t1, r1) in zip(pts, pts[1:]):
        if t <= t1:
            return r0 + (r1 - r0) * (t - t0) / (t1 - t0)
    return pts[-1][1]


def trafego(t):
    """estacionados + contramão andando"""
    cs = [{"x": 4.8, "z": z, "yaw": 0} for z in PARK]
    for i, b in enumerate((0, 37, 81, 120, 168, 205, 251)):
        x = -8.4 if i % 2 else -12.0
        cs.append({"x": x, "z": (b + 12.5 * t) % 330 - 200, "yaw": math.pi})
    return cs


R_FIM = R_HIT + 1.6                                 # cena congelada depois da batida
T_HIT2 = M["acerta"]                                # replay: batida em "acerta"
REPLAY3 = [(M["abriu3"], -1.0), (M["responsabilidade"], R_HIT), (M["mas"], R_FIM)]


def estado(t):
    car, mt, fum = None, None, None
    if t < M["rua"]:                                              # gancho
        car, mt, fum = acidente(min(t - H0, R_FIM))
    elif t < M["abre"]:                                           # chega e estaciona
        u = t - M["rua"]
        k = ease(min(1.0, u / 2.7))
        kx = ease(max(0.0, min(1.0, (u - 1.0) / 1.6)))
        car = {"x": lerp(LD, XC, kx), "z": ZCAR + 30 * (1 - k), "conv": True, "yaw": -0.22 * math.sin(math.pi * kx),
               "freio": 1.4 < u < 3.2}
    elif t < M["decide"]:                                         # abre sem olhar; a moto vem; batida em "acerta"
        fresta = 0.22 * ease(min(1.0, (t - M["abre"]) / 0.5))
        car, mt, fum = acidente(min(t - (T_HIT2 - R_HIT), R_FIM), fresta)
    elif t < M["antes"]:                                          # congelado
        car, mt, fum = acidente(R_FIM)
    elif t < M["abriu3"]:                                         # o certo: olha, a moto passa, aí abre
        u = t - M["antes"]
        mz = 26 - VM * u
        car = {"x": XC, "z": ZCAR, "conv": True, "gira": 0.25 if mz > -3 else 0.0,
               "porta": 0.9 * ease(max(0.0, min(1.0, (mz + 6) / -4.0)))}
        mt = {"x": XM, "z": mz, "yaw": 0, "roll": 0}
    elif t < M["mas"]:                                            # replay rápido da batida
        car, mt, fum = acidente(mapa(t, REPLAY3))
    elif t < M["se"]:                                             # moto voando colada nos estacionados
        u = t - M["mas"]
        car = {"x": XC, "z": ZCAR, "conv": True}
        mt = {"x": XM, "z": 34 - 21.0 * u, "yaw": 0, "roll": 0}
    elif t < M["entao"]:                                          # congelado: culpa dividida
        car, mt, fum = acidente(R_FIM)
    elif t < M["E"]:                                              # retrovisor: espera a moto passar
        u = t - M["entao"]
        mz = 16 - VM * u
        car = {"x": XC, "z": ZCAR, "conv": True, "porta": 0.8 * ease(max(0.0, min(1.0, (mz + 5) / -3.5)))}
        mt = {"x": XM, "z": mz, "yaw": 0, "roll": 0}
    elif t < M["porque"]:                                         # truque holandês
        al = ease(max(0.0, min(1.0, (t - M["abre2"]) / 0.8)))
        gi = 0.35 * al + 0.75 * ease(max(0.0, min(1.0, (t - M["seu"] - 0.1) / 0.9)))
        mz = 30 - VM * (t - M["seu"])                             # a moto que ele vê olhando pra trás
        car = {"x": XC, "z": ZCAR, "conv": True, "alcance": al, "gira": gi,
               "porta": 0.12 * al + 0.7 * ease(max(0.0, min(1.0, (mz + 5) / -3.0)))}
        mt = {"x": XM, "z": mz, "yaw": 0, "roll": 0} if t >= M["seu"] else None
    else:                                                         # volta pro gancho
        car, mt, fum = acidente(t - DUR - H0)
    cam = {"fov": 42, **camera(t, car, mt)}
    st = {"mundo": "av", "truck": None, "rig": None, "onc": None, "arrow": None, "zona": None, "xis": None, "pick": None,
          "tri": None, "trucks": {}, "placa": None, "fimFaixa": None, "moto": mt, "fum": fum, "tubo": None,
          "car": car, "peds": [], "freada": None, "cars": trafego(t), "cam": cam}
    pc = [car["x"], 2.4, car["z"]]
    pm = [mt["x"], 2.3, mt["z"]] if mt else [0, -50, 9e3]
    a = car.get("porta", 0)
    pporta = [car["x"] - 0.95 - 0.6 * math.sin(a), 1.5, car["z"] - 0.42 + 0.6 * math.cos(a)]
    st["proj"] = [pc, pm, pporta]
    return st


CORTES_CAM = sorted([
    (0, "tras_alto"), (M["porta"], "frente_baixa"), (M["quem"], "orbita"), (M["voce2"], "lado_porta"), (M["moto2"], "moto_caida"),
    (M["rua"], "drone"), (M["estacionado"], "rua_estac"), (M["para"], "calcada"), (M["abre"], "topo_mot"),
    (M["retrovisor"], "retro"), (M["uma"], "moto_tras"), (T_HIT2 - 0.75, "frente_baixa"), (M["cheio"], "lado_porta"),
    (M["decide"], "orbita"), (M["moto4"], "moto_caida"), (M["maioria"], "frente_baixa"), (M["codigo"], "lado_porta"),
    (M["antes"], "retro"), (M["motorista"], "calcada"), (M["perigo"], "tras_alto"),
    (M["abriu3"], "frente_baixa"), (M["responsabilidade"] + 0.05, "orbita"),
    (M["mas"], "moto_tras"), (M["voando"], "moto_lado"), (M["se"], "lado_porta"), (M["culpa"], "drone"),
    (M["entao"], "retro"), (M["retrovisor2"] + 0.4, "calcada"), (M["E"], "drone2"), (M["holandeses"], "topo_mot"),
    (M["abre2"], "topo_mot2"), (M["mao"], "mao"), (M["seu"], "lado_mot"), (M["olha"], "pov_tras"),
    (M["porque"], "tras_alto")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["rua"], M["decide"], M["antes"], M["mas"], M["entao"], M["E"]]


def camera(t, car, mt):
    c0, nome = [(c, n) for c, n in CORTES_CAM if c <= t][-1]
    lt = t - c0
    cx, cz = car["x"], car["z"]
    mx, mz = (mt["x"], mt["z"]) if mt else (XM, 20.0)
    if nome == "tras_alto":                         # atrás e acima: você estacionado e a moto chegando
        return {"x": 1.0, "y": 7.5, "z": cz + 26 - 0.3 * lt, "lx": 3.8, "ly": 0.6, "lz": cz - 2}
    if nome == "frente_baixa":                      # na frente, baixo, vendo a porta abrir e a moto vindo
        return {"x": 1.9, "y": 1.35, "z": cz - 6.5 + 0.2 * lt, "lx": 3.7, "ly": 1.0, "lz": cz + 2.0}
    if nome == "orbita":
        a = -1.25 + 0.14 * lt
        return {"x": 3.4 + 11.5 * math.sin(a), "y": 6.5, "z": 0.3 + 11.5 * math.cos(a), "lx": 3.4, "ly": 0.8, "lz": 0.0}
    if nome == "lado_porta":                        # do meio da rua, vendo a porta aberta
        return {"x": -2.0, "y": 2.6, "z": cz + 3.5 - 0.3 * lt, "lx": 3.6, "ly": 1.0, "lz": cz - 0.2}
    if nome == "moto_caida":
        return {"x": mx - 2.2, "y": 6.8, "z": mz - 4.2, "lx": mx + 0.7, "ly": 0, "lz": mz + 0.6}
    if nome == "drone":
        return {"x": -9.0, "y": 22 - 0.8 * lt, "z": cz + 18, "lx": 3.0, "ly": 0, "lz": cz - 3}
    if nome == "rua_estac":                         # da rua, vendo você entrar na vaga
        return {"x": -0.5, "y": 3.2, "z": -10 + 0.2 * lt, "lx": 3.8, "ly": 0.8, "lz": 6.0}
    if nome == "calcada":                           # da calçada, na altura do carro
        return {"x": 8.8, "y": 2.6, "z": cz - 5.5 + 0.2 * lt, "lx": 3.6, "ly": 1.0, "lz": cz + 3.0}
    if nome == "topo_mot":                          # em cima do motorista, vendo a mão na porta
        return {"x": cx + 1.0, "y": 4.6, "z": cz + 2.8, "lx": cx - 0.7, "ly": 1.1, "lz": cz - 0.2, "fov": 50}
    if nome == "topo_mot2":
        return {"x": cx - 1.8, "y": 3.6, "z": cz - 1.2, "lx": cx - 0.3, "ly": 1.3, "lz": cz + 0.2, "fov": 50}
    if nome == "mao":                               # close: mão direita cruzando até a porta
        return {"x": cx - 1.9, "y": 2.3, "z": cz + 0.6, "lx": cx - 0.5, "ly": 1.4, "lz": cz + 0.0, "fov": 46}
    if nome == "lado_mot":                          # de fora, vendo o corpo girar
        return {"x": cx - 3.6, "y": 2.2, "z": cz - 1.6, "lx": cx - 0.4, "ly": 1.6, "lz": cz + 0.2, "fov": 46}
    if nome == "pov_tras":                          # por cima do ombro, olhando pra trás: a moto vindo
        return {"x": cx - 0.15, "y": 2.35, "z": cz - 0.2, "lx": cx - 1.6, "ly": 1.2, "lz": cz + 12, "fov": 50}
    if nome == "retro":                             # retrovisor esquerdo (imagem espelhada)
        return {"x": cx - 1.05, "y": 1.35, "z": cz - 0.9, "lx": cx - 1.6, "ly": 1.2, "lz": cz + 20}
    if nome == "moto_tras":                         # atrás da moto, acompanhando
        return {"x": mx - 1.6, "y": 2.4, "z": mz + 6.0, "lx": mx + 0.5, "ly": 1.0, "lz": mz - 6}
    if nome == "moto_lado":                         # moto passando voando
        return {"x": -0.8, "y": 1.6, "z": cz - 8 + 0.3 * lt, "lx": 3.6, "ly": 1.0, "lz": cz + 3}
    if nome == "drone2":
        return {"x": cx - 4.0, "y": 9.0 - 0.3 * lt, "z": cz + 6.0, "lx": cx - 0.4, "ly": 1.0, "lz": cz}
    raise ValueError(nome)


# ------------------------------------------------------------------ sobreposições
CARDS = {
    "maioria": cartao(["NA MAIORIA DOS CASOS:", "QUEM ABRIU A PORTA"], fundo=VERMELHO, cor_txt=BRANCO, tam=56),
    "art49": cartao(["ANTES DE ABRIR A PORTA:", "SEM PERIGO PRA NINGUÉM"], fundo=BRANCO, cor_txt=PRETO, tam=52),
    "art49b": cartao(["CTB, ART. 49"], fundo=PRETO, cor_txt=BRANCO, tam=44, pad=22, fonte=F_XBOLD),
    "resp": cartao(["ABRIU SEM OLHAR?", "A CULPA É SUA"], fundo=VERMELHO, cor_txt=BRANCO, tam=60),
    "moto": cartao(["MOTO VOANDO COLADA?", "ERRA TAMBÉM"], tam=58),
    "div": cartao(["RÁPIDO DEMAIS?", "CULPA DIVIDIDA"], tam=60),
    "retro": cartao(["OLHA O RETROVISOR ANTES"], fundo=VERDE, cor_txt=BRANCO, tam=56),
    "holanda": cartao(["O TRUQUE HOLANDÊS"], fundo=AZUL_VIVO, cor_txt=BRANCO, tam=62),
    "mao": cartao(["ABRE COM A MÃO DE DENTRO"], fundo=VERDE, cor_txt=BRANCO, tam=54),
    "gira": cartao(["O CORPO GIRA:", "VOCÊ OLHA PRA TRÁS"], fundo=VERDE, cor_txt=BRANCO, tam=56),
}
CORES = {"você": VERMELHO, "moto": AMARELO_VIVO, "porta": VERMELHO, "retrovisor": VERDE, "sua": VERMELHO, "dividida": AMARELO_VIVO,
         "voando": AMARELO_VIVO, "holandeses": AZUL_VIVO, "dentro": VERDE, "gira": VERDE, "trás": VERDE, "perigo": VERMELHO,
         "responsabilidade": VERMELHO, "cheio": VERMELHO, "bateu": VERMELHO}


def punch(img, t):
    c = max([c for c in CORTES if c <= t], default=-9)
    k = (t - c) / 0.3
    if k >= 1:
        return img, 1.0
    z = 1 + 0.07 * (1 - ease(k))
    w, h = img.size
    cw, ch = int(w / z), int(h / z)
    x0, y0 = (w - cw) // 2, (h - ch) // 2
    return img.crop((x0, y0, x0 + cw, y0 + ch)).resize((w, h), Image.BILINEAR), z


_rotulo = rotulo


def sobrepor(img, t, proj):
    nome = [(c, n) for c, n in CORTES_CAM if c <= t][-1][1]
    if nome == "retro":
        img = ImageOps.mirror(img)
        proj = [[W - p[0], p[1], p[2]] for p in proj]

    def rot(txt, p, cor, dt, tam=80, dy=-50):
        x, y = p[0], p[1] + dy
        if 380 < y < 1300 and 60 < x < W - 60:
            _rotulo(img, txt, x, y, cor, dt, tam=tam)

    img, z = punch(img, t)
    P = [(W / 2 + (p[0] - W / 2) * z, H / 2 + (p[1] - H / 2) * z) if p[2] else (-999, -999) for p in proj]
    pc, pm, pp = P
    hits = (H0 + R_HIT, T_HIT2, M["responsabilidade"])
    for t0, dur, alfa in ((hits[0], 0.35, 0.8), (hits[1], 0.35, 0.8), (hits[2], 0.3, 0.6), (M["mas"], 0.18, 0.4)):
        if t0 <= t < t0 + dur:
            img = Image.blend(img, Image.new("RGB", img.size, (255, 255, 255)), alfa * (1 - (t - t0) / dur))
    if nome == "retro":
        titulo(img, [[("RETROVISOR", BRANCO)]], 440, t - [c for c, n in CORTES_CAM if c <= t][-1], tam=70)

    def quem(t0, tv, tm):
        l2 = []
        if t >= tv: l2.append(("VOCÊ", VERMELHO))
        if t >= tm: l2.append(("OU A MOTO?", AMARELO_VIVO))
        titulo(img, [[("QUEM PAGA?", BRANCO)], l2 or [(" ", BRANCO)]], 130, t - t0, tam=124)

    if t < M["rua"]:
        if t >= M["quem"]:
            quem(M["quem"], M["voce2"], M["moto2"])
        if t < hits[0]:
            if t >= M["porta"]:
                rot("PORTA", pp, VERMELHO, t - M["porta"], tam=70, dy=-30)
            rot("MOTO", pm, AMARELO_VIVO, t - 0.3, tam=70)
        if t >= M["voce2"]:
            rot("VOCÊ", pc, VERMELHO, t - M["voce2"])
        if t >= M["moto2"]:
            rot("MOTO", pm, AMARELO_VIVO, t - M["moto2"])
    elif t < M["decide"]:
        if M["para"] <= t < M["abre"]:
            rot("VOCÊ", pc, VERMELHO, t - M["para"])
        if M["abre"] <= t < M["retrovisor"]:
            titulo(img, [[("SEM OLHAR", VERMELHO)]], 150, t - M["abre"], tam=96)
        if M["retrovisor"] <= t < T_HIT2:
            rot("MOTO", pm, AMARELO_VIVO, t - M["retrovisor"], tam=70)
        if M["abre"] <= t < M["retrovisor"] or T_HIT2 - 0.75 <= t < T_HIT2:
            rot("PORTA", pp, VERMELHO, t - max(M["abre"], T_HIT2 - 0.75 if t >= T_HIT2 - 0.75 else 0), tam=64, dy=-30)
    elif t < M["maioria"]:
        if t >= M["quem2"]:
            quem(M["quem2"], M["voce5"], M["moto4"])
        rot("VOCÊ", pc, VERMELHO, t - M["decide"] - 0.2)
        rot("MOTO", pm, AMARELO_VIVO, t - M["decide"] - 0.4)
    elif t < M["antes"]:
        if t < M["codigo"]:
            colar_animado(img, CARDS["maioria"], W / 2, 120, t - M["maioria"])
            rot("PORTA", pp, VERMELHO, t - M["maioria"] - 0.3, tam=70, dy=-30)
        else:
            colar_animado(img, CARDS["art49b"], W / 2, 300, t - M["codigo"] - 0.3)
            colar_animado(img, CARDS["art49"], W / 2, 120, t - M["codigo"])
    elif t < M["abriu3"]:
        colar_animado(img, CARDS["art49"], W / 2, 120, t - M["antes"])
        colar_animado(img, CARDS["art49b"], W / 2, 300, t - M["antes"] - 0.3)
        if pm[1] > 0:
            rot("MOTO", pm, AMARELO_VIVO, t - M["antes"] - 0.2, tam=70)
    elif t < M["mas"]:
        if t >= M["responsabilidade"]:
            colar_animado(img, CARDS["resp"], W / 2, 120, t - M["responsabilidade"])
        else:
            titulo(img, [[("ABRIU SEM OLHAR", BRANCO)]], 150, t - M["abriu3"], tam=90)
    elif t < M["se"]:
        colar_animado(img, CARDS["moto"], W / 2, 120, t - M["mas"])
        rot("MOTO", pm, AMARELO_VIVO, t - M["mas"] - 0.2, tam=74)
    elif t < M["entao"]:
        if t >= M["rapido"]:
            colar_animado(img, CARDS["div"], W / 2, 120, t - M["rapido"])
        rot("VOCÊ", pc, VERMELHO, t - M["se"])
        rot("MOTO", pm, AMARELO_VIVO, t - M["se"] - 0.2, dy=60)
    elif t < M["E"]:
        colar_animado(img, CARDS["retro"], W / 2, 120, t - M["entao"] - 0.2)
        rot("MOTO", pm, AMARELO_VIVO, t - M["entao"] - 0.3, tam=70)
    elif t < M["porque"]:
        if t < M["abre2"]:
            if t >= M["holandeses"] - 0.4:
                colar_animado(img, CARDS["holanda"], W / 2, 120, t - M["holandeses"] + 0.4)
        elif t < M["seu"]:
            colar_animado(img, CARDS["mao"], W / 2, 120, t - M["abre2"])
        else:
            colar_animado(img, CARDS["gira"], W / 2, 120, t - M["seu"])
            if t >= M["olha"]:
                rot("MOTO", pm, AMARELO_VIVO, t - M["olha"], tam=70)
    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…"), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
    return img


# ------------------------------------------------------------------ som
def trilha_sfx(ts, estados, caminho):
    import sfx
    tr = sfx.Trilha(DUR)
    tr.add(0, sfx.estrada(DUR + 1), 0.03)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.4)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.12, sfx.whoosh(0.25), 0.18)
    for th in (H0 + R_HIT, T_HIT2):
        tr.add(th - 0.25, sfx.freada(0.3), 0.35)
        tr.add(th, sfx.batida(0.6), 1.2)
    tr.add(M["responsabilidade"], sfx.batida(0.5), 0.8)
    tr.add(M["mas"] + 0.6, sfx.whoosh(0.6), 0.5)                 # moto passando voando
    pops = [M["voce2"], M["moto2"], M["para"], M["retrovisor"], M["voce5"], M["moto4"], M["maioria"], M["codigo"], M["antes"],
            M["rapido"], M["entao"] + 0.2, M["holandeses"] - 0.4, M["abre2"], M["seu"]]
    for i, p in enumerate(pops):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.35)
    tr.add(M["responsabilidade"] + 0.3, sfx.errado(), 0.4)
    tr.add(M["abre2"] + 0.2, sfx.certo(), 0.4)
    tr.add(M["olha"], sfx.certo(), 0.4)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    so = sys.argv[1:] and sys.argv[1] == "preview"
    if so:
        ts = [float(x) for x in os.environ.get("TS", "0.3 1.2 1.9 2.4 3.3 4.0 4.8 5.6 6.8 8.5 9.8 11.0 12.0 13.3 14.0 15 17 18.8 20 22 23.5 25.5 27 28 29.5 31 32.6 34 35.5 37 38 39.2 40.2 41.3 42.4 43.5 44.6 45.4 46.5 47.3").split()]
    else:
        ts = [i / FPS for i in range(int(math.ceil(DUR * FPS)))]
    estados = [estado(t) for t in ts]
    SFX = os.path.join(TMP, "sfx.wav")
    if os.environ.get("SO_AUDIO"):
        trilha_sfx(ts, estados, SFX)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", AUDIO, "-i", SFX, "-filter_complex", "[0:a]" + MIX.format(s=1),
                        "-t", f"{DUR:.2f}", os.path.join(TMP, "mix_teste.wav")], check=True)
        print("audio ok"); sys.exit()
    est = os.path.join(TMP, "estados.json")
    json.dump(estados, open(est, "w"))
    frames = os.path.join(TMP, "frames_prev" if so else "frames")
    subprocess.run(["node", os.path.join(MOTOR3D, "render3d.js"), est, frames], check=True)
    projs = json.load(open(os.path.join(frames, "proj.json")))
    if so:
        ims = [sobrepor(Image.open(os.path.join(frames, f"{i+1:06d}.jpg")).convert("RGB"), t, projs[i]).resize((270, 480)) for i, t in enumerate(ts)]
        cols = 7
        sheet = Image.new("RGB", (270 * cols, 480 * math.ceil(len(ims) / cols)))
        for i, im in enumerate(ims):
            sheet.paste(im, ((i % cols) * 270, (i // cols) * 480))
        sheet.save(os.path.join(TMP, "contato.png")); print("preview ok")
        sys.exit()
    trilha_sfx(ts, estados, SFX)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", AUDIO, "-i", SFX, "-filter_complex",
           "[1:a]" + MIX.format(s=2) + f",afade=t=out:st={DUR - 0.06:.3f}:d=0.06[a]",
           "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-t", f"{DUR:.2f}", "-movflags", "+faststart", SAIDA]
    pp = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i, t in enumerate(ts):
        img = Image.open(os.path.join(frames, f"{i+1:06d}.jpg")).convert("RGB")
        pp.stdin.write(sobrepor(img, t, projs[i]).tobytes())
    pp.stdin.close(); pp.wait()
    print("OK", SAIDA)
