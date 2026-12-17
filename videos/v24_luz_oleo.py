#!/usr/bin/env python3
"""v24 "Acendeu essa luz vermelha no painel, a da gotinha. Você encosta ou continua até chegar em casa?" — ESTILO V2.
Rodovia (mundo 'dupla'), conversível a 100 km/h; painel 2D com a luz do óleo, corte do motor 2D (óleo circulando /
seco / fundido) e vareta. O vídeo corta em "...a pergunta volta:" e o começo fecha o loop.
Uso: python3 v24_luz_oleo.py [preview]   (TS="1 2 3" escolhe os tempos da prévia)"""
import os, sys, json, math, subprocess, re, random
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor")); sys.path.insert(0, AQUI)
import motor
from motor import (ease, lerp, cartao, colar_animado, palavra_grande, titulo, palavra_em, alinhar_roteiro, rotulo, _font,
                   texto_tam, F_BLACK, PRETO, BRANCO, VERDE, VERMELHO, AMARELO_VIVO, W, H, FPS)
import grafico2 as g2
from PIL import Image, ImageDraw, ImageFilter

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v24_luz_oleo.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v24_narracao.mp3")
PAL_TODO = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v24_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
_ifim = [i for i, p in enumerate(PAL_TODO) if _n(p[0]) == "volta"][-1]
PAL = PAL_TODO[:_ifim + 1]
DUR = PAL[-1][2] + 0.15
TMP = os.path.join(AQUI, "_tmp_v24"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "24_luz_oleo.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")
VERDE_CLARO = (74, 222, 128)
VERM_CLARO = (248, 113, 113)
VERM_LUZ = (255, 46, 46)
AMAR_LUZ = (255, 176, 0)


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


def _cl(x):
    return max(0.0, min(1.0, x))


M = {k: T(*v) if isinstance(v, tuple) else T(v) for k, v in {
    "gotinha": "gotinha", "voce": ("Você", 1), "rodovia": "Rodovia", "faltam": "Faltam", "luz2": ("luz", 2), "acende": "acende",
    "normal": "normal", "sem": ("sem", 1), "decide": "Decide", "luz3": ("Luz", 3), "pare": "pare", "pressao": "pressão",
    "ela": "Ela", "chegando": "chegando", "sem2": ("Sem", 2), "metal": ("metal", 1), "fundir": "fundir", "conserto": "conserto",
    "certo": ("certo", 1), "encostar": "encostar", "desligar": "desligar", "espera": "Espera", "vareta": "vareta",
    "baixo": "baixo", "completa": "completa", "nivel": "nível", "chama": "chama", "guarda": "guarda", "amarela": "amarela",
    "vermelha2": ("vermelha", 3), "porque": "Porque"}.items()}

# ------------------------------------------------------------------ cinemática (mundo 'dupla': faixas LE/LD, acostamento)
LE, LD = -1.8, 1.8
XACOST = LD + 3.6
V = 100 / 3.6
TRAF0 = [(LD, -40), (LE, -120), (LD, -190), (LD, 60), (LE, -260)]


def cena(t):
    for nome, a in (("loop", M["porque"]), ("regra2", M["guarda"]), ("certo", M["certo"] - 0.5), ("motor", M["ela"] - 0.2),
                    ("regra", M["luz3"]), ("decide", M["decide"]), ("acontece", M["rodovia"])):
        if t >= a:
            return nome
    return "gancho"


def carro(t):
    nome = cena(t)
    on = int(t * 3.0) % 2 == 0
    if nome != "certo":
        tt = t - DUR if nome == "loop" else t
        return {"x": LE if nome != "acontece" else LD, "z": -V * tt, "conv": True, "on": on}
    t0 = M["certo"] - 0.5
    u = t - t0
    v_f = lambda s: max(0.0, V - 7.5 * max(0.0, s - 0.6))
    z = -V * t0 - sum(v_f(u * (i + 0.5) / 120) for i in range(120)) * u / 120
    kx = ease(_cl((u - 0.4) / 2.6))
    parado = v_f(u) <= 0.01
    return {"x": lerp(LE, XACOST, kx), "z": z, "conv": True, "yaw": -0.1 * math.sin(math.pi * kx),
            "freio": not parado and u > 0.6, "pisca": "dir" if u < 1.4 else "alerta", "on": on, "parado": parado}


