#!/usr/bin/env python3
"""Vídeo "Quem vai até o final da faixa e entra lá na frente tá furando fila?" (efeito zíper).
Rodovia de pista dupla; a faixa da esquerda termina (cones + zebrado em z=0); fila na direita; você (conversível vermelho).
Narração: audios/v07_narracao.mp3 (gravada com a pergunta do loop completa; o vídeo corta em "...pergunta pra ele:").
Uso: python3 v07_ziper.py [preview]   (TS="1 2 3" escolhe os tempos; SO_AUDIO=1 só mixa o áudio)"""
import os, sys, json, math, subprocess, re
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor"))
import motor
from motor import (ease, lerp, cartao, colar_animado, palavra_grande, rotulo, titulo, palavra_em, alinhar_roteiro,
                   AMARELO, PRETO, BRANCO, VERDE, VERMELHO, AZUL_VIVO, AMARELO_VIVO, F_XBOLD, W, H, FPS)
from PIL import Image

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v07_ziper.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v07_narracao.mp3")
PAL_TODO = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v07_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
_ifim = [i for i, p in enumerate(PAL_TODO) if _n(p[0]) == "ele"][0]            # "pergunta pra ele:" -> o loop corta aqui
PAL = PAL_TODO[:_ifim + 1]
DUR = PAL[-1][2] + 0.12
TMP = os.path.join(AQUI, "_tmp_v07"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "07_ziper_fura_fila.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


M = {
    "furando": T("tá"), "placa": T("A"), "acaba": T("acaba"), "direita": T("A", 3), "esquerda2": T("a", 4),
    "voce": T("Você"), "ou": T("ou"), "decide": T("Decide"), "quem2": T("Quem", 2), "direito": T("direito,"),
    "certo": T("certo."), "isso": T("Isso"), "ziper": T("zíper:"), "usa": T("Usa"), "entra_um": T("entra", 3),
    "um": T("um"), "parece": T("Parece"), "mas": T("mas"), "depto": T("departamento"), "mediu": T("mediu:"),
    "afila": T("fila", 4), "quarenta": T("quarenta"), "quem3": T("Quem", 3), "meia": T("meia"), "so": T("Só"),
    "da": T("dá"), "sem": T("sem"), "grave": T("grave,"), "deixa": T("deixa", 2), "fura": T("Fura-fila"),
    "acost": T("acostamento:"), "gravissima": T("gravíssima,"), "sete": T("sete"),
    "E": next(PAL[i][1] for i in range(len(PAL) - 1) if _n(PAL[i][0]) == "e" and _n(PAL[i + 1][0]) == "se"), "xingar": T("xingar"),
    "pergunta": T("pergunta"),
}

LD, LE = 1.8, -1.8
ACOST = 5.4                                         # meio do acostamento
ZM = -18.0                                          # onde o carro da esquerda termina de entrar (meio do afunilamento)
VQ = 1.1                                            # fila andando devagar (m/s)
ESP = 7.5                                           # distância entre carros na fila
ZFRENTE = -40.0


def fila_cedo(t, n=60, z0=ZFRENTE):
    """todo mundo entrou cedo: só a faixa da direita tem carro"""
    return [{"x": LD, "z": z0 + ESP * i - VQ * t, "yaw": 0} for i in range(n)]


VZ, DTZ = 4.0, 1.9                                  # zíper: velocidade depois da junção e intervalo entre carros


def carro_ziper(k, t):
    tk = k * DTZ                                    # instante em que o carro k passa por ZM
    if t >= tk:
        return {"x": LD, "z": ZM - VZ * (t - tk), "yaw": 0}
    z = ZM + (VZ / 2) * (tk - t)
    if k % 2 == 0:
        return {"x": LD, "z": z, "yaw": 0}
    u = min(1, max(0, (0 - z) / -ZM))               # 0 em z=0 (começo do afunilamento) -> 1 em ZM
    x = lerp(LE, LD, ease(u))
    yaw = -0.35 * math.sin(math.pi * u) if 0 < u < 1 else 0
    return {"x": x, "z": z, "yaw": yaw}


def fila_ziper(t, zmax=320, so_k=None):
    kmin = int((t - (ZM + 140) / VZ) / DTZ) - 1
    kmax = int(t / DTZ + 2 * (zmax - ZM) / (VZ * DTZ)) + 2
    out = []
    for k in range(kmin, kmax):
        if so_k is not None and k == so_k:
            continue
        c = carro_ziper(k, t)
        if -140 < c["z"] < zmax:
            out.append(c)
    return out


def fila_estatica(n_dir, n_esq, crawl):
    """comparação: mesma quantidade de carros, em uma faixa (cedo) ou nas duas (zíper)"""
    out = [{"x": LD, "z": ZFRENTE + ESP * i - crawl, "yaw": 0} for i in range(6)]          # já passaram a junção
    out += [{"x": LD, "z": 2 + ESP * i - crawl, "yaw": 0} for i in range(n_dir)]
    out += [{"x": LE, "z": 5 + ESP * i - crawl, "yaw": 0} for i in range(n_esq)]
    return out


N_CEDO = 20
N_ZIP = 12                                          # 18*2 ≈ 30 + sobra no afunilamento; cauda 40% mais curta
CAUDA_CEDO = 2 + ESP * (N_CEDO - 1) + 2.5
CAUDA_ZIP = 2 + ESP * (N_ZIP - 1) + 2.5
KC1, KC2 = 11, 21                                   # carros da esquerda que viram "você" nas cenas do zíper


def conv_ziper(k, t):
    c = carro_ziper(k, t)
    return {"x": c["x"], "z": c["z"], "yaw": c["yaw"], "conv": True, "pisca": None, "on": False, "farol": False}


def estado(t):
    car = {"x": LE, "z": 60.0, "yaw": 0, "conv": True, "pisca": None, "on": False, "farol": False}
    cars, tubo, zona, xis, placa = [], None, None, None, None
    fura = None
    if t < M["placa"]:                              # gancho: você passando a fila pela esquerda vazia
        car["z"] = 60 - 6 * t
        cars = fila_cedo(t)
    elif t < M["direita"]:                          # a placa
        car["z"] = 330 - 8 * (t - M["placa"])
        cars = fila_cedo(t)
        placa = {"x": 8.4, "z": 300}
    elif t < M["voce"]:                             # fila na direita, esquerda vazia
        car["z"] = 230 - 8 * (t - M["direita"])
        cars = fila_cedo(t)
    elif t < M["decide"]:                           # entra agora ou vai até o final?
        car["z"] = 120 - 8 * (t - M["voce"])
        cars = fila_cedo(t)
        if t >= M["ou"] - 0.1:
            tubo = {"pts": [[LE, car["z"] - 3], [LE, 40], [LE, 3], [0.2, ZM + 2], [LD, -34], [LD, -50]], "cor": "#f5b800",
                    "prog": ease((t - M["ou"] + 0.1) / 0.9), "r": 0.35}
    elif t < M["quem2"]:                            # decide você
        car["z"] = 70 - 8 * (t - M["decide"])
        cars = fila_cedo(t)
    elif t < M["parece"]:                           # zíper: as duas faixas cheias, um de cada vez
        car = conv_ziper(KC1, t - M["quem2"] + 6.0)
        cars = fila_ziper(t - M["quem2"] + 6.0, so_k=KC1)
    elif t < M["quem3"]:                            # comparação: mesma quantidade de carros
        crawl = 0.6 * (t - M["parece"])
        if t < M["afila"]:
            cars = fila_estatica(N_CEDO, 0, crawl)
            cauda = CAUDA_CEDO - crawl
            if t >= M["mas"]:
                tubo = {"pts": [[ACOST, 0], [ACOST, cauda / 2], [ACOST, cauda]], "cor": "#dc2626",
                        "prog": ease((t - M["mas"]) / 1.4), "r": 0.45}
        else:
            cars = fila_estatica(N_ZIP, N_ZIP, crawl)
            cauda = CAUDA_ZIP - crawl
            tubo = {"pts": [[ACOST + 0.9, 0], [ACOST + 0.9, cauda / 2], [ACOST + 0.9, cauda]], "cor": "#16a34a",
                    "prog": ease((t - M["afila"]) / 1.0), "r": 0.45}
            cc = CAUDA_CEDO - crawl                 # o tamanho antigo fica marcado em vermelho
            zona = {"x": ACOST - 0.3, "z": cc / 2, "w": 0.7, "d": cc, "yaw": 0, "op": 0.55}
        car = None
    elif t < M["so"]:                               # quem entra cedo deixa meia pista vazia
        cars = fila_cedo(t)
        car = None
        zona = {"x": LE, "z": 75, "w": 3.3, "d": 150, "yaw": 0,
                "op": 0.42 * ease(min(1, (t - M["meia"] + 0.1) / 0.4)) if t >= M["meia"] - 0.1 else 0.001}
    elif t < M["fura"]:                             # dá seta, um de cada
        tz = t - M["so"] + 32.0
        car = conv_ziper(KC2, tz)
        cars = fila_ziper(tz, so_k=KC2)
        if t >= M["da"] - 0.1 and car["x"] < LD - 0.05:
            car["pisca"], car["on"] = "dir", ((t - M["da"]) * 1.7) % 1 < 0.55
    elif t < M["E"]:                                # fura-fila de verdade: pelo acostamento
        cars = fila_cedo(t)
        car = None
        zf = 150 - 24 * (t - M["fura"])
        fura = {"x": ACOST, "z": zf, "yaw": 0}
        cars = cars + [fura]
        if M["acost"] <= t < M["gravissima"] + 0.2:
            k = ease(min(1, (t - M["acost"]) / 0.3))
            xis = {"x": ACOST, "y": 3.2, "z": zf - 1, "esc": 0.55 * k}
    else:                                           # volta pro gancho (o loop emenda no começo)
        car["z"] = 60 + 6 * (DUR - t)
        cars = fila_cedo(t - DUR)

    cam = camera(t, car, fura)
    pc = [car["x"], 2.4, car["z"]] if car else [0, -50, 9999]
    vizinho = min((c for c in cars if c["x"] == LD), key=lambda c: abs(c["z"] - (pc[2] - 6)), default={"z": 9999})
    pf = [ACOST, 2.4, fura["z"]] if fura else [0, -50, 9999]
    cauda_pt = [ACOST, 1.0, (CAUDA_CEDO if t < M["afila"] else CAUDA_ZIP) - 0.6 * (t - M["parece"])]
    st = {"mundo": "dupla", "truck": None, "rig": None, "onc": None, "arrow": None, "zona": zona, "xis": xis,
          "pick": None, "tri": None, "fum": None, "trucks": {}, "car": car, "cars": cars, "tubo": tubo,
          "placa": placa, "fimFaixa": {"z": 0}, "cam": cam}
    if M["direita"] <= t < M["voce"]:
        vizinho = {"z": 170}
    st["proj"] = [pc, [LD, 2.2, vizinho["z"]], [LE, 0.3, cam["lz"] - 0], pf, cauda_pt, [8.4, 7.6, 300]]
    return st


# cortes de câmera (início, nome) — ~1 a cada 2,5 s
CORTES_CAM = [(0, "baixo"), (M["furando"], "frente_baixa"), (M["placa"], "placa"), (M["acaba"], "placa_perto"),
              (M["direita"], "topo"), (M["esquerda2"], "vazia"), (M["voce"], "chase"), (M["ou"], "chase_alto"),
              (M["decide"], "orbita"), (M["quem2"], "tras_alto"), (M["direito"], "lado_alto"), (M["isso"], "topo_junta"),
              (M["usa"], "junta_lado"), (M["entra_um"], "topo_junta2"), (M["parece"], "rente"), (M["depto"], "longe"), (T("Estados"), "longe_lado"),
              (M["afila"], "longe"), (M["quarenta"] + 0.6, "topo_cauda"), (M["quem3"], "zona"),
              (M["so"], "seta"), (M["sem"], "seta_perto"), (M["deixa"], "topo_junta2"), (M["fura"], "fura"),
              (M["acost"], "fura_lado"), (M["gravissima"], "fura_alto"), (M["E"], "baixo")]
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["placa"], M["decide"], M["quem2"], M["parece"], M["so"], M["fura"], M["E"]]


