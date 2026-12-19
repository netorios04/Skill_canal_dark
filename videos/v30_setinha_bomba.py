#!/usr/bin/env python3
"""v30 "Sabe essa setinha do lado da bomba de combustível, no painel? Quase ninguém sabe pra que serve." — ESTILO V2.
Posto (mundo 'posto': cobertura, ilha de bombas no x = 0, loja), conversível com tampa do tanque (s.car.tampa / tampaLado),
painel 2D com o marcador de combustível e a setinha, corte do tanque (bomba coberta x bomba exposta).
O vídeo corta em "...lembra:" e o começo fecha o loop.
Uso: python3 v30_setinha_bomba.py [preview]   (TS="1 2 3" escolhe os tempos da prévia)"""
import os, sys, json, math, subprocess, re
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor")); sys.path.insert(0, AQUI)
import motor
from motor import (ease, lerp, cartao, colar_animado, palavra_grande, titulo, palavra_em, alinhar_roteiro, rotulo, font, F_BLACK,
                   F_XBOLD, PRETO, BRANCO, VERDE, VERMELHO, AMARELO_VIVO, W, H, FPS)
import grafico2 as g2
from PIL import Image, ImageDraw

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v30_setinha_bomba.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v30_narracao.mp3")
PAL_TODO = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v30_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
_ifim = [i for i, p in enumerate(PAL_TODO) if _n(p[0]) == "lembra"][-1]
PAL = PAL_TODO[:_ifim + 1]
DUR = PAL[-1][2] + 0.15
TMP = os.path.join(AQUI, "_tmp_v30"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "30_setinha_bomba.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")
VERDE_CLARO = (74, 222, 128)
VERM_CLARO = (248, 113, 113)
AMBAR = (251, 176, 36)


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


def _cl(x):
    return max(0.0, min(1.0, x))


M = {k: T(*v) if isinstance(v, tuple) else T(v) for k, v in {
    "setinha": ("setinha", 1), "bomba": ("bomba", 1), "painel": "painel", "quase": ("Quase", 1), "ninguem": "ninguém",
    "carro": ("Carro", 1), "entra": "entra", "posto": "posto", "errado": ("errado", 1), "volta": "volta", "fila": "fila",
    "olhando": "olhando", "comenta": "Comenta", "setinha2": ("setinha", 2), "tampa": ("tampa", 1), "seta_e": ("Seta", 1),
    "seta_d": ("Seta", 2), "quase2": ("Quase", 2), "triangulo": "triângulo", "seta3": ("seta", 3), "sempre": ("sempre", 1),
    "desenho": "desenho", "outra": "outra", "reserva": "reserva", "rodar": "rodar", "mas": "mas", "abusa": "abusa",
    "andar": "Andar", "fundo": "fundo", "forca": "força", "manda": "Manda", "errado2": ("errado", 2), "abastecer": "abastecer"}.items()}
M["a_set"] = M["setinha2"] - 0.14
M["e_outra"] = M["outra"] - 0.4
M["e_lembra"] = M["abastecer"] - 0.42

# ------------------------------------------------------------------ cena
XE, XC = -2.0, 2.0                    # parado do lado errado (bomba à direita) / certo (bomba à esquerda, tampa à esquerda)


def cena(t):
    for nome, a in (("loop", M["e_lembra"]), ("manda", M["manda"]), ("reserva", M["e_outra"]), ("todo", M["quase2"]),
                    ("lado", M["a_set"]), ("comenta", M["comenta"]), ("erro", M["carro"])):
        if t >= a:
            return nome
    return "gancho"


def _volta_pts():
    pts = [(XE, 0.0), (XE, -10.0)]
    for i in range(1, 13):
        a = math.pi * i / 12
        pts.append((XE + 6 - 6 * math.cos(a), -10 - 6 * math.sin(a)))   # meia-volta pela frente da ilha, pra direita
    pts += [(XE + 12, -4.0), (XE + 12, 12.0)]
    for i in range(1, 13):
        a = math.pi * i / 12
        pts.append((XE + 12 - 4 * (1 - math.cos(a)), 12 + 4 * math.sin(a)))
    pts += [(XC, 10.0), (XC, 0.0)]
    return pts


VOLTA = _volta_pts()


