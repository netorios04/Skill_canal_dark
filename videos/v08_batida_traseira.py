#!/usr/bin/env python3
"""Vídeo "Ele freou do nada e você bateu atrás: quem paga?".
Rodovia de pista dupla; ele (carro branco) na frente, você (conversível vermelho) atrás, na faixa da direita.
Narração: audios/v08_narracao.mp3 (gravada com a pergunta do loop completa; o vídeo corta em "...sempre a mesma:").
Uso: python3 v08_batida_traseira.py [preview]   (TS="1 2 3" escolhe os tempos; SO_AUDIO=1 só mixa o áudio)"""
import os, sys, json, math, subprocess, re
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor"))
import motor
from motor import (ease, lerp, cartao, colar_animado, palavra_grande, rotulo, titulo, palavra_em, alinhar_roteiro,
                   AMARELO, PRETO, BRANCO, VERDE, VERMELHO, AZUL_VIVO, AMARELO_VIVO, F_XBOLD, W, H, FPS)
from PIL import Image, ImageDraw, ImageFont

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v08_batida_traseira.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v08_narracao.mp3")
PAL_TODO = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v08_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
_ifim = [i for i, p in enumerate(PAL_TODO) if _n(p[0]) == "mesma"][0]          # "...sempre a mesma:" -> o loop corta aqui
PAL = PAL_TODO[:_ifim + 1]
DUR = PAL[-1][2] + 0.12
TMP = os.path.join(AQUI, "_tmp_v08"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "08_freou_bateu_atras.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


M = {
    "freou": T("freou"), "bateu": T("bateu"), "quem": T("Quem"), "ele1": T("ele", 2), "voce1": T("você", 2),
    "vem": T("Você", 3), "sessenta": T("sessenta"), "colado": T("colado"), "donada": T("Do", 2), "crava": T("crava"),
    "freia": T("freia"), "tempo": T("tempo."), "decide": T("Decide"), "ele2": T("ele", 4), "voce2": T("você", 6),
    "na": T("Na"), "voce3": T("você", 7), "lei": T("lei"), "distancia": T("distância"), "justamente": T("justamente"),
    "frear1": T("frear."), "porisso": T("Por", 2), "culpado": T("culpado."), "mas": T("Mas", 2), "lei2": T("lei", 2),
    "proibe": T("proíbe"), "se": T("Se"), "provocar": T("provocar,"), "parou": T("parou"), "sinalizar": T("sinalizar,"),
    "provar": T("provar,"), "camera": T("câmera"), "culpa": T("culpa"), "entao": T("Então"), "guarda": T("guarda"),
    "puder": T("puder,"), "camera2": T("câmera", 2), "senao": T("Senão,"), "pergunta": T("pergunta"),
}

V = 16.7                                            # 60 km/h
LD, LE = 1.8, -1.8
CARRO = 4.3
COLADO = CARRO + 4.0                                # 4 m entre o para-choque dele e o seu
SEGURO = CARRO + 30.0                               # ~2 segundos a 60 km/h
MEDIO = CARRO + 14.0
CONGELA = 0.5


def batida(t, tb, tc, gap):
    """quanto ele "volta" em relação a você entre a freada (tb) e a batida (tc)"""
    u = t - tb
    if u <= 0:
        return 0.0
    a = 2 * gap / (tc - tb) ** 2
    uu = min(u, tc - tb)
    d = 0.5 * a * uu * uu
    if u > uu:
        d += 0.8 * ease(min(1, (u - uu) / CONGELA))
    return d


def trafego(zw, tw):
    """carros na faixa da esquerda, passando um pouco mais rápido"""
    out = []
    for i, z0 in enumerate((-40, 25, 70)):
        z = ((z0 - 3.0 * tw + 60) % 180) - 90
        out.append({"x": LE, "z": z + zw, "yaw": 0})
    return out


def estado(t):
    tw = t
    zl, zc = 0.0, COLADO                            # ele e você (no referencial que anda junto)
    fl, fc = False, False                           # luz de freio
    tubo, fum, yaw_c = None, None, 0.0
    if t < M["vem"]:                                # gancho: freou, bateu
        d = batida(t, M["freou"] + 0.1, M["bateu"], COLADO - CARRO)
        zl = d
        fl = t >= M["freou"] + 0.1
        fc = t >= M["freou"] + 0.6
        if t >= M["bateu"]:
            tw = min(t, M["bateu"] + CONGELA)
            zc = zl + CARRO
            fum = {"x": LD, "z": zl + CARRO / 2, "k": min(0.55, 0.15 + (t - M["bateu"]) / 1.4)}
            yaw_c = 0.1 * ease(min(1, (t - M["bateu"]) / CONGELA))
    elif t < M["decide"]:                           # volta: vindo colado -> crava o freio -> não dá tempo
        d = batida(t, M["crava"], M["tempo"], COLADO - CARRO)
        zl = d
        fl = t >= M["crava"]
        fc = t >= M["freia"]
        if M["colado"] - 0.2 <= t < M["crava"]:
            tubo = {"pts": [[LD, zl + CARRO / 2 + 0.2], [LD, (zl + zc) / 2], [LD, zc - CARRO / 2 - 0.2]], "cor": "#dc2626",
                    "prog": ease((t - M["colado"] + 0.2) / 0.5), "r": 0.3}
        if t >= M["tempo"]:
            tw = min(t, M["tempo"] + CONGELA)
            zc = zl + CARRO
            fum = {"x": LD, "z": zl + CARRO / 2, "k": min(0.55, 0.15 + (t - M["tempo"]) / 1.4)}
            yaw_c = 0.1 * ease(min(1, (t - M["tempo"]) / CONGELA))
    elif t < M["lei"]:                              # parados na batida
        tw = M["tempo"] + CONGELA
        zl = batida(M["tempo"] + 1, M["crava"], M["tempo"], COLADO - CARRO)
        zc = zl + CARRO
        fum = {"x": LD, "z": zl + CARRO / 2, "k": 0.55}
        yaw_c = 0.1
        fl = fc = True
    elif t < M["mas"]:                              # com distância, dá pra frear
        zc = SEGURO
        zl = 24 * ease(min(1, max(0, (t - M["frear1"] + 0.4) / 1.6)))
        zc += 14 * ease(min(1, max(0, (t - M["frear1"]) / 1.6)))
        fl = M["frear1"] - 0.4 <= t
        fc = M["frear1"] <= t
        if t >= M["distancia"] - 0.2:
            tubo = {"pts": [[LD, zl + CARRO / 2 + 0.2], [LD, (zl + zc) / 2], [LD, zc - CARRO / 2 - 0.2]], "cor": "#16a34a",
                    "prog": ease((t - M["distancia"] + 0.2) / 0.6), "r": 0.3}
    elif t < M["provar"]:                           # freada sem motivo / provocação / parou sem sinalizar
        zc = MEDIO
        bc = [(M["proibe"] + 0.3, 0.9), (M["provocar"] - 0.2, 0.5), (M["provocar"] + 0.5, 0.5)]
        for b0, bd in bc:
            if b0 <= t < b0 + bd:
                fl = True
                zl += 3.0 * math.sin(math.pi * (t - b0) / bd)
        if t >= M["parou"]:
            tw = M["parou"] + 0.8 * ease(min(1, (t - M["parou"]) / 0.8))
            zl = 0.0
            fl = True
            k = ease(min(1, (t - M["parou"]) / 1.6))
            zc = lerp(MEDIO, CARRO + 3.0, k)
            fc = True
    elif t < M["entao"]:                            # câmera no carro: parados, ele na sua frente
        tw = M["parou"] + 0.8
        zc = CARRO + 3.0
        fl = fc = True
    elif t < M["senao"]:                            # guarda distância
        zc = SEGURO
        if t >= M["guarda"] - 0.1:
            tubo = {"pts": [[LD, CARRO / 2 + 0.2], [LD, SEGURO / 2], [LD, SEGURO - CARRO / 2 - 0.2]], "cor": "#16a34a",
                    "prog": ease((t - M["guarda"] + 0.1) / 0.6), "r": 0.3}
    else:                                           # cola de novo: o loop volta pro gancho
        zc = lerp(SEGURO, COLADO, ease(min(1, (t - M["senao"]) / 1.6)))

    zw = -V * tw
    cam = camera(t, zl, zc)
    car = {"x": LD, "z": zc + zw, "yaw": yaw_c, "conv": True, "pisca": None, "on": False, "farol": False, "freio": fc}
    ele = {"x": LD, "z": zl + zw, "yaw": 0, "freio": fl}
    st = {"mundo": "dupla", "truck": None, "rig": None, "onc": None, "arrow": None, "zona": None, "xis": None,
          "pick": None, "tri": None, "trucks": {}, "placa": None, "fimFaixa": None,
          "fum": None if fum is None else {**fum, "z": fum["z"] + zw}, "car": car, "cars": [ele] + trafego(zw, tw),
          "tubo": None if tubo is None else {**tubo, "pts": [[x, z + zw] for x, z in tubo["pts"]]},
          "cam": {**cam, "z": cam["z"] + zw, "lz": cam["lz"] + zw}}
    st["proj"] = [[LD, 2.4, zc + zw], [LD, 2.3, zl + zw], [LD, 1.2, (zl + zc) / 2 + zw]]
    return st


CORTES_CAM = [(0, "baixo"), (M["bateu"], "batida"), (M["quem"], "orbita"), (M["vem"], "lado_alto"),
              (M["colado"], "gap"), (M["donada"], "baixo"), (M["freia"], "frente"), (M["tempo"], "batida"),
              (M["decide"], "orbita"), (M["na"], "tras_alto"), (M["lei"], "lado_alto"), (M["justamente"], "topo"),
              (M["porisso"], "tras_alto"), (M["mas"], "baixo_medio"), (M["proibe"], "frente"), (M["se"], "lado_alto"),
              (M["parou"], "topo"), (M["provar"], "pov"), (M["culpa"], "frente_ele"), (M["entao"], "lado_alto"),
              (M["camera2"], "pov"), (M["senao"], "baixo")]
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["vem"], M["decide"], M["lei"], M["mas"], M["entao"], M["senao"]]


