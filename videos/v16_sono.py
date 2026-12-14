#!/usr/bin/env python3
"""Vídeo "Bateu o sono na estrada. Seu instinto manda abrir a janela e aumentar o som. Não resolve.".
Rodovia duplicada à noite (mundo 'dupla', noite); posto de beira de estrada; painéis 2D (painel.py).
Estreia a assinatura "O SEGUNDO ERRADO" (cronômetro vermelho) e o cartão "O CERTO É".
Narração: audios/v16_narracao.mp3 (o vídeo corta em "...Viu um desses, lembra:", o começo fecha o loop).
Uso: python3 v16_sono.py [preview]   (TS="1 2 3" escolhe os tempos; SO_AUDIO=1 só mixa o áudio)"""
import os, sys, json, math, subprocess, re
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor"))
import motor
from motor import (ease, lerp, cartao, colar_animado, palavra_grande, rotulo, titulo, palavra_em, alinhar_roteiro,
                   AMARELO, PRETO, BRANCO, VERDE, VERMELHO, AZUL_VIVO, AMARELO_VIVO, F_XBOLD, W, H, FPS)
from PIL import Image, ImageOps

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v16_sono_volante.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v16_narracao.mp3")
PAL_TODO = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v16_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
_ifim = [i for i, p in enumerate(PAL_TODO) if _n(p[0]) == "lembra"][-1]    # "...viu um desses, lembra:" -> o loop corta aqui
PAL = PAL_TODO[:_ifim + 1]
DUR = PAL[-1][2] + 0.12
TMP = os.path.join(AQUI, "_tmp_v16"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "16_sono_volante.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


def T_seq(a, b):
    return next(PAL[i][1] for i in range(len(PAL) - 1) if _n(PAL[i][0]) == a and _n(PAL[i + 1][0]) == b)


def Tq(*alts, n=1):
    for a in alts:
        try:
            return T(a, n)
        except IndexError:
            pass
    raise KeyError(alts)


M = {
    "bateu": T("Bateu"), "sono": T("sono"), "instinto": T("instinto"), "abrir": T("abrir"), "aumentar": T("aumentar"),
    "nao": T("Não"), "vento": T("Vento"), "poucos": T("poucos"), "corpo": T("corpo"), "micro": Tq("microssono", "microsono"),
    "apaga": T("apaga"), "percebe": T("percebe"), "comenta": T("Comenta"), "cem": Tq("cem", "100"),
    "seg2": T("segundos", 2), "olho": T("olho"), "oitenta": Tq("oitenta", "80"), "ninguem": T("ninguém"),
    "atravessar": T("atravessar"), "certo": T("certo"), "posto": T("posto"), "dormir": T("dormir"),
    "quiser": T("quiser"), "cafe": T("café"), "demora": T("demora"), "acorda": T("acorda"), "viagem": T("viagem"),
    "para": T("para"), "mesmo": T("mesmo"), "sinais": T("sinais"), "bocejar": T("bocejar"), "piscar": T("piscar"),
    "lembrar": T("lembrar"), "viu": T("Viu"),
}
M["e_em"] = T_seq("e", "em")                         # "E em viagem longa"
M["os"] = M["sinais"] - 0.14

# ------------------------------------------------------------------ cinemática
LE, LD = -1.8, 1.8
XACOST = LD + 3.6
V = 100 / 3.6
PZ = -1700.0                                        # posto
XP = 13.8                                           # vaga do carro no posto
T_PARA = M["dormir"] - 0.3                          # carro para no posto
T_DRIFT_D = (M["olho"], M["olho"] + 3.0)            # 3 s de olho fechado (drone)


def _cl(x):
    return max(0.0, min(1.0, x))


def nods(t, evs):
    """cabeça caindo de sono: (início, amplitude, descida, segura) -> volta num tranco"""
    v = 0.0
    for t0, amp, desce, segura in evs:
        u = t - t0
        if 0 <= u < desce:
            v = max(v, amp * ease(u / desce))
        elif desce <= u < desce + segura:
            v = max(v, amp)
        elif desce + segura <= u < desce + segura + 0.15:
            v = max(v, amp * (1 - (u - desce - segura) / 0.15))
    return v


NODS = [(0.35, 0.45, 0.7, 0.25), (2.7, 0.35, 0.6, 0.1), (M["corpo"] + 0.2, 0.45, 0.8, 0.2),
        (M["micro"] + 0.2, 0.6, 0.9, M["percebe"] - M["micro"] - 1.1), (M["piscar"] - 0.1, 0.45, 0.45, 0.25)]


def x_b(t):
    """trecho do microssono: desvia pra faixa da direita de olho fechado, corrige no susto"""
    ida = 3.0 * ease(_cl((t - M["apaga"] - 0.3) / 1.8))
    volta = ease(_cl((t - M["percebe"]) / 0.8))
    return LE + ida * (1 - volta)


def x_d(t):
    return LE + (XACOST + 0.7 - LE) * ease(_cl((t - T_DRIFT_D[0]) / 3.0))


TD = T_PARA - M["certo"] + 0.16


def z_e(t):
    u = t - (M["certo"] - 0.16)
    return PZ + (V * (TD - u) ** 2 / (2 * TD) if u < TD else 0.0)


def x_e(t):
    u = t - (M["certo"] - 0.16)
    return LE + (XP - LE) * ease(_cl((u - 0.4) / (TD - 0.4)))


def yaw_de(xf, zf, t):
    h = 0.02
    dx, dz = xf(t + h) - xf(t - h), zf(t + h) - zf(t - h)
    if abs(dz) < 1e-4:
        return 0.0
    return -math.atan2(dx, -dz) * 0.9


TRAF = [(LD, -45), (LD, -140), (LD, -260)]


def trafego(u, z_ref, lista=TRAF):
    return [{"x": x, "z": z_ref + z0 - 22.2 * u, "yaw": 0} for x, z0 in lista]


def estado(t):
    cars, extra = [], {}
    farol = True
    if t < M["vento"]:                                            # gancho
        car = {"x": LE, "z": -V * t}
        cars = trafego(t, 0)
    elif t < M["comenta"]:                                        # vento/música -> corpo cansado -> microssono
        zf = lambda s: -400 - V * (s - M["vento"])
        car = {"x": x_b(t), "z": zf(t), "yaw": yaw_de(x_b, zf, t)}
    elif t < M["cem"] - 0.16:                                     # comenta
        car = {"x": LE, "z": -800 - V * (t - M["comenta"])}
    elif t < M["certo"] - 0.16:                                   # 3 s de olho fechado = 83 m
        zf = lambda s: -1200 - V * (s - M["cem"])
        car = {"x": x_d(t), "z": zf(t), "yaw": yaw_de(x_d, zf, t)}
    elif t < M["e_em"]:                                           # o certo: posto, dormir, café
        extra["posto"] = {"z": PZ, "x": 15.2}
        car = {"x": x_e(t), "z": z_e(t), "yaw": yaw_de(x_e, z_e, t) if t < T_PARA else -0.02,
               "freio": M["certo"] < t < T_PARA + 0.4}
        farol = t < M["dormir"] + 0.3
        if M["dormir"] + 0.3 <= t < M["acorda"]:                  # dormindo: cabeça pra trás e de lado
            k = ease(_cl((t - M["dormir"] - 0.3) / 0.8))
            car["cabeca"] = -0.32 * k
            car["cabecaZ"] = 0.25 * k
    elif t < M["os"]:                                             # viagem longa
        car = {"x": LE, "z": -2400 - V * (t - M["e_em"])}
        cars = trafego(t - M["e_em"], -2400)
    elif t < M["viu"]:                                            # sinais de alerta
        car = {"x": LE, "z": -2700 - V * (t - M["os"])}
        cars = trafego(t - M["os"], -2700)
    else:                                                         # volta pro gancho
        r = t - DUR
        car = {"x": LE, "z": -V * r}
        cars = trafego(r, 0)
    car.update({"conv": True, "farol": farol})
    car.setdefault("cabeca", nods(t, NODS))
    cam = {"fov": 42, **camera(t, car, cars)}
    if cam.get("olhos"):
        car["cabeca"] = 0.0
    st = {"mundo": "dupla", "noite": True, "truck": None, "rig": None, "onc": None, "arrow": None, "zona": None, "xis": None,
          "pick": None, "tri": None, "trucks": {}, "placa": None, "fimFaixa": None, "moto": None, "fum": None, "tubo": None,
          "car": car, "peds": [], "freada": None, "cars": cars, "cam": cam, **extra}
    st["proj"] = [[car["x"], 2.4, car["z"]]]
    return st


CORTES_CAM = sorted([
    (0, "tras"), (M["instinto"] - 0.12, "dentro"), (M["nao"], "frente"),
    (M["vento"], "lado"), (M["poucos"], "tras_alto"), (M["corpo"], "frente"), (M["micro"], "olhos"), (M["percebe"], "drone2"),
    (M["comenta"], "orbita"),
    (M["cem"] - 0.16, "tras"), (T_DRIFT_D[0], "drone"),
    (M["certo"] - 0.16, "tras"), (M["posto"], "posto"), (M["dormir"] + 0.2, "lado_sono"), (M["cafe"], "posto"),
    (M["acorda"], "frente"),
    (M["e_em"], "tras"), (M["para"], "lado"),
    (M["os"], "frente"), (M["piscar"] - 0.1, "olhos"), (M["lembrar"], "tras_alto"),
    (M["viu"], "tras")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["vento"], M["comenta"], M["cem"] - 0.16, M["certo"] - 0.16, M["e_em"], M["os"], M["viu"]]


def camera(t, car, cars):
    c0, nome = [(c, n) for c, n in CORTES_CAM if c <= t][-1]
    lt = t - c0
    cx, cz = car["x"], car["z"]
    if nome == "tras":
        return {"x": cx + 0.8, "y": 3.4, "z": cz + 9.0, "lx": cx + 0.5, "ly": 1.0, "lz": cz - 25}
    if nome == "tras_alto":
        return {"x": cx - 6.0, "y": 7.0, "z": cz + 10, "lx": cx, "ly": 0.6, "lz": cz - 2}
    if nome == "lado":
        return {"x": cx + 3.2, "y": 1.3, "z": cz - 4.0 + 0.4 * lt, "lx": cx, "ly": 1.0, "lz": cz + 1.0}
    if nome == "frente":                            # de frente pro rosto do motorista (sem o brilho do farol)
        return {"x": cx + 0.9, "y": 2.1, "z": cz - 5.2, "lx": cx - 0.4, "ly": 1.75, "lz": cz, "fov": 40, "pov": True}
    if nome == "dentro":
        return {"x": cx + 0.35, "y": 2.35, "z": cz + 1.6, "lx": cx - 0.4, "ly": 1.4, "lz": cz - 6, "fov": 55, "pov": True}
    if nome == "olhos":                             # visão do motorista
        yaw = car.get("yaw", 0.0)
        return {"x": cx - 0.4, "y": 2.0, "z": cz - 0.12, "lx": cx - 0.4 - 25 * math.sin(yaw), "ly": 1.4,
                "lz": cz - 25 * math.cos(yaw), "fov": 62, "pov": True, "olhos": True}
    if nome == "drone":                             # de cima: o carro atravessa a pista
        return {"x": 1.5, "y": 30, "z": cz + 20, "lx": 2.0, "ly": 0, "lz": cz - 10}
    if nome == "drone2":
        return {"x": -6, "y": 15, "z": cz + 15, "lx": 1.0, "ly": 0, "lz": cz - 5}
    if nome == "orbita":
        a = 0.6 + 0.2 * lt
        return {"x": cx + 9 * math.sin(a), "y": 4.5, "z": cz + 9 * math.cos(a), "lx": cx, "ly": 1.0, "lz": cz}
    if nome == "posto":
        return {"x": 2.0 - 0.3 * lt, "y": 5.5, "z": PZ + 22, "lx": 15.0, "ly": 1.6, "lz": PZ - 2}
    if nome == "lado_sono":
        return {"x": cx - 3.2, "y": 4.4, "z": cz - 4.2, "lx": cx - 0.3, "ly": 1.4, "lz": cz + 0.4, "fov": 40, "pov": True}
    raise ValueError(nome)


# ------------------------------------------------------------------ sobreposições
def _c(txt, fundo, cor=BRANCO, tam=56, **kw):
    return cartao([txt], fundo=fundo, cor_txt=cor, tam=tam, **kw)


CARDS = {
    "vento": _c("VENTO E MÚSICA:", BRANCO, PRETO, 56),
    "poucos": _c("SÓ ACORDA POR POUCOS MINUTOS", PRETO, tam=50, pad=26, fonte=F_XBOLD),
    "cansado": _c("O CORPO CONTINUA CANSADO", VERMELHO, tam=54),
    "percebe": _c("E VOCÊ NEM PERCEBE", VERMELHO, tam=60),
    "tres": _c("3 SEGUNDOS DE OLHO FECHADO", VERMELHO, tam=52),
    "metros": _c("= MAIS DE 80 METROS", PRETO, tam=54, pad=26, fonte=F_XBOLD),
    "ninguem": _c("SEM NINGUÉM DIRIGINDO", PRETO, tam=54, pad=26, fonte=F_XBOLD),
    "pista": _c("ATRAVESSA A PISTA INTEIRA", BRANCO, PRETO, 52),
    "certo": _c("O CERTO É:", VERDE, tam=60),
    "parar": _c("PARAR NUM LUGAR SEGURO", BRANCO, PRETO, 56),
    "posto": _c("POSTO OU PONTO DE PARADA", PRETO, tam=48, pad=24, fonte=F_XBOLD),
    "dormir": _c("E DORMIR 20 MINUTOS", VERDE, tam=58),
    "cafe": _c("CAFÉ ANTES DE DEITAR", BRANCO, PRETO, 56),
    "efeito": _c("FAZ EFEITO EM ~20 MIN", PRETO, tam=50, pad=26, fonte=F_XBOLD),
    "alerta": _c("ACORDA BEM MAIS ALERTA", VERDE, tam=56),
    "viagem": _c("VIAGEM LONGA:", BRANCO, PRETO, 56),
    "duas": _c("PARA A CADA 2 HORAS", VERDE, tam=60),
    "mesmo": _c("MESMO SEM SONO", PRETO, tam=54, pad=26, fonte=F_XBOLD),
    "s1": _c("BOCEJAR SEM PARAR", BRANCO, PRETO, 54),
    "s2": _c("PISCAR PESADO", BRANCO, PRETO, 54),
    "s3": _c("NÃO LEMBRAR DOS ÚLTIMOS KM", BRANCO, PRETO, 50),
}
CORES = {"sono": AMARELO_VIVO, "não": VERMELHO, "resolve": VERMELHO, "microssono": VERMELHO, "microsono": VERMELHO,
         "apaga": VERMELHO, "percebe": VERMELHO, "cansado": VERMELHO, "fechado": VERMELHO, "ninguém": VERMELHO,
         "dirigindo": VERMELHO, "certo": VERDE, "parar": VERDE, "seguro": VERDE, "dormir": VERDE, "café": AMARELO_VIVO,
         "alerta": VERDE, "sinais": AMARELO_VIVO, "bocejar": AMARELO_VIVO, "piscar": AMARELO_VIVO, "pesado": AMARELO_VIVO,
         "lembra": AMARELO_VIVO, "janela": AMARELO_VIVO, "som": AMARELO_VIVO}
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


import painel

TOPO_P = 850


def palpebras(img, k):
    """olho fechando: pálpebras pretas de cima e de baixo (k 0..1)"""
    if k <= 0:
        return img
    from PIL import ImageDraw
    w, h = img.size
    d = ImageDraw.Draw(img)
    a = int(h / 2 * min(1.0, k) * 1.04)
    d.ellipse([-w * 0.5, a - h * 0.5 - 220, w * 1.5, a + 0], fill=(0, 0, 0))
    d.rectangle([0, 0, w, max(0, a - 110)], fill=(0, 0, 0))
    d.ellipse([-w * 0.5, h - a, w * 1.5, h - a + h * 0.5 + 220], fill=(0, 0, 0))
    d.rectangle([0, min(h, h - a + 110), w, h], fill=(0, 0, 0))
    return img


def olho_k(t):
    """quanto o olho tá fechado"""
    k = 0.0
    a, p = M["apaga"], M["percebe"]
    if a - 0.5 <= t < p:
        k = max(k, ease(_cl((t - a + 0.5) / 0.5)))
    if p <= t < p + 0.18:
        k = max(k, 1 - (t - p) / 0.18)
    if M["micro"] <= t < M["apaga"] - 0.5:                         # piscadas pesadas antes de apagar
        u = (t - M["micro"]) % 0.6
        k = max(k, 0.55 * math.sin(math.pi * _cl(u / 0.45)))
    if M["piscar"] - 0.1 <= t < M["lembrar"]:                       # "piscar pesado"
        u = (t - M["piscar"] + 0.1) % 0.55
        k = max(k, 0.85 * math.sin(math.pi * _cl(u / 0.45)))
    return k


def sobrepor(img, t, proj):
    img, z = punch(img, t)
    for t0, dur, alfa in ((M["nao"], 0.15, 0.35), (M["percebe"], 0.2, 0.5)):
        if t0 <= t < t0 + dur:
            img = Image.blend(img, Image.new("RGB", img.size, (255, 255, 255)), alfa * (1 - (t - t0) / dur))
    errado = M["apaga"] - 0.5 <= t < M["percebe"] or T_DRIFT_D[0] <= t < T_DRIFT_D[1]
    if errado:                                                          # o segundo errado: sem cor
        cinza = ImageOps.grayscale(img).convert("RGB")
        img = Image.blend(img, cinza, 0.75)
    if camera_nome(t) == "olhos":
        img = palpebras(img, olho_k(t))

    def tit(linhas, t0, tam=110):
        titulo(img, linhas, 130, t - t0, tam=tam)

    def card(nome, t0, y=120):
        colar_animado(img, CARDS[nome], W / 2, y, t - t0)

    if t < M["vento"]:                                                  # gancho
        if t < M["instinto"] - 0.12:
            tit([[("BATEU O SONO", BRANCO)], [("NA ESTRADA", AMARELO_VIVO)]], 0.0)
        elif t < M["nao"]:
            tit([[("ABRIR A JANELA", BRANCO)], [("E AUMENTAR O SOM?", AMARELO_VIVO)]], M["instinto"] - 0.12, tam=92)
        else:
            tit([[("NÃO", VERMELHO)], [("RESOLVE!", VERMELHO)]], M["nao"])
        xis = t >= M["nao"]
        if t >= M["abrir"]:
            painel.colar(img, painel.janela(ease(_cl((t - M["abrir"]) / 0.6)), xis), W / 2 - 235, TOPO_P, t - M["abrir"])
        if t >= M["aumentar"]:
            painel.colar(img, painel.som(_cl((t - M["aumentar"]) / 0.5), xis), W / 2 + 235, TOPO_P, t - M["aumentar"])
    elif t < M["comenta"]:
        if t < M["corpo"]:
            card("vento", M["vento"])
            if t >= M["poucos"]:
                card("poucos", M["poucos"], 245)
        elif t < M["micro"]:
            card("cansado", M["corpo"])
        elif t < M["percebe"]:
            tit([[("MICROSSONO", VERMELHO)]], M["micro"], tam=120)
            if t >= M["apaga"] - 0.5:
                seg = 3.0 * _cl((t - M["apaga"] + 0.5) / (M["percebe"] - M["apaga"] + 0.5))
                painel.colar(img, painel.cronometro(seg), W / 2, 600, t - M["apaga"] + 0.5)
        else:
            card("percebe", M["percebe"])
    elif t < M["cem"] - 0.16:
        tit([[("JÁ ACONTECEU", BRANCO)], [("COM VOCÊ?", AMARELO_VIVO)]], M["comenta"])
    elif t < M["certo"] - 0.16:
        if t < T_DRIFT_D[0]:
            painel.colar(img, painel.velocimetro(100), W / 2, TOPO_P, t - M["cem"])
        else:
            seg = 3.0 * _cl((t - T_DRIFT_D[0]) / 3.0)
            painel.colar(img, painel.cronometro(seg), W / 2, TOPO_P, t - T_DRIFT_D[0])
        if t >= M["seg2"] - 0.15:
            for nome, t0, y in (("tres", M["seg2"] - 0.15, 120), ("metros", M["oitenta"], 245), ("ninguem", M["ninguem"], 370),
                                ("pista", M["atravessar"], 495)):
                if t >= t0:
                    card(nome, t0, y)
    elif t < M["e_em"]:                                                 # o certo é
        if t < M["cafe"] - 0.3:
            card("certo", M["certo"])
            card("parar", M["certo"] + 0.25, 250)
            if t >= M["posto"]:
                card("posto", M["posto"], 380)
            if t >= M["dormir"]:
                card("dormir", M["dormir"], 500)
                frac = ease(_cl((t - M["dormir"]) / 1.2))
                rel = painel.relogio("20 MIN", frac); rel = rel.resize((rel.width * 3 // 5, rel.height * 3 // 5), Image.LANCZOS)
                painel.colar(img, rel, W - 190, 610, t - M["dormir"])
        else:
            card("certo", M["cafe"] - 0.3)
            card("cafe", M["cafe"], 250)
            if t >= M["demora"]:
                card("efeito", M["demora"], 380)
            if t < M["acorda"]:
                painel.colar(img, painel.cafe(t), W / 2, TOPO_P, t - M["cafe"])
            else:
                card("alerta", M["acorda"], 500)
    elif t < M["os"]:
        card("viagem", M["e_em"])
        if t >= M["para"]:
            card("duas", M["para"], 245)
            painel.colar(img, painel.relogio("2 H", ease(_cl((t - M["para"]) / 1.0))), W / 2, TOPO_P, t - M["para"])
        if t >= M["mesmo"]:
            card("mesmo", M["mesmo"], 370)
    elif t < M["viu"]:
        tit([[("SINAIS DE ALERTA", AMARELO_VIVO)]], M["os"], tam=100)
        for nome, t0, y in (("s1", M["bocejar"], 290), ("s2", M["piscar"], 415), ("s3", M["lembrar"] - 0.2, 540)):
            if t >= t0:
                card(nome, t0, y)
    else:
        tit([[("VIU UM DESSES?", BRANCO)], [("LEMBRA:", AMARELO_VIVO)]], M["viu"])
    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…"), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
    return img


def camera_nome(t):
    return [n for c, n in CORTES_CAM if c <= t][-1]


# ------------------------------------------------------------------ som
def trilha_sfx(ts, estados, caminho):
    import sfx
    tr = sfx.Trilha(DUR)
    tr.add(0, sfx.estrada(DUR + 1), 0.06)
    tr.add(0, sfx.motor_ronco(DUR, 62, 66), 0.12)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.4)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.12, sfx.whoosh(0.25), 0.18)
    tr.add(M["abrir"], sfx.whoosh(0.9), 0.35)                       # vento da janela
    tr.add(M["nao"], sfx.errado(), 0.4)
    for a, b in ((M["apaga"] - 0.5, M["percebe"]), T_DRIFT_D):      # tique-taque do segundo errado
        x = a
        while x < b - 0.05:
            tr.add(x, sfx.clique(0.05), 0.75)
            x += 0.5
    tr.add(M["percebe"] - 0.35, sfx.buzina_carro(0.6), 0.45)
    tr.add(M["percebe"], sfx.freada(0.8), 0.35)
    tr.add(T_DRIFT_D[1], sfx.errado(), 0.35)
    tr.add(T_PARA - 1.2, sfx.freada(1.2), 0.15)
    for c in (M["certo"], M["acorda"], M["para"]):
        tr.add(c, sfx.certo(), 0.4)
    pops = [M["vento"], M["poucos"], M["corpo"], M["posto"], M["dormir"], M["cafe"], M["demora"], M["e_em"], M["mesmo"],
            M["bocejar"], M["piscar"], M["lembrar"] - 0.2, M["seg2"] - 0.15, M["oitenta"], M["ninguem"], M["atravessar"]]
    for i, p in enumerate(pops):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.35)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    so = sys.argv[1:] and sys.argv[1] == "preview"
    if so:
        ts = [float(x) for x in os.environ.get("TS", "0.3 1.0 2.0 3.0 3.9 4.8 5.8 7.0 7.9 9.0 10.0 11.0 12.3 13.0 13.8 14.4 15.4 16.5 17.5 18.5 19.5 20.5 21.5 22.6 23.5 24.5 25.5 26.4 27.2 28.0 29.0 30.2 31.5 32.6 33.6 34.6 35.5 36.6 37.6 38.9 39.8 41.0 41.6 42.5 43.5 44.3 45.0").split()]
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
