#!/usr/bin/env python3
"""v39 "Cruzamento sem placa e sem semáforo. Você e o tiozão chegaram juntos e bateram. Quem paga?" — ESTILO V2 + tiozão.
Mundo 'cruz4' sem faixas pintadas (semSinal) e com a rua da direita estreita, de paralelepípedo (estreita).
O tiozão vem pela avenida (mão -z, x = 1,8), buzinando; você vem da rua da direita DELE (indo pra -x), devagar. Batem no meio.
Replay: você entrando rasgando -> culpa dividida. Uso: python3 v39_cruzamento_tiozao.py [preview]"""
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
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v39_cruzamento_quem_paga.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v39_narracao.mp3")
PAL = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v39_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
DUR = PAL[-1][2] + 0.25
TMP = os.path.join(AQUI, "_tmp_v39"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "39_cruzamento_tiozao.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")
PRATA = (203, 210, 218)


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


def _cl(x):
    return max(0.0, min(1.0, x))


M = {k: T(*v) if isinstance(v, tuple) else T(v) for k, v in {
    "placa": "placa", "semaforo": "semáforo", "voce": ("Você", 1), "tiozao": "tiozão", "juntos": "juntos", "bateram": "bateram",
    "quem": ("Quem", 1), "ele": ("Ele", 1), "larga": ("larga", 1), "asfaltada": "asfaltada", "buzinando": "buzinando", "certo": "certo",
    "voce2": ("Você", 2), "estreita": "estreita", "direito": "direito", "comenta": "Comenta", "paga_ele": ("Paga", 3),
    "em": ("Em", 1), "direita": "direita", "rua2": ("Rua", 3), "larga2": ("larga", 2), "asfalto": "asfalto", "chegou": "chegou",
    "nada": "nada", "so": "Só", "rodovia": "rodovia", "rotatoria": "rotatória", "nela": "nela", "mas": "Mas", "rasgando": "rasgando",
    "se": ("Se", 1), "correndo": "correndo", "culpa": "culpa", "e_ele": ("ele", 3), "multa": "multa", "cinco": "cinco",
    "entao": "Então", "quem_f": ("quem", 6)}.items()}

# ------------------------------------------------------------------ geometria (mundo cruz4 do cena.html)
ZC, XT = -100.0, 1.8                  # eixo da rua da direita; faixa do tiozão na avenida (mão -z)
ZE = ZC - 1.15                        # sua faixa na rua estreita (indo pra -x, mão à direita = -z)
XE = 2.4                              # seu x (centro) na batida
ZTI = ZC + 2.5                        # z (centro) do tiozão na batida: a frente dele pega a sua lateral esquerda
VT = 11.0
YAW_EU = math.pi / 2                  # indo pra -x


def evento(u, rapido=False):
    """u = tempo relativo à batida. Devolve (você, tiozão)."""
    ve = 13.0 if rapido else 4.5
    if u < 0:
        eu = {"x": XE + ve * (-u), "z": ZE, "yaw": YAW_EU, "freio": (not rapido) and u > -0.6, "cara": "susto" if u > -0.7 else "normal"}
        tio = {"x": XT, "z": ZTI + VT * (-u), "yaw": 0.0, "freio": u > -0.3, "cara": "susto" if u > -0.4 else "ri"}
    else:
        k = ease(_cl(u / 0.55))
        eu = {"x": XE - 0.4 * k, "z": ZE - 1.7 * k, "yaw": YAW_EU + 0.5 * k, "roll": 0.05 * math.sin(min(u, 0.5) * 28) * (1 - _cl(u / 0.5)),
              "freio": True, "cara": "susto" if u < 1.5 else "bravo"}
        k2 = ease(_cl(u / 0.4))
        tio = {"x": XT - 0.2 * k2, "z": ZTI - 1.0 * k2, "yaw": 0.14 * k2, "freio": True, "cara": "susto" if u < 1.5 else "murcho"}
    return eu, tio


TH_G = M["bateram"] + 0.1             # batida no gancho
TH_P = M["paga_ele"] - 0.1 + 0.78     # batida no "paga ele"
TH_R = M["correndo"] + 0.15           # batida do replay (você rasgando)
DUR_ = PAL[-1][2] + 0.25
U0 = -2.6                             # estado do quadro 0 (e do fim do loop)
SLOW = -U0 / TH_G


