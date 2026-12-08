#!/usr/bin/env python3
"""Vídeo "A carreta não sai da faixa da esquerda: quem tá errado?" (pauta tirada dos comentários do acostamento).
Rodovia de pista dupla do vídeo do acostamento; carreta azul na esquerda, você (vermelho) colado atrás.
Narração: audios/v06_narracao.mp3 (gravada com a frase do loop completa; o vídeo corta em "...porque se ela frear").
Uso: python3 v06_carreta_esquerda.py [preview]   (TS="1 2 3" escolhe os tempos; SO_AUDIO=1 só mixa o áudio)"""
import os, sys, json, math, subprocess, re
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor"))
import motor
from motor import (ease, lerp, cartao, colar_animado, palavra_grande, rotulo, titulo, palavra_em, alinhar_roteiro,
                   AMARELO, PRETO, BRANCO, VERDE, VERMELHO, AZUL_VIVO, AMARELO_VIVO, F_XBOLD, W, H, FPS)
from PIL import Image

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v06_carreta_esquerda.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v06_narracao.mp3")
PAL_TODO = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v06_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
_ifim = [i for i, p in enumerate(PAL_TODO) if _n(p[0]) == "frear"][1]          # 2º "frear": o loop corta aqui
PAL = PAL_TODO[:_ifim + 1]
DUR = PAL[-1][2] + 0.12
TMP = os.path.join(AQUI, "_tmp_v06"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "06_carreta_faixa_esquerda.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


M = {
    "voce_rod": T("Você", 2), "vazia": T("vazia,"), "carreta2": T("carreta", 2), "oitenta": T("oitenta"),
    "encosta": T("Você", 3), "cola": T("cola"), "farol": T("farol."), "decide": T("Decide"),
    "carreta3": T("carreta", 3), "voce_dec": T("você", 5), "dois": T("Os"), "caminhao": T("Caminhão"),
    "direita2": T("direita", 2), "esquerda3": T("esquerda", 3), "ficar": T("Ficar"), "infracao": T("infração"),
    "evoce": T("E", 4), "cinco": T("cinco"), "menos": T("menos"), "frear": T("frear."), "segundo2": T("segundo", 2),
    "nao": T("Não", 2), "grave": T("grave,"), "entao": T("Então"), "distancia2": T("distância", 2),
    "voltar": T("voltar"), "porque": T("Porque"),
}
M["batida"] = M["segundo2"]                          # a batida acontece enquanto ele explica o "quase um segundo"

VT = 22.2                                           # 80 km/h em m/s
LD, LE = 1.8, -1.8
TRAS = 7.0                                          # traseira da carreta (origem no meio do caminhão)
MEIO_CARRO = 2.15
COLADO = TRAS + 5 + MEIO_CARRO                      # 5 m entre a traseira e o para-choque
LONGE = 58.0
CONGELA = 0.5


def freio(t):
    """quanto a carreta "volta" em relação ao carro depois que freia (m)"""
    u = t - M["frear"]
    if u <= 0:
        return 0.0
    a = 2 * 5 / (M["batida"] - M["frear"]) ** 2
    uu = min(u, M["batida"] - M["frear"])
    d = 0.5 * a * uu * uu
    if u > uu:                                      # depois da batida: os dois juntos, quase parando
        d += 1.2 * ease(min(1, (u - uu) / CONGELA))
    return d


def estado(t):
    tw = t                                          # tempo do mundo (estrada passando)
    tz, tx = 0.0, LE                                # carreta
    car = {"x": LE, "z": COLADO, "yaw": 0, "conv": True, "pisca": None, "on": False, "farol": False}
    tpisca, tubo, fum = None, None, None
    if t < M["voce_rod"]:                           # gancho: colado na traseira, direita vazia
        car["farol"] = 0.2 < t < 1.2 and (t * 3.4) % 1 < 0.55
    elif t < M["encosta"]:                          # vindo de longe
        car["z"] = LONGE
    elif t < M["decide"]:                           # encosta e cola
        car["z"] = lerp(LONGE, COLADO, ease((t - M["encosta"]) / max(0.8, M["cola"] + 0.8 - M["encosta"])))
        dtp = t - M["farol"]
        car["farol"] = 0 < dtp < 1.2 and (dtp * 3.4) % 1 < 0.55
    elif t < M["evoce"]:
        if t >= M["direita2"]:                      # caminho que ela deveria fazer
            tubo = {"pts": [[LE, -10], [LE * 0.2, -22], [LD, -34], [LD, -50]], "cor": "#16a34a",
                    "prog": ease((t - M["direita2"]) / 0.9), "r": 0.35}
    elif t < M["entao"]:                            # colado a 5 m -> ela freia -> batida
        tz = freio(t)
        if t >= M["batida"]:
            tw = M["batida"] + CONGELA if t > M["batida"] + CONGELA else t
            fum = {"x": LE, "z": TRAS + tz + 0.3, "k": min(0.55, 0.15 + (t - M["batida"]) / 1.4)}
        if t < M["batida"]:
            gap0, gap1 = TRAS + tz, COLADO - MEIO_CARRO
            if gap1 - gap0 > 0.3:
                tubo = {"pts": [[LE, gap0 + 0.2], [LE, (gap0 + gap1) / 2], [LE, gap1 - 0.2]], "cor": "#dc2626",
                        "prog": ease((t - M["cinco"] + 0.2) / 0.5) if t >= M["cinco"] - 0.2 else 0, "r": 0.3}
            if t < M["cinco"] - 0.2:
                tubo = None
        else:
            car["z"] = TRAS + tz + MEIO_CARRO
            car["yaw"] = 0.12 * ease(min(1, (t - M["batida"]) / CONGELA))
    else:                                           # solta, guarda distância, ela volta pra direita
        k = ease((t - M["entao"]) / 1.6)
        car["z"] = lerp(COLADO, 44, k)
        tubo = {"pts": [[LE, TRAS + 0.3], [LE, (TRAS + 44 - MEIO_CARRO) / 2], [LE, 44 - MEIO_CARRO - 0.3]], "cor": "#16a34a",
                "prog": ease((t - M["distancia2"] + 0.2) / 0.6) if t >= M["distancia2"] - 0.2 else 0, "r": 0.3}
        if t >= M["voltar"] - 0.6:
            kk = ease((t - (M["voltar"] - 0.6)) / 2.2)
            tx = lerp(LE, LD, kk)
            tpisca = "dir"
        if t >= M["porque"]:
            tubo = None

    zw = -VT * tw
    cam = camera(t, car, tz, tx)
    st = {"mundo": "dupla", "truck": None, "rig": None, "onc": None, "arrow": None, "zona": None, "xis": None,
          "pick": None, "tri": None, "fum": None if fum is None else {**fum, "z": fum["z"] + zw},
          "car": {**car, "z": car["z"] + zw},
          "tubo": None if tubo is None else {**tubo, "pts": [[x, z + zw] for x, z in tubo["pts"]]},
          "trucks": {"azul": {"x": tx, "z": tz + zw, "yaw": -0.08 * math.sin(math.pi * min(1, max(0, (tx - LE) / (LD - LE)))),
                              "pisca": tpisca, "on": (t * 1.7) % 1 < 0.55}},
          "cam": {**cam, "z": cam["z"] + zw, "lz": cam["lz"] + zw}}
    gap_meio = (TRAS + tz + car["z"] - MEIO_CARRO) / 2
    st["proj"] = [[car["x"], 2.6, car["z"] + zw], [tx, 4.8, tz + 1 + zw], [LD, 0.3, tz + 4 + zw],
                  [LE, 1.6, gap_meio + zw], [tx, 4.6, tz - 6.5 + zw]]
    return st


# cortes de câmera (início, nome) — ~1 a cada 2,5 s; posições relativas à carreta (z=0) e ao carro
CORTES_CAM = [(0, "baixo"), (M["voce_rod"], "lado_alto"), (M["vazia"], "frente_alta"), (M["carreta2"], "topo"),
              (M["oitenta"], "lado_baixo"), (M["encosta"], "chase"), (M["farol"], "baixo"), (M["decide"], "orbita"),
              (M["carreta3"], "tras_alto"), (M["dois"], "topo"), (M["esquerda3"], "tras_alto"), (M["ficar"], "frente_alta"),
              (M["infracao"], "lado_alto"), (M["evoce"], "gap"), (M["menos"], "gap_alto"), (M["frear"], "lado_baixo"),
              (M["batida"] + 0.6, "batida"), (M["nao"], "batida2"), (M["entao"], "chase_longe"), (M["voltar"], "frente_alta"),
              (M["porque"], "baixo")]
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["voce_rod"], M["decide"], M["dois"], M["evoce"], M["entao"]]


