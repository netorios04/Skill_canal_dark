#!/usr/bin/env python3
"""v34 "Um cachorro foi atropelado bem na sua frente. Você pega ele no colo ou não?" — ESTILO V2
(contorno, closes colados, corte a cada ~1,5 s, etiquetas amarelas). Rua de bairro (mundo 'bairro'), de dia.
Um carro cinza atropela um vira-lata caramelo e nem para; você, logo atrás, para e desce.
O vídeo termina em "...você pega no colo?" e o começo fecha o loop (o cachorro entrando na rua).
Uso: python3 v34_cachorro.py [preview]   (TS="1 2 3" escolhe os tempos da prévia)"""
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
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v34_cachorro_atropelado.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v34_narracao.mp3")
PAL = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v34_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
DUR = PAL[-1][2] + 0.2
TMP = os.path.join(AQUI, "_tmp_v34"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "34_cachorro.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")
VERDE_CLARO = (74, 222, 128)
VERM_CLARO = (248, 113, 113)


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


def _cl(x):
    return max(0.0, min(1.0, x))


M = {k: T(*v) if isinstance(v, tuple) else T(v) for k, v in {
    "atropelado": "atropelado", "voce": ("Você", 1), "o_carro": ("O", 1), "para": "para", "o_cao": ("O", 2),
    "chorando": "chorando", "desce": "desce", "comenta": "Comenta", "nao": ("Não", 2), "com": ("Com", 1),
    "manso": "manso", "morde": "morde", "machucou": "machucou", "coluna": "coluna", "piorar": "piorar",
    "certo": "certo", "alerta": "pisca-alerta", "cuidado": "cuidado", "se": ("Se", 2), "rodoviaria": "rodoviária",
    "chega": "Chega", "baixo": "baixo", "cobre": "Cobre", "focinho": "focinho", "depois": "Depois", "toalha": "toalha",
    "papelao": "papelão", "dobrar": "dobrar", "leva": "leva", "veterinario": "veterinário", "agua": "água",
    "remedio": "remédio", "entao": "Então", "voce_f": ("você", 4)}.items()}

# ------------------------------------------------------------------ geometria (rua de bairro: pista de 7 m em z, mão dupla)
LD = 1.75                    # sua faixa (indo pra -z)
ZH = -20.0                   # onde o cachorro é atingido
TH = M["atropelado"] + 0.18  # instante da batida
VC = 7.0                     # carro cinza e você, ~25 km/h (rua de bairro)
DOG = (0.9, ZH - 3.0)        # onde o cachorro fica caído
CINZA = "#8d939c"
Z1 = ZH + 16.3 - VC * TH     # você quando começa a frear
DF = 0.93
ZS = Z1 - VC * DF / 2        # onde você para (~4 m atrás do ponto da batida)
VCX = (1.0, DOG[1] + 1.15)   # onde você se agacha (de frente pro cachorro)


def atropelo(t):
    """(cachorro, carro cinza, você no carro) na sequência da batida; t no relógio do gancho"""
    if t < TH:
        x = min(1.4 + 2.2 * (TH - t), 4.2)
        dog = {"x": x, "z": ZH, "yaw": math.pi / 2, "anda": 1.0 if x < 4.2 else 0.3, "fase": t * 14, "rabo": 0.5}
    else:
        k = ease(_cl((t - TH) / 0.6))
        dog = {"x": lerp(1.4, DOG[0], k), "z": lerp(ZH, DOG[1], k), "yaw": math.pi / 2 + 2.2 * k - 2.2 * k * k,
               "gira": 0.0, "deitado": _cl((t - TH) / 0.35), "y": 0.45 * math.sin(math.pi * _cl((t - TH) / 0.45))}
    cinza = {"x": LD, "z": ZH + 2.3 - VC * (t - TH), "cor": CINZA, "freio": TH < t < TH + 0.45}
    if t < TH:
        zc = ZH + 16.3 - VC * t
    elif t < TH + DF:
        u = t - TH; zc = Z1 - (VC * u - VC * u * u / (2 * DF))
    else:
        zc = ZS
    eu = {"x": LD, "z": zc, "freio": TH < t < TH + DF + 0.6}
    return dog, cinza, eu


