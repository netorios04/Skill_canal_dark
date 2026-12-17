#!/usr/bin/env python3
"""v26 "Tem uma poça embaixo do seu carro. A cor dela diz se é normal ou se é problema." — ESTILO V2.
Conversível estacionado no bairro, poça que muda de cor (s.poca.cor), gotas pingando, ficha 2D de cada cor
(gota + nome + veredito NORMAL / ATENÇÃO / GRAVE) e o papelão branco de noite (s.papelao).
O vídeo corta em "...lembra:" e o começo fecha o loop.
Uso: python3 v26_carro_pingando.py [preview]   (TS="1 2 3" escolhe os tempos da prévia)"""
import os, sys, json, math, subprocess, re, random
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor")); sys.path.insert(0, AQUI)
import motor
from motor import (ease, lerp, cartao, colar_animado, palavra_grande, titulo, palavra_em, alinhar_roteiro, rotulo, font, F_BLACK,
                   PRETO, BRANCO, VERDE, VERMELHO, AMARELO_VIVO, W, H, FPS)
import grafico2 as g2
from PIL import Image, ImageDraw

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v26_carro_pingando.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v26_narracao.mp3")
PAL_TODO = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v26_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
_ifim = [i for i, p in enumerate(PAL_TODO) if _n(p[0]) == "lembra"][-1]
PAL = PAL_TODO[:_ifim + 1]
DUR = PAL[-1][2] + 0.15
TMP = os.path.join(AQUI, "_tmp_v26"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "26_carro_pingando.mp4")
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
    "poca": "poça", "cor": "cor", "normal": ("normal", 1), "problema": "problema", "voce": ("Você", 1), "mancha": "mancha",
    "bate": "Bate", "medo": "medo", "vazando": "vazando", "comenta": "Comenta", "transp": "Transparente", "frente": "frente",
    "normal2": ("Normal", 2), "agua": ("água", 1), "verde": "Verde", "rosa": "rosa", "laranja": "laranja", "doce": "doce",
    "radiador": "radiador", "nivel": "nível", "esquenta": "esquenta", "marrom": "Marrom", "preto": "preto", "oleo": "óleo",
    "vermelho": "Vermelho", "cambio": "câmbio", "direcao": "direção", "azul": "Azul", "limpador": "limpador", "agora": "Agora",
    "amarelado": "amarelado", "roda": "roda", "fluido": "fluido", "esse": "Esse", "grave": "grave", "nao": ("Não", 1),
    "chama": "Chama", "dica": "Dica", "papelao": "papelão", "noite": "noite", "manha": "manhã", "resposta": "resposta",
    "porque": "Porque"}.items()}

# ------------------------------------------------------------------ cena
CX, CZ = 2.4, 0.0                    # seu carro estacionado (frente pra -z)
GANCHO_CORES = ["#3fbf4a", "#7a4a1e", "#d8333a", "#3a8ee8", "#e3c23a", "#ff79b0"]


def cena(t):
    for nome, a in (("loop", M["porque"]), ("dica", M["dica"]), ("amarelo", M["agora"]), ("azul", M["azul"]),
                    ("vermelho", M["vermelho"]), ("marrom", M["marrom"]), ("verde", M["verde"]), ("transp", M["transp"]),
                    ("comenta", M["comenta"]), ("volta", M["voce"])):
        if t >= a:
            return nome
    return "gancho"


# cada cor: (cor 3D, lateral, frente(-z), rx, rz, nome, veredito)
CORES3D = {
    "transp": ("#cfe9f7", 0.55, -1.25, 0.55, 0.7, ["TRANSPARENTE"], "NORMAL"),
    "verde": ("#3fbf4a", 0.0, -1.95, 0.75, 0.6, ["VERDE, ROSA", "OU LARANJA"], "ATENÇÃO"),
    "marrom": ("#4a2c12", 0.0, -1.05, 0.8, 0.75, ["MARROM", "OU PRETO"], "ATENÇÃO"),
    "vermelho": ("#d8333a", 0.0, -0.15, 0.7, 0.75, ["VERMELHO"], "ATENÇÃO"),
    "azul": ("#3a8ee8", -0.45, -1.7, 0.6, 0.55, ["AZUL"], "NORMAL"),
    "amarelo": ("#e3c23a", -0.8, -1.25, 0.55, 0.6, ["AMARELADO", "E OLEOSO"], "GRAVE"),
}
VERDE_SEQ = [(M["verde"], "#3fbf4a"), (M["rosa"], "#ff79b0"), (M["laranja"], "#ff8a1e")]