def _ao_longo(pts, k):
    seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    tot = sum(seg); d = k * tot
    for (a, b), L in zip(zip(pts, pts[1:]), seg):
        if d <= L:
            u = d / L if L else 0
            return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, math.atan2(-(b[0] - a[0]), -(b[1] - a[1]))
        d -= L
    a, b = pts[-2], pts[-1]
    return b[0], b[1], math.atan2(-(b[0] - a[0]), -(b[1] - a[1]))


def carro(t):
    nome = cena(t)
    car = {"conv": True, "cara": "normal", "x": XC, "z": 0.0, "yaw": 0.0, "tampaLado": "esq"}
    if nome == "gancho" or nome == "loop":
        car.update({"x": XE, "cara": "nervoso"})
    elif nome == "erro":
        if t < M["errado"]:
            k = ease(_cl((t - M["carro"]) / (M["errado"] - M["carro"] - 0.2)))
            car.update({"x": XE, "z": lerp(28, 0, k), "freio": k > 0.85})
        elif t < M["volta"] - 0.2:
            car.update({"x": XE, "cara": "bravo"})
        else:
            k = ease(_cl((t - M["volta"] + 0.2) / 3.0))
            x, z, yaw = _ao_longo(VOLTA, k)
            car.update({"x": x, "z": z, "yaw": yaw, "cara": "nervoso"})
    elif nome == "comenta":
        x, z, yaw = _ao_longo(VOLTA, ease(_cl((t - M["volta"] + 0.2) / 3.0)))
        car.update({"x": x, "z": z, "yaw": yaw, "cara": "feliz"})
    elif nome == "lado":
        car["cara"] = "feliz"
        if M["seta_d"] - 0.1 <= t:
            car["tampaLado"] = "dir"
        car["tampa"] = 1.0 if t >= M["tampa"] - 0.1 else 0.0
    elif nome in ("todo", "reserva"):
        car["cara"] = "normal" if nome == "todo" else ("nervoso" if t >= M["andar"] else "normal")
    elif nome == "manda":
        car["cara"] = "feliz"; car["tampa"] = 1.0
    return car


def fila(t):
    nome = cena(t)
    if nome in ("gancho", "loop") or (nome == "erro" and t >= M["errado"] - 0.6):
        return [{"x": XE, "z": 8.5, "yaw": 0}, {"x": XE, "z": 15.0, "yaw": 0}]
    return [{"x": XE, "z": 9.0, "yaw": 0}] if nome in ("lado", "todo", "reserva", "manda") else []


def pedestres(t):
    nome = cena(t)
    if nome in ("erro", "gancho", "loop"):
        o = 1.0 if (nome != "erro" or t >= M["errado"]) else 0.0
        return [{"x": 7.5, "z": -2.5, "yaw": math.pi / 2 + 0.3, "anda": 0, "fase": 0, "susto": 0.4 * o, "olha": 0},
                {"x": 8.6, "z": -1.2, "yaw": math.pi / 2 + 0.2, "anda": 0, "fase": 0, "susto": 0.2 * o, "olha": 0}]
    return []


