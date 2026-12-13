#!/usr/bin/env python3
"""Vídeo "Você foi ultrapassar, o carro da frente acelerou e tinha um caminhão vindo: quem tá errado?".
Rodovia de mão dupla de dia; você (conversível) sai pra ultrapassar o carro branco, ele acelera junto e o caminhão
amarelo vem na contramão. O gancho congela lado a lado, com o caminhão perto.
Narração: audios/v13_narracao.mp3 (o vídeo corta em "...a pergunta fica:", o começo fecha o loop).
Uso: python3 v13_ultrapassagem.py [preview]   (TS="1 2 3" escolhe os tempos; SO_AUDIO=1 só mixa o áudio)"""
import os, sys, json, math, subprocess, re
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor"))
import motor
from motor import (ease, lerp, cartao, colar_animado, palavra_grande, rotulo, titulo, palavra_em, alinhar_roteiro,
                   AMARELO, PRETO, BRANCO, VERDE, VERMELHO, AZUL_VIVO, AMARELO_VIVO, F_XBOLD, W, H, FPS)
from PIL import Image, ImageOps

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v13_ultrapassagem_acelerou.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v13_narracao.mp3")
PAL_TODO = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v13_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
_ifim = [i for i, p in enumerate(PAL_TODO) if _n(p[0]) == "fica"][-1]      # "...a pergunta fica:" -> o loop corta aqui
PAL = PAL_TODO[:_ifim + 1]
DUR = PAL[-1][2] + 0.12
TMP = os.path.join(AQUI, "_tmp_v13"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "13_ultrapassagem_caminhao.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


def T_seq(a, b):
    return next(PAL[i][1] for i in range(len(PAL) - 1) if _n(PAL[i][0]) == a and _n(PAL[i + 1][0]) == b)


M = {
    "acelerou": T("acelerou"), "caminhao": T("caminhão"), "vindo": T("vindo"), "quem": T("Quem"), "estrada": T("Estrada"),
    "seta": T("seta"), "sai": T("sai"), "acelera": T("acelera"), "lado": T("lado"), "acelera2": T("acelera", 2),
    "frente2": T("frente", 2), "contramao": T("contramão"), "decide": T("Decide"), "quem2": T("Quem", 2), "voce_d": T("Você", 3),
    "ele": T("ele"), "ele2": T("Ele", 2), "codigo": T("código"), "manter": T("manter"), "reduzir": T("reduzir"), "mas": T("Mas"),
    "antes": T("Antes"), "espaco": T("espaço"), "se": T("Se"), "perto": T("perto"), "agora": T("agora"), "se2": T("Se", 2),
    "desiste": T("desiste"), "freia": T("Freia"), "batida": T("Batida"), "mata": T("mata"), "entao": T("Então"),
    "duvida": T("dúvida"), "porque": T("Porque"),
}
M["E"] = T_seq("e", "agora")

# ------------------------------------------------------------------ manobra (s = tempo local da ultrapassagem)
LD = 1.8
V = 22.0                                            # 80 km/h, os dois
S1 = 2.6                                            # quando o outro acelera
S_F = 3.4                                           # lado a lado, caminhão perto (congela aqui)
D_F = 42.0                                          # distância do caminhão no congelamento


def gap(s):
    """você atrás do outro (m, + = atrás)"""
    if s <= 0:
        return 12.0
    if s <= S1:
        return 12.0 - 1.25 * s * s
    g1 = 12.0 - 1.25 * S1 * S1
    return max(0.6, g1 - 1.2 * (s - S1))


def zvoce(s):
    return -V * s - (1.25 * s * s if s > 0 else 0.0)


def xvoce(s):
    return lerp(LD, -LD, ease(max(0.0, min(1.0, s))))


def manobra(s, caminhao=True):
    zy = zvoce(s)
    car = {"x": xvoce(s), "z": zy, "conv": True, "yaw": 0.1 * math.sin(math.pi * max(0.0, min(1.0, s))),
           "pisca": "esq" if -1.3 < s < 0.9 else None, "on": int(s * 3.2 + 10) % 2 == 0}
    outro = {"x": LD, "z": zy - gap(s), "yaw": 0}
    tr = {}
    if caminhao:
        zt = zvoce(S_F) - D_F + V * (min(s, S_F) - S_F) - 8.8            # frente do caminhão = origem + 8.8
        tr = {"amarelo": {"x": -LD, "z": zt, "yaw": math.pi, "farol": True}}
    return car, [outro], tr


def mapa(t, pts):
    for (t0, r0), (t1, r1) in zip(pts, pts[1:]):
        if t <= t1:
            return r0 + (r1 - r0) * (t - t0) / (t1 - t0)
    return pts[-1][1]


GANCHO = [(0.0, 1.4), (M["vindo"], S_F), (M["estrada"], S_F + 0.08)]
REPLAY = [(M["estrada"], -3.0), (M["seta"], -1.2), (M["sai"], 0.0), (M["acelera"], 0.9), (M["lado"], 2.3),
          (M["acelera2"], S1 + 0.1), (M["frente2"], 3.15), (M["contramao"], S_F)]


def estado(t):
    zona, tubo, car, cars, tr = None, None, None, [], {}
    if t < M["estrada"]:                                          # gancho
        car, cars, tr = manobra(mapa(t, GANCHO))
    elif t < M["decide"]:                                         # replay da manobra
        car, cars, tr = manobra(mapa(t, REPLAY))
    elif t < M["ele2"]:                                           # congelado
        car, cars, tr = manobra(S_F + 0.08)
    elif t < M["manter"]:                                         # ele acelerou
        s = 2.2 + 1.0 * ease(min(1.0, (t - M["ele2"]) / 3.5))
        car, cars, tr = manobra(s, caminhao=False)
    elif t < M["mas"]:                                            # o certo: ele mantém ou reduz e você completa
        u = t - M["manter"]
        zy = zvoce(2.6) - V * u - 3.0 * u
        g = 3.5 - 6.0 * u
        car = {"x": lerp(-LD, LD, ease(max(0.0, min(1.0, (-g - 6.0) / 4.0)))), "z": zy, "conv": True,
               "pisca": "dir" if -g > 4 else None, "on": int(t * 3.2) % 2 == 0}
        cars = [{"x": LD, "z": zy - g, "yaw": 0, "freio": True}]
    elif t < M["E"]:                                              # antes de sair: espaço livre suficiente
        car, cars, tr = manobra(-0.3)
        zy = car["z"]
        perto = t >= M["se"]
        tr = {"amarelo": {"x": -LD, "z": zy - (95 if perto else 190) - 8.8 * 0, "yaw": math.pi, "farol": True}}
        if t >= M["espaco"] - 0.2:
            tubo = {"pts": [[LD - 0.6, zy - 2], [-LD, zy - 14], [-LD, zy - 120], [-LD, zy - 140]],
                    "cor": "#ef4444" if perto else "#22c55e", "prog": ease(min(1.0, (t - M["espaco"] + 0.2) / 1.4)), "r": 0.4}
    elif t < M["batida"]:                                         # no meio da manobra: desiste
        s = S1 + 0.3
        zy = zvoce(s) - (V + 3.2) * (t - M["E"])
        g0 = gap(s)
        u = max(0.0, t - M["freia"])
        g = g0 + 3.5 * u * u
        car = {"x": lerp(-LD, LD, ease(max(0.0, min(1.0, (g - 5.0) / 4.5)))), "z": zy + (g - g0), "conv": True,
               "freio": u > 0, "pisca": "dir" if u > 0.4 else None, "on": int(t * 3.2) % 2 == 0}
        cars = [{"x": LD, "z": zy - g0, "yaw": 0}]
        dt_ = 270 - 35.0 * (t - M["E"])
        tr = {"amarelo": {"x": -LD, "z": zy - g0 - dt_, "yaw": math.pi, "farol": True}}
    elif t < M["porque"]:                                         # batida de frente mata / na dúvida, não vai
        u = t - M["batida"]
        zy = -400 - V * u
        car = {"x": LD, "z": zy, "conv": True}
        cars = [{"x": LD, "z": zy - 12, "yaw": 0}]
        tr = {"amarelo": {"x": -LD, "z": zy - 160 + 44 * u, "yaw": math.pi, "farol": True}}
    else:                                                         # volta pro gancho
        car, cars, tr = manobra(1.4 + (t - DUR) * (S_F - 1.4) / M["vindo"])
    cam = {"fov": 42, **camera(t, car, cars, tr)}
    st = {"mundo": "estrada", "truck": None, "rig": None, "onc": None, "arrow": None, "zona": zona, "xis": None, "pick": None,
          "tri": None, "trucks": tr, "placa": None, "fimFaixa": None, "moto": None, "fum": None, "tubo": tubo,
          "car": car, "peds": [], "freada": None, "cars": cars, "cam": cam}
    pc = [car["x"], 2.4, car["z"]]
    po = [cars[0]["x"], 2.4, cars[0]["z"]] if cars else [0, -50, 9e3]
    pt = [tr["amarelo"]["x"], 4.6, tr["amarelo"]["z"] + 4] if tr else [0, -50, 9e3]
    st["proj"] = [pc, po, pt]
    return st


CORTES_CAM = sorted([
    (0, "tras"), (M["acelerou"], "lado"), (M["caminhao"], "tras_baixo"), (M["quem"], "alto_lado"),
    (M["estrada"], "drone"), (M["seta"], "tras"), (M["sai"], "tras_alto"), (M["lado"], "lado"), (M["acelera2"], "lado_outro"),
    (M["frente2"], "pov"), (M["contramao"], "caminhoneiro"),
    (M["decide"], "alto_lado"), (M["quem2"], "tras_baixo"),
    (M["ele2"], "lado_outro"), (M["codigo"], "lado"), (M["manter"], "tras_alto"), (M["reduzir"], "lado_outro"),
    (M["mas"], "tras"), (M["antes"], "topo"),
    (M["E"], "tras_alto"), (M["se2"], "lado"), (M["freia"], "tras"), (M["freia"] + 1.0, "drone2"),
    (M["batida"], "drone"), (M["mata"], "caminhoneiro"), (M["entao"], "drone"), (M["duvida"], "tras"),
    (M["porque"], "tras")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["estrada"], M["decide"], M["ele2"], M["mas"], M["E"], M["batida"]]


def camera(t, car, cars, tr):
    c0, nome = [(c, n) for c, n in CORTES_CAM if c <= t][-1]
    lt = t - c0
    cx, cz = car["x"], car["z"]
    ox, oz = (cars[0]["x"], cars[0]["z"]) if cars else (LD, cz - 10)
    tz = tr["amarelo"]["z"] if tr else cz - 120
    mz = (cz + oz) / 2
    if nome == "tras":
        return {"x": 0.3, "y": 4.2, "z": cz + 11, "lx": -0.3, "ly": 1.0, "lz": cz - 30}
    if nome == "tras_alto":
        return {"x": 3.5, "y": 9.0, "z": cz + 16, "lx": -0.5, "ly": 0.5, "lz": cz - 25}
    if nome == "lado":                              # do acostamento, lado a lado
        return {"x": 7.0, "y": 2.4, "z": mz - 4.0, "lx": -0.5, "ly": 1.0, "lz": mz + 1.0}
    if nome == "lado_outro":                        # perto do carro dele, vendo ele acelerar
        return {"x": 5.2, "y": 1.6, "z": oz - 5.5, "lx": ox - 1.0, "ly": 1.1, "lz": oz + 2.0}
    if nome == "frente_baixa":                      # na frente, baixo, na faixa da esquerda: você e o caminhão atrás da câmera
        return {"x": -4.8, "y": 1.6, "z": cz - 15, "lx": -0.2, "ly": 1.3, "lz": cz}
    if nome == "tras_baixo":                        # atrás de você: os dois carros e o caminhão vindo
        return {"x": 0.6, "y": 2.8, "z": cz + 9.5, "lx": -1.2, "ly": 1.6, "lz": cz - 30}
    if nome == "alto_lado":
        return {"x": -6.0 + 0.2 * lt, "y": 16.0, "z": cz + 17, "lx": -0.5, "ly": 0.5, "lz": cz - 14}
    if nome == "orbita":
        a = 2.2 + 0.12 * lt
        return {"x": 13 * math.sin(a), "y": 7.0, "z": mz - 10 + 13 * math.cos(a), "lx": -0.5, "ly": 0.8, "lz": mz - 12}
    if nome == "drone":
        return {"x": -10, "y": 20 - 0.8 * lt, "z": cz + 16, "lx": 1.0, "ly": 0, "lz": cz - 5}
    if nome == "drone2":
        return {"x": 12, "y": 22, "z": cz + 6, "lx": 0, "ly": 0, "lz": cz - 22}
    if nome == "pov":                               # olhar do motorista: caminhão de frente
        return {"x": cx - 0.4, "y": 2.15, "z": cz - 0.3, "lx": cx - 0.2, "ly": 1.6, "lz": cz - 40, "pov": True}
    if nome == "caminhoneiro":                      # da cabine do caminhão, vendo você vindo
        return {"x": -1.2, "y": 3.6, "z": tz + 10.5, "lx": -0.8, "ly": 1.0, "lz": tz + 50}
    if nome == "topo":
        return {"x": 8.0, "y": 70, "z": cz - 45, "lx": 0, "ly": 0, "lz": cz - 70, "fov": 50}
    if nome == "lado_baixo":
        return {"x": 6.5, "y": 1.4, "z": cz - 8, "lx": 0.0, "ly": 1.4, "lz": cz - 30}
    raise ValueError(nome)


# ------------------------------------------------------------------ sobreposições
CARDS = {
    "ele": cartao(["ELE ERROU"], fundo=VERMELHO, cor_txt=BRANCO, tam=64),
    "art30": cartao(["QUEM ESTÁ SENDO ULTRAPASSADO", "NÃO PODE ACELERAR"], fundo=BRANCO, cor_txt=PRETO, tam=50),
    "art30b": cartao(["CTB, ART. 30"], fundo=PRETO, cor_txt=BRANCO, tam=44, pad=22, fonte=F_XBOLD),
    "mantem": cartao(["MANTÉM OU ATÉ REDUZ"], fundo=VERDE, cor_txt=BRANCO, tam=60),
    "voce": cartao(["VOCÊ TAMBÉM ERROU"], fundo=VERMELHO, cor_txt=BRANCO, tam=62),
    "espaco": cartao(["ANTES DE SAIR: ESPAÇO LIVRE", "PRA COMPLETAR A ULTRAPASSAGEM"], fundo=BRANCO, cor_txt=PRETO, tam=48),
    "art29": cartao(["CTB, ART. 29, X"], fundo=PRETO, cor_txt=BRANCO, tam=44, pad=22, fonte=F_XBOLD),
    "perto": cartao(["CAMINHÃO PERTO?", "NÃO ERA HORA DE IR"], fundo=VERMELHO, cor_txt=BRANCO, tam=58),
    "meio": cartao(["E NO MEIO DA MANOBRA?"], fundo=AMARELO, cor_txt=PRETO, tam=58),
    "desiste": cartao(["NÃO DÁ COM SEGURANÇA?", "DESISTE: FREIA E VOLTA"], fundo=VERDE, cor_txt=BRANCO, tam=54),
    "frontal": cartao(["BATIDA DE FRENTE:", "A QUE MAIS MATA NA RODOVIA"], fundo=VERMELHO, cor_txt=BRANCO, tam=54),
    "duvida": cartao(["NA DÚVIDA, NÃO VAI"], fundo=VERDE, cor_txt=BRANCO, tam=64),
}
CORES = {"você": VERMELHO, "ele": AMARELO_VIVO, "acelerou": VERMELHO, "caminhão": AMARELO_VIVO, "errado": VERMELHO, "errou": VERMELHO,
         "acelerar": VERMELHO, "acelera": VERMELHO, "contramão": VERMELHO, "reduzir": VERDE, "espaço": VERDE, "perto": VERMELHO,
         "desiste": VERDE, "freia": VERDE, "mata": VERMELHO, "vai": VERDE}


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


def sobrepor(img, t, proj):
    def rot(txt, p, cor, dt, tam=80, dy=-50):
        x, y = p[0], p[1] + dy
        if 380 < y < 1300 and 60 < x < W - 60:
            _rotulo(img, txt, x, y, cor, dt, tam=tam)

    img, z = punch(img, t)
    P = [(W / 2 + (p[0] - W / 2) * z, H / 2 + (p[1] - H / 2) * z) if p[2] else (-999, -999) for p in proj]
    pc, po, pt = P
    for t0, dur, alfa in ((M["mas"], 0.18, 0.4), (M["batida"], 0.2, 0.5)):
        if t0 <= t < t0 + dur:
            img = Image.blend(img, Image.new("RGB", img.size, (255, 255, 255)), alfa * (1 - (t - t0) / dur))

    def quem(t0, tv=None, te=None):
        l2 = []
        if tv is not None and t >= tv: l2.append(("VOCÊ", VERMELHO))
        if te is not None and t >= te: l2.append(("OU ELE?", AMARELO_VIVO))
        titulo(img, [[("QUEM TÁ ERRADO?", BRANCO)], l2 or [(" ", BRANCO)]], 130, t - t0, tam=112)

    if t < M["estrada"]:
        if t >= M["quem"]:
            quem(M["quem"])
        rot("VOCÊ", pc, VERMELHO, t - 0.1)
        if t >= M["acelerou"]:
            if t < M["caminhao"] or t >= M["quem"]:
                rot("ACELEROU!" if t < M["quem"] else "ELE", po, AMARELO_VIVO, t - (M["acelerou"] if t < M["quem"] else M["quem"]), tam=72)
        if t >= M["caminhao"]:
            rot("CAMINHÃO", pt, AMARELO_VIVO, t - M["caminhao"], tam=74, dy=-20)
    elif t < M["decide"]:
        if M["seta"] <= t < M["acelera"]:
            rot("SETA", pc, AMARELO_VIVO, t - M["seta"], tam=72)
        if M["acelera2"] <= t < M["frente2"]:
            rot("ACELEROU!", po, VERMELHO, t - M["acelera2"], tam=72)
        if t >= M["frente2"]:
            rot("CAMINHÃO", pt, AMARELO_VIVO, t - M["frente2"], tam=74, dy=-20)
    elif t < M["ele2"]:
        if t >= M["quem2"]:
            quem(M["quem2"], M["voce_d"], M["ele"])
        if t >= M["voce_d"]:
            rot("VOCÊ", pc, VERMELHO, t - M["voce_d"])
        if t >= M["ele"]:
            rot("ELE", po, AMARELO_VIVO, t - M["ele"])
    elif t < M["mas"]:
        if t < M["codigo"]:
            colar_animado(img, CARDS["ele"], W / 2, 120, t - M["ele2"])
            rot("ELE", po, AMARELO_VIVO, t - M["ele2"] - 0.2)
        elif t < M["manter"]:
            colar_animado(img, CARDS["art30"], W / 2, 120, t - M["codigo"])
            colar_animado(img, CARDS["art30b"], W / 2, 300, t - M["codigo"] - 0.3)
            rot("ACELEROU!", po, VERMELHO, t - M["codigo"] - 0.4, tam=70)
        else:
            colar_animado(img, CARDS["mantem"], W / 2, 120, t - M["manter"])
    elif t < M["E"]:
        if t < M["antes"]:
            colar_animado(img, CARDS["voce"], W / 2, 120, t - M["mas"])
            rot("VOCÊ", pc, VERMELHO, t - M["mas"] - 0.2)
        elif t < M["se"]:
            colar_animado(img, CARDS["espaco"], W / 2, 120, t - M["antes"])
            colar_animado(img, CARDS["art29"], W / 2, 300, t - M["antes"] - 0.3)
        else:
            colar_animado(img, CARDS["perto"], W / 2, 120, t - M["se"])
        if t >= M["antes"]:
            rot("CAMINHÃO", pt, AMARELO_VIVO, t - M["antes"] - 0.4, tam=70, dy=-30)
            rot("VOCÊ", pc, VERMELHO, t - M["antes"] - 0.2, tam=70)
    elif t < M["batida"]:
        colar_animado(img, CARDS["meio"] if t < M["se2"] else CARDS["desiste"], W / 2, 120, t - (M["E"] if t < M["se2"] else M["se2"]))
        if t >= M["freia"] - 1.2:
            rot("CAMINHÃO", pt, AMARELO_VIVO, t - M["freia"] + 1.2, tam=70, dy=-20)
    elif t < M["porque"]:
        colar_animado(img, CARDS["frontal"] if t < M["entao"] else CARDS["duvida"], W / 2, 120,
                      t - (M["batida"] if t < M["entao"] else M["entao"]))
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
    for tb in (M["caminhao"], M["frente2"], M["mata"]):
        tr.add(tb, sfx.buzina_caminhao(1.2) if hasattr(sfx, "buzina_caminhao") else sfx.buzina_carro(1.0), 0.45)
    tr.add(M["freia"], sfx.freada(0.9), 0.5)
    pops = [M["acelerou"], M["seta"], M["acelera2"], M["voce_d"], M["ele"], M["codigo"], M["antes"], M["se"], M["E"], M["se2"]]
    for i, p in enumerate(pops):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.35)
    tr.add(M["ele2"], sfx.errado(), 0.4)
    tr.add(M["mas"], sfx.errado(), 0.4)
    tr.add(M["manter"], sfx.certo(), 0.4)
    tr.add(M["se2"], sfx.certo(), 0.4)
    tr.add(M["entao"], sfx.certo(), 0.4)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    so = sys.argv[1:] and sys.argv[1] == "preview"
    if so:
        ts = [float(x) for x in os.environ.get("TS", "0.3 1.0 2.2 3.3 4.0 4.8 5.8 7.6 8.5 9.5 10.8 12.2 14.0 15.2 16.5 18.5 20.3 22 24.8 26.5 28 29.5 32 34.5 36.5 38 40 42.0 43.2 44.2 45.5 47 48.8 50.5 51.6").split()]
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