def camera(t, car, fura):
    c0, nome = [(c, n) for c, n in CORTES_CAM if c <= t][-1]
    lt = t - c0
    cx, cz = (car["x"], car["z"]) if car else (LE, 0)
    if nome == "baixo":
        return {"x": cx + 1.3, "y": 4.4, "z": cz + 10.5 - 0.4 * lt, "lx": cx + 0.8, "ly": 2.0, "lz": cz - 20}
    if nome == "frente_baixa":
        return {"x": cx + 0.4, "y": 2.2, "z": cz - 13 + 0.3 * lt, "lx": cx + 1.0, "ly": 1.3, "lz": cz + 2}
    if nome == "placa":
        return {"x": 2.5, "y": 3.2, "z": 326 - 1.5 * lt, "lx": 7.5, "ly": 4.6, "lz": 300}
    if nome == "placa_perto":
        return {"x": 3.0, "y": 4.4, "z": 320 - 1.2 * lt, "lx": 8.4, "ly": 5.0, "lz": 300}
    if nome == "topo":
        return {"x": 3, "y": 44 - 2 * lt, "z": 190, "lx": 0, "ly": 0, "lz": 160}
    if nome == "vazia":
        return {"x": LE + 0.2, "y": 2.0, "z": 175 - 3 * lt, "lx": LE + 0.6, "ly": 1.2, "lz": 120}
    if nome == "chase":
        return {"x": cx + 4, "y": 9, "z": cz + 16, "lx": cx + 1, "ly": 0, "lz": cz - 18}
    if nome == "chase_alto":
        return {"x": 5, "y": 26, "z": cz + 26, "lx": 0, "ly": 0, "lz": cz - 45}
    if nome == "orbita":
        a = -0.7 + 0.14 * lt
        return {"x": 26 * math.sin(a), "y": 17, "z": 8 + 26 * math.cos(a), "lx": 0, "ly": 0, "lz": -6}
    if nome == "tras_alto":
        return {"x": 4, "y": 15, "z": cz + 20, "lx": 0.5, "ly": 0, "lz": cz - 14}
    if nome == "lado_alto":
        return {"x": 15, "y": 13, "z": cz + 10 - 0.6 * lt, "lx": 0, "ly": 0, "lz": cz - 4}
    if nome == "topo_junta":
        return {"x": 2.0, "y": 40 - 1.5 * lt, "z": 16, "lx": 0, "ly": 0, "lz": -8}
    if nome == "junta_lado":
        return {"x": 13, "y": 8, "z": 14 - 0.8 * lt, "lx": 0, "ly": 0.5, "lz": -10}
    if nome == "topo_junta2":
        return {"x": 1.5, "y": 30 - 1.2 * lt, "z": 20, "lx": 0, "ly": 0, "lz": -4}
    if nome == "longe":
        return {"x": 13, "y": 30 - 1.2 * lt, "z": 168 - 3 * lt, "lx": 0, "ly": 0, "lz": 55}
    if nome == "rente":
        return {"x": LE + 0.3, "y": 1.8, "z": 150 - 6 * lt, "lx": LE + 1.2, "ly": 1.3, "lz": 60}
    if nome == "longe_lado":
        return {"x": 24 - 2 * lt, "y": 16, "z": 120 - 4 * lt, "lx": 0, "ly": 0, "lz": 50}
    if nome == "topo_cauda":
        return {"x": 3, "y": 34 - 2 * lt, "z": CAUDA_ZIP + 22, "lx": 0, "ly": 0, "lz": CAUDA_ZIP - 8}
    if nome == "zona":
        return {"x": 7, "y": 20 - 0.8 * lt, "z": 175, "lx": 0, "ly": 0, "lz": 95}
    if nome == "seta":
        return {"x": cx + 5, "y": 7.5, "z": cz + 13, "lx": cx + 0.5, "ly": 0.6, "lz": cz - 8}
    if nome == "seta_perto":
        return {"x": cx - 2.5, "y": 3.4, "z": cz + 8.5, "lx": cx + 0.8, "ly": 1.0, "lz": cz - 4}
    zf = fura["z"] if fura else 0
    if nome == "fura":
        return {"x": ACOST + 3, "y": 6, "z": zf + 14, "lx": ACOST - 1, "ly": 1, "lz": zf - 14}
    if nome == "fura_lado":
        return {"x": ACOST + 6.5, "y": 2.6, "z": zf - 10, "lx": ACOST + 0.3, "ly": 1.2, "lz": zf + 2}
    if nome == "fura_alto":
        return {"x": 13, "y": 24, "z": zf + 22, "lx": 1, "ly": 0, "lz": zf - 10}
    raise ValueError(nome)


