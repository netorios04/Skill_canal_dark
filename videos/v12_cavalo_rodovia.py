#!/usr/bin/env python3
"""Vídeo "Um cavalo apareceu no meio da rodovia, de noite, e você bateu: quem paga?".
Rodovia rural de noite (mundo 'rural' + modo noite do cena.html), cerca de pasto dos dois lados; o cavalo atravessa
da direita pra esquerda e o carro (80 km/h) não consegue parar. A batida congela no contato (flash).
Narração: audios/v12_narracao.mp3 (o vídeo corta em "...a pergunta volta:", o começo fecha o loop).
Uso: python3 v12_cavalo_rodovia.py [preview]   (TS="1 2 3" escolhe os tempos; SO_AUDIO=1 só mixa o áudio)"""
import os, sys, json, math, subprocess, re
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor"))
import motor
from motor import (ease, lerp, cartao, colar_animado, palavra_grande, rotulo, titulo, palavra_em, alinhar_roteiro,
                   AMARELO, PRETO, BRANCO, VERDE, VERMELHO, AZUL_VIVO, AMARELO_VIVO, F_XBOLD, W, H, FPS)
from PIL import Image, ImageOps

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v12_cavalo_rodovia.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v12_narracao.mp3")
PAL_TODO = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v12_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
_ifim = [i for i, p in enumerate(PAL_TODO) if _n(p[0]) == "volta"][0]       # "...só sobra a pergunta:" -> o loop corta aqui
PAL = PAL_TODO[:_ifim + 1]
DUR = PAL[-1][2] + 0.12
TMP = os.path.join(AQUI, "_tmp_v12"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "12_cavalo_rodovia.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


def T_seq(a, b):
    return next(PAL[i][1] for i in range(len(PAL) - 1) if _n(PAL[i][0]) == a and _n(PAL[i + 1][0]) == b)


M = {
    "cavalo": T("cavalo"), "noite": T("noite"), "bateu": T("bateu"), "quem": T("Quem"), "voce1": T("você"), "estrada": T("Estrada"),
    "limite": T("limite"), "nada": T("nada"), "farol": T("farol"), "cavalo2": T("cavalo", 2), "nao": T("Não"),
    "decide": T("Decide"), "quem2": T("Quem", 2), "voce4": T("Você", 4), "dono1": T("dono"), "dono2": T("dono", 2),
    "codigo": T("código"), "cuida": T("cuida"), "pedagio": T("pedágio"), "concessionaria": T("concessionária"),
    "fiscalizar": T("fiscalizar"), "mas": T("Mas"), "acima": T("acima"), "dividida": T("dividida"), "entao": T("Então"),
    "nao2": T("não", 2), "liga": T("Liga"), "policia": T("polícia"), "fotografa": T("fotografa"), "animal3": T("animal", 3),
    "local": T("local"), "carro": T("carro"), "isso": T("Isso"), "tira": T("tira"), "porque": T("Porque"),
}
M["E"] = T_seq("e", "se")
M["E2"] = T_seq("e", "de")

# ------------------------------------------------------------------ física (r = tempo local do acidente)
V0, ACEL, VC = 22.2, 8.0, 10.0                     # 80 km/h, freada forte, velocidade no contato
R_HIT = 3.0
TB = R_HIT - (V0 - VC) / ACEL
D_BR = (V0 ** 2 - VC ** 2) / (2 * ACEL)
ZH = 2.6                                            # centro do carro no contato (cavalo atravessando em z=0)
LD = 1.8
XCAV_HIT, VCAV = 1.5, 2.3
H0 = M["bateu"] - R_HIT                             # gancho: r = t - H0
XACOST = 5.0                                        # carro parado no acostamento


def zcar(r):
    r = min(r, R_HIT)
    if r <= TB:
        return ZH + D_BR + V0 * (TB - r)
    u = r - TB
    return ZH + D_BR - (V0 * u - ACEL * u * u / 2)


def cavalo(r):
    rr = min(r, R_HIT)
    x = XCAV_HIT + VCAV * (R_HIT - rr)
    parado = x > 9.0
    return {"x": min(x, 9.0), "z": 0.0, "yaw": math.pi / 2, "anda": 0 if parado else 1, "fase": rr * 7.0}


def acidente(r):
    zc = zcar(r)
    car = {"x": LD, "z": zc, "conv": True, "farol": True, "freio": r >= TB}
    fr = {"x": LD, "z0": zcar(TB) - 1.35, "z1": zc - 1.35} if r > TB else None
    return car, [cavalo(r)], fr


def mapa(t, pts):
    for (t0, r0), (t1, r1) in zip(pts, pts[1:]):
        if t <= t1:
            return r0 + (r1 - r0) * (t - t0) / (t1 - t0)
    return pts[-1][1]


REPLAY = [(M["estrada"], -4.0), (M["cavalo2"], 1.3), (M["nao"], TB), (M["nao"] + 1.0, R_HIT)]
PASTO = [(13.0, -14, 0.5), (16.5, 9, -2.2), (12.5, 30, 2.9), (-14.0, -40, 1.1), (15.0, -70, 0.2), (-13.0, 22, -1.0)]


def pastando(t, z0):
    """cavalos do pasto atrás da cerca, parados"""
    return [{"x": x, "z": z0 + z, "yaw": yaw, "anda": 0} for x, z, yaw in PASTO]


def estado(t):
    car, cavs, fr, extra, zona, noite = None, [], None, {}, None, True
    pisca = None
    if t < M["estrada"]:                                          # gancho
        car, cavs, fr = acidente(t - H0)
    elif t < M["decide"]:                                         # replay
        car, cavs, fr = acidente(mapa(t, REPLAY))
    elif t < M["dono2"]:                                          # congelado no contato
        car, cavs, fr = acidente(R_HIT)
    elif t < M["E"]:                                              # o dono: atrás da cerca
        car = {"x": XACOST, "z": -8.0, "conv": True, "farol": True}
        cavs = [{"x": 7.0, "z": -1.5, "yaw": 2.6, "anda": 0}]
        extra["peds"] = [{"x": 11.2, "z": -3.0, "yaw": math.pi / 2 + 0.3, "olha": 0.3}]
    elif t < M["mas"]:                                            # rodovia com pedágio
        u = t - M["E"]
        car = {"x": LD, "z": -150 - 20.0 * u, "conv": True, "farol": True}
        extra["pedagio"] = {"z": -215.0}
        cavs = pastando(t, -190)
    elif t < M["entao"]:                                          # acima da velocidade
        u = t - M["mas"]
        car = {"x": LD, "z": 150 - 33.0 * u, "conv": True, "farol": True}
        cavs = pastando(t, 60)
    elif t < M["liga"]:                                           # parado no meio da pista: perigo
        car = {"x": LD, "z": -8.0, "conv": True, "farol": True, "freio": True}
        cavs = [{"x": 7.0, "z": -1.5, "yaw": 2.6, "anda": 0}]
        u = t - M["entao"]
        extra["trucks"] = {"azul": {"x": -LD, "z": 75 - 24.0 * u, "yaw": 0, "farol": True}}
        if t >= M["nao2"]:
            zona = {"x": LD, "z": -8.0, "w": 3.4, "d": 6.0, "op": 0.3 * ease(min(1, (t - M["nao2"]) / 0.3))}
    elif t < M["porque"] and t < M["E2"]:                         # acostamento, pisca, fotos
        k = ease(min(1.0, (t - M["liga"]) / 0.8))
        car = {"x": lerp(LD, XACOST, k), "z": -8.0 - 1.5 * k, "conv": True, "farol": True,
               "pisca": "alerta", "on": int(t * 3.0) % 2 == 0}
        cavs = [{"x": 7.0, "z": -1.5, "yaw": 2.6, "anda": 0}]
    elif t < M["porque"]:                                         # de noite, pasto do lado: tira o pé
        u = t - M["E2"]
        car = {"x": LD, "z": 40 - 14.0 * u, "conv": True, "farol": True}
        cavs = pastando(t, 30)
    else:                                                         # volta pro gancho
        car, cavs, fr = acidente(t - DUR - H0)
    cam = {"fov": 42, **camera(t, car, cavs)}
    st = {"mundo": "rural", "noite": noite, "truck": None, "rig": None, "onc": None, "arrow": None, "zona": zona, "xis": None,
          "pick": None, "tri": None, "trucks": {}, "placa": None, "fimFaixa": None, "moto": None, "fum": None, "tubo": None,
          "car": car, "peds": [], "cavalos": cavs, "freada": fr, "cars": [], "cam": cam, "pedagio": None}
    st.update(extra)
    pc = [car["x"], 2.4, car["z"]]
    pv = [cavs[0]["x"], 3.2, cavs[0]["z"]] if cavs else [0, -50, 9e3]
    pd = [st["peds"][0]["x"], 2.4, st["peds"][0]["z"]] if st["peds"] else [0, -50, 9e3]
    pg = [0, 7.2, st["pedagio"]["z"]] if st["pedagio"] else [0, -50, 9e3]
    st["proj"] = [pc, pv, pd, pg]
    return st


CORTES_CAM = sorted([
    (0, "tras"), (M["cavalo"] + 0.35, "farol"), (M["noite"], "lado_baixo"), (H0 + TB, "pov"), (M["bateu"] - 0.25, "lado_cav"),
    (M["quem"], "orbita"),
    (M["estrada"], "drone"), (M["limite"] - 0.2, "tras"), (M["nada"], "pov"), (M["cavalo2"], "lado_cav"), (M["nao"], "frente_baixa"),
    (M["decide"], "orbita"), (M["quem2"], "alto_lado"),
    (M["dono2"], "dono"), (M["codigo"], "cerca"), (M["cuida"], "dono"),
    (M["E"], "drone_ped"), (M["concessionaria"], "ped_perto"), (M["fiscalizar"], "drone_ped"),
    (M["mas"], "veloz"), (M["acima"] + 0.6, "tras_veloz"),
    (M["entao"], "alto_tras"), (M["nao2"], "caminhao"),
    (M["liga"], "pisca"), (M["policia"], "alto_lado2"), (M["fotografa"], "foto_cav"), (M["local"], "drone2"),
    (M["carro"], "foto_car"), (M["isso"], "orbita2"),
    (M["E2"], "pasto"), (M["tira"], "tras_lento"),
    (M["porque"], "tras")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["estrada"], M["decide"], M["dono2"], M["E"], M["mas"], M["entao"], M["liga"], M["E2"]]


def camera(t, car, cavs):
    c0, nome = [(c, n) for c, n in CORTES_CAM if c <= t][-1]
    lt = t - c0
    cx, cz = car["x"], car["z"]
    hx, hz = (cavs[0]["x"], cavs[0]["z"]) if cavs else (5.0, 0.0)
    if nome == "tras":                              # atrás do carro, vendo o farol na estrada
        return {"x": cx - 1.0, "y": 3.2, "z": cz + 8.5, "lx": cx, "ly": 1.0, "lz": cz - 22}
    if nome == "farol":                             # perto do chão, o cavalo entrando no farol
        return {"x": cx - 2.2, "y": 1.4, "z": cz - 3.0, "lx": 4.0, "ly": 1.4, "lz": 0.0}
    if nome == "lado_baixo":
        return {"x": -3.2, "y": 1.3, "z": cz - 1.5, "lx": cx, "ly": 1.0, "lz": cz - 6}
    if nome == "pov":                               # olhar do motorista
        return {"x": cx - 0.4, "y": 2.15, "z": cz - 0.3, "lx": cx + 0.2, "ly": 1.2, "lz": cz - 25, "pov": True}
    if nome == "lado_cav":                          # do outro lado da pista, cavalo e carro
        return {"x": -6.0, "y": 2.0, "z": -5.0, "lx": 2.4, "ly": 1.3, "lz": 2.0}
    if nome == "frente_baixa":
        return {"x": -0.4, "y": 1.2, "z": -7.5 + 0.3 * lt, "lx": 2.2, "ly": 1.3, "lz": 2.0}
    if nome == "orbita":
        a = -0.9 + 0.16 * lt
        return {"x": 2.0 + 10 * math.sin(a), "y": 5.0, "z": 1.5 + 10 * math.cos(a), "lx": 2.0, "ly": 1.0, "lz": 1.0}
    if nome == "drone":
        return {"x": -9.0, "y": 20 - 0.8 * lt, "z": cz + 22, "lx": 1.5, "ly": 0, "lz": cz - 8}
    if nome == "alto_lado":
        return {"x": -7.5, "y": 6.0, "z": 7.5, "lx": 2.0, "ly": 0.8, "lz": 0.0}
    if nome == "dono":                              # dono atrás da cerca, cavalo do outro lado
        return {"x": 4.6, "y": 2.3, "z": 4.0 + 0.2 * lt, "lx": 9.6, "ly": 1.4, "lz": -2.8, "fov": 50}
    if nome == "cerca":
        return {"x": 15.0, "y": 2.2, "z": -8.0, "lx": 10.6, "ly": 1.5, "lz": -2.5}
    if nome == "drone_ped":
        return {"x": -10, "y": 16 - 0.5 * lt, "z": cz + 24, "lx": 0, "ly": 2, "lz": cz - 30}
    if nome == "ped_perto":
        return {"x": 2.7, "y": 6.5, "z": -248.0, "lx": 1.8, "ly": 1.5, "lz": -205.0}
    if nome == "veloz":
        return {"x": -6.5, "y": 2.6, "z": cz - 8.0, "lx": cx, "ly": 0.9, "lz": cz + 1.0}
    if nome == "tras_veloz":
        return {"x": cx - 0.8, "y": 2.6, "z": cz + 7.0, "lx": cx, "ly": 1.0, "lz": cz - 25}
    if nome == "alto_tras":
        return {"x": cx - 2.5, "y": 6.5, "z": cz + 13, "lx": cx, "ly": 0.6, "lz": cz - 4}
    if nome == "caminhao":                          # caminhão vindo atrás do carro parado
        return {"x": cx + 4.5, "y": 4.2, "z": cz - 14.0, "lx": -0.5, "ly": 1.2, "lz": cz + 12}
    if nome == "pisca":
        return {"x": cx - 4.5, "y": 2.8, "z": cz + 9.0, "lx": cx, "ly": 0.9, "lz": cz - 1}
    if nome == "alto_lado2":
        return {"x": -6.0, "y": 7.0, "z": cz + 8.0, "lx": cx - 1.0, "ly": 0.5, "lz": cz - 1.0}
    if nome == "foto_cav":                          # "foto" do animal
        return {"x": hx + 4.2, "y": 2.2, "z": hz - 3.0, "lx": hx, "ly": 1.6, "lz": hz}
    if nome == "drone2":
        return {"x": -10.0, "y": 14.0, "z": cz + 14, "lx": 0.0, "ly": 0, "lz": cz - 2}
    if nome == "foto_car":
        return {"x": cx - 3.8, "y": 2.3, "z": cz + 5.5, "lx": cx, "ly": 1.0, "lz": cz}
    if nome == "orbita2":
        a = 2.2 + 0.18 * lt
        return {"x": cx + 9 * math.sin(a), "y": 4.5, "z": cz + 9 * math.cos(a), "lx": cx, "ly": 0.9, "lz": cz}
    if nome == "pasto":                             # carro passando com o pasto do lado
        return {"x": 13.5, "y": 2.6, "z": cz - 7.0, "lx": 2.0, "ly": 1.0, "lz": cz + 2}
    if nome == "tras_lento":
        return {"x": cx - 0.6, "y": 3.4, "z": cz + 9.0, "lx": cx + 1.5, "ly": 1.0, "lz": cz - 20}
    raise ValueError(nome)


# ------------------------------------------------------------------ sobreposições
CARDS = {
    "dono": cartao(["O DONO DO ANIMAL PAGA"], fundo=VERDE, cor_txt=BRANCO, tam=60),
    "art936": cartao(["CÓDIGO CIVIL, ART. 936"], fundo=PRETO, cor_txt=BRANCO, tam=44, pad=22, fonte=F_XBOLD),
    "pedagio": cartao(["TEM PEDÁGIO?"], fundo=AZUL_VIVO, cor_txt=BRANCO, tam=64),
    "conc": cartao(["A CONCESSIONÁRIA", "TAMBÉM PODE PAGAR"], fundo=AZUL_VIVO, cor_txt=BRANCO, tam=58),
    "fisc": cartao(["ELA TEM QUE FISCALIZAR A PISTA"], fundo=PRETO, cor_txt=BRANCO, tam=42, pad=22, fonte=F_XBOLD),
    "veloz": cartao(["ACIMA DA VELOCIDADE?", "CONTA DIVIDIDA"], fundo=VERMELHO, cor_txt=BRANCO, tam=58),
    "meio": cartao(["NÃO FICA PARADO", "NO MEIO DA PISTA"], fundo=VERMELHO, cor_txt=BRANCO, tam=60),
    "pisca": cartao(["LIGA O PISCA-ALERTA"], fundo=AMARELO, cor_txt=PRETO, tam=60),
    "prf": cartao(["POLÍCIA RODOVIÁRIA: 191"], fundo=PRETO, cor_txt=BRANCO, tam=46, pad=24, fonte=F_XBOLD),
    "foto": cartao(["FOTOGRAFA TUDO"], fundo=BRANCO, cor_txt=PRETO, tam=64),
    "prova": cartao(["ISSO VIRA PROVA"], fundo=VERDE, cor_txt=BRANCO, tam=64),
    "pe": cartao(["DE NOITE, COM PASTO DO LADO:", "TIRA O PÉ"], fundo=VERDE, cor_txt=BRANCO, tam=52),
}
CORES = {"cavalo": AMARELO_VIVO, "você": VERMELHO, "noite": AZUL_VIVO, "dono": VERDE, "animal": AMARELO_VIVO, "pedágio": AZUL_VIVO,
         "concessionária": AZUL_VIVO, "velocidade": VERMELHO, "dividida": AMARELO_VIVO, "parado": VERMELHO, "piscalerta": AMARELO_VIVO,
         "alerta": AMARELO_VIVO, "polícia": AZUL_VIVO, "prova": VERDE, "tira": VERDE, "pé": VERDE, "bateu": VERMELHO, "farol": AMARELO_VIVO}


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


FLASHES = None


def sobrepor(img, t, proj):
    def rot(txt, p, cor, dt, tam=80, dy=-50):
        x, y = p[0], p[1] + dy
        if 380 < y < 1300 and 60 < x < W - 60:
            _rotulo(img, txt, x, y, cor, dt, tam=tam)

    img, z = punch(img, t)
    P = [(W / 2 + (p[0] - W / 2) * z, H / 2 + (p[1] - H / 2) * z) if p[2] else (-999, -999) for p in proj]
    pc, pv, pd, pg = P
    fotos = (M["animal3"], M["local"], M["carro"])
    for t0, dur, alfa in ((M["bateu"], 0.35, 0.85), (M["nao"] + 1.0, 0.35, 0.85), (M["mas"], 0.18, 0.4)) + tuple((f, 0.22, 0.9) for f in fotos):
        if t0 <= t < t0 + dur:
            img = Image.blend(img, Image.new("RGB", img.size, (255, 255, 255)), alfa * (1 - (t - t0) / dur))

    def quem(t0, tv, td):
        l2 = []
        if t >= tv: l2.append(("VOCÊ", VERMELHO))
        if t >= td: l2.append(("OU O DONO?", VERDE))
        titulo(img, [[("QUEM PAGA?", BRANCO)], l2 or [(" ", BRANCO)]], 130, t - t0, tam=124)

    if t < M["estrada"]:
        if t >= M["quem"]:
            titulo(img, [[("QUEM PAGA?", BRANCO)]], 130, t - M["quem"], tam=124)
        if M["cavalo"] + 0.35 <= t < M["bateu"]:
            rot("CAVALO", pv, AMARELO_VIVO, t - M["cavalo"] - 0.35, tam=74)
        if t < M["cavalo"] + 0.35 or t >= M["quem"]:
            rot("VOCÊ", pc, VERMELHO, t - (M["quem"] if t >= M["quem"] else 0.1), tam=74)
    elif t < M["decide"]:
        if M["limite"] - 0.2 <= t < M["nada"]:
            rot("80 KM/H", pc, BRANCO, t - M["limite"] + 0.2, tam=84)
        if t >= M["cavalo2"]:
            rot("CAVALO", pv, AMARELO_VIVO, t - M["cavalo2"], tam=74)
    elif t < M["dono2"]:
        if t >= M["quem2"]:
            quem(M["quem2"], M["voce4"], M["dono1"])
        rot("VOCÊ", pc, VERMELHO, t - M["decide"] - 0.2)
        rot("CAVALO", pv, AMARELO_VIVO, t - M["decide"] - 0.4, tam=70)
    elif t < M["E"]:
        colar_animado(img, CARDS["dono"], W / 2, 120, t - M["dono2"])
        if t >= M["codigo"]:
            colar_animado(img, CARDS["art936"], W / 2, 250, t - M["codigo"])
        rot("DONO", pd, VERDE, t - M["dono2"] - 0.2, tam=74)
        rot("CAVALO", pv, AMARELO_VIVO, t - M["dono2"] - 0.4, tam=66)
    elif t < M["mas"]:
        if t < M["concessionaria"]:
            colar_animado(img, CARDS["pedagio"], W / 2, 120, t - M["pedagio"] + 0.3)
        else:
            colar_animado(img, CARDS["conc"], W / 2, 120, t - M["concessionaria"])
            if t >= M["fiscalizar"] - 0.3:
                colar_animado(img, CARDS["fisc"], W / 2, 330, t - M["fiscalizar"] + 0.3)
    elif t < M["entao"]:
        if t >= M["acima"]:
            colar_animado(img, CARDS["veloz"], W / 2, 120, t - M["acima"])
        rot("120 KM/H", pc, VERMELHO, t - M["mas"] - 0.2, tam=84)
    elif t < M["liga"]:
        if t >= M["nao2"]:
            colar_animado(img, CARDS["meio"], W / 2, 120, t - M["nao2"])
        rot("VOCÊ", pc, VERMELHO, t - M["entao"])
    elif t < M["E2"]:
        if t < M["fotografa"]:
            colar_animado(img, CARDS["pisca"], W / 2, 120, t - M["liga"])
            if t >= M["policia"]:
                colar_animado(img, CARDS["prf"], W / 2, 250, t - M["policia"])
        elif t < M["isso"]:
            colar_animado(img, CARDS["foto"], W / 2, 120, t - M["fotografa"])
            for txt, t0, p in (("ANIMAL", M["animal3"], pv), ("LOCAL", M["local"], None), ("CARRO", M["carro"], pc)):
                if t0 <= t < t0 + 0.75 + (0.6 if txt == "CARRO" else 0):
                    if p is None:
                        titulo(img, [[(txt, AMARELO_VIVO)]], 700, t - t0, tam=110)
                    else:
                        rot(txt, p, AMARELO_VIVO, t - t0, tam=84)
        else:
            colar_animado(img, CARDS["prova"], W / 2, 120, t - M["isso"])
    elif t < M["porque"]:
        if t >= M["tira"] - 0.3:
            colar_animado(img, CARDS["pe"], W / 2, 120, t - M["tira"] + 0.3)
    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…"), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
    return img


# ------------------------------------------------------------------ som
def trilha_sfx(ts, estados, caminho):
    import sfx
    tr = sfx.Trilha(DUR)
    tr.add(0, sfx.estrada(DUR + 1), 0.04)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.4)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.12, sfx.whoosh(0.25), 0.18)
    tb = H0 + TB
    tr.add(tb, sfx.freada(M["bateu"] - tb + 0.1), 0.7)
    tr.add(M["bateu"], sfx.batida(0.6), 1.1)
    tr.add(M["nao"], sfx.freada(1.05), 0.6)
    tr.add(M["nao"] + 1.0, sfx.batida(0.6), 1.1)
    tr.add(M["nao2"] + 0.3, sfx.buzina_carro(0.6), 0.3)          # caminhão buzinando pro carro parado
    for f in (M["animal3"], M["local"], M["carro"]):
        tr.add(f, sfx.pop(1400), 0.4)                             # clique da foto
    pops = [M["cavalo"] + 0.35, M["quem"], M["cavalo2"], M["dono2"], M["codigo"], M["pedagio"] - 0.3, M["concessionaria"],
            M["acima"], M["nao2"], M["liga"], M["policia"], M["fotografa"], M["isso"]]
    for i, p in enumerate(pops):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.35)
    tr.add(M["acima"], sfx.errado(), 0.4)
    tr.add(M["isso"], sfx.certo(), 0.4)
    tr.add(M["tira"], sfx.certo(), 0.4)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    so = sys.argv[1:] and sys.argv[1] == "preview"
    if so:
        ts = [float(x) for x in os.environ.get("TS", "0.3 0.9 2.0 2.9 3.6 4.5 5.6 7.0 8.6 9.8 11.6 12.6 13.5 15.5 18 19.5 21.5 24 26 28.5 30 32 34 35.6 37.5 38.6 40 41.0 41.7 42.5 43.5 44.5 46.0 47.0 48.0 49.0").split()]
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
