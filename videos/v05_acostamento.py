#!/usr/bin/env python3
"""Vídeo 5: "Você vai pelo acostamento e a carreta te pega: quem paga?"
Modelo dos hits: gancho = título com a batida já na tela, personagens por cor, "decide você", virada,
dado com número, regra do CTB e final em loop. Legenda de uma palavra gigante + rótulos nos veículos.
Narração: audios/v05_narracao.mp3 (ElevenLabs) se existir; senão o rascunho com voz Piper.
Uso: python3 v05_acostamento.py [preview]"""
import os, sys, json, math, subprocess, re
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor"))
import motor
from motor import (ease, lerp, cartao, colar_animado, escurecer, palavra_grande, rotulo, titulo, palavra_em,
                   alinhar_roteiro, AMARELO, PRETO, BRANCO, VERDE, VERMELHO, AZUL_VIVO, AMARELO_VIVO, F_XBOLD, W, H, FPS)
from PIL import Image

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v05_acostamento.txt")).read()
FINAL = os.path.join(RAIZ, "audios", "v05_narracao.mp3")
if os.path.exists(FINAL):
    AUDIO, PAL_JSON = FINAL, os.path.join(RAIZ, "audios", "v05_palavras.json")
else:
    AUDIO, PAL_JSON = os.path.join(RAIZ, "audios", "v05_rascunho_piper.mp3"), os.path.join(RAIZ, "audios", "v05_rascunho_palavras.json")
PAL = alinhar_roteiro(ROTEIRO, json.load(open(PAL_JSON)))
TMP = os.path.join(AQUI, "_tmp_v05"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "05_acostamento_quem_paga.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")
DUR = PAL[-1][2] + 0.3          # termina cortando a última palavra -> o vídeo emenda no começo (loop)

_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())


def T(palavra, n=1, fim=False):
    """tempo da n-ésima ocorrência de uma palavra do roteiro"""
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


# ------------------------------------------------------------------ marcos (da narração)
M = {
    "pega": T("pega", fim=True) - 0.05,
    "faz": T("Faz"), "pisca": T("farol,"), "buzina": T("buzina"), "avanca": T("ganha"),
    "ai": T("Aí"), "caminhonete": T("caminhonete"), "pista_fim": T("pista", 1, fim=True),
    "decide": T("Decide"), "quem2": T("Quem", 2), "verm3": T("vermelho", 3), "acost3": T("Acostamento", 3),
    "gravissima": T("gravíssima"), "carretas2": next(PAL[i][1] for i in range(len(PAL) - 1) if _n(PAL[i][0]) == "e" and PAL[i + 1][0] == "as"), "noventa": T("noventa"), "oitenta": T("oitenta"),
    "vinte": T("vinte"), "tres1": T("três", 1), "amarelo3": T("amarelo", 3), "mas": T("Mas"), "entao": T("Então"),
    "distancia": T("distância,"),
}

VT = 20.0                        # velocidade das carretas (m/s)
LD, LE, ACX = 1.8, -1.8, 5.3     # faixa direita, esquerda, acostamento
IMPACTO_ANCORA = M["pista_fim"] + 0.1
CONGELA = 0.6                    # segundos de movimento depois da batida, depois congela


def seq_batida(u):
    """u = tempo desde a batida. Posições relativas à carreta amarela (origem z=0, frente em -8.8)."""
    uu = min(u, CONGELA)
    if uu < -1.1:            # vindo pelo acostamento, mais rápido que as carretas
        k = min(1, max(0, (uu + 3.7) / 2.6))
        cz, cx, yaw = lerp(8, -13.5, k), ACX, 0.0
    elif uu < 0:             # é obrigado a voltar pra pista: freia e entra na frente do amarelo
        k = (uu + 1.1) / 1.1
        cz, cx, yaw = lerp(-13.5, -10.95, ease(k)), lerp(ACX, 2.6, ease(k)), 0.2 * math.sin(math.pi * k)
    else:                    # batida: empurrado pra frente e gira
        k = ease(uu / CONGELA)
        cz, cx, yaw = -10.95 - 3.2 * k, 2.6 + 0.9 * k, -0.95 * k
    pz = -42 + VT * (min(uu, 0) + 1.1)             # caminhonete parada no acostamento (6 m à frente na batida)
    st = {"car": {"x": cx, "z": cz, "yaw": yaw, "conv": True, "pisca": "esq" if -1.6 < uu < 0 else None, "on": (uu * 1.7) % 1 < 0.55},
          "pick": {"x": ACX + 0.1, "z": pz, "pisca": "alerta", "on": (u * 1.7) % 1 < 0.55},
          "tri": {"x": ACX, "z": pz + 12}, "az_z": -1.5}
    if u >= 0:
        st["fum"] = {"x": 2.2, "z": -9.2, "k": min(0.55, 0.15 + uu / 1.4)}
    return st, uu