# ------------------------------------------------------------------ câmeras
CORTES_CAM = sorted([
    (0, "rosto"), (M["carro"], "chega"), (M["errado"] - 0.1, "tampa_errada"), (M["volta"] - 0.2, "drone"), (M["fila"] - 0.1, "fila"),
    (M["comenta"], "drone"), (M["a_set"], "topo"), (M["quase2"], "lado_certo"), (M["e_outra"], "rosto"), (M["andar"] - 0.2, "lado_certo"),
    (M["manda"], "lado_certo"), (M["e_lembra"], "rosto")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["carro"], M["comenta"], M["a_set"], M["quase2"], M["e_outra"], M["manda"], M["e_lembra"]]


def camera_nome(t):
    return [n for c, n in CORTES_CAM if c <= t][-1]


def camera(t, car):
    c0 = [c for c, _ in CORTES_CAM if c <= t][-1]
    nome = camera_nome(t); u = t - c0
    cx, cz = car["x"], car["z"]
    if nome == "rosto":
        return {"x": cx - 0.45, "y": 1.95, "z": cz - 2.9, "lx": cx - 0.4, "ly": 1.7, "lz": cz, "fov": 44}
    if nome == "chega":
        return {"x": -9.5, "y": 3.2, "z": -8.0 + 0.3 * u, "lx": -2.0, "ly": 0.8, "lz": 9.0, "fov": 50}
    if nome == "tampa_errada":                # tampa do lado de fora, bomba do outro lado
        return {"x": XE - 4.6, "y": 4.6, "z": 6.0, "lx": XE + 0.6, "ly": 0.6, "lz": 0.0, "fov": 50}
    if nome == "drone":
        return {"x": 13.0, "y": 19.0, "z": 20.0, "lx": 2.5, "ly": 0.0, "lz": -2.0, "fov": 54}
    if nome == "fila":
        return {"x": -6.5, "y": 2.0, "z": 20.0, "lx": XE, "ly": 1.0, "lz": 4.0, "fov": 46}
    if nome == "topo":
        return {"x": cx + 0.01, "y": 12.5, "z": cz + 1.2, "lx": cx, "ly": 0.0, "lz": cz + 0.2, "fov": 50}
    if nome == "lado_certo":
        return {"x": cx + 1.5, "y": 6.5, "z": cz - 6.0, "lx": cx - 0.8, "ly": 0.5, "lz": cz + 0.8, "fov": 48}
    raise ValueError(nome)


def estado(t):
    car = carro(t)
    st = {"mundo": "posto", "look": "v2", "contorno": True, "truck": None, "rig": None, "onc": None, "arrow": None, "zona": None,
          "xis": None, "pick": None, "tri": None, "trucks": {}, "placa": None, "fimFaixa": None, "moto": None, "fum": None,
          "tubo": None, "car": car, "peds": pedestres(t), "freada": None, "cars": fila(t), "cam": camera(t, car)}
    if cena(t) == "erro" and t >= M["volta"] - 0.3 or cena(t) == "comenta":
        st["tubo"] = {"pts": [[x, z] for x, z in VOLTA], "cor": "#f59e0b", "prog": ease(_cl((t - M["volta"] + 0.3) / 1.2)), "r": 0.25}
    cx, cz, yw = car["x"], car["z"], car["yaw"]
    sd = 1 if car["tampaLado"] == "dir" else -1
    tx = cx + sd * 1.0 * math.cos(yw) + 1.15 * math.sin(yw)
    tz = cz - sd * 1.0 * math.sin(yw) + 1.15 * math.cos(yw)
    st["proj"] = [[tx, 0.86, tz],                     # 0 tampa do tanque
                  [0.0, 1.3, -3.2],                   # 1 bomba
                  [cx, 1.2, cz],                      # 2 carro
                  [cx - 0.35, 2.05, cz + 0.1],        # 3 sua cabeça
                  [7.5, 1.9, -2.5],                   # 4 pedestre olhando
                  [XE, 1.3, 8.5]]                     # 5 carro da fila
    return st


# ------------------------------------------------------------------ 2D
def bomba_icone(d, x, y, esc, cor):
    w, h = 62 * esc, 90 * esc
    d.rounded_rectangle([x, y, x + w, y + h], radius=int(8 * esc), fill=cor)
    d.rectangle([x + 10 * esc, y + 12 * esc, x + w - 10 * esc, y + 36 * esc], fill=(20, 22, 26))
    d.line([(x + w, y + 24 * esc), (x + w + 18 * esc, y + 24 * esc), (x + w + 18 * esc, y + 70 * esc), (x + w + 8 * esc, y + 80 * esc)],
           fill=cor, width=int(7 * esc))


def painel_comb(nivel, seta, t, reserva=False, forma="tri", destaque=True):
    """marcador de combustível: arco E-F, ponteiro, bombinha e a setinha (tri ou seta) do lado da tampa"""
    w, h = 900, 560
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([12, 20, w - 4, h - 4], radius=60, fill=(0, 0, 0, 120))
    d.rounded_rectangle([4, 4, w - 12, h - 12], radius=60, fill=(22, 24, 29), outline=PRETO, width=8)
    cx, cy, r = w / 2 - 4, 360, 250
    d.arc([cx - r, cy - r, cx + r, cy + r], 200, 340, fill=(200, 205, 212), width=14)
    for i in range(9):
        a = math.radians(200 + 140 * i / 8)
        r1 = r - (34 if i % 4 == 0 else 20)
        d.line([(cx + r * math.cos(a), cy + r * math.sin(a)), (cx + r1 * math.cos(a), cy + r1 * math.sin(a))], fill=BRANCO, width=8)
    f = font(F_BLACK, 56)
    d.text((cx - r - 10, cy - 120), "E", font=f, fill=(239, 68, 68)); d.text((cx + r - 36, cy - 120), "F", font=f, fill=BRANCO)
    a = math.radians(200 + 140 * _cl(nivel))
    d.line([(cx, cy), (cx + (r - 40) * math.cos(a), cy + (r - 40) * math.sin(a))], fill=(255, 77, 77), width=14)
    d.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=(60, 64, 72), outline=BRANCO, width=4)
    pisca = (t * 2.2) % 1 < 0.6
    cor_b = AMBAR if reserva and pisca else (230, 233, 238)
    bomba_icone(d, cx - 50, cy + 60, 1.25, cor_b)
    if seta:
        s = -1 if seta == "esq" else 1
        x0 = cx - 50 + (-62 if s < 0 else 62 * 1.25 + 60)
        yc = cy + 60 + 56
        cs = AMARELO_VIVO if destaque and pisca else (230, 233, 238)
        if forma == "tri":
            d.polygon([(x0 + s * 40, yc), (x0 - s * 10, yc - 34), (x0 - s * 10, yc + 34)], fill=cs)
        else:
            d.line([(x0 - s * 30, yc), (x0 + s * 30, yc)], fill=cs, width=14)
            d.polygon([(x0 + s * 52, yc), (x0 + s * 18, yc - 30), (x0 + s * 18, yc + 30)], fill=cs)
    return im