def cor_poca(t):
    nome = cena(t)
    if nome in ("gancho", "loop"):
        i = int(t / 0.62) % len(GANCHO_CORES)
        return GANCHO_CORES[i], -0.3, -1.2, 1.15, 0.9
    if nome in ("volta", "comenta"):
        return "#3b3530", -0.3, -1.2, 1.15, 0.9
    if nome in CORES3D:
        c, lat, fr, rx, rz = CORES3D[nome][:5]
        if nome == "verde":
            c = [cc for tt, cc in VERDE_SEQ if t >= tt - 0.05][-1] if t >= M["verde"] - 0.05 else c
        return c, lat, fr, rx * 1.3, rz * 1.15
    return None


def inicio(nome):
    return {"transp": M["transp"], "verde": M["verde"], "marrom": M["marrom"], "vermelho": M["vermelho"],
            "azul": M["azul"], "amarelo": M["agora"]}[nome]


def poca(t):
    nome = cena(t)
    cp = cor_poca(t)
    if not cp:
        return None
    c, lat, fr, rx, rz = cp
    k = 1.0
    if nome in CORES3D:
        k = 0.35 + 0.65 * ease(_cl((t - inicio(nome) + 0.1) / 0.7))
    op = 0.55 if nome == "transp" else 0.92
    brilho = 0.25 if nome != "marrom" else 0.05
    return {"x": CX + lat, "z": CZ + fr, "rx": rx * k, "rz": rz * k, "cor": c, "op": op, "brilho": brilho, "y": 0.04}


def gotas(t):
    p = poca(t)
    if not p:
        return []
    out = []
    for j in range(2):
        ph = (t * 1.6 + j * 0.5) % 1
        out.append({"x": p["x"] + 0.12 * (j - 0.5), "y": 0.36 - 0.32 * ph * ph, "z": p["z"] + 0.1 * j, "esc": 0.9})
    return out


def pedestre(t):
    nome = cena(t)
    if nome == "volta":
        u = _cl((t - M["voce"]) / 1.8)
        x, z = lerp(7.5, 4.2, ease(u)), lerp(-6.5, -3.0, ease(u))
        susto = _cl((t - M["bate"] - 0.1) / 0.3)
        return {"x": x, "z": z, "yaw": 2.3, "anda": 1.0 if u < 1 else 0.0, "fase": t * 9, "susto": susto, "olha": 0}
    if nome == "comenta":
        return {"x": 4.2, "z": -3.0, "yaw": 2.3, "anda": 0, "fase": 0, "susto": 0.6}
    if nome == "dica" and t < M["noite"]:
        return {"x": CX - 2.7, "z": CZ + 1.0, "yaw": -math.pi / 2 - 0.5, "anda": 0, "fase": 0, "susto": 0, "mao": 1.0}
    return None


def papelao(t):
    nome = cena(t)
    if nome != "dica" or t < M["papelao"] - 0.1:
        return None
    u = ease(_cl((t - M["papelao"] + 0.1) / 0.8))
    p = {"x": CX + lerp(-2.4, 0.0, u), "z": CZ - 1.15, "yaw": 0.0}
    if t >= M["manha"]:
        p["x"] = CX - 2.0 * ease(_cl((t - M["manha"]) / 0.6))
        p["mancha"] = "#4a2c12"; p["k"] = 0.2 + 0.8 * ease(_cl((t - M["manha"]) / 0.9))
    return p


def estacionados():
    return [{"x": CX, "z": -13.5, "yaw": 0}, {"x": CX, "z": 9.5, "yaw": 0}, {"x": -CX, "z": 6, "yaw": math.pi},
            {"x": -CX, "z": -18, "yaw": math.pi}, {"x": CX, "z": -26, "yaw": 0}]


def noite(t):
    return cena(t) == "dica" and t < M["manha"]


