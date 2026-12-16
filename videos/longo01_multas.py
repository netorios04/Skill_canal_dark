#!/usr/bin/env python3
"""VÍDEO LONGO 01 (16:9, 1920x1080): "10 coisas que dão multa e quase ninguém sabe".
Estilo v2 (marca/estilo_v2.md). Narração: audios/longo01_narracao.mp3.
Uso: python3 longo01_multas.py preview            (TS="1 2 3" escolhe os tempos; gera _tmp_longo01/contato.png)
     python3 longo01_multas.py parte A B          (renderiza só [A,B) s em _tmp_longo01/parte_A.mp4, sem áudio)
     python3 longo01_multas.py juntar             (junta as partes + áudio -> longo01_10_multas.mp4)"""
import os, sys, json, math, subprocess, re, glob
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor")); sys.path.insert(0, AQUI)
import motor
motor.W, motor.H, motor.S = 1920, 1080, 1
from motor import (ease, lerp, cartao, colar_animado, palavra_grande, titulo, palavra_em, alinhar_roteiro,
                   PRETO, BRANCO, VERDE, VERMELHO, AMARELO_VIVO, AZUL_VIVO, F_BLACK, F_XBOLD, FPS)
import grafico2 as g2, painel
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "longo01_10_multas.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "longo01_narracao.mp3")
PAL = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "longo01_palavras.json"))))
DUR = PAL[-1][2] + 1.2
TMP = os.path.join(AQUI, "_tmp_longo01"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "longo01_10_multas.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())


def T(seq, depois=0.0):
    """início da 1ª ocorrência da sequência de palavras (string) depois de `depois` s"""
    alvo = [_n(x) for x in seq.split()]
    for i in range(len(PAL)):
        if PAL[i][1] < depois:
            continue
        if all(i + k < len(PAL) and _n(PAL[i + k][0]) == a for k, a in enumerate(alvo)):
            return PAL[i][1]
    raise KeyError(seq)


def _cl(x):
    return max(0.0, min(1.0, x))


# ------------------------------------------------------------------ itens (de 10 a 1)
IT = {}
def item(n, inicio, curto, nome, art, grav, pontos, valor, **marcas):
    IT[n] = dict(n=n, t=T(inicio), curto=curto, nome=nome, art=art, grav=grav, pontos=pontos, valor=valor)
    t0 = IT[n]["t"]
    IT[n]["art_t"] = T("artigo", t0)
    IT[n]["inf_t"] = T("infração", t0)
    for k, s in marcas.items():
        IT[n][k] = T(s, t0)

item(10, "Número dez", "CHINELO", "DIRIGIR DE CHINELO", "252", "MÉDIA", 4, "130,16",
     calor="Calor", pedal="Parece inofensivo", escorrega="O chinelo escorrega", hora="na hora que", dica="A dica")
item(9, "Número nove", "BRAÇO PRA FORA", "BRAÇO PRA FORA DA JANELA", "252", "MÉDIA", 4, "130,16",
     so="E não é só", cam_="um caminhão passando")
item(8, "Número oito", "BUZINA", "BUZINAR DE MADRUGADA", "227", "LEVE", 3, "88,38",
     buz="deu aquela buzinada", horas="entre dez da noite", dica="Manda mensagem")
item(7, "Número sete", "POÇA", "MOLHAR O PEDESTRE", "171", "MÉDIA", 4, "130,16",
     passa="e você passa direto", dica="Reduz a velocidade")
item(6, "Número seis", "PANE SECA", "FICAR SEM GASOLINA", "180", "MÉDIA", 4, "130,16",
     morre="e o carro morre", rodovia="E se for numa rodovia")
item(5, "Número cinco", "FONE", "FONE DE OUVIDO DIRIGINDO", "252", "MÉDIA", 4, "130,16",
     para="Você para de ouvir", sirene="sirene de ambulância", moto="até a moto")
item(4, "Número quatro", "PET NO COLO", "CACHORRO NO COLO", "252", "MÉDIA", 4, "130,16",
     nao="Não. O artigo", freada="Numa freada forte", dica="Lugar de pet")
item(3, "Número três", "FAIXA", "PARAR EM CIMA DA FAIXA", "183", "MÉDIA", 4, "130,16",
     ped="E o pedestre", dica="Para antes da linha")
item(2, "Número dois", "MEIO-FIO", "ESTACIONAR LONGE DO MEIO-FIO", "181", "LEVE", 3, "88,38",
     mais="Mais de um metro", guincho="pode ser guinchado")
item(1, "Número um placa", "PLACA SUJA", "PLACA SUJA OU APAGADA", "230", "GRAVÍSSIMA", 7, "293,47",
     resolve="e você resolve com", dica="e você resolve com")
IT[2]["grav2"] = ("GRAVE", 5, "195,23")
M = dict(
    multa=T("multa"), nao_e=T("Não é por correr"), hoje=T("Hoje eu te mostro"), num1=T("número um pode"),
    cta=T("Antes de continuar"), comenta=T("E comenta aqui"),
    recap=T("Recapitulando"), dez_coisas=T("Dez coisas que parecem"), manda=T("Se esse vídeo te ajudou"),
)
ORDEM = [10, 9, 8, 7, 6, 5, 4, 3, 2, 1]
FIM_IT = {n: (IT[ORDEM[i + 1]]["t"] if i + 1 < len(ORDEM) else M["recap"]) for i, n in enumerate(ORDEM)}
FIM_IT[6] = M["cta"]


def item_em(t):
    for n in ORDEM:
        if IT[n]["t"] <= t < FIM_IT[n]:
            return n
    return None


# ------------------------------------------------------------------ estado base / câmeras
def base(mundo, car, **kw):
    st = {"mundo": mundo, "truck": None, "rig": None, "onc": None, "arrow": None, "zona": None, "xis": None, "pick": None,
          "tri": None, "trucks": {}, "placa": None, "fimFaixa": None, "moto": None, "fum": None, "tubo": None,
          "car": car, "peds": [], "freada": None, "cars": [], "look": "v2", "contorno": True, "semaforos": [], "amb": None}
    st.update(kw)
    return st


def CAM(x, y, z, lx, ly, lz, fov=36, **kw):
    return {"x": x, "y": y, "z": z, "lx": lx, "ly": ly, "lz": lz, "fov": fov, **kw}


def cam_nome(nome, c, u=0.0):
    cx, cz = c["x"], c["z"]
    if nome == "tras_alto":
        return CAM(cx - 1.0, 5.5, cz + 11.5, cx, 1.0, cz - 8)
    if nome == "tras":
        return CAM(cx - 0.6, 3.0, cz + 7.5, cx, 1.4, cz - 12, 38)
    if nome == "rosto":
        k = ease(_cl(u / 1.4))
        return CAM(cx - 0.35, 2.3, cz - 3.2 + 0.5 * k, cx - 0.4, 2.0, cz, 34)
    if nome == "frente34":
        return CAM(cx - 4.2, 2.4, cz - 6.5, cx, 1.3, cz, 38)
    if nome == "lado_esq":
        return CAM(cx - 6.5, 2.6, cz + 1.0, cx, 1.3, cz - 1.0, 36)
    if nome == "tras_esq":
        return CAM(cx - 3.4, 3.2, cz + 5.2, cx - 0.2, 1.5, cz - 3.0, 40)
    if nome == "drone":
        a = 0.6 + 0.12 * u
        return CAM(cx - 14 * math.sin(a), 13, cz + 14 * math.cos(a), cx, 0.5, cz - 4, 38)
    if nome == "orbita":
        a = 0.9 + 0.22 * u
        return CAM(cx - 8.5 * math.sin(a), 3.6, cz - 8.5 * math.cos(a) * -1, cx, 1.1, cz, 36)
    if nome == "placa":
        k = ease(_cl(u / 3.0))
        return CAM(cx + 0.05, 0.85, cz + 4.6 - 1.4 * k, cx, 0.62, cz + 2.1, 34)
    raise ValueError(nome)


def pes_cam():
    return CAM(1.05, -60 + 0.75, 0.15, 0.05, -60 + 0.3, -0.5, 46)


CORTES = []          # (t, nome) de toda troca de plano (pra punch + whoosh)
def plano(t0, nome):
    CORTES.append(t0)
    return (t0, nome)


def escolhe(planos, t):
    p = [x for x in planos if x[0] <= t]
    return p[-1] if p else planos[0]


# ------------------------------------------------------------------ cenas
AV_Z0 = 110.0                                     # avenida: o mundo vai de +140 a -240 em z
def carro_av(u, v=11.0, x=1.8, z0=AV_Z0, **kw):
    return {"x": x, "z": z0 - v * u, "conv": True, **kw}


def trafego_av(t, z_ref):
    return [{"x": -1.7, "z": z_ref - 25 - ((t * 9) % 60), "yaw": 0}, {"x": -1.7, "z": z_ref + 30 - ((t * 9) % 60), "yaw": 0}]


# ---- abertura
P_INTRO = [plano(0.0, "tras_alto"), plano(M["nao_e"], "pes"), plano(M["nao_e"] + 1.4, "poca"), plano(M["nao_e"] + 2.7, "cao"),
           plano(M["hoje"] - 0.9, "buzina"), plano(M["hoje"], "drone"), plano(M["num1"], "placa")]
def cena_intro(t):
    t0, nome = escolhe(P_INTRO, t); u = t - t0
    if nome in ("tras_alto", "drone"):
        c = carro_av(t, cara="feliz", bracoFora=0.9, fone=True, cao={"voa": 0, "fase": t})
        return base("av", c, cars=trafego_av(t, c["z"]), cam=cam_nome(nome, c, u))
    if nome == "pes":
        c = carro_av(t)
        return base("av", c, pes={"x": 0.22, "pisaAcel": 0.5 + 0.3 * math.sin(t * 6), "escorrega": ease(_cl(u / 0.8))}, cam=pes_cam())
    if nome == "poca":
        return cena_poca_frame(0.55 + u * 0.6, cam="calcada")
    if nome == "cao":
        c = carro_av(t, cara="susto", cao={"voa": ease(_cl(u / 0.7)), "fase": t})
        return base("av", c, cam=cam_nome("frente34", c, u))
    if nome == "buzina":
        return cena_buzina_frame(u + 1.0)
    c = carro_av(0, z0=40, suja=1.0)
    return base("dupla", c, cam=cam_nome("placa", c, u))


# ---- 10 chinelo
I = IT[10]
P10 = [plano(I["t"], "tras_alto"), plano(I["calor"], "orbita"), plano(I["pedal"] - 0.3, "pes"), plano(I["art_t"], "rosto"),
       plano(I["escorrega"], "pes2"), plano(I["hora"], "frente_freio"), plano(I["inf_t"], "tras_alto2"), plano(I["dica"], "rosto2")]
def cena10(t):
    I = IT[10]
    t0, nome = escolhe(P10, t); u = t - t0; tt = t - I["t"]
    c = carro_av(tt, cara="feliz")
    if nome == "pes":
        return base("av", c, pes={"x": 0.22, "pisaAcel": 0.45 + 0.25 * math.sin(tt * 5)}, cam=pes_cam())
    if nome == "pes2":
        e = ease(_cl(u / 1.1))
        xp = 0.22 + (-0.05 - 0.22) * ease(_cl((u - 0.9) / 0.8))
        return base("av", c, pes={"x": xp, "levanta": 0.35 * ease(_cl((u - 0.9) / 0.6)), "escorrega": e,
                                   "pisaFreio": 0.0}, cam=pes_cam())
    if nome == "frente_freio":                     # carro da frente freia, você não acha o freio
        c = carro_av(u, v=11, z0=AV_Z0 - 180, cara="susto")
        frente = {"x": 1.8, "z": c["z"] - 14 + 9.0 * ease(_cl(u / 2.2)), "yaw": 0, "freio": True}
        return base("av", c, cars=[frente], cam=cam_nome("tras", c, u))
    if nome in ("rosto", "rosto2"):
        return base("av", c, cam=cam_nome("rosto", c, u))
    return base("av", c, cars=trafego_av(t, c["z"]), cam=cam_nome("tras_alto" if nome == "tras_alto2" else nome, c, u))


# ---- 9 braço pra fora (rodovia, caminhão passa colado)
I = IT[9]
VT9 = 22.0
P9 = [plano(I["t"], "tras_esq"), plano(I["t"] + 2.6, "rosto"), plano(I["art_t"], "drone"), plano(I["so"], "tras_esq2"),
      plano(I["cam_"] + 1.2, "rosto2"), plano(I["inf_t"] + 0.0 if I["inf_t"] > I["cam_"] + 4 else I["cam_"] + 3.2, "tras_alto")]
def cena9(t):
    I = IT[9]
    t0, nome = escolhe(P9, t); u = t - t0; tt = t - I["t"]
    z = -VT9 * tt
    tp = I["cam_"] - 0.4                                        # caminhão passando colado
    bf = 1.0 - ease(_cl((t - tp - 0.9) / 0.5))
    cara = "susto" if tp + 0.6 <= t < tp + 3.0 else ("bravo" if t >= tp + 3.0 else "feliz")
    c = {"x": 1.5, "z": z, "conv": True, "bracoFora": bf, "cara": cara}
    zt = z - 14 - (VT9 * 0.55) * 0 + 10.0 * (t - tp) * -1 + 0.0          # ultrapassa de trás pra frente
    truck = {"x": -1.9, "z": z + 26 - 12.0 * (t - tp + 2.2)} if t >= tp - 2.2 else None
    st = base("dupla", c, truck=truck)
    if nome == "tras_esq2":                                          # do lado direito: o caminhão passa colado no braço
        st["cam"] = CAM(c["x"] + 3.2, 3.4, c["z"] + 7.0, c["x"] - 0.8, 1.6, c["z"] - 3.0, 40)
    else:
        st["cam"] = cam_nome({"rosto2": "rosto"}.get(nome, nome), c, u)
    return st


# ---- 8 buzina de madrugada (noite, prédios)
I = IT[8]
def cena_buzina_frame(u, cam="rua"):
    c = {"x": 4.6, "z": -10.0, "conv": True, "farol": True, "cara": "feliz"}
    st = base("av", c, noite=True)
    st["cam"] = (CAM(-4.5, 2.2, 6.0, 4.2, 2.4, -14.0, 40) if cam == "rua" else
                 CAM(c["x"] - 3.2, 2.8, c["z"] + 6.5, c["x"], 1.6, c["z"] - 4.0, 40) if cam == "frente" else
                 CAM(9.5, 1.8, 4.5, 3.8, 3.6, -16.0, 40) if cam == "predio" else cam_nome("rosto", c, u))
    st["proj"] = [[11.5, 7.2, -16.0], [c["x"] - 0.4, 2.15, c["z"] + 0.12]]
    return st

P8 = [plano(I["t"], "rua"), plano(I["buz"] - 0.6, "frente"), plano(I["buz"] + 0.9, "predio"), plano(I["art_t"], "rua2"),
      plano(I["dica"], "frente2")]
def cena8(t):
    I = IT[8]
    t0, nome = escolhe(P8, t); u = t - t0
    st = cena_buzina_frame(u, cam={"rua2": "rua", "frente2": "frente"}.get(nome, nome))
    if nome in ("frente", "frente2"):
        st["car"]["farol"] = False
    if nome == "frente2":
        st["car"]["cara"] = "feliz"
    return st


# ---- 7 poça no pedestre
I = IT[7]
PZ = -30.0
def cena_poca_frame(k, cam="calcada", desvia=False):
    """k = 0..~2: k=1 o carro passa na poça"""
    zc = PZ + 26 - 26 * k
    xc = 4.4 if not desvia else lerp(4.4, 1.8, ease(_cl((k - 0.3) / 0.5)))
    c = {"x": xc, "z": zc, "conv": True, "cara": "feliz"}
    gotas = []
    sp = k - 1.0
    if not desvia and 0 <= sp < 0.9:
        for i in range(16):
            a = (i / 16) * 1.6 - 0.2; vh = 5.5 + (i % 4) * 0.9; tt = sp * 1.1
            gotas.append({"x": 5.1 + math.cos(a) * vh * tt * 0.55, "y": max(0.05, 0.2 + vh * tt * math.sin(0.7 + 0.1 * (i % 3)) - 4.9 * tt * tt),
                          "z": PZ + 0.8 - (i % 5) * 0.35 - 1.2 * tt, "esc": 1.3})
    susto = 1.0 if (not desvia and sp >= 0.05) else 0.0
    ped = {"x": 7.0, "z": PZ - 0.3, "yaw": -math.pi / 2, "anda": 0, "susto": susto}
    st = base("av", c, poca={"x": 5.2, "z": PZ, "rx": 1.1, "rz": 2.4}, gotas=gotas, peds=[ped])
    st["cam"] = (CAM(8.6, 2.3, PZ - 9.5, 5.0, 1.0, PZ + 1.5, 40) if cam == "calcada" else
                 CAM(2.0, 6.5, PZ + 14, 5.0, 0.5, PZ - 2, 38) if cam == "alto" else CAM(7.6, 1.7, PZ - 3.2, 6.9, 1.5, PZ, 40))
    st["proj"] = [[7.0, 2.4, PZ - 0.3]]
    return st

P7 = [plano(I["t"], "alto"), plano(I["passa"] - 1.2, "calcada"), plano(I["passa"] + 1.6, "ped"), plano(I["art_t"], "alto2"),
      plano(I["dica"], "desvia")]
def cena7(t):
    I = IT[7]
    t0, nome = escolhe(P7, t); u = t - t0
    if nome == "alto":
        return cena_poca_frame(0.1 + u * 0.12, cam="alto")
    if nome == "calcada":
        return cena_poca_frame(1.0 + (u - 1.2) * 0.75, cam="calcada")
    if nome == "ped":
        return cena_poca_frame(1.75, cam="ped")
    if nome == "alto2":
        return cena_poca_frame(1.75 + u * 0.05, cam="alto")
    return cena_poca_frame(0.2 + u * 0.32, cam="alto", desvia=True)


# ---- 6 pane seca
I = IT[6]
def cena6(t):
    I = IT[6]
    tt = t - I["t"]
    tm = I["morre"] + 0.4                                         # o carro morre
    if t < I["rodovia"]:
        ps = [plano(I["t"], "tras_alto"), plano(I["t"] + 2.0, "rosto"), plano(tm - 0.2, "drone"), plano(I["art_t"], "tras_alto2"),
              plano(I["inf_t"] + 1.5, "frente34")]
        t0, nome = escolhe(ps, t); u = t - t0
        # posição: anda a 11 m/s, desacelera até parar no meio da avenida
        d = 11 * min(tt, tm - I["t"]) + (11 * 1.6 / 2) * ease(_cl((t - tm) / 1.6)) if t > tm else 11 * tt
        parado = t > tm + 1.6
        c = {"x": 1.8, "z": AV_Z0 - d, "conv": True, "cara": "nervoso" if t > tm else "normal",
             "pisca": "alerta" if parado else None, "on": parado and int(t * 2.4) % 2 == 0}
        atras = [{"x": 1.8, "z": c["z"] + 9 + 3 * (1 - ease(_cl((t - tm) / 2.0))), "yaw": 0, "freio": t > tm},
                 {"x": 1.8, "z": c["z"] + 16, "yaw": 0, "freio": t > tm}]
        st = base("av", c, cars=atras, tri={"x": 1.8, "z": c["z"] + 6.0, "yaw": 0} if t > I["inf_t"] else None)
        st["cam"] = cam_nome({"tras_alto2": "tras_alto"}.get(nome, nome), c, u)
        st["proj"] = [[c["x"] - 0.4, 2.15, c["z"] + 0.12], [1.8, 2.0, c["z"] + 9]]
        return st
    u = t - I["rodovia"]                                          # parado na rodovia, caminhão chegando
    c = {"x": 1.8, "z": -500.0, "conv": True, "cara": "susto", "pisca": "alerta", "on": int(t * 2.4) % 2 == 0}
    truck = {"x": 1.8, "z": c["z"] + 120 - 26 * u, "farol": True}
    if truck["z"] < c["z"] + 14:
        truck["x"] = 1.8 - 3.6 * ease(_cl((c["z"] + 14 - truck["z"]) / 8)); truck["z"] = max(truck["z"], c["z"] - 40)
    st = base("dupla", c, truck=truck)
    st["cam"] = CAM(c["x"] - 2.2, 2.6, c["z"] - 5.5, c["x"], 1.8, c["z"] + 30, 40)
    return st


# ---- chamada pra inscrição
def cena_cta(t):
    u = t - M["cta"]
    c = carro_av(u, v=12, cara="feliz")
    return base("av", c, cars=trafego_av(t, c["z"]), cam=cam_nome("orbita", c, u))


# ---- 5 fone
I = IT[5]
P5 = [plano(I["t"], "rosto"), plano(I["t"] + 3.2, "tras_alto"), plano(I["art_t"], "rosto2"), plano(I["para"], "amb"),
      plano(I["moto"] - 0.2, "moto"), plano(I["moto"] + 2.0, "rosto3")]
def cena5(t):
    I = IT[5]
    t0, nome = escolhe(P5, t); u = t - t0; tt = t - I["t"]
    c = carro_av(tt, v=9, cara="feliz", fone=True)
    st = base("av", c)
    if nome == "amb":
        st["amb"] = {"x": 1.8, "z": c["z"] + 16 - 3 * u, "on": True, "fase": t}
        st["cam"] = CAM(c["x"] + 1.2, 3.2, c["z"] - 7.5, c["x"], 1.6, c["z"] + 12, 40)
    elif nome == "moto":
        st["moto"] = {"x": 0.0, "z": c["z"] + 9 - 13 * u, "yaw": 0, "roll": 0}
        st["cam"] = cam_nome("tras_alto", c, u)
    else:
        st["cam"] = cam_nome({"rosto2": "rosto", "rosto3": "rosto"}.get(nome, nome), c, u)
    st["proj"] = [[c["x"] - 0.4, 2.15, c["z"] + 0.12]]
    return st


# ---- 4 cachorro no colo
I = IT[4]
P4 = [plano(I["t"], "frente34"), plano(I["t"] + 2.4, "rosto"), plano(I["nao"], "orbita"), plano(I["freada"], "lado"),
      plano(I["freada"] + 2.4, "rosto2"), plano(I["inf_t"] if I["inf_t"] < I["freada"] else I["dica"], "banco")]
def cena4(t):
    I = IT[4]
    t0, nome = escolhe(P4, t); u = t - t0; tt = t - I["t"]
    tf = I["freada"] + 0.5
    c = carro_av(tt, v=10, cara="feliz", cao={"voa": 0, "fase": t})
    if t >= tf and nome != "banco":
        c["cao"]["voa"] = min(0.85, ease(_cl((t - tf) / 0.55)) * 0.85); c["cara"] = "susto"
    if nome == "banco":
        c["cao"] = {"banco": True, "voa": 0, "fase": t}; c["cara"] = "feliz"
        return base("av", c, cam=CAM(c["x"] + 3.0, 3.4, c["z"] + 4.0, c["x"] + 0.2, 1.3, c["z"] + 0.6, 38))
    if nome == "lado":
        return base("av", c, cars=[{"x": 1.8, "z": c["z"] - 9, "yaw": 0, "freio": True}],
                    cam=CAM(c["x"] - 5.5, 2.4, c["z"] - 1.5, c["x"], 1.4, c["z"] - 1.0, 38))
    return base("av", c, cam=cam_nome({"rosto2": "rosto"}.get(nome, nome), c, u))


# ---- 3 faixa de pedestre
I = IT[3]
ZF = -40.0
def cena3(t):
    I = IT[3]
    tt = t - I["t"]
    certo = t >= I["dica"]
    zc = -38.4 if not certo else -33.6
    chega = _cl(tt / 2.5) if not certo else 1.0
    c = {"x": 1.8, "z": zc + 22 * (1 - ease(chega)), "conv": True, "freio": True, "cara": "nervoso" if not certo else "feliz"}
    peds = []
    for i in range(4):
        f = ((t - I["t"] + i * 1.7) * 1.3) % 13.0
        x = 7.2 - f
        z = ZF - 0.6 + 0.5 * (i % 2)
        if not certo and -0.2 < x < 3.8:                                        # desvia pela frente do carro (no meio dos carros)
            z = ZF - 1.9 - 0.9 * math.sin(math.pi * _cl((3.8 - x) / 4.0))
        peds.append({"x": x, "z": z, "yaw": math.pi / 2, "anda": 1, "fase": t * 6 + i})
    sem = [{"x": 6.4, "z": ZF + 3.6, "yaw": 0, "cor": "red"}]
    st = base("av", c, peds=peds, semaforos=sem, cars=[{"x": -1.7, "z": -33.8, "yaw": 0, "freio": True}])
    ps = [plano(I["t"], "alto"), plano(I["t"] + 3.0, "lado"), plano(I["art_t"], "drone"), plano(I["ped"], "ped"), plano(I["dica"], "alto2")]
    t0, nome = escolhe(ps, t); u = t - t0
    st["cam"] = (CAM(-3.5, 7.5, ZF + 16, 2.5, 0.2, ZF - 1, 38) if nome in ("alto", "alto2") else
                 CAM(8.5, 2.0, ZF - 5.0, 1.8, 1.0, ZF + 1.5, 40) if nome == "lado" else
                 CAM(-6, 13, ZF + 6, 2.0, 0, ZF - 1, 38) if nome == "drone" else
                 CAM(1.0, 1.7, ZF - 7.5, 2.4, 1.2, ZF - 1.0, 40))
    st["proj"] = [[1.8, 0.06, ZF + 3.2], [1.8, 0.06, c["z"] - 2.15]]
    return st


# ---- 2 meio-fio
I = IT[2]
GUIA = 6.0
def gap2(t):
    I = IT[2]
    if t < I["art_t"] + 1.5:
        return 0.3
    if t < I["mais"]:
        return 0.75
    return 1.25

def cena2(t):
    I = IT[2]
    g = gap2(t)
    c = {"x": GUIA - 0.925 - g, "z": -20.0, "conv": True, "cara": "normal"}
    ps = [plano(I["t"], "drone"), plano(I["t"] + 2.6, "frente"), plano(I["art_t"], "frente2"), plano(I["mais"], "frente3"),
          plano(I["guincho"], "alto")]
    t0, nome = escolhe(ps, t); u = t - t0
    st = base("av", c, cars=[{"x": 4.7, "z": -9.5, "yaw": 0}, {"x": 4.7, "z": -31, "yaw": 0}])
    st["cam"] = (cam_nome("drone", c, u) if nome == "drone" else
                 CAM(c["x"] + 0.6, 6.5, c["z"] - 9.0, c["x"] + 0.6, 0.2, c["z"] - 0.5, 36) if nome == "alto" else
                 CAM(c["x"] + 0.4, 2.2, c["z"] - 7.0, c["x"] + 0.8, 0.6, c["z"], 36))
    st["proj"] = [[c["x"] + 0.93, 0.25, c["z"] - 1.2], [GUIA, 0.25, c["z"] - 1.2]]
    return st


# ---- 1 placa suja
I = IT[1]
def cena1(t):
    I = IT[1]
    tt = t - I["t"]
    limpa = ease(_cl((t - I["resolve"] - 0.4) / 2.2))
    ps = [plano(I["t"], "tras"), plano(I["t"] + 2.2, "placa"), plano(I["art_t"], "drone"), plano(I["inf_t"], "placa2"),
          plano(I["resolve"], "placa3")]
    t0, nome = escolhe(ps, t); u = t - t0
    c = {"x": 1.8, "z": -20 * tt, "conv": True, "suja": 1.0 - limpa, "cara": "feliz"}
    st = base("dupla", c)
    st["cam"] = cam_nome({"placa2": "placa", "placa3": "placa"}.get(nome, nome), c, u)
    return st


# ---- recapitulando + fim
RECAP = ["chinelo", "braço", "buzina", "poça", "pane", "fone", "pet", "parar", "estacionar", "placa"]
RT = []
_d = M["recap"]
for w in RECAP:
    _d = T(w, _d); RT.append(_d); _d += 0.1
def cena_recap(t):
    u = t - M["recap"]
    c = carro_av(u, v=11, cara="feliz", z0=AV_Z0)
    return base("av", c, cars=trafego_av(t, c["z"]), cam=cam_nome("drone", c, u))


def estado(t):
    if t < IT[10]["t"]:
        return cena_intro(t)
    if t >= M["recap"]:
        return cena_recap(t)
    if M["cta"] <= t < IT[5]["t"]:
        return cena_cta(t)
    return {10: cena10, 9: cena9, 8: cena8, 7: cena7, 6: cena6, 5: cena5, 4: cena4, 3: cena3, 2: cena2, 1: cena1}[item_em(t)](t)


CORTES = sorted(set(round(c, 3) for c in CORTES + [IT[n]["t"] for n in ORDEM] + [M["cta"], M["recap"]]))


# ------------------------------------------------------------------ gráficos
COR_GRAV = {"LEVE": (37, 99, 235), "MÉDIA": (234, 88, 12), "GRAVE": (220, 38, 38), "GRAVÍSSIMA": (153, 27, 27)}
CORES = {"multa": VERMELHO, "chinelo": AMARELO_VIVO, "freio": VERMELHO, "média": (251, 146, 60), "leve": (96, 165, 250),
         "grave": VERMELHO, "gravíssima": VERMELHO, "pontos": AMARELO_VIVO, "reais": VERDE, "tênis": VERDE, "braço": AMARELO_VIVO,
         "buzinada": AMARELO_VIVO, "mensagem": VERDE, "poça": AMARELO_VIVO, "desvia": VERDE, "gasolina": AMARELO_VIVO,
         "reserva": VERMELHO, "inscreve": VERMELHO, "fone": AMARELO_VIVO, "cachorro": AMARELO_VIVO, "voando": VERMELHO,
         "trás": VERDE, "faixa": AMARELO_VIVO, "linha": VERDE, "meio-fio": AMARELO_VIVO, "guinchado": VERMELHO,
         "placa": AMARELO_VIVO, "pano": VERDE, "carteira": VERMELHO, "ninguém": VERMELHO, "garagem": AMARELO_VIVO}
_cache = {}
def card(chave, linhas, fundo, cor=BRANCO, tam=44, **kw):
    if chave not in _cache:
        _cache[chave] = cartao(linhas, fundo=fundo, cor_txt=cor, tam=tam, **kw)
    return _cache[chave]


def ranking(img, atual):
    """fita no canto superior direito: 10 9 8 ... 1, o atual em vermelho"""
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(F_BLACK, 26)
    x = W - 46
    for n in [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]:
        r = 27 if n == atual else 20
        passou = n > atual
        cor = VERMELHO if n == atual else ((70, 70, 78) if passou else (255, 255, 255))
        d.ellipse([x - r, 50 - r, x + r, 50 + r], fill=cor, outline=(20, 16, 12), width=4)
        d.text((x, 51), str(n), font=f if n != atual else ImageFont.truetype(F_BLACK, 32), anchor="mm",
               fill=(255, 255, 255) if (n == atual or passou) else (20, 16, 12))
        x -= 2 * r + 12 if n != atual else 2 * r + 14


def ficha(img, it, t):
    """painel à direita: artigo, gravidade (carimbo), pontos, valor"""
    X = W - 260
    if t >= it["art_t"]:
        colar_animado(img, card(f"art{it['n']}", [f"CTB · ART. {it['art']}"], PRETO, tam=40), X, 120, t - it["art_t"])
    grav, pontos, valor = it["grav"], it["pontos"], it["valor"]
    if it["n"] == 2 and t >= it["mais"]:
        grav, pontos, valor = it["grav2"]
    ti = it["inf_t"] if not (it["n"] == 2 and t >= it["mais"]) else it["mais"]
    if t >= ti:
        g2.carimbo(img, [grav], X, 300, t - ti, cor=COR_GRAV[grav], tam=72 if len(grav) < 8 else 56, rot=-8)
    tp = T("pontos", ti) if t >= ti else 9e9
    if t >= tp - 0.05:
        colar_animado(img, card(f"pt{pontos}", [f"{pontos} PONTOS"], BRANCO, PRETO, tam=48), X, 410, t - tp)
    tr = T("reais", ti) if t >= ti else 9e9
    if t >= tr - 0.05:
        colar_animado(img, card(f"rs{valor}", [f"R$ {valor}"], VERDE, tam=52), X, 520, t - tr)


DICAS = {10: "DEIXA UM TÊNIS NO CARRO", 8: "MANDA MENSAGEM", 7: "REDUZ E DESVIA DA POÇA", 4: "PET NO BANCO DE TRÁS",
         3: "PARA ANTES DA LINHA", 1: "UM PANO E UM BALDE D'ÁGUA"}


def titulo_item(img, it, dt):
    # faixa escura atrás do título
    k = ease(_cl(dt / 0.25))
    faixa = Image.new("RGBA", (W, 330), (12, 12, 16, int(150 * k)))
    img.paste(faixa, (0, 300), faixa)
    titulo(img, [[("Nº", BRANCO), (str(it["n"]), VERMELHO)], [(it["nome"], BRANCO)]], 318, dt, tam=170)


def badge(img, it, t):
    dt = t - it["t"] - 2.6
    colar_animado(img, card(f"bd{it['n']}", [f"Nº {it['n']} · {it['curto']}"], VERMELHO, tam=38), 40 + card(f"bd{it['n']}", [f"Nº {it['n']} · {it['curto']}"], VERMELHO, tam=38).width / 2, 26, dt)


def nota_musical(img, x, y, dt, seed=0):
    d = ImageDraw.Draw(img)
    for i in range(3):
        ph = (dt * 0.8 + i / 3 + seed) % 1.0
        nx, ny = x + 70 * i + 30 * math.sin(ph * 6), y - 160 * ph
        a = 1 - ph
        if a <= 0.05:
            continue
        r = 16
        d.ellipse([nx - r, ny - r * 0.75, nx + r, ny + r * 0.75], fill=(30, 30, 30), outline=(255, 255, 255), width=3)
        d.line([nx + r - 2, ny, nx + r - 2, ny - 58], fill=(30, 30, 30), width=7)
        d.line([nx + r - 2, ny - 58, nx + r + 22, ny - 44], fill=(30, 30, 30), width=7)


def gasolina(img, frac, cx, cy, dt):
    """medidor de combustível (meia-lua) com ponteiro"""
    if dt < 0:
        return
    S_ = 360
    lay = Image.new("RGBA", (S_, 230), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([4, 4, S_ - 4, 226], radius=36, fill=(22, 24, 31, 235), outline=(20, 16, 12), width=6)
    c0, r = (S_ / 2, 190), 140
    d.arc([c0[0] - r, c0[1] - r, c0[0] + r, c0[1] + r], 200, 340, fill=(240, 240, 240), width=10)
    d.arc([c0[0] - r, c0[1] - r, c0[0] + r, c0[1] + r], 200, 222, fill=VERMELHO, width=14)
    f = ImageFont.truetype(F_BLACK, 40)
    d.text((40, 120), "E", font=f, fill=VERMELHO); d.text((S_ - 62, 120), "F", font=f, fill=BRANCO)
    a = math.radians(200 + 140 * frac)
    d.line([c0, (c0[0] + (r - 18) * math.cos(a), c0[1] + (r - 18) * math.sin(a))], fill=(255, 196, 0), width=9)
    d.ellipse([c0[0] - 14, c0[1] - 14, c0[0] + 14, c0[1] + 14], fill=(255, 196, 0))
    if frac < 0.12 and int(dt * 3) % 2 == 0:
        d.rounded_rectangle([S_ / 2 - 34, 70, S_ / 2 + 34, 130], radius=10, fill=(255, 140, 0))
        d.text((S_ / 2, 100), "⛽" if False else "!", font=f, fill=PRETO, anchor="mm")
    esc = 1.0 if dt > 0.2 else 0.6 + 0.4 * ease(dt / 0.2)
    lay = lay.resize((int(S_ * esc), int(230 * esc)))
    img.paste(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)), lay)


