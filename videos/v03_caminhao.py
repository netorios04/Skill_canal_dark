#!/usr/bin/env python3
"""Vídeo "Caminhão abriu pra esquerda: passa ou espera?" (edição nova, no padrão do vídeo do acostamento).
Cenário/cinemática da carreta reaproveitados do v03 antigo; coreografia ancorada nas palavras da narração.
Narração: audios/v03_narracao_v2.mp3 (ElevenLabs) se existir; senão a voz provisória.
Uso: python3 v03_caminhao.py [preview]   (TS="1 2 3" para escolher os tempos do preview; SO_AUDIO=1 só mixa o áudio)"""
import os, sys, json, math, subprocess, re
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor"))
import motor
from motor import (ease, lerp, cartao, colar_animado, palavra_grande, rotulo, titulo, palavra_em, alinhar_roteiro,
                   AMARELO, PRETO, BRANCO, VERDE, VERMELHO, AZUL_VIVO, AMARELO_VIVO, F_XBOLD, W, H, FPS)
from PIL import Image

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v03_caminhao_direita.txt")).read()
FINAL = os.path.join(RAIZ, "audios", "v03_narracao_v2.mp3")
if os.path.exists(FINAL):
    AUDIO, PAL_JSON = FINAL, os.path.join(RAIZ, "audios", "v03_v2_palavras.json")
else:
    AUDIO, PAL_JSON = os.path.join(RAIZ, "audios", "v03_rascunho_piper.mp3"), os.path.join(RAIZ, "audios", "v03_rascunho_palavras.json")
PAL = alinhar_roteiro(ROTEIRO, json.load(open(PAL_JSON)))
TMP = os.path.join(AQUI, "_tmp_v03b"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "03_caminhao_passa_ou_espera.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")
DUR = PAL[-1][2] + 0.3

_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


# ------------------------------------------------------------------ cinemática da carreta
ZC, RR, XL, LD = -100.0, 11.0, -0.6, 1.8
KP, L2 = 0.5, 10.5           # pino-rei à frente do eixo traseiro do cavalo; pino-rei -> eixo do reboque


def _trajeto():
    pts = [(LD, z) for z in np.arange(-40, -60, -0.05)]
    for i in range(300):
        k = i / 300; e = k * k * (3 - 2 * k); pts.append((LD + (XL - LD) * e, -60 - 14 * k))
    zs = ZC + LD + RR
    pts += [(XL, z) for z in np.arange(-74, zs, -0.05)]
    for i in range(400):
        a = math.pi / 2 * i / 400; pts.append((XL + RR - RR * math.cos(a), zs - RR * math.sin(a)))
    pts += [(x, ZC + LD) for x in np.arange(XL + RR, XL + RR + 90, 0.05)]
    return np.array(pts)


P = _trajeto()
SS = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
_hist, R = [], None
for i in range(len(P)):
    j = min(i + 1, len(P) - 1); v = P[j] - P[j - 1]
    yaw = math.atan2(-v[0], -v[1])                     # frente = (-sen, -cos)
    f = np.array([-math.sin(yaw), -math.cos(yaw)])
    K = P[i] + KP * f
    if R is None: R = K - L2 * f
    u = K - R; R = K - L2 * u / np.linalg.norm(u)
    _hist.append((P[i][0], P[i][1], yaw, K[0], K[1], math.atan2(-(K - R)[0], -(K - R)[1])))
HIST = np.array(_hist)
HIST[:, 2] = np.unwrap(HIST[:, 2]); HIST[:, 5] = np.unwrap(HIST[:, 5])


def pose(s):
    return {k: float(np.interp(s, SS, HIST[:, i])) for i, k in enumerate(("px", "pz", "yaw", "kx", "kz", "ty"))}


def local(o, ang, lx, lz):
    """ponto local (x à direita, z para trás) -> mundo, para objeto com origem o=(x,z) e rotação ang."""
    return (o[0] + lx * math.cos(ang) + lz * math.sin(ang), o[1] - lx * math.sin(ang) + lz * math.cos(ang))


def traseira_z(s):
    p = pose(s); return local((p["kx"], p["kz"]), p["ty"], 0, 12.6)[1]


