#!/usr/bin/env python3
"""v35 "Você abriu caminho pra ambulância e esse aí bateu no seu carro. Quem paga?" — ESTILO V2 + VILÃO FIXO
(conversível verde-limão, boné virado, óculos escuros, bigode) + voz goiana. Avenida de 3 faixas (mundo 'av').
Você na faixa do meio; a ambulância atrás; você dá seta e vai pra direita; o vilão vem acelerando pela direita e bate.
O vídeo termina em "...quem paga?" e o começo fecha o loop.
Uso: python3 v35_ambulancia_vilao.py [preview]   (TS="1 2 3" escolhe os tempos da prévia)"""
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
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v35_ambulancia_abriu_bateu.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v35_narracao.mp3")
PAL = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v35_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
DUR = PAL[-1][2] + 0.2
TMP = os.path.join(AQUI, "_tmp_v35"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "35_ambulancia_vilao.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")
VERDE_CLARO = (74, 222, 128)
VERM_CLARO = (248, 113, 113)
LIMAO = (163, 230, 53)


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


def _cl(x):
    return max(0.0, min(1.0, x))


M = {k: T(*v) if isinstance(v, tuple) else T(v) for k, v in {
    "bateu": "bateu", "quem": ("Quem", 1), "avenida": "Avenida", "voce2": ("Você", 2), "seta": ("seta", 1),
    "vai": ("vai", 1), "so": ("Só", 1), "acelerando": "acelerando", "acerta": "acerta", "comenta": "Comenta",
    "lei": "lei", "parar": "parar", "mas": "Mas", "se": ("Se", 2), "espelho": ("espelho", 1), "devagar": "devagar",
    "culpa": "culpa", "agora": "Agora", "jogou": "jogou", "quem3": ("quem", 3), "e_amb": ("ambulância", 2),
    "tem": ("tem", 1), "cola": "cola", "uai": "Uai", "infracao": "infração", "cinco": "cinco", "certo": "certo",
    "seta3": ("seta", 3), "sem2": ("Sem", 2), "entao": "Então", "quem_f": ("quem", 4)}.items()}
M["e_amb"] -= 0.5

# ------------------------------------------------------------------ geometria (avenida de 3 faixas, mão pra -z)
L1, L2, L3 = -2.0, 1.2, 4.4
V = 12.0                       # todo mundo a ~43 km/h
XHIT = L2 + 0.52 * (L3 - L2)   # seu x quando o vilão acerta a lateral


def manobra(t, t_hit, z0=0.0, D=1.6, seta=True, com_vilao=True, vv=8.0):
    """você muda pra direita; o vilão vem acelerando na faixa da direita e acerta. t_hit = instante da batida"""
    t0 = t_hit - 0.51 * D
    if t < t_hit:
        cz = z0 - V * t
        x = L2 + (L3 - L2) * ease(_cl((t - t0) / D))
        eu = {"x": x, "z": cz, "yaw": -0.10 * math.sin(math.pi * _cl((t - t0) / D)) if t > t0 else 0.0}
        vil = {"x": L3, "z": cz + 3.0 + vv * (t_hit - t), "cara": "ri" if t_hit - t > 0.5 else "susto"}
        fum = None
    else:
        u = t - t_hit
        zh = z0 - V * t_hit
        d = V * min(u, 0.9) - V * min(u, 0.9) ** 2 / 1.8
        k = ease(_cl(u / 0.6))
        eu = {"x": XHIT - 0.55 * k, "z": zh - d, "yaw": 0.18 * k, "roll": -0.05 * math.sin(math.pi * _cl(u / 0.5))}
        vil = {"x": L3 + 0.2 * k, "z": zh - d + 3.0 - 0.6 * k, "yaw": -0.15 * k, "cara": "susto" if u < 1.2 else "murcho",
               "freio": True}
        fum = {"x": XHIT + 0.9, "z": zh - d + 1.6, "k": _cl(u / 1.3)}
    if seta:
        eu.update(pisca="dir", on=int(t * 2.6) % 2 == 0)
    amb = {"x": L2, "z": eu["z"] + 20 - 2.0 * max(0.0, t - t_hit + 2), "on": True, "fase": t}
    return eu, (vil if com_vilao else None), amb, fum


