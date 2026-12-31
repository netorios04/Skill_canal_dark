#!/usr/bin/env python3
"""v42 "Seu carro quebrou na BR, de noite. O 191 pergunta: onde você tá?" — rodovia rural de noite, marco do km e escudo da BR.
Explica o primeiro número da BR (0 radial, 1 norte-sul, 2 leste-oeste, 3 diagonal, 4 ligação). Uso: python3 v42_quebrou_br.py [preview]"""
import os, sys, json, math, subprocess, re
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor")); sys.path.insert(0, AQUI)
import motor
from motor import (ease, cartao, colar_animado, palavra_grande, titulo, palavra_em, alinhar_roteiro, rotulo,
                   PRETO, BRANCO, VERDE, VERMELHO, AMARELO_VIVO, W, H, FPS)
import grafico2 as g2
from PIL import Image, ImageDraw

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v42_quebrou_na_br.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v42_narracao.mp3")
PAL = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v42_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
DUR = PAL[-1][2] + 0.25
TMP = os.path.join(AQUI, "_tmp_v42"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "42_quebrou_br.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")
PRATA = (203, 210, 218)


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


def _cl(x):
    return max(0.0, min(1.0, x))


M = {k: T(*v) if isinstance(v, tuple) else T(v) for k, v in {
    "noite": "noite", "liga": "liga", "atendente": "atendente", "onde": ("onde", 1), "nao1": ("Não", 1), "nao2": ("não", 2), "so": "só",
    "voce2": ("Você", 3), "mas": "mas", "e_em": ("em", 1), "comenta": "Comenta", "olha": "Olha", "cada": "cada", "plaquinha": "plaquinha",
    "km2": ("quilômetro", 2), "tempos": ("tempos", 1), "placa2": ("placa", 2), "br3": ("BR", 3), "fala": "Fala", "pra_qual": ("pra", 2),
    "e_num": ("número", 3), "comeca": "Começa", "zero": "zero", "um": ("um", 2), "dois": ("dois", 2), "tres": "três", "quatro": "quatro",
    "enquanto": "Enquanto", "pisca": "pisca-alerta", "triangulo": "triângulo", "fica": "fica", "entao": "Então", "onde_f": ("Onde", 2)}.items()}
M["e_num"] -= 0.16                    # "E o número da BR..."

# ------------------------------------------------------------------ geometria (mundo rural de noite, mão -z)
XC, ZC0 = 4.0, 0.0                     # seu carro parado no acostamento
PED = {"x": 7.4, "z": -1.2}            # você, fora do carro, longe da pista, no celular
MARCO = {"x": 5.9, "z": -6.0, "yaw": 0.35}
ESCUDO = {"x": 6.6, "z": -34.0, "yaw": 0.25}
TRI = {"x": 3.4, "z": 30.0, "yaw": 0.0}
VP = 300.0 * 4 / DUR                   # carros passando: período fecha certinho no fim (loop)


def cena(t):
    for nome, a in (("loop", M["entao"]), ("seguranca", M["enquanto"] - 0.1), ("numeros", M["e_num"] - 0.1), ("resposta", M["olha"] - 0.1),
                    ("comenta", M["comenta"]), ("acontece", M["nao1"] - 0.1)):
        if t >= a:
            return nome
    return "gancho"


def passando(t):
    out = []
    for z0, cor, x, sent in ((40, "#3a6ea5", 1.8, -1), (190, "#e9c46a", 1.8, -1), (-60, "#8e7dbe", -1.8, 1), (90, "#2a9d8f", -1.8, 1)):
        z = ((z0 - sent * -VP * t) % 300.0) - 150.0 if sent > 0 else ((z0 - VP * t) % 300.0) - 150.0
        out.append({"x": x, "z": z, "yaw": 0.0 if sent < 0 else math.pi, "cor": cor, "farol": True})
    return out