def tanque(nivel, t):
    """corte do tanque: bomba elétrica lá no fundo, resfriada pelo combustível; no fundo do tanque ela trabalha seca"""
    w, h = 820, 520
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([12, 20, w - 4, h - 4], radius=40, fill=(0, 0, 0, 110))
    d.rounded_rectangle([4, 4, w - 12, h - 12], radius=40, fill=BRANCO, outline=PRETO, width=7)
    x0, y0, x1, y1 = 60, 90, w - 70, h - 60
    d.rounded_rectangle([x0, y0, x1, y1], radius=50, fill=(228, 232, 238), outline=PRETO, width=8)
    yn = y1 - (y1 - y0) * nivel
    d.rounded_rectangle([x0 + 8, max(yn, y0 + 8), x1 - 8, y1 - 8], radius=42, fill=(250, 190, 60))
    for i in range(int((x1 - x0) / 60)):
        xx = x0 + 30 + i * 60
        d.arc([xx - 30, yn - 10, xx + 30, yn + 10], 0, 180, fill=(230, 160, 30), width=4)
    px, py = (x0 + x1) / 2 - 40, y1 - 150                     # bomba
    quente = nivel < 0.25
    cor = (239, 68, 68) if quente else (100, 116, 139)
    d.rounded_rectangle([px, py, px + 80, py + 130], radius=16, fill=cor, outline=PRETO, width=6)
    d.line([(px + 40, py), (px + 40, y0 + 6)], fill=PRETO, width=10)
    if quente:
        for j in range(3):
            xx = px + 10 + j * 30
            d.line([(xx + 8 * math.sin(t * 9 + k + j), py - 14 - k * 12) for k in range(5)], fill=(239, 68, 68), width=5)
    f = font(F_XBOLD, 34)
    d.text((x0 + 10, 28), "TANQUE", font=f, fill=(90, 96, 106))
    return im


def colar(img, im, cx, cy, dt, dur=0.3):
    if dt < 0:
        return
    k = ease(_cl(dt / dur))
    esc = 0.6 + 0.4 * k
    im2 = im.resize((max(1, int(im.width * esc)), max(1, int(im.height * esc))))
    if k < 1:
        a = im2.split()[3].point(lambda v: int(v * k)); im2.putalpha(a)
    img.paste(im2, (int(cx - im2.width / 2), int(cy - im2.height / 2)), im2)


def _c(linhas, fundo, cor=BRANCO, tam=56):
    return cartao(linhas if isinstance(linhas, list) else [linhas], fundo=fundo, cor_txt=cor, tam=tam)