def cena(t):
    for nome, a in (("loop", M["entao"]), ("certo", M["certo"] - 0.1), ("cola", M["tem"] - 0.2), ("amb", M["e_amb"]),
                    ("jogou", M["agora"]), ("seguro", M["se"]), ("lei", M["lei"] - 0.15), ("comenta", M["comenta"]),
                    ("acontece", M["avenida"])):
        if t >= a:
            return nome
    return "gancho"


def estado_cena(t):
    """(você, vilão, ambulância, fumaça, carros)"""
    nome = cena(t)
    if nome == "gancho":
        return (*manobra(t, M["bateu"]), [])
    if nome == "loop":
        return (*manobra(t - DUR, M["bateu"]), [])
    if nome == "acontece":
        eu, vil, amb, fum = manobra(t, M["acerta"] + 0.15, 100 + V * M["avenida"], D=2.6)
        if t < M["voce2"]:
            eu.pop("pisca", None)
        return eu, vil, amb, fum, []
    if nome == "comenta":
        eu, vil, amb, fum = manobra(t, M["acerta"] + 0.15, 100 + V * M["avenida"], D=2.6)
        return eu, vil, amb, None, []
    if nome == "lei":                                        # a manobra certa: pra direita e para; ela passa
        u = t - (M["lei"] - 0.15)
        TP = 3.0
        cz = 100 - (V * min(u, TP) - V * min(u, TP) ** 2 / (2 * TP))
        eu = {"x": L2 + (L3 - L2) * ease(_cl((u - 0.3) / 1.6)), "z": cz, "freio": u > 0.8, "pisca": "dir", "on": int(t * 2.6) % 2 == 0}
        amb = {"x": L2, "z": 100 + 22 - 17.0 * u, "on": True, "fase": t}
        return eu, None, amb, None, []
    if nome == "seguro":                                     # seta, espelho, devagar: a culpa é dele
        eu, vil, amb, fum = manobra(t, M["culpa"] - 0.25, 100 + V * M["se"], D=2.4)
        return eu, vil, amb, fum, []
    if nome == "jogou":                                      # jogou sem olhar: paga você
        eu, vil, amb, fum = manobra(t, M["olhar"] if "olhar" in M else M["jogou"] + 1.0, 100 + V * M["agora"], D=0.7, seta=False, vv=6.0)
        return eu, vil, amb, fum, []
    if nome == "amb":                                        # a ambulância passa e não paga nada
        u = t - M["e_amb"]
        eu = {"x": L3, "z": 100, "freio": True, "pisca": "alerta", "on": int(t * 2.6) % 2 == 0}
        amb = {"x": L2, "z": 100 + 18 - 16.0 * u, "on": True, "fase": t}
        return eu, None, amb, None, []
    if nome == "cola":                                       # o vilão colado atrás da ambulância
        u = t - (M["tem"] - 0.2)
        az = 100 + 24 - 15.0 * u
        amb = {"x": L2, "z": az, "on": True, "fase": t}
        cara = "murcho" if t >= M["cinco"] else ("ri" if t < M["uai"] else "susto")
        vil = {"x": L2, "z": az + 6.6, "cara": cara, "braco": t if t < M["uai"] else 0}
        eu = {"x": L3, "z": 100, "freio": True, "pisca": "dir", "on": int(t * 2.6) % 2 == 0, "cara": "bravo"}
        return eu, vil, amb, None, [{"x": L1, "z": 100 - 3.0, "cor": "#5b6470", "freio": True}]
    if nome == "certo":                                      # seta, espelho, aos poucos; sem espaço: só diminui
        u = t - (M["certo"] - 0.1)
        if t < M["sem2"] - 0.1:
            TP = 3.4
            cz = 100 - (V * min(u, TP) - V * min(u, TP) ** 2 / (2 * TP))
            eu = {"x": L2 + (L3 - L2) * ease(_cl((u - 0.8) / 2.2)), "z": cz, "freio": u > 1.2, "pisca": "dir",
                  "on": int(t * 2.6) % 2 == 0, "gira": -0.5 if 1.0 < u < 2.2 else 0.0}
            amb = {"x": L2, "z": 100 + 30 - 15.0 * u, "on": True, "fase": t}
            return eu, None, amb, None, []
        w = t - (M["sem2"] - 0.1)
        cz = 100 - 5.0 * w
        eu = {"x": L2, "z": cz, "freio": True}
        cars = [{"x": L3, "z": cz + dz, "cor": c} for dz, c in ((-6, "#b9bec6"), (1.0, "#2f3a4a"), (7.5, "#d9cdb0"))]
        ax = L2 + (L1 - L2) * ease(_cl((w - 0.6) / 1.2))
        amb = {"x": ax, "z": cz + 14 - 10.0 * w, "on": True, "fase": t}
        return eu, None, amb, None, cars
    raise ValueError(nome)