# ------------------------------------------------------------------ câmeras
CORTES_CAM = sorted([
    (0, "baixo"), (M["voce"], "volta"), (M["bate"], "olhar"), (M["comenta"], "cima"), (M["transp"], "baixo"),
    (M["verde"], "baixo"), (M["esquenta"], "capo"), (M["marrom"], "baixo"), (M["vermelho"], "baixo"), (M["azul"], "baixo"),
    (M["agora"], "baixo"), (M["roda"], "roda"), (M["grave"], "baixo"), (M["dica"], "noite"), (M["manha"], "papel"),
    (M["porque"], "baixo")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["voce"], M["comenta"], M["transp"], M["verde"], M["marrom"], M["vermelho"], M["azul"], M["agora"], M["dica"],
         M["porque"]]


def camera_nome(t):
    return [n for c, n in CORTES_CAM if c <= t][-1]


def camera(t):
    c0 = [c for c, _ in CORTES_CAM if c <= t][-1]
    nome = camera_nome(t); u = t - c0
    p = poca(t) or {"x": CX, "z": CZ - 1.2}
    px, pz = p["x"], p["z"]
    if nome == "baixo":                       # rente ao chão, do lado da rua, olhando a poça embaixo do carro
        d = 0.12 * min(u, 3)
        return {"x": CX - 3.3 + d, "y": 1.35, "z": pz - 2.3, "lx": px - 0.3, "ly": 0.1, "lz": pz, "fov": 50}
    if nome == "volta":
        return {"x": -2.5, "y": 3.2, "z": -11.0 + 0.3 * u, "lx": CX + 0.6, "ly": 0.6, "lz": CZ - 1.8, "fov": 56}
    if nome == "olhar":                        # por cima do ombro: você olhando a mancha
        return {"x": 6.4, "y": 3.5, "z": -6.8, "lx": CX, "ly": 0.0, "lz": CZ - 1.2, "fov": 48}
    if nome == "cima":
        return {"x": CX - 3.0, "y": 6.5, "z": CZ - 6.0, "lx": CX, "ly": 0.0, "lz": CZ - 0.8, "fov": 50}
    if nome == "capo":                         # frente do carro (radiador)
        return {"x": CX - 1.8, "y": 1.6, "z": CZ - 5.6, "lx": CX, "ly": 0.6, "lz": CZ - 1.8, "fov": 46}
    if nome == "roda":
        return {"x": CX - 3.0, "y": 0.9, "z": CZ - 3.2, "lx": CX - 0.8, "ly": 0.3, "lz": CZ - 1.25, "fov": 42}
    if nome == "noite":
        return {"x": CX - 6.0, "y": 2.8, "z": CZ - 4.2, "lx": CX - 1.5, "ly": 0.4, "lz": CZ - 1.2, "fov": 50}
    if nome == "papel":
        return {"x": CX - 4.2, "y": 2.4, "z": CZ - 3.6, "lx": CX - 2.0, "ly": 0.0, "lz": CZ - 1.15, "fov": 46}
    raise ValueError(nome)


def estado(t):
    ped = pedestre(t)
    st = {"mundo": "bairro", "look": "v2", "contorno": True, "noite": noite(t), "truck": None, "rig": None, "onc": None,
          "arrow": None, "zona": None, "xis": None, "pick": None, "tri": None, "placa": None, "fimFaixa": None, "moto": None,
          "fum": None, "tubo": None, "car": {"x": CX, "z": CZ, "yaw": 0.0, "conv": True, "semMot": True},
          "peds": [ped] if ped else [], "freada": None, "cars": estacionados(), "cam": camera(t), "pedras": [],
          "poca": poca(t), "gotas": gotas(t), "papelao": papelao(t)}
    p = poca(t) or {"x": CX, "z": CZ - 1.2}
    st["proj"] = [[p["x"], 0.05, p["z"]],            # 0 poça
                  [CX, 0.8, CZ - 2.0],               # 1 frente / radiador
                  [CX - 0.85, 0.35, CZ - 1.3],       # 2 roda dianteira esquerda
                  [ped["x"], 1.85, ped["z"]] if ped else [0, 0, 0],   # 3 cabeça de você
                  [(papelao(t) or {"x": CX})["x"] + 0.15, 0.05, CZ - 1.25],   # 4 mancha no papelão
                  [CX, 1.0, CZ]]                     # 5 carro
    return st


# ------------------------------------------------------------------ 2D
VEREDITO = {"NORMAL": (VERDE, BRANCO), "ATENÇÃO": (AMARELO, PRETO), "GRAVE": (VERMELHO, BRANCO)}


def _hex(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def ficha(cor, linhas, veredito):
    """ficha RGBA: gota grande da cor + nome + selo do veredito"""
    w, h = 900, 300
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 14, w - 4, h - 4], radius=34, fill=(0, 0, 0, 110))
    d.rounded_rectangle([4, 4, w - 10, h - 12], radius=34, fill=BRANCO, outline=PRETO, width=7)
    gx, gy, r = 140, 170, 78                                   # gota
    rgb = _hex(cor)
    d.polygon([(gx, gy - r * 2.05), (gx - r * 0.93, gy - r * 0.38), (gx + r * 0.93, gy - r * 0.38)], fill=rgb, outline=PRETO)
    d.ellipse([gx - r, gy - r, gx + r, gy + r], fill=rgb, outline=PRETO, width=7)
    d.line([(gx - r * 0.95, gy - r * 0.35), (gx, gy - r * 2.05), (gx + r * 0.95, gy - r * 0.35)], fill=PRETO, width=7)
    d.ellipse([gx - r * 0.75 + 8, gy - r * 0.75 + 8, gx - r * 0.75 + 38, gy - r * 0.75 + 52], fill=(255, 255, 255))
    f = font(F_BLACK, 60 if len(linhas) == 1 else 52)
    y = 40 if len(linhas) > 1 else 62
    for l in linhas:
        d.text((265, y), l, font=f, fill=PRETO); y += 64
    fundo, txt = VEREDITO[veredito]
    fv = font(F_BLACK, 50)
    tw = d.textlength(veredito, font=fv)
    d.rounded_rectangle([265, h - 112, 265 + tw + 50, h - 40], radius=22, fill=fundo, outline=PRETO, width=5)
    d.text((290, h - 106), veredito, font=fv, fill=txt)
    return im