def trafego(t, car):
    if cena(t) == "certo":
        z0 = -V * (M["certo"] - 0.5)
        return [{"x": x, "z": z0 + zz - 22 * (t - M["certo"]), "yaw": 0} for x, zz in TRAF0[:3]]
    return [{"x": x, "z": car["z"] + zz - 3.0 * t, "yaw": 0} for x, zz in TRAF0 if abs(x - car["x"]) > 1 or abs(zz) > 30]


# ------------------------------------------------------------------ câmeras
CORTES_CAM = sorted([
    (0, "painel"), (M["voce"], "tras_alto"), (M["rodovia"], "drone"), (M["luz2"] - 0.15, "painel"), (M["normal"] - 0.4, "rosto"),
    (M["decide"], "tras_alto"), (M["luz3"], "painel"), (M["ela"] - 0.2, "lado"), (M["certo"] - 0.5, "tras"),
    (M["desligar"], "lado_parado"), (M["espera"], "frente_parado"), (M["nivel"] - 0.2, "painel"),
    (M["guarda"], "painel"), (M["porque"], "painel")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["rodovia"], M["decide"], M["luz3"], M["ela"] - 0.2, M["certo"] - 0.5, M["guarda"], M["porque"]]


def camera_nome(t):
    return [n for c, n in CORTES_CAM if c <= t][-1]


def camera(t, car):
    c0 = [c for c, _ in CORTES_CAM if c <= t][-1]
    nome = camera_nome(t); u = t - c0
    cx, cz = car["x"], car["z"]
    if nome == "painel":                     # por cima do ombro: volante e estrada (o painel 2D entra embaixo)
        return {"x": cx + 0.3, "y": 2.85, "z": cz + 2.1, "lx": cx - 0.3, "ly": 1.8, "lz": cz - 8, "fov": 56}
    if nome == "tras_alto":
        return {"x": cx + 1.6, "y": 4.4, "z": cz + 11 - 0.4 * u, "lx": cx, "ly": 1.0, "lz": cz - 20, "fov": 46}
    if nome == "tras":
        return {"x": cx - 1.0, "y": 3.2, "z": cz + 10, "lx": cx + 1.0, "ly": 1.0, "lz": cz - 14, "fov": 46}
    if nome == "drone":
        return {"x": cx - 7, "y": 11 - 0.4 * u, "z": cz + 13, "lx": cx + 0.5, "ly": 0.8, "lz": cz - 6, "fov": 48}
    if nome == "rosto":
        k = ease(_cl(u / 1.2))
        return {"x": cx - 0.35, "y": 2.35, "z": cz - 3.3 + 0.5 * k, "lx": cx - 0.4, "ly": 2.05, "lz": cz, "fov": 40}
    if nome == "rosto_parado":
        return {"x": cx - 0.3, "y": 2.4, "z": cz - 3.0, "lx": cx - 0.4, "ly": 2.0, "lz": cz, "fov": 42}
    if nome == "lado":
        return {"x": cx + 6.5, "y": 2.4, "z": cz - 1.5, "lx": cx, "ly": 1.0, "lz": cz - 1.5, "fov": 44}
    if nome == "lado_parado":
        return {"x": cx - 6.0 + 0.3 * u, "y": 2.6, "z": cz - 4.5, "lx": cx, "ly": 1.0, "lz": cz, "fov": 46}
    if nome == "frente_parado":
        return {"x": cx - 2.6, "y": 2.4, "z": cz - 7.0 + 0.2 * u, "lx": cx, "ly": 1.1, "lz": cz, "fov": 46}
    raise ValueError(nome)


def cara(t):
    nome = cena(t)
    if nome in ("gancho", "loop", "decide"):
        return "nervoso"
    if nome == "acontece":
        return "normal" if t < M["acende"] else "nervoso"
    if nome == "certo":
        return "feliz" if t >= M["completa"] else "normal"
    return "normal"


def estado(t):
    nome = cena(t)
    car = carro(t)
    c = {k: v for k, v in car.items() if k != "parado"}
    c["cara"] = cara(t)
    if nome == "certo" and t >= M["chama"] - 0.3:
        c["cel"] = True
    st = {"mundo": "dupla", "look": "v2", "contorno": True, "truck": None, "rig": None, "onc": None, "arrow": None, "zona": None,
          "xis": None, "pick": None, "tri": None, "trucks": {}, "placa": None, "fimFaixa": None, "moto": None, "fum": None,
          "tubo": None, "car": c, "peds": [], "freada": None, "cars": trafego(t, car), "cam": camera(t, car)}
    st["proj"] = [[car["x"] - 0.4, 2.15, car["z"] + 0.12],           # 0 cabeça
                  [car["x"], 1.2, car["z"]],                         # 1 carro
                  [XACOST + 0.4, 0.05, car["z"] - 18],               # 2 acostamento à frente
                  [car["x"], 0.05, car["z"] - 30]]                   # 3 pista à frente
    return st


# ------------------------------------------------------------------ gráficos 2D
def _txt(d, x, y, s, px, cor, contorno=0):
    f = _font(F_BLACK, px)
    w, h, off = texto_tam(s, f)
    d.text((x - w / 2 - off[0], y - h / 2 - off[1]), s, font=f, fill=cor, stroke_width=contorno, stroke_fill=PRETO)


def icone_oleo(d, cx, cy, s, cor):
    """almotolia (luz do óleo): corpo, alça, bico e a gotinha"""
    L = max(4, int(s * 0.07))
    corpo = [(cx - 0.55 * s, cy + 0.25 * s), (cx + 0.25 * s, cy + 0.25 * s), (cx + 0.38 * s, cy - 0.05 * s),
             (cx + 0.05 * s, cy - 0.05 * s), (cx - 0.05 * s, cy - 0.2 * s), (cx - 0.45 * s, cy - 0.2 * s), (cx - 0.55 * s, cy - 0.05 * s)]
    d.polygon(corpo, fill=cor)
    d.arc([cx - 0.85 * s, cy - 0.2 * s, cx - 0.4 * s, cy + 0.2 * s], 90, 270, fill=cor, width=L)
    d.line([cx - 0.3 * s, cy - 0.2 * s, cx - 0.3 * s, cy - 0.33 * s], fill=cor, width=L)
    d.line([cx - 0.42 * s, cy - 0.35 * s, cx - 0.18 * s, cy - 0.35 * s], fill=cor, width=L)
    d.line([cx + 0.33 * s, cy - 0.02 * s, cx + 0.75 * s, cy - 0.22 * s], fill=cor, width=L)
    d.ellipse([cx + 0.66 * s, cy + 0.02 * s, cx + 0.82 * s, cy + 0.22 * s], fill=cor)
    d.polygon([(cx + 0.74 * s, cy - 0.06 * s), (cx + 0.67 * s, cy + 0.08 * s), (cx + 0.81 * s, cy + 0.08 * s)], fill=cor)


def icone_motor(d, cx, cy, s, cor):
    """luz de injeção (motor), amarela"""
    L = max(4, int(s * 0.08))
    d.rectangle([cx - 0.45 * s, cy - 0.2 * s, cx + 0.35 * s, cy + 0.3 * s], outline=cor, width=L)
    d.rectangle([cx - 0.2 * s, cy - 0.38 * s, cx + 0.1 * s, cy - 0.2 * s], outline=cor, width=L)
    d.line([cx - 0.3 * s, cy - 0.38 * s, cx + 0.2 * s, cy - 0.38 * s], fill=cor, width=L)
    d.line([cx + 0.35 * s, cy - 0.05 * s, cx + 0.55 * s, cy - 0.05 * s], fill=cor, width=L)
    d.line([cx + 0.55 * s, cy - 0.2 * s, cx + 0.55 * s, cy + 0.2 * s], fill=cor, width=L)
    d.line([cx - 0.45 * s, cy + 0.05 * s, cx - 0.62 * s, cy + 0.05 * s], fill=cor, width=L)
    d.line([cx - 0.62 * s, cy - 0.12 * s, cx - 0.62 * s, cy + 0.22 * s], fill=cor, width=L)


def _brilho(img, cx, cy, r, cor, a):
    g = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse([cx - r, cy - r, cx + r, cy + r], fill=cor + (int(200 * a),))
    g = g.filter(ImageFilter.GaussianBlur(r * 0.45))
    img.alpha_composite(g)


def painel(t, oleo=1.0, motor_luz=0.0, kmh=100):
    """painel do carro: velocímetro, conta-giros e a coluna de luzes"""
    w, h = 980, 470
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 20, w - 10, h - 10], radius=90, fill=(0, 0, 0, 120))
    d.rounded_rectangle([0, 0, w - 20, h - 30], radius=90, fill=(24, 26, 33, 245), outline=BRANCO, width=7)
    for gx, val, mx, rot in ((215, kmh, 200, "km/h"), (w - 235, 2.6, 7, "x1000")):
        r = 150
        d.ellipse([gx - r, 220 - r, gx + r, 220 + r], fill=(14, 15, 20), outline=(90, 94, 106), width=8)
        a0, a1 = 135, 405
        for i in range(11):
            a = math.radians(a0 + (a1 - a0) * i / 10)
            d.line([gx + (r - 28) * math.cos(a), 220 + (r - 28) * math.sin(a), gx + (r - 8) * math.cos(a), 220 + (r - 8) * math.sin(a)], fill=BRANCO, width=6)
        a = math.radians(a0 + (a1 - a0) * min(1, val / mx))
        d.line([gx, 220, gx + (r - 30) * math.cos(a), 220 + (r - 30) * math.sin(a)], fill=(255, 90, 60), width=10)
        d.ellipse([gx - 16, 204, gx + 16, 236], fill=(200, 200, 210))
        _txt(d, gx, 300, rot, 30, (170, 174, 186))
    cx = (w - 20) / 2
    pis_o = oleo * (0.82 + 0.18 * math.sin(t * 9)) if oleo else 0
    if pis_o > 0:
        _brilho(im, cx, 150, 120, VERM_LUZ, pis_o)
    icone_oleo(d, cx - 8, 150, 150, VERM_LUZ if oleo else (60, 62, 70))
    if motor_luz > 0:
        _brilho(im, cx, 320, 95, AMAR_LUZ, motor_luz)
    icone_motor(d, cx, 320, 110, AMAR_LUZ if motor_luz else (60, 62, 70))
    return im