# ------------------------------------------------------------------ sobreposições
CARDS = {
    "depto": cartao(["DEPTO. DE TRÂNSITO", "DE MINNESOTA (EUA)"], fundo=PRETO, cor_txt=BRANCO, tam=50, fonte=F_XBOLD),
    "curta": cartao(["FILA ATÉ 40% MAIS CURTA"], fundo=VERDE, cor_txt=BRANCO, tam=60),
    "ziper": cartao(["EFEITO ZÍPER"], tam=72),
    "um": cartao(["UM DE CADA VEZ"], fundo=BRANCO, cor_txt=PRETO, tam=66),
    "seta": cartao(["1. DÁ SETA"], fundo=BRANCO, cor_txt=PRETO, tam=66),
    "grave": cartao(["SEM SETA: INFRAÇÃO GRAVE"], fundo=VERMELHO, cor_txt=BRANCO, tam=54),
    "grave2": cartao(["CTB, ART. 196"], fundo=PRETO, cor_txt=BRANCO, tam=44, pad=22, fonte=F_XBOLD),
    "cada": cartao(["2. DEIXA ENTRAR UM DE CADA"], fundo=BRANCO, cor_txt=PRETO, tam=56),
    "gravissima": cartao(["ACOSTAMENTO: GRAVÍSSIMA"], fundo=VERMELHO, cor_txt=BRANCO, tam=58),
    "gravissima2": cartao(["7 PONTOS · CTB, ART. 193"], fundo=PRETO, cor_txt=BRANCO, tam=44, pad=22, fonte=F_XBOLD),
}
CORES = {"você": VERMELHO, "fila": AMARELO_VIVO, "esquerda": AMARELO_VIVO, "direita": AMARELO_VIVO, "zíper": VERDE,
         "certo": VERDE, "acostamento": VERMELHO, "gravíssima": VERMELHO, "furafila": VERMELHO, "furando": VERMELHO}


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
    pc, pviz, pvaz, pf, pcauda, pplaca = [(W / 2 + (p[0] - W / 2) * z, H / 2 + (p[1] - H / 2) * z) if p[2] else (-999, -999) for p in proj]
    for t0, dur, alfa in ((M["placa"], 0.18, 0.6), (M["fura"], 0.3, 0.6)):
        if t0 <= t < t0 + dur:
            img = Image.blend(img, Image.new("RGB", img.size, (255, 255, 255)), alfa * (1 - (t - t0) / dur))

    def furando(t0):
        titulo(img, [[("TÁ FURANDO", BRANCO)], [("FILA?", AMARELO_VIVO)]], 130, t - t0, tam=130)

    if t < M["placa"]:
        furando(0)
        rotulo(img, "VOCÊ", pc[0], pc[1] - 50, VERMELHO, t - 0.3)
        if t >= 1.0:
            rotulo(img, "FILA", pviz[0], pviz[1] - 50, AMARELO_VIVO, t - 1.0)
    elif t < M["voce"]:
        if t >= M["direita"]:
            rotulo(img, "FILA", pviz[0], pviz[1] - 40, AMARELO_VIVO, t - M["direita"], tam=84)
        if t >= M["esquerda2"]:
            rotulo(img, "VAZIA", pvaz[0], pvaz[1] - 30, VERDE, t - M["esquerda2"], tam=84)
    elif t < M["decide"]:
        l2 = [("OU NO FINAL?", AMARELO_VIVO)] if t >= M["ou"] else [(" ", BRANCO)]
        titulo(img, [[("ENTRA AGORA", BRANCO)], l2], 130, t - M["voce"])
        rotulo(img, "VOCÊ", pc[0], pc[1] - 50, VERMELHO, t - M["voce"])
    elif t < M["quem2"]:
        titulo(img, [[("DECIDE VOCÊ", BRANCO)], [("E COMENTA", AMARELO_VIVO)]], 130, t - M["decide"])
    elif t < M["parece"]:
        if t < M["isso"]:
            l2 = [("TÁ CERTO!", VERDE)] if t >= M["certo"] - 0.1 else [(" ", BRANCO)]
            titulo(img, [[("SE FIZER DIREITO,", BRANCO)], l2], 130, t - M["quem2"])
            rotulo(img, "VOCÊ", pc[0], pc[1] - 50, VERMELHO, t - M["quem2"])
        elif t < M["um"]:
            colar_animado(img, CARDS["ziper"], W / 2, 120, t - M["ziper"] + 0.3) if t >= M["ziper"] - 0.3 else None
        else:
            colar_animado(img, CARDS["um"], W / 2, 120, t - M["um"])
    elif t < M["quem3"]:
        if M["depto"] <= t < M["afila"]:
            colar_animado(img, CARDS["depto"], W / 2, 120, t - M["depto"])
        if t >= M["mas"] + 0.6 and t < M["afila"] and pcauda[1] > 380:
            rotulo(img, "ENTRANDO CEDO", pcauda[0], pcauda[1] - 70, VERMELHO, t - M["mas"] - 0.6, tam=72)
        if t >= M["afila"]:
            colar_animado(img, CARDS["curta"], W / 2, 120, t - M["afila"])
            if t >= M["afila"] + 0.8:
                rotulo(img, "ZÍPER", pcauda[0], pcauda[1] - 70, VERDE, t - M["afila"] - 0.8, tam=80)
    elif t < M["so"]:
        if t >= M["meia"]:
            rotulo(img, "MEIA PISTA VAZIA", pvaz[0], pvaz[1] - 60, VERMELHO, t - M["meia"], tam=76)
    elif t < M["fura"]:
        if t < M["sem"]:
            if t >= M["da"]:
                colar_animado(img, CARDS["seta"], W / 2, 120, t - M["da"])
        elif t < M["deixa"]:
            colar_animado(img, CARDS["grave"], W / 2, 120, t - M["sem"])
            colar_animado(img, CARDS["grave2"], W / 2, 250, t - M["sem"] - 0.3)
        else:
            colar_animado(img, CARDS["cada"], W / 2, 120, t - M["deixa"])
        if t < M["deixa"]:
            rotulo(img, "VOCÊ", pc[0], pc[1] - 50, VERMELHO, t - M["so"])
    elif t < M["E"]:
        rotulo(img, "FURA-FILA", pf[0], pf[1] - 60, VERMELHO, t - M["fura"] - 0.2, tam=84)
        if t >= M["gravissima"]:
            colar_animado(img, CARDS["gravissima"], W / 2, 120, t - M["gravissima"])
            colar_animado(img, CARDS["gravissima2"], W / 2, 255, t - M["gravissima"] - 0.3)
    else:
        if t >= M["pergunta"]:
            furando(M["pergunta"])
        rotulo(img, "VOCÊ", pc[0], pc[1] - 50, VERMELHO, t - M["E"])
        if t >= M["xingar"]:
            rotulo(img, "FILA", pviz[0], pviz[1] - 50, AMARELO_VIVO, t - M["xingar"])

    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…").replace("...", ""), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
    return img