FICHAS = {k: ficha(v[0], v[5], v[6]) for k, v in CORES3D.items()}
FICHAS["verde_rosa"] = ficha("#ff79b0", CORES3D["verde"][5], "ATENÇÃO")
FICHAS["verde_lar"] = ficha("#ff8a1e", CORES3D["verde"][5], "ATENÇÃO")


def _c(txt, fundo, cor=BRANCO, tam=56):
    return cartao([txt], fundo=fundo, cor_txt=cor, tam=tam)


CARDS = {
    "normal": _c("NORMAL", VERDE, tam=62), "problema": _c("PROBLEMA", VERMELHO, tam=62),
    "ar": _c("ÁGUA DO AR-CONDICIONADO", BRANCO, PRETO, 46), "radiador": _c("LÍQUIDO DO RADIADOR", BRANCO, PRETO, 50),
    "esquenta": _c("NÍVEL CAI = MOTOR ESQUENTA", VERMELHO, BRANCO, 44), "oleo": _c("ÓLEO DO MOTOR", BRANCO, PRETO, 56),
    "cambio": _c("CÂMBIO AUTOMÁTICO", BRANCO, PRETO, 52), "direcao": _c("OU DIREÇÃO HIDRÁULICA", BRANCO, PRETO, 48),
    "limpador": _c("ÁGUA DO LIMPADOR", BRANCO, PRETO, 54), "freio": _c("FLUIDO DE FREIO", BRANCO, PRETO, 56),
    "naodirige": _c("NÃO DIRIGE", VERMELHO, BRANCO, 60), "guincho": _c("CHAMA O GUINCHO", BRANCO, PRETO, 56),
    "dica": _c("DICA", AMARELO_VIVO, PRETO, 64), "papel": _c("PAPELÃO BRANCO DE NOITE", BRANCO, PRETO, 48),
}
CORES = {"normal": VERDE, "problema": VERMELHO, "transparente": (186, 230, 253), "verde": VERDE_CLARO, "rosa": (255, 121, 176),
         "laranja": (255, 138, 30), "marrom": (180, 120, 70), "preto": BRANCO, "vermelho": VERMELHO, "azul": (96, 165, 250),
         "amarelado": AMARELO, "grave": VERMELHO, "esquenta": VERMELHO, "guincho": VERMELHO, "freio": VERMELHO,
         "vazando": VERMELHO, "papelão": BRANCO, "medo": VERMELHO}