def cena(t):
    for nome, a in (("loop", M["entao"]), ("multa", M["e_ele"] - 0.1), ("rasgando", M["mas"] - 0.1), ("rodovia", M["so"] - 0.15),
                    ("paga", M["paga_ele"] - 0.1), ("comenta", M["comenta"]), ("voce", M["voce2"] - 0.2), ("tio", M["ele"] - 0.2)):
        if t >= a:
            return nome
    return "gancho"


def estado_cena(t):
    nome = cena(t)
    if nome == "gancho":
        return evento(U0 + SLOW * t if t < TH_G else t - TH_G)
    if nome == "tio":
        return evento(-8.5 + (t - (M["ele"] - 0.2)))
    if nome == "voce":
        return evento(-4.1 + (t - (M["voce2"] - 0.2)))
    if nome == "comenta":
        return evento(-0.94 + 0.1 * (t - M["comenta"]))
    if nome in ("paga", "rodovia", "multa"):
        return evento(t - TH_P)
    if nome == "rasgando":
        return evento(t - TH_R, rapido=True)
    if nome == "loop":
        return evento(U0 - SLOW * (DUR_ - t))
    raise ValueError(nome)


# ------------------------------------------------------------------ câmeras (corte a cada ~1,5 s)
CORTES_CAM = sorted([
    (0, "drone34"), (1.45, "esquina"), (M["voce"] - 0.1, "rosto"), (M["tiozao"] - 0.05, "tio_rosto"), (M["juntos"] - 0.2, "impacto"),
    (TH_G + 0.5, "drone"),
    (M["ele"] - 0.2, "tio_seg"), (M["asfaltada"] - 0.1, "tio_lado"), (M["buzinando"] - 0.1, "tio_rosto"), (M["certo"] + 0.5, "tio_frente"),
    (M["voce2"] - 0.2, "eu_seg"), (M["estreita"] + 0.3, "rosto"), (M["direito"] - 0.25, "drone34b"),
    (M["comenta"], "drone_c"),
    (M["paga_ele"] - 0.1, "impacto"), (M["em"] - 0.1, "drone"), (M["direita"] + 0.3, "tio_rosto"), (M["rua2"] - 0.1, "drone_alto"),
    (M["chegou"] - 0.2, "baixo"), (M["nada"] - 0.1, "rosto"),
    (M["so"] - 0.15, "drone_alto"), (M["rotatoria"] - 0.1, "baixo"), (M["nela"] - 0.6, "drone"),
    (M["mas"] - 0.1, "eu_seg"), (M["rasgando"] - 0.3, "rosto"), (M["se"] - 0.2, "drone"), (TH_R + 0.6, "impacto"),
    (M["e_ele"] - 0.1, "tio_rosto"), (M["multa"] + 0.6, "drone"),
    (M["entao"], "drone34")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["ele"] - 0.2, M["voce2"] - 0.2, M["comenta"], M["paga_ele"] - 0.1, M["so"] - 0.15, M["mas"] - 0.1, M["e_ele"] - 0.1, M["entao"]]


def camera_nome(t):
    return [n for c, n in CORTES_CAM if c <= t][-1]


def _rel(o, lx, ly, lz):
    y = o.get("yaw", 0.0)
    c, s = math.cos(y), math.sin(y)
    return o["x"] + lx * c + lz * s, ly, o["z"] - lx * s + lz * c


def _cam_rel(o, cam, alvo, fov):
    x, y, z = _rel(o, *cam)
    a, b, c = _rel(o, *alvo)
    return {"x": x, "y": y, "z": z, "lx": a, "ly": b, "lz": c, "fov": fov, "pov": True}


def camera(t, eu, tio):
    nome = camera_nome(t)
    if nome == "drone34":                # alto, atrás do tiozão: ele indo pro cruzamento e você vindo da direita dele
        return {"x": -5.0, "y": 21, "z": ZC + 46, "lx": 5.0, "ly": 0, "lz": ZC + 8, "fov": 50}
    if nome == "drone34b":
        return {"x": 13, "y": 19, "z": ZC + 22, "lx": 2.5, "ly": 0, "lz": ZC + 1, "fov": 52}
    if nome == "esquina":                # da esquina: cruzamento sem placa nem semáforo
        return {"x": -6.5, "y": 2.2, "z": ZC - 7.5, "lx": 3.0, "ly": 1.2, "lz": ZC + 4.0, "fov": 56, "pov": True}
    if nome == "rosto":
        return _cam_rel(eu, (0.5, 2.55, -2.1), (-0.55, 1.7, 0.3), 56)
    if nome == "tio_rosto":
        return _cam_rel(tio, (-1.3, 2.05, -3.8), (-0.45, 1.9, -0.23), 26)
    if nome == "impacto":                # baixo, na esquina de baixo-esquerda
        return {"x": -5.5, "y": 1.5, "z": ZC - 8.0, "lx": 2.4, "ly": 0.9, "lz": ZC + 1.0, "fov": 50, "pov": True}
    if nome == "drone":
        return {"x": XT + 1.5, "y": 24, "z": ZC + 9, "lx": XT + 1.5, "ly": 0, "lz": ZC - 1, "fov": 52}
    if nome == "drone_c":
        return {"x": XT + 2.5, "y": 32, "z": ZC + 17, "lx": XT + 2.5, "ly": 0, "lz": ZC + 3.0, "fov": 56}
    if nome == "drone_alto":
        return {"x": 0.0, "y": 34, "z": ZC + 14, "lx": 2.0, "ly": 0, "lz": ZC - 2, "fov": 55}
    if nome == "baixo":
        return {"x": 9.0, "y": 1.6, "z": ZC - 6.5, "lx": XT, "ly": 1.0, "lz": ZC + 0.5, "fov": 50, "pov": True}
    if nome == "tio_seg":
        return {"x": tio["x"] - 2.5, "y": 4.5, "z": tio["z"] + 11, "lx": tio["x"], "ly": 1.0, "lz": tio["z"] - 8, "fov": 50}
    if nome == "tio_lado":
        return {"x": tio["x"] - 6.5, "y": 1.4, "z": tio["z"] - 6.5, "lx": tio["x"], "ly": 1.2, "lz": tio["z"], "fov": 48, "pov": True}
    if nome == "tio_frente":
        return {"x": tio["x"] - 0.5, "y": 1.7, "z": tio["z"] - 15, "lx": tio["x"], "ly": 1.2, "lz": tio["z"], "fov": 42, "pov": True}
    if nome == "eu_seg":                 # atrás de você na rua estreita
        return {"x": eu["x"] + 10.5, "y": 4.5, "z": eu["z"] + 2.5, "lx": eu["x"] - 8, "ly": 1.0, "lz": eu["z"], "fov": 50}
    raise ValueError(nome)


def estado(t):
    eu, tio = estado_cena(t)
    nome = cena(t)
    if nome in ("paga", "rodovia", "multa") and t > TH_P + 1.5:
        tio = dict(tio, cara="murcho")
    if nome in ("tio",) and t >= M["buzinando"] - 0.1:
        tio = dict(tio, cara="ri")
    car = {"x": eu["x"], "z": eu["z"], "yaw": eu.get("yaw", 0.0), "roll": eu.get("roll", 0.0), "conv": True,
           "cara": eu.get("cara", "normal"), "freio": eu.get("freio", False), "pisca": None, "on": False}
    st = {"mundo": "cruz4", "semSinal": True, "estreita": True, "look": "v2", "contorno": True, "truck": None, "rig": None, "onc": None,
          "arrow": None, "zona": None, "xis": None, "pick": None, "tri": None, "placa": None, "fimFaixa": None, "moto": None,
          "fum": None, "tubo": None, "car": car, "peds": [], "freada": None, "cars": [], "cam": camera(t, eu, tio), "pedras": [],
          "tio": dict(tio, on=False), "semaforos": None}
    st["proj"] = [[eu["x"], 2.15, eu["z"]],                             # 0 sua cabeça
                  [tio["x"], 2.3, tio["z"]],                           # 1 tiozão
                  [eu["x"], 1.4, eu["z"]],                             # 2 você
                  [XT + 0.5, 0.3, ZE]]                                 # 3 meio do cruzamento
    return st


# ------------------------------------------------------------------ sobreposições
def _c(txt, fundo, cor=BRANCO, tam=56, **kw):
    return cartao([txt], fundo=fundo, cor_txt=cor, tam=tam, **kw)


CARDS = {
    "direita": _c("PREFERÊNCIA: QUEM VEM PELA DIREITA", VERDE, tam=42),
    "larga": _c("RUA MAIS LARGA? NÃO CONTA", VERMELHO, tam=46),
    "asfalto": _c("ASFALTO? NÃO CONTA", VERMELHO, tam=50),
    "chegou": _c("CHEGOU PRIMEIRO? NÃO CONTA", VERMELHO, tam=44),
    "rodovia": _c("RODOVIA OU ROTATÓRIA", BRANCO, PRETO, 54),
    "nela": _c("PASSA QUEM JÁ TÁ NELA", VERDE, tam=54),
    "rasgando": _c("PREFERÊNCIA NÃO É PASSAR RASGANDO", VERMELHO, tam=40),
    "pontos": _c("PRA ELE: +5 PONTOS NA CARTEIRA", BRANCO, PRETO, 44),
}
CORES = {"cruzamento": AMARELO_VIVO, "placa": VERMELHO, "semáforo": VERMELHO, "tiozão": PRATA, "caminhonete": PRATA, "juntos": AMARELO_VIVO,
         "bateram": VERMELHO, "paga": AMARELO_VIVO, "larga": PRATA, "asfaltada": PRATA, "buzinando": VERMELHO, "preferência": AMARELO_VIVO,
         "dele": PRATA, "estreita": VERDE, "direito": VERDE, "ele": VERDE, "sinalização": AMARELO_VIVO, "direita": VERDE,
         "asfalto": VERMELHO, "primeiro": VERMELHO, "conta": VERMELHO, "rodovia": AMARELO_VIVO, "rotatória": AMARELO_VIVO,
         "nela": VERDE, "rasgando": VERMELHO, "correndo": VERMELHO, "dividida": AMARELO_VIVO, "multa": VERMELHO, "grave": VERMELHO,
         "cinco": VERMELHO, "pontos": VERMELHO, "carteira": VERMELHO}

ETIQ = [
    (M["placa"] - 0.3, M["semaforo"] - 0.1, "SEM PLACA"),
    (M["semaforo"] - 0.1, M["ele"] - 0.2, "SEM PLACA E SEM SEMÁFORO"),
    (M["larga"] - 0.3, M["buzinando"] - 0.1, "ELE: RUA LARGA E ASFALTADA"),
    (M["voce2"] - 0.2, M["direito"] - 0.25, "VOCÊ: RUA ESTREITA"),
    (M["direito"] - 0.25, M["comenta"], "VOCÊ VEM DA DIREITA DELE"),
    (M["nada"] - 0.1, M["so"] - 0.15, "NADA DISSO CONTA"),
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


BATIDAS = [TH_G, TH_P, TH_R]
BUZINAS = [M["juntos"] - 0.6, M["buzinando"], M["buzinando"] + 0.45]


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
        if cn == "drone34":
            if ok(1):
                g2.aponta(img, "O TIOZÃO", proj[1][:2], (W * 0.3, min(proj[1][1] + 260, 1250)), t + 0.6, cor=AMARELO_VIVO, tam=64)
            if ok(2):
                g2.aponta(img, "VOCÊ", proj[2][:2], (W * 0.78, proj[2][1] - 260), t + 0.3, cor=VERDE, tam=64)
        if t >= TH_G:
            g2.onomatopeia(img, "CRÁS!", W * 0.62, 1090, t - TH_G, tam=150, rot=-8)
    elif nome == "tio":
        if cn == "tio_rosto" and ok(1):
            if t < M["certo"] - 0.1:
                g2.onomatopeia(img, "BI-BI!", W * 0.3, 760, t - M["buzinando"], tam=110, rot=-10)
            else:
                g2.balao(img, "a preferência é minha!", (W * 0.72, proj[1][1]), t - M["certo"], tam=50, lado=-1, dy=-330)
    elif nome == "voce":
        if cn == "drone34b" and ok(1, 2):
            rotulo(img, "VOCÊ", proj[2][0], proj[2][1] - 110, VERDE, t - M["direito"], tam=64)
            rotulo(img, "TIOZÃO", proj[1][0], proj[1][1] - 110, AMARELO_VIVO, t - M["direito"] - 0.2, tam=60)
    elif nome == "comenta":
        if ok(2):
            rotulo(img, "VOCÊ", proj[2][0], proj[2][1] - 120, VERDE, t - M["comenta"] - 0.3, tam=70)
        if ok(1):
            rotulo(img, "TIOZÃO", proj[1][0], proj[1][1] - 120, AMARELO_VIVO, t - M["comenta"] - 0.2, tam=64)
    elif nome == "paga":
        if t >= TH_P and cn == "impacto":
            g2.onomatopeia(img, "CRÁS!", W * 0.62, 1090, t - TH_P, tam=150, rot=8)
        if TH_P + 0.1 <= t < M["rua2"] - 0.1:
            g2.carimbo(img, ["PAGA", "ELE"], W / 2, 640, t - TH_P - 0.1, tam=130)
        if M["direita"] - 0.6 <= t < M["rua2"] - 0.1:
            card("direita", M["direita"] - 0.6)
        if t >= M["rua2"] - 0.1:
            card("larga", M["rua2"] - 0.1)
        if t >= M["asfalto"] - 0.1:
            card("asfalto", M["asfalto"] - 0.1, 235)
        if t >= M["chegou"] - 0.2:
            card("chegou", M["chegou"] - 0.2, 350)
    elif nome == "rodovia":
        card("rodovia", M["so"])
        if t >= M["nela"] - 1.7:
            card("nela", M["nela"] - 1.7, 235)
    elif nome == "rasgando":
        card("rasgando", M["mas"] + 0.5)
        if t >= TH_R:
            g2.onomatopeia(img, "CRÁS!", W * 0.62, 1090, t - TH_R, tam=140, rot=-8)
        if t >= M["culpa"]:
            g2.carimbo(img, ["CULPA", "DIVIDIDA"], W / 2, 700, t - M["culpa"], tam=112, cor=(230, 150, 0))
    elif nome == "multa":
        g2.carimbo(img, ["MULTA", "GRAVE"], W / 2, 680, t - M["multa"], tam=120)
        if t >= M["cinco"] - 0.1:
            card("pontos", M["cinco"] - 0.1)
    for t0, t1, txt in ETIQ:
        if t0 <= t < t1:
            g2.etiqueta(img, txt, W / 2, 470 if nome in ("gancho", "comenta") else 130, t - t0, tam=54)
    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…"), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
    return img


# ------------------------------------------------------------------ som
def trilha_sfx(caminho):
    import sfx
    tr = sfx.Trilha(DUR)
    for th in BATIDAS:
        tr.add(th - 0.55, sfx.freada(0.6), 0.28)
        tr.add(th, sfx.batida(), 0.5)
    for b in BUZINAS:
        tr.add(b, sfx.buzina_carro(0.5), 0.22)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.32)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.1, sfx.whoosh(0.22), 0.12)
    tr.add(TH_P + 0.1, sfx.certo(), 0.25)
    tr.add(M["culpa"], sfx.errado(), 0.25)
    tr.add(M["multa"], sfx.errado(), 0.22)
    for i, p in enumerate([M["comenta"], M["rua2"], M["asfalto"], M["chegou"], M["so"], M["mas"] + 0.5]):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.3)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    prev = sys.argv[1:] and sys.argv[1] == "preview"
    ts = ([float(x) for x in os.environ.get("TS", "0 1.0 2.0 2.9 3.6 4.6 5.5 6.0 7.5 8.8 9.7 10.6 12.3 13.4 14.4 15.4 16.9 17.5 18.6 20.2 21.8 23.0 23.9 25.0 26.5 28.0 29.5 31.0 32.6 34.0 34.6 35.5 37.2 38.5 40.2 41.0 42.0").split()]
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