# ------------------------------------------------------------------ câmeras
CORTES_CAM = sorted([
    (0, "alto"), (M["liga"] - 0.15, "fone"), (M["onde"] - 0.1, "rosto"),
    (M["nao1"] - 0.1, "estrada"), (M["so"] - 0.1, "estrada_tras"), (M["voce2"] - 0.15, "rosto"), (M["mas"] - 0.1, "drone"),
    (M["comenta"], "alto"),
    (M["olha"] - 0.1, "pan_marco"), (M["cada"] - 0.1, "marco"), (M["tempos"] - 0.1, "escudo"), (M["fala"] - 0.1, "fone"),
    (M["e_num"] - 0.1, "drone_n"),
    (M["enquanto"] - 0.1, "alto2"), (M["pisca"] - 0.25, "pisca"), (M["triangulo"] - 0.15, "tri"), (M["fica"] - 0.15, "fora"),
    (M["entao"], "alto")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["nao1"] - 0.1, M["comenta"], M["olha"] - 0.1, M["e_num"] - 0.1, M["enquanto"] - 0.1, M["entao"]]


def camera_nome(t):
    return [n for c, n in CORTES_CAM if c <= t][-1]


def camera(t):
    nome = camera_nome(t)
    c0 = [c for c, n in CORTES_CAM if c <= t][-1]
    u = t - c0
    if nome == "alto":
        return {"x": -2.0, "y": 6.5, "z": 15, "lx": 4.6, "ly": 1.0, "lz": -5, "fov": 50}
    if nome == "alto2":
        return {"x": 0.5, "y": 9.0, "z": 12, "lx": 5.0, "ly": 0.5, "lz": -3, "fov": 50}
    if nome == "fone":
        return {"x": 5.3, "y": 1.9, "z": -3.3, "lx": PED["x"], "ly": 1.55, "lz": PED["z"], "fov": 40, "pov": True}
    if nome == "rosto":
        return {"x": 5.9, "y": 1.75, "z": -2.0, "lx": PED["x"], "ly": 1.65, "lz": PED["z"], "fov": 30, "pov": True}
    if nome == "estrada":                 # pra frente: escuro, sem placa de nada
        return {"x": 4.6, "y": 1.6, "z": -2, "lx": 2.0, "ly": 1.4, "lz": -60, "fov": 50, "pov": True}
    if nome == "estrada_tras":
        return {"x": 5.0, "y": 1.7, "z": -4, "lx": 2.0, "ly": 1.2, "lz": 60, "fov": 50, "pov": True}
    if nome == "drone":
        return {"x": 3.0, "y": 34 + 4 * u, "z": 6, "lx": 3.5, "ly": 0, "lz": -2, "fov": 50}
    if nome == "pan_marco":               # olha pra beira da estrada: a câmera vira de você pro marco
        k = ease(_cl(u / 1.4))
        return {"x": 4.9, "y": 1.6, "z": 0.5, "lx": PED["x"] + (MARCO["x"] - PED["x"]) * k, "ly": 1.5 - 0.2 * k,
                "lz": PED["z"] + (MARCO["z"] - PED["z"]) * k, "fov": 42 - 6 * k, "pov": True}
    if nome == "marco":
        return {"x": 4.9, "y": 1.45, "z": -2.6 - 0.3 * u, "lx": MARCO["x"], "ly": 1.3, "lz": MARCO["z"], "fov": 34, "pov": True}
    if nome == "escudo":
        return {"x": 3.6, "y": 2.2, "z": -8 - 1.5 * u, "lx": ESCUDO["x"], "ly": 2.5, "lz": ESCUDO["z"], "fov": 17, "pov": True}
    if nome == "drone_n":
        return {"x": 3.0, "y": 18 + 1.2 * u, "z": 10, "lx": 3.5, "ly": 0, "lz": -6, "fov": 50}
    if nome == "orbita":
        a = -0.5 + 0.06 * u
        return {"x": ESCUDO["x"] + 7 * math.sin(a), "y": 3.0, "z": ESCUDO["z"] + 7 * math.cos(a), "lx": ESCUDO["x"], "ly": 2.4, "lz": ESCUDO["z"], "fov": 40, "pov": True}
    if nome == "pisca":
        return {"x": 2.6, "y": 1.3, "z": 6.5, "lx": XC, "ly": 0.8, "lz": 0, "fov": 42, "pov": True}
    if nome == "tri":
        return {"x": 2.8, "y": 1.7, "z": TRI["z"] + 12.0, "lx": 3.7, "ly": 0.2, "lz": 0, "fov": 26, "pov": True}
    if nome == "fora":
        return {"x": 1.0, "y": 2.4, "z": 4.5, "lx": PED["x"] - 1.0, "ly": 1.2, "lz": PED["z"], "fov": 48, "pov": True}
    raise ValueError(nome)


def estado(t):
    nome = cena(t)
    on = int(t * 3.0) % 2 == 0
    car = {"x": XC, "z": ZC0, "yaw": 0.0, "roll": 0.0, "conv": True, "cara": None, "freio": False, "pisca": "alerta", "on": on, "farol": False, "semMot": True}
    ped = {"x": PED["x"], "z": PED["z"], "yaw": -1.15, "cel": nome != "numeros" or True, "camisa": "#f2f2f2", "olha": 0.0}
    if nome == "resposta" and camera_nome(t) in ("pan_marco", "marco", "escudo"):
        ped["olha"] = -0.6
    st = {"mundo": "rural", "noite": True, "linha": "tracejada", "contorno": True, "truck": None, "rig": None, "onc": None, "arrow": None,
          "zona": None, "xis": None, "pick": None, "tri": TRI, "placa": None, "fimFaixa": None, "moto": None, "fum": None, "tubo": None,
          "car": car, "peds": [ped], "freada": None, "cars": passando(t), "cam": camera(t), "pedras": [],
          "marco": MARCO, "escudo": ESCUDO if nome == "resposta" else None}
    st["proj"] = [[PED["x"], 2.1, PED["z"]], [MARCO["x"], 1.35, MARCO["z"]], [ESCUDO["x"], 2.6, ESCUDO["z"]], [XC, 1.6, ZC0], [TRI["x"], 0.6, TRI["z"]]]
    return st


# ------------------------------------------------------------------ escudo 2D + pictograma (parte dos números)
from grafico2 import _f
EXEMPLOS = [("zero", "040", "SAI DE BRASÍLIA"), ("um", "116", "NORTE ↔ SUL"), ("dois", "230", "LESTE ↔ OESTE"),
            ("tres", "381", "DIAGONAL"), ("quatro", "470", "LIGA UMA NA OUTRA")]
COR_DIG = [AMARELO_VIVO, (90, 200, 255), (255, 120, 90), (120, 230, 120), (230, 140, 255)]


def escudo2d(img, num, cx, cy, larg, dest=None, k=1.0):
    h = larg * 1.17
    lay = Image.new("RGBA", (int(larg) + 40, int(h) + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    w0, x0, y0 = larg, 20, 20
    pts = [(x0, y0), (x0 + w0, y0), (x0 + w0, y0 + h * 0.56)]
    for i in range(1, 21):                       # base em ponta arredondada
        a = i / 20
        pts.append((x0 + w0 / 2 + w0 / 2 * math.cos(a * math.pi / 2), y0 + h * 0.56 + h * 0.4 * math.sin(a * math.pi / 2)))
    pts += [(x0 + w0 / 2 - (p[0] - x0 - w0 / 2), p[1]) for p in reversed(pts[3:])]
    d.polygon([(p[0] + 10, p[1] + 12) for p in pts], fill=(0, 0, 0, 160))
    d.polygon(pts, fill=(255, 255, 255, 255), outline=(20, 20, 24, 255), width=max(6, int(larg / 30)))
    d.line([(x0 + 18, y0 + h * 0.3), (x0 + w0 - 18, y0 + h * 0.3)], fill=(20, 20, 24, 255), width=max(4, int(larg / 50)))
    d.text((x0 + w0 / 2, y0 + h * 0.16), "BR", font=_f(int(larg * 0.24)), fill=(20, 20, 24, 255), anchor="mm")
    fn = _f(int(larg * 0.36))
    tw = fn.getlength(num)
    xx = x0 + w0 / 2 - tw / 2
    for i, ch in enumerate(num):
        cor = (20, 20, 24, 255)
        if i == 0 and dest is not None:
            r = fn.getlength(ch)
            d.rounded_rectangle([xx - 6, y0 + h * 0.37, xx + r + 6, y0 + h * 0.72], radius=12, fill=dest + (255,))
        d.text((xx, y0 + h * 0.55), ch, font=fn, fill=cor, anchor="lm")
        xx += fn.getlength(ch)
    if k < 1:
        lay = lay.resize((max(1, int(lay.width * k)), max(1, int(lay.height * k))), Image.BILINEAR)
    img.paste(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)), lay)


def _seta(d, a, b, cor, larg=18, dupla=True):
    d.line([a, b], fill=cor, width=larg)
    for (p, q) in ([(a, b), (b, a)] if dupla else [(a, b)]):
        ang = math.atan2(q[1] - p[1], q[0] - p[0])
        tri = [q, (q[0] - 44 * math.cos(ang - 0.45), q[1] - 44 * math.sin(ang - 0.45)), (q[0] - 44 * math.cos(ang + 0.45), q[1] - 44 * math.sin(ang + 0.45))]
        d.polygon(tri, fill=cor)


def pictograma(img, i, cx, cy, dt):
    S = 400
    lay = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([4, 4, S - 4, S - 4], radius=36, fill=(14, 22, 44, 235), outline=(255, 255, 255, 255), width=6)
    fl = _f(34)
    for txt, xy in (("N", (S / 2, 30)), ("S", (S / 2, S - 30)), ("L", (S - 30, S / 2)), ("O", (30, S / 2))):
        d.text(xy, txt, font=fl, fill=(170, 185, 210, 255), anchor="mm")
    c, m, cor = S / 2, 120, COR_DIG[i] + (255,)
    if i == 0:
        for k in range(8):
            a = k * math.pi / 4 + 0.2
            _seta(d, (c + 34 * math.cos(a), c + 34 * math.sin(a)), (c + m * math.cos(a), c + m * math.sin(a)), cor, 12, False)
        d.ellipse([c - 22, c - 22, c + 22, c + 22], fill=(255, 255, 255, 255), outline=(20, 20, 24, 255), width=5)
    elif i == 1:
        _seta(d, (c, c - m), (c, c + m), cor)
    elif i == 2:
        _seta(d, (c - m, c), (c + m, c), cor)
    elif i == 3:
        _seta(d, (c + m * 0.75, c - m * 0.75), (c - m * 0.75, c + m * 0.75), cor)
    else:
        d.line([(c - 80, c - m), (c - 80, c + m)], fill=(200, 200, 210, 255), width=16)
        d.line([(c + 80, c - m), (c + 80, c + m)], fill=(200, 200, 210, 255), width=16)
        d.line([(c - 80, c + 30), (c + 80, c - 30)], fill=cor, width=18)
        for p in ((c - 80, c + 30), (c + 80, c - 30)):
            d.ellipse([p[0] - 16, p[1] - 16, p[0] + 16, p[1] + 16], fill=cor)
    sc = 0.6 + 0.4 * ease(_cl(dt / 0.25))
    if sc < 1:
        lay = lay.resize((int(S * sc), int(S * sc)), Image.BILINEAR)
    img.paste(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)), lay)