def caido(t, choro=True, **kw):
    d = {"x": DOG[0], "z": DOG[1], "yaw": math.pi / 2, "deitado": 1.0}
    if choro:
        d["cabX"] = -0.18 - 0.12 * abs(math.sin(t * 3.1))
    d.update(kw)
    return d


def agachado(t, **kw):
    v = {"x": VCX[0], "z": VCX[1], "yaw": 0.0, "agacha": 1.0, "bracos": 0.85, "cara": "nervoso", "cabeca": 0.35}
    v.update(kw)
    return v


def cena(t):
    for nome, a in (("loop", M["entao"]), ("vet", M["leva"] - 0.1), ("toalha", M["depois"]), ("pano", M["cobre"]),
                    ("chega", M["chega"]), ("certo", M["certo"] - 0.14), ("nao", M["nao"]), ("comenta", M["comenta"]),
                    ("acontece", M["o_carro"])):
        if t >= a:
            return nome
    return "gancho"


T_DECIDE = M["voce"] - 0.2


def estado_cena(t):
    """(cachorro, carros, seu carro, você a pé)"""
    nome = cena(t)
    parado = {"x": LD, "z": ZS, "porta": 1.0, "vazio": True}
    if nome == "gancho":
        if t < T_DECIDE:
            dog, cinza, eu = atropelo(t)
            return dog, [cinza], eu, None
        return caido(t), [], parado, agachado(t)
    if nome == "loop":
        r = (t - DUR) * 0.45
        dog, cinza, eu = atropelo(r)
        return dog, [cinza], eu, None
    if nome == "acontece":
        tau = TH + 0.5 + (t - M["o_carro"])                     # replay: logo depois da batida
        dog, cinza, eu = atropelo(tau)
        if t >= M["o_cao"]:
            dog = caido(t)
        eu["porta"] = ease(_cl((t - M["desce"]) / 0.4))
        voce = None
        if t >= M["desce"] + 0.35:                               # desce e vai até o cachorro
            eu["vazio"] = True
            u = _cl((t - M["desce"] - 0.35) / 1.3)
            x0, z0 = LD - 1.35, ZS - 0.3
            voce = {"x": lerp(x0, VCX[0], ease(u)), "z": lerp(z0, VCX[1], ease(u)), "yaw": -0.15 * (1 - u),
                    "anda": 1.0 if u < 1 else 0.0, "fase": t * 9, "cara": "susto", "agacha": 0.9 * _cl((t - M["desce"] - 1.6) / 0.4)}
        return dog, [cinza] if cinza["z"] > ZH - 60 else [], eu, voce
    if nome == "comenta":
        return caido(t), [], parado, agachado(t)
    if nome == "nao":
        mo = M["morde"]
        k = _cl((t - mo + 0.12) / 0.18) * (1 - _cl((t - mo - 0.7) / 0.4))
        dog = caido(t, choro=abs(t - mo) > 0.8, cabX=-0.5 * k - 0.15, cabY=0.6 * k)
        rec = _cl((t - mo + 0.05) / 0.2)
        v = agachado(t, bracos=0.85 * (1 - rec) + 0.15 * rec, recua=rec, cara="susto" if rec > 0 else "nervoso")
        return dog, [], parado, v
    if nome == "certo":                                          # pisca-alerta, olho nos carros
        v = {"x": LD - 1.5, "z": ZS - 1.6, "yaw": 0.0, "cara": "nervoso", "olha": 0.5 * math.sin(t * 1.4)}
        cars = []
        if t >= M["cuidado"] - 0.4:
            cars = [{"x": -LD, "z": DOG[1] - 6 + 6.0 * (t - M["cuidado"]), "yaw": math.pi, "cor": "#2f6fb0"}]
        return caido(t), cars, {**parado, "pisca": "alerta", "on": int(t * 2.6) % 2 == 0}, v
    if nome == "chega":                                          # devagar, falando baixo
        u = _cl((t - M["chega"]) / 2.2)
        x0, z0 = LD - 1.5, ZS - 1.6
        v = {"x": lerp(x0, VCX[0], u), "z": lerp(z0, VCX[1], u), "yaw": 0.0, "anda": 0.45 if u < 1 else 0, "fase": t * 5,
             "agacha": 0.35 + 0.65 * _cl((t - M["chega"] - 2.0) / 0.4), "bracos": 0.3, "cara": "normal", "cabeca": 0.25}
        return caido(t), [], {**parado, "pisca": "alerta", "on": int(t * 2.6) % 2 == 0}, v
    if nome == "pano":
        p = t >= M["cobre"] + 0.4
        return caido(t, choro=not p, pano=p), [], {**parado, "pisca": "alerta", "on": int(t * 2.6) % 2 == 0}, \
            agachado(t, bracos=0.6, cara="normal")
    if nome == "toalha":
        return caido(t, choro=False, pano=True, toalha=t >= M["toalha"] - 0.25), [], \
            {**parado, "pisca": "alerta", "on": int(t * 2.6) % 2 == 0}, agachado(t, bracos=0.6, cara="normal")
    if nome == "vet":                                            # cachorro no banco de trás, a caminho do veterinário
        u = t - (M["leva"] - 0.1)
        cz = ZS - 30 - VC * u
        dog = {"x": LD + 0.1, "y": 1.02, "z": cz + 1.2, "yaw": math.pi / 2, "deitado": 1.0, "pano": True, "toalha": True}
        return dog, [], {"x": LD, "z": cz, "cara": "nervoso"}, None
    raise ValueError(nome)


