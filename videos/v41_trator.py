#!/usr/bin/env python3
"""v41 "Linha amarela contínua, um trator a 20 por hora na sua frente e a pista livre. Você ultrapassa?" — ESTILO V2, sem o tiozão.
Mundo 'rural' (pista simples) com linha contínua/tracejada/mista; trator com tratorista que acena. Uso: python3 v41_trator.py [preview]"""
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
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v41_trator_linha_continua.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v41_narracao.mp3")
PAL = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v41_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
DUR = PAL[-1][2] + 0.25
TMP = os.path.join(AQUI, "_tmp_v41"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "41_trator.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")
PRATA = (203, 210, 218)


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


def _cl(x):
    return max(0.0, min(1.0, x))


M = {k: T(*v) if isinstance(v, tuple) else T(v) for k, v in {
    "trator": ("trator", 1), "e1": ("e", 1), "voce": ("Você", 1), "ja": "Já", "dez": "dez", "fila": "fila", "nao_vem": ("não", 1),
    "comenta": "Comenta", "nao": ("Não", 2), "na": ("Na", 2), "gravissima": "gravíssima", "sete": "sete", "multa": "multa", "quase": "quase",
    "se1": ("Se", 1), "trator3": ("trator", 2), "e_se": ("se", 2), "acenar": "acenar", "tambem": "Também", "so": ("Só", 2), "pode": "pode",
    "quando": "quando", "tracejada1": ("tracejada", 1), "se3": ("Se", 3), "vale": "vale", "entao": "Então", "voce_f": ("Você", 4)}.items()}

# ------------------------------------------------------------------ geometria (mundo rural, pista simples, mão -z)
LD, LE = 1.8, -1.8
DUR_ = PAL[-1][2] + 0.25
V = 240.0 / DUR_                       # ~21 km/h; anda exatamente um bloco (240 m) no vídeo todo -> o loop fecha
XT = 1.95
GAP = 9.0                              # você atrás do trator


def zt(t):
    return -V * t


def ultrapassa(u):
    """u = s desde que você começou a ultrapassar. Devolve (dx, dz, yaw) relativos à posição de seguir."""
    if u <= 0:
        return 0.0, 0.0, 0.0
    k1 = ease(_cl(u / 1.0))                     # sai pra contramão
    dz = -(0.5 * 4.0 * min(u, 2.2) ** 2 + 8.8 * max(0.0, u - 2.2))   # acelera e passa
    k2 = ease(_cl((u - 3.4) / 1.0))             # volta pra direita na frente
    x = (LE - LD) * k1 * (1 - k2)
    yaw = 0.22 * math.sin(math.pi * _cl(u / 1.0)) - 0.22 * math.sin(math.pi * _cl((u - 3.4) / 1.0))
    return x, dz, yaw


def cena(t):
    for nome, a in (("loop", M["entao"]), ("mista", M["se3"] - 0.1), ("tracejada", M["so"] - 0.1), ("desculpa", M["trator3"] - 0.1),
                    ("resposta", M["nao"] - 0.1), ("comenta", M["comenta"]), ("acontece", M["ja"] - 0.1)):
        if t >= a:
            return nome
    return "gancho"


T_OV = M["na"] - 0.1                    # ultrapassagem proibida (simulação)
T_OK = M["pode"] - 0.3                  # ultrapassagem na tracejada


def linha(t):
    nome = cena(t)
    return {"tracejada": "tracejada", "mista": "mista"}.get(nome, "continua")


def posicoes(t):
    nome = cena(t)
    z_t = zt(t)
    dx = dz = yaw = 0.0
    if nome == "resposta":
        dx, dz, yaw = ultrapassa(t - T_OV)
    elif nome == "tracejada":
        dx, dz, yaw = ultrapassa(t - T_OK)
    eu = {"x": LD + dx, "z": z_t + GAP + dz, "yaw": yaw}
    return eu, z_t