# ------------------------------------------------------------------ sobreposições
def _c(txt, fundo, cor=BRANCO, tam=56, **kw):
    return cartao([txt], fundo=fundo, cor_txt=cor, tam=tam, **kw)


CARDS = {
    "br": _c("1. O NÚMERO DA BR", VERDE, tam=54),
    "km": _c("2. O QUILÔMETRO", VERDE, tam=54),
    "cid": _c("3. PRA ONDE VOCÊ IA", VERDE, tam=54),
    "dig": _c("O 1º NÚMERO DIZ PRA ONDE ELA VAI", BRANCO, PRETO, 44),
    "pisca": _c("PISCA-ALERTA", AMARELO_VIVO, PRETO, 56),
    "tri": _c("TRIÂNGULO BEM ATRÁS", AMARELO_VIVO, PRETO, 52),
    "fora": _c("FORA DO CARRO, LONGE DA PISTA", VERMELHO, tam=46),
}
for k, (_, num, txt) in enumerate(EXEMPLOS):
    CARDS["ex%d" % k] = _c(f"{k} = {txt}", COR_DIG[k], PRETO, 54)

CORES = {"br": AMARELO_VIVO, "noite": (90, 160, 255), "191": AMARELO_VIVO, "onde": VERMELHO, "tá": VERMELHO, "escuro": (90, 160, 255),
         "qual": VERMELHO, "parte": VERMELHO, "quilômetro": VERDE, "plaquinha": VERDE, "número": VERDE, "dois": VERDE, "cidade": VERDE,
         "zero": COR_DIG[0], "brasília": COR_DIG[0], "um": COR_DIG[1], "norte": COR_DIG[1], "sul": COR_DIG[1], "leste": COR_DIG[2],
         "oeste": COR_DIG[2], "três": COR_DIG[3], "diagonal": COR_DIG[3], "quatro": COR_DIG[4], "liga": COR_DIG[4],
         "pisca-alerta": AMARELO_VIVO, "triângulo": AMARELO_VIVO, "fora": VERMELHO, "longe": VERMELHO, "quebrou": VERMELHO, "quebrado": VERMELHO}