# ------------------------------------------------------------------ câmeras (corte a cada ~1,5 s, closes colados)
CORTES_CAM = sorted([
    (0, "esquina"), (TH - 0.05, "impacto"), (1.6, "dentro"), (T_DECIDE, "agachado"), (3.45, "lado_cena"),
    (M["o_carro"], "vai_embora"), (M["o_cao"], "cao_close"), (7.6, "esquina2"), (M["desce"] - 0.1, "porta"),
    (M["comenta"], "lado_cena"),
    (M["nao"], "agachado"), (M["com"], "cao_close"), (M["manso"] - 0.1, "agachado"), (M["machucou"] - 0.3, "drone_alto"),
    (M["piorar"] - 0.3, "cao_close"),
    (M["certo"] - 0.14, "esquina2"), (M["alerta"], "traseira"), (M["cuidado"] - 0.2, "drone_alto"), (M["se"], "lado_cena"),
    (M["rodoviaria"] - 0.6, "esquina2"),
    (M["chega"], "anda"), (M["baixo"] - 0.3, "agachado"), (M["cobre"], "cao_close"), (M["focinho"] - 0.3, "focinho"),
    (M["depois"], "drone_alto"), (M["papelao"] - 0.2, "lado_cena"), (M["dobrar"] - 0.2, "cao_close"),
    (M["leva"] - 0.1, "carro_vai"), (M["agua"] - 0.4, "carro_vai2"),
    (M["entao"], "esquina")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["o_carro"], M["comenta"], M["nao"], M["certo"] - 0.14, M["chega"], M["cobre"], M["depois"], M["leva"] - 0.1, M["entao"]]


def camera_nome(t):
    return [n for c, n in CORTES_CAM if c <= t][-1]


def camera(t, eu):
    c0 = [c for c, _ in CORTES_CAM if c <= t][-1]
    nome = camera_nome(t); u = t - c0
    dx, dz = DOG
    cx, cz = eu["x"], eu["z"]
    if nome == "esquina":                # calçada da esquerda, à frente: o cachorro entrando e o carro cinza vindo
        return {"x": -6.0, "y": 3.0, "z": ZH - 10.0, "lx": 0.6, "ly": 0.5, "lz": ZH + 0.5, "fov": 50}
    if nome == "impacto":
        return {"x": -1.8, "y": 0.55, "z": ZH - 4.0, "lx": 1.5, "ly": 0.6, "lz": ZH + 0.5, "fov": 52}
    if nome == "dentro":                 # do seu banco: o cachorro caído lá na frente
        return {"x": cx + 0.35, "y": 2.3, "z": cz + 1.8, "lx": dx, "ly": 0.3, "lz": dz, "fov": 50, "pov": True}
    if nome == "agachado":               # na frente do cachorro, olhando seu rosto
        return {"x": dx - 0.9, "y": 1.05, "z": dz - 1.9, "lx": VCX[0], "ly": 1.05, "lz": VCX[1], "fov": 50}
    if nome == "lado_cena":              # de lado: você agachado com os braços estendidos pro cachorro
        return {"x": -3.3, "y": 1.9, "z": dz + 0.4, "lx": 1.0, "ly": 0.6, "lz": dz + 0.4, "fov": 50}
    if nome == "vai_embora":             # atrás do cachorro: o carro cinza indo embora
        return {"x": 2.6, "y": 1.3, "z": dz + 3.6, "lx": 1.3, "ly": 0.6, "lz": dz - 16, "fov": 50}
    if nome == "cao_close":
        return {"x": dx - 2.0, "y": 0.85, "z": dz + 0.75, "lx": dx - 0.35, "ly": 0.32, "lz": dz, "fov": 44}
    if nome == "focinho":
        return {"x": dx - 1.5, "y": 0.65, "z": dz + 0.5, "lx": dx - 0.45, "ly": 0.3, "lz": dz, "fov": 38}
    if nome == "esquina2":               # do lado esquerdo: o cachorro, você e seu carro atrás
        return {"x": -3.6, "y": 2.6, "z": dz - 4.2, "lx": 1.2, "ly": 0.7, "lz": dz + 3.2, "fov": 52}
    if nome == "porta":
        return {"x": -1.8, "y": 1.7, "z": ZS - 3.6, "lx": 0.6, "ly": 1.1, "lz": ZS - 0.2, "fov": 52}
    if nome == "maos":                   # mãos chegando perto da cabeça do cachorro
        return {"x": -0.7, "y": 1.15, "z": dz + 0.05, "lx": 0.7, "ly": 0.45, "lz": dz - 0.1, "fov": 48}
    if nome == "drone_alto":
        return {"x": 0.2, "y": 7.0, "z": dz + 4.2, "lx": 0.8, "ly": 0, "lz": dz + 0.6, "fov": 50}
    if nome == "traseira":
        return {"x": LD + 0.9, "y": 1.3, "z": ZS + 4.6, "lx": LD - 0.1, "ly": 0.85, "lz": ZS + 1.4, "fov": 50}
    if nome == "rua":                    # um carro passando na outra mão, perto de você
        return {"x": 3.8, "y": 2.0, "z": ZS + 7.5, "lx": -0.5, "ly": 0.9, "lz": ZS - 6, "fov": 50}
    if nome == "anda":
        return {"x": -3.0, "y": 2.0, "z": dz - 3.2, "lx": 1.0, "ly": 0.9, "lz": ZS - 2.5, "fov": 50}
    if nome == "carro_vai":
        return {"x": cx + 2.2, "y": 3.8, "z": cz + 6.0 - 0.3 * u, "lx": cx, "ly": 1.0, "lz": cz, "fov": 50}
    if nome == "carro_vai2":
        return {"x": cx - 2.4, "y": 4.6, "z": cz + 5.2, "lx": cx, "ly": 1.0, "lz": cz + 0.6, "fov": 50}
    if nome == "banco_tras":             # o cachorro no banco de trás, na toalha
        return {"x": cx + 2.0, "y": 2.5, "z": cz + 2.8, "lx": cx, "ly": 1.2, "lz": cz + 0.9, "fov": 50}
    raise ValueError(nome)


def estado(t):
    dog, cars, eu, voce = estado_cena(t)
    car = {"x": eu["x"], "z": eu["z"], "yaw": 0.0, "conv": True, "cara": eu.get("cara", "susto" if cena(t) == "gancho" else "nervoso"),
           "freio": eu.get("freio", False), "pisca": eu.get("pisca"), "on": eu.get("on", False), "porta": eu.get("porta", 0.0),
           "semMot": eu.get("vazio", False)}
    st = {"mundo": "bairro", "look": "v2", "contorno": True, "truck": None, "rig": None, "onc": None, "arrow": None,
          "zona": None, "xis": None, "pick": None, "tri": None, "placa": None, "fimFaixa": None, "moto": None, "fum": None,
          "tubo": None, "car": car, "peds": [], "freada": None, "cars": cars, "cam": camera(t, eu), "pedras": [],
          "dog": dog, "voce": voce}
    v = voce or {"x": 0, "z": 0, "agacha": 0}
    st["proj"] = [[v["x"], 1.85 - 0.42 * v.get("agacha", 0), v["z"]],   # 0 sua cabeça (a pé)
                  [dog["x"], (dog.get("y") or 0) + 0.45, dog["z"]],     # 1 cachorro
                  [dog["x"] - 0.55, (dog.get("y") or 0) + 0.3, dog["z"] - 0.35],  # 2 focinho (cachorro caído)
                  [dog["x"] + 0.2, (dog.get("y") or 0) + 0.45, dog["z"]],         # 3 coluna
                  [cars[0]["x"], 1.6, cars[0]["z"]] if cars else [0, 0, 0]]       # 4 carro cinza
    return st


# ------------------------------------------------------------------ sobreposições
def _c(txt, fundo, cor=BRANCO, tam=56, **kw):
    return cartao([txt], fundo=fundo, cor_txt=cor, tam=tam, **kw)


CARDS = {
    "morde": _c("COM DOR, ATÉ O MAIS MANSO MORDE", BRANCO, PRETO, 40),
    "coluna": _c("COLUNA MACHUCADA: PODE PIORAR", VERMELHO, tam=44),
    "certo": _c("O CERTO É:", VERDE, tam=60),
    "alerta": _c("PISCA-ALERTA + OLHO NOS CARROS", BRANCO, PRETO, 42),
    "rodovia": _c("RODOVIA? POLÍCIA RODOVIÁRIA", BRANCO, PRETO, 46),
    "devagar": _c("DEVAGAR, FALANDO BAIXO", BRANCO, PRETO, 50),
    "pano": _c("PANO NA CABEÇA, FOCINHO LIVRE", BRANCO, PRETO, 42),
    "toalha": _c("TOALHA OU PAPELÃO FIRME", BRANCO, PRETO, 48),
    "dobrar": _c("SEM DOBRAR O CORPO", VERDE, tam=56),
    "nada": _c("SEM ÁGUA · SEM REMÉDIO DE GENTE", VERMELHO, tam=42),
}
CORES = {"atropelado": VERMELHO, "colo": AMARELO_VIVO, "para": VERMELHO, "caído": VERMELHO, "chorando": VERMELHO,
         "desce": AMARELO_VIVO, "não": VERMELHO, "pega": AMARELO_VIVO, "dor": VERMELHO, "morde": VERMELHO, "coluna": VERMELHO,
         "piorar": VERMELHO, "certo": VERDE, "piscaalerta": VERDE, "cuidado": VERDE, "rodovia": AMARELO_VIVO,
         "polícia": VERDE, "rodoviária": VERDE, "devagar": VERDE, "baixo": VERDE, "pano": VERDE, "focinho": VERDE,
         "toalha": VERDE, "papelão": VERDE, "firme": VERDE, "dobrar": VERMELHO, "veterinário": VERDE, "água": VERMELHO,
         "remédio": VERMELHO}

ETIQ = [  # (início, fim, texto) — fatos curtos no topo, só visual
    (M["o_carro"], M["o_cao"], "O CARRO NEM PAROU"),
    (M["o_cao"], M["desce"] - 0.1, "CAÍDO NO ASFALTO"),
    (M["desce"] - 0.1, M["comenta"], "VOCÊ DESCE PRA AJUDAR"),
    (M["leva"] - 0.1, M["agua"] - 0.4, "DIRETO PRO VETERINÁRIO"),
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
    u = t - TH
    if 0 <= u < 0.3:
        a = 18 * (1 - u / 0.3)
        return img.transform(img.size, Image.AFFINE, (1, 0, int(a * math.sin(u * 90)), 0, 1, int(a * 0.6 * math.cos(u * 70))),
                             resample=Image.BILINEAR)
    return img


def sobrepor(img, t, proj):
    img = tremor(punch(img, t), t)
    nome, cn = cena(t), camera_nome(t)

    def card(k, t0, y=120):
        colar_animado(img, CARDS[k], W / 2, y, t - t0)

    def ok(*i):
        return all(proj[j][2] for j in i)

    if nome in ("gancho", "comenta") or (nome == "loop" and t >= M["voce_f"] - 0.05):
        titulo(img, [[("VOCÊ PEGA", BRANCO)], [("NO COLO?", VERMELHO)]], 130, 9, tam=130)
    if nome == "gancho":
        if t < TH and ok(1):
            g2.aponta(img, "CACHORRO!", proj[1][:2], (W * 0.5, proj[1][1] + 360), t + 0.6, cor=AMARELO_VIVO, tam=70)
        if TH <= t < TH + 0.9:
            g2.onomatopeia(img, "TUM!", W * 0.55, 820, t - TH, tam=150, rot=-8)
    elif nome == "acontece":
        if cn == "vai_embora" and ok(4):
            g2.aponta(img, "NEM PAROU", proj[4][:2], (W * 0.3, proj[4][1] - 330), t - M["o_carro"] - 0.3, cor=VERM_CLARO, tam=72)
        if cn == "cao_close" and t >= M["chorando"]:
            g2.onomatopeia(img, "CAÍN!", W * 0.6, 760, t - M["chorando"], tam=120, rot=7)
    elif nome == "comenta":
        if ok(0):
            rotulo(img, "VOCÊ", proj[0][0], proj[0][1] - 130, VERDE, t - M["comenta"] - 0.3, tam=70)
    elif nome == "nao":
        if t < M["com"]:
            g2.carimbo(img, ["NÃO", "PEGA!"], W / 2, 520, t - M["nao"], tam=120)
        elif t < M["machucou"] - 0.3:
            card("morde", M["com"])
            if t >= M["morde"]:
                g2.onomatopeia(img, "NHAC!", W * 0.3, 1060, t - M["morde"], tam=140, rot=-8)
        else:
            card("coluna", M["machucou"] - 0.3)
            if cn == "drone_alto" and ok(3):
                g2.aponta(img, "COLUNA", proj[3][:2], (W * 0.68, proj[3][1] - 300), t - M["coluna"], cor=VERM_CLARO, tam=74)
    elif nome == "certo":
        card("certo", M["certo"] - 0.14)
        if t >= M["alerta"]:
            card("alerta", M["alerta"], 250)
        if t >= M["se"]:
            card("rodovia", M["se"], 370)
    elif nome == "chega":
        card("devagar", M["chega"] + 0.2)
        if t >= M["baixo"] - 0.3 and ok(0):
            g2.balao(img, "calma, calma...", proj[0][:2], t - M["baixo"] + 0.2, tam=56, lado=-1, dy=-260)
    elif nome == "pano":
        card("pano", M["cobre"] + 0.2)
        if cn == "focinho" and ok(2):
            g2.aponta(img, "FOCINHO LIVRE", proj[2][:2], (W * 0.5, proj[2][1] - 380), t - M["focinho"] + 0.3, cor=VERDE_CLARO, tam=70)
    elif nome == "toalha":
        card("toalha", M["toalha"] - 0.2)
        if t >= M["dobrar"] - 0.2:
            card("dobrar", M["dobrar"] - 0.2, 250)
    elif nome == "vet":
        if t >= M["agua"] - 0.4:
            g2.carimbo(img, ["SEM ÁGUA", "SEM REMÉDIO"], W / 2, 560, t - M["agua"] + 0.4, tam=96)
    elif nome == "loop" and t < M["voce_f"] - 0.05:
        if ok(1):
            g2.aponta(img, "CACHORRO!", proj[1][:2], (W * 0.62, proj[1][1] + 330), t - M["entao"] - 0.3, cor=AMARELO_VIVO, tam=70)
    for t0, t1, txt in ETIQ:
        if t0 <= t < t1:
            g2.etiqueta(img, txt, W / 2, 130, t - t0)
    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…"), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
    return img


# ------------------------------------------------------------------ som (ambiente só na abertura e no atropelamento; ≤ 6 pops)
def trilha_sfx(caminho):
    import sfx
    import numpy as np

    def janela(x, fade=0.4):
        n = int(sfx.SR * fade); e = np.ones(len(x)); r = np.linspace(0, 1, n)
        e[:n] = r; e[-n:] = r[::-1]; return x * e

    tr = sfx.Trilha(DUR)
    tr.add(0, janela(sfx.estrada(2.4)), 0.04)
    tr.add(TH - 0.35, sfx.freada(0.5), 0.22)
    tr.add(TH, sfx.batida(0.45), 0.35)
    tr.add(TH + 0.1, sfx.freada(0.9), 0.2)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.32)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.1, sfx.whoosh(0.22), 0.12)
    tr.add(M["nao"], sfx.errado(), 0.35)
    tr.add(M["morde"], sfx.clique(0.08), 0.5)
    for k in range(4):
        tr.add(M["alerta"] + 0.1 + k * 0.385, sfx.pisca_tic(), 0.25)
    tr.add(M["dobrar"] - 0.2, sfx.certo(), 0.3)
    tr.add(M["agua"] - 0.4, sfx.errado(), 0.3)
    for i, p in enumerate([M["comenta"], M["certo"] - 0.14, M["se"], M["chega"] + 0.2, M["cobre"] + 0.2, M["toalha"] - 0.2]):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.3)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    prev = sys.argv[1:] and sys.argv[1] == "preview"
    ts = ([float(x) for x in os.environ.get("TS", "0 0.5 1.0 1.3 2.0 2.9 3.8 4.8 6.4 7.9 9.0 9.7 10.6 12.6 13.8 15.4 17.2 19.0 20.6 22.0 23.2 24.8 27.2 28.5 29.8 30.8 32.3 34.2 35.5 36.6 37.5 38.8 40.3 41.8 42.8 43.8 45.0").split()]
          if prev else [i / FPS for i in range(int(math.ceil(DUR * FPS)))])
    estados = [estado(t) for t in ts]
    json.dump(estados, open(os.path.join(TMP, "e.json"), "w"))
    fr = os.path.join(TMP, "fr_prev" if prev else "fr")
    subprocess.run(["node", os.path.join(MOTOR3D, "render3d.js"), os.path.join(TMP, "e.json"), fr], check=True,
                   stdout=subprocess.DEVNULL)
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
