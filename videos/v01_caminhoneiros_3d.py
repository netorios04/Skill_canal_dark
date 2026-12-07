#!/usr/bin/env python3
"""Short 01 em 3D: mesmo roteiro/narração do v01, cena renderizada com Three.js (motor3d)."""
import os, sys, json, math, subprocess, importlib.util
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "motor"))
import motor
from motor import ease, lerp, cartao, colar_animado, legenda, escurecer, palavra_grande, rotulo, palavra_em, alinhar_roteiro, AMARELO_VIVO, AMARELO, PRETO, BRANCO, VERDE, VERMELHO, AZUL, F_XBOLD, W, H, FPS
from PIL import Image

NARRACAO = os.path.join(AQUI, "..", "audios", "v01_narracao.mp3")
if os.path.exists(NARRACAO):
    # narração do ElevenLabs: cenas e legendas pelos tempos de palavra (audios/transcrever.py)
    import types
    PAL = json.load(open(os.path.join(AQUI, "..", "audios", "v01_palavras.json")))
    INICIOS = {"abre": "Caminhoneiro", "dir": "Um:", "esq": "Dois:", "farol": "Três:", "alerta": "Quatro:", "lei": "Mas"}
    cenas = [{"nome": n, "ini": next(b for a, b, c in PAL if a == w)} for n, w in INICIOS.items()]
    FIM_FALA = PAL[-1][2]
    cenas.append({"nome": "cta", "ini": FIM_FALA + 0.25})          # CTA só visual (sem fala)
    DUR = FIM_FALA + 2.4
    for i, c in enumerate(cenas):
        c["fim_visual"] = cenas[i + 1]["ini"] if i + 1 < len(cenas) else DUR
    BLOCOS, cur = [], []
    for w in PAL:
        cur.append(w)
        if len(cur) == 3 or w[0][-1] in ".,?!:":
            BLOCOS.append(cur); cur = []
    if cur: BLOCOS.append(cur)

    def _cena_em(t):
        for c in cenas:
            if t < c["fim_visual"]: return c, t - c["ini"]
        return cenas[-1], t - cenas[-1]["ini"]

    def _bloco_em(t):
        for i, b in enumerate(BLOCOS):
            fim = min(BLOCOS[i + 1][0][1] if i + 1 < len(BLOCOS) else b[-1][2] + 0.3, b[-1][2] + 0.45)
            if b[0][1] - 0.05 <= t < fim:
                ativa = max([k for k, w in enumerate(b) if w[1] <= t] or [0])
                return [w[0].upper().rstrip(",.:!?") for w in b], ativa
        return None, None
    v01 = types.SimpleNamespace(cena_em=_cena_em, bloco_em=_bloco_em)
    AUDIO = NARRACAO
else:
    # reaproveita roteiro, timeline, narração (Piper) e legendas do v01
    spec = importlib.util.spec_from_file_location("v01", os.path.join(AQUI, "v01_caminhoneiros.py"))
    v01 = importlib.util.module_from_spec(spec); spec.loader.exec_module(v01)
    cenas, DUR, AUDIO = v01.cenas, v01.DUR, v01.audio

motor.S = 1  # sobreposições em 1x por cima do frame 3D
TMP = os.path.join(AQUI, "_tmp_v01_3d"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "01_idioma_secreto_caminhoneiros_3D.mp4")
MOTOR3D = os.path.join(AQUI, "..", "motor3d")

CART = {
    "abre":   [cartao(["O IDIOMA SECRETO", "DOS CAMINHONEIROS"], tam=84)],
    "dir":    [cartao(["SETA PRA DIREITA"], badge=1, tam=70), cartao(["PODE PASSAR"], fundo=VERDE, cor_txt=BRANCO, tam=62)],
    "esq":    [cartao(["SETA PRA ESQUERDA"], badge=2, tam=70), cartao(["NÃO PASSE"], fundo=VERMELHO, cor_txt=BRANCO, tam=62)],
    "farol":  [cartao(["FAROL PISCANDO"], badge=3, tam=70), cartao(["PODE VOLTAR"], fundo=VERDE, cor_txt=BRANCO, tam=62)],
    "alerta": [cartao(["PISCA-ALERTA"], badge=4, tam=70), cartao(["OBRIGADO!"], fundo=AZUL, cor_txt=BRANCO, tam=62)],
    "lei":    [cartao(["NENHUM DESSES", "CÓDIGOS ESTÁ", "NA LEI"], tam=96)],
    "cta":    [cartao(["QUAL VOCÊ", "NÃO CONHECIA?"], tam=92), cartao(["COMENTA AÍ"], fundo=PRETO, cor_txt=AMARELO, tam=62)],
}
SUB_ABRE = cartao(["4 sinais que quase ninguém entende"], fundo=PRETO, cor_txt=BRANCO, tam=44, pad=22, fonte=F_XBOLD)
SUB_LEI = cartao(["A ultrapassagem é", "responsabilidade SUA"], fundo=BRANCO, cor_txt=PRETO, tam=56, pad=26, fonte=F_XBOLD)

