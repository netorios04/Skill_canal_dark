#!/usr/bin/env python3
"""v38 "O tiozão da caminhonete te fechou, você desviou e bateu no poste. Quem paga?" — ESTILO V2 + VILÃO OFICIAL (tiozão).
Mundo 'onibus' em modo comum (sem pintura de faixa de ônibus): 3 faixas (x = -3.6, 0, 3.6), mão -z, rua à direita em z = ZRUA.
Você na faixa da direita; o tiozão na do meio, um pouco à frente, corta na sua frente sem seta pra entrar na rua da direita;
você joga pra direita e acerta o poste da calçada. Ele vai embora sem encostar.
Uso: python3 v38_fechou_tiozao.py [preview]   (TS="..." escolhe os tempos da prévia)"""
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
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v38_fechou_sem_encostar.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v38_narracao.mp3")
PAL = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v38_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
DUR = PAL[-1][2] + 0.25
TMP = os.path.join(AQUI, "_tmp_v38"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "38_fechou_tiozao.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")
PRATA = (203, 210, 218)


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


def _cl(x):
    return max(0.0, min(1.0, x))


M = {k: T(*v) if isinstance(v, tuple) else T(v) for k, v in {
    "fechou": "fechou", "desviou": "desviou", "bateu": "bateu", "ele1": ("Ele", 1), "quem": ("Quem", 1),
    "voce_vem": ("Você", 3), "corta": "corta", "sem": ("sem", 1), "seta": "seta", "saida": "saída", "joga": "joga",
    "acerta": "acerta", "embora": "embora", "comenta": "Comenta", "paga_ele": ("Paga", 3), "causa": "causa",
    "mesmo": "mesmo", "codigo": "Código", "problema": "problema", "prova": "prova", "entao": ("Então", 1),
    "placa": "placa", "salva": "salva", "contato": "contato", "boletim": "boletim", "e_se": ("se", 1),
    "rapido": "rápido", "colado": "colado", "culpa": "culpa", "entao2": ("Então", 2), "quem_f": ("quem", 5)}.items()}

# ------------------------------------------------------------------ geometria
ZRUA = -60.0
LD, LM = 3.6, 0.0                     # sua faixa (direita) e a do meio
PX, PZ = 6.25, -47.0                  # poste da calçada direita
V = 11.0
ZHIT = PZ + 2.3                       # seu z (centro) na batida
XHIT = PX - 0.75
P0, P1, P2, P3 = (LM, ZHIT + 1.4 * V - 3.0), (LM, -44.0), (3.0, ZRUA + 2.0), (14.0, ZRUA + 2.0)


def _bez(w):
    a, b, c, d = (1 - w) ** 3, 3 * (1 - w) ** 2 * w, 3 * (1 - w) * w ** 2, w ** 3
    x = a * P0[0] + b * P1[0] + c * P2[0] + d * P3[0]
    z = a * P0[1] + b * P1[1] + c * P2[1] + d * P3[1]
    da, db, dc = 3 * (1 - w) ** 2, 6 * (1 - w) * w, 3 * w ** 2
    dx = da * (P1[0] - P0[0]) + db * (P2[0] - P1[0]) + dc * (P3[0] - P2[0])
    dz = da * (P1[1] - P0[1]) + db * (P2[1] - P1[1]) + dc * (P3[1] - P2[1])
    return x, z, math.atan2(-dx, -dz)