# carro que se enfia no espaço
CX, CZ = 2.4, -85.0
CAR_W, CAR_L = 1.85, 4.3


def bate(s):
    p = pose(s)
    x0, x1, z0, z1 = CX - CAR_W / 2, CX + CAR_W / 2, CZ - CAR_L / 2, CZ + CAR_L / 2
    for (o, ang, xs, zs) in (((p["kx"], p["kz"]), p["ty"], (-1.3, 1.3), np.linspace(-0.8, 12.5, 60)),
                             ((p["px"], p["pz"]), p["yaw"], (-1.25, 1.25), np.linspace(-6.2, 1.2, 30))):
        for lx in np.linspace(xs[0], xs[1], 8):
            for lz in zs:
                x, z = local(o, ang, lx, lz)
                if x0 < x < x1 and z0 < z < z1:
                    return True
    return False


S_HIT = next(s for s in np.arange(46, 80, 0.05) if bate(s))
T_HIT = 19.9


def seg(t, t0, t1, a, b, f=lambda k: k):
    k = min(1, max(0, (t - t0) / (t1 - t0))); return a + (b - a) * f(k)


def s_take_a(t):
    if t < 5.2: return 24 + 3.4 * t
    if t < 9.4: return seg(t, 5.2, 9.4, 41.68, 46)
    if t < 16.0: return seg(t, 9.4, 16.0, 46, 47.5)
    s18 = min(49.5, S_HIT - 1.5)
    if t < 18.6: return seg(t, 16.0, 18.6, 47.5, s18)
    return seg(t, 18.6, T_HIT, s18, S_HIT, lambda k: k ** 1.4)


def pisca_on(t, hz=1.7):
    return (t * hz) % 1.0 < 0.55


def cam_chase(fx, fz, dist=22, alt=15, lado=9, olhar=10, shake=0.0, t=0):
    sx = math.sin(t * 61) * shake; sy = math.cos(t * 47) * shake
    return {"x": fx + lado + sx, "y": alt + sy, "z": fz + dist, "lx": fx, "ly": 0, "lz": fz - olhar}


def mix_cam(a, b, k):
    return {kk: lerp(a[kk], b[kk], k) for kk in a}


TOPO = {"x": 4.5, "y": 50, "z": -76, "lx": 4.5, "ly": 0, "lz": -93}


# ------------------------------------------------------------------ marcos da narração
M = {
    "voce2": T("Você", 2), "joga": T("joga"), "abre": T("Abre"), "espaco": T("espaço"), "parece": T("Parece"),
    "decide": T("Decide"), "passa2": T("passa", 2), "espera2": T("espera", 2), "se": T("Se"),
    "armadilha": T("armadilha."), "olha": T("Olha"), "seta": T("seta"), "carreta2": T("Carreta", 2),
    "ela": T("Ela", 2), "entrar": T("entrar"), "e_quando": T("quando", 1) - 0.45, "traseira": T("traseira"),
    "cima": T("cima"), "motorista": T("motorista,"), "pela2": T("Pela", 2), "aqui": T("Aqui,"),
    "media": T("média,"), "entao": T("Então"), "dez": T("dez"),
}
M["impacto"] = M["cima"] + 0.05


def keys(t, kf):
    """interpolação linear em uma lista [(t, valor), ...]"""
    ts, vs = zip(*kf)
    return float(np.interp(t, ts, vs))


def s_carreta(t):
    if t < M["voce2"]:                                  # gancho: a carreta já abriu, espaço do lado direito
        return lerp(45.6, 46.2, t / M["voce2"])
    if t < M["entao"]:
        return keys(t, [(M["voce2"], 12), (M["joga"], 20), (M["abre"], 31), (M["parece"], 44.5), (M["decide"], 46.6),
                        (M["se"], 46.6), (M["carreta2"], 47.5), (M["e_quando"], 48.0), (M["impacto"], S_HIT)])
    return keys(t, [(M["entao"], 30), (DUR, 82)])     # do jeito certo: ele termina a curva