def camera(t, zl, zc):
    c0, nome = [(c, n) for c, n in CORTES_CAM if c <= t][-1]
    lt = t - c0
    m = (zl + zc) / 2
    if nome == "baixo":
        return {"x": LD + 1.2, "y": 3.4, "z": zc + 8.5 - 0.3 * lt, "lx": LD + 0.3, "ly": 1.4, "lz": zl - 16}
    if nome == "baixo_medio":
        return {"x": LD + 1.4, "y": 3.8, "z": zc + 9 - 0.4 * lt, "lx": LD + 0.2, "ly": 1.2, "lz": zl - 14}
    if nome == "batida":
        return {"x": LD + 4.8, "y": 3.2, "z": zc + 6.5 - 0.3 * lt, "lx": LD, "ly": 1.0, "lz": zl - 1}
    if nome == "batida2":
        return {"x": LD - 4.5, "y": 4.5, "z": zc + 7 - 0.3 * lt, "lx": LD, "ly": 1.0, "lz": zl}
    if nome == "orbita":
        a = 0.5 + 0.15 * lt
        return {"x": LD + 13 * math.sin(a), "y": 7, "z": m + 13 * math.cos(a), "lx": LD, "ly": 0.8, "lz": m}
    if nome == "lado_alto":
        return {"x": LD + 13, "y": 11, "z": zc + 8 - 0.6 * lt, "lx": LD, "ly": 0, "lz": m - 2}
    if nome == "gap":
        return {"x": LD + 4.0, "y": 3.6, "z": zc + 7 - 0.3 * lt, "lx": LD, "ly": 1.2, "lz": zl - 2}
    if nome == "frente":
        return {"x": LD + 1.6, "y": 2.4, "z": zl - 11 + 0.3 * lt, "lx": LD, "ly": 1.1, "lz": zc}
    if nome == "frente_ele":
        return {"x": LD - 2.5, "y": 3.0, "z": zl - 8 + 0.3 * lt, "lx": LD, "ly": 1.2, "lz": zl + 2}
    if nome == "tras_alto":
        return {"x": LD + 3, "y": 9, "z": zc + 11, "lx": LD, "ly": 0, "lz": zl - 4}
    if nome == "topo":
        return {"x": LD + 1.5, "y": 30 - 1.2 * lt, "z": m + 12, "lx": LD, "ly": 0, "lz": m - 3}
    if nome == "pov":
        return {"x": LD + 0.35, "y": 2.15, "z": zc + 0.9, "lx": LD + 0.1, "ly": 1.3, "lz": zl - 12}
    raise ValueError(nome)