def evento(u, rapido=False):
    """u = tempo relativo à batida. Devolve (você, tiozão, poste, fumaça)."""
    # você
    if u < 0:
        z = ZHIT - V * u
        k = _cl((u + 0.9) / 0.9)
        x = LD + (XHIT - LD) * ease(k)
        eu = {"x": x, "z": z, "yaw": -0.32 * math.sin(math.pi * min(k, 0.75) / 1.5) if k > 0 else 0.0,
              "freio": u > -0.55, "cara": "susto" if u > -1.0 else "normal"}
        poste = {"x": PX, "z": PZ}
        fum = None
    else:
        d = min(u, 0.25) * V * 0.5
        eu = {"x": XHIT + 0.1 * _cl(u / 0.25), "z": ZHIT - d, "yaw": -0.3, "roll": 0.04 * math.sin(min(u, 0.4) * 30) * (1 - _cl(u / 0.4)),
              "freio": True, "cara": "susto" if u < 1.5 else "bravo"}
        k = ease(_cl(u / 0.35))
        poste = {"x": PX, "z": PZ, "tz": -0.22 * k, "tx": -0.1 * k}
        fum = None
    # tiozão
    if u < -1.4:
        tio = {"x": P0[0], "z": P0[1] - V * (u + 1.4), "yaw": 0.0, "cara": "normal"}
    elif u < 0.6:
        w = (u + 1.4) / 2.0
        x, z, yaw = _bez(w)
        tio = {"x": x, "z": z, "yaw": yaw, "cara": "ri" if u > -0.9 else "normal"}
    else:
        tio = {"x": P3[0] + 13.0 * (u - 0.6), "z": P3[1], "yaw": -math.pi / 2, "cara": "ri"}
    return eu, tio, poste, fum


def cena(t):
    for nome, a in (("loop", M["entao2"]), ("rapido", M["e_se"] - 0.1), ("lista", M["entao"]), ("provar", M["problema"] - 0.15),
                    ("paga", M["paga_ele"] - 0.1), ("comenta", M["comenta"]), ("acontece", M["voce_vem"] - 0.2)):
        if t >= a:
            return nome
    return "gancho"


TH_G = M["bateu"] + 0.05             # batida no gancho
TH_A = M["acerta"] + 0.05            # batida no "acerta o poste"


def estado_cena(t):
    nome = cena(t)
    if nome == "gancho":
        return evento(t - TH_G)
    if nome == "loop":
        return evento(t - DUR - TH_G)
    if nome in ("acontece", "comenta", "paga", "provar"):
        return evento(t - TH_A)
    if nome == "lista":                                       # o tiozão indo embora na rua (placa); você parado no poste
        return evento(t - M["entao"] + 0.8)
    if nome == "rapido":                                      # replay com você colado/rápido
        u = t - (M["e_se"] - 0.1)
        return evento(u - 2.4)
    raise ValueError(nome)