def carro(t, s):
    atras = lambda ss: traseira_z(ss) + 2.15 + 4.5
    if t < M["voce2"]:
        return {"x": 2.15, "z": atras(s) + 1.0, "yaw": 0}
    if t < M["se"]:
        x = lerp(LD, 2.15, ease((t - M["parece"]) / 1.2)) if t > M["parece"] else LD
        return {"x": x, "z": atras(min(s, 47.5)) + 1.0, "yaw": 0}
    if t < M["entao"]:
        k = ease((t - M["se"]) / max(0.6, M["armadilha"] + 0.6 - M["se"]))
        z0 = atras(46.6) + 1.0
        return {"x": lerp(2.15, CX, k), "z": lerp(z0, CZ, k), "yaw": -0.05 * math.sin(math.pi * k)}
    zw = atras(30) + 3.0                                # espera atrás e só sai depois da curva
    return {"x": LD, "z": keys(t, [(M["dez"] + 0.6, zw), (DUR, zw - 22)]), "yaw": 0}


def cam_chase(fx, fz, dist=24, alt=17, lado=9, olhar=12):
    return {"x": fx + lado, "y": alt, "z": fz + dist, "lx": fx, "ly": 0, "lz": fz - olhar}


TOPO = {"x": 4.5, "y": 50, "z": -76, "lx": 4.5, "ly": 0, "lz": -93}
ALTO = {"x": 10, "y": 21, "z": -68, "lx": 2.5, "ly": 0, "lz": -93}

# cortes de câmera: (início, nome) — a câmera é calculada em cam_de()
CORTES_CAM = [(0, "baixo"), (T("Você"), "chase"), (M["voce2"], "chase_longe"), (M["joga"], "alto_tras"), (M["abre"], "pov"),
              (M["parece"], "canto"), (M["decide"], "chase"), (M["se"], "segue"), (M["olha"], "canto"),
              (M["carreta2"], "topo"), (M["entrar"], "topo_perto"), (M["e_quando"], "alto"),
              (M["motorista"], "cabine"), (M["pela2"], "chao"), (T("quando", 2), "frente"),  (M["aqui"], "canto"), (M["media"], "alto2"), 
              (M["entao"], "final_alto"), (M["dez"], "final_tras")]
CORTES = [c for c, _ in CORTES_CAM[1:]]                         # zoom rápido em todo corte
CENAS = [M["voce2"], M["decide"], M["se"], M["carreta2"], M["e_quando"], M["pela2"], M["entao"]]   # whoosh só aqui


def cam_de(nome, t, s, car, p):
    lt = t - max(c for c, _ in CORTES_CAM if c <= t)
    fz = (car["z"] + p["pz"]) / 2
    td = local((p["kx"], p["kz"]), p["ty"], 1.32, 12.55)            # canto traseiro direito (pisca)
    if nome == "baixo":                                 # gancho: atrás do carro, na altura da rua
        return {"x": car["x"] + 1.2, "y": 5.0, "z": car["z"] + 11.5 - 0.6 * lt, "lx": 1.4, "ly": 1.6, "lz": car["z"] - 25}
    if nome == "chase":
        return {"x": 6.5, "y": 21, "z": car["z"] + 19 - 0.4 * lt, "lx": 1.2, "ly": 0, "lz": car["z"] - 5}
    if nome == "chase_longe":
        return {"x": 6, "y": 22, "z": car["z"] + 21 - 1.0 * lt, "lx": 1.0, "ly": 0, "lz": car["z"] - 6}
    if nome == "alto_tras":
        return {"x": 5, "y": 22, "z": car["z"] + 19, "lx": 0.8, "ly": 0, "lz": car["z"] - 17}
    if nome == "pov":
        return {"x": car["x"] + 0.5, "y": 2.4, "z": car["z"] + 1.6 + 0.2 * lt, "lx": 2.8, "ly": 1.0, "lz": car["z"] - 30}
    if nome == "canto":
        return {"x": td[0] + 4.2, "y": 2.6, "z": td[1] + 6.5 - 0.3 * lt, "lx": td[0] - 0.3, "ly": 1.3, "lz": td[1] - 3}
    if nome == "segue":
        return {"x": car["x"] + 7, "y": 9, "z": car["z"] + 13, "lx": car["x"], "ly": 0.5, "lz": car["z"] - 6}
    if nome == "topo":
        return TOPO
    if nome == "topo_perto":
        return {"x": 6, "y": 40 - 1.5 * lt, "z": -80, "lx": 5, "ly": 0, "lz": -94}
    if nome in ("alto", "alto2"):
        c = dict(ALTO) if nome == "alto" else {"x": -6, "y": 18, "z": -70, "lx": 3, "ly": 0, "lz": -90}
        if M["impacto"] <= t < M["impacto"] + 0.6:
            sh = 0.4 * (1 - (t - M["impacto"]) / 0.6); c["x"] += math.sin(t * 61) * sh; c["y"] += math.cos(t * 47) * sh
        return c
    if nome == "cabine":
        return {"x": CX - 2, "y": 24 - 0.5 * lt, "z": CZ + 9, "lx": CX - 1, "ly": 0, "lz": CZ - 2}
    if nome == "chao":
        return {"x": CX + 6, "y": 4.0, "z": CZ - 11 + 0.3 * lt, "lx": CX - 0.5, "ly": 1.2, "lz": CZ + 3}
    if nome == "frente":
        return {"x": CX + 11, "y": 15, "z": CZ - 15 + 0.3 * lt, "lx": CX - 1, "ly": 0, "lz": CZ + 3}
    if nome == "final_alto":
        return {"x": 6, "y": 26, "z": car["z"] + 22, "lx": 1.0, "ly": 0, "lz": car["z"] - 8}
    if nome == "final_tras":
        return {"x": 6, "y": 11, "z": car["z"] + 16, "lx": 1.5, "ly": 0, "lz": car["z"] - 14}
    raise ValueError(nome)