V = 22.0                     # velocidade (m/s)
LD, LE = 1.8, -1.8           # faixa direita / esquerda
GAP0 = -24.0                 # caminhão 24 m à frente do carro
GAP1 = 21.0                  # depois da ultrapassagem: caminhão 21 m atrás


def pisca_on(t, hz=1.7):
    return (t * hz) % 1.0 < 0.55


def estado(t):
    c, tl = v01.cena_em(t)
    n = c["nome"]
    carz = -V * t
    car_x, rel, foco, zoom = LD, GAP0, 0.0, 1.0
    car_p, tr_p, farol, arrow, xis, onc, yaw = None, None, False, None, None, None, 0.0

    if n == "dir":
        tr_p = "dir"
        arrow = {"cor": "#16a34a", "prog": ease((tl - 0.8) / 1.3), "z": carz}
    elif n == "esq":
        tr_p = "esq"
        arrow = {"cor": "#dc2626", "prog": ease((tl - 0.5) / 1.0), "z": carz}
        if tl > 1.4:
            xis = {"z": carz - 22, "esc": ease((tl - 1.4) / 0.35)}
        if tl > 1.6:
            onc = {"x": LE, "z": carz - 110 + 2 * V * (tl - 1.6)}
    elif n == "farol":
        k1, k2 = ease(tl / 1.0), ease((tl - 0.9) / 1.7)
        car_x = lerp(LD, LE, k1)
        yaw = math.sin(min(1, tl / 1.0) * math.pi) * 0.12          # esterça
        rel = lerp(GAP0, GAP1, k2)
        foco, zoom = lerp(0, 9, k2), lerp(1.0, 1.35, k2)
        farol = tl > 2.6 and (tl * 3.2) % 1 < 0.5
        car_p = "esq" if tl < 1.0 else None
    elif n in ("alerta", "lei", "cta"):
        k = ease(tl / 1.0) if n == "alerta" else 1.0
        car_x = lerp(LE, LD, k)
        yaw = -math.sin(min(1, tl / 1.0) * math.pi) * 0.12 if n == "alerta" else 0
        rel, foco, zoom = GAP1, 9, 1.35
        car_p = ("dir" if tl < 1.0 else "alerta") if n == "alerta" else None

    fz = carz + foco
    cam = {"x": 8 * zoom + car_x * 0.15, "y": 13 * zoom, "z": fz + 20 * zoom, "lx": car_x * 0.15, "ly": 0, "lz": fz - 13}
    return {
        "car": {"x": car_x, "z": carz, "pisca": car_p, "on": pisca_on(tl), "yaw": yaw, "conv": True},
        "truck": {"x": LD, "z": carz + rel, "pisca": tr_p, "on": pisca_on(tl), "farol": farol},
        "onc": onc, "arrow": arrow, "xis": xis, "cam": cam,
        "proj": [[car_x, 2.4, carz], [LD, 4.6, carz + rel]],
    }


def sobrepor(img, t, legendas=True):
    c, tl = v01.cena_em(t)
    n = c["nome"]
    if n in ("lei", "cta"):
        img = escurecer(img, min(0.6, tl / 0.4 * 0.6))
    cards = CART[n]
    if n in ("lei", "cta"):
        colar_animado(img, cards[0], W / 2, 560, tl)
        if n == "lei":
            colar_animado(img, SUB_LEI, W / 2, 1010, tl - 2.2)
        else:
            colar_animado(img, cards[1], W / 2, 900, tl - 0.6)
    else:
        colar_animado(img, cards[0], W / 2, 110, tl)
        if n == "abre":
            colar_animado(img, SUB_ABRE, W / 2, 390, tl - 0.5)
        elif len(cards) > 1:
            colar_animado(img, cards[1], W / 2, 280, tl - 1.0)
    if legendas:
        pals, ativa = v01.bloco_em(t)
        if pals:
            legenda(img, pals, ativa, y=1660)
    return img


# ------------------------------------------------------------------ roteiro revisado: narração nova remapeada na animação
import re as _re
_nn = lambda w: _re.sub(r"[^\wà-úç]", "", w.lower())
ROTEIRO = open(os.path.join(AQUI, "..", "roteiros", "v01_caminhoneiros.txt")).read()
_v2 = os.path.join(AQUI, "..", "audios", "v01_narracao_v2.mp3")
if os.path.exists(_v2):
    AUDIO_N, _PJ = _v2, os.path.join(AQUI, "..", "audios", "v01_v2_palavras.json")
