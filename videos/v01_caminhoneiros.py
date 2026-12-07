#!/usr/bin/env python3
"""Short 01: O idioma secreto dos caminhoneiros (4 sinais)."""
import os, sys, subprocess, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "motor"))
from motor import *
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
VOZ = os.path.join(AQUI, "..", "vozes", "pt_BR-faber-medium.onnx")
TMP = os.path.join(AQUI, "_tmp_v01"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "01_idioma_secreto_caminhoneiros.mp4")
GAP = 0.28

ROTEIRO = [
    ("abre",   "Caminhoneiro tem um idioma secreto na estrada. E quase ninguém entende estes quatro sinais."),
    ("dir",    "Um: o caminhão ligou a seta pra direita. Quer dizer: pista livre, pode passar."),
    ("esq",    "Dois: seta pra esquerda. Cuidado! Ele está avisando que vem carro, ou que ele mesmo vai virar. Não passe."),
    ("farol",  "Três: você ultrapassou e ele piscou o farol. É o aviso de que já tem espaço. Pode voltar pra faixa."),
    ("alerta", "Quatro: aí você dá uma piscada no pisca-alerta. Esse é o obrigado da estrada."),
    ("lei",    "Mas atenção: nenhum desses códigos está na lei. Se a ultrapassagem der errado, a responsabilidade é sua, não do caminhoneiro."),
    ("cta",    "Qual desses você não conhecia? Comenta aí."),
]

# ---------------------------------------------------------------- áudio + timeline
cenas, t = [], 0.25
wavs = []
for i, (nome, txt) in enumerate(ROTEIRO):
    wpath = os.path.join(TMP, f"s{i}.wav")
    dur = tts(txt, wpath, VOZ, length_scale=0.88)
    wavs.append((wpath, t))
    cenas.append({"nome": nome, "ini": t, "fim": t + dur, "txt": txt})
    t += dur + GAP
DUR = t + 0.6
for i in range(len(cenas) - 1):
    cenas[i]["fim_visual"] = cenas[i + 1]["ini"]
cenas[-1]["fim_visual"] = DUR

# mixa as falas nas posições certas
audio = os.path.join(TMP, "narracao.wav")
inputs, filtros = [], []
for k, (wp, ini) in enumerate(wavs):
    inputs += ["-i", wp]
    filtros.append(f"[{k}:a]adelay={int(ini*1000)}|{int(ini*1000)}[a{k}]")
filtros.append("".join(f"[a{k}]" for k in range(len(wavs))) + f"amix=inputs={len(wavs)}:normalize=0,apad=whole_dur={DUR},loudnorm=I=-14:TP=-1.5[out]")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filtros),
                "-map", "[out]", "-ar", "44100", audio], check=True)

# legendas: palavras com tempo
PALAVRAS = []
for c in cenas:
    PALAVRAS += tempos_palavras(c["txt"], c["ini"], c["fim"] - c["ini"])
BLOCOS = []  # (ini, fim, [palavras], [tempos])
i = 0
for c in cenas:
    for bloco in blocos_legenda(c["txt"]):
        tw = PALAVRAS[i:i + len(bloco)]
        BLOCOS.append((tw[0][1], tw[-1][2], [w[0] for w in tw], tw))
        i += len(bloco)


def bloco_em(t):
    for ini, fim, pals, tw in BLOCOS:
        if ini <= t < fim + 0.05:
            ativa = next((k for k, w in enumerate(tw) if w[1] <= t < w[2]), len(tw) - 1)
            return [p.upper().rstrip(",.:") for p in pals], ativa
    return None, None


def cena_em(t):
    for c in cenas:
        if t < c["fim_visual"]:
            return c, t - c["ini"]
    return cenas[-1], t - cenas[-1]["ini"]


# ---------------------------------------------------------------- cartões (pré-renderizados)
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