# cortes de câmera (algo novo na tela a cada ~2-3 s): (início, câmera relativa às carretas)
CORTES_CAM = [
    (T("preso"),   {"x": 2.6, "y": 3.4, "z": 30, "lx": 0.4, "ly": 2.6, "lz": 0}),       # baixo, atrás do carro: o paredão
    (T("nenhuma"), {"x": 13, "y": 9, "z": -24, "lx": 0, "ly": 1, "lz": 6}),             # pela frente: lado a lado
    (M["pisca"],   {"x": 4.2, "y": 5, "z": 31, "lx": 1.2, "ly": 1.5, "lz": 12}),        # farol / buzina
    (M["avanca"],  {"x": 0.5, "y": 15, "z": -22, "lx": 0, "ly": 0, "lz": -7}),         # o azul ganha um palmo
    (M["quem2"],   {"x": 9, "y": 6, "z": -5, "lx": 3.2, "ly": 1, "lz": -14}),           # close no vermelho
    (M["acost3"],  {"x": 12, "y": 13, "z": 15, "lx": 4, "ly": 0, "lz": -6}),            # o acostamento com o X
    (M["gravissima"], {"x": 10, "y": 10, "z": 2, "lx": 3, "ly": 0.5, "lz": -14}),    # por trás, à direita
    (T("dupla,"),  {"x": 2.5, "y": 30, "z": 9, "lx": 0, "ly": 0, "lz": -1}),            # de cima: as duas faixas
    (M["noventa"], {"x": 11, "y": 17, "z": 20, "lx": 0, "ly": 1, "lz": -4}),           # de lado: 90 x 89
    (M["vinte"],   {"x": 6, "y": 5, "z": -27, "lx": 0, "ly": 2, "lz": -8}),             # de frente: o azul se arrastando
    (M["tres1"] - 0.3, {"x": 10, "y": 22, "z": 30, "lx": 0, "ly": 0, "lz": -5}),        # aberto: três minutos
    (M["mas"],     {"x": 10, "y": 12, "z": 20, "lx": 4, "ly": 0, "lz": -4}),            # o acostamento com o X
    (T("nem"),     {"x": 3, "y": 3.2, "z": 46, "lx": 1.2, "ly": 2, "lz": 14}),          # atrás do carro, com distância
]
# trocas de cena "naturais" também contam como corte (som de whoosh + punch-in)
CORTES = sorted([c for c, _ in CORTES_CAM] + [M["faz"], M["decide"], M["carretas2"], M["amarelo3"], M["entao"]])
# cada corte vale até a próxima troca de cena
_FIM_CENA = sorted([M["faz"], M["ai"], M["decide"], M["carretas2"], M["amarelo3"], M["entao"], 999])


def cam_corte(t, cam):
    ativo = None
    for c, cc in CORTES_CAM:
        if t >= c and t < next(f for f in _FIM_CENA if f > c):
            ativo = (c, cc)
    if not ativo:
        return cam
    lt = t - ativo[0]
    cc = dict(ativo[1])
    cc["z"] -= 0.35 * lt                               # leve movimento pra câmera não ficar morta
    return cc