# ------------------------------------------------------------------ câmeras (corte a cada ~1,5 s)
CORTES_CAM = sorted([
    (0, "alto"), (M["trator"] - 0.15, "trator_tras"), (M["e1"] - 0.1, "drone_frente"), (M["voce"] - 0.2, "rosto"),
    (M["ja"] - 0.1, "rosto"), (M["fila"] - 0.15, "fila"), (M["nao_vem"] - 0.1, "frente_baixo"),
    (M["comenta"], "alto"),
    (M["nao"] - 0.1, "alto"), (M["na"] - 0.1, "drone"), (M["sete"] - 0.2, "drone_eu"), (M["quase"] - 0.1, "drone"), (M["se1"] - 0.1, "rosto"),
    (M["trator3"] - 0.1, "trator_tras"), (M["e_se"] - 0.15, "aceno"), (M["tambem"] - 0.1, "rosto"),
    (M["so"] - 0.1, "drone"), (M["quando"] - 0.1, "lado_ov"),
    (M["se3"] - 0.1, "drone_baixo"),
    (M["entao"], "alto")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["ja"] - 0.1, M["comenta"], M["nao"] - 0.1, M["trator3"] - 0.1, M["so"] - 0.1, M["se3"] - 0.1, M["entao"]]


def camera_nome(t):
    return [n for c, n in CORTES_CAM if c <= t][-1]


def camera(t, eu, z_t):
    nome = camera_nome(t)
    zc = z_t + GAP                       # referência: posição de seguir (câmera não pula quando você ultrapassa)
    if nome == "alto":
        return {"x": -3.5, "y": 7.0, "z": zc + 16, "lx": 1.4, "ly": 1.0, "lz": zc - 16, "fov": 50}
    if nome == "trator_tras":
        return {"x": 1.3, "y": 2.3, "z": zc - 1.2, "lx": XT, "ly": 1.9, "lz": z_t, "fov": 50, "pov": True}
    if nome == "drone_frente":           # a pista livre lá na frente, com a linha contínua
        return {"x": -0.5, "y": 14, "z": zc + 5, "lx": -0.5, "ly": 0, "lz": zc - 45, "fov": 50}
    if nome == "rosto":
        return {"x": eu["x"] + 0.5, "y": 2.55, "z": eu["z"] - 2.1, "lx": eu["x"] - 0.55, "ly": 1.7, "lz": eu["z"] + 0.3, "fov": 56, "pov": True}
    if nome == "fila":
        return {"x": LD + 2.8, "y": 2.6, "z": zc + 44, "lx": LD, "ly": 1.2, "lz": zc - 4, "fov": 42, "pov": True}
    if nome == "frente_baixo":           # na contramão, lá na frente: ninguém vindo
        return {"x": -2.2, "y": 1.3, "z": z_t - 28, "lx": -0.6, "ly": 1.2, "lz": z_t + 6, "fov": 44, "pov": True}
    if nome == "drone":
        return {"x": 0.0, "y": 26, "z": zc + 3, "lx": 0.2, "ly": 0, "lz": zc - 9, "fov": 52}
    if nome == "drone_baixo":
        return {"x": 0.0, "y": 13, "z": zc + 4, "lx": 0.3, "ly": 0, "lz": zc - 7, "fov": 50}
    if nome == "lado_ov":                # da contramão lá na frente, vendo você sair pra ultrapassar
        return {"x": -5.5, "y": 2.4, "z": z_t - 14, "lx": 0.0, "ly": 1.0, "lz": z_t + 4, "fov": 50, "pov": True}
    if nome == "aceno":                  # de trás, alto: o tratorista acenando com o braço esquerdo
        return {"x": -0.6, "y": 3.4, "z": z_t + 7.0, "lx": XT + 0.1, "ly": 2.2, "lz": z_t, "fov": 46, "pov": True}
    if nome == "drone_eu":
        return {"x": 0.0, "y": 22, "z": eu["z"] + 7, "lx": 0.0, "ly": 0, "lz": eu["z"] - 5, "fov": 52}
    if nome == "tratorista":
        return {"x": XT + 0.4, "y": 2.55, "z": z_t - 3.6, "lx": XT, "ly": 2.25, "lz": z_t + 0.5, "fov": 34, "pov": True}
    raise ValueError(nome)


def estado(t):
    nome = cena(t)
    eu, z_t = posicoes(t)
    cara = "bravo" if nome in ("gancho", "acontece", "comenta", "loop", "desculpa") else ("susto" if nome == "resposta" else "normal")
    car = {"x": eu["x"], "z": eu["z"], "yaw": eu["yaw"], "roll": 0.0, "conv": True, "cara": cara, "freio": False, "pisca": None, "on": False}
    zc = z_t + GAP
    fila = [{"x": LD, "z": zc + 7.5, "cor": "#3a6ea5"}, {"x": LD, "z": zc + 15, "cor": "#e9c46a"}, {"x": LD, "z": zc + 22.5, "cor": "#8e7dbe"},
            {"x": LD, "z": zc + 30, "cor": "#2a9d8f"}]
    tr = {"x": XT, "z": z_t, "yaw": 0.0, "roda": V * t}
    if nome == "desculpa" and t >= M["e_se"] - 0.15:
        tr["aceno"] = t
    st = {"mundo": "rural", "linha": linha(t), "look": "v2", "contorno": True, "truck": None, "rig": None, "onc": None, "arrow": None,
          "zona": None, "xis": None, "pick": None, "tri": None, "placa": None, "fimFaixa": None, "moto": None, "fum": None, "tubo": None,
          "car": car, "peds": [], "freada": None, "cars": fila, "cam": camera(t, eu, z_t), "pedras": [], "trator": tr}
    st["proj"] = [[eu["x"], 2.0, eu["z"]], [XT, 3.4, z_t], [0.0, 0.0, zc - 2.0], [LD, 1.5, zc + 22]]
    return st


# ------------------------------------------------------------------ sobreposições
def _c(txt, fundo, cor=BRANCO, tam=56, **kw):
    return cartao([txt], fundo=fundo, cor_txt=cor, tam=tam, **kw)


CARDS = {
    "grav": _c("GRAVÍSSIMA: 7 PONTOS", VERMELHO, tam=54),
    "multa": _c("MULTA x5: R$ 1.467", VERMELHO, tam=56),
    "dobra": _c("REPETIU EM 1 ANO? DOBRA", BRANCO, PRETO, 48),
    "trac": _c("SÓ NA LINHA TRACEJADA", VERDE, tam=56),
    "lado": _c("VALE A LINHA DO SEU LADO", VERDE, tam=52),
}
CORES = {"amarela": AMARELO_VIVO, "contínua": AMARELO_VIVO, "trator": (90, 180, 80), "vinte": AMARELO_VIVO, "livre": VERDE,
         "ultrapassa": VERMELHO, "minutos": AMARELO_VIVO, "fila": VERMELHO, "cresce": VERMELHO, "ninguém": VERDE, "não": VERMELHO,
         "contramão": VERMELHO, "gravíssima": VERMELHO, "sete": VERMELHO, "pontos": VERMELHO, "multa": VERMELHO, "cinco": VERMELHO,
         "mil": VERMELHO, "quinhentos": VERMELHO, "reais": VERMELHO, "dobra": VERMELHO, "desculpa": VERMELHO, "acenar": AMARELO_VIVO,
         "nada": VERMELHO, "tracejada": VERDE, "seu": VERDE, "lado": VERDE, "pode": VERDE}

ETIQ = [
    (0, M["trator"] - 0.15, "LINHA AMARELA CONTÍNUA"),
    (M["trator"] - 0.15, M["e1"] - 0.1, "TRATOR A 20 KM/H"),
    (M["e1"] - 0.1, M["ja"] - 0.1, "PISTA LIVRE"),
    (M["ja"] - 0.1, M["fila"] - 0.15, "10 MINUTOS ATRÁS DELE"),
    (M["fila"] - 0.15, M["nao_vem"] - 0.1, "A FILA SÓ CRESCE"),
    (M["nao_vem"] - 0.1, M["comenta"], "NÃO VEM NINGUÉM"),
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

    if nome in ("gancho", "comenta") or (nome == "loop" and t >= M["voce_f"] - 0.05):
        titulo(img, [[("VOCÊ", BRANCO)], [("ULTRAPASSA?", VERMELHO)]], 130, 9, tam=125)
    if nome == "gancho" and cn == "alto" and ok(1):
        g2.aponta(img, "TRATOR", proj[1][:2], (W * 0.74, proj[1][1] - 230), t + 0.6, cor=AMARELO_VIVO, tam=64)
    elif nome == "acontece" and cn == "fila":
        g2.onomatopeia(img, "BI-BI!", W * 0.66, 900, t - M["fila"], tam=120, rot=-8)
    elif nome == "comenta":
        if ok(0):
            rotulo(img, "VOCÊ", proj[0][0], proj[0][1] - 110, VERDE, t - M["comenta"] - 0.2, tam=64)
        if ok(1):
            rotulo(img, "TRATOR", proj[1][0], proj[1][1] - 90, AMARELO_VIVO, t - M["comenta"] - 0.4, tam=60)
    elif nome == "resposta":
        if t < M["na"] + 0.4:
            g2.carimbo(img, ["NÃO", "ULTRAPASSA"], W / 2, 660, t - M["nao"], tam=118)
        if t >= M["gravissima"] - 0.1:
            card("grav", M["gravissima"] - 0.1)
        if t >= M["multa"] - 0.1:
            card("multa", M["multa"] - 0.1, 235)
        if t >= M["se1"] - 0.1:
            card("dobra", M["se1"] - 0.1, 350)
    elif nome == "desculpa":
        g2.etiqueta(img, "TRATOR DEVAGAR NÃO É DESCULPA", W / 2, 130, t - M["trator3"] + 0.1, tam=46)
        if cn == "aceno" and ok(1):
            g2.balao(img, "pode passar!", (W * 0.3, proj[1][1] + 60), t - M["acenar"], tam=56, lado=1, dy=-260)
        if t >= M["tambem"] - 0.1:
            g2.carimbo(img, ["NÃO MUDA", "NADA"], W / 2, 700, t - M["tambem"] + 0.1, tam=110)
    elif nome == "tracejada":
        card("trac", M["so"])
        if t >= M["tracejada1"] - 0.1:
            g2.carimbo(img, ["PODE"], W / 2, 700, t - M["tracejada1"] + 0.1, tam=150, cor=(30, 160, 70))
    elif nome == "mista":
        card("lado", M["vale"] - 0.3) if t >= M["vale"] - 0.3 else None
        if ok(2):
            g2.aponta(img, "DO SEU LADO: TRACEJADA", (proj[2][0] + 40, proj[2][1]), (W * 0.62, proj[2][1] + 330), t - M["se3"], cor=VERDE, tam=50)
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
    for b in [M["fila"] + 0.1, M["fila"] + 0.7, M["dez"]]:
        tr.add(b, sfx.buzina_carro(0.45), 0.2)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.32)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.1, sfx.whoosh(0.22), 0.12)
    tr.add(M["nao"], sfx.errado(), 0.25)
    tr.add(M["tambem"], sfx.errado(), 0.22)
    tr.add(M["tracejada1"], sfx.certo(), 0.25)
    for i, p in enumerate([M["comenta"], M["gravissima"] - 0.1, M["multa"] - 0.1, M["se1"] - 0.1, M["vale"] - 0.3]):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.3)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    prev = sys.argv[1:] and sys.argv[1] == "preview"
    ts = ([float(x) for x in os.environ.get("TS", "0 1.0 2.2 3.4 5.0 6.4 8.3 9.5 11.2 12.9 14.4 15.5 16.6 17.8 19.0 20.5 22.0 23.5 24.8 26.3 27.0 28.2 29.4 30.6 31.6 32.8 34.0 35.4 36.8 38.0 39.8").split()]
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