def punch(img, t):
    c = max([c for c in CORTES if c <= t], default=-9)
    k = (t - c) / 0.3
    if k < 1:
        z = 1 + 0.07 * (1 - ease(k))
        w, h = img.size
        cw, ch = int(w / z), int(h / z)
        x0, y0 = (w - cw) // 2, (h - ch) // 2
        img = img.crop((x0, y0, x0 + cw, y0 + ch)).resize((w, h), Image.BILINEAR)
    dg = t - M["grave"]
    if 0 <= dg < 0.3:                                        # tremida curta no GRAVE
        a = 18 * (1 - dg / 0.3)
        dx, dy = int(a * math.sin(dg * 90)), int(a * math.cos(dg * 70))
        img = img.transform(img.size, Image.AFFINE, (1, 0, dx, 0, 1, dy), resample=Image.BILINEAR)
    return img


def sobrepor(img, t, proj):
    img = punch(img, t)
    nome = cena(t)
    P = lambda i: tuple(proj[i][:2])

    def tit(linhas, t0, tam=110, fixo=False):
        titulo(img, linhas, 130, 9 if fixo else t - t0, tam=tam)

    def card(k, t0, y=120):
        colar_animado(img, CARDS[k], W / 2, y, t - t0)

    def ok(*i):
        return all(proj[j][2] for j in i)

    def fic(k, t0):
        colar_animado(img, FICHAS[k], W / 2, 330, t - t0)

    if nome == "gancho":
        tit([[("POÇA EMBAIXO", BRANCO)], [("DO SEU CARRO", VERMELHO)]], 0, fixo=True)
        if ok(0):
            if t < M["cor"] - 0.2:
                g2.onomatopeia(img, "PLIC!", P(0)[0] + 180, P(0)[1] - 330, t - 0.3, tam=130, rot=-8, dur=1.2)
            if t >= M["cor"] - 0.1:
                g2.aponta(img, "A COR DIZ TUDO", P(0), (W * 0.5, P(0)[1] - 420), t - M["cor"] + 0.1, tam=76)
        if t >= M["normal"] - 0.1:
            colar_animado(img, CARDS["normal"], W * 0.3, 1180, t - M["normal"] + 0.1)
        if t >= M["problema"] - 0.1:
            colar_animado(img, CARDS["problema"], W * 0.7, 1180, t - M["problema"] + 0.1)
    elif nome == "volta":
        if ok(0) and t >= M["mancha"] - 0.1:
            g2.aponta(img, "MANCHA NO CHÃO", P(0), (W * 0.4, P(0)[1] + (330 if camera_nome(t) == "olhar" else -420)), t - M["mancha"] + 0.1, tam=76)
        if ok(3) and t >= M["vazando"] - 0.2:
            g2.balao(img, "TÁ VAZANDO?!", P(3), t - M["vazando"] + 0.2, tam=60, lado=1, dy=-240)
    elif nome == "comenta":
        tit([[("JÁ ACONTECEU", BRANCO)], [("COM VOCÊ?", VERMELHO)]], M["comenta"])
    elif nome == "transp":
        fic("transp", M["transp"])
        if ok(0) and t >= M["frente"] - 0.1:
            g2.aponta(img, "NA FRENTE", P(0), (W * 0.62, P(0)[1] + 260), t - M["frente"] + 0.1, tam=74)
        if t >= M["agua"] - 0.15:
            card("ar", M["agua"] - 0.15, 660)
    elif nome == "verde":
        k = "verde_lar" if t >= M["laranja"] - 0.05 else ("verde_rosa" if t >= M["rosa"] - 0.05 else "verde")
        fic(k, M["verde"])
        if t >= M["radiador"] - 0.15:
            card("radiador", M["radiador"] - 0.15, 660)
        if t >= M["esquenta"] - 0.1:
            card("esquenta", M["esquenta"] - 0.1, 790)
    elif nome == "marrom":
        fic("marrom", M["marrom"])
        if t >= M["oleo"] - 0.15:
            card("oleo", M["oleo"] - 0.15, 660)
    elif nome == "vermelho":
        fic("vermelho", M["vermelho"])
        if t >= M["cambio"] - 0.15:
            card("cambio", M["cambio"] - 0.15, 660)
        if t >= M["direcao"] - 0.15:
            card("direcao", M["direcao"] - 0.15, 780)
    elif nome == "azul":
        fic("azul", M["azul"])
        if t >= M["limpador"] - 0.25:
            card("limpador", M["limpador"] - 0.25, 660)
    elif nome == "amarelo":
        if t < M["roda"] - 0.1:
            fic("amarelo", M["amarelado"] - 0.1)
        if ok(2) and M["roda"] - 0.1 <= t < M["grave"]:
            g2.aponta(img, "PERTO DA RODA", P(2), (W * 0.6, 420), t - M["roda"] + 0.1, tam=74)
        if M["fluido"] - 0.15 <= t < M["grave"] - 0.1:
            card("freio", M["fluido"] - 0.15, 660)
        if t >= M["grave"] - 0.1:
            g2.carimbo(img, ["GRAVE!"], W / 2, 470, t - M["grave"] + 0.1, tam=150)
        if t >= M["nao"] - 0.1:
            card("naodirige", M["nao"] - 0.1, 700)
        if t >= M["chama"] - 0.1:
            card("guincho", M["chama"] - 0.1, 830)
    elif nome == "dica":
        if t < M["manha"]:
            card("dica", M["dica"] - 0.1)
            if t >= M["papelao"] - 0.1:
                card("papel", M["papelao"] - 0.1, 260)
        elif ok(4):
            g2.aponta(img, "A RESPOSTA TÁ AQUI", P(4), (W * 0.5, 420), t - M["resposta"] + 0.25, tam=76)
    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…"), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
    return img