def estado(t):
    """estado da cena em coordenadas relativas -> mundo"""
    az_z, am_z = -1.5, 0.0
    car, pick, tri, fum, xis, tubo = None, None, None, None, None, None
    farol = False
    if t < M["faz"]:                                    # GANCHO: a batida já na tela
        b, uu = seq_batida(t - (M["pega"] + 0.05))
        car, pick, tri, fum = b["car"], b["pick"], b["tri"], b.get("fum")
        tw = min(t, M["pega"] + 0.05 + CONGELA)
        cam = {"x": 6.5, "y": 15, "z": 11, "lx": 1.6, "ly": 0, "lz": -12}
        k = max(0, t - (M["pega"] + 0.05 + CONGELA)) / (M["faz"] - M["pega"])
        cam["x"] += 2.5 * k; cam["y"] += 1.5 * k
    elif t < M["ai"]:                                   # 2 minutos antes: atrás das duas carretas
        tw = t
        lt = t - M["faz"]
        az_z = -1.5 - 0.6 * ease((t - M["avanca"]) / 1.2) if t > M["avanca"] else -1.5
        car = {"x": LD, "z": 21, "yaw": 0, "conv": True, "pisca": None, "on": False}
        dtp = t - M["pisca"]
        farol = 0 < dtp < 1.0 and (dtp * 3.4) % 1 < 0.55
        car["farol"] = farol
        cam = {"x": 5 + 0.4 * lt, "y": 12, "z": 38 - 0.3 * lt, "lx": 0.8, "ly": 0, "lz": 12}
    elif t < M["decide"]:                               # vai pelo acostamento e é obrigado a voltar
        tw = min(t, IMPACTO_ANCORA + CONGELA)
        u = t - IMPACTO_ANCORA
        b, uu = seq_batida(u)
        pick, tri, fum = b["pick"], b["tri"], b.get("fum")
        car = b["car"]
        if u < -3.7:                                     # saindo pro acostamento
            k = ease((t - M["ai"]) / max(0.5, (IMPACTO_ANCORA - 3.7) - M["ai"]))
            car = {"x": lerp(LD, ACX, k), "z": lerp(21, 8, k), "yaw": -0.15 * math.sin(math.pi * k), "conv": True,
                   "pisca": "dir", "on": (t * 1.7) % 1 < 0.55}
        cid = {"x": 5, "y": 12, "z": 38, "lx": 0.8, "ly": 0, "lz": 12}
        cb = {"x": 6.5, "y": 15, "z": 11, "lx": 1.6, "ly": 0, "lz": lerp(-20, -12, ease((t - (IMPACTO_ANCORA - 1.5)) / 1.2))}
        cb["z"] = max(11, car["z"] + 12)                 # acompanha o carro enquanto ele sai pro acostamento
        cb["lz"] = max(cb["lz"], car["z"] - 8)
        k = ease((t - M["ai"]) / 1.6)
        cam = {kk: lerp(cid[kk], cb[kk], k) for kk in cid}
    elif t < M["carretas2"]:                            # DECIDE + resposta: cena congelada
        b, uu = seq_batida(99)
        car, pick, tri, fum = b["car"], b["pick"], b["tri"], b["fum"]
        tw = IMPACTO_ANCORA + CONGELA
        k = (t - M["decide"]) / (M["carretas2"] - M["decide"])
        cam = {"x": 6.5 + 3 * k, "y": 15 - 3 * k, "z": 11 - 3 * k, "lx": 1.6, "ly": 0, "lz": -12}
        if t > M["acost3"]:
            xis = {"x": ACX, "y": 2.6, "z": b["pick"]["z"] + 22, "esc": 0.55 * ease((t - M["acost3"]) / 0.3)}
    elif t < M["amarelo3"]:                             # por que as carretas demoram: 90 x 89
        tw = t
        lt = t - M["carretas2"]
        az_z = -1.5 - 0.28 * lt * 4                      # (acelerado 4x pra dar pra ver)
        cam = {"x": 13, "y": 15, "z": 16 - 0.5 * lt, "lx": 0, "ly": 1.5, "lz": -5}
    elif t < M["entao"]:                                # o amarelo não pode acelerar
        tw = t
        lt = t - M["amarelo3"]
        az_z = -1.5 - 0.28 * (M["amarelo3"] - M["carretas2"]) * 4 - 0.6 * lt
        cam = {"x": 9, "y": 9, "z": 12, "lx": 1.8, "ly": 2, "lz": -4}
        if t > M["mas"]:
            xis = {"x": ACX, "y": 2.4, "z": -2, "esc": 0.5 * ease((t - M["mas"]) / 0.3)}
    else:                                               # fica atrás, com distância
        tw = t
        lt = t - M["entao"]
        car = {"x": LD, "z": 34, "yaw": 0, "conv": True, "pisca": None, "on": False}
        cam = {"x": 5, "y": 14, "z": 52 - 0.5 * lt, "lx": 0.8, "ly": 0, "lz": 22}
        if t > M["distancia"] - 0.2:
            tubo = {"pts": [[LD, 31.5], [LD, 21], [LD, 10]], "cor": "#16a34a", "prog": ease((t - M["distancia"] + 0.2) / 0.7), "r": 0.3}

    cam = cam_corte(t, cam)
    zw = -VT * tw                                       # deslocamento do mundo (estrada passando)
    W_ = lambda o: None if o is None else {**o, "z": o["z"] + zw}
    st = {"mundo": "dupla", "truck": None, "rig": None, "onc": None, "arrow": None, "zona": None,
          "car": W_(car), "pick": W_(pick), "tri": W_(tri), "fum": W_(fum), "xis": W_(xis),
          "tubo": None if tubo is None else {**tubo, "pts": [[x, z + zw] for x, z in tubo["pts"]]},
          "trucks": {"azul": {"x": LE, "z": az_z + zw, "pisca": None, "on": False},
                     "amarelo": {"x": LD, "z": am_z + zw, "pisca": None, "on": False}},
          "cam": {**cam, "z": cam["z"] + zw, "lz": cam["lz"] + zw}}
    # pontos para os rótulos (projetados para a tela pelo motor 3D)
    st["proj"] = [[car["x"], 2.6, car["z"] + zw] if car else [0, -50, 0],
                  [LE, 4.9, az_z - 4 + zw], [LD, 4.9, am_z - 4 + zw],
                  [pick["x"], 3.0, pick["z"] + zw] if pick else [0, -50, 0],
                  [LE, 4.6, az_z + 6 + zw], [LD, 4.6, am_z + 6 + zw]]
    return st