# ------------------------------------------------------------------ sobreposições
CARDS = {
    "voce": cartao(["NA MAIORIA DAS VEZES: VOCÊ"], fundo=VERMELHO, cor_txt=BRANCO, tam=56),
    "dist": cartao(["GUARDAR DISTÂNCIA"], tam=66),
    "dist2": cartao(["CTB, ART. 29, II"], fundo=PRETO, cor_txt=BRANCO, tam=44, pad=22, fonte=F_XBOLD),
    "culpado": cartao(["QUEM BATE ATRÁS", "COMEÇA COMO CULPADO"], fundo=PRETO, cor_txt=AMARELO, tam=56),
    "naosempre": cartao(["MAS NÃO É SEMPRE"], fundo=BRANCO, cor_txt=PRETO, tam=64),
    "frear": cartao(["FREAR SEM MOTIVO: PROIBIDO"], fundo=VERMELHO, cor_txt=BRANCO, tam=54),
    "frear2": cartao(["CTB, ART. 42"], fundo=PRETO, cor_txt=BRANCO, tam=44, pad=22, fonte=F_XBOLD),
    "prova": cartao(["COM CÂMERA OU TESTEMUNHA"], fundo=BRANCO, cor_txt=PRETO, tam=58),
    "vira": cartao(["A CULPA PODE VIRAR PRA ELE"], fundo=AZUL_VIVO, cor_txt=BRANCO, tam=56),
    "guarda": cartao(["GUARDA DISTÂNCIA"], fundo=VERDE, cor_txt=BRANCO, tam=64),
    "camera": cartao(["E TEM CÂMERA NO CARRO"], fundo=VERDE, cor_txt=BRANCO, tam=58),
}
CORES = {"você": VERMELHO, "ele": AZUL_VIVO, "culpado": VERMELHO, "distância": VERDE, "câmera": VERDE,
         "testemunha": VERDE, "sessenta": AMARELO_VIVO}