ETIQ = [
    (0, M["liga"] - 0.15, "CARRO QUEBRADO NA BR"),
    (M["nao1"] - 0.1, M["nao2"] - 0.1, "NENHUMA CIDADE"),
    (M["nao2"] - 0.1, M["so"] - 0.1, "NENHUMA PLACA"),
    (M["so"] - 0.1, M["voce2"] - 0.15, "SÓ ESCURO"),
    (M["mas"] - 0.1, M["comenta"], "QUAL BR? QUE PARTE?"),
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


def sobrepor(img, t, proj):
    img = punch(img, t)
    nome, cn = cena(t), camera_nome(t)

    def card(k, t0, y=120):
        colar_animado(img, CARDS[k], W / 2, y, t - t0)

    def ok(*i):
        return all(proj[j][2] for j in i)

    if nome in ("gancho", "comenta") or (nome == "loop" and t >= M["onde_f"] - 0.05):
        titulo(img, [[("ONDE", BRANCO)], [("VOCÊ TÁ?", VERMELHO)]], 130, 9, tam=140)
    if nome == "gancho":
        if t >= M["atendente"] - 0.1 and ok(0):
            g2.balao(img, "191, onde você está?", (W * 0.3, 930), t - M["atendente"] + 0.1, tam=56, lado=1, dy=-230)
    elif nome == "acontece" and cn == "drone" and ok(3):
        rotulo(img, "VOCÊ", proj[3][0], proj[3][1] - 70, VERMELHO, t - M["mas"], tam=60)
    elif nome == "comenta":
        if ok(0):
            rotulo(img, "VOCÊ", proj[0][0], proj[0][1] - 80, VERDE, t - M["comenta"] - 0.2, tam=64)
    elif nome == "resposta":
        if cn == "marco" and ok(1) and t >= M["km2"] - 0.2:
            g2.aponta(img, "QUILÔMETRO", (proj[1][0] - 60, proj[1][1]), (W * 0.32, proj[1][1] - 330), t - M["km2"] + 0.2, cor=VERDE, tam=64)
        if cn == "escudo" and ok(2) and t >= M["placa2"] - 0.1:
            g2.aponta(img, "NÚMERO DA BR", (proj[2][0] - 50, proj[2][1] + 40), (W * 0.36, proj[2][1] + 380), t - M["placa2"] + 0.1, cor=AMARELO_VIVO, tam=62)
        if cn == "fone":
            g2.balao(img, "BR-116, km 347!", (W * 0.42, 960), t - M["fala"], tam=60, lado=1, dy=-240)
            card("br", M["fala"])
            card("km", M["fala"] + 0.35, 235)
            if t >= M["pra_qual"] - 0.1:
                card("cid", M["pra_qual"] - 0.1, 350)
    elif nome == "numeros":
        img = motor.escurecer(img, 0.55)
        idx = -1
        for k, (chave, _, _) in enumerate(EXEMPLOS):
            if t >= M[chave] - 0.15:
                idx = k
        if idx < 0:
            card("dig", M["e_num"])
            escudo2d(img, "116", W / 2, 760, 420, dest=AMARELO_VIVO if t >= M["comeca"] - 0.1 else None, k=0.6 + 0.4 * ease(_cl((t - M["e_num"]) / 0.3)))
        else:
            chave, num, _ = EXEMPLOS[idx]
            t0 = M[chave] - 0.15
            card("ex%d" % idx, t0)
            escudo2d(img, num, W * 0.29, 760, 330, dest=COR_DIG[idx], k=0.7 + 0.3 * ease(_cl((t - t0) / 0.22)))
            pictograma(img, idx, W * 0.71, 760, t - t0)
    elif nome == "seguranca":
        if t >= M["pisca"] - 0.25:
            card("pisca", M["pisca"] - 0.25)
        if t >= M["triangulo"] - 0.15:
            card("tri", M["triangulo"] - 0.15, 235)
        if t >= M["fica"] - 0.15:
            card("fora", M["fica"] - 0.15, 350)
        if cn == "tri" and ok(4):
            pass
    for t0, t1, txt in ETIQ:
        if t0 <= t < t1:
            g2.etiqueta(img, txt, W / 2, 470, t - t0, tam=56)
    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…"), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
    return img


# ------------------------------------------------------------------ som
def trilha_sfx(caminho):
    import sfx
    tr = sfx.Trilha(DUR)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.32)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.1, sfx.whoosh(0.22), 0.12)
    for k, (chave, _, _) in enumerate(EXEMPLOS):
        tr.add(M[chave] - 0.15, sfx.pop(700 + 90 * k), 0.3)
    for i, p in enumerate([M["comenta"], M["fala"], M["fala"] + 0.35, M["pra_qual"] - 0.1, M["pisca"] - 0.25, M["triangulo"] - 0.15, M["fica"] - 0.15]):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.28)
    tr.add(M["km2"] - 0.2, sfx.certo(), 0.2)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    prev = sys.argv[1:] and sys.argv[1] == "preview"
    ts = ([float(x) for x in os.environ.get("TS", "0 3.3 4.9 6.2 7.8 9.0 10.2 11.5 13.0 15.0 17.0 17.9 19.2 20.6 22.4 23.6 25.0 26.5 28.0 29.4 30.2 32.0 34.0 36.0 37.6 38.8 39.8 40.8 41.8 43.0 44.0 45.5 47.9").split()]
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
