#!/usr/bin/env python3
"""Vídeo "Uma pedra voou do caminhão da frente e trincou seu para-brisa. Quem paga?".
Rodovia duplicada de dia (mundo 'dupla'); caminhão caçamba de brita (lona opcional), pedras voando, para-brisa trincando.
Narração: audios/v17_narracao.mp3 (o vídeo corta em "...a pergunta volta:", o começo fecha o loop).
Uso: python3 v17_pedra.py [preview]   (TS="1 2 3" escolhe os tempos; SO_AUDIO=1 só mixa o áudio)"""
import os, sys, json, math, subprocess, re
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor"))
import motor
from motor import (ease, lerp, cartao, colar_animado, palavra_grande, rotulo, titulo, palavra_em, alinhar_roteiro,
                   AMARELO, PRETO, BRANCO, VERDE, VERMELHO, AZUL_VIVO, AMARELO_VIVO, F_XBOLD, W, H, FPS)
from PIL import Image, ImageOps

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v17_pedra_caminhao.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v17_narracao.mp3")
PAL_TODO = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v17_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
_ifim = [i for i, p in enumerate(PAL_TODO) if _n(p[0]) == "volta"][-1]     # "...a pergunta volta:" -> o loop corta aqui
PAL = PAL_TODO[:_ifim + 1]
DUR = PAL[-1][2] + 0.12
TMP = os.path.join(AQUI, "_tmp_v17"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "17_pedra_caminhao.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


def T_seq(a, b):
    return next(PAL[i][1] for i in range(len(PAL) - 1) if _n(PAL[i][0]) == a and _n(PAL[i + 1][0]) == b)


M = {
    "voou": T("voou"), "trincou": T("trincou"), "quem": T("Quem"), "rodovia": T("Rodovia"), "brita": T("brita"),
    "cacamba": T("caçamba"), "repente": T("repente"), "pula": T("pula"), "acerta": T("acerta"), "trinca": T("trinca"),
    "decide": T("Decide"), "depende": T("Depende"), "se": T("Se"), "carga": T("carga"), "dono": T("dono"),
    "codigo": T("Código"), "coberta": T("coberta"), "derramar": T("derramar"), "gravissima": T("gravíssima"),
    "agora": T("Agora"), "pneu": T("pneu"), "asfalto": T("asfalto"), "dificil": T("difícil"), "rodovia2": T("rodovia", 2),
    "pedagio": T("pedágio"), "consegue": T("consegue"), "entao": T("Então"), "placa": T("placa"), "filma": T("filma"),
    "guarda": T("guarda"), "pra": T("pra"), "longe": T("longe"), "porque": T("Porque"),
}
M["o_cod"] = M["codigo"] - 0.16
M["e_pra"] = M["pra"] - 0.14
M["em"] = M["rodovia2"] - 0.16

# ------------------------------------------------------------------ cinemática
LE, LD = -1.8, 1.8
VT = 80 / 3.6                                       # caminhão e você a 80 km/h
GAP0 = 11.0                                         # você colado atrás do caminhão


def z_truck(t):
    return -VT * t


def gap(t):
    if M["e_pra"] + 0.5 <= t < M["porque"]:
        return GAP0 + 34 * ease(_cl((t - M["e_pra"] - 0.5) / 2.6))
    return GAP0


def z_car(t):
    return z_truck(t) + 7.05 + gap(t) + 2.3


def _cl(x):
    return max(0.0, min(1.0, x))


# pedras: (início, impacto, origem) -> voam da caçamba (ou do asfalto) até o para-brisa
VOOS = [(0.25, M["trincou"], "cacamba"), (M["pula"] - 0.1, M["acerta"], "cacamba"),
        (M["carga"] - 0.5, M["carga"] + 0.55, "cacamba"), (M["pneu"] + 0.1, M["pneu"] + 0.85, "asfalto")]
IMPACTOS = [b for _, b, _ in VOOS]
DERRAME = [(M["derramar"] + 0.15 * i, -0.8 + 0.4 * (i % 5), 0.2 + 0.1 * (i % 3)) for i in range(10)]


def para_brisa(t):
    return (LD - 0.2, 1.6, z_car(t) - 0.55)


def pedras(t):
    out = []
    zt = z_truck(t)
    for t0, t1, orig in VOOS:
        if t0 <= t < t1:
            u = (t - t0) / (t1 - t0)
            if orig == "cacamba":
                a = (LD + 0.3, 2.9, zt + 6.4); h = 2.2
            else:
                a = (LD + 0.9, 0.2, zt + 6.0); h = 1.4
            b = para_brisa(t)
            out.append({"x": lerp(a[0], b[0], u), "y": lerp(a[1], b[1], u) + h * 4 * u * (1 - u),
                        "z": lerp(a[2], b[2], u), "r": 9 * u, "esc": 1.0})
    if M["derramar"] <= t < M["agora"]:                      # carga caindo na pista
        for t0, dx, esc in DERRAME:
            if t < t0:
                continue
            z0 = z_truck(t0) + 6.9
            u = t - t0
            y = max(0.15, 2.6 - 4.9 * u * u)
            out.append({"x": LD + dx, "y": y, "z": z0 - (VT * min(u, 0.4) * 0.6), "r": 3 * u, "esc": 1 + esc})
    if M["agora"] <= t < M["pneu"] + 0.1:                     # pedra no asfalto, esperando o pneu
        out.append({"x": LD + 0.9, "y": 0.15, "z": z_truck(t) + 6.0 + 4.0 * _cl((M["pneu"] + 0.1 - t) / 1.2), "esc": 1.3})
    return out


TRAF = [(LE, -60), (LE, -190)]


def estado(t):
    zt, zc = z_truck(t), z_car(t)
    cobre = M["o_cod"] <= t < M["derramar"]
    truck = {"x": LD, "z": zt, "lona": cobre}
    car = {"x": LD, "z": zc, "conv": True}
    cars = [{"x": x, "z": zt + z0 - 8.0 * t, "yaw": 0} for x, z0 in TRAF]
    extra = {}
    if M["em"] <= t < M["entao"]:
        extra["pedagio"] = {"z": z_truck(M["em"]) - 97}
    cam = {"fov": 42, **camera(t, car, truck)}
    if cam.get("olhos"):
        car["cabeca"] = 0.0
    st = {"mundo": "dupla", "truck": None, "rig": None, "onc": None, "arrow": None, "zona": None, "xis": None,
          "pick": None, "tri": None, "trucks": {"cacamba": truck}, "placa": None, "fimFaixa": None, "moto": None, "fum": None,
          "tubo": None, "car": car, "peds": [], "freada": None, "cars": cars, "cam": cam, "pedras": pedras(t), **extra}
    st["proj"] = [[car["x"], 2.4, car["z"]]]
    return st


CORTES_CAM = sorted([
    (0, "tras_alto"), (M["voou"] + 0.2, "olhos"),
    (M["rodovia"], "drone"), (M["brita"], "cacamba"), (M["repente"], "tras_baixo"), (M["pula"] - 0.1, "lado"),
    (M["acerta"], "olhos"),
    (M["decide"], "orbita"),
    (M["depende"], "tras_alto"), (M["carga"] - 0.5, "lado"), (M["dono"], "olhos"),
    (M["o_cod"], "cacamba"), (M["derramar"], "tras_baixo"),
    (M["agora"], "roda"), (M["pneu"] + 0.85, "olhos"), (M["dificil"], "tras"), (M["em"], "pedagio"),
    (M["entao"], "tras_alto"), (M["e_pra"], "drone"),
    (M["porque"], "tras")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["rodovia"], M["decide"], M["depende"], M["agora"], M["entao"], M["porque"]]


def camera(t, car, truck):
    c0, nome = [(c, n) for c, n in CORTES_CAM if c <= t][-1]
    lt = t - c0
    cx, cz, tz = car["x"], car["z"], truck["z"]
    if nome == "tras":
        return {"x": cx - 0.8, "y": 3.4, "z": cz + 8.5, "lx": cx - 0.2, "ly": 1.6, "lz": cz - 25}
    if nome == "tras_alto":                         # você + caminhão de brita na mesma imagem
        return {"x": cx - 1.2, "y": 7.0, "z": cz + 12.0, "lx": cx - 0.2, "ly": 0.6, "lz": (cz + tz) / 2 - 2}
    if nome == "tras_baixo":
        return {"x": cx - 1.4, "y": 1.1, "z": cz + 5.0, "lx": cx, "ly": 1.8, "lz": tz}
    if nome == "lado":                              # de lado, entre o caminhão e você: a pedra voando
        return {"x": cx - 2.4, "y": 3.0, "z": cz + 11.0, "lx": cx + 0.1, "ly": 1.8, "lz": tz + 4.0, "fov": 46}
    if nome == "olhos":
        return {"x": cx - 0.4, "y": 2.0, "z": cz - 0.12, "lx": cx - 0.2, "ly": 2.0, "lz": cz - 25, "fov": 58, "pov": True,
                "olhos": True}
    if nome == "cacamba":                           # de cima da caçamba: a brita à mostra (ou coberta)
        return {"x": LD - 3.5, "y": 7.5, "z": tz + 12.5, "lx": LD, "ly": 2.4, "lz": tz + 2.5}
    if nome == "drone":
        return {"x": LD - 12, "y": 17, "z": cz + 14, "lx": LD, "ly": 0, "lz": (cz + tz) / 2}
    if nome == "orbita":
        a = 0.7 + 0.2 * lt
        return {"x": cx + 9 * math.sin(a) * -1, "y": 4.5, "z": cz + 9 * math.cos(a), "lx": cx, "ly": 1.0, "lz": cz}
    if nome == "roda":                              # rente ao chão, atrás do caminhão: a pedra no asfalto
        return {"x": LD + 3.6, "y": 0.6, "z": tz + 15, "lx": LD + 0.6, "ly": 0.5, "lz": tz + 4, "fov": 44}
    if nome == "pedagio":
        return {"x": cx - 4.5, "y": 4.2, "z": cz + 10, "lx": cx - 1.0, "ly": 2.5, "lz": z_truck(M["em"]) - 97}
    raise ValueError(nome)


# ------------------------------------------------------------------ sobreposições
def _c(txt, fundo, cor=BRANCO, tam=56, **kw):
    return cartao([txt], fundo=fundo, cor_txt=cor, tam=tam, **kw)


CARDS = {
    "brita": _c("CAMINHÃO DE BRITA", BRANCO, PRETO, 56),
    "descoberta": _c("CAÇAMBA DESCOBERTA", VERMELHO, tam=58),
    "depende": _c("DEPENDE DE ONDE A PEDRA SAIU", BRANCO, PRETO, 50),
    "caiu": _c("CAIU DA CARGA?", VERMELHO, tam=60),
    "dono": _c("PAGA O DONO DO CAMINHÃO", VERDE, tam=56),
    "coberta": _c("CARGA TEM QUE IR COBERTA E PRESA", PRETO, tam=46, pad=24, fonte=F_XBOLD),
    "gravissima": _c("DERRAMAR CARGA: GRAVÍSSIMA", VERMELHO, tam=52),
    "asfalto": _c("PEDRA QUE JÁ TAVA NO ASFALTO?", BRANCO, PRETO, 48),
    "dificil": _c("DIFÍCIL COBRAR DELE", VERMELHO, tam=58),
    "pedagio": _c("RODOVIA COM PEDÁGIO:", BRANCO, PRETO, 54),
    "conc": _c("DÁ PRA COBRAR DA CONCESSIONÁRIA", VERDE, tam=46),
    "certo": _c("O CERTO É:", VERDE, tam=60),
    "placa": _c("ANOTA A PLACA", BRANCO, PRETO, 56),
    "filma": _c("FILMA, SE DER", BRANCO, PRETO, 56),
    "comprov": _c("GUARDA O COMPROVANTE DO PEDÁGIO", BRANCO, PRETO, 44),
    "longe": _c("FICA LONGE DE CARGA DESCOBERTA", VERDE, tam=48),
}
CORES = {"pedra": AMARELO_VIVO, "trincou": VERMELHO, "paga": AMARELO_VIVO, "brita": AMARELO_VIVO, "descoberta": VERMELHO,
         "pula": VERMELHO, "acerta": VERMELHO, "trinca": VERMELHO, "dono": VERDE, "coberta": VERDE, "presa": VERDE,
         "gravíssima": VERMELHO, "difícil": VERMELHO, "concessionária": VERDE, "placa": VERDE, "filma": VERDE,
         "comprovante": VERDE, "longe": VERDE, "colado": VERMELHO}
def punch(img, t):
    c = max([c for c in CORTES if c <= t], default=-9)
    k = (t - c) / 0.3
    if k >= 1:
        return img, 1.0
    z = 1 + 0.07 * (1 - ease(k))
    w, h = img.size
    cw, ch = int(w / z), int(h / z)
    x0, y0 = (w - cw) // 2, (h - ch) // 2
    return img.crop((x0, y0, x0 + cw, y0 + ch)).resize((w, h), Image.BILINEAR), z


_rotulo = rotulo


import painel
import random

TOPO_P = 850


def _linhas_trinca(seed=3):
    rnd = random.Random(seed)
    raios = []
    for i in range(11):
        a = (i / 11) * 2 * math.pi + rnd.uniform(-0.2, 0.2)
        pts, r = [(0.0, 0.0)], 0.0
        while r < 1.0:
            r += rnd.uniform(0.08, 0.18)
            a += rnd.uniform(-0.25, 0.25)
            pts.append((r * math.cos(a), r * math.sin(a)))
        raios.append(pts)
    aneis = []
    for rr in (0.18, 0.38, 0.62):
        ang = sorted(rnd.uniform(0, 2 * math.pi) for _ in range(9))
        aneis.append([(rr * (1 + rnd.uniform(-0.15, 0.15)) * math.cos(a), rr * (1 + rnd.uniform(-0.15, 0.15)) * math.sin(a)) for a in ang])
    return raios, aneis


TRINCA = _linhas_trinca()


def trinca(img, k, cx=W * 0.56, cy=H * 0.40, R=760):
    """para-brisa trincado: estrela de rachaduras que se espalha (k 0..1)"""
    if k <= 0:
        return img
    from PIL import ImageDraw
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    raios, aneis = TRINCA
    rk = R * k
    for pts in raios:
        seg = [(cx + x * rk, cy + y * rk) for x, y in pts]
        d.line(seg, fill=(20, 20, 20, 120), width=9)
        d.line(seg, fill=(255, 255, 255, 235), width=4)
    for ring in aneis:
        seg = [(cx + x * rk, cy + y * rk) for x, y in ring] + [(cx + ring[0][0] * rk, cy + ring[0][1] * rk)]
        d.line(seg, fill=(255, 255, 255, 170), width=3)
    d.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=(255, 255, 255, 240))
    img = img.convert("RGBA")
    img.alpha_composite(lay)
    return img.convert("RGB")


def trinca_k(t):
    hits = [b for b in IMPACTOS if b <= t]
    if not hits:
        return 0.0
    if camera_nome(t) != "olhos":
        return 0.0
    u = t - hits[-1]
    return 0.35 + 0.65 * ease(_cl(u / 1.4))


def camera_nome(t):
    return [n for c, n in CORTES_CAM if c <= t][-1]


def sobrepor(img, t, proj):
    img, z = punch(img, t)
    img = trinca(img, trinca_k(t))
    for t0 in IMPACTOS:
        if t0 <= t < t0 + 0.14:
            img = Image.blend(img, Image.new("RGB", img.size, (255, 255, 255)), 0.45 * (1 - (t - t0) / 0.14))

    def tit(linhas, t0, tam=110, fixo=False):
        titulo(img, linhas, 130, 9 if fixo else t - t0, tam=tam)

    def card(nome, t0, y=120):
        colar_animado(img, CARDS[nome], W / 2, y, t - t0)

    if t < M["rodovia"]:                                               # gancho: título já pronto no 1º quadro
        if t < M["quem"]:
            tit([[("PEDRA DO CAMINHÃO", BRANCO)], [("TRINCOU SEU VIDRO", AMARELO_VIVO)]], 0, tam=100, fixo=True)
        else:
            tit([[("QUEM", BRANCO)], [("PAGA?", AMARELO_VIVO)]], M["quem"], tam=130)
    elif t < M["decide"]:
        if t >= M["brita"]:
            card("brita", M["brita"])
        if t >= M["cacamba"]:
            card("descoberta", M["cacamba"], 245)
    elif t < M["depende"]:
        tit([[("QUEM PAGA?", BRANCO)], [("VOCÊ OU O CAMINHÃO?", AMARELO_VIVO)]], M["decide"], tam=100)
    elif t < M["agora"]:
        if t < M["carga"] - 0.5:
            card("depende", M["depende"])
        elif t < M["o_cod"]:
            card("caiu", M["carga"] - 0.5)
            if t >= M["dono"] - 0.3:
                card("dono", M["dono"] - 0.3, 250)
        else:
            card("coberta", M["o_cod"])
            if t >= M["derramar"]:
                card("gravissima", M["derramar"], 245)
    elif t < M["entao"]:
        if t < M["em"]:
            card("asfalto", M["agora"])
            if t >= M["dificil"]:
                card("dificil", M["dificil"], 245)
        else:
            card("pedagio", M["em"])
            if t >= M["consegue"]:
                card("conc", M["consegue"], 245)
    elif t < M["porque"]:
        if t < M["e_pra"]:
            card("certo", M["entao"])
            for nome, t0, y in (("placa", M["placa"], 250), ("filma", M["filma"], 375), ("comprov", M["guarda"], 500)):
                if t >= t0:
                    card(nome, t0, y)
        else:
            card("certo", M["e_pra"])
            card("longe", M["e_pra"] + 0.2, 250)
            g = gap(t)
            painel.colar(img, painel.relogio(f"{g:.0f} m", g / 45, cor=VERDE if g > 30 else VERMELHO), W / 2, TOPO_P, t - M["e_pra"])
    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…"), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
    return img


# ------------------------------------------------------------------ som
def trilha_sfx(ts, estados, caminho):
    import sfx
    tr = sfx.Trilha(DUR)
    tr.add(0, sfx.estrada(DUR + 1), 0.05)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.4)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.12, sfx.whoosh(0.25), 0.18)
    for t0, t1, _ in VOOS:
        tr.add(t0, sfx.whoosh(0.5), 0.25)
        tr.add(t1, sfx.vidro_trinca(), 0.75)
    for t0, _, _ in DERRAME[::3]:
        tr.add(t0 + 0.5, sfx.clique(0.05), 0.5)
    tr.add(M["dono"] - 0.3, sfx.certo(), 0.4)
    tr.add(M["consegue"], sfx.certo(), 0.35)
    tr.add(M["entao"], sfx.certo(), 0.4)
    tr.add(M["derramar"], sfx.errado(), 0.35)
    tr.add(M["dificil"], sfx.errado(), 0.3)
    pops = [M["brita"], M["cacamba"], M["depende"], M["carga"] - 0.5, M["o_cod"], M["agora"], M["em"], M["placa"],
            M["filma"], M["guarda"], M["e_pra"] + 0.2]
    for i, p in enumerate(pops):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.35)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    so = sys.argv[1:] and sys.argv[1] == "preview"
    if so:
        ts = [float(x) for x in os.environ.get("TS", "0.0 0.8 1.6 2.4 3.0 4.0 5.2 6.8 7.8 9.0 10.1 10.8 12.0 14.5 16.5 18.0 19.8 20.4 21.6 23.5 26.2 27.4 28.8 29.8 30.6 32.5 33.6 35.0 37.0 38.6 39.5 40.4 41.5 43.0 44.5 45.8 47.0 48.3").split()]
    else:
        ts = [i / FPS for i in range(int(math.ceil(DUR * FPS)))]
    estados = [estado(t) for t in ts]
    SFX = os.path.join(TMP, "sfx.wav")
    if os.environ.get("SO_AUDIO"):
        trilha_sfx(ts, estados, SFX)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", AUDIO, "-i", SFX, "-filter_complex", "[0:a]" + MIX.format(s=1),
                        "-t", f"{DUR:.2f}", os.path.join(TMP, "mix_teste.wav")], check=True)
        print("audio ok"); sys.exit()
    est = os.path.join(TMP, "estados.json")
    json.dump(estados, open(est, "w"))
    frames = os.path.join(TMP, "frames_prev" if so else "frames")
    subprocess.run(["node", os.path.join(MOTOR3D, "render3d.js"), est, frames], check=True)
    projs = json.load(open(os.path.join(frames, "proj.json")))
    if so:
        ims = [sobrepor(Image.open(os.path.join(frames, f"{i+1:06d}.jpg")).convert("RGB"), t, projs[i]).resize((270, 480)) for i, t in enumerate(ts)]
        cols = 7
        sheet = Image.new("RGB", (270 * cols, 480 * math.ceil(len(ims) / cols)))
        for i, im in enumerate(ims):
            sheet.paste(im, ((i % cols) * 270, (i // cols) * 480))
        sheet.save(os.path.join(TMP, "contato.png")); print("preview ok")
        sys.exit()
    trilha_sfx(ts, estados, SFX)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", AUDIO, "-i", SFX, "-filter_complex",
           "[1:a]" + MIX.format(s=2) + f",afade=t=out:st={DUR - 0.06:.3f}:d=0.06[a]",
           "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-t", f"{DUR:.2f}", "-movflags", "+faststart", SAIDA]
    pp = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i, t in enumerate(ts):
        img = Image.open(os.path.join(frames, f"{i+1:06d}.jpg")).convert("RGB")
        pp.stdin.write(sobrepor(img, t, projs[i]).tobytes())
    pp.stdin.close(); pp.wait()
    print("OK", SAIDA)