def camera(t, car, tz, tx):
    c0, nome = [(c, n) for c, n in CORTES_CAM if c <= t][-1]
    lt = t - c0
    cz = car["z"]
    if nome == "baixo":
        return {"x": car["x"] + 1.3, "y": 4.4, "z": cz + 10.5 - 0.5 * lt, "lx": car["x"] + 0.6, "ly": 2.2, "lz": tz - 20}
    if nome == "lado_alto":
        return {"x": 14, "y": 14, "z": 22 - 0.5 * lt, "lx": 0, "ly": 0, "lz": 2}
    if nome == "frente_alta":
        return {"x": 7, "y": 13, "z": tz - 30 + 0.5 * lt, "lx": 0, "ly": 1, "lz": tz + 2}
    if nome == "topo":
        return {"x": 1, "y": 42 - 1.2 * lt, "z": tz + 12, "lx": 0, "ly": 0, "lz": tz - 2}
    if nome == "lado_baixo":
        return {"x": 9, "y": 3.2, "z": tz + 16 - 0.6 * lt, "lx": LE, "ly": 2, "lz": tz + 2}
    if nome == "chase":
        return {"x": 6, "y": 12, "z": cz + 20, "lx": LE, "ly": 0, "lz": cz - 14}
    if nome == "orbita":
        a = 0.6 + 0.12 * lt
        return {"x": LE + 22 * math.sin(a), "y": 15, "z": 10 + 22 * math.cos(a), "lx": LE, "ly": 1, "lz": 6}
    if nome == "tras_alto":
        return {"x": 3.5, "y": 16, "z": cz + 20, "lx": 0.5, "ly": 0, "lz": tz - 14}
    if nome == "gap":
        return {"x": LE + 5, "y": 3.8, "z": cz + 8 - 0.4 * lt, "lx": LE, "ly": 2, "lz": TRAS - 3}
    if nome == "gap_alto":
        return {"x": LE + 3, "y": 11, "z": cz + 6, "lx": LE, "ly": 0, "lz": TRAS - 1}
    if nome == "batida":
        sh = 0.0
        return {"x": LE + 7, "y": 4.5, "z": cz + 7 - 0.3 * lt, "lx": LE, "ly": 1.5, "lz": TRAS + tz}
    if nome == "batida2":
        return {"x": LE - 6, "y": 9, "z": cz + 10, "lx": LE, "ly": 1, "lz": TRAS + tz - 2}
    if nome == "chase_longe":
        return {"x": 6, "y": 16, "z": cz + 22, "lx": 0, "ly": 0, "lz": cz - 30}
    raise ValueError(nome)


