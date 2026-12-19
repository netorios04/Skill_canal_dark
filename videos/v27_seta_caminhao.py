#!/usr/bin/env python3
"""v27 "O caminhão da frente ligou a seta da esquerda. Ele tá te deixando passar?" — ESTILO V2.
Pista simples (mundo 'estrada'), carreta articulada lenta (s.rig, cinemática do v03) e você no conversível atrás.
Mostra o carro escondido vindo de frente, a carreta virando à esquerda bem na hora que você sai, a seta da direita
(costume) e o certo. O vídeo corta em "...a pergunta volta:" e o começo fecha o loop.
Uso: python3 v27_seta_caminhao.py [preview]   (TS="1 2 3" escolhe os tempos da prévia)"""
import os, sys, json, math, subprocess, re
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor")); sys.path.insert(0, AQUI)
import motor
from motor import (ease, lerp, cartao, colar_animado, palavra_grande, titulo, palavra_em, alinhar_roteiro, rotulo,
                   PRETO, BRANCO, VERDE, VERMELHO, AMARELO_VIVO, W, H, FPS)
import grafico2 as g2
from PIL import Image, ImageDraw

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v27_caminhao_seta_esquerda.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v27_narracao.mp3")
PAL_TODO = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v27_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
_ifim = [i for i, p in enumerate(PAL_TODO) if _n(p[0]) == "volta"][-1]
PAL = PAL_TODO[:_ifim + 1]
DUR = PAL[-1][2] + 0.15
TMP = os.path.join(AQUI, "_tmp_v27"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "27_seta_caminhao.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")
VERDE_CLARO = (74, 222, 128)
VERM_CLARO = (248, 113, 113)
AMARELO = (250, 204, 21)


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


def _cl(x):
    return max(0.0, min(1.0, x))


M = {k: T(*v) if isinstance(v, tuple) else T(v) for k, v in {
    "seta": ("seta", 1), "esq": ("esquerda", 1), "deixando": ("deixando", 1), "pista": ("Pista", 1), "carreta": "carreta",
    "minutos": "minutos", "repente": "repente", "seta2": ("seta", 2), "decide": "Decide", "comenta": "comenta",
    "passa": ("passa", 1), "espera": ("espera", 1), "muita": "Muita", "pode": ("pode", 1), "mas": "Mas", "costume": ("costume", 1),
    "contrario": "contrário", "nao": ("não", 1), "vem": "vem", "pior": "pior", "ele": ("ele", 2), "virar": "virar",
    "hora": "hora", "sai": "sai", "o_sinal": "sinal", "direita": ("direita", 1), "costume2": ("costume", 2),
    "codigo": "Código", "errado": "errado", "responsa": "responsabilidade", "certo": "certo", "seta_c": ("seta", 5),
    "espera2": ("espera", 2), "mesmo": ("mesmo", 1), "direita2": ("direita", 2), "passa3": ("passa", 3),
    "enxergar": "enxergar", "livre": "livre", "sobra": "sobra", "porque": "Porque"}.items()}
M["e_pior"] = M["pior"] - 0.45

# ------------------------------------------------------------------ cinemática (carreta do v03)
LD = 1.8
KP, L2 = 0.5, 10.5
V = 13.0                                 # carreta lenta, ~47 km/h
GAP = 9.5                                # você atrás da traseira dela


def _hist(pts):
    pts = np.array(pts)
    ss = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
    out, R = [], None
    for i in range(len(pts)):
        j = min(i + 1, len(pts) - 1); v = pts[j] - pts[max(j - 1, 0)]
        yaw = math.atan2(-v[0], -v[1])
        f = np.array([-math.sin(yaw), -math.cos(yaw)])
        K = pts[i] + KP * f
        if R is None: R = K - L2 * f
        u = K - R; R = K - L2 * u / np.linalg.norm(u)
        out.append((pts[i][0], pts[i][1], yaw, K[0], K[1], math.atan2(-(K - R)[0], -(K - R)[1])))
    h = np.array(out); h[:, 2] = np.unwrap(h[:, 2]); h[:, 5] = np.unwrap(h[:, 5])
    return ss, h