F_REC = ImageFont.truetype(F_XBOLD, 54)


def rec(img, t):
    d = ImageDraw.Draw(img)
    if (t * 1.4) % 1 < 0.6:
        d.ellipse((60, 330, 104, 374), fill=(230, 30, 30))
    d.text((124, 322), "REC", font=F_REC, fill=(255, 255, 255))
    s = int(t * 7) % 60
    d.text((W - 380, 322), f"14:52:{s:02d}", font=F_REC, fill=(255, 255, 255))
    for x0, y0, sx, sy in ((40, 300, 1, 1), (W - 40, 300, -1, 1), (40, 1180, 1, -1), (W - 40, 1180, -1, -1)):
        d.line((x0, y0, x0 + 90 * sx, y0), fill=(255, 255, 255), width=8)
        d.line((x0, y0, x0, y0 + 90 * sy), fill=(255, 255, 255), width=8)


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


def sobrepor(img, t, proj):
    img, z = punch(img, t)
    pc, pl, pgap = [(W / 2 + (p[0] - W / 2) * z, H / 2 + (p[1] - H / 2) * z) if p[2] else (-999, -999) for p in proj]
    for t0, dur, alfa in ((M["bateu"], 0.3, 0.7), (M["tempo"], 0.3, 0.7), (M["mas"], 0.18, 0.5)):
        if t0 <= t < t0 + dur:
            img = Image.blend(img, Image.new("RGB", img.size, (255, 255, 255)), alfa * (1 - (t - t0) / dur))
    nome = [(c, n) for c, n in CORTES_CAM if c <= t][-1][1]
    if nome == "pov":
        rec(img, t)

    def quem_paga(t0, te, tv):
        l2 = []
        if t >= te: l2.append(("ELE", AZUL_VIVO))
        if t >= tv: l2 += [("OU", BRANCO), ("VOCÊ?", VERMELHO)]
        titulo(img, [[("QUEM PAGA?", BRANCO)], l2 or [(" ", BRANCO)]], 130, t - t0, tam=130)

    if t < M["vem"]:
        quem_paga(0, M["ele1"], M["voce1"])
        if t >= M["bateu"] + 0.4:
            rotulo(img, "ELE", pl[0], pl[1] - 50, AZUL_VIVO, t - M["bateu"] - 0.4)
            rotulo(img, "VOCÊ", pc[0], pc[1] - 50, VERMELHO, t - M["bateu"] - 0.6)
        elif t >= M["freou"] + 0.1:
            rotulo(img, "FREOU!", pl[0], pl[1] - 50, AZUL_VIVO, t - M["freou"] - 0.1, tam=80)
    elif t < M["decide"]:
        if M["sessenta"] <= t < M["colado"]:
            rotulo(img, "60 KM/H", pc[0], pc[1] - 50, AMARELO_VIVO, t - M["sessenta"], tam=80)
        if M["colado"] <= t < M["crava"]:
            rotulo(img, "COLADO", pgap[0], pgap[1] - 80, VERMELHO, t - M["colado"], tam=84)
        if M["crava"] <= t < M["tempo"]:
            rotulo(img, "FREOU!", pl[0], pl[1] - 50, AZUL_VIVO, t - M["crava"], tam=84)
    elif t < M["na"]:
        quem_paga(M["decide"], M["ele2"], M["voce2"])
        if t >= M["ele2"]:
            rotulo(img, "ELE", pl[0], pl[1] - 50, AZUL_VIVO, t - M["ele2"])
        if t >= M["voce2"]:
            rotulo(img, "VOCÊ", pc[0], pc[1] - 50, VERMELHO, t - M["voce2"])
    elif t < M["mas"]:
        if t < M["lei"]:
            if t >= M["voce3"] - 0.2:
                colar_animado(img, CARDS["voce"], W / 2, 120, t - M["voce3"] + 0.2)
            rotulo(img, "VOCÊ", pc[0], pc[1] - 60, VERMELHO, t - M["na"], tam=88)
        elif t < M["porisso"]:
            colar_animado(img, CARDS["dist"], W / 2, 120, t - M["lei"])
            colar_animado(img, CARDS["dist2"], W / 2, 255, t - M["lei"] - 0.3)
            if t >= M["distancia"]:
                rotulo(img, "DISTÂNCIA", pgap[0], pgap[1] - 60, VERDE, t - M["distancia"], tam=80)
            if t >= M["frear1"] - 0.4 and pl[1] > 380:
                rotulo(img, "FREOU", pl[0], pl[1] - 50, AZUL_VIVO, t - M["frear1"] + 0.4, tam=72)
        else:
            colar_animado(img, CARDS["culpado"], W / 2, 120, t - M["porisso"])
    elif t < M["entao"]:
        if t < M["proibe"]:
            colar_animado(img, CARDS["naosempre"], W / 2, 120, t - M["mas"])
        elif t < M["provar"]:
            colar_animado(img, CARDS["frear"], W / 2, 120, t - M["proibe"])
            colar_animado(img, CARDS["frear2"], W / 2, 250, t - M["proibe"] - 0.3)
            if M["provocar"] - 0.3 <= t < M["parou"]:
                rotulo(img, "PROVOCOU", pl[0], pl[1] - 50, AZUL_VIVO, t - M["provocar"] + 0.3, tam=80)
            if t >= M["sinalizar"]:
                rotulo(img, "SEM SINALIZAR", pl[0], pl[1] - 50, AZUL_VIVO, t - M["sinalizar"], tam=76)
        elif t < M["culpa"]:
            colar_animado(img, CARDS["prova"], W / 2, 120 + 300, t - M["provar"]) if t >= M["camera"] - 0.2 else None
        else:
            colar_animado(img, CARDS["vira"], W / 2, 120, t - M["culpa"])
            rotulo(img, "ELE", pl[0], pl[1] - 50, AZUL_VIVO, t - M["culpa"] - 0.3, tam=90)
    elif t < M["senao"]:
        if t < M["camera2"]:
            colar_animado(img, CARDS["guarda"], W / 2, 120, t - M["guarda"]) if t >= M["guarda"] else None
        else:
            colar_animado(img, CARDS["camera"], W / 2, 120 + 300, t - M["camera2"])
    else:
        if t >= M["pergunta"]:
            quem_paga(M["pergunta"], 99, 99)

    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…").replace("...", ""), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
    return img