# posições base
CARRO_Y0, CAM_Y0 = 1390, 880
CAM_Y1, CARRO_Y1 = 1150, 640
TRAJ = bezier((LANE_DIR, CARRO_Y0 - 100), (LANE_ESQ, CARRO_Y0 - 220), (LANE_ESQ, 760), (LANE_ESQ, 560))


def frame(t):
    c, tl = cena_em(t)
    nome = c["nome"]
    base = Image.new("RGB", (W * S, H * S))
    desenhar_fundo(base, t * 620)
    bob = math.sin(t * 2.3) * 4

    # estado dos veículos por cena
    car_x, car_y = LANE_DIR, CARRO_Y0 + bob
    cam_y = CAM_Y0
    seta_cam, seta_car, farol = None, None, False

    if nome == "dir":
        seta_cam = "dir"
    elif nome == "esq":
        seta_cam = "esq"
    elif nome == "farol":
        k1 = ease(tl / 1.0)                    # muda de faixa
        k2 = ease((tl - 0.9) / 1.6)            # passa o caminhão
        car_x = lerp(LANE_DIR, LANE_ESQ, k1)
        car_y = lerp(CARRO_Y0, CARRO_Y1, k2) + bob
        cam_y = lerp(CAM_Y0, CAM_Y1, k2)
        farol = tl > 2.7 and (tl * 3.2) % 1 < 0.5
        seta_car = "esq" if tl < 1.0 else None
    elif nome in ("alerta", "lei", "cta"):
        k = ease(tl / 1.0) if nome == "alerta" else 1
        car_x = lerp(LANE_ESQ, LANE_DIR, k)
        car_y, cam_y = CARRO_Y1 + bob, CAM_Y1
        seta_car = "dir" if (nome == "alerta" and tl < 1.0) else ("alerta" if nome == "alerta" else None)

    # trajetórias (atrás dos veículos)
    if nome == "dir":
        seta_trajeto(base, TRAJ, (tl - 0.8) / 1.2, VERDE)
    if nome == "esq":
        seta_trajeto(base, TRAJ, (tl - 0.5) / 1.0, VERMELHO)

    # carro na contramão (cena esq)
    if nome == "esq" and tl > 1.6:
        yy = lerp(-200, 2150, (tl - 1.6) / 2.2)
        carro(base, LANE_ESQ, yy, cor=(240, 240, 240), inv=True)
    caminhao(base, LANE_DIR, cam_y, seta=seta_cam, t=tl, farol=farol)
    carro(base, car_x, car_y, cor=VERMELHO, seta=seta_car, t=tl)

    if nome == "esq":
        xis(base, LANE_ESQ, 900, 120, (tl - 1.4) / 0.3)

    # escurece no final
    if nome in ("lei", "cta"):
        base = escurecer(base, min(0.62, tl / 0.4 * 0.62))

    # cartões
    cards = CART[nome]
    if nome in ("lei", "cta"):
        colar_animado(base, cards[0], W / 2, 560, tl)
        if nome == "lei":
            colar_animado(base, SUB_LEI, W / 2, 1010, tl - 2.2)
        else:
            colar_animado(base, cards[1], W / 2, 900, tl - 0.6)
    else:
        colar_animado(base, cards[0], W / 2, 120, tl)
        if nome == "abre":
            colar_animado(base, SUB_ABRE, W / 2, 400, tl - 0.5)
        elif len(cards) > 1:
            colar_animado(base, cards[1], W / 2, 290, tl - 1.0)

    # legenda
    pals, ativa = bloco_em(t)
    if pals:
        legenda(base, pals, ativa, y=1660)

    return base.reduce(S)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        for c in cenas:
            for dt in (0.3, 2.5):
                tt = min(c["ini"] + dt, DUR - 0.05)
                frame(tt).save(os.path.join(TMP, f"prev_{c['nome']}_{dt}.png"))
        print(json.dumps([(c["nome"], round(c["ini"], 2), round(c["fim"], 2)) for c in cenas]), "DUR", round(DUR, 2))
    else:
        render(frame, DUR, audio, SAIDA)
        print("OK", SAIDA, round(DUR, 1), "s")
