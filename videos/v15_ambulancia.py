#!/usr/bin/env python3
"""Vídeo "Você tá parado no sinal vermelho e a ambulância chega atrás: você avança?".
Cruzamento de 4 vias (mundo "cruz4"), semáforo vermelho, ambulância com sirene atrás de você (conversível).
Narração: audios/v15_narracao.mp3 (gravada com a pergunta do loop completa; o vídeo corta em "...não pode virar outra batida:").
Uso: python3 v15_ambulancia.py [preview]   (TS="1 2 3" escolhe os tempos; SO_AUDIO=1 só mixa o áudio)"""
import os, sys, json, math, subprocess, re
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor"))
import motor
from motor import (ease, lerp, cartao, colar_animado, palavra_grande, rotulo, titulo, palavra_em, alinhar_roteiro,
                   AMARELO, PRETO, BRANCO, VERDE, VERMELHO, AZUL_VIVO, AMARELO_VIVO, F_XBOLD, W, H, FPS)
from PIL import Image, ImageOps

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v15_ambulancia_sinal.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v15_narracao.mp3")
PAL_TODO = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v15_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
_ifim = [i for i, p in enumerate(PAL_TODO) if _n(p[0]) == "batida"][0]       # "...não pode virar outra batida:" -> o loop corta aqui
PAL = PAL_TODO[:_ifim + 1]
DUR = PAL[-1][2] + 0.12
TMP = os.path.join(AQUI, "_tmp_v15"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "15_ambulancia_sinal.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


M = {
    "vermelho": T("vermelho"), "ambulancia": T("ambulância"), "sirene": T("sirene"), "ligada": T("ligada"), "avanca1": T("avança"),
    "cruzamento": T("Cruzamento"), "amb2": T("ambulância", 2), "cola": T("cola"), "buzinando": T("buzinando"), "pra": T("Pra"),
    "vermelho2": T("vermelho", 2), "decide": T("Decide"), "avanca2": T("avança", 2), "nao": T("não"), "pelo": T("Pelo"),
    "prioridade": T("prioridade"), "deixar": T("deixar"), "mas": T("Mas"), "excecao": T("exceção"), "avancou": T("Avançou"),
    "gravissima": T("gravíssima"), "sete": T("sete"), "da": T("Dá"), "recorrer": T("recorrer"), "mas2": T("Mas", 2),
    "garantido": T("garantido"), "pior": T("pior"), "entra": T("entra"), "alguem": T("alguém"), "paciente": T("paciente"),
    "voce_pac": T("você", 7), "entao": T("Então"), "seguranca": T("segurança"), "invadir": T("invadir"), "espaco": T("espaço", 2),
    "encosta": T("encosta"), "fica": T("fica"), "espera": T("espera"), "abrir": T("abrir", 2), "acha": T("acha"),
    "porque": T("Porque"),
}
M["se_tiver"] = M["espaco"] - 0.4
M["se_nao"] = M["fica"] - 0.9
M["a_amb"] = M["espera"] - 0.5

ZC = -100.0
LD = 1.8
ZPARA = ZC + 11.3                                   # carro parado na linha de retenção
ZAMB = ZPARA + 6.9                                  # ambulância colada atrás
T_SAI, ACEL_S = 1.4, 3.0                            # gancho: você avança no vermelho
Z_HIT = ZC + 2.6
R_HIT = T_SAI + math.sqrt(2 * (ZPARA - Z_HIT) / ACEL_S)
V_X = 12.0                                          # carro da rua da esquerda (+x)
H0 = M["ligada"] - R_HIT                            # gancho: r = t - H0 (batida cai em "ligada")
SEM = lambda cor: [{"x": 4.3, "z": ZC + 6.0, "yaw": 0, "cor": cor}, {"x": -4.3, "z": ZC - 6.0, "yaw": math.pi, "cor": cor}]


def zcar_gancho(r):
    if r <= T_SAI:
        return ZPARA
    u = min(r, R_HIT) - T_SAI
    return ZPARA - 0.5 * ACEL_S * u * u


def amb_gancho(r):
    if r < 0:
        return ZAMB + 26 + 14 * (-r)
    return ZAMB + 26 * (1 - ease(min(1.0, r / 1.3)))


def gancho(r):
    """você avança no vermelho e o carro da rua da esquerda te acerta"""
    car = {"x": LD, "z": zcar_gancho(r), "conv": True, "freio": r <= T_SAI}
    xc = -1.27 - V_X * (R_HIT - min(r, R_HIT))
    cruz = {"x": xc, "z": ZC + 1.8, "yaw": -math.pi / 2, "freio": r > R_HIT - 0.4}
    fum = {"x": 0.9, "z": Z_HIT, "k": min(1, (r - R_HIT) / 1.2)} if r >= R_HIT else None
    amb = {"x": LD, "z": amb_gancho(r), "on": True, "fase": r}
    return car, amb, [cruz], fum


def trafego(t, tpara=None):
    """rua transversal com o verde: carros nos dois sentidos, atravessando o cruzamento direto.
    tpara: a partir dali o sinal deles fecha; quem ainda não chegou na faixa para em fila."""
    cs = []
    for sent, z, yaw, v, fase in ((1, ZC + 1.8, -math.pi / 2, 11, 0), (-1, ZC - 1.8, math.pi / 2, 10, 19)):
        if tpara is None or t <= tpara:
            for k in range(4):
                x = sent * (((k * 41 + fase + v * t) % 170) - 85)
                cs.append({"x": x, "z": z, "yaw": yaw})
            continue
        base = [sent * (((k * 41 + fase + v * tpara) % 170) - 85) for k in range(4)]
        fila = sorted([b for b in base if sent * b < -5.5], key=lambda b: -sent * b)   # mais perto da faixa primeiro
        for b in base:
            x = b + sent * v * (t - tpara)
            if sent * b < -5.5:
                alvo = -sent * (6.5 + 6.0 * fila.index(b))
                x = min(x, alvo) if sent > 0 else max(x, alvo)
            cs.append({"x": x, "z": z, "yaw": yaw})
    return cs


def amb_abertura(r):
    """gancho: a ambulância chega por trás e para a uns metros; depois cola (amb2)"""
    ra, rb = M["ambulancia"] - 0.8, M["ligada"]
    if r < ra:
        return ZAMB + 40 + 14 * (ra - r)
    return ZAMB + 6 + 34 * (1 - ease(min(1.0, (r - ra) / (rb - ra))))


def mapa(t, pts):
    for (t0, r0), (t1, r1) in zip(pts, pts[1:]):
        if t <= t1:
            return r0 + (r1 - r0) * (t - t0) / (t1 - t0)
    return pts[-1][1]


REPLAY = [(M["pior"], T_SAI), (M["entra"], T_SAI), (M["paciente"], R_HIT)]


def estado(t):
    car = {"x": LD, "z": ZPARA, "conv": True, "freio": True}
    amb = {"x": LD, "z": ZAMB, "on": True, "fase": t}
    cars, fum, zona, tubo, sem = trafego(t), None, None, None, SEM("red")
    if t < M["cruzamento"]:
        amb["z"] = amb_abertura(t)
    elif t < M["decide"]:
        amb["z"] = ZAMB + 6 * (1 - ease(max(0.0, min(1.0, (t - M["amb2"] + 0.4) / 1.4))))
        if t >= M["vermelho2"]:
            zona = {"x": 0, "z": ZC, "w": 7.2, "d": 7.2, "op": 0.45 * ease(min(1, (t - M["vermelho2"]) / 0.3))}
    elif M["pior"] <= t < M["entao"]:
        car, amb, cars, fum = gancho(mapa(t, REPLAY))
    elif M["entao"] <= t < M["a_amb"]:
        if M["invadir"] - 0.3 <= t < M["se_tiver"]:
            zona = {"x": 0, "z": ZC, "w": 7.2, "d": 7.2, "op": 0.45}
        if t >= M["se_tiver"]:
            k = ease(min(1, (t - M["se_tiver"]) / 1.2))
            car["x"] = LD + 0.8 * k
            ka = ease(max(0.0, min(1.0, (t - M["se_tiver"] - 0.5) / 2.2)))
            amb["x"] = lerp(LD, -0.4, ka); amb["z"] = lerp(ZAMB, ZPARA - 1.0, ka); amb["yaw"] = 0.12 * math.sin(math.pi * ka)
    elif M["a_amb"] <= t < M["porque"]:
        car["x"] = LD + 0.8
        u = t - M["a_amb"]
        verde = t >= M["abrir"]
        sem = SEM("green" if verde else "red")
        cars = trafego(t, M["abrir"] - 1.0)                                  # transversal fecha e para na faixa
        za = ZPARA - 1.0
        if verde:
            v = t - M["abrir"]
            za -= 2.0 * v * v
        amb = {"x": -0.4, "z": za, "on": True, "fase": t}
        car["freio"] = True
    elif t >= M["porque"]:
        amb["z"] = amb_abertura(t - DUR)
    if M["mas"] <= t < M["da"] or M["vermelho"] - 0.2 <= t < M["ambulancia"]:
        pass
    cam = {"fov": 42, **camera(t, car, amb, cars)}
    st = {"mundo": "cruz4", "truck": None, "rig": None, "onc": None, "arrow": None, "zona": zona, "xis": None, "pick": None,
          "tri": None, "trucks": {}, "placa": None, "fimFaixa": None, "moto": None, "fum": fum, "tubo": tubo, "peds": [],
          "freada": None, "car": car, "amb": amb, "cars": cars, "semaforos": sem, "cam": cam}
    st["proj"] = [[car["x"], 2.4, car["z"]], [amb["x"], 3.6, amb["z"]], [4.3, 4.6, ZC + 6.0], [0, 0.5, ZC]]
    return st


CORTES_CAM = sorted([
    (0, "alto_tras"), (M["vermelho"] - 0.1, "semaforo"), (M["ambulancia"], "amb_frente"), (M["atras"] if "atras" in M else M["sirene"] - 0.6, "calcada"),
    (M["ligada"], "orbita"), (M["avanca1"], "topo"),
    (M["cruzamento"], "drone"), (M["amb2"], "amb_frente"), (M["buzinando"], "retro"), (M["pra"], "alto_tras"), (M["vermelho2"], "topo"),
    (M["decide"], "orbita"), (M["avanca2"], "lado_baixo"),
    (M["pelo"], "amb_lado"), (M["deixar"] - 0.6, "ombro"), (M["mas"], "semaforo"), (M["avancou"], "alto_tras"),
    (M["sete"], "lado_baixo"), (M["da"], "orbita"), (M["mas2"], "frente_carro"),
    (M["pior"], "lado_cruz"), (M["alguem"], "pov_cruz"), (M["paciente"] - 1.0, "batida"), (M["paciente"], "orbita"),
    (M["entao"], "alto_tras"), (M["invadir"] - 0.3, "topo"), (M["se_tiver"], "tras_baixo"), (M["se_nao"], "drone"),
    (M["a_amb"], "amb_lado2"), (M["abrir"], "semaforo"), (M["acha"], "amb_segue"),
    (M["porque"], "alto_tras")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["cruzamento"], M["decide"], M["pelo"], M["pior"], M["entao"], M["a_amb"]]


def camera(t, car, amb, cars):
    c0, nome = [(c, n) for c, n in CORTES_CAM if c <= t][-1]
    lt = t - c0
    cx, cz = car["x"], car["z"]
    ax, az = amb["x"], amb["z"]
    if nome == "alto_tras":
        return {"x": 4.5, "y": 8.5, "z": ZPARA + 24 - 0.5 * lt, "lx": 0.5, "ly": 0.5, "lz": ZC}
    if nome == "semaforo":
        return {"x": 3.0, "y": 2.6, "z": ZC + 13 - 0.4 * lt, "lx": 4.3, "ly": 3.7, "lz": ZC + 6.0}
    if nome == "amb_frente":
        return {"x": -3.4, "y": 1.9, "z": cz + 0.8, "lx": ax, "ly": 1.7, "lz": az - 1.0}
    if nome == "lado_cruz":
        return {"x": -8.0, "y": 5.0, "z": ZC - 8.5 + 0.2 * lt, "lx": 1.0, "ly": 0.8, "lz": ZC + 4.5}
    if nome == "calcada":                           # da calçada da direita: você parado e a ambulância chegando atrás
        return {"x": -1.0, "y": 5.5, "z": cz - 11.0 + 0.3 * lt, "lx": cx, "ly": 0.8, "lz": cz + 7.0}
    if nome == "orbita":
        a = -0.55 - 0.15 * lt
        return {"x": cx + 10 * math.sin(a), "y": 7.5, "z": cz + 2 + 10 * math.cos(a), "lx": cx - 0.3, "ly": 0.8, "lz": cz}
    if nome == "topo":
        return {"x": 0.5, "y": 34 - 1.0 * lt, "z": ZC + 14, "lx": 0.5, "ly": 0, "lz": ZC + 4}
    if nome == "drone":
        return {"x": -18, "y": 24 - 0.6 * lt, "z": ZC + 26, "lx": 0, "ly": 0, "lz": ZC + 4}
    if nome == "retro":                             # retrovisor esquerdo vendo a ambulância (imagem espelhada)
        return {"x": cx - 1.05, "y": 1.3, "z": cz - 0.9, "lx": cx - 0.6, "ly": 1.3, "lz": cz + 20}
    if nome == "lado_baixo":
        return {"x": -2.6, "y": 1.2, "z": cz - 2.5, "lx": cx + 0.5, "ly": 1.0, "lz": cz + 3}
    if nome == "amb_lado":
        return {"x": -3.2, "y": 2.0, "z": az - 6.5 + 0.3 * lt, "lx": ax, "ly": 1.7, "lz": az}
    if nome == "ombro":                             # por cima do ombro do motorista, vendo o sinal vermelho
        return {"x": cx + 0.5, "y": 2.45, "z": cz + 1.7, "lx": 2.6, "ly": 2.4, "lz": ZC + 5, "fov": 58}
    if nome == "frente_carro":
        return {"x": 0.4, "y": 1.6, "z": cz - 7.5, "lx": cx, "ly": 1.3, "lz": cz + 3}
    if nome == "pov_cruz":                          # do ponto de vista de quem vem pela rua da esquerda
        xc = cars[0]["x"] if cars else -20
        return {"x": xc - 6.5, "y": 2.8, "z": ZC + 0.6, "lx": xc + 12, "ly": 0.8, "lz": ZC + 4.0}
    if nome == "batida":
        return {"x": -2.0, "y": 1.3, "z": ZC - 5.5, "lx": 0.8, "ly": 0.9, "lz": ZC + 3.0}
    if nome == "tras_baixo":
        return {"x": 0.0, "y": 2.4, "z": ZAMB + 9, "lx": 1.4, "ly": 1.2, "lz": ZPARA - 3}
    if nome == "amb_lado2":
        return {"x": -6.0, "y": 3.0, "z": az + 3 - 0.3 * lt, "lx": ax, "ly": 1.4, "lz": az - 2}
    if nome == "amb_segue":
        return {"x": -2.5, "y": 4.0, "z": az + 10, "lx": ax, "ly": 1.2, "lz": az - 8}
    raise ValueError(nome)


# ------------------------------------------------------------------ sobreposições
CARDS = {
    "prior": cartao(["AMBULÂNCIA TEM PRIORIDADE"], fundo=VERDE, cor_txt=BRANCO, tam=58),
    "prior2": cartao(["CTB, ART. 29, VII"], fundo=PRETO, cor_txt=BRANCO, tam=44, pad=22, fonte=F_XBOLD),
    "excecao": cartao(["MAS NÃO TEM EXCEÇÃO PRO VERMELHO"], fundo=VERMELHO, cor_txt=BRANCO, tam=50),
    "grav": cartao(["AVANÇOU: GRAVÍSSIMA, 7 PONTOS"], fundo=VERMELHO, cor_txt=BRANCO, tam=54),
    "grav2": cartao(["CTB, ART. 208"], fundo=PRETO, cor_txt=BRANCO, tam=44, pad=22, fonte=F_XBOLD),
    "recurso": cartao(["DÁ PRA RECORRER"], fundo=BRANCO, cor_txt=PRETO, tam=60),
    "recurso2": cartao(["MAS NÃO É GARANTIDO"], fundo=PRETO, cor_txt=BRANCO, tam=48, pad=26, fonte=F_XBOLD),
    "paciente": cartao(["+1 PACIENTE: VOCÊ"], fundo=VERMELHO, cor_txt=BRANCO, tam=64),
    "seg": cartao(["SÓ SE MEXE COM SEGURANÇA"], fundo=VERDE, cor_txt=BRANCO, tam=56),
    "invadir": cartao(["SEM INVADIR O CRUZAMENTO"], fundo=VERMELHO, cor_txt=BRANCO, tam=56),
    "encosta": cartao(["TEM ESPAÇO DO LADO? ENCOSTA"], fundo=VERDE, cor_txt=BRANCO, tam=52),
    "parado": cartao(["NÃO TEM? FICA PARADO"], fundo=BRANCO, cor_txt=PRETO, tam=58),
    "espera": cartao(["ELA ESPERA OU ACHA OUTRO CAMINHO"], tam=50),
}
CORES = {"vermelho": VERMELHO, "ambulância": AMARELO_VIVO, "avança": AMARELO_VIVO, "prioridade": VERDE, "exceção": VERMELHO,
         "gravíssima": VERMELHO, "sete": VERMELHO, "pontos": VERMELHO, "recorrer": VERDE, "garantido": VERMELHO,
         "paciente": VERMELHO, "você": VERMELHO, "segurança": VERDE, "encosta": VERDE, "parado": VERDE, "batida": VERMELHO}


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
    pc, pa, ps, pz = P
    t_hit1, t_hit2 = M["cruzamento"], M["paciente"]
    for t0, dur, alfa in ((t_hit2, 0.35, 0.8), (M["mas"], 0.18, 0.4)):
        if t0 <= t < t0 + dur:
            img = Image.blend(img, Image.new("RGB", img.size, (255, 255, 255)), alfa * (1 - (t - t0) / dur))
    if nome == "retro":
        titulo(img, [[("RETROVISOR", BRANCO)]], 330, t - M["buzinando"], tam=70)
    if t < M["cruzamento"]:
        if t >= M["avanca1"]:
            titulo(img, [[("VOCÊ", VERMELHO), ("AVANÇA?", BRANCO)]], 130, t - M["avanca1"], tam=124)
        if t < t_hit1:
            rot("VOCÊ", pc, VERMELHO, t - 0.2)
            if t >= M["vermelho"] and nome != "calcada":
                rot("VERMELHO", ps, VERMELHO, t - M["vermelho"], tam=70, dy=-40)
            if t >= M["ambulancia"]:
                rot("AMBULÂNCIA", pa, AMARELO_VIVO, t - M["ambulancia"], tam=70)
    elif t < M["decide"]:
        if t >= M["amb2"]:
            rot("AMBULÂNCIA", pa, AMARELO_VIVO, t - M["amb2"], tam=74)
        if t >= M["vermelho2"]:
            rot("VERMELHO", pz, VERMELHO, t - M["vermelho2"], tam=84, dy=0)
    elif t < M["pelo"]:
        titulo(img, [[("AVANÇA", AMARELO_VIVO)], [("OU NÃO AVANÇA?", BRANCO)] if t >= M["nao"] - 0.2 else [(" ", BRANCO)]],
               130, t - M["decide"], tam=118)
    elif t < M["pior"]:
        if t < M["mas"]:
            colar_animado(img, CARDS["prior"], W / 2, 120, t - M["prioridade"] + 0.3)
            colar_animado(img, CARDS["prior2"], W / 2, 250, t - M["prioridade"])
        elif t < M["avancou"]:
            colar_animado(img, CARDS["excecao"], W / 2, 120, t - M["excecao"] + 0.3)
            rot("VERMELHO", ps, VERMELHO, t - M["mas"], tam=70, dy=-40)
        elif t < M["da"]:
            colar_animado(img, CARDS["grav"], W / 2, 120, t - M["avancou"])
            colar_animado(img, CARDS["grav2"], W / 2, 250, t - M["avancou"] - 0.3)
        else:
            colar_animado(img, CARDS["recurso"], W / 2, 120, t - M["recorrer"] + 0.2)
            if t >= M["mas2"]:
                colar_animado(img, CARDS["recurso2"], W / 2, 250, t - M["mas2"])
    elif t < M["entao"]:
        if t < t_hit2:
            rot("VOCÊ", pc, VERMELHO, t - M["entra"] + 0.2)
        else:
            colar_animado(img, CARDS["paciente"], W / 2, 120, t - t_hit2)
    elif t < M["a_amb"]:
        if t < M["invadir"] - 0.3:
            colar_animado(img, CARDS["seg"], W / 2, 120, t - M["seguranca"] + 0.4)
        elif t < M["se_tiver"]:
            colar_animado(img, CARDS["invadir"], W / 2, 120, t - M["invadir"] + 0.3)
        elif t < M["se_nao"]:
            colar_animado(img, CARDS["encosta"], W / 2, 120, t - M["se_tiver"])
            rot("AMBULÂNCIA", pa, AMARELO_VIVO, t - M["se_tiver"] - 0.6, tam=64)
        else:
            colar_animado(img, CARDS["parado"], W / 2, 120, t - M["se_nao"])
    elif t < M["porque"]:
        colar_animado(img, CARDS["espera"], W / 2, 120, t - M["a_amb"])
        if t >= M["abrir"] and nome == "semaforo":
            rot("VERDE", ps, VERDE, t - M["abrir"], tam=80, dy=-40)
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
    tr.add(0, sfx.sirene(M["cruzamento"] + 0.2), 0.22)          # gancho: sirene chegando
    tr.add(M["amb2"] - 0.3, sfx.sirene(2.4), 0.2)
    tr.add(M["buzinando"], sfx.buzina_carro(0.35), 0.25)
    tr.add(M["buzinando"] + 0.5, sfx.buzina_carro(0.35), 0.25)
    tr.add(M["paciente"] - 0.45, sfx.freada(0.5), 0.5)
    tr.add(M["paciente"], sfx.batida(), 1.4)
    tr.add(M["a_amb"], sfx.sirene(M["porque"] - M["a_amb"]), 0.18)
    tr.add(DUR - 1.6, sfx.sirene(1.6), 0.15)                    # emenda com a sirene do começo
    pops = [M["vermelho"], M["ambulancia"], M["amb2"], M["vermelho2"], M["prioridade"] - 0.3, M["excecao"] - 0.3, M["avancou"],
            M["recorrer"] - 0.2, M["mas2"], M["seguranca"] - 0.4, M["invadir"] - 0.3, M["se_tiver"], M["se_nao"], M["a_amb"]]
    for i, p in enumerate(pops):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.35)
    tr.add(M["avancou"], sfx.errado(), 0.4)
    tr.add(M["se_tiver"], sfx.certo(), 0.4)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    so = sys.argv[1:] and sys.argv[1] == "preview"
    if so:
        ts = [float(x) for x in os.environ.get("TS", "0.3 1.5 2.3 3.2 4 5 6.5 8.3 9.8 11 12.5 13.5 15.5 17.8 20 22.5 25 28.5 31 33 35.5 37.3 38.2 40 43 45 47 49 50.4 52.5").split()]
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