# ------------------------------------------------------------------ câmeras (corte a cada ~1,5 s)
CORTES_CAM = sorted([
    (0, "heroi"), (1.05, "tio_rosto"), (1.95, "rosto"), (M["bateu"] - 0.25, "impacto"), (M["ele1"] - 0.1, "drone"),
    (M["voce_vem"] - 0.2, "heroi"), (M["corta"] - 0.1, "tio_rosto"), (M["sem"] - 0.1, "tio_tras"), (M["saida"] - 0.3, "drone"),
    (M["joga"] - 0.1, "rosto"), (12.4, "heroi"), (M["acerta"] - 0.2, "impacto"), (M["embora"] - 0.5, "tio_vai"),
    (M["comenta"], "drone"),
    (M["paga_ele"] - 0.1, "tio_vai2"), (M["causa"] - 0.1, "drone"), (M["mesmo"] - 0.1, "lado"), (M["codigo"] - 0.3, "drone"),
    (M["problema"] - 0.15, "rosto_parado"), (M["prova"] - 0.2, "drone_alto"),
    (M["entao"], "tio_placa"), (M["salva"] - 0.2, "drone"), (M["contato"] - 0.3, "lado"), (M["boletim"] - 0.3, "drone_alto"),
    (M["e_se"] - 0.1, "tras"), (35.0, "impacto"), (M["culpa"] - 0.1, "drone"),
    (M["entao2"], "heroi")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["voce_vem"] - 0.2, M["comenta"], M["paga_ele"] - 0.1, M["problema"] - 0.15, M["entao"], M["e_se"] - 0.1, M["entao2"]]


def camera_nome(t):
    return [n for c, n in CORTES_CAM if c <= t][-1]


def camera(t, eu, tio):
    nome = camera_nome(t)
    cx, cz = eu["x"], eu["z"]
    tx, tz = tio["x"], tio["z"]
    ty = tio.get("yaw", 0.0)
    if nome == "heroi":                 # alto, atrás e à esquerda: você, o tiozão do lado e o poste/saída à frente
        return {"x": cx - 4.5, "y": 7.5, "z": cz + 13.0, "lx": cx + 0.8, "ly": 0.5, "lz": cz - 9.0, "fov": 52}
    if nome == "tio_rosto":             # close do tiozão pela frente (para-brisa)
        fx, fz = -math.sin(ty), -math.cos(ty)
        hx, hz = tx - 0.45 * math.cos(ty), tz + 0.45 * math.sin(ty)
        return {"x": hx + fx * 3.6 + 0.45, "y": 2.05, "z": hz + fz * 3.6, "lx": hx, "ly": 1.9, "lz": hz, "fov": 26, "pov": True}
    if nome in ("rosto", "rosto_parado"):
        return {"x": cx + 0.5, "y": 2.55, "z": cz - 2.1, "lx": cx - 0.55, "ly": 1.7, "lz": cz + 0.3, "fov": 56, "pov": True}
    if nome == "impacto":               # da calçada, na frente do poste, olhando você chegar
        return {"x": LD - 2.2, "y": 2.4, "z": PZ - 7.0, "lx": PX - 0.6, "ly": 1.0, "lz": PZ + 2.2, "fov": 46, "pov": True}
    if nome == "drone":
        return {"x": 3.2, "y": 22, "z": cz + 6, "lx": 3.6, "ly": 0, "lz": cz - 9, "fov": 52}
    if nome == "drone_alto":
        return {"x": 4.5, "y": 30, "z": PZ + 8, "lx": 6.0, "ly": 0, "lz": PZ - 10, "fov": 55}
    if nome == "tio_tras":              # atrás da caminhonete: sem seta piscando
        return {"x": tx - 1.2, "y": 2.4, "z": tz + 9.0, "lx": tx + 0.5, "ly": 1.1, "lz": tz - 4, "fov": 46}
    if nome == "tio_vai":               # da esquina, olhando ele entrar na rua e ir embora
        return {"x": 8.0, "y": 2.2, "z": ZRUA - 6.0, "lx": tx, "ly": 1.3, "lz": tz, "fov": 50, "pov": True}
    if nome == "tio_vai2":              # ele lá na rua (pra carimbar)
        return {"x": tx - 9.0, "y": 3.2, "z": tz + 3.0, "lx": tx, "ly": 1.4, "lz": tz, "fov": 40, "pov": True}
    if nome == "tio_placa":             # placa da caminhonete indo embora
        return {"x": tx - 9.0, "y": 1.7, "z": tz - 1.2, "lx": tx, "ly": 0.9, "lz": tz, "fov": 34, "pov": True}
    if nome == "lado":                  # da calçada da direita, você parado no poste
        return {"x": PX + 3.5, "y": 2.0, "z": PZ + 9.0, "lx": cx, "ly": 1.0, "lz": cz - 1.0, "fov": 50, "pov": True}
    if nome == "tras":
        return {"x": cx - 0.8, "y": 2.4, "z": cz + 7.5, "lx": cx + 0.4, "ly": 1.0, "lz": cz - 12, "fov": 52}
    raise ValueError(nome)


def estado(t):
    eu, tio, poste, fum = estado_cena(t)
    nome = cena(t)
    if nome in ("provar", "lista"):
        eu = dict(eu, cara="bravo")
    car = {"x": eu["x"], "z": eu["z"], "yaw": eu.get("yaw", 0.0), "roll": eu.get("roll", 0.0), "conv": True,
           "cara": eu.get("cara", "normal"), "freio": eu.get("freio", False), "pisca": eu.get("pisca"), "on": False}
    if nome == "paga" or (nome == "provar" and t < M["prova"]):
        tio = dict(tio, cara="murcho")
    st = {"mundo": "onibus", "comum": True, "look": "v2", "contorno": True, "truck": None, "rig": None, "onc": None,
          "arrow": None, "zona": None, "xis": None, "pick": None, "tri": None, "placa": None, "fimFaixa": None, "moto": None,
          "fum": fum, "tubo": None, "car": car, "peds": [], "freada": None, "cars": [], "cam": camera(t, eu, tio), "pedras": [],
          "tio": tio, "poste": poste}
    st["proj"] = [[eu["x"] - 0.4, 2.15, eu["z"] + 0.12],               # 0 sua cabeça
                  [tio["x"], 2.0, tio["z"]],                           # 1 tiozão
                  [eu["x"], 1.4, eu["z"]],                             # 2 você
                  [PX, 3.0, PZ]]                                       # 3 poste
    return st


# ------------------------------------------------------------------ sobreposições
def _c(txt, fundo, cor=BRANCO, tam=56, **kw):
    return cartao([txt], fundo=fundo, cor_txt=cor, tam=tam, **kw)


CARDS = {
    "causa": _c("QUEM CAUSA, PAGA", VERDE, tam=60),
    "mesmo": _c("MESMO SEM ENCOSTAR", BRANCO, PRETO, 52),
    "codigo": _c("CÓDIGO CIVIL, ARTS. 186 E 927", BRANCO, PRETO, 40),
    "problema": _c("O PROBLEMA É PROVAR", VERMELHO, tam=54),
    "l1": _c("1. ANOTA A PLACA", BRANCO, PRETO, 50),
    "l2": _c("2. SALVA O VÍDEO DA CÂMERA", BRANCO, PRETO, 46),
    "l3": _c("3. CONTATO DE QUEM VIU", BRANCO, PRETO, 48),
    "l4": _c("4. BOLETIM DE OCORRÊNCIA", VERDE, tam=46),
    "rapido": _c("VOCÊ VINHA RÁPIDO OU COLADO?", VERMELHO, tam=44),
}
CORES = {"tiozão": PRATA, "caminhonete": PRATA, "fechou": VERMELHO, "desviou": AMARELO_VIVO, "bateu": VERMELHO, "poste": VERMELHO,
         "encostou": AMARELO_VIVO, "paga": AMARELO_VIVO, "corta": VERMELHO, "sem": VERMELHO, "seta": VERMELHO, "saída": AMARELO_VIVO,
         "acerta": VERMELHO, "embora": VERMELHO, "ele": VERDE, "causa": VERDE, "prejuízo": VERDE, "ninguém": AMARELO_VIVO,
         "civil": VERDE, "provar": VERMELHO, "prova": VERMELHO, "placa": VERDE, "vídeo": VERDE, "câmera": VERDE, "contato": VERDE,
         "boletim": VERDE, "ocorrência": VERDE, "rápido": VERMELHO, "colado": VERMELHO, "dividida": AMARELO_VIVO}

ETIQ = [
    (M["voce_vem"] - 0.2, M["corta"] - 0.1, "VOCÊ NA SUA FAIXA"),
    (M["corta"] - 0.1, M["joga"] - 0.1, "ELE CORTA SEM SETA"),
    (M["joga"] - 0.1, M["comenta"], "ELE NEM ENCOSTOU"),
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


BATIDAS = [TH_G, TH_A, M["e_se"] - 0.1 + 2.4]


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
        if cn == "heroi" and ok(1):
            g2.aponta(img, "O TIOZÃO", proj[1][:2], (W * 0.3, proj[1][1] + 360), t + 0.6, cor=AMARELO_VIVO, tam=70)
        if t >= TH_G:
            g2.onomatopeia(img, "CRÁS!", W * 0.62, 1090, t - TH_G, tam=150, rot=-8)
    elif nome == "acontece":
        if cn == "tio_rosto" and ok(1):
            g2.balao(img, "dá licença aí!", proj[1][:2], t - M["corta"], tam=56, lado=-1, dy=-300)
        if t >= TH_A:
            g2.onomatopeia(img, "CRÁS!", W * 0.62, 1090, t - TH_A, tam=150, rot=8)
    elif nome == "comenta":
        if ok(2):
            rotulo(img, "VOCÊ", proj[2][0], proj[2][1] - 120, VERDE, t - M["comenta"] - 0.3, tam=70)
        if ok(1):
            rotulo(img, "TIOZÃO", proj[1][0], proj[1][1] - 120, AMARELO_VIVO, t - M["comenta"] - 0.6, tam=64)
    elif nome == "paga":
        if t < M["mesmo"] - 0.1:
            g2.carimbo(img, ["PAGA", "ELE"], W / 2, 640, t - M["paga_ele"], tam=130)
        if t >= M["causa"] - 0.1:
            card("causa", M["causa"] - 0.1)
        if t >= M["mesmo"] - 0.1:
            card("mesmo", M["mesmo"] - 0.1, 245)
        if t >= M["codigo"] - 0.2:
            card("codigo", M["codigo"] - 0.2, 360)
    elif nome == "provar":
        card("problema", M["problema"])
        if t >= M["prova"] - 0.2:
            g2.etiqueta(img, "SEM PROVA = SUA PALAVRA CONTRA NINGUÉM", W / 2, 260, t - M["prova"] + 0.2, tam=40)
    elif nome == "lista":
        card("l1", M["placa"] - 0.5)
        if t >= M["salva"] - 0.1:
            card("l2", M["salva"] - 0.1, 235)
        if t >= M["contato"] - 0.2:
            card("l3", M["contato"] - 0.2, 350)
        if t >= M["boletim"] - 0.2:
            card("l4", M["boletim"] - 0.2, 465)
    elif nome == "rapido":
        card("rapido", M["e_se"])
        th = M["e_se"] - 0.1 + 2.4
        if t >= th:
            g2.onomatopeia(img, "CRÁS!", W * 0.62, 1090, t - th, tam=140, rot=-8)
        if t >= M["culpa"]:
            g2.carimbo(img, ["CULPA", "DIVIDIDA"], W / 2, 700, t - M["culpa"], tam=112, cor=(230, 150, 0))
    for t0, t1, txt in ETIQ:
        if t0 <= t < t1:
            g2.etiqueta(img, txt, W / 2, 470 if nome in ("gancho", "comenta") else 130, t - t0, tam=58)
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
    tr.add(M["corta"] - 0.2, sfx.buzina_carro(0.6), 0.22)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.32)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.1, sfx.whoosh(0.22), 0.12)
    tr.add(M["paga_ele"], sfx.certo(), 0.25)
    tr.add(M["problema"], sfx.errado(), 0.25)
    tr.add(M["culpa"], sfx.errado(), 0.25)
    for i, p in enumerate([M["comenta"], M["placa"] - 0.5, M["salva"] - 0.1, M["contato"] - 0.2, M["boletim"] - 0.2, M["e_se"]]):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.3)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    prev = sys.argv[1:] and sys.argv[1] == "preview"
    ts = ([float(x) for x in os.environ.get("TS", "0 0.6 1.3 2.3 3.0 3.5 4.5 6.8 8.4 9.6 11.0 12.0 13.0 13.5 14.6 15.6 17.0 18.4 20.5 22.4 23.6 25.5 27.5 28.8 30.0 31.2 32.5 33.8 34.9 35.6 36.4 37.0 38.0 39.0 39.9").split()]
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