# ------------------------------------------------------------------ som (nível do acostamento, nada repetindo no fundo)
def trilha_sfx(ts, estados, caminho):
    import sfx
    tr = sfx.Trilha(DUR)
    tr.add(0, sfx.estrada(DUR + 1), 0.04)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.4)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.12, sfx.whoosh(0.25), 0.18)
    tr.add(M["fura"] + 0.9, sfx.buzina_carro(0.6), 0.22)
    tr.add(M["xingar"], sfx.buzina_carro(0.35), 0.16)
    pops = [1.0, M["acaba"], M["direita"], M["esquerda2"], M["ou"], M["decide"], M["ziper"], M["um"], M["depto"],
            M["afila"], M["meia"], M["da"], M["sem"], M["deixa"], M["gravissima"]]
    for i, p in enumerate(pops):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.35)
    tr.add(M["certo"], sfx.certo(), 0.4)
    tr.add(M["fura"], sfx.errado(), 0.45)
    ant = False                                     # pisca só quando você dá seta
    for t, e in zip(ts, estados):
        on = bool(e["car"] and e["car"]["pisca"] and e["car"]["on"])
        if on != ant:
            tr.add(t, sfx.pisca_tic(), 0.3)
        ant = on
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    so = sys.argv[1:] and sys.argv[1] == "preview"
    if so:
        ts = [float(x) for x in os.environ.get("TS", "0.5 3.3 5 7 8.8 9.8 11.3 12.8 14.2 16 17.9 19.5 21.5 23.8 26 30 33.5 36.5 38 39.8 41.5 43.2 45 47.8").split()]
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
