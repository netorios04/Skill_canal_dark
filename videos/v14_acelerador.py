#!/usr/bin/env python3
"""Vídeo "O acelerador travou a cem por hora. Seu instinto manda desligar a chave. Não desliga.".
Rodovia duplicada de dia (mundo 'dupla'); painéis 2D (painel.py) por cima: velocímetro, chave, câmbio, tapete.
Narração: audios/v14_narracao.mp3 (o vídeo corta em "...um segundo pra lembrar:", o começo fecha o loop).
Uso: python3 v14_acelerador.py [preview]   (TS="1 2 3" escolhe os tempos; SO_AUDIO=1 só mixa o áudio)"""
import os, sys, json, math, subprocess, re
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor"))
import motor
from motor import (ease, lerp, cartao, colar_animado, palavra_grande, rotulo, titulo, palavra_em, alinhar_roteiro,
                   AMARELO, PRETO, BRANCO, VERDE, VERMELHO, AZUL_VIVO, AMARELO_VIVO, F_XBOLD, W, H, FPS)
from PIL import Image, ImageOps

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v14_acelerador_travou.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v14_narracao.mp3")
PAL_TODO = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v14_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
_ifim = [i for i, p in enumerate(PAL_TODO) if _n(p[0]) == "lembrar"][-1]   # "...um segundo pra lembrar:" -> o loop corta aqui
PAL = PAL_TODO[:_ifim + 1]
DUR = PAL[-1][2] + 0.12
TMP = os.path.join(AQUI, "_tmp_v14"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "14_acelerador_travou.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


def T_seq(a, b):
    return next(PAL[i][1] for i in range(len(PAL) - 1) if _n(PAL[i][0]) == a and _n(PAL[i + 1][0]) == b)


M = {
    "travou": T("travou"), "cem": T("cem"), "instinto": T("instinto"), "chave": T("chave"), "nao": T("Não"),
    "pode": T("Pode"), "tapete": T("tapete"), "falha": T("falha"), "carro": T("carro"), "sozinho": T("sozinho"),
    "desespero": T("desespero"), "cortar": T("cortar"), "comenta": T("Comenta"), "desligaria": T("desligaria"),
    "se": T("Se"), "chave2": T("chave", 2), "direcao": T("direção"), "freio": T("freio"), "volante": T("volante"),
    "perde2": T("perde", 2), "certo": T("certo"), "cambio": T("câmbio"), "automatico": T("automático"), "n": T("N"),
    "motor2": T("motor", 2), "mas": T("mas"), "puxar": T("puxar"), "freia": T("freia"), "bombear": T("bombear"),
    "acostamento": T("acostamento"), "so": T("Só"), "parado": T("parado"), "confere": T("confere"),
    "ganchos": T("ganchos"), "nunca": T("nunca"), "porque": T("Porque"),
}
M["ai2"] = T_seq("aí", "freia")
M["E"] = T_seq("e", "confere")

# ------------------------------------------------------------------ cinemática
LE, LD = -1.8, 1.8                                  # faixas (mesmo sentido, mundo 'dupla')
XACOST = LD + 3.6                                   # acostamento largo à direita
V100 = 100 / 3.6


def vel_gancho(r):
    """km/h no gancho: 100 e subindo"""
    return 100 + 4.0 * max(0.0, r - 0.6)


def z_gancho(r):
    u = max(0.0, r - 0.6)
    return -V100 * r - (4.0 / 3.6) * u * u / 2


def integra(t0, t1, vfun, n=200):
    """distância percorrida (m) de t0 a t1 com vfun em km/h"""
    if t1 <= t0:
        return 0.0
    h = (t1 - t0) / n
    return sum(vfun(t0 + (i + 0.5) * h) for i in range(n)) * h / 3.6


def v_sozinho(t):                                   # continua acelerando sozinho: 104 -> 135
    return 104 + 31 * ease(min(1.0, (t - M["pode"]) / (M["comenta"] - M["pode"])))


def v_neutro(t):                                    # ponto morto: perde velocidade devagar
    return 135 - 22 * ease(min(1.0, max(0.0, t - M["n"]) / 4.5))


def v_freia(t):                                     # freia firme e constante até parar
    u = t - M["ai2"]
    return max(0.0, 113 - 28.0 * u)


TRAF0 = [(LD, -30), (LD, -95), (LD, -170), (LE, -240), (LD, -300), (LD, -380), (LD, -460)]


def trafego(t, z_ref):
    """carros mais lentos (80 km/h) na faixa da direita, relativos ao começo do trecho"""
    return [{"x": x, "z": z_ref + z0 - 22.2 * t, "yaw": 0} for x, z0 in TRAF0 if x == LD]


def estado(t):
    car, cars, extra = None, [], {}
    hud = {}
    if t < M["pode"]:                                             # gancho
        z = z_gancho(t)
        car = {"x": LE, "z": z, "conv": True}
        cars = trafego(t, 0)
        hud["kmh"] = vel_gancho(t)
    elif t < M["se"]:                                             # acelerando sozinho
        u = t - M["pode"]
        z = -600 - integra(M["pode"], t, v_sozinho)
        car = {"x": LE, "z": z, "conv": True}
        cars = trafego(u, -600)
        hud["kmh"] = v_sozinho(t)
    elif t < M["certo"]:                                          # E SE DESLIGAR: perde o controle
        u = t - M["se"]
        z = -1500 - integra(M["se"], t, lambda s: 135 - 2.0 * (s - M["se"]))
        ku = max(0.0, t - M["chave2"] - 0.4)
        desv = 0.0
        yaw = 0.0
        if t >= M["perde2"] - 0.3:
            k = ease(min(1.0, (t - M["perde2"] + 0.3) / 1.6))
            desv = 7.5 * k
            yaw = -0.55 * k
        yaw += 0.05 * math.sin(ku * 7.0) * min(1.0, ku / 2.0)
        car = {"x": LE + desv, "z": z, "conv": True, "yaw": yaw}
        cars = trafego(u, -1500 + 120)
        hud["kmh"] = 135 - 2.0 * u
    elif t < M["ai2"]:                                            # ponto morto
        z = -2500 - integra(M["certo"], t, v_neutro)
        car = {"x": LE, "z": z, "conv": True}
        hud["kmh"] = v_neutro(t)
    elif t < M["E"]:                                              # freia firme, acostamento, para
        z = -3500 - integra(M["ai2"], t, v_freia)
        kx = ease(max(0.0, min(1.0, (t - M["ai2"] - 1.4) / 2.4)))
        x = LE + (XACOST - LE) * kx
        parado = v_freia(t) <= 0.01
        car = {"x": x, "z": z, "conv": True, "yaw": -0.12 * math.sin(math.pi * kx), "freio": not parado,
               "pisca": "alerta" if t >= M["acostamento"] else None, "on": int(t * 3.0) % 2 == 0}
        hud["kmh"] = v_freia(t)
    elif t < M["porque"]:                                         # tapete
        car = {"x": XACOST, "z": -3560, "conv": True, "pisca": "alerta", "on": int(t * 3.0) % 2 == 0}
    else:                                                         # volta pro gancho
        r = t - DUR
        car = {"x": LE, "z": z_gancho(r), "conv": True}
        cars = trafego(r, 0)
        hud["kmh"] = vel_gancho(r)
    cam = {"fov": 42, **camera(t, car, cars)}
    st = {"mundo": "dupla", "truck": None, "rig": None, "onc": None, "arrow": None, "zona": None, "xis": None, "pick": None,
          "tri": None, "trucks": {}, "placa": None, "fimFaixa": None, "moto": None, "fum": None, "tubo": None,
          "car": car, "peds": [], "freada": None, "cars": cars, "cam": cam, "hud": hud}
    st["proj"] = [[car["x"], 2.4, car["z"]]]
    return st


CORTES_CAM = sorted([
    (0, "tras"), (M["cem"] - 0.1, "lado"), (M["instinto"], "dentro"), (M["nao"], "frente"),
    (M["pode"], "tras_alto"), (M["falha"] - 0.4, "drone"), (M["carro"], "tras_baixo"), (M["desespero"], "dentro"),
    (M["comenta"], "orbita"),
    (M["se"], "dentro"), (M["direcao"], "lado"), (M["freio"], "tras_baixo"), (M["volante"], "dentro"),
    (M["perde2"] - 0.3, "drone2"),
    (M["certo"], "tras"), (M["cambio"], "dentro"), (M["motor2"], "lado"), (M["mas"], "tras_baixo"),
    (M["ai2"], "tras"), (M["bombear"], "lado"), (M["acostamento"], "drone"),
    (M["so"], "dentro"), (M["parado"], "tras_alto"),
    (M["E"], "pes"), (M["nunca"], "pes"),
    (M["porque"], "tras")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["pode"], M["comenta"], M["se"], M["certo"], M["ai2"], M["E"]]


def camera(t, car, cars):
    c0, nome = [(c, n) for c, n in CORTES_CAM if c <= t][-1]
    lt = t - c0
    cx, cz = car["x"], car["z"]
    if nome == "tras":
        return {"x": cx + 0.8, "y": 3.6, "z": cz + 9.5, "lx": cx + 0.5, "ly": 1.0, "lz": cz - 25}
    if nome == "tras_baixo":
        return {"x": cx - 1.2, "y": 1.2, "z": cz + 5.5, "lx": cx, "ly": 1.0, "lz": cz - 20}
    if nome == "tras_alto":
        return {"x": cx - 6.0, "y": 7.0, "z": cz + 10, "lx": cx, "ly": 0.6, "lz": cz - 2}
    if nome == "lado":                              # rente, de lado, carro passando rápido
        return {"x": cx + 3.2, "y": 1.3, "z": cz - 4.0 + 0.4 * lt, "lx": cx, "ly": 1.0, "lz": cz + 1.0}
    if nome == "frente":
        return {"x": cx + 1.2, "y": 1.8, "z": cz - 9.0, "lx": cx, "ly": 1.2, "lz": cz}
    if nome == "dentro":                            # banco de trás, por cima do ombro: volante e estrada
        return {"x": cx + 0.35, "y": 2.35, "z": cz + 1.6, "lx": cx - 0.4, "ly": 1.4, "lz": cz - 6, "fov": 55}
    if nome == "pes":                               # de cima, no banco do motorista (os painéis contam o resto)
        return {"x": cx - 0.4, "y": 4.0, "z": cz + 2.2, "lx": cx - 0.4, "ly": 1.0, "lz": cz - 1.0, "fov": 48}
    if nome == "drone":
        return {"x": cx - 12, "y": 18 - 0.5 * lt, "z": cz + 16, "lx": cx + 1, "ly": 0, "lz": cz - 6}
    if nome == "drone2":                            # perdendo o controle, visto de cima
        return {"x": LE - 8, "y": 16, "z": cz + 16, "lx": LE + 3, "ly": 0, "lz": cz - 4}
    if nome == "orbita":
        a = 0.6 + 0.2 * lt
        return {"x": cx + 9 * math.sin(a), "y": 4.5, "z": cz + 9 * math.cos(a), "lx": cx, "ly": 1.0, "lz": cz}
    raise ValueError(nome)


# ------------------------------------------------------------------ sobreposições
CARDS = {
    "tapete": cartao(["TAPETE SOLTO NO PEDAL"], fundo=BRANCO, cor_txt=PRETO, tam=56),
    "falha": cartao(["OU UMA FALHA"], fundo=BRANCO, cor_txt=PRETO, tam=56),
    "desliga": cartao(["SE DESLIGAR A CHAVE ANDANDO:"], fundo=VERMELHO, cor_txt=BRANCO, tam=50),
    "dir": cartao(["DIREÇÃO DURA"], fundo=PRETO, cor_txt=BRANCO, tam=54, pad=26, fonte=F_XBOLD),
    "freio": cartao(["FREIO SEM FORÇA"], fundo=PRETO, cor_txt=BRANCO, tam=54, pad=26, fonte=F_XBOLD),
    "vol": cartao(["VOLANTE PODE TRAVAR"], fundo=PRETO, cor_txt=BRANCO, tam=54, pad=26, fonte=F_XBOLD),
    "controle": cartao(["PERDEU O CONTROLE"], fundo=VERMELHO, cor_txt=BRANCO, tam=64),
    "neutro": cartao(["CÂMBIO NO PONTO MORTO"], fundo=VERDE, cor_txt=BRANCO, tam=58),
    "auto": cartao(["AUTOMÁTICO: POSIÇÃO N"], fundo=PRETO, cor_txt=BRANCO, tam=46, pad=24, fonte=F_XBOLD),
    "ronca": cartao(["RONCA ALTO, MAS PARA DE PUXAR"], fundo=BRANCO, cor_txt=PRETO, tam=48),
    "freia": cartao(["FREIA FIRME, SEM BOMBEAR"], fundo=VERDE, cor_txt=BRANCO, tam=54),
    "acost": cartao(["E VAI PRO ACOSTAMENTO"], fundo=VERDE, cor_txt=BRANCO, tam=54),
    "so": cartao(["SÓ DESLIGA PARADO"], fundo=VERDE, cor_txt=BRANCO, tam=62),
    "ganchos": cartao(["TAPETE PRESO NOS GANCHOS"], fundo=VERDE, cor_txt=BRANCO, tam=54),
    "dois": cartao(["NUNCA UM EM CIMA DO OUTRO"], fundo=VERMELHO, cor_txt=BRANCO, tam=52),
}
CORES = {"cem": VERMELHO, "desligar": VERMELHO, "chave": AMARELO_VIVO, "não": VERMELHO, "desliga": VERMELHO, "tapete": AMARELO_VIVO,
         "sozinho": VERMELHO, "desespero": VERMELHO, "desligaria": AMARELO_VIVO, "dura": VERMELHO, "força": VERMELHO, "trava": VERMELHO,
         "controle": VERMELHO, "câmbio": VERDE, "morto": VERDE, "n": VERDE, "roncar": AMARELO_VIVO, "freia": VERDE, "firme": VERDE,
         "acostamento": VERDE, "parado": VERDE, "ganchos": VERDE, "nunca": VERMELHO, "certo": VERDE}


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

TOPO_P = 850                                        # topo dos painéis (acima da palavra gigante)


def sobrepor(img, t, proj):
    def rot(txt, p, cor, dt, tam=80, dy=-50):
        x, y = p[0], p[1] + dy
        if 380 < y < 1300 and 60 < x < W - 60:
            _rotulo(img, txt, x, y, cor, dt, tam=tam)

    img, z = punch(img, t)
    kmh = estado(t)["hud"].get("kmh", 0)
    for t0, dur, alfa in ((M["nao"], 0.15, 0.35), (M["perde2"] - 0.3, 0.2, 0.4)):
        if t0 <= t < t0 + dur:
            img = Image.blend(img, Image.new("RGB", img.size, (255, 255, 255)), alfa * (1 - (t - t0) / dur))

    def tit(linhas, t0, tam=120):
        titulo(img, linhas, 130, t - t0, tam=tam)

    if t < M["pode"]:
        if t < M["instinto"]:
            tit([[("ACELERADOR", BRANCO)], [("TRAVOU!", VERMELHO)]], 0.0)
            if t >= M["travou"]:
                painel.colar(img, painel.velocimetro(kmh), W / 2, TOPO_P, t - M["travou"])
        else:
            if t < M["nao"]:
                tit([[("DESLIGAR", AMARELO_VIVO)], [("A CHAVE?", AMARELO_VIVO)]], M["instinto"])
            else:
                tit([[("NÃO", VERMELHO)], [("DESLIGA!", VERMELHO)]], M["nao"])
            giro = 0.35 * ease(min(1.0, max(0.0, t - M["desligar"] if "desligar" in M else t - M["chave"] + 0.6) / 0.5))
            painel.colar(img, painel.chave(giro=giro, xis=t >= M["nao"]), W / 2, TOPO_P, t - M["instinto"])
    elif t < M["comenta"]:
        if t < M["falha"]:
            colar_animado(img, CARDS["tapete"], W / 2, 120, t - M["tapete"] + 0.2)
            painel.colar(img, painel.tapete("solto", ease(min(1.0, (t - M["tapete"]) / 0.8))), W / 2, TOPO_P, t - M["tapete"] + 0.2)
        elif t < M["carro"]:
            colar_animado(img, CARDS["falha"], W / 2, 120, t - M["falha"])
        elif t < M["desespero"]:
            tit([[("ACELERANDO", BRANCO)], [("SOZINHO", VERMELHO)]], M["carro"], tam=110)
            painel.colar(img, painel.velocimetro(kmh), W / 2, TOPO_P, t - M["carro"])
        else:
            tit([[("CORTAR", AMARELO_VIVO)], [("O MOTOR?", AMARELO_VIVO)]], M["desespero"], tam=110)
            giro = 0.25 + 0.2 * math.sin((t - M["desespero"]) * 14)
            painel.colar(img, painel.chave(giro=giro), W / 2, TOPO_P, t - M["desespero"])
    elif t < M["se"]:
        tit([[("VOCÊ", BRANCO)], [("DESLIGARIA?", AMARELO_VIVO)]], M["comenta"])
    elif t < M["certo"]:
        if t < M["perde2"] - 0.3:
            colar_animado(img, CARDS["desliga"], W / 2, 120, t - M["se"])
            for nome, t0, y in (("dir", M["direcao"], 270), ("freio", M["freio"], 395), ("vol", M["volante"], 520)):
                if t >= t0:
                    colar_animado(img, CARDS[nome], W / 2, y, t - t0)
            if t < M["direcao"]:
                giro = ease(min(1.0, max(0.0, t - M["chave2"]) / 0.5))
                painel.colar(img, painel.chave(giro=giro), W / 2, TOPO_P, t - M["se"])
        else:
            colar_animado(img, CARDS["controle"], W / 2, 120, t - M["perde2"] + 0.3)
    elif t < M["ai2"]:
        colar_animado(img, CARDS["neutro"], W / 2, 120, t - M["certo"])
        if t >= M["automatico"]:
            colar_animado(img, CARDS["auto"], W / 2, 270, t - M["automatico"])
        if M["cambio"] <= t < M["motor2"]:
            sel = "N" if t >= M["cambio"] + 0.6 else "D"
            painel.colar(img, painel.cambio(sel), W / 2, TOPO_P - 80, t - M["cambio"])
        elif t >= M["motor2"]:
            if t < M["mas"]:
                rpm = 3000 + 3800 * ease(min(1.0, (t - M["motor2"]) / 0.6))
                painel.colar(img, painel.velocimetro(rpm, maximo=8000, rotulo="RPM", alerta=6000, escala=1000), W / 2, TOPO_P, t - M["motor2"])
            else:
                colar_animado(img, CARDS["ronca"], W / 2, 400, t - M["mas"])
                painel.colar(img, painel.velocimetro(kmh), W / 2, TOPO_P, t - M["mas"])
    elif t < M["E"]:
        if t < M["acostamento"]:
            colar_animado(img, CARDS["freia"], W / 2, 120, t - M["ai2"])
            painel.colar(img, painel.velocimetro(kmh), W / 2, TOPO_P, t - M["ai2"])
        elif t < M["so"]:
            colar_animado(img, CARDS["acost"], W / 2, 120, t - M["acostamento"])
        else:
            colar_animado(img, CARDS["so"], W / 2, 120, t - M["so"])
            giro = ease(min(1.0, max(0.0, t - M["parado"]) / 0.5))
            painel.colar(img, painel.chave(giro=giro, ok=t >= M["parado"] + 0.5), W / 2, TOPO_P, t - M["so"])
    elif t < M["porque"]:
        if t < M["nunca"]:
            colar_animado(img, CARDS["ganchos"], W / 2, 120, t - M["E"])
            painel.colar(img, painel.tapete("preso"), W / 2, TOPO_P, t - M["E"])
        else:
            colar_animado(img, CARDS["dois"], W / 2, 120, t - M["nunca"])
            painel.colar(img, painel.tapete("dois", ease(min(1.0, (t - M["nunca"]) / 0.6))), W / 2, TOPO_P, t - M["nunca"])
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
    tr.add(0, sfx.motor_ronco(M["pode"], 70, 95), 0.25)
    tr.add(M["pode"], sfx.motor_ronco(M["comenta"] - M["pode"], 95, 125), 0.25)
    tr.add(M["motor2"], sfx.motor_ronco(1.5, 90, 190), 0.5)       # ronca alto em ponto morto
    tr.add(DUR - 1.2, sfx.motor_ronco(1.25, 66, 70), 0.2)
    for c in (M["chave"] - 0.4, M["chave2"], M["cambio"] + 0.6, M["parado"]):
        tr.add(c, sfx.clique(), 0.6)
    tr.add(M["ai2"], sfx.freada(3.6), 0.25)
    tr.add(M["nao"], sfx.errado(), 0.4)
    tr.add(M["perde2"] - 0.3, sfx.freada(1.4), 0.5)
    tr.add(M["perde2"] - 0.3, sfx.errado(), 0.35)
    for c in (M["certo"], M["parado"] + 0.5, M["ganchos"]):
        tr.add(c, sfx.certo(), 0.4)
    tr.add(M["nunca"], sfx.errado(), 0.35)
    pops = [M["tapete"], M["falha"], M["se"], M["direcao"], M["freio"], M["volante"], M["automatico"], M["mas"], M["ai2"],
            M["acostamento"], M["so"], M["E"]]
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
        ts = [float(x) for x in os.environ.get("TS", "0.3 1.2 2.0 3.0 3.9 4.8 5.8 7.0 8.5 9.8 11 12.5 14 15 16.5 17.5 18.8 20 21.5 23 24.5 25.8 26.8 28.2 29.5 30.6 31.9 33.4 34.5 35.5 36.6 37.5 39.2 40.5 42 43.5 44.8 46 47.5 48.4").split()]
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
