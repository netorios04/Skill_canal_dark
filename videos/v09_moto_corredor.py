#!/usr/bin/env python3
"""Vídeo "A moto vinha no corredor, você mudou de faixa e ela bateu: quem paga?".
Pista dupla com trânsito lento; você (conversível vermelho) na direita, a moto (motoboy) no corredor entre as faixas.
Narração: audios/v09_narracao.mp3 (gravada com a pergunta do loop completa; o vídeo corta em "...conta essa:").
Uso: python3 v09_moto_corredor.py [preview]   (TS="1 2 3" escolhe os tempos; SO_AUDIO=1 só mixa o áudio)"""
import os, sys, json, math, subprocess, re
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor"))
import motor
from motor import (ease, lerp, cartao, colar_animado, palavra_grande, rotulo, titulo, palavra_em, alinhar_roteiro,
                   AMARELO, PRETO, BRANCO, VERDE, VERMELHO, AZUL_VIVO, AMARELO_VIVO, F_XBOLD, W, H, FPS)
from PIL import Image, ImageOps

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v09_moto_corredor.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v09_narracao.mp3")
PAL_TODO = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v09_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
_ifim = [i for i, p in enumerate(PAL_TODO) if _n(p[0]) == "essa"][0]           # "...conta essa:" -> o loop corta aqui
PAL = PAL_TODO[:_ifim + 1]
DUR = PAL[-1][2] + 0.12
TMP = os.path.join(AQUI, "_tmp_v09"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "09_moto_corredor.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


M = {
    "mudou": T("mudou"), "bateu": T("bateu."), "quem": T("Quem"), "voce1": T("você", 2), "moto1": T("moto", 2),
    "transito": T("Trânsito"), "voce_ve": T("Você"), "espaco": T("espaço"), "muda": T("muda"), "sem": T("sem"),
    "retro": T("retrovisor."), "amoto": T("moto", 3), "pega": T("pega"), "lama": T("para-lama."),
    "decide": T("Decide"), "voce2": T("você", 5), "moto2": T("moto", 4), "muita": T("Muita"), "nao": T("Não"),
    "artigo": T("artigo"), "vetado": T("vetado,"), "entao": T("Então"), "errou": T("errou."), "antes": T("Antes"),
    "garantir": T("garantir"), "seta": T("seta,"), "grave": T("grave."), "mas": T("Mas"), "velocidade": T("velocidade"),
    "voando": T("voando"), "culpa": T("culpa"), "dividida": T("dividida."), "entao2": T("Então", 2),
    "da": T("dá", 2), "espera": T("espera"), "disser": T("disser"), "conta": T("conta"),
}
M["E"] = next(PAL[i][1] for i in range(len(PAL) - 1) if _n(PAL[i][0]) == "e" and _n(PAL[i + 1][0]) == "se")

VT = 4.0                                            # trânsito lento (m/s)
LD, LE = 1.8, -1.8
CONGELA = 0.5
DIR = [-26, -17, -8.5, 8.5, 17, 26, 35]             # carros da faixa da direita (z relativo)
ESQ = [-36, -24, -12, 12, 24, 36]                   # esquerda: buraco em volta de você (o "espaço")


def trafego(zw):
    return [{"x": LD, "z": z + zw, "yaw": 0} for z in DIR] + [{"x": LE, "z": z + zw, "yaw": 0} for z in ESQ]


def queda(u):
    """moto depois da batida: tomba e escorrega"""
    k = ease(min(1, u / 0.6))
    return {"roll": 1.25 * k, "dz": -2.2 * ease(min(1, u / 0.9)), "dx": -0.9 * k}


def cena_batida(t, t_mud, t_hit, vrel=9.0):
    """você muda de faixa sem olhar; a moto pega o para-lama em t_hit"""
    cx = lerp(LD, 0.35, ease(min(1, max(0, (t - t_mud) / (t_hit - t_mud - 0.15)))))
    mz = -0.6 + vrel * (t_hit - t)
    m = {"x": 0.0, "z": mz, "yaw": 0, "roll": 0}
    yaw_c, fum, tw = 0.25 * math.sin(math.pi * min(1, max(0, (t - t_mud) / (t_hit - t_mud)))), None, t
    if t >= t_hit:
        q = queda(t - t_hit)
        m = {"x": q["dx"], "z": -0.6 + q["dz"], "yaw": 0.3 * q["roll"], "roll": q["roll"]}
        yaw_c = 0.18
        tw = min(t, t_hit + CONGELA)
        fum = {"x": -0.2, "z": -0.3, "k": min(0.5, 0.12 + (t - t_hit) / 1.5)}
    return cx, yaw_c, m, fum, tw


def estado(t):
    car = {"x": LD, "z": 0.0, "yaw": 0, "conv": True, "pisca": None, "on": False, "farol": False}
    moto, fum, tw, tubo, zona = None, None, t, None, None
    if t < M["transito"]:                           # gancho: bate em 3 s
        car["x"], car["yaw"], moto, fum, tw = cena_batida(t, 1.2, M["bateu"])
    elif t < M["decide"]:                           # replay com calma
        if t < M["muda"]:
            moto = {"x": 0.0, "z": -0.6 + 9.0 * (M["lama"] - t), "yaw": 0, "roll": 0}
            if t >= M["espaco"] - 0.1:
                zona = {"x": LE, "z": 0, "w": 3.0, "d": 20, "yaw": 0,
                        "op": 0.35 * ease(min(1, (t - M["espaco"] + 0.1) / 0.4))}
        else:
            car["x"], car["yaw"], moto, fum, tw = cena_batida(t, M["muda"], M["lama"])
        if M["amoto"] - 0.2 <= t < M["lama"]:
            tubo = {"pts": [[0, moto["z"] - 1.0], [0, (moto["z"] - 1.6) / 2], [0, -0.6]], "cor": "#f5b800",
                    "prog": ease((t - M["amoto"] + 0.2) / 0.5), "r": 0.22}
    elif t < M["muita"] or M["entao"] <= t < M["mas"] or M["culpa"] <= t < M["entao2"]:   # batida congelada
        car["x"], car["yaw"], moto, fum, tw = cena_batida(M["lama"] + 2, M["muda"], M["lama"])
        fum = None if t >= M["muita"] else fum
    elif t < M["entao"]:                            # moto no corredor, normal
        moto = {"x": 0.0, "z": 30 - 7.0 * (t - M["muita"]), "yaw": 0, "roll": 0}
        car = None
    elif t < M["culpa"]:                            # voando entre os carros
        moto = {"x": 0.0, "z": 70 - 17.0 * (t - M["mas"]), "yaw": 0, "roll": 0}
        car = None
    elif t < M["E"]:                                # o jeito certo: olha, dá seta, espera passar
        moto = {"x": 0.0, "z": 26 - 9.0 * (t - M["entao2"]), "yaw": 0, "roll": 0}
        if t >= M["da"]:
            car["pisca"], car["on"] = "esq", ((t - M["da"]) * 1.7) % 1 < 0.55
        if moto["z"] < -9:                          # passou: agora sim muda
            k = ease(min(1, (-9 - moto["z"]) / 9.0))
            car["x"] = lerp(LD, LE, k)
            car["yaw"] = 0.25 * math.sin(math.pi * k)
    else:                                           # volta pro gancho (o loop emenda no começo)
        car["x"], car["yaw"], moto, fum, tw = cena_batida(t - DUR, 1.2, M["bateu"])

    zw = -VT * tw
    cam = camera(t, car, moto)
    st = {"mundo": "dupla", "truck": None, "rig": None, "onc": None, "arrow": None, "zona": zona, "xis": None,
          "pick": None, "tri": None, "trucks": {}, "placa": None, "fimFaixa": None,
          "car": None if car is None else {**car, "z": car["z"] + zw},
          "moto": None if moto is None else {**moto, "z": moto["z"] + zw},
          "fum": None if fum is None else {**fum, "z": fum["z"] + zw}, "cars": trafego(zw),
          "tubo": None if tubo is None else {**tubo, "pts": [[x, z + zw] for x, z in tubo["pts"]]},
          "cam": {**cam, "z": cam["z"] + zw, "lz": cam["lz"] + zw}}
    pc = [car["x"], 2.4, car["z"] + zw] if car else [0, -50, 9e3 + zw]
    pm = [moto["x"], 2.4, moto["z"] + zw] if moto else [0, -50, 9e3 + zw]
    st["proj"] = [pc, pm, [LE, 0.4, zw], [0, 1.0, -0.4 + zw]]
    return st


CORTES_CAM = [(0, "tras_alto"), (M["mudou"], "lado"), (M["bateu"], "batida"), (M["quem"], "orbita"),
              (M["transito"], "topo"), (M["espaco"], "lado_alto"), (M["sem"], "retro"), (M["amoto"], "corredor"),
              (M["pega"], "batida"), (M["decide"], "orbita"), (M["muita"], "corredor"), (M["nao"], "topo_corr"),
              (M["artigo"], "lado_moto"), (M["entao"], "tras_alto"), (M["antes"], "batida2"), (M["seta"], "lado_alto"),
              (M["mas"], "corredor"), (M["velocidade"], "frente_moto"), (M["voando"], "lado_moto"),
              (M["culpa"], "topo"), (M["entao2"], "retro"), (M["da"], "tras_alto"), (M["E"], "tras_alto")]
CORTES_CAM.sort(key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["transito"], M["decide"], M["muita"], M["entao"], M["mas"], M["entao2"], M["E"]]


def camera(t, car, moto):
    c0, nome = [(c, n) for c, n in CORTES_CAM if c <= t][-1]
    lt = t - c0
    cx, cz = (car["x"], car["z"]) if car else (LD, 0.0)
    mx, mz = (moto["x"], moto["z"]) if moto else (0.0, 0.0)
    if nome == "tras_alto":
        return {"x": 2.5, "y": 7.5, "z": 17 - 0.4 * lt, "lx": 0.3, "ly": 0.6, "lz": -4}
    if nome == "lado":
        return {"x": LD + 7, "y": 4.0, "z": 9 - 0.5 * lt, "lx": 0, "ly": 0.8, "lz": 0}
    if nome == "batida":
        return {"x": -3.2, "y": 2.6, "z": 5.5 - 0.3 * lt, "lx": 0.2, "ly": 0.8, "lz": -1.2}
    if nome == "batida2":
        return {"x": 3.6, "y": 3.0, "z": -5.5 + 0.3 * lt, "lx": 0, "ly": 0.8, "lz": 0.5}
    if nome == "orbita":
        a = -0.6 + 0.15 * lt
        return {"x": 11 * math.sin(a), "y": 6.5, "z": -0.5 + 11 * math.cos(a), "lx": 0, "ly": 0.6, "lz": -0.5}
    if nome == "topo":
        return {"x": 1.0, "y": 26 - 1.2 * lt, "z": 10, "lx": 0, "ly": 0, "lz": -2}
    if nome == "lado_alto":
        return {"x": 11, "y": 10, "z": 9 - 0.5 * lt, "lx": -0.5, "ly": 0, "lz": -1}
    if nome == "retro":                             # retrovisor esquerdo, olhando pra trás (a imagem é espelhada)
        return {"x": cx - 1.05, "y": 1.3, "z": cz - 0.9, "lx": cx - 1.6, "ly": 1.0, "lz": cz + 20}
    if nome == "corredor":
        return {"x": mx + 0.6, "y": 2.4, "z": mz + 6.5, "lx": mx, "ly": 1.2, "lz": mz - 10}
    if nome == "topo_corr":
        return {"x": 0.5, "y": 18 - lt, "z": mz + 10, "lx": 0, "ly": 0, "lz": mz - 4}
    if nome == "lado_moto":
        return {"x": LD + 6.5, "y": 2.6, "z": mz - 3 + 0.0 * lt, "lx": mx, "ly": 1.0, "lz": mz + 1}
    if nome == "frente_moto":
        return {"x": 0.8, "y": 1.8, "z": mz - 12, "lx": mx, "ly": 1.1, "lz": mz}
    raise ValueError(nome)


# ------------------------------------------------------------------ sobreposições
CARDS = {
    "naoe": cartao(["CORREDOR NÃO É PROIBIDO"], fundo=VERDE, cor_txt=BRANCO, tam=60),
    "veto": cartao(["ART. 56 DO CTB: VETADO EM 1997"], fundo=PRETO, cor_txt=BRANCO, tam=46, pad=22, fonte=F_XBOLD),
    "errou": cartao(["MUDOU SEM OLHAR: ERROU"], fundo=VERMELHO, cor_txt=BRANCO, tam=58),
    "perigo": cartao(["SÓ MUDA SE NÃO TIVER PERIGO"], fundo=BRANCO, cor_txt=PRETO, tam=54),
    "perigo2": cartao(["CTB, ART. 34"], fundo=PRETO, cor_txt=BRANCO, tam=44, pad=22, fonte=F_XBOLD),
    "seta": cartao(["SEM SETA: INFRAÇÃO GRAVE"], fundo=VERMELHO, cor_txt=BRANCO, tam=56),
    "seta2": cartao(["CTB, ART. 196"], fundo=PRETO, cor_txt=BRANCO, tam=44, pad=22, fonte=F_XBOLD),
    "passe": cartao(["CORREDOR NÃO É PASSE LIVRE"], tam=60),
    "parar": cartao(["VELOCIDADE QUE DÊ PRA PARAR"], fundo=BRANCO, cor_txt=PRETO, tam=54),
    "dividida": cartao(["A CULPA PODE SER DIVIDIDA"], tam=58),
    "dica": cartao(["OLHA · DÁ SETA · ESPERA"], fundo=VERDE, cor_txt=BRANCO, tam=62),
}
CORES = {"você": VERMELHO, "moto": AMARELO_VIVO, "corredor": AMARELO_VIVO, "proibido": VERMELHO, "não": VERMELHO,
         "vetado": VERDE, "errou": VERMELHO, "grave": VERMELHO, "dividida": AMARELO_VIVO, "seta": VERDE,
         "retrovisor": VERDE, "espera": VERDE}


_rotulo = rotulo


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


def sobrepor(img, t, proj):
    def rotulo(im, txt, x, y, *a, **k):              # não deixa rótulo trombar com título/cartão
        if 380 < y < 1300 and 60 < x < W - 60:
            _rotulo(im, txt, x, y, *a, **k)
    nome = [(c, n) for c, n in CORTES_CAM if c <= t][-1][1]
    if nome == "retro":                             # retrovisor: imagem espelhada
        img = ImageOps.mirror(img)
        proj = [[W - p[0], p[1], p[2]] for p in proj]
    img, z = punch(img, t)
    pc, pm, pesp, pbat = [(W / 2 + (p[0] - W / 2) * z, H / 2 + (p[1] - H / 2) * z) if p[2] else (-999, -999) for p in proj]
    for t0, dur, alfa in ((M["bateu"], 0.3, 0.7), (M["lama"], 0.3, 0.7), (M["mas"], 0.18, 0.5)):
        if t0 <= t < t0 + dur:
            img = Image.blend(img, Image.new("RGB", img.size, (255, 255, 255)), alfa * (1 - (t - t0) / dur))

    def quem_paga(t0, tv, tm):
        l2 = []
        if t >= tv: l2.append(("VOCÊ", VERMELHO))
        if t >= tm: l2 += [("OU A", BRANCO), ("MOTO?", AMARELO_VIVO)]
        titulo(img, [[("QUEM PAGA?", BRANCO)], l2 or [(" ", BRANCO)]], 130, t - t0, tam=130)

    if nome == "retro":
        titulo(img, [[("RETROVISOR", BRANCO)]], 330, t - [c for c, n in CORTES_CAM if n == "retro" and c <= t][-1], tam=70)

    if t < M["transito"]:
        quem_paga(0, M["voce1"], M["moto1"])
        rotulo(img, "MOTO", pm[0], pm[1] - 50, AMARELO_VIVO, t - 0.3)
        if t >= 0.6:
            rotulo(img, "VOCÊ", pc[0], pc[1] - 50, VERMELHO, t - 0.6)
    elif t < M["decide"]:
        if t >= M["espaco"] and t < M["muda"]:
            rotulo(img, "ESPAÇO", pesp[0], pesp[1] - 40, VERDE, t - M["espaco"], tam=80)
        if M["sem"] <= t < M["amoto"]:
            rotulo(img, "SEM OLHAR!", pm[0], pm[1] - 60, VERMELHO, t - M["sem"], tam=80)
        if M["amoto"] <= t < M["lama"]:
            rotulo(img, "MOTO", pm[0], pm[1] - 50, AMARELO_VIVO, t - M["amoto"], tam=84)
    elif t < M["muita"]:
        quem_paga(M["decide"], M["voce2"], M["moto2"])
        if t >= M["voce2"]:
            rotulo(img, "VOCÊ", pc[0], pc[1] - 50, VERMELHO, t - M["voce2"])
        if t >= M["moto2"]:
            rotulo(img, "MOTO", pm[0], pm[1] - 50, AMARELO_VIVO, t - M["moto2"])
    elif t < M["entao"]:
        if t >= M["nao"]:
            colar_animado(img, CARDS["naoe"], W / 2, 120, t - M["nao"])
        if t >= M["artigo"]:
            colar_animado(img, CARDS["veto"], W / 2, 250, t - M["artigo"])
    elif t < M["mas"]:
        if t < M["antes"]:
            colar_animado(img, CARDS["errou"], W / 2, 120, t - M["entao"])
            rotulo(img, "VOCÊ", pc[0], pc[1] - 50, VERMELHO, t - M["entao"])
        elif t < M["seta"] - 0.1:
            colar_animado(img, CARDS["perigo"], W / 2, 120, t - M["antes"])
            colar_animado(img, CARDS["perigo2"], W / 2, 250, t - M["antes"] - 0.3)
        else:
            colar_animado(img, CARDS["seta"], W / 2, 120, t - M["seta"] + 0.1)
            colar_animado(img, CARDS["seta2"], W / 2, 250, t - M["seta"] - 0.2)
    elif t < M["culpa"]:
        colar_animado(img, CARDS["passe"] if t < M["velocidade"] else CARDS["parar"], W / 2, 120,
                      t - (M["mas"] if t < M["velocidade"] else M["velocidade"]))
        if t >= M["voando"]:
            rotulo(img, "VOANDO", pm[0], pm[1] - 60, AMARELO_VIVO, t - M["voando"], tam=84)
    elif t < M["entao2"]:
        colar_animado(img, CARDS["dividida"], W / 2, 120, t - M["culpa"])
        rotulo(img, "VOCÊ", pc[0], pc[1] - 50, VERMELHO, t - M["culpa"] - 0.2)
        rotulo(img, "MOTO", pm[0], pm[1] - 50, AMARELO_VIVO, t - M["culpa"] - 0.4)
    elif t < M["E"]:
        if t >= M["da"]:
            colar_animado(img, CARDS["dica"], W / 2, 120, t - M["da"])
        if nome != "retro" and t >= M["espera"]:
            rotulo(img, "ESPERA", pc[0], pc[1] - 50, VERDE, t - M["espera"], tam=84)
        elif nome == "retro":
            rotulo(img, "MOTO", pm[0], pm[1] - 50, AMARELO_VIVO, t - M["entao2"] - 0.3)
    else:
        if t >= M["conta"]:
            quem_paga(M["conta"], 99, 99)
        rotulo(img, "MOTO", pm[0], pm[1] - 50, AMARELO_VIVO, t - M["E"])

    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…").replace("...", ""), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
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
    tr.add(M["bateu"] - 0.6, sfx.freada(0.6), 0.6)
    tr.add(M["bateu"], sfx.batida(), 1.5)
    tr.add(M["lama"] - 0.6, sfx.freada(0.6), 0.6)
    tr.add(M["lama"], sfx.batida(), 1.5)
    tr.add(M["bateu"] - 1.0, sfx.buzina_carro(0.3), 0.18)
    tr.add(M["voando"] - 0.3, sfx.whoosh(), 0.35)
    pops = [M["voce1"], M["moto1"], M["espaco"], M["sem"], M["amoto"], M["voce2"], M["moto2"], M["nao"], M["artigo"],
            M["antes"], M["seta"], M["velocidade"], M["voando"], M["culpa"], M["da"], M["espera"]]
    for i, p in enumerate(pops):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.35)
    tr.add(M["entao"], sfx.errado(), 0.45)
    tr.add(M["entao2"], sfx.certo(), 0.4)
    ant = False
    for t, e in zip(ts, estados):
        on = bool(e["car"] and e["car"]["pisca"] and e["car"]["on"])
        if on != ant:
            tr.add(t, sfx.pisca_tic(), 0.3)
        ant = on
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    so = sys.argv[1:] and sys.argv[1] == "preview"
    if so:
        ts = [float(x) for x in os.environ.get("TS", "0.6 2.2 3.3 4.5 7 9 10.5 12.6 13.6 16 19.5 22 24 27 30 33 35 37.5 39.8 41.3 43 45 47 49.2").split()]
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
        cols = 6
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