CARDS = {
    "alugado": _c("CARRO ALUGADO OU EMPRESTADO", BRANCO, PRETO, 46), "tampa": _c("APONTA O LADO DA TAMPA", VERDE, BRANCO, 54),
    "esq": _c("TAMPA NA ESQUERDA", BRANCO, PRETO, 54), "dir": _c("TAMPA NA DIREITA", BRANCO, PRETO, 54),
    "todo": _c("QUASE TODO CARRO NOVO TEM", BRANCO, PRETO, 50), "colada": _c("SEMPRE COLADA NA BOMBINHA", VERDE, BRANCO, 50),
    "reserva": _c("LUZ DA RESERVA ACESA?", BRANCO, PRETO, 54), "pouco": _c("DÁ PRA RODAR MAIS UM POUCO", VERDE, BRANCO, 48),
    "abusa": _c("MAS NÃO ABUSA", VERMELHO, BRANCO, 60), "forca": _c("FUNDO DO TANQUE FORÇA A BOMBA", VERMELHO, BRANCO, 46),
    "manda": _c(["MANDA PRA QUEM VIVE PARANDO", "DO LADO ERRADO"], AMARELO_VIVO, PRETO, 48),
}
CORES = {"setinha": AMARELO_VIVO, "esquerda": AMARELO_VIVO, "direita": AMARELO_VIVO, "tampa": VERDE_CLARO, "errado": VERMELHO,
         "volta": AMBAR, "triângulo": AMARELO_VIVO, "seta": AMARELO_VIVO, "reserva": AMBAR, "abusa": VERMELHO, "força": VERMELHO,
         "fundo": VERMELHO, "ninguém": VERMELHO, "olhando": VERMELHO}


def punch(img, t):
    c = max([c for c in CORTES if c <= t], default=-9)
    k = (t - c) / 0.3
    if k < 1:
        z = 1 + 0.07 * (1 - ease(k))
        w, h = img.size
        cw, ch = int(w / z), int(h / z)
        x0, y0 = (w - cw) // 2, (h - ch) // 2
        img = img.crop((x0, y0, x0 + cw, y0 + ch)).resize((w, h), Image.BILINEAR)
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
        colar(img, painel_comb(0.45, "esq", t), W / 2, 760, t - (0 if nome == "gancho" else M["e_lembra"]) + 0.3)
        if nome == "gancho":
            tit([[("ESSA SETINHA", BRANCO)], [("NO PAINEL", VERMELHO)]], 0, fixo=True)
            if t < M["ninguem"] - 0.1:
                g2.aponta(img, "PRA QUE SERVE?", (W / 2 - 160, 930), (W * 0.36, 1200), t - M["setinha"], tam=70)
            else:
                g2.carimbo(img, ["QUASE NINGUÉM", "SABE"], W / 2, 1180, t - M["ninguem"] + 0.1, tam=96)
    elif nome == "erro":
        if t < M["errado"] - 0.1:
            card("alugado", M["carro"])
        if t >= M["errado"] - 0.1 and t < M["volta"] - 0.2:
            g2.carimbo(img, ["LADO ERRADO!"], W / 2, 300, t - M["errado"] + 0.1, tam=110)
            if ok(0):
                g2.aponta(img, "A TAMPA", P(0), (W * 0.22, 1200), t - M["errado"] + 0.1, cor=VERM_CLARO, tam=64)
            if ok(1):
                g2.aponta(img, "A BOMBA", P(1), (W * 0.78, 640), t - M["errado"] - 0.2, cor=AMARELO_VIVO, tam=64)
        if cn == "fila" and ok(5):
            g2.onomatopeia(img, "BIIIP!", P(5)[0] + 60, P(5)[1] - 320, t - M["fila"] + 0.1, tam=130, rot=-8, dur=1.0)
    elif nome == "comenta":
        tit([[("VOCÊ SABIA", BRANCO)], [("DESSA?", VERMELHO)]], M["comenta"])
    elif nome == "lado":
        lado = "dir" if t >= M["seta_d"] - 0.1 else "esq"
        colar(img, painel_comb(0.6, lado, t).resize((600, 373)), W / 2, 440, t - M["a_set"])
        if t < M["seta_e"] - 0.1:
            card("tampa", M["tampa"] - 0.2)
        else:
            card(lado, M["seta_e"] - 0.1 if lado == "esq" else M["seta_d"] - 0.1)
        if ok(0) and t >= M["tampa"] - 0.1:
            g2.aponta(img, "TAMPA", P(0), (P(0)[0] + (-230 if lado == "esq" else 230), P(0)[1] - 120), t - M["tampa"] + 0.1,
                      cor=VERDE_CLARO, tam=70)
    elif nome == "todo":
        card("todo", M["quase2"])
        if t >= M["triangulo"] - 0.2:
            colar(img, painel_comb(0.7, "esq", t, forma="tri").resize((480, 299)), W * 0.27, 760, t - M["triangulo"] + 0.2)
        if t >= M["seta3"] - 0.2:
            colar(img, painel_comb(0.7, "dir", t, forma="seta").resize((480, 299)), W * 0.73, 760, t - M["seta3"] + 0.2)
        if t >= M["sempre"] - 0.15:
            card("colada", M["sempre"] - 0.15, 1080)
    elif nome == "reserva":
        if t < M["andar"] - 0.2:
            colar(img, painel_comb(0.04, "esq", t, reserva=t >= M["reserva"] - 0.1, destaque=False), W / 2, 820, t - M["e_outra"])
            card("reserva", M["reserva"] - 0.3)
            if t >= M["rodar"] - 0.15:
                card("pouco", M["rodar"] - 0.15, 250)
            if t >= M["mas"] - 0.1:
                card("abusa", M["mas"] - 0.1, 1160)
        else:
            nv = 0.6 - 0.55 * ease(_cl((t - M["fundo"] + 0.3) / 0.8))
            colar(img, tanque(nv, t), W / 2, 760, t - M["andar"] + 0.2)
            if t >= M["forca"] - 0.15:
                card("forca", M["forca"] - 0.15)
    elif nome == "manda":
        card("manda", M["manda"])
        if ok(0):
            g2.aponta(img, "LADO CERTO", P(0), (W * 0.36, P(0)[1] - 380), t - M["manda"] - 0.3, cor=VERDE_CLARO, tam=70)
    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…"), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
    return img