def motor_corte(t, modo, k=1.0):
    """corte do motor: modo 'ok' (óleo circulando), 'pouco' (óleo some), 'seco' (raspando), 'fundido'"""
    w, h = 860, 860
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w, h], radius=60, fill=(24, 26, 33, 235), outline=BRANCO, width=7)
    bloco = (150, 156, 168) if modo != "fundido" else (190, 70, 50)
    d.rounded_rectangle([140, 90, 720, 560], radius=30, fill=bloco, outline=PRETO, width=8)
    d.polygon([(110, 560), (750, 560), (690, 760), (170, 760)], fill=bloco, outline=PRETO, width=8)
    nivel = {"ok": 1.0, "pouco": 1.0 - 0.85 * k, "seco": 0.12, "fundido": 0.08}[modo]
    topo = 760 - 150 * nivel
    if nivel > 0:
        d.polygon([(170 + (760 - topo) * 0.3, topo), (690 - (760 - topo) * 0.3, topo), (690, 760), (170, 760)], fill=(120, 72, 20))
    parado = modo == "fundido"
    ph = 0 if parado else t * 11
    crank = (430, 470)
    for i, cxp in enumerate((310, 550)):
        d.rectangle([cxp - 85, 110, cxp + 85, 420], fill=(60, 64, 74), outline=PRETO, width=6)
        a = ph + i * math.pi
        pin = (crank[0] + 55 * math.cos(a + (0 if i == 0 else 0)), crank[1] + 55 * math.sin(a))
        py = 150 + 110 * (1 + math.cos(a)) / 2
        if modo == "seco":
            d.rectangle([cxp - 90, 110, cxp + 90, 420], outline=(255, 120, 40), width=10)
        d.rounded_rectangle([cxp - 78, py, cxp + 78, py + 95], radius=10, fill=(205, 208, 214), outline=PRETO, width=6)
        d.line([cxp, py + 70, pin[0], pin[1]], fill=(90, 94, 104), width=22)
    d.ellipse([crank[0] - 75, crank[1] - 75, crank[0] + 75, crank[1] + 75], fill=(110, 114, 126), outline=PRETO, width=6)
    if modo in ("ok", "pouco"):                     # gotinhas subindo pelo canal até os pistões
        canal = [(200, 720), (200, 520), (300, 520), (430, 470), (560, 520), (650, 520), (650, 440)]
        d.line(canal, fill=(90, 54, 14), width=16, joint="curve")
        n = 10 if modo == "ok" else max(0, int(10 * (1 - k)))
        L = sum(math.dist(a, b) for a, b in zip(canal[:-1], canal[1:]))
        for j in range(n):
            s = ((t * 0.45 + j / 10) % 1) * L
            for a, b in zip(canal[:-1], canal[1:]):
                seg = math.dist(a, b)
                if s <= seg:
                    f = s / seg
                    x, y = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
                    d.ellipse([x - 13, y - 13, x + 13, y + 13], fill=(240, 170, 40), outline=PRETO, width=3)
                    break
                s -= seg
    if modo == "seco":
        rnd = random.Random(int(t * FPS))
        for cxp in (310, 550):
            for j in range(7):
                x0 = cxp + rnd.choice((-1, 1)) * 85
                y0 = rnd.uniform(150, 380)
                a = rnd.uniform(0, 2 * math.pi)
                d.line([x0, y0, x0 + 45 * math.cos(a), y0 + 45 * math.sin(a)], fill=(255, 220, 60), width=7)
    if modo == "fundido":
        for x0, y0 in ((250, 140), (520, 200), (600, 380)):
            pts = [(x0, y0)]
            for j in range(5):
                pts.append((pts[-1][0] + random.Random(x0 + j).uniform(-25, 25), pts[-1][1] + 30))
            d.line(pts, fill=PRETO, width=8)
        for j in range(5):                          # fumaça
            r = 40 + 14 * j + 10 * math.sin(t * 3 + j)
            y = 80 - 40 * j - (t * 30) % 40
            d.ellipse([300 + 60 * j - r, y - r + 60, 300 + 60 * j + r, y + r + 60], fill=(120, 120, 128, 170))
    _txt(d, w / 2, 810, {"ok": "ÓLEO CIRCULANDO", "pouco": "PRESSÃO CAINDO", "seco": "METAL COM METAL",
                         "fundido": "MOTOR FUNDIDO"}[modo], 52, {"ok": VERDE_CLARO, "pouco": AMARELO_VIVO,
                                                                 "seco": (255, 140, 60), "fundido": VERM_CLARO}[modo])
    return im