# ------------------------------------------------------------------ sobreposições
CORES = {"vermelho": VERMELHO, "azul": AZUL_VIVO, "amarelo": AMARELO_VIVO}
CARDS = {
    "acost": cartao(["ACOSTAMENTO", "NÃO É FAIXA"], tam=80),
    "grav": cartao(["INFRAÇÃO GRAVÍSSIMA"], fundo=VERMELHO, cor_txt=BRANCO, tam=60),
    "grav2": cartao(["MULTA x5 · CTB, ART. 202"], fundo=PRETO, cor_txt=BRANCO, tam=44, pad=22, fonte=F_XBOLD),
    "lim": cartao(["CAMINHÃO NA PISTA DUPLA:", "MÁXIMO 90 KM/H"], tam=58),
    "cms": cartao(["+28 CM POR SEGUNDO"], fundo=PRETO, cor_txt=AMARELO, tam=62),
    "min": cartao(["≈ 3 MINUTOS", "PRA ULTRAPASSAR"], fundo=BRANCO, cor_txt=PRETO, tam=66),
    "art30": cartao(["QUEM É ULTRAPASSADO", "NÃO PODE ACELERAR"], tam=58),
    "art30b": cartao(["CTB, ART. 30"], fundo=PRETO, cor_txt=BRANCO, tam=44, pad=22, fonte=F_XBOLD),
    "fica": cartao(["FICA ATRÁS"], fundo=VERDE, cor_txt=BRANCO, tam=80),
}


def cor_da_palavra(p):
    return CORES.get(_n(p), BRANCO)