def pisca_visivel(t):
    """o pisca só aparece quando a narração fala dele (antes piscava o vídeo todo e cansava)"""
    return t < M["voce2"] or M["olha"] <= t < M["carreta2"] or M["aqui"] <= t < M["media"]


def estado(t):
    s = s_carreta(t)
    p = pose(s)
    car = carro(t, s)
    nome = [n for c, n in CORTES_CAM if c <= t][-1]
    st = {"mundo": "cruz", "truck": None, "onc": None, "arrow": None, "xis": None, "tubo": None, "zona": None,
          "car": {**car, "conv": True, "pisca": None, "on": False},
          "rig": {**p, "pisca": "dir", "on": pisca_visivel(t) and (t * 1.7) % 1 < 0.55}}
    if t < M["voce2"]:                                  # o caminho "tentador" pelo espaço
        st["tubo"] = {"pts": [[car["x"], car["z"] - 2.5], [CX, car["z"] - 9], [CX, CZ - 2]], "cor": "#facc15",
                      "prog": ease(t / 1.2), "r": 0.35}
    if M["ela"] <= t < M["e_quando"]:                   # o caminho que a carreta vai fazer
        fut = [[float(np.interp(q, SS, P[:, 0])), float(np.interp(q, SS, P[:, 1]))] for q in np.arange(s + 1, s + 32, 2.0)]
        st["tubo"] = {"pts": fut, "cor": "#2563eb", "prog": ease((t - M["ela"]) / 2.2), "r": 0.4}
    if M["impacto"] <= t < M["motorista"]:
        st["xis"] = {"x": CX, "y": 3.4, "z": CZ, "esc": 0.5 * ease((t - M["impacto"]) / 0.3)}
    if M["motorista"] <= t < M["entao"]:
        pz_ = pose(S_HIT); c = local((pz_["kx"], pz_["kz"]), pz_["ty"], 3.0, 5.5)
        st["zona"] = {"x": c[0], "z": c[1], "yaw": pz_["ty"], "w": 3.4, "d": 12, "op": 0.25 + 0.2 * (0.5 + 0.5 * math.sin(t * 6))}
    st["cam"] = cam_de(nome, t, s, car, p)
    meio = local((p["kx"], p["kz"]), p["ty"], 0, 6)
    td = local((p["kx"], p["kz"]), p["ty"], 1.32, 12.55)
    pz_ = pose(S_HIT); zc = local((pz_["kx"], pz_["kz"]), pz_["ty"], 3.0, 5.5)
    st["proj"] = [[car["x"], 2.4, car["z"]], [meio[0], 4.8, meio[1]], [td[0], 1.6, td[1]],
                  [CX + 0.2, 1.2, car["z"] - 10], [zc[0], 0.5, zc[1]], [p["px"], 4.6, p["pz"] - 3]]
    return st