M["olhar"] = T("olhar") + 0.15

# ------------------------------------------------------------------ câmeras (corte a cada ~1,5 s, closes colados)
CORTES_CAM = sorted([
    (0, "frente"), (0.95, "vil_rosto"), (1.75, "rosto"), (M["bateu"] - 0.1, "impacto"), (M["quem"] - 0.1, "drone"),
    (M["avenida"], "amb_vem"), (M["voce2"] - 0.2, "tras"), (M["vai"], "drone"), (M["so"] - 0.1, "vil_rosto"),
    (M["acelerando"] + 0.5, "lado_dir"), (12.6, "heroi"), (M["acerta"] - 0.1, "impacto"),
    (M["comenta"], "drone"),
    (M["lei"] - 0.15, "tras"), (M["parar"] - 0.3, "lado_esq"), (M["mas"] - 0.1, "drone"),
    (M["se"], "tras"), (M["espelho"] - 0.2, "rosto_espelho"), (M["devagar"] - 0.2, "drone"), (M["culpa"] - 0.25, "impacto"),
    (M["culpa"] + 0.3, "vil_rosto"),
    (M["agora"], "heroi"), (M["olhar"] - 0.25, "impacto"), (M["quem3"] - 0.1, "rosto"),
    (M["e_amb"], "lado_esq"),
    (M["tem"] - 0.2, "lado_esq"), (M["cola"] - 0.1, "vil_rosto"), (34.3, "heroi_cola"), (M["uai"] - 0.1, "vil_rosto"),
    (M["cinco"] - 0.2, "drone_cola"),
    (M["certo"] - 0.1, "tras"), (M["espelho"] if False else M["seta3"] + 0.8, "rosto_espelho"), (42.0, "drone"),
    (M["sem2"] - 0.1, "heroi"), (44.9, "drone"),
    (M["entao"], "frente")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["avenida"], M["comenta"], M["lei"] - 0.15, M["se"], M["agora"], M["e_amb"], M["tem"] - 0.2, M["certo"] - 0.1, M["entao"]]


def camera_nome(t):
    return [n for c, n in CORTES_CAM if c <= t][-1]


def camera(t, eu, vil, amb):
    c0 = [c for c, _ in CORTES_CAM if c <= t][-1]
    nome = camera_nome(t); u = t - c0
    cx, cz = eu["x"], eu["z"]
    vx, vz = (vil["x"], vil["z"]) if vil else (L3, cz + 5)
    ax, az = (amb["x"], amb["z"]) if amb else (L2, cz + 15)
    if nome == "frente":                 # na frente e à direita, olhando pra trás: você, o vilão vindo e a ambulância
        return {"x": cx + 3.2, "y": 4.6, "z": cz - 11, "lx": cx - 0.6, "ly": 0.6, "lz": cz + 9, "fov": 56}
    if nome == "heroi":                  # alto, atrás e à esquerda: você, o vilão atrás à direita e a ambulância
        return {"x": cx - 3.2, "y": 7.2, "z": cz + 15.5, "lx": cx + 1.4, "ly": 0.4, "lz": cz - 1.5, "fov": 50}
    if nome == "vil_rosto":              # close no vilão (de frente)
        return {"x": vx + 0.9, "y": 2.15, "z": vz - 3.3, "lx": vx - 0.4, "ly": 1.8, "lz": vz + 0.1, "fov": 42, "pov": True}
    if nome in ("rosto", "rosto_espelho"):
        return {"x": cx + 0.5, "y": 2.55, "z": cz - 2.1, "lx": cx - 0.55, "ly": 1.7, "lz": cz + 0.3, "fov": 56, "pov": True}
    if nome == "impacto":                # baixo, do lado direito: o bico do vilão na sua lateral
        return {"x": cx + 2.4, "y": 6.6, "z": cz - 6.5, "lx": cx + 1.4, "ly": 0.6, "lz": cz + 2.2, "fov": 52, "pov": True}
    if nome == "drone":
        return {"x": L2 + 0.6, "y": 20, "z": cz + 13, "lx": L2 + 0.8, "ly": 0, "lz": cz - 2, "fov": 50}
    if nome == "amb_vem":                # na frente da ambulância: o giroflex
        return {"x": ax + 1.6, "y": 2.0, "z": az - 7.5, "lx": ax, "ly": 1.4, "lz": az, "fov": 46, "pov": True}
    if nome == "tras":
        return {"x": cx - 0.6, "y": 2.6, "z": cz + 8.5, "lx": cx + 0.4, "ly": 1.0, "lz": cz - 12, "fov": 52}
    if nome == "lado_dir":               # baixo, do lado direito: o vilão vindo
        return {"x": L3 + 3.4, "y": 1.1, "z": cz - 2.5, "lx": L3, "ly": 0.9, "lz": cz + 6.5, "fov": 50, "pov": True}
    if nome == "lado_esq":               # da calçada da direita, olhando a ambulância passar
        return {"x": L3 + 4.2, "y": 1.6, "z": cz - 3.5, "lx": L2 - 0.5, "ly": 1.2, "lz": cz + 4.0, "fov": 52, "pov": True}
    if nome == "heroi_cola":             # alto, atrás do vilão colado na ambulância
        return {"x": vx - 3.5, "y": 6.5, "z": vz + 11, "lx": vx, "ly": 0.6, "lz": vz - 5, "fov": 50}
    if nome == "drone_cola":
        return {"x": L2, "y": 16, "z": vz + 10, "lx": L2, "ly": 0, "lz": vz - 3, "fov": 50}
    raise ValueError(nome)


def cara(t):
    nome = cena(t)
    if nome in ("gancho", "loop"):
        return "susto" if t > M["bateu"] - 0.4 and nome == "gancho" else "nervoso"
    if nome == "acontece":
        return "susto" if t >= M["acerta"] else "normal"
    if nome == "seguro":
        return "feliz" if t >= M["culpa"] else "normal"
    if nome == "jogou":
        return "susto" if t >= M["olhar"] - 0.4 else "normal"
    if nome == "comenta":
        return "bravo"
    return "normal"


def estado(t):
    eu, vil, amb, fum, cars = estado_cena(t)
    car = {"x": eu["x"], "z": eu["z"], "yaw": eu.get("yaw", 0.0), "roll": eu.get("roll", 0.0), "conv": True,
           "cara": eu.get("cara", cara(t)), "freio": eu.get("freio", False), "pisca": eu.get("pisca"), "on": eu.get("on", False),
           "gira": eu.get("gira", 0.0)}
    if vil:
        vil = {"yaw": 0.0, **vil}
    st = {"mundo": "av", "look": "v2", "contorno": True, "truck": None, "rig": None, "onc": None, "arrow": None,
          "zona": None, "xis": None, "pick": None, "tri": None, "placa": None, "fimFaixa": None, "moto": None, "fum": fum,
          "tubo": None, "car": car, "peds": [], "freada": None, "cars": cars, "cam": camera(t, eu, vil, amb), "pedras": [],
          "amb": amb, "vilao": vil}
    v = vil or {"x": 0, "z": 0}
    a = amb or {"x": 0, "z": 0}
    st["proj"] = [[eu["x"] - 0.4, 2.15, eu["z"] + 0.12],    # 0 sua cabeça
                  [v["x"] - 0.4, 2.1, v["z"] + 0.12],       # 1 cabeça do vilão
                  [eu["x"], 1.4, eu["z"]],                  # 2 você
                  [v["x"], 1.4, v["z"]],                    # 3 vilão
                  [a["x"], 3.0, a["z"]]]                    # 4 ambulância
    return st


# ------------------------------------------------------------------ sobreposições
def _c(txt, fundo, cor=BRANCO, tam=56, **kw):
    return cartao([txt], fundo=fundo, cor_txt=cor, tam=tam, **kw)


CARDS = {
    "lei": _c("A LEI: ABRIR CAMINHO", BRANCO, PRETO, 52),
    "direita": _c("PRA DIREITA E PARAR, SE PRECISAR", BRANCO, PRETO, 40),
    "seguro": _c("MAS COM SEGURANÇA", VERDE, tam=56),
    "check": _c("SETA ✓  ESPELHO ✓  DEVAGAR ✓", BRANCO, PRETO, 44),
    "jogou": _c("JOGOU O CARRO SEM OLHAR?", VERMELHO, tam=50),
    "5pts": _c("INFRAÇÃO GRAVE: 5 PONTOS", VERMELHO, tam=48),
    "certo": _c("O CERTO É:", VERDE, tam=60),
    "passo": _c("SETA → ESPELHO → AOS POUCOS", BRANCO, PRETO, 44),
    "sem": _c("SEM ESPAÇO? SÓ DIMINUI", VERDE, tam=54),
}
CORES = {"ambulância": AMARELO_VIVO, "esse": LIMAO, "aí": LIMAO, "bateu": VERMELHO, "paga": AMARELO_VIVO, "sirene": AMARELO_VIVO,
         "seta": VERDE, "direita": VERDE, "acelerando": VERMELHO, "acerta": VERMELHO, "lateral": VERMELHO, "abrir": VERDE,
         "caminho": VERDE, "parar": VERDE, "segurança": VERDE, "espelho": VERDE, "devagar": VERDE, "dele": VERMELHO,
         "jogou": VERMELHO, "olhar": VERMELHO, "você": AMARELO_VIVO, "nada": AMARELO_VIVO, "cola": VERMELHO, "furar": VERMELHO,
         "uai": LIMAO, "sô": LIMAO, "infração": VERMELHO, "grave": VERMELHO, "cinco": VERMELHO, "pontos": VERMELHO,
         "certo": VERDE, "poucos": VERDE, "diminui": VERDE}

ETIQ = [  # (início, fim, texto) — fatos curtos no topo, só visual
    (M["avenida"], M["voce2"] - 0.2, "SIRENE ATRÁS"),
    (M["voce2"] - 0.2, M["so"] - 0.1, "VOCÊ DÁ SETA E VAI PRA DIREITA"),
    (M["so"] - 0.1, M["comenta"], "ELE ACELERA PELA DIREITA"),
    (M["e_amb"], M["tem"] - 0.2, "A AMBULÂNCIA NÃO PAGA NADA"),
    (M["tem"] - 0.2, M["uai"] - 0.1, "COLOU NA AMBULÂNCIA PRA FURAR"),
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


BATIDAS = [M["bateu"], M["acerta"] + 0.15, M["culpa"] - 0.25, M["olhar"]]


def tremor(img, t):
    for th in BATIDAS:
        u = t - th
        if 0 <= u < 0.35:
            a = 22 * (1 - u / 0.35)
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

    if nome in ("gancho", "comenta") or (nome == "loop" and t >= M["quem_f"] - 0.05):
        titulo(img, [[("QUEM", BRANCO)], [("PAGA?", VERMELHO)]], 130, 9, tam=150)
    if nome == "gancho":
        if cn == "frente" and ok(3):
            g2.aponta(img, "ESSE AÍ", proj[3][:2], (W * 0.72, proj[3][1] + 330), t + 0.6, cor=LIMAO, tam=76)
        if t >= M["bateu"]:
            g2.onomatopeia(img, "CRÁS!", W * 0.62, 1090, t - M["bateu"], tam=150, rot=-8)
    elif nome == "acontece":
        if cn == "vil_rosto" and ok(1):
            g2.balao(img, "sai da frente!", proj[1][:2], t - M["so"] - 0.2, tam=56, lado=1, dy=-250)
        if t >= M["acerta"] + 0.15:
            g2.onomatopeia(img, "CRÁS!", W * 0.62, 1090, t - M["acerta"] - 0.15, tam=150, rot=8)
    elif nome == "comenta":
        if ok(2):
            rotulo(img, "VOCÊ", proj[2][0], proj[2][1] - 120, VERDE, t - M["comenta"] - 0.3, tam=70)
        if ok(3):
            rotulo(img, "ELE", proj[3][0], proj[3][1] - 120, LIMAO, t - M["comenta"] - 0.6, tam=70)
    elif nome == "lei":
        card("lei", M["lei"])
        if t >= M["parar"] - 0.4:
            card("direita", M["parar"] - 0.4, 250)
        if t >= M["mas"]:
            card("seguro", M["mas"], 370)
    elif nome == "seguro":
        card("check", M["se"] + 0.1)
        if t >= M["culpa"] - 0.25:
            g2.carimbo(img, ["CULPA", "DELE"], W / 2, 640, t - M["culpa"] + 0.25, tam=120)
    elif nome == "jogou":
        card("jogou", M["agora"] + 0.2)
        if t >= M["olhar"]:
            g2.onomatopeia(img, "CRÁS!", W * 0.62, 1090, t - M["olhar"], tam=150, rot=-8)
        if t >= M["quem3"]:
            g2.carimbo(img, ["PAGA", "VOCÊ"], W / 2, 640, t - M["quem3"], tam=120)
    elif nome == "amb":
        pass
    elif nome == "cola":
        if t >= M["uai"]:
            g2.onomatopeia(img, "UAI, SÔ!", W * 0.5, 480, t - M["uai"], tam=160, fundo=LIMAO, cor=PRETO, rot=-6)
        if t >= M["infracao"]:
            card("5pts", M["infracao"], 1180)
    elif nome == "certo":
        card("certo", M["certo"])
        if t >= M["seta3"] - 0.1:
            card("passo", M["seta3"] - 0.1, 250)
        if t >= M["sem2"] - 0.1:
            card("sem", M["sem2"] - 0.1, 375)
    for t0, t1, txt in ETIQ:
        if t0 <= t < t1:
            g2.etiqueta(img, txt, W / 2, 470 if nome in ("gancho", "comenta") else 130, t - t0, tam=50 if len(txt) > 30 else 58)
    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…"), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
    return img


# ------------------------------------------------------------------ som (ambiente/sirene só na abertura e nos acontecimentos; ≤ 6 pops)
def trilha_sfx(caminho):
    import sfx
    import numpy as np

    def janela(x, fade=0.4):
        n = int(sfx.SR * fade); e = np.ones(len(x)); r = np.linspace(0, 1, n)
        e[:n] = r; e[-n:] = r[::-1]; return x * e

    tr = sfx.Trilha(DUR)
    tr.add(0, janela(sfx.sirene(3.2)), 0.07)
    tr.add(M["avenida"], janela(sfx.sirene(2.6)), 0.07)
    tr.add(M["e_amb"], janela(sfx.sirene(2.4)), 0.06)
    tr.add(M["tem"] - 0.2, janela(sfx.sirene(2.2)), 0.05)
    for th in BATIDAS:
        tr.add(th - 0.45, sfx.freada(0.5), 0.25)
        tr.add(th, sfx.batida(), 0.5)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.32)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.1, sfx.whoosh(0.22), 0.12)
    tr.add(M["culpa"] - 0.25 + 0.4, sfx.certo(), 0.25)
    tr.add(M["quem3"], sfx.errado(), 0.3)
    tr.add(M["infracao"], sfx.errado(), 0.3)
    tr.add(M["so"] + 0.4, sfx.buzina_carro(0.5), 0.22)
    for i, p in enumerate([M["comenta"], M["lei"], M["se"] + 0.1, M["agora"] + 0.2, M["certo"], M["sem2"] - 0.1]):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.3)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    prev = sys.argv[1:] and sys.argv[1] == "preview"
    ts = ([float(x) for x in os.environ.get("TS", "0 0.6 1.2 2.0 2.7 4.0 5.2 6.6 8.2 9.9 11.0 12.8 13.8 15.4 17.0 18.6 21.0 22.4 23.4 24.6 25.5 26.4 27.9 28.8 30.2 32.2 33.4 34.8 35.9 37.5 39.6 40.9 42.3 43.6 45.2 47.2 48.9").split()]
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