def vareta(nivel, t):
    """vareta do óleo: nivel 0..1 (MIN = 0.35, MAX = 0.75)"""
    w, h = 420, 1000
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w, h], radius=50, fill=(24, 26, 33, 235), outline=BRANCO, width=7)
    cx = w / 2
    d.ellipse([cx - 70, 40, cx + 70, 160], outline=(250, 204, 21), width=26)
    d.rectangle([cx - 14, 150, cx + 14, 900], fill=(190, 194, 204), outline=PRETO, width=4)
    yb, yt = 900, 520                                     # faixa de medição embaixo
    d.rectangle([cx - 22, yt, cx + 22, yb], fill=(170, 174, 184), outline=PRETO, width=4)
    y = yb - (yb - yt) * nivel
    d.rectangle([cx - 22, y, cx + 22, yb], fill=(150, 92, 22), outline=PRETO, width=4)
    for nome, f in (("MAX", 0.75), ("MIN", 0.35)):
        yy = yb - (yb - yt) * f
        d.line([cx - 50, yy, cx + 50, yy], fill=BRANCO, width=8)
        _txt(d, cx + 120, yy, nome, 46, BRANCO, contorno=3)
    return im


# ------------------------------------------------------------------ sobreposições
def _c(txt, fundo, cor=BRANCO, tam=56, **kw):
    return cartao([txt], fundo=fundo, cor_txt=cor, tam=tam, **kw)