# ------------------------------------------------------------------ som
def trilha_sfx(caminho):
    import sfx
    import numpy as np
    tr = sfx.Trilha(DUR)
    d = DUR + 0.5
    amb = sfx._lp(sfx._ruido(d), 300); amb = amb / np.abs(amb).max()
    tr.add(0, amb, 0.04)

    def plic():
        tt = np.arange(int(sfx.SR * 0.12)) / sfx.SR
        return np.sin(2 * np.pi * (1500 - 5000 * tt) * tt) * np.exp(-tt * 35)
    for i in range(int(DUR * 1.6)):                             # gota pingando (toda vez que uma gota chega na poça)
        t0 = (i + 1) / 1.6 - 0.02
        if poca(t0) and t0 < DUR - 0.2:
            tr.add(t0, plic(), 0.22 if cena(t0) in ("gancho", "loop") else 0.12)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.35)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.12, sfx.whoosh(0.25), 0.16)
    tr.add(M["normal"] - 0.1, sfx.certo(), 0.35)
    tr.add(M["problema"] - 0.1, sfx.errado(), 0.35)
    tr.add(M["normal2"] - 0.1, sfx.certo(), 0.35)
    tr.add(M["limpador"] - 0.25, sfx.certo(), 0.3)
    tr.add(M["esquenta"] - 0.1, sfx.errado(), 0.3)
    tr.add(M["grave"] - 0.1, sfx.errado(), 0.45)
    tr.add(M["grave"] - 0.1, sfx.batida(0.5), 0.3)
    for i, p in enumerate([M["transp"], M["verde"], M["rosa"], M["laranja"], M["marrom"], M["vermelho"], M["azul"],
                           M["amarelado"] - 0.1, M["agua"] - 0.15, M["radiador"] - 0.15, M["oleo"] - 0.15, M["cambio"] - 0.15,
                           M["direcao"] - 0.15, M["fluido"] - 0.15, M["nao"] - 0.1, M["chama"] - 0.1, M["dica"] - 0.1,
                           M["papelao"] - 0.1]):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.32)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    prev = sys.argv[1:] and sys.argv[1] == "preview"
    ts = ([float(x) for x in os.environ.get("TS", "0.5 2.8 4.6 6.0 7.6 9.5 11.5 14.0 16.0 18.4 19.4 20.6 22.8 24.8 26.5 28.0 29.0 31.5 33.8 36.0 37.2 38.4 39.6 40.4 41.6 43.5 45.6 48.0").split()]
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