RETA = _hist([(LD, z) for z in np.arange(30, -1500, -0.25)])
ZV, RV = -300.0, 10.0                    # onde ela vira à esquerda (entrada de fazenda)
_vira = [(LD, z) for z in np.arange(30, ZV, -0.1)]
for i in range(300):
    a = math.pi / 2 * i / 300; _vira.append((LD - RV + RV * math.cos(a), ZV - RV * math.sin(a)))
_vira += [(x, ZV - RV) for x in np.arange(LD - RV, LD - RV - 60, -0.1)]
VIRA = _hist(_vira)


def pose(s, tr=RETA):
    ss, h = tr
    return {k: float(np.interp(s, ss, h[:, i])) for i, k in enumerate(("px", "pz", "yaw", "kx", "kz", "ty"))}


def local(o, ang, lx, lz):
    return (o[0] + lx * math.cos(ang) + lz * math.sin(ang), o[1] - lx * math.sin(ang) + lz * math.cos(ang))


def traseira(p, lx=0.0):
    return local((p["kx"], p["kz"]), p["ty"], lx, 12.6)


def cena(t):
    for nome, a in (("loop", M["porque"]), ("certo", M["certo"] - 0.1), ("sinal", M["o_sinal"] - 0.15), ("pior", M["e_pior"]),
                    ("costume", M["muita"]), ("decide", M["decide"]), ("pista", M["pista"])):
        if t >= a:
            return nome
    return "gancho"


def pisca_on(t, hz=1.7):
    return (t * hz) % 1.0 < 0.55


# s da carreta (metros andados) por cena
S_CURVA = 30 - ZV                        # s onde começa a curva


def mundo(t):
    """(pose da carreta, carro você, carros, pisca da carreta)"""
    nome = cena(t)
    car = {"x": LD, "conv": True, "cara": "normal"}
    cars = []
    pis = None
    if nome in ("gancho", "loop", "pista", "decide", "costume", "sinal", "certo"):
        s = 400 + V * t
        p = pose(s)
        car["z"] = traseira(p)[1] + GAP
        if nome in ("gancho", "loop"):
            pis = "esq"; car["cara"] = "nervoso"
        elif nome == "pista":
            car["cara"] = "sono" if t < M["repente"] else "nervoso"
            pis = "esq" if t >= M["seta2"] - 0.3 else None
        elif nome == "decide":
            pis = "esq"; car["cara"] = "nervoso"
        elif nome == "costume":
            pis = "esq"
            if t >= M["nao"] - 1.2:                                 # o carro que vem e você não via
                u = t - (M["nao"] - 1.2)
                cars = [{"x": -LD, "z": p["pz"] - 70 + 26 * u, "yaw": math.pi, "farol": True}]
            car["cara"] = "susto" if t >= M["vem"] else "nervoso"
        elif nome == "sinal":
            pis = "dir"; car["cara"] = "normal"
            if t >= M["errado"] - 0.2:
                car["cara"] = "nervoso"
        elif nome == "certo":
            pis = "esq" if t < M["mesmo"] - 0.1 else "dir"
            car["cara"] = "feliz" if t >= M["livre"] - 0.3 else "normal"
        return p, car, cars, pis
    # pior: ela vira à esquerda bem na hora que você sai pra ultrapassar
    VV = V * 0.75
    s0 = S_CURVA - VV * (M["sai"] + 0.1 - M["e_pior"])
    u = t - M["e_pior"]
    p = pose(s0 + VV * u, VIRA)
    zc = traseira(pose(s0, VIRA))[1] + GAP - VV * u
    pis = "esq"
    ts = M["sai"] - 0.35
    if t >= ts:                                          # você sai pra ultrapassar...
        k = t - ts
        frea = max(0.0, t - (M["sai"] + 0.55))
        zc -= 2.6 * k * k - 3.5 * frea * frea
        car["x"] = lerp(LD, -LD + 0.2, ease(_cl(k / 1.1)))
        car["yaw"] = 0.12 * math.sin(math.pi * _cl(k / 1.1))
        car["freio"] = frea > 0
        car["cara"] = "susto"
    car["z"] = zc
    return p, car, cars, pis