def botao_inscrever(img, t0, t):
    dt = t - t0
    if dt < 0:
        return
    clicou = dt > 1.6
    larg, alt = 560, 130
    lay = Image.new("RGBA", (larg + 20, alt + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([10, 10, larg + 10, alt + 10], radius=65, fill=(110, 110, 118) if clicou else (204, 0, 0), outline=(20, 16, 12), width=7)
    d.text((larg / 2 + 10, alt / 2 + 12), "INSCRITO ✓" if clicou else "INSCREVA-SE", font=ImageFont.truetype(F_BLACK, 62), fill=BRANCO, anchor="mm")
    esc = (0.6 + 0.4 * ease(_cl(dt / 0.25))) * (0.92 if 1.45 < dt < 1.65 else 1.0)
    lay = lay.resize((int(lay.width * esc), int(lay.height * esc)))
    cx, cy = W / 2, 760
    img.paste(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)), lay)
    # cursor indo até o botão
    k = ease(_cl((dt - 0.5) / 0.9))
    mx, my = lerp(W * 0.8, cx + 120, k), lerp(H * 1.05, cy + 20, k)
    d2 = ImageDraw.Draw(img)
    pts = [(mx, my), (mx, my + 62), (mx + 16, my + 48), (mx + 30, my + 76), (mx + 40, my + 71), (mx + 27, my + 44), (mx + 48, my + 44)]
    d2.polygon(pts, fill=BRANCO, outline=(20, 16, 12), width=5)