def placa_verde():
    im = Image.new("RGBA", (640, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 630, 290], radius=26, fill=(21, 128, 61), outline=BRANCO, width=10)
    _txt(d, 315, 95, "CASA", 96, BRANCO)
    _txt(d, 315, 210, "20 km", 96, BRANCO)
    return im


CARDS = {
    "barulho": _c("SEM BARULHO NENHUM", BRANCO, PRETO, 52),
    "pressao": _c("LUZ DA PRESSÃO DO ÓLEO", BRANCO, PRETO, 48),
    "conserto": _c("CONSERTO > CARRO USADO", VERMELHO, BRANCO, 50),
    "certo": _c("O CERTO É:", VERDE, tam=60),
    "encosta": _c("ENCOSTA COM SEGURANÇA", BRANCO, PRETO, 50),
    "desliga": _c("DESLIGA O MOTOR", BRANCO, PRETO, 56),
    "espera": _c("ESPERA UNS MINUTOS", BRANCO, PRETO, 52),
    "guincho": _c("LUZ CONTINUA? GUINCHO", VERMELHO, BRANCO, 50),
}
PLACA = placa_verde()
CORES = {"vermelha": VERMELHO, "gotinha": VERMELHO, "encosta": VERDE, "continua": VERMELHO, "óleo": AMARELO_VIVO,
         "pare": VERMELHO, "pressão": AMARELO_VIVO, "fundir": VERMELHO, "metal": VERMELHO, "encostar": VERDE,
         "desligar": VERDE, "vareta": AMARELO_VIVO, "baixo": VERMELHO, "completa": VERDE, "guincho": VERMELHO,
         "amarela": AMARELO_VIVO, "atenção": AMARELO_VIVO, "para": VERMELHO, "normal": AMARELO_VIVO, "20": AMARELO_VIVO}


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