# ------------------------------------------------------------------ som
def trilha_sfx(caminho):
    import sfx
    import numpy as np
    tr = sfx.Trilha(DUR)
    amb = sfx._lp(sfx._ruido(DUR + 0.5), 400); amb = amb / np.abs(amb).max()
    tr.add(0, amb, 0.025)
    t0 = 0.0
    while t0 < DUR - 0.2:                                   # tic da setinha piscando nos painéis
        if cena(t0) in ("gancho", "loop", "lado"):
            tr.add(t0, sfx.pisca_tic(), 0.12)
        t0 += 1 / 2.2
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.35)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.12, sfx.whoosh(0.25), 0.16)
    tr.add(M["carro"] + 0.3, sfx.motor_ronco(2.4, 50, 70), 0.12)
    tr.add(M["errado"] - 0.6, sfx.freada(0.5), 0.15)
    tr.add(M["errado"] - 0.1, sfx.errado(), 0.4)
    tr.add(M["fila"] - 0.1, sfx.buzina_carro(0.8), 0.4)
    tr.add(M["ninguem"] - 0.1, sfx.errado(), 0.3)
    tr.add(M["tampa"] - 0.1, sfx.clique(), 0.6)
    tr.add(M["seta_e"] - 0.1, sfx.certo(), 0.3)
    tr.add(M["seta_d"] - 0.1, sfx.certo(), 0.3)
    tr.add(M["mas"] - 0.1, sfx.errado(), 0.35)
    tr.add(M["forca"] - 0.15, sfx.errado(), 0.35)
    for i, p in enumerate([M["carro"], M["quase2"], M["triangulo"] - 0.2, M["seta3"] - 0.2, M["sempre"] - 0.15, M["reserva"] - 0.3,
                           M["rodar"] - 0.15, M["manda"]]):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.32)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    prev = sys.argv[1:] and sys.argv[1] == "preview"
    ts = ([float(x) for x in os.environ.get("TS", "0.5 2.5 4.2 6.0 7.8 8.8 9.6 10.6 11.2 12.0 13.0 14.6 16.0 17.6 19.6 21.5 24.0 25.0 26.5 28.7 30.5 31.6 33.0 34.4 35.8 37.0 38.2 39.0").split()]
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