# ------------------------------------------------------------------ sobreposições
CARDS = {
    "direita": cartao(["CAMINHÃO: FAIXA DA DIREITA"], tam=62),
    "esq": cartao(["ESQUERDA = ULTRAPASSAR"], fundo=BRANCO, cor_txt=PRETO, tam=62),
    "media": cartao(["INFRAÇÃO MÉDIA"], fundo=VERMELHO, cor_txt=BRANCO, tam=64),
    "media2": cartao(["CTB, ART. 185"], fundo=PRETO, cor_txt=BRANCO, tam=44, pad=22, fonte=F_XBOLD),
    "quarto": cartao(["MENOS DE 1/4 DE SEGUNDO", "PRA REAGIR"], fundo=PRETO, cor_txt=AMARELO, tam=58),
    "grave": cartao(["NÃO GUARDAR DISTÂNCIA"], tam=64),
    "grave2": cartao(["INFRAÇÃO GRAVE · 5 PONTOS"], fundo=VERMELHO, cor_txt=BRANCO, tam=56),
    "grave3": cartao(["CTB, ART. 192"], fundo=PRETO, cor_txt=BRANCO, tam=44, pad=22, fonte=F_XBOLD),
    "solta": cartao(["SOLTA E GUARDA DISTÂNCIA"], fundo=VERDE, cor_txt=BRANCO, tam=62),
}
CORES = {"carreta": AZUL_VIVO, "azul": AZUL_VIVO, "você": VERMELHO, "voce": VERMELHO, "direita": AMARELO_VIVO,
         "esquerda": AMARELO_VIVO}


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
    img, z = punch(img, t)
    pc, ptr, pdir, pgap, pcab = [(W / 2 + (p[0] - W / 2) * z, H / 2 + (p[1] - H / 2) * z) if p[2] else (-999, -999) for p in proj]
    for t0, dur, alfa in ((M["voce_rod"], 0.18, 0.6), (M["batida"], 0.35, 0.6)):
        if t0 <= t < t0 + dur:
            img = Image.blend(img, Image.new("RGB", img.size, (255, 255, 255)), alfa * (1 - (t - t0) / dur))

    def pergunta(prefixo, t0, tc, tv):
        l2 = []
        if t >= tc: l2.append(("CARRETA", AZUL_VIVO))
        if t >= tv: l2 += [("OU", BRANCO), ("VOCÊ?", VERMELHO)]
        titulo(img, [[(prefixo, BRANCO)], l2 or [(" ", BRANCO)]], 130, t - t0)

    if t < M["voce_rod"]:
        rotulo(img, "CARRETA", ptr[0], ptr[1] - 40, AZUL_VIVO, t - T("carreta"))
        if t >= T("você,"):
            rotulo(img, "VOCÊ", pc[0], pc[1] - 50, VERMELHO, t - T("você,"))
        pergunta("QUEM TÁ ERRADO?", 0, T("ela,"), T("você,"))
    elif t < M["decide"]:
        if M["vazia"] <= t < M["encosta"] and pdir[1] > 330:
            rotulo(img, "VAZIA", pdir[0], pdir[1] - 20, VERDE, t - M["vazia"], tam=84)
        if M["oitenta"] <= t < M["encosta"]:
            rotulo(img, "80 KM/H", ptr[0], ptr[1] - 40, AZUL_VIVO, t - M["oitenta"])
        if t >= M["farol"]:
            rotulo(img, "FAROL!", pc[0], pc[1] - 60, AMARELO_VIVO, t - M["farol"], tam=84)
    elif t < M["dois"]:
        pergunta("DECIDE VOCÊ", M["decide"], M["carreta3"], M["voce_dec"])
        if t >= M["carreta3"]:
            rotulo(img, "CARRETA", ptr[0], ptr[1] - 40, AZUL_VIVO, t - M["carreta3"])
        if t >= M["voce_dec"]:
            rotulo(img, "VOCÊ", pc[0], pc[1] - 50, VERMELHO, t - M["voce_dec"])
    elif t < M["evoce"]:
        titulo(img, [[("OS DOIS!", AMARELO_VIVO)]], 130, t - M["dois"], tam=150) if t < M["caminhao"] else None
        if M["caminhao"] <= t < M["esquerda3"]:
            colar_animado(img, CARDS["direita"], W / 2, 110, t - M["caminhao"])
        if M["esquerda3"] <= t < M["infracao"]:
            colar_animado(img, CARDS["esq"], W / 2, 110, t - M["esquerda3"])
        if t >= M["infracao"]:
            colar_animado(img, CARDS["media"], W / 2, 110, t - M["infracao"])
            colar_animado(img, CARDS["media2"], W / 2, 250, t - M["infracao"] - 0.4)
        if t >= M["dois"]:
            rotulo(img, "ERRADA", ptr[0], ptr[1] - 40, AZUL_VIVO, t - M["dois"] - 0.2, tam=72)
    elif t < M["entao"]:
        if M["cinco"] <= t < M["batida"]:
            rotulo(img, "5 METROS", pgap[0], pgap[1] - 90, VERMELHO, t - M["cinco"], tam=84)
        if M["menos"] <= t < M["batida"]:
            colar_animado(img, CARDS["quarto"], W / 2, 110, t - M["menos"])
        if M["frear"] <= t < M["batida"]:
            rotulo(img, "FREOU!", ptr[0], ptr[1] - 40, AZUL_VIVO, t - M["frear"], tam=88)
        if t >= M["batida"] + 0.6 and t < M["nao"]:
            rotulo(img, "VOCÊ", pc[0], pc[1] - 60, VERMELHO, t - M["batida"] - 0.6, tam=88)
        if t >= M["nao"]:
            colar_animado(img, CARDS["grave"], W / 2, 110, t - M["nao"])
            if t >= M["grave"] - 0.3:
                colar_animado(img, CARDS["grave2"], W / 2, 260, t - M["grave"] + 0.3)
                colar_animado(img, CARDS["grave3"], W / 2, 390, t - M["grave"])
    else:
        if t < M["porque"]:
            colar_animado(img, CARDS["solta"], W / 2, 110, t - M["entao"])
        if M["distancia2"] <= t < M["porque"]:
            rotulo(img, "DISTÂNCIA", pgap[0], pgap[1] - 60, VERDE, t - M["distancia2"], tam=80)

    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…").replace("...", ""), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
    return img