# ------------------------------------------------------------------ sobreposições
CARDS = {
    "fechado": cartao(["CARRETA NÃO", "VIRA FECHADO"], tam=78),
    "lei": cartao(["PELA DIREITA, SÓ SE O DA", "FRENTE VAI À ESQUERDA"], tam=54),
    "lei2": cartao(["CTB, ART. 29"], fundo=PRETO, cor_txt=BRANCO, tam=44, pad=22, fonte=F_XBOLD),
    "media": cartao(["INFRAÇÃO MÉDIA · 4 PONTOS"], fundo=VERMELHO, cor_txt=BRANCO, tam=56),
    "media2": cartao(["CTB, ART. 199"], fundo=PRETO, cor_txt=BRANCO, tam=44, pad=22, fonte=F_XBOLD),
    "espera": cartao(["ESPERA A CURVA"], fundo=VERDE, cor_txt=BRANCO, tam=80),
}
CORES = {"passa": VERMELHO, "espera": VERDE, "esquerda": AMARELO_VIVO, "direita": AMARELO_VIVO}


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
    pc, ptr, ptd, pgap, pzona, pcab = [(W / 2 + (p[0] - W / 2) * z, H / 2 + (p[1] - H / 2) * z) if p[2] else (-999, -999) for p in proj]
    if M["voce2"] <= t < M["voce2"] + 0.18:
        img = Image.blend(img, Image.new("RGB", img.size, (255, 255, 255)), 0.6 * (1 - (t - M["voce2"]) / 0.18))
    if M["impacto"] <= t < M["impacto"] + 0.35:
        img = Image.blend(img, Image.new("RGB", img.size, (255, 255, 255)), 0.55 * (1 - (t - M["impacto"]) / 0.35))

    def pergunta(prefixo, t0, tp, te):
        l2 = []
        if t >= tp: l2.append(("PASSA", VERMELHO))
        if t >= te: l2 += [("OU", BRANCO), ("ESPERA?", VERDE)]
        linhas = ([[(prefixo, BRANCO)]] if prefixo else []) + [l2 or [(" ", BRANCO)]]
        titulo(img, linhas, 130, t - t0)

    if t < M["voce2"]:
        if t < T("Você"):                               # 1º quadro já com o dilema (identidade do canal)
            titulo(img, [[("PASSA", VERMELHO), ("OU", BRANCO)], [("ESPERA?", VERDE)]], 130, 1.0, tam=150)
            rotulo(img, "VOCÊ", pc[0], pc[1] - 60, VERMELHO, 1.0, tam=88)
            rotulo(img, "CARRETA", ptr[0], ptr[1] - 40, AMARELO_VIVO, 1.0, tam=80)
        elif t < T("passa"):
            rotulo(img, "CARRETA", ptr[0], ptr[1] - 40, AMARELO_VIVO, t - T("Você"))
        if t >= T("Você"):
            rotulo(img, "VOCÊ", pc[0], pc[1] - 40, VERMELHO, t - T("Você"))
        if t >= T("Você"):
            l1 = [("PASSA", VERMELHO), ("OU", BRANCO)]
            l2 = [("ESPERA?", VERDE)]
            titulo(img, [l1, l2], 130, 1.0, tam=150)
    elif t < M["decide"]:
        if t >= M["espaco"] and pgap[1] > 330:
            rotulo(img, "ESPAÇO?", pgap[0], pgap[1], AMARELO_VIVO, t - M["espaco"], tam=84)
    elif t < M["se"]:
        pergunta("DECIDE VOCÊ", M["decide"], M["passa2"], M["espera2"])
        if t >= M["passa2"] and pgap[1] > 330:
            rotulo(img, "PASSA", pgap[0], pgap[1], VERMELHO, t - M["passa2"])
        if t >= M["espera2"]:
            rotulo(img, "ESPERA", pc[0], pc[1] - 40, VERDE, t - M["espera2"])
    elif t < M["carreta2"]:
        if t >= M["armadilha"] and t < M["olha"]:
            rotulo(img, "ARMADILHA", pc[0], pc[1] - 50, VERMELHO, t - M["armadilha"], tam=88)
        if t >= M["seta"]:
            rotulo(img, "SETA PRA DIREITA →", min(ptd[0], W - 330), ptd[1] - 120, AMARELO_VIVO, t - M["seta"], tam=70)
    elif t < M["motorista"]:
        if t < M["e_quando"]:
            colar_animado(img, CARDS["fechado"], W / 2, 110, t - M["carreta2"])
        if t >= M["impacto"]:
            rotulo(img, "VOCÊ", pc[0], pc[1] - 50, VERMELHO, t - M["impacto"], tam=88)
    elif t < M["pela2"]:
        rotulo(img, "PONTO CEGO", pzona[0], pzona[1] - 30, VERMELHO, t - M["motorista"] - 0.3, tam=84)
    elif t < M["entao"]:
        colar_animado(img, CARDS["lei"], W / 2, 110, t - M["pela2"])
        colar_animado(img, CARDS["lei2"], W / 2, 290, t - M["pela2"] - 0.5)
        if M["aqui"] <= t < M["media"]:
            rotulo(img, "SETA: DIREITA", min(ptd[0], W - 280), ptd[1] - 120, AMARELO_VIVO, t - M["aqui"], tam=74)
        if t >= M["media"]:
            colar_animado(img, CARDS["media"], W / 2, 400, t - M["media"])
            colar_animado(img, CARDS["media2"], W / 2, 540, t - M["media"] - 0.5)
    else:
        colar_animado(img, CARDS["espera"], W / 2, 110, t - M["entao"])
        if t >= M["dez"]:
            rotulo(img, "10 SEGUNDOS", pc[0], pc[1] - 50, VERDE, t - M["dez"], tam=80)

    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…").replace("...", ""), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
    return img