else:
    AUDIO_N, _PJ = os.path.join(AQUI, "..", "audios", "v01_rascunho_piper.mp3"), os.path.join(AQUI, "..", "audios", "v01_rascunho_palavras.json")
PALN = alinhar_roteiro(ROTEIRO, json.load(open(_PJ)))
DUR_N = PALN[-1][2] + 0.3


def TN(palavra, n=1):
    return [p for p in PALN if _nn(p[0]) == _nn(palavra)][n - 1][1]


_ini = {c["nome"]: c["ini"] for c in cenas}
T_MAS, T_ATENCAO, T_QUAL = TN("Mas"), TN("atenção:"), TN("Qual")
PARES = [(0.0, 0.0), (TN("Um:"), _ini["dir"]), (TN("Dois:"), _ini["esq"]), (TN("Três:"), _ini["farol"]),
         (TN("Quatro:"), _ini["alerta"]), (T_MAS, _ini["alerta"] + 2.2), (T_ATENCAO - 0.3, _ini["lei"] - 0.1),
         (T_ATENCAO - 0.25, _ini["lei"]), (T_QUAL, _ini["cta"] - 0.2), (T_QUAL + 0.01, _ini["cta"]), (DUR_N, DUR)]
CARD_PA = cartao(["PISCA-ALERTA ANDANDO"], fundo=PRETO, cor_txt=AMARELO, tam=60)
CARD_PA2 = cartao(["INFRAÇÃO MÉDIA", "4 PONTOS · CTB, ART. 251"], fundo=VERMELHO, cor_txt=BRANCO, tam=54)


def warp(tn):
    for (a0, b0), (a1, b1) in zip(PARES, PARES[1:]):
        if tn < a1:
            return b0 + (b1 - b0) * (tn - a0) / (a1 - a0)
    return PARES[-1][1]


def sobrepor_novo(img, tn, proj):
    to = warp(tn)
    img = sobrepor(img, to, legendas=False)
    if T_MAS <= tn < T_ATENCAO - 0.3:
        img = escurecer(img, min(0.45, (tn - T_MAS) / 0.3 * 0.45))
        colar_animado(img, CARD_PA, W / 2, 560, tn - TN("andar"))
        colar_animado(img, CARD_PA2, W / 2, 720, tn - TN("infração"))
    (cx, cy, cv), (kx, ky, kv) = proj
    if tn < TN("Um:"):
        if cv: rotulo(img, "VOCÊ", cx, cy - 40, VERMELHO, tn - TN("quase"))
        if kv: rotulo(img, "CAMINHONEIRO", kx, ky - 40, AMARELO_VIVO, tn - TN("Caminhoneiro"), tam=72)
    p, ini = palavra_em(PALN, tn)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:"), tn - ini, y=1560)
    return img


if __name__ == "__main__":
    n = int(math.ceil(DUR_N * FPS))
    so = sys.argv[1:] and sys.argv[1] == "preview"
    ts = [DUR_N * k / 14 for k in range(14)] if so else [i / FPS for i in range(n)]
    est = os.path.join(TMP, "estados.json")
    json.dump([estado(warp(t)) for t in ts], open(est, "w"))
    frames = os.path.join(TMP, "frames_prev" if so else "frames")
    subprocess.run(["node", os.path.join(MOTOR3D, "render3d.js"), est, frames], check=True)
    projs = json.load(open(os.path.join(frames, "proj.json")))
    if so:
        ims = [sobrepor_novo(Image.open(os.path.join(frames, f"{i+1:06d}.jpg")).convert("RGB"), t, projs[i]).resize((270, 480)) for i, t in enumerate(ts)]
        sheet = Image.new("RGB", (270 * 7, 480 * 2))
        for i, im in enumerate(ims):
            sheet.paste(im, ((i // 2) * 270, (i % 2) * 480))
        sheet.save(os.path.join(TMP, "contato.png")); print("preview ok")
        sys.exit()
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", AUDIO_N, "-filter:a", f"loudnorm=I=-14:TP=-1.5,apad=whole_dur={DUR_N}", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-t", f"{DUR_N:.2f}", "-movflags", "+faststart", SAIDA]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i, t in enumerate(ts):
        img = Image.open(os.path.join(frames, f"{i+1:06d}.jpg")).convert("RGB")
        p.stdin.write(sobrepor_novo(img, t, projs[i]).tobytes())
    p.stdin.close(); p.wait()
    print("OK", SAIDA)