def escurece(img, a=0.5):
    return Image.blend(img, Image.new("RGB", img.size, (10, 12, 18)), a)


def colar_rgba(img, im, cx, cy, dt, dur=0.3):
    """cola com pop de escala"""
    k = _cl(dt / dur)
    if k <= 0:
        return img
    e = 0.6 + 0.4 * ease(k) + 0.06 * math.sin(math.pi * k)
    im2 = im.resize((max(1, int(im.width * e)), max(1, int(im.height * e))), Image.BILINEAR)
    base = img.convert("RGBA")
    base.alpha_composite(im2, (int(cx - im2.width / 2), int(cy - im2.height / 2)))
    return base.convert("RGB")


def sobrepor(img, t, proj):
    img = punch(img, t)
    nome, cn = cena(t), camera_nome(t)
    P = lambda i: tuple(proj[i][:2])

    def tit(linhas, t0, tam=110, fixo=False):
        titulo(img, linhas, 130, 9 if fixo else t - t0, tam=tam)

    def card(k, t0, y=120):
        colar_animado(img, CARDS[k], W / 2, y, t - t0)

    def ok(*i):
        return all(proj[j][2] for j in i)

    if nome in ("gancho", "loop"):
        img = colar_rgba(img, painel(t), W / 2, 1060, 9 if nome == "gancho" else t - M["porque"])
        if nome == "gancho":
            if t < M["voce"]:
                tit([[("ACENDEU ESSA", BRANCO)], [("LUZ VERMELHA", VERMELHO)]], 0, tam=104, fixo=True)
            else:
                tit([[("ENCOSTA OU", BRANCO)], [("CONTINUA?", VERMELHO)]], M["voce"], tam=120)
        if nome == "gancho" and M["gotinha"] - 0.3 <= t < M["voce"]:
            g2.aponta(img, "A DA GOTINHA", (W / 2 + 60, 920), (W * 0.62, 560), t - M["gotinha"] + 0.3, cor=VERM_CLARO)
        if nome == "loop":
            tit([[("ENCOSTA OU", BRANCO)], [("CONTINUA?", VERMELHO)]], M["porque"], tam=120)
    elif nome == "acontece":
        if M["faltam"] - 0.1 <= t < M["luz2"] - 0.15:
            img = colar_rgba(img, PLACA, W / 2, 560, t - M["faltam"] + 0.1)
        if cn == "painel":
            img = colar_rgba(img, painel(t, oleo=1.0 if t >= M["acende"] else 0.0), W / 2, 1060, t - M["luz2"] + 0.15)
            if t >= M["acende"]:
                g2.onomatopeia(img, "PLIM!", W * 0.7, 760, t - M["acende"], tam=120, rot=8, dur=0.9)
        if cn == "rosto" and t >= M["sem"] - 0.1:
            card("barulho", M["sem"] - 0.1)
            g2.balao(img, "TÁ NORMAL...", (W * 0.42, P(0)[1]), t - M["normal"], tam=58, lado=1, dy=-300)
    elif nome == "decide":
        tit([[("ENCOSTA OU", BRANCO)], [("CONTINUA?", VERMELHO)]], M["decide"], tam=120)
        if ok(2):
            g2.aponta(img, "ENCOSTA?", P(2), (W * 0.76, P(2)[1] - 330), t - M["decide"] - 0.3, cor=VERDE_CLARO, tam=70)
        if ok(3):
            g2.aponta(img, "CONTINUA?", P(3), (W * 0.3, P(3)[1] - 300), t - M["decide"] - 0.7, cor=VERM_CLARO, tam=70)
    elif nome == "regra":
        img = colar_rgba(img, painel(t), W / 2, 1060, t - M["luz3"])
        if t >= M["pare"] - 0.1:
            g2.carimbo(img, ["VERMELHA", "= PARE"], W / 2, 520, t - M["pare"] + 0.1, tam=120)
        if t >= M["pressao"] - 0.3:
            card("pressao", M["pressao"] - 0.3)
    elif nome == "motor":
        img = escurece(img, 0.45)
        if t < M["sem2"]:
            modo, k = ("ok", 1) if t < M["chegando"] - 0.3 else ("pouco", _cl((t - M["chegando"] + 0.3) / 1.8))
        elif t < M["fundir"] - 0.1:
            modo, k = "seco", 1
        else:
            modo, k = "fundido", 1
        img = colar_rgba(img, motor_corte(t, modo, k), W / 2, 830, t - M["ela"] + 0.2)
        if M["metal"] - 0.1 <= t < M["fundir"] - 0.1:
            g2.onomatopeia(img, "CRÉÉÉC!", W * 0.5, 330, t - M["metal"] + 0.1, tam=130, rot=-6, dur=1.2)
        if t >= M["fundir"] - 0.1 and t < M["conserto"] - 0.2:
            g2.carimbo(img, ["EM POUCOS", "MINUTOS"], W / 2, 260, t - M["fundir"] + 0.1, tam=100)
        if t >= M["conserto"] - 0.2:
            card("conserto", M["conserto"] - 0.2)
    elif nome == "certo":
        if not (M["completa"] - 0.1 <= t < M["nivel"] - 0.2):
            card("certo", M["certo"] - 0.5)
        if M["encostar"] - 0.1 <= t < M["desligar"]:
            card("encosta", M["encostar"] - 0.1, 250)
        if M["desligar"] <= t < M["espera"]:
            card("desliga", M["desligar"], 250)
        if M["espera"] <= t < M["vareta"] - 0.3:
            card("espera", M["espera"], 250)
        if M["vareta"] - 0.3 <= t < M["nivel"] - 0.2:
            img = escurece(img, 0.35)
            lv = 0.22 if t < M["completa"] else 0.22 + 0.5 * ease(_cl((t - M["completa"]) / 0.9))
            img = colar_rgba(img, vareta(lv, t), W / 2, 880, t - M["vareta"] + 0.3)
            if t >= M["baixo"] - 0.1 and t < M["completa"]:
                g2.aponta(img, "BAIXO!", (W / 2 + 22, 1220), (W * 0.78, 1150), t - M["baixo"] + 0.1, cor=VERM_CLARO)
            if t >= M["completa"]:
                g2.carimbo(img, ["COMPLETA"], W / 2, 300, t - M["completa"], cor=(22, 163, 74), tam=110)
        if t >= M["nivel"] - 0.2:
            img = colar_rgba(img, painel(t, kmh=0), W / 2, 1080, t - M["nivel"] + 0.2)
            if t >= M["chama"] - 0.3:
                card("guincho", M["chama"] - 0.3, 250)
    elif nome == "regra2":
        am = 1.0 if t >= M["amarela"] - 0.2 else 0.0
        vm = 1.0 if t >= M["vermelha2"] - 0.2 else 0.0
        img = escurece(img, 0.3)
        img = colar_rgba(img, painel(t, oleo=vm, motor_luz=am, kmh=0), W / 2, 900, t - M["guarda"])
        if am:
            g2.aponta(img, "ATENÇÃO", (W / 2 - 10 + 110, 900 + 85), (W * 0.78, 1250), t - M["amarela"] + 0.2, cor=AMARELO_VIVO)
        if vm:
            g2.carimbo(img, ["VERMELHA:", "PARA"], W / 2, 380, t - M["vermelha2"] + 0.2, tam=120)
    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…"), t - ini, y=1440 if nome not in ("motor",) else 1500, cor=CORES.get(_n(p), BRANCO))
    return img