# ------------------------------------------------------------------ som (nível do vídeo do acostamento, sem nada repetindo no fundo)
def trilha_sfx(ts, estados, caminho):
    import sfx
    tr = sfx.Trilha(DUR)
    tr.add(0, sfx.estrada(DUR + 1), 0.05)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.4)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.12, sfx.whoosh(0.25), 0.18)
    tr.add(M["farol"] + 0.1, sfx.buzina_carro(0.5), 0.22)
    tr.add(M["batida"] - 0.75, sfx.freada(0.75), 0.75)
    tr.add(M["batida"], sfx.batida(), 1.5)
    pops = [T("carreta"), T("você,"), T("Quem"), M["vazia"], M["oitenta"], M["decide"], M["carreta3"], M["voce_dec"],
            M["caminhao"], M["esquerda3"], M["infracao"], M["cinco"], M["menos"], M["nao"], M["grave"], M["distancia2"]]
    for i, p in enumerate(pops):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.35)
    tr.add(M["dois"], sfx.errado(), 0.45)
    tr.add(M["entao"], sfx.certo(), 0.4)
    ant = False                                     # pisca só quando a carreta volta pra direita
    for t, e in zip(ts, estados):
        on = bool(e["trucks"]["azul"]["pisca"] and e["trucks"]["azul"]["on"])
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
        ts = [float(x) for x in os.environ.get("TS", "0.5 3.5 6.5 8.5 10 11.5 13 14.5 16 18 19 20.5 23 25 27.5 29.8 32 33.2 34.5 37.5 40.5 42.8 43.8").split()]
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