def sobrepor(img, t, proj):
    st_it = item_em(t)
    # punch-in nos cortes
    c = max([x for x in CORTES if x <= t], default=-9)
    k = (t - c) / 0.3
    if k < 1:
        z = 1 + 0.05 * (1 - ease(k))
        cw, ch = int(W / z), int(H / z)
        img = img.crop(((W - cw) // 2, (H - ch) // 2, (W - cw) // 2 + cw, (H - ch) // 2 + ch)).resize((W, H), Image.BILINEAR)
    if t < IT[10]["t"]:                                            # abertura
        titulo(img, [[("10 COISAS QUE DÃO", BRANCO), ("MULTA", VERMELHO)], [("E QUASE NINGUÉM SABE", BRANCO)]], 40, 9, tam=104)
        if M["multa"] - 0.1 <= t < M["nao_e"]:
            g2.carimbo(img, ["MULTA?"], W / 2 + 470, 520, t - M["multa"] + 0.1, tam=96)
        if t >= M["num1"]:
            g2.carimbo(img, ["Nº 1 ?"], W / 2 + 430, 640, t - M["num1"] - 0.5, cor=VERMELHO, tam=110)
    elif st_it is not None:
        it = IT[st_it]
        dt = t - it["t"]
        if dt < 2.6:
            titulo_item(img, it, dt)
        else:
            badge(img, it, t)
            ranking(img, st_it)
            ficha(img, it, t)
            n = st_it
            if n in DICAS and t >= it["dica"]:
                colar_animado(img, card("certo", ["O CERTO É:"], VERDE, tam=46), W / 2, 30, t - it["dica"])
                colar_animado(img, card(f"dica{n}", [DICAS[n]], BRANCO, PRETO, tam=50), W / 2, 120, t - it["dica"] - 0.15)
            # extras de cada item
            if n == 10 and it["hora"] + 0.4 <= t < it["inf_t"]:
                g2.balao(img, "CADÊ O FREIO?!", (W * 0.42, H * 0.36), t - it["hora"] - 0.4, lado=1, dy=-140, tam=56)
            if n == 9 and it["cam_"] + 1.2 <= t < it["cam_"] + 3.4 and proj:
                g2.balao(img, "OPA!", proj[0][:2] if proj else (W / 2, H / 2), t - it["cam_"] - 1.35, lado=1, dy=-260)
            if n == 8:
                if it["buz"] - 0.1 <= t < it["buz"] + 1.6:
                    g2.onomatopeia(img, "BIIII!", W * 0.3, H * 0.33, t - it["buz"] + 0.1, dur=1.6, fundo=(255, 255, 255), cor=VERMELHO)
                if it["buz"] + 1.2 <= t < it["art_t"] and proj:
                    g2.balao(img, "SHHHH!", proj[0][:2], t - it["buz"] - 1.2, lado=-1, dy=-120)
                if it["horas"] <= t < it["dica"]:
                    painel.colar(img, painel.relogio("22h–6h", 1.0, cor=VERMELHO), W / 2, 260, t - it["horas"])
            if n == 7:
                tsp = it["passa"] + 0.0
                if tsp <= t < tsp + 0.9:
                    g2.onomatopeia(img, "SPLASH!", W * 0.62, H * 0.38, t - tsp, fundo=(147, 197, 253), cor=(30, 64, 175), dur=0.9)
                if it["passa"] + 1.6 <= t < it["art_t"] and proj:
                    g2.balao(img, "AAAH!", proj[0][:2], t - it["passa"] - 1.6, lado=-1, dy=-200)
            if n == 6:
                tr = T("reserva", it["t"])
                if it["t"] + 2.6 <= t < it["art_t"]:
                    gasolina(img, max(0.02, 0.1 - 0.08 * _cl((t - tr) / 3)), W / 2, 300, t - it["t"] - 2.6)
                if it["morre"] + 0.4 <= t < it["morre"] + 1.3:
                    g2.onomatopeia(img, "PUF!", W * 0.35, H * 0.42, t - it["morre"] - 0.4, fundo=(229, 231, 235), cor=PRETO)
                if it["morre"] + 1.6 <= t < it["art_t"]:
                    g2.onomatopeia(img, "BIIII!", W * 0.7, H * 0.5, (t - it["morre"] - 1.6) % 1.4, fundo=(255, 255, 255), cor=VERMELHO, dur=1.4)
            if n == 5:
                if t < it["para"] and proj and st_it == 5:
                    nota_musical(img, proj[0][0] + 90, proj[0][1] - 60, t)
                if it["para"] <= t < it["moto"] + 2.0:
                    g2.onomatopeia(img, "UÓÓ UÓÓ", W * 0.5, H * 0.3, (t - it["para"]) % 1.2, fundo=(255, 255, 255), cor=VERMELHO, tam=110, dur=1.2)
            if n == 4:
                tf = it["freada"] + 0.5
                if tf <= t < tf + 0.8:
                    g2.onomatopeia(img, "IIHHH!", W * 0.3, H * 0.35, t - tf, dur=0.8)
                if tf + 1.9 <= t < tf + 4.0 and proj:
                    g2.balao(img, "NÃÃO!", (W * 0.47, H * 0.36), t - tf - 1.9, lado=1, dy=-140)
            if n == 2 and len(proj) >= 2 and proj[0][2] and proj[1][2]:
                gp = gap2(t)
                cor = VERDE if gp < 0.5 else ((96, 165, 250) if gp < 1.0 else VERMELHO)
                txt = {0.3: "30 cm", 0.75: "75 cm", 1.25: "1,25 m"}[gp]
                g2.medida(img, proj[0][:2], proj[1][:2], txt, t - it["t"] - 2.6 if gp == 0.3 else (t - (it["art_t"] + 1.5) if gp == 0.75 else t - it["mais"]),
                          cor=cor, lado=-1, tam=72)
                if t >= it["guincho"]:
                    g2.carimbo(img, ["GUINCHO"], W / 2, H * 0.45, t - it["guincho"], cor=VERMELHO, tam=110, rot=-12)
            if n == 3 and proj and t < it["dica"] and t >= it["ped"]:
                g2.balao(img, "COM LICENÇA!", (W * 0.55, H * 0.42), t - it["ped"], lado=-1, dy=-160, tam=52)
            if n == 1 and t >= it["t"] + 2.2 and t < it["resolve"]:
                if t >= it["inf_t"]:
                    pass
    elif M["cta"] <= t < IT[5]["t"]:
        titulo(img, [[("QUAL VOCÊ", BRANCO), ("JÁ FEZ?", VERMELHO)]], 60, t - M["cta"], tam=120)
        botao_inscrever(img, M["cta"] + 1.8, t)
        if t >= M["comenta"]:
            g2.balao(img, "EU JÁ FIZ 3!", (W * 0.78, H * 0.62), t - M["comenta"], lado=-1, dy=-200, tam=60)
    else:                                                         # recap e final
        if t < M["manda"]:
            for i, (n, tw) in enumerate(zip(ORDEM, RT)):
                if t >= tw - 0.05:
                    col, lin = i // 5, i % 5
                    cx = W / 2 - 420 + col * 840
                    colar_animado(img, card(f"rc{n}", [IT[n]["curto"]], BRANCO, PRETO, tam=46, badge=n), cx, 150 + lin * 150, t - tw)
            if t >= M["dez_coisas"]:
                g2.carimbo(img, ["PODE TIRAR", "SUA CARTEIRA"], W / 2, 560, t - T("carteira", M["dez_coisas"]) + 0.1, cor=VERMELHO, tam=70, rot=-6)
        else:
            titulo(img, [[("MANDA PRO AMIGO", BRANCO)], [("QUE FAZ 3 DESSAS", VERMELHO)]], 120, t - M["manda"], tam=120)
            botao_inscrever(img, T("inscreve", M["manda"]) - 1.4, t)
    p, ini = palavra_em(PAL, t)
    if p and not (st_it is not None and t - IT[st_it]["t"] < 2.6):
        palavra_grande(img, p.upper().strip(",.?!:…"), t - ini, y=930, cor=CORES.get(_n(p), BRANCO), tam=108, larg_max=1500)
    # fade final
    if t > DUR - 0.8:
        img = Image.blend(img, Image.new("RGB", img.size, (0, 0, 0)), _cl((t - (DUR - 0.8)) / 0.8))
    return img


# ------------------------------------------------------------------ som
def trilha_sfx(caminho):
    import sfx
    tr = sfx.Trilha(DUR)
    tr.add(0, sfx.estrada(DUR + 1), 0.04)
    for c in CORTES:
        tr.add(c - 0.12, sfx.whoosh(0.25), 0.16)
    for n in ORDEM:
        it = IT[n]
        tr.add(it["t"] - 0.15, sfx.whoosh(), 0.4)
        tr.add(it["art_t"], sfx.pop(820), 0.3)
        tr.add(it["inf_t"], sfx.batida(0.5), 0.45)
        tr.add(T("pontos", it["inf_t"]), sfx.pop(940), 0.3)
        tr.add(T("reais", it["inf_t"]), sfx.pop(1060), 0.3)
        if "dica" in it and n in DICAS:
            tr.add(it["dica"], sfx.certo(), 0.4)
    tr.add(IT[2]["mais"], sfx.batida(0.5), 0.45)
    tr.add(IT[2]["guincho"], sfx.errado(), 0.3)
    tr.add(M["multa"], sfx.batida(0.5), 0.4)
    tr.add(M["num1"] + 0.5, sfx.batida(0.5), 0.4)
    tr.add(IT[10]["escorrega"] + 0.2, sfx.whoosh(0.3), 0.3)
    tr.add(IT[10]["hora"], sfx.freada(1.0), 0.35)
    tr.add(IT[9]["cam_"] - 1.0, sfx.buzina_caminhao(1.2), 0.3)
    tr.add(IT[8]["buz"], sfx.buzina_carro(1.4), 0.45)
    tr.add(IT[7]["passa"], sfx.splash(0.8), 0.6)
    tr.add(IT[6]["morre"] + 0.4, sfx.errado(), 0.3)
    for k in range(4):
        tr.add(IT[6]["morre"] + 1.6 + 1.4 * k, sfx.buzina_carro(0.5), 0.25)
    tr.add(IT[6]["rodovia"] + 1.0, sfx.buzina_caminhao(1.2), 0.35)
    tr.add(IT[5]["para"], sfx.sirene(IT[5]["moto"] + 2.0 - IT[5]["para"]), 0.16)
    tr.add(IT[4]["freada"] + 0.4, sfx.freada(0.9), 0.4)
    tr.add(M["cta"] + 3.4, sfx.clique(), 0.6)
    tr.add(T("inscreve", M["manda"]) + 0.2, sfx.clique(), 0.6)
    for tw in RT:
        tr.add(tw, sfx.pop(880), 0.25)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-14:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.55,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


def render(ts, pasta):
    estados = [estado(t) for t in ts]
    for s in estados:
        s.setdefault("proj", [])
    est = os.path.join(TMP, os.path.basename(pasta) + ".json")
    json.dump(estados, open(est, "w"))
    subprocess.run(["node", os.path.join(MOTOR3D, "render3d.js"), est, pasta, str(W), str(H)], check=True)
    return json.load(open(os.path.join(pasta, "proj.json")))


if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else "tudo"
    print("DUR", round(DUR, 2), {n: round(IT[n]["t"], 2) for n in ORDEM})
    if modo == "preview":
        ts = [float(x) for x in os.environ.get("TS", " ".join(str(x) for x in range(1, int(DUR), 6))).split()]
        pasta = os.path.join(TMP, "fr_prev")
        projs = render(ts, pasta)
        ims = [sobrepor(Image.open(os.path.join(pasta, f"{i+1:06d}.jpg")).convert("RGB"), t, projs[i]).resize((480, 270)) for i, t in enumerate(ts)]
        cols = 5
        sh = Image.new("RGB", (480 * cols, 270 * math.ceil(len(ims) / cols)))
        dr = ImageDraw.Draw(sh)
        for i, (im, t) in enumerate(zip(ims, ts)):
            sh.paste(im, ((i % cols) * 480, (i // cols) * 270)); dr.text(((i % cols) * 480 + 6, (i // cols) * 270 + 4), f"{t:.1f}", fill=(255, 255, 0))
        sh.save(os.path.join(TMP, "contato.png")); print("preview ok"); sys.exit()
    if modo == "audio":
        trilha_sfx(os.path.join(TMP, "sfx.wav")); print("sfx ok"); sys.exit()
    if modo == "parte":
        a, b = float(sys.argv[2]), float(sys.argv[3])
        ts = [i / FPS for i in range(int(round(a * FPS)), int(round(min(b, DUR) * FPS)))]
        pasta = os.path.join(TMP, f"fr_{int(a)}")
        projs = render(ts, pasta)
        out = os.path.join(TMP, f"parte_{int(a):04d}.mp4")
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
               "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", out]
        pp = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for i, t in enumerate(ts):
            pp.stdin.write(sobrepor(Image.open(os.path.join(pasta, f"{i+1:06d}.jpg")).convert("RGB"), t, projs[i]).tobytes())
        pp.stdin.close(); pp.wait()
        subprocess.run(["rm", "-rf", pasta])
        print("OK parte", out); sys.exit()
    if modo == "juntar":
        partes = sorted(glob.glob(os.path.join(TMP, "parte_*.mp4")))
        lst = os.path.join(TMP, "lista.txt")
        open(lst, "w").write("".join(f"file '{p}'\n" for p in partes))
        SFX = os.path.join(TMP, "sfx.wav"); trilha_sfx(SFX)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", AUDIO, "-i", SFX,
                        "-filter_complex", "[1:a]" + MIX.format(s=2) + f",afade=t=out:st={DUR - 0.8:.2f}:d=0.8[a]",
                        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{DUR:.2f}",
                        "-movflags", "+faststart", SAIDA], check=True)
        print("OK", SAIDA)