def punch(img, t):
    c = max([c for c in CORTES if c <= t], default=-9)
    k = (t - c) / 0.3
    if k >= 1:
        return img, 1.0
    z = 1 + 0.07 * (1 - ease(k))
    w, h = img.size
    cw, ch = int(w / z), int(h / z)
    return img.crop(((w - cw) // 2, (h - ch) // 2, (w - cw) // 2 + cw, (h - ch) // 2 + ch)).resize((w, h), Image.BILINEAR), z


def sobrepor(img, t, proj):
    img, z = punch(img, t)
    pc, paz, pam, ppk, paz2, pam2 = [(W / 2 + (p[0] - W / 2) * z, H / 2 + (p[1] - H / 2) * z) if p[2] else (-999, -999) for p in proj]
    if M["pega"] <= t < M["pega"] + 0.35 or IMPACTO_ANCORA <= t < IMPACTO_ANCORA + 0.35:
        t0 = M["pega"] if t < M["faz"] else IMPACTO_ANCORA
        img = Image.blend(img, Image.new("RGB", img.size, (255, 255, 255)), 0.55 * (1 - (t - t0) / 0.35))
    if M["faz"] <= t < M["faz"] + 0.18:
        img = Image.blend(img, Image.new("RGB", img.size, (255, 255, 255)), 0.7 * (1 - (t - M["faz"]) / 0.18))

    def tit_cores(prefixo, inicio, quem):
        linha2 = []
        for nome, tt in quem:
            if t >= tt:
                linha2.append((nome.upper() + ("," if nome != quem[-1][0] else "?"), CORES[nome]))
        titulo(img, [[(prefixo, BRANCO)], linha2 or [(" ", BRANCO)]], 130, t - inicio)

    def rotulos_cores(quem):
        for nome, tt in quem:
            pos = {"vermelho": pc, "azul": paz, "amarelo": pam}[nome]
            rotulo(img, nome.upper(), pos[0], pos[1] - 40, CORES[nome], t - tt)

    if t < M["faz"]:
        if t < T("Quem"):
            rotulo(img, "VOCÊ", pc[0], pc[1] - 40, VERMELHO, t - T("Você"))
            if t >= T("carreta"):
                rotulo(img, "CARRETA", pam[0], pam[1] - 40, AMARELO_VIVO, t - T("carreta"))
        if t >= T("Quem"):
            q = [("vermelho", T("vermelho")), ("azul", T("azul")), ("amarelo", T("amarelo"))]
            tit_cores("QUEM PAGA?", T("Quem"), q)
            rotulos_cores(q)
    elif t < M["ai"]:
        if M["buzina"] <= t < M["avanca"]:
            rotulo(img, "BIII!", pc[0] + 150, pc[1] - 90, BRANCO, t - M["buzina"], tam=96)
        if t >= M["avanca"]:
            rotulo(img, "+1 PALMO", paz[0], paz[1] - 40, AZUL_VIVO, t - M["avanca"], tam=66)
    elif t < M["decide"]:
        if T("quebrada,") <= t < IMPACTO_ANCORA and ppk[1] > 330:
            rotulo(img, "QUEBRADA", ppk[0], ppk[1] - 40, BRANCO, t - T("quebrada,"), tam=72)
    elif t < M["quem2"]:
        q = [("vermelho", T("vermelho", 2)), ("azul", T("azul", 3)), ("amarelo", T("amarelo", 2))]
        tit_cores("DECIDE VOCÊ", M["decide"], q)
        rotulos_cores(q)
    elif t < M["carretas2"]:
        if t >= M["verm3"]:
            rotulo(img, "VOCÊ PAGA", pc[0], pc[1] - 50, VERMELHO, t - M["verm3"], tam=88)
        if t >= M["acost3"]:
            colar_animado(img, CARDS["acost"], W / 2, 110, t - M["acost3"])
        if t >= M["gravissima"]:
            colar_animado(img, CARDS["grav"], W / 2, 340, t - M["gravissima"])
            colar_animado(img, CARDS["grav2"], W / 2, 470, t - M["gravissima"] - 0.5)
    elif t < M["amarelo3"]:
        if t >= T("dupla,"):
            colar_animado(img, CARDS["lim"], W / 2, 110, t - T("dupla,"))
        if t >= M["noventa"]:
            rotulo(img, "90 KM/H", paz2[0], paz2[1] - 40, AZUL_VIVO, t - M["noventa"])
        if t >= M["oitenta"]:
            rotulo(img, "89 KM/H", pam2[0], pam2[1] - 40, AMARELO_VIVO, t - M["oitenta"])
        if t >= M["vinte"]:
            colar_animado(img, CARDS["cms"], W / 2, 330, t - M["vinte"])
        if t >= M["tres1"] - 0.3:
            colar_animado(img, CARDS["min"], W / 2, 480, t - M["tres1"] + 0.3)
    elif t < M["entao"]:
        rotulo(img, "AMARELO", pam[0], pam[1] - 40, AMARELO_VIVO, t - M["amarelo3"])
        colar_animado(img, CARDS["art30"], W / 2, 110, t - M["amarelo3"] - 0.3)
        colar_animado(img, CARDS["art30b"], W / 2, 290, t - M["amarelo3"] - 0.8)
    else:
        colar_animado(img, CARDS["fica"], W / 2, 110, t - M["entao"])
        if t >= M["distancia"]:
            rotulo(img, "DISTÂNCIA", W / 2, 1000 if t < T("nem") else 800, VERDE, t - M["distancia"], tam=76)

    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…").replace("...", ""), t - ini, y=1560, cor=cor_da_palavra(p.strip(",.?!:")))
    return img


def trilha_sfx(ts, estados, caminho):
    import sfx
    tr = sfx.Trilha(DUR)
    tr.add(0, sfx.estrada(DUR + 1), 0.045)
    for tb in (M["pega"] + 0.05, IMPACTO_ANCORA):
        tr.add(tb - 0.95, sfx.freada(0.95), 0.8)
        tr.add(tb, sfx.batida(), 1.5)
    for c in CORTES:
        tr.add(c - 0.18, sfx.whoosh(), 0.4)
    tr.add(M["buzina"], sfx.buzina_carro(0.75), 0.3)
    pops = [T("Você"), T("carreta"), T("Quem"), T("vermelho"), T("azul"), T("amarelo"),
            M["avanca"], T("quebrada,"), M["decide"], T("vermelho", 2), T("azul", 3), T("amarelo", 2),
            M["acost3"], M["gravissima"], M["gravissima"] + 0.5, T("dupla,"), M["noventa"], M["oitenta"],
            M["vinte"], M["tres1"] - 0.3, M["amarelo3"] + 0.3, M["amarelo3"] + 0.8, M["mas"], M["distancia"]]
    for i, p in enumerate(pops):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.4)
    tr.add(M["verm3"], sfx.errado(), 0.45)
    tr.add(M["entao"], sfx.certo(), 0.4)
    ant = False                                         # tique-taque do pisca do carro
    for t, e in zip(ts, estados):
        c = e["car"]
        on = bool(c and c.get("pisca") and c.get("on"))
        if on != ant:
            tr.add(t, sfx.pisca_tic(), 0.5)
        ant = on
    tr.salvar(caminho, DUR)


if __name__ == "__main__":
    print("audio:", os.path.basename(AUDIO), "DUR", round(DUR, 2))
    so = sys.argv[1:] and sys.argv[1] == "preview"
    if so:
        ts = [float(x) for x in os.environ.get("TS", "0.8 2.3 3.6 5.4 7.5 11.9 13.2 15.0 18.3 20.4 22.8 25.0 29.5 35.6 40.6 44.8 47.8 50.5").split()]
    else:
        ts = [i / FPS for i in range(int(math.ceil(DUR * FPS)))]
    est = os.path.join(TMP, "estados.json")
    estados = [estado(t) for t in ts]
    json.dump(estados, open(est, "w"))
    if os.environ.get("SO_AUDIO"):
        so = False
    frames = os.path.join(TMP, "frames_prev" if so else "frames")
    SFX = os.path.join(TMP, "sfx.wav")
    if not so:
        trilha_sfx(ts, estados, SFX)
        if os.environ.get("SO_AUDIO"):
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", AUDIO, "-i", SFX, "-filter_complex",
                            "[0:a]loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[1:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false",
                            os.path.join(TMP, "mix_teste.wav")], check=True)
            print("audio ok"); sys.exit()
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
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", AUDIO, "-i", SFX, "-filter_complex",
           f"[1:a]loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[2:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false,apad=whole_dur={DUR}[a]",
           "-map", "0:v", "-map", "[a]",
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-t", f"{DUR:.2f}", "-movflags", "+faststart", SAIDA]
    pp = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i, t in enumerate(ts):
        img = Image.open(os.path.join(frames, f"{i+1:06d}.jpg")).convert("RGB")
        pp.stdin.write(sobrepor(img, t, projs[i]).tobytes())
    pp.stdin.close(); pp.wait()
    print("OK", SAIDA)