# ------------------------------------------------------------------ som (nível do acostamento)
def trilha_sfx(ts, estados, caminho):
    import sfx
    tr = sfx.Trilha(DUR)
    tr.add(0, sfx.estrada(DUR + 1), 0.05)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.4)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.12, sfx.whoosh(0.25), 0.18)
    tr.add(M["bateu"] - 0.9, sfx.freada(0.9), 0.7)
    tr.add(M["bateu"], sfx.batida(), 1.5)
    tr.add(M["freia"], sfx.freada(M["tempo"] - M["freia"]), 0.7)
    tr.add(M["tempo"], sfx.batida(), 1.5)
    tr.add(M["frear1"] - 0.2, sfx.freada(1.0), 0.35)
    tr.add(M["parou"] + 0.2, sfx.freada(1.2), 0.3)
    tr.add(M["provocar"], sfx.buzina_carro(0.5), 0.2)
    pops = [M["ele1"], M["voce1"], M["sessenta"], M["colado"], M["ele2"], M["voce2"], M["lei"], M["distancia"],
            M["porisso"], M["proibe"], M["provocar"], M["sinalizar"], M["camera"], M["culpa"], M["guarda"], M["camera2"]]
    for i, p in enumerate(pops):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.35)
    tr.add(M["voce3"], sfx.errado(), 0.45)
    tr.add(M["entao"], sfx.certo(), 0.4)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    so = sys.argv[1:] and sys.argv[1] == "preview"
    if so:
        ts = [float(x) for x in os.environ.get("TS", "0.6 1.4 2.0 3.8 5.6 7.0 9.2 10.6 11.6 13.5 16.5 19 21.8 23 25.5 28 30.6 32.5 34.5 36.8 38.8 40.5 41.4 43.2").split()]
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
        cols = 6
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