# ------------------------------------------------------------------ som
def trilha_sfx(ts, estados, caminho):
    import sfx
    tr = sfx.Trilha(DUR)
    tr.add(0, sfx.estrada(DUR + 1), 0.04)
    tr.add(M["impacto"] - 0.9, sfx.freada(0.9), 0.7)
    tr.add(M["impacto"], sfx.batida(), 1.5)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.28)
    for i, p in enumerate([M["espaco"], M["seta"], M["motorista"] + 0.3, M["media"]]):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.28)
    tr.add(M["armadilha"], sfx.errado(), 0.45)
    tr.add(M["entao"], sfx.certo(), 0.4)
    ant = False
    for t, e in zip(ts, estados):                       # tique-taque do pisca da carreta
        on = bool(e["rig"]["on"]) and M["olha"] <= t < M["carreta2"]   # só no close do pisca
        if on != ant:
            tr.add(t, sfx.pisca_tic(), 0.28)
        ant = on
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("audio:", os.path.basename(AUDIO), "DUR", round(DUR, 2))
    so = sys.argv[1:] and sys.argv[1] == "preview"
    if so:
        ts = [float(x) for x in os.environ.get("TS", "1 3 4.6 7.5 8.8 11 14 16.8 19 21 24 27 29.8 31 32.5 35 39.5 41.5 44 46").split()]
    else:
        ts = [i / FPS for i in range(int(math.ceil(DUR * FPS)))]
    estados = [estado(t) for t in ts]
    SFX = os.path.join(TMP, "sfx.wav")
    if os.environ.get("SO_AUDIO"):
        trilha_sfx(ts, estados, SFX)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", AUDIO, "-i", SFX, "-filter_complex", "[0:a]" + MIX.format(s=1),
                        os.path.join(TMP, "mix_teste.wav")], check=True)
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
           "-i", "-", "-i", AUDIO, "-i", SFX, "-filter_complex", "[1:a]" + MIX.format(s=2) + f",apad=whole_dur={DUR}[a]",
           "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-t", f"{DUR:.2f}", "-movflags", "+faststart", SAIDA]
    pp = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i, t in enumerate(ts):
        img = Image.open(os.path.join(frames, f"{i+1:06d}.jpg")).convert("RGB")
        pp.stdin.write(sobrepor(img, t, projs[i]).tobytes())
    pp.stdin.close(); pp.wait()
    print("OK", SAIDA)