# ------------------------------------------------------------------ som
def trilha_sfx(caminho):
    import sfx
    import numpy as np
    tr = sfx.Trilha(DUR)
    tr.add(0, sfx.estrada(DUR + 1), 0.035)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.35)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.12, sfx.whoosh(0.25), 0.16)
    tt = np.arange(int(sfx.SR * 0.35)) / sfx.SR
    plim = np.sin(2 * np.pi * 1320 * tt) * np.exp(-tt * 9) + 0.5 * np.sin(2 * np.pi * 1980 * tt) * np.exp(-tt * 12)
    tr.add(0.05, plim, 0.35)
    tr.add(M["acende"], plim, 0.45)
    d = M["fundir"] - M["metal"]
    rasp = sfx._bp(sfx._ruido(d + 0.2), 1800, 6000) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 11 * np.arange(int(sfx.SR * (d + 0.2))) / sfx.SR)))
    tr.add(M["metal"] - 0.1, rasp / np.abs(rasp).max(), 0.22)
    tr.add(M["fundir"] - 0.1, sfx.batida(0.8), 0.5)
    tr.add(M["pare"] - 0.1, sfx.errado(), 0.35)
    tr.add(M["completa"], sfx.certo(), 0.4)
    tr.add(M["vermelha2"] - 0.2, sfx.errado(), 0.35)
    for i in range(8):
        tr.add(M["certo"] - 0.5 + i * 0.33, sfx.pisca_tic(), 0.3)
    for i, p in enumerate([M["faltam"] - 0.1, M["sem"] - 0.1, M["pressao"] - 0.3, M["conserto"] - 0.2, M["encostar"] - 0.1,
                           M["desligar"], M["espera"], M["chama"] - 0.3]):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.35)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    prev = sys.argv[1:] and sys.argv[1] == "preview"
    ts = ([float(x) for x in os.environ.get("TS", "0 2.4 4.0 6.5 7.6 9.8 11.5 13.3 15.2 17.0 19.0 21.0 22.8 25.0 27.0 29.5 32.5 34.6 36.0 37.0 38.3 39.6 41.0 42.4 44.8 46.6 48.5").split()]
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