# ------------------------------------------------------------------ câmeras
CORTES_CAM = sorted([
    (0, "tras"), (M["pista"], "drone"), (M["minutos"] - 0.2, "rosto"), (M["repente"], "tras_baixo"), (M["decide"], "alto"),
    (M["muita"], "tras"), (M["mas"], "rosto"), (M["contrario"] - 0.3, "revela"), (M["e_pior"], "drone_vira"),
    (M["sai"] - 0.5, "tras_alto"), (M["o_sinal"] - 0.15, "tras_baixo"), (M["costume2"] - 0.2, "rosto"),
    (M["errado"] - 0.2, "alto"), (M["certo"] - 0.1, "tras"), (M["mesmo"] - 0.1, "tras_baixo"), (M["enxergar"] - 0.2, "revela_livre"),
    (M["porque"], "tras")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["pista"], M["decide"], M["muita"], M["e_pior"], M["o_sinal"] - 0.15, M["certo"] - 0.1, M["porque"]]


def camera_nome(t):
    return [n for c, n in CORTES_CAM if c <= t][-1]


def camera(t, p, car):
    c0 = [c for c, _ in CORTES_CAM if c <= t][-1]
    nome = camera_nome(t); u = t - c0
    cx, cz = car["x"], car["z"]
    tz = traseira(p)[1]
    if nome == "tras":                       # atrás de você, a carreta tampando a vista
        return {"x": cx + 0.9, "y": 2.9, "z": cz + 8.0 - 0.3 * min(u, 4), "lx": cx - 0.3, "ly": 2.0, "lz": cz - 30, "fov": 50}
    if nome == "tras_baixo":                 # colado: a lanterna e a seta da carreta grandes
        dx = 1.5 if cena(t) == "sinal" else -1.3
        return {"x": cx + dx, "y": 2.3, "z": cz + 5.2, "lx": cx + 0.5 * dx, "ly": 1.5, "lz": tz - 8, "fov": 46}
    if nome == "tras_alto":
        return {"x": cx + 4.0, "y": 8.5, "z": cz + 14, "lx": LD - 2.5, "ly": 0.5, "lz": cz - 22, "fov": 52}
    if nome == "drone":
        return {"x": 14 - 0.5 * u, "y": 17, "z": cz + 10, "lx": 0.0, "ly": 0, "lz": cz - 22, "fov": 50}
    if nome == "rosto":                      # seu rosto, pelo para-brisa
        return {"x": cx - 0.5, "y": 1.95, "z": cz - 2.9, "lx": cx - 0.4, "ly": 1.7, "lz": cz, "fov": 44}
    if nome == "alto":
        return {"x": -4.0 + 0.3 * u, "y": 12.0, "z": cz + 13, "lx": cx, "ly": 0.5, "lz": cz - 14, "fov": 50}
    if nome == "revela":                     # alto, do lado: o carro escondido atrás da carreta
        return {"x": -7.0, "y": 16.0, "z": cz + 10, "lx": 0.6, "ly": 0.0, "lz": cz - 45, "fov": 52}
    if nome == "drone_vira":
        return {"x": 9.0, "y": 19.0, "z": p["pz"] + 34, "lx": -1.0, "ly": 0.0, "lz": p["pz"] + 2, "fov": 54}
    if nome == "revela_livre":
        return {"x": -2.5, "y": 24.0, "z": cz + 18, "lx": 0.0, "ly": 0.0, "lz": cz - 60, "fov": 52}
    raise ValueError(nome)


def estado(t):
    p, car, cars, pis = mundo(t)
    nome = cena(t)
    tubo = None
    if nome == "certo" and t >= M["enxergar"] - 0.2:
        tubo = {"pts": [[LD - 0.4, car["z"] - 2], [-LD, car["z"] - 14], [-LD, car["z"] - 90], [-LD, car["z"] - 110]],
                "cor": "#22c55e", "prog": ease(_cl((t - M["enxergar"] + 0.2) / 1.4)), "r": 0.4}
    if nome == "pior" and M["virar"] - 0.2 <= t < M["sai"] - 0.4:
        tubo = {"pts": [[LD, ZV + 14], [LD, ZV], [LD - RV + RV * math.cos(0.8), ZV - RV * math.sin(0.8)], [LD - RV, ZV - RV],
                        [LD - RV - 14, ZV - RV]], "cor": "#ef4444", "prog": ease(_cl((t - M["virar"] + 0.2) / 1.2)), "r": 0.35}
    rig = {**p, "pisca": pis, "on": pisca_on(t)}
    cam = camera(t, p, car)
    st = {"mundo": "estrada", "look": "v2", "contorno": True, "truck": None, "rig": rig, "onc": None, "arrow": None, "zona": None,
          "xis": None, "pick": None, "tri": None, "trucks": {}, "placa": None, "fimFaixa": None, "moto": None, "fum": None,
          "tubo": tubo, "car": car, "peds": [], "freada": None, "cars": cars, "cam": cam}
    te = traseira(p, -1.32); td = traseira(p, 1.32)
    oc = cars[0] if cars else {"x": 0, "z": 9e3}
    st["proj"] = [[te[0], 1.05, te[1]], [td[0], 1.05, td[1]], [car["x"], 1.2, car["z"]], [car["x"] - 0.35, 2.05, car["z"] + 0.1],
                  [oc["x"], 1.2, oc["z"]], [p["px"], 3.4, p["pz"] - 2.5]]
    return st


# ------------------------------------------------------------------ 2D
def _c(linhas, fundo, cor=BRANCO, tam=56):
    return cartao(linhas if isinstance(linhas, list) else [linhas], fundo=fundo, cor_txt=cor, tam=tam)


CARDS = {
    "dez": _c("10 MINUTOS ATRÁS DELA", BRANCO, PRETO, 50), "passa": _c("PASSA", VERDE, tam=70), "espera": _c("ESPERA", VERMELHO, tam=70),
    "muita": _c(["MUITA GENTE ENTENDE:", "\"PODE PASSAR\""], BRANCO, PRETO, 50),
    "costume": _c("NO COSTUME DA ESTRADA:", AMARELO_VIVO, PRETO, 50),
    "vem": _c("NÃO PASSA, QUE VEM CARRO", VERMELHO, BRANCO, 52),
    "pior": _c("E TEM COISA PIOR...", BRANCO, PRETO, 56), "vira": _c("ELE PODE ESTAR VIRANDO", VERMELHO, BRANCO, 52),
    "direita": _c(["SETA DA DIREITA =", "\"PODE PASSAR\""], VERDE, BRANCO, 54),
    "codigo": _c("É COSTUME, NÃO TÁ NO CÓDIGO", BRANCO, PRETO, 46),
    "c_esq": _c("SETA DA ESQUERDA: ESPERA", VERMELHO, BRANCO, 52),
    "c_dir": _c(["SETA DA DIREITA: SÓ PASSA", "COM A PISTA LIVRE"], BRANCO, PRETO, 50),
    "sobra": _c("COM ESPAÇO DE SOBRA", VERDE, BRANCO, 56),
}
CORES = {"esquerda": AMARELO_VIVO, "seta": AMARELO_VIVO, "passa": VERDE_CLARO, "passar": VERDE_CLARO, "espera": VERM_CLARO,
         "contrário": VERMELHO, "carro": VERMELHO, "pior": VERMELHO, "virar": VERMELHO, "direita": VERDE_CLARO,
         "costume": AMARELO_VIVO, "código": AMARELO_VIVO, "errado": VERMELHO, "responsabilidade": VERMELHO, "sua": VERMELHO,
         "livre": VERDE_CLARO, "sobra": VERDE_CLARO, "lenta": AMARELO_VIVO}


def punch(img, t):
    c = max([c for c in CORTES if c <= t], default=-9)
    k = (t - c) / 0.3
    if k < 1:
        z = 1 + 0.07 * (1 - ease(k))
        w, h = img.size
        cw, ch = int(w / z), int(h / z)
        x0, y0 = (w - cw) // 2, (h - ch) // 2
        img = img.crop((x0, y0, x0 + cw, y0 + ch)).resize((w, h), Image.BILINEAR)
    dg = t - (M["sai"] + 0.5)
    if 0 <= dg < 0.3:
        a = 18 * (1 - dg / 0.3)
        img = img.transform(img.size, Image.AFFINE, (1, 0, int(a * math.sin(dg * 90)), 0, 1, int(a * math.cos(dg * 70))),
                            resample=Image.BILINEAR)
    return img


def sobrepor(img, t, proj):
    img = punch(img, t)
    nome, cn = cena(t), camera_nome(t)
    P = lambda i: tuple(proj[i][:2])

    def tit(linhas, t0, tam=110, fixo=False):
        titulo(img, linhas, 130, 9 if fixo else t - t0, tam=tam)

    def card(k, t0, y=120, x=None):
        colar_animado(img, CARDS[k], x or W / 2, y, t - t0)

    def ok(*i):
        return all(proj[j][2] for j in i)

    if nome in ("gancho", "loop"):
        if nome == "gancho":
            tit([[("SETA PRA ESQUERDA:", BRANCO)], [("PODE PASSAR?", VERMELHO)]], 0, fixo=True)
            if ok(0) and t >= M["seta"] - 0.1:
                g2.aponta(img, "SETA DA ESQUERDA", P(0), (W * 0.36, P(0)[1] - 330), t - M["seta"] + 0.1, tam=72)
            if ok(3) and t >= M["deixando"] - 0.3:
                g2.balao(img, "POSSO IR?", P(3), t - M["deixando"] + 0.3, tam=60, lado=1, dy=-200)
    elif nome == "pista":
        if t >= M["minutos"] - 0.3:
            card("dez", M["minutos"] - 0.3)
        if ok(0) and t >= M["seta2"] - 0.2:
            g2.aponta(img, "PISCOU PRA ESQUERDA", P(0), (W * 0.42, P(0)[1] - 340), t - M["seta2"] + 0.2, tam=70)
    elif nome == "decide":
        tit([[("PASSA OU", BRANCO)], [("ESPERA?", VERMELHO)]], M["decide"])
        if t >= M["passa"] - 0.1:
            colar_animado(img, CARDS["passa"], W * 0.3, 1150, t - M["passa"] + 0.1)
        if t >= M["espera"] - 0.1:
            colar_animado(img, CARDS["espera"], W * 0.7, 1150, t - M["espera"] + 0.1)
    elif nome == "costume":
        if t < M["mas"]:
            card("muita", M["muita"])
        elif t < M["contrario"] - 0.3:
            card("costume", M["mas"])
        else:
            g2.carimbo(img, ["É O CONTRÁRIO"], W / 2, 330, t - M["contrario"] + 0.3, tam=110)
            if t >= M["nao"] - 0.1:
                card("vem", M["nao"] - 0.1, 1170)
            if ok(4) and t >= M["vem"] - 0.1:
                g2.aponta(img, "VOCÊ NÃO VIA ESSE", P(4), (W * 0.42, P(4)[1] - 300), t - M["vem"] + 0.1, cor=VERM_CLARO, tam=66)
    elif nome == "pior":
        card("pior", M["e_pior"])
        if t >= M["virar"] - 0.2:
            card("vira", M["virar"] - 0.2, 250)
        if ok(2) and t >= M["sai"] + 0.45:
            g2.onomatopeia(img, "IIIIH!", P(2)[0], P(2)[1] - 320, t - M["sai"] - 0.45, tam=150, rot=-8, dur=1.0)
    elif nome == "sinal":
        if t < M["costume2"] - 0.2:
            card("direita", M["direita"] - 0.2)
            if ok(1) and t >= M["direita"] - 0.2 and cn == "tras_baixo":
                g2.aponta(img, "SETA DA DIREITA", P(1), (W * 0.62, P(1)[1] - 340), t - M["direita"] + 0.2, cor=VERDE_CLARO, tam=70)
        else:
            card("codigo", M["costume2"] - 0.2)
        if t >= M["responsa"] - 0.2:
            g2.carimbo(img, ["A CULPA", "É SUA"], W / 2, 600, t - M["responsa"] + 0.2, tam=120)
    elif nome == "certo":
        card("c_esq", M["certo"] - 0.1)
        if t >= M["mesmo"] - 0.1:
            card("c_dir", M["mesmo"] - 0.1, 250)
        if t >= M["sobra"] - 0.2:
            card("sobra", M["sobra"] - 0.2, 440)
        if ok(0) and cn == "tras" and t >= M["seta_c"] - 0.1:
            g2.aponta(img, "ESPERA", P(0), (W * 0.36, P(0)[1] - 330), t - M["seta_c"] + 0.1, cor=VERM_CLARO, tam=76)
    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…\""), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
    return img


