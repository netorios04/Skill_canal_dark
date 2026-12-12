#!/usr/bin/env python3
"""Vídeo "Ele saiu do nada, fora da faixa, e você pegou o pedestre: quem paga?".
Avenida urbana (mundo 'av' do cena.html); você (conversível vermelho) na faixa da direita, carros estacionados
à direita e um pedestre que sai entre dois deles, no meio da quadra; a faixa de pedestre fica 40 m à frente.
A batida nunca é mostrada: tudo congela no instante do contato (flash).
Narração: audios/v10_narracao.mp3 (gravada com a pergunta do loop completa; o vídeo corta em "...só sobra a pergunta:").
Uso: python3 v10_pedestre.py [preview]   (TS="1 2 3" escolhe os tempos; SO_AUDIO=1 só mixa o áudio)"""
import os, sys, json, math, subprocess, re
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor"))
import motor
from motor import (ease, lerp, cartao, colar_animado, palavra_grande, rotulo, titulo, palavra_em, alinhar_roteiro,
                   AMARELO, PRETO, BRANCO, VERDE, VERMELHO, AZUL_VIVO, AMARELO_VIVO, F_XBOLD, W, H, FPS)
from PIL import Image

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v10_pedestre_fora_faixa.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v10_narracao.mp3")
PAL_TODO = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v10_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
_ifim = [i for i, p in enumerate(PAL_TODO) if _n(p[0]) == "pergunta"][0]       # "...só sobra a pergunta:" -> o loop corta aqui
PAL = PAL_TODO[:_ifim + 1]
DUR = PAL[-1][2] + 0.12
TMP = os.path.join(AQUI, "_tmp_v10"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "10_pedestre_fora_faixa.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


M = {
    "fora": T("fora"), "pegou": T("pegou"), "ped1": T("pedestre"), "quem": T("Quem"), "voce2": T("você", 2), "ele2": T("ele", 2),
    "avenida": T("Avenida"), "cinquenta": T("cinquenta"), "afaixa": T("faixa", 2), "homem": T("homem"), "saindo": T("saindo"),
    "carros": T("carros"), "freia": T("freia"), "mas": T("mas"), "metros": T("metros"), "parar": T("parar"), "nao": T("Não"),
    "decide": T("Decide"), "quem2": T("Quem", 2), "ele3": T("Ele", 3), "voce6": T("você", 6), "errou": T("errou"),
    "com": T("Com"), "metros2": T("metros", 2), "atravessar": T("atravessar"), "sim": T("Sim"), "infracao": T("infração"),
    "mas2": T("Mas", 2), "codigo": T("código"), "maior": T("maior"), "menor": T("menor"), "carro2": T("carro", 2),
    "mesmo": T("mesmo"), "se": T("Se"), "velocidade": T("velocidade"), "celular": T("celular"), "culpa": T("culpa"),
    "dividida": T("dividida"), "entao": T("Então"), "ponto": T("ponto"), "carro3": T("carro", 3), "tira": T("tira"),
    "anda": T("anda"), "faixa4": T("faixa", 4), "porque": T("Porque"),
}
M["E"] = next(PAL[i][1] for i in range(len(PAL) - 1) if _n(PAL[i][0]) == "e" and _n(PAL[i + 1][0]) == "se")

# ------------------------------------------------------------------ física do susto (r = tempo local do acidente)
V0, ACEL, VC = 13.9, 7.0, 6.0                       # 50 km/h, freada forte, velocidade no contato
R_HIT = 3.0
TB = R_HIT - (V0 - VC) / ACEL                       # começo da freada
D_BR = (V0 ** 2 - VC ** 2) / (2 * ACEL)
ZH = 2.35                                           # centro do carro no contato (frente encosta no pedestre em z=0)
LD, ZFAIXA, XPED0 = 1.8, -40.0, 7.0
PARK = [3.1, -3.4, 9.0, -10.0, -16.5, 23.0, 29.5, -23.0, -29.5]   # estacionados (x=4.8); buraco em z=0 e no ponto (15,5)
H0 = M["ped1"] - R_HIT                              # gancho: r = t - H0


def zcar(r):
    r = min(r, R_HIT)
    if r <= TB:
        return ZH + D_BR + V0 * (TB - r)
    u = r - TB
    return ZH + D_BR - (V0 * u - ACEL * u * u / 2)


def pedestre(r):
    if r < -0.3:                                    # vem andando pela calçada
        return {"x": XPED0, "z": 1.4 * (-0.3 - r), "yaw": 0.0, "anda": 1, "fase": r * 5.6}
    if r < 0:                                       # vira pra rua
        return {"x": XPED0, "z": 0.0, "yaw": (math.pi / 2) * ease((r + 0.3) / 0.3), "anda": 0.3, "fase": r * 5.6}
    rr = min(r, R_HIT)
    k = ease(max(0.0, min(1.0, (rr - (R_HIT - 0.45)) / 0.35)))
    return {"x": XPED0 - 1.45 * rr, "z": 0.0, "yaw": math.pi / 2, "anda": 1 - k, "fase": rr * 5.6, "susto": k, "olha": 1.0 * k}


def acidente(r):
    zc = zcar(r)
    car = {"x": LD, "z": zc, "conv": True, "freio": r >= TB}
    fr = {"x": LD, "z0": zcar(TB) - 1.35, "z1": zc - 1.35} if r > TB else None
    return car, [pedestre(r)], fr


def mapa(t, pts):
    for (t0, r0), (t1, r1) in zip(pts, pts[1:]):
        if t <= t1:
            return r0 + (r1 - r0) * (t - t0) / (t1 - t0)
    return pts[-1][1]


REPLAY = [(M["avenida"], -6.0), (M["homem"], 0.0), (M["freia"], TB), (M["nao"], R_HIT)]


def trafego(t):
    """estacionados + contramão andando"""
    cs = [{"x": 4.8, "z": z, "yaw": 0} for z in PARK]
    for i, b in enumerate((0, 37, 81, 120, 168, 205, 251)):
        x = -8.4 if i % 2 else -12.0
        cs.append({"x": x, "z": (b + 12.5 * t) % 330 - 200, "yaw": math.pi})
    return cs


def lineup():
    """caminhão > carro > moto > pedestre, lado a lado (o maior protege o menor)"""
    return {"trucks": {"azul": {"x": -1.5, "z": -74.0, "yaw": 0}}, "moto": {"x": 3.9, "z": -82.0, "yaw": 0, "roll": 0},
            "car": {"x": 1.5, "z": -80.6, "conv": True}, "peds": [{"x": 5.6, "z": -82.6, "yaw": 0}]}


def estado(t):
    car, peds, fr, extra, cam_r = None, [], None, {}, None
    if t < M["avenida"]:                                          # gancho
        r = t - H0
        car, peds, fr = acidente(r)
    elif t < M["decide"]:                                         # replay em câmera lenta
        r = mapa(t, REPLAY)
        car, peds, fr = acidente(r)
    elif t < M["codigo"] or M["carro2"] <= t < M["se"] or M["culpa"] <= t < M["entao"]:   # congelado
        car, peds, fr = acidente(R_HIT)
    elif t < M["carro2"]:                                         # o maior protege o menor
        extra = lineup()
    elif t < M["celular"]:                                        # acima da velocidade
        u = t - M["se"]
        car = {"x": LD, "z": 70 - 20.0 * u, "conv": True}
    elif t < M["culpa"]:                                          # olhando o celular
        u = t - M["celular"]
        car = {"x": LD, "z": 30 - 8.0 * u, "conv": True, "cel": True}
    elif t < M["E"]:                                              # ponto de ônibus + carro parado: tira o pé
        u = t - M["entao"]
        car = {"x": LD, "z": 34 - 5.5 * u, "conv": True, "freio": u < 0.8}
        peds = [{"x": 7.9, "z": 14.6, "yaw": -math.pi / 2}, {"x": 7.7, "z": 16.7, "yaw": -math.pi / 2, "olha": 0.5}]
    elif t < M["porque"]:                                         # pedestre: anda até a faixa
        u = t - M["E"]
        car = {"x": LD, "z": ZFAIXA + 5.8 + 12 * (1 - ease(min(1, u / 1.6))), "conv": True, "freio": True}
        z0 = ZFAIXA + 1.2
        if u < 0.85:
            p = {"x": XPED0, "z": z0 - 1.4 * u, "yaw": 0.0, "anda": 1, "fase": u * 5.6}
        elif u < 1.15:
            p = {"x": XPED0, "z": ZFAIXA, "yaw": (math.pi / 2) * ease((u - 0.85) / 0.3), "anda": 0.3, "fase": u * 5.6}
        else:
            p = {"x": XPED0 - 1.45 * (u - 1.15), "z": ZFAIXA, "yaw": math.pi / 2, "anda": 1, "fase": u * 5.6}
        peds = [p]
    else:                                                         # volta pro gancho
        car, peds, fr = acidente(t - DUR - H0)
    cam = {"fov": 42, **camera(t, car, peds)}
    st = {"mundo": "av", "truck": None, "rig": None, "onc": None, "arrow": None, "zona": None, "xis": None, "pick": None,
          "tri": None, "trucks": {}, "placa": None, "fimFaixa": None, "moto": None, "fum": None, "tubo": None,
          "car": car, "peds": peds, "freada": fr, "cars": trafego(t), "cam": cam}
    st.update(extra)
    if extra.get("car"):
        car = extra["car"]
    # tubos: distância de parada (30 m) e distância até a faixa (40 m)
    if M["mas"] <= t < M["parar"]:
        z0 = zcar(TB - 1.0) - 2.2
        st["tubo"] = {"pts": [[LD, z0], [LD, z0 - 14], [LD, z0 - 28]], "cor": "#f5b800", "prog": ease((t - M["mas"]) / 2.6), "r": 0.3}
    if M["com"] <= t < M["atravessar"] + 0.3:
        st["tubo"] = {"pts": [[3.0, 0.0], [3.0, -20.0], [3.0, ZFAIXA + 1.7]], "cor": "#22c55e", "prog": ease((t - M["com"]) / 1.0), "r": 0.45}
    pc = [car["x"], 2.4, car["z"]] if car else [0, -50, 9e3]
    pp = [peds[0]["x"], 2.3, peds[0]["z"]] if peds else [0, -50, 9e3]
    st["proj"] = [pc, pp, [2.0, 0.3, ZFAIXA], [LD, 0.5, zcar(TB - 1.0) - 30.2], [7.4, 3.0, 15.5], [4.8, 1.9, 9.0],
                  [-1.5, 3.4, -80.0], [1.5, 1.9, -81.5], [3.9, 2.1, -82.4], [5.6, 2.1, -82.6]]
    return st


CORTES_CAM = sorted([
    (0, "calcada"), (M["fora"], "tras_alto"), (M["pegou"], "frente_baixa"), (M["quem"], "orbita"), (M["voce2"], "lado_carro"),
    (M["ele2"], "ped_perto"), (M["avenida"], "drone"), (M["afaixa"], "olha_faixa"), (M["homem"], "calcada"),
    (M["saindo"], "pov"), (M["freia"], "lado_baixo"), (M["mas"], "topo30"), (M["parar"], "frente_baixa"),
    (M["decide"], "orbita"), (M["quem2"], "alto_lado"), (M["errou"] - 0.3, "ped_perto"), (M["com"], "topo40"),
    (M["sim"], "ped_baixo"), (M["mas2"], "lado_carro"), (M["codigo"], "lineup"), (M["carro2"], "lado_alto"),
    (M["se"], "veloz"), (M["celular"], "ombro"), (M["culpa"], "orbita"), (M["entao"], "tras_alto2"),
    (M["carro3"], "lado_alto2"), (M["E"], "faixa_alto"), (M["porque"], "calcada")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["avenida"], M["decide"], M["mas2"], M["codigo"], M["se"], M["entao"], M["E"]]


def camera(t, car, peds):
    c0, nome = [(c, n) for c, n in CORTES_CAM if c <= t][-1]
    lt = t - c0
    cx, cz = (car["x"], car["z"]) if car else (LD, 0.0)
    px, pz = (peds[0]["x"], peds[0]["z"]) if peds else (XPED0, 0.0)
    if nome == "calcada":                           # atrás do pedestre, na calçada, vendo o carro chegar
        return {"x": 10.6, "y": 2.9, "z": -6.5 + 0.15 * lt, "lx": 3.2, "ly": 1.0, "lz": 9.0}
    if nome == "tras_alto":
        return {"x": 0.6, "y": 6.0, "z": cz + 11.5, "lx": 3.0, "ly": 0.6, "lz": cz - 12}
    if nome == "frente_baixa":
        return {"x": -0.6, "y": 1.15, "z": -7.5 + 0.3 * lt, "lx": 2.4, "ly": 1.1, "lz": 2.0}
    if nome == "orbita":
        a = -0.9 + 0.16 * lt
        return {"x": 2.4 + 10 * math.sin(a), "y": 5.5, "z": 1.0 + 10 * math.cos(a), "lx": 2.4, "ly": 0.8, "lz": 1.0}
    if nome == "lado_carro":
        return {"x": -3.6, "y": 2.2, "z": cz + 1.5 - 0.3 * lt, "lx": cx, "ly": 1.1, "lz": cz - 0.5}
    if nome == "ped_perto":
        return {"x": px - 1.8, "y": 2.1, "z": pz - 5.2 + 0.25 * lt, "lx": px - 0.3, "ly": 1.2, "lz": pz + 0.8}
    if nome == "drone":
        return {"x": -7.0, "y": 21 - 0.8 * lt, "z": cz + 20, "lx": 1.5, "ly": 0, "lz": cz - 5}
    if nome == "olha_faixa":
        return {"x": 1.6, "y": 3.4, "z": cz + 7.5, "lx": 1.6, "ly": 0, "lz": cz - 40}
    if nome == "pov":                               # olhar do motorista
        return {"x": cx - 0.4, "y": 2.15, "z": cz - 0.35, "lx": cx + 0.4, "ly": 1.0, "lz": cz - 25}
    if nome == "lado_baixo":
        return {"x": -2.6, "y": 1.1, "z": cz - 3.0, "lx": cx, "ly": 0.8, "lz": cz + 0.5}
    if nome == "topo30":
        return {"x": 1.4, "y": 48, "z": 16, "lx": 1.4, "ly": 0, "lz": 10.5}
    if nome == "alto_lado":
        return {"x": -6.5, "y": 6.5, "z": 6.5, "lx": 2.4, "ly": 0.6, "lz": 0.5}
    if nome == "topo40":
        return {"x": -2.5, "y": 15 + 0.5 * lt, "z": 13, "lx": 2.5, "ly": 0, "lz": -28}
    if nome == "ped_baixo":
        return {"x": px - 2.4, "y": 0.8, "z": pz - 2.2, "lx": px, "ly": 1.4, "lz": pz}
    if nome == "lineup":
        return {"x": 2.0 + 0.2 * lt, "y": 2.6, "z": -97 + 0.5 * lt, "lx": 2.1, "ly": 1.7, "lz": -80, "fov": 62}
    if nome == "lado_alto":
        return {"x": -5.5, "y": 4.2, "z": -1.0 + 0.4 * lt, "lx": 2.6, "ly": 0.9, "lz": 1.5}
    if nome == "veloz":
        return {"x": -4.0, "y": 2.0, "z": cz - 4.0, "lx": cx, "ly": 0.9, "lz": cz + 1.0}
    if nome == "ombro":                             # por cima do ombro do motorista, vendo o celular
        return {"x": cx + 0.45, "y": 2.5, "z": cz + 1.2, "lx": cx - 0.25, "ly": 1.45, "lz": cz - 0.5}
    if nome == "tras_alto2":
        return {"x": 1.0, "y": 7.0, "z": cz + 12, "lx": 4.0, "ly": 0.5, "lz": cz - 10}
    if nome == "lado_alto2":
        return {"x": -5.5, "y": 6.0, "z": cz + 5, "lx": 4.5, "ly": 0.6, "lz": cz - 3}
    if nome == "faixa_alto":
        return {"x": -3.0 - 0.2 * lt, "y": 5.5, "z": ZFAIXA - 12 + 0.3 * lt, "lx": 4.0, "ly": 0.6, "lz": ZFAIXA + 2, "fov": 58}
    raise ValueError(nome)


# ------------------------------------------------------------------ sobreposições
CARDS = {
    "errou": cartao(["ELE ERROU"], fundo=VERMELHO, cor_txt=BRANCO, tam=64),
    "art69": cartao(["FAIXA A ATÉ 50 M: TEM QUE USAR"], fundo=BRANCO, cor_txt=PRETO, tam=54),
    "art69b": cartao(["CTB, ART. 69"], fundo=PRETO, cor_txt=BRANCO, tam=44, pad=22, fonte=F_XBOLD),
    "infr": cartao(["PEDESTRE TAMBÉM COMETE INFRAÇÃO"], fundo=VERMELHO, cor_txt=BRANCO, tam=50),
    "infrb": cartao(["CTB, ART. 254"], fundo=PRETO, cor_txt=BRANCO, tam=44, pad=22, fonte=F_XBOLD),
    "maior": cartao(["O MAIOR PROTEGE O MENOR"], tam=60),
    "art29": cartao(["CTB, ART. 29, § 2º"], fundo=PRETO, cor_txt=BRANCO, tam=44, pad=22, fonte=F_XBOLD),
    "veloz": cartao(["ACIMA DA VELOCIDADE?"], fundo=VERMELHO, cor_txt=BRANCO, tam=58),
    "cel": cartao(["OLHANDO O CELULAR?"], fundo=VERMELHO, cor_txt=BRANCO, tam=58),
    "culpa": cartao(["A CULPA PODE SER SUA", "(OU DIVIDIDA)"], tam=56),
    "tirape": cartao(["PERTO DE ÔNIBUS E CARRO PARADO:", "TIRA O PÉ"], fundo=VERDE, cor_txt=BRANCO, tam=50),
    "faixa": cartao(["PEDESTRE: ANDA ATÉ A FAIXA"], fundo=VERDE, cor_txt=BRANCO, tam=56),
}
CORES = {"você": VERMELHO, "pedestre": AMARELO_VIVO, "faixa": VERDE, "nada": AMARELO_VIVO, "errou": VERMELHO,
         "infração": VERMELHO, "maior": AMARELO_VIVO, "menor": AMARELO_VIVO, "velocidade": VERMELHO, "celular": VERMELHO,
         "dividida": AMARELO_VIVO, "tira": VERDE, "pé": VERDE, "trinta": AMARELO_VIVO, "cinquenta": AMARELO_VIVO, "não": VERMELHO}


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
    def rot(txt, p, cor, dt, tam=80, dy=-50):
        x, y = p[0], p[1] + dy
        if 380 < y < 1300 and 60 < x < W - 60:
            _rotulo(img, txt, x, y, cor, dt, tam=tam)

    img, z = punch(img, t)
    P = [(W / 2 + (p[0] - W / 2) * z, H / 2 + (p[1] - H / 2) * z) if p[2] else (-999, -999) for p in proj]
    pc, pp, pfx, p30, pbus, ppark, lt, lc, lm, lpd = P
    for t0, dur, alfa in ((M["ped1"], 0.35, 0.8), (M["nao"], 0.35, 0.8), (M["mas2"], 0.18, 0.5)):
        if t0 <= t < t0 + dur:
            img = Image.blend(img, Image.new("RGB", img.size, (255, 255, 255)), alfa * (1 - (t - t0) / dur))

    def quem(t0, tv, te, l1="QUEM PAGA?", l2b="OU ELE?"):
        l2 = []
        if t >= tv: l2.append(("VOCÊ", VERMELHO))
        if t >= te: l2.append((l2b, AMARELO_VIVO))
        titulo(img, [[(l1, BRANCO)], l2 or [(" ", BRANCO)]], 130, t - t0, tam=124)

    if t < M["avenida"]:
        quem(0, M["voce2"], M["ele2"])
        if t < M["pegou"]:
            rot("FORA DA FAIXA!" if t >= M["fora"] else "PEDESTRE", pp, VERMELHO if t >= M["fora"] else AMARELO_VIVO,
                t - (M["fora"] if t >= M["fora"] else 0.1), tam=74)
        if t >= M["voce2"]:
            rot("VOCÊ", pc, VERMELHO, t - M["voce2"])
        if t >= M["ele2"]:
            rot("ELE", pp, AMARELO_VIVO, t - M["ele2"])
    elif t < M["decide"]:
        if M["cinquenta"] <= t < M["afaixa"]:
            rot("50 KM/H", pc, BRANCO, t - M["cinquenta"], tam=84)
        if M["afaixa"] <= t < M["homem"]:
            rot("FAIXA", pfx, VERDE, t - M["afaixa"], tam=90, dy=-30)
        if M["homem"] <= t < M["freia"]:
            rot("PEDESTRE", pp, AMARELO_VIVO, t - M["homem"])
        if t >= M["freia"]:
            titulo(img, [[("CÂMERA LENTA", BRANCO)]], 150, t - M["freia"], tam=64)
        if M["mas"] <= t < M["parar"] + 0.2:
            if t >= M["metros"] - 0.2:
                rot("30 METROS", p30, AMARELO_VIVO, t - M["metros"] + 0.2, tam=84, dy=-20)
            rot("PEDESTRE", pp, AMARELO_VIVO, t - M["mas"], tam=64, dy=-20)
    elif t < M["errou"] - 0.3:
        quem(M["quem2"], M["voce6"], M["ele3"], "QUEM TÁ ERRADO?", "OU ELE?") if t >= M["quem2"] else None
        if t >= M["ele3"]:
            rot("ELE", pp, AMARELO_VIVO, t - M["ele3"])
        if t >= M["voce6"]:
            rot("VOCÊ", pc, VERMELHO, t - M["voce6"])
    elif t < M["mas2"]:
        if t < M["com"]:
            colar_animado(img, CARDS["errou"], W / 2, 120, t - M["errou"] + 0.3)
        elif t < M["sim"]:
            colar_animado(img, CARDS["art69"], W / 2, 120, t - M["com"])
            colar_animado(img, CARDS["art69b"], W / 2, 250, t - M["com"] - 0.3)
            if t >= M["metros2"]:
                rot("40 M", ((pp[0] + pfx[0]) / 2, (pp[1] + pfx[1]) / 2), VERDE, t - M["metros2"], tam=90, dy=0)
            rot("FAIXA", pfx, VERDE, t - M["com"] - 0.2, tam=80, dy=-20)
        else:
            colar_animado(img, CARDS["infr"], W / 2, 120, t - M["sim"])
            colar_animado(img, CARDS["infrb"], W / 2, 250, t - M["sim"] - 0.3)
    elif t < M["se"]:
        if t < M["codigo"]:
            rot("VOCÊ", pc, VERMELHO, t - M["mas2"])
        elif t < M["carro2"]:
            colar_animado(img, CARDS["maior"], W / 2, 120, t - M["maior"] + 0.2)
            for i, (txt, p, dy) in enumerate((("CAMINHÃO", lt, -30), ("CARRO", lc, -30), ("MOTO", lm, 170), ("PEDESTRE", lpd, -40))):
                tt0 = M["codigo"] + 0.1 + i * 0.45
                if t >= tt0:
                    rot(txt, p, AMARELO_VIVO if i == 3 else BRANCO, t - tt0, tam=52, dy=dy)
        else:
            colar_animado(img, CARDS["art29"], W / 2, 120, t - M["carro2"])
            rot("VOCÊ", pc, VERMELHO, t - M["carro2"] - 0.2)
            if t >= M["mesmo"]:
                rot("PEDESTRE", pp, AMARELO_VIVO, t - M["mesmo"])
    elif t < M["entao"]:
        if t < M["celular"]:
            colar_animado(img, CARDS["veloz"], W / 2, 120, t - M["se"])
            rot("70 KM/H", pc, VERMELHO, t - M["velocidade"] + 0.2, tam=84)
        elif t < M["culpa"]:
            colar_animado(img, CARDS["cel"], W / 2, 120, t - M["celular"] + 0.2)
        else:
            colar_animado(img, CARDS["culpa"], W / 2, 120, t - M["culpa"])
            rot("VOCÊ", pc, VERMELHO, t - M["culpa"] - 0.2)
            rot("PEDESTRE", pp, AMARELO_VIVO, t - M["culpa"] - 0.4)
    elif t < M["E"]:
        if t >= M["ponto"]:
            rot("PONTO DE ÔNIBUS", pbus, AZUL_VIVO, t - M["ponto"], tam=64, dy=-30)
        if t >= M["carro3"]:
            rot("CARRO PARADO", ppark, BRANCO, t - M["carro3"], tam=64, dy=-30)
        if t >= M["tira"]:
            colar_animado(img, CARDS["tirape"], W / 2, 120, t - M["tira"])
    elif t < M["porque"]:
        if t >= M["anda"]:
            colar_animado(img, CARDS["faixa"], W / 2, 120, t - M["anda"])
        rot("FAIXA", pfx, VERDE, t - M["E"] - 0.3, tam=80, dy=-20)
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
    tb_gancho = H0 + TB
    tr.add(tb_gancho - 0.5, sfx.buzina_carro(0.45), 0.25)
    tr.add(tb_gancho, sfx.freada(M["ped1"] - tb_gancho + 0.1), 0.7)
    tr.add(M["ped1"], sfx.batida(0.6), 1.0)
    tr.add(M["freia"], sfx.freada(M["nao"] - M["freia"]), 0.55)
    tr.add(M["nao"], sfx.batida(0.6), 1.0)
    tr.add(DUR - 0.9, sfx.buzina_carro(0.3), 0.0)
    pops = [M["fora"], M["voce2"], M["ele2"], M["cinquenta"], M["afaixa"], M["homem"], M["metros"], M["ele3"], M["voce6"],
            M["com"], M["sim"], M["maior"], M["codigo"] + 0.55, M["codigo"] + 1.0, M["codigo"] + 1.45, M["carro2"],
            M["se"], M["celular"], M["culpa"], M["ponto"], M["carro3"], M["anda"]]
    for i, p in enumerate(pops):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.35)
    tr.add(M["errou"], sfx.errado(), 0.45)
    tr.add(M["tira"], sfx.certo(), 0.4)
    tr.add(M["faixa4"], sfx.certo(), 0.4)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    so = sys.argv[1:] and sys.argv[1] == "preview"
    if so:
        ts = [float(x) for x in os.environ.get("TS", "0.3 1.5 2.7 3.1 4.9 5.8 7.5 9.5 11.5 13.2 15 17.5 19.2 22.5 24.5 26.5 29.5 32 34 36.5 40 41.8 43 46.8 49 52.5").split()]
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