# ------------------------------------------------------------------ som
def trilha_sfx(caminho):
    import sfx
    tr = sfx.Trilha(DUR)
    tr.add(0, sfx.estrada(DUR + 0.3), 0.045)   # fundo bem baixo (sem chiado)
    tr.add(0, sfx.motor_ronco(DUR + 0.3, 40, 70), 0.03)
    t0 = 0.0
    while t0 < DUR - 0.2:                                   # tic-tac do pisca da carreta
        momento = t0 < M["pista"] or M["seta2"] - 0.3 <= t0 < M["passa"] or M["pior"] <= t0 < M["sai"] + 0.8 or cena(t0) == "loop"
        if mundo(t0)[3] and momento:                          # só quando a seta é o assunto (não o vídeo todo)
            tr.add(t0, sfx.pisca_tic(), 0.16)
        t0 += 1 / 1.7
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.35)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.12, sfx.whoosh(0.25), 0.16)
    tr.add(M["vem"] - 0.6, sfx.buzina_carro(0.9), 0.35)
    tr.add(M["contrario"] - 0.3, sfx.errado(), 0.35)
    tr.add(M["sai"] + 0.45, sfx.freada(1.0), 0.5)
    tr.add(M["sai"] + 0.5, sfx.buzina_caminhao(1.0), 0.4)
    tr.add(M["responsa"] - 0.2, sfx.errado(), 0.35)
    tr.add(M["sobra"] - 0.2, sfx.certo(), 0.35)
    for i, p in enumerate([M["minutos"] - 0.3, M["passa"] - 0.1, M["espera"] - 0.1, M["muita"], M["mas"], M["nao"] - 0.1, M["e_pior"],
                           M["virar"] - 0.2, M["direita"] - 0.2, M["costume2"] - 0.2, M["certo"] - 0.1, M["mesmo"] - 0.1]):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.32)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    prev = sys.argv[1:] and sys.argv[1] == "preview"
    ts = ([float(x) for x in os.environ.get("TS", "0.5 2.0 3.6 5.0 7.5 9.9 11.0 12.9 14.5 17.0 19.5 20.9 22.5 24.0 25.4 26.2 26.6 28.0 30.5 32.6 35.2 37.0 39.0 41.0 43.0 44.3 45.5 46.6").split()]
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
