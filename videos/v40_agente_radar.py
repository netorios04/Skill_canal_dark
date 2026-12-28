#!/usr/bin/env python3
"""v40 "O sinal tá vermelho, tem radar, e o agente manda você passar. Você passa?" — ESTILO V2, sem o tiozão.
Mundo 'cruz4' com semáforo vermelho pra você, radar de avanço de sinal e o agente de trânsito no meio do cruzamento acenando.
Uso: python3 v40_agente_radar.py [preview]"""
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
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v40_agente_vermelho_radar.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v40_narracao.mp3")
PAL = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v40_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
DUR = PAL[-1][2] + 0.25
TMP = os.path.join(AQUI, "_tmp_v40"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "40_agente_radar.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")
PRATA = (203, 210, 218)


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


def _cl(x):
    return max(0.0, min(1.0, x))


M = {k: T(*v) if isinstance(v, tuple) else T(v) for k, v in {
    "radar": ("radar", 1), "agente": ("agente", 1), "voce": ("Você", 2), "voce2": ("passa", 1), "atras": "Atrás", "fila": "fila",
    "buzinando": "buzinando", "se": ("Se", 1), "fotografa": "fotografa", "se2": ("Se", 2), "desobedecendo": "desobedecendo",
    "comenta": "Comenta", "passa_r": ("Passa", 5), "ordem": "ordem", "vale": "vale", "isso": "Isso", "artigo": "artigo",
    "e_quem": ("quem", 1), "obedece": "obedece", "leva": "leva", "multa": ("multa", 1), "cinco": "cinco", "e_o": ("radar", 3),
    "radar3": ("radar", 3), "chegar": "chegar", "recorre": "recorre", "anota": "Anota", "guarda": "guarda", "so": "Só",
    "uniformizado": "uniformizado", "um": "Um", "nao_manda": ("manda", 2), "entao": "Então", "voce_f": ("Você", 7)}.items()}

# ------------------------------------------------------------------ geometria (mundo cruz4, cruzamento com semáforo)
ZC, LD = -100.0, 1.8
ZP = ZC + 11.0                         # você parado (centro), frente na linha de retenção
ZLR = ZC + 8.8                         # linha de retenção
AG = {"x": 0.3, "z": ZC + 1.5}         # agente no meio do cruzamento, de frente pra você
RAD = {"x": 4.7, "z": ZC + 3.0, "yaw": math.pi}
SEM = {"x": 4.3, "z": ZC + 6.0, "yaw": 0}
ACC = 3.2


def anda(u):
    """u = segundos desde que você arrancou. Devolve (z, flash do radar)."""
    if u <= 0:
        return ZP, 0.0
    z = ZP - 0.5 * ACC * u * u
    ucr = math.sqrt(2 * (ZP - 2.1 - ZLR) / ACC) if ZP - 2.1 > ZLR else 0.0
    ucr = math.sqrt(2 * 2.3 / ACC)
    k = u - ucr
    fl = max(0.0, 1 - abs(k) / 0.12) if -0.12 < k < 0.25 else 0.0
    return z, fl


def cena(t):
    for nome, a in (("loop", M["entao"]), ("falso", M["so"] - 0.1), ("recorre", M["e_o"] - 0.1), ("multa", M["e_quem"] - 0.1),
                    ("passa", M["passa_r"] - 0.1), ("comenta", M["comenta"]), ("acontece", M["atras"] - 0.15)):
        if t >= a:
            return nome
    return "gancho"


T_SIM = M["fotografa"] + 0.05 - math.sqrt(2 * 2.3 / ACC)        # arranque da simulação ("se você passa")
T_PASSA = M["passa_r"] - 0.05                                     # arranque de verdade ("Passa.")
T_REC = M["radar3"] - 0.6                                         # replay do flash no "E o radar?"


def u_eu(t):
    nome = cena(t)
    if nome == "acontece" and t < M["se2"] - 0.1:
        return t - T_SIM
    if nome == "passa":
        return t - T_PASSA
    if nome == "recorre":
        return t - T_REC
    return -1.0


# ------------------------------------------------------------------ câmeras (corte a cada ~1,5 s)
CORTES_CAM = sorted([
    (0, "alto"), (M["radar"] - 0.15, "radar"), (M["agente"] - 0.1, "agente"), (M["voce"] - 0.2, "rosto"), (M["voce2"] - 0.15, "alto"),
    (M["atras"] - 0.15, "fila"), (M["se"] - 0.15, "radar_lado"), (M["se2"] - 0.1, "agente"), (M["desobedecendo"] - 0.1, "rosto"),
    (M["comenta"], "alto"),
    (M["passa_r"] - 0.1, "alto"), (M["ordem"] - 0.6, "radar_lado"), (M["vale"] - 0.1, "agente"), (M["isso"] - 0.1, "drone"),
    (M["e_quem"] - 0.1, "agente"), (M["leva"] - 0.1, "rosto"), (M["cinco"] - 0.2, "alto"),
    (M["e_o"] - 0.1, "radar_lado"), (M["chegar"] - 0.1, "drone"), (M["anota"] - 0.1, "rosto_vai"), (M["guarda"] - 0.2, "drone"),
    (M["so"] - 0.1, "agente"), (M["uniformizado"] - 0.2, "agente_corpo"), (M["um"] - 0.1, "falso"), (M["nao_manda"] - 0.1, "alto"),
    (M["entao"], "alto")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["atras"] - 0.15, M["comenta"], M["passa_r"] - 0.1, M["e_quem"] - 0.1, M["e_o"] - 0.1, M["so"] - 0.1, M["entao"]]


def camera_nome(t):
    return [n for c, n in CORTES_CAM if c <= t][-1]


def camera(t, z):
    nome = camera_nome(t)
    if nome == "alto":                   # atrás e acima de você: sinal vermelho, radar e o agente acenando
        return {"x": -2.6, "y": 6.2, "z": ZP + 12, "lx": 1.6, "ly": 1.2, "lz": ZC + 2, "fov": 50}
    if nome == "radar":
        return {"x": 2.0, "y": 2.3, "z": ZC + 13, "lx": RAD["x"], "ly": 3.6, "lz": RAD["z"], "fov": 34, "pov": True}
    if nome == "radar_lado":             # da calçada, vendo você cruzar a linha e o radar disparar
        return {"x": 7.4, "y": 1.9, "z": ZC + 16.5, "lx": 2.2, "ly": 2.1, "lz": ZC + 6.0, "fov": 58, "pov": True}
    if nome == "agente":                 # close do agente pela frente
        return {"x": AG["x"] + 0.5, "y": 1.95, "z": AG["z"] + 4.2, "lx": AG["x"], "ly": 1.55, "lz": AG["z"], "fov": 32, "pov": True}
    if nome == "agente_corpo":
        return {"x": AG["x"] + 1.0, "y": 1.6, "z": AG["z"] + 6.5, "lx": AG["x"], "ly": 1.1, "lz": AG["z"], "fov": 34, "pov": True}
    if nome == "falso":
        return {"x": AG["x"] + 0.8, "y": 1.8, "z": AG["z"] + 5.0, "lx": AG["x"], "ly": 1.3, "lz": AG["z"], "fov": 34, "pov": True}
    if nome == "rosto":
        return {"x": LD + 0.5, "y": 2.55, "z": z - 2.1, "lx": LD - 0.55, "ly": 1.7, "lz": z + 0.3, "fov": 56, "pov": True}
    if nome == "rosto_vai":
        return {"x": LD + 0.5, "y": 2.55, "z": z - 2.1, "lx": LD - 0.55, "ly": 1.7, "lz": z + 0.3, "fov": 56, "pov": True}
    if nome == "fila":                   # atrás da fila, olhando pra frente
        return {"x": LD + 2.6, "y": 2.4, "z": ZP + 26, "lx": LD, "ly": 1.2, "lz": ZP, "fov": 44, "pov": True}
    if nome == "drone":
        zz = min(ZC + 1, z)
        return {"x": 1.0, "y": 26, "z": zz + 13, "lx": 1.0, "ly": 0, "lz": zz, "fov": 52}
    raise ValueError(nome)


def estado(t):
    nome = cena(t)
    u = u_eu(t)
    z, fl = anda(u)
    vai = u > 0
    cara = "susto" if nome in ("gancho", "comenta", "loop") or (nome == "acontece" and not vai) else "normal"
    if nome == "multa":
        cara = "susto"
    car = {"x": LD, "z": z, "yaw": 0.0, "roll": 0.0, "conv": True, "cara": cara, "freio": not vai, "pisca": None, "on": False}
    fila = [{"x": LD, "z": ZP + 7.0, "yaw": 0.0, "cor": "#3a6ea5", "freio": True}, {"x": LD, "z": ZP + 13.5, "yaw": 0.0, "cor": "#e9c46a", "freio": True},
            {"x": -LD, "z": ZC - 16, "yaw": math.pi, "cor": "#8e7dbe"},
            {"x": -8.8, "z": ZC + 1.8, "yaw": -math.pi / 2, "cor": "#2a9d8f", "freio": True}, {"x": 8.8, "z": ZC - 1.8, "yaw": math.pi / 2, "cor": "#f4a261", "freio": True}]
    ag = {"x": AG["x"], "z": AG["z"], "yaw": math.pi, "aceno": t, "pare": True, "falso": nome == "falso" and t >= M["um"] - 0.1}
    st = {"mundo": "cruz4", "look": "v2", "contorno": True, "truck": None, "rig": None, "onc": None, "arrow": None, "zona": None, "xis": None,
          "pick": None, "tri": None, "placa": None, "fimFaixa": None, "moto": None, "fum": None, "tubo": None, "car": car, "peds": [],
          "freada": None, "cars": fila, "cam": camera(t, z), "pedras": [], "semaforos": [dict(SEM, cor="red")],
          "agente": ag, "radar": dict(RAD, flash=fl)}
    st["proj"] = [[LD, 2.15, z], [AG["x"], 1.9, AG["z"]], [RAD["x"], 4.3, RAD["z"] + 1.25], [SEM["x"], 4.0, SEM["z"]]]
    return st, fl


# ------------------------------------------------------------------ sobreposições
def _c(txt, fundo, cor=BRANCO, tam=56, **kw):
    return cartao([txt], fundo=fundo, cor_txt=cor, tam=tam, **kw)


CARDS = {
    "ordem": _c("ORDEM DO AGENTE VALE MAIS QUE O SEMÁFORO", VERDE, tam=38),
    "art": _c("CÓDIGO DE TRÂNSITO, ART. 89", BRANCO, PRETO, 46),
    "recorre": _c("MULTA DO RADAR? RECORRE", VERDE, tam=50),
    "l1": _c("1. DIA, HORA E LUGAR", BRANCO, PRETO, 50),
    "l2": _c("2. VÍDEO DA CÂMERA", BRANCO, PRETO, 50),
    "uni": _c("SÓ AGENTE DE VERDADE, UNIFORMIZADO", BRANCO, PRETO, 40),
}
CORES = {"vermelho": VERMELHO, "radar": VERMELHO, "poste": VERMELHO, "agente": AMARELO_VIVO, "trânsito": AMARELO_VIVO, "passar": VERDE,
         "passa": VERDE, "buzinando": VERMELHO, "fotografa": VERMELHO, "desobedecendo": VERMELHO, "ordem": VERDE, "vale": VERDE,
         "semáforo": VERMELHO, "oitenta": AMARELO_VIVO, "nove": AMARELO_VIVO, "obedece": VERMELHO, "multa": VERMELHO, "grave": VERMELHO,
         "cinco": VERMELHO, "pontos": VERMELHO, "recorre": VERDE, "dia": VERDE, "hora": VERDE, "lugar": VERDE, "câmera": VERDE,
         "verdade": AMARELO_VIVO, "uniformizado": AMARELO_VIVO, "qualquer": VERMELHO, "acenando": VERMELHO, "nada": VERMELHO}

ETIQ = [
    (0, M["radar"] - 0.15, "SINAL VERMELHO"),
    (M["radar"] - 0.15, M["agente"] - 0.1, "COM RADAR"),
    (M["agente"] - 0.1, M["atras"] - 0.15, "O AGENTE MANDA PASSAR"),
    (M["se"] - 0.15, M["se2"] - 0.1, "PASSOU: O RADAR FOTOGRAFA"),
    (M["se2"] - 0.1, M["comenta"], "NÃO PASSOU: DESOBEDECEU O AGENTE"),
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


FLASHES = [T_SIM + math.sqrt(2 * 2.3 / ACC), T_PASSA + math.sqrt(2 * 2.3 / ACC), T_REC + math.sqrt(2 * 2.3 / ACC)]
BUZINAS = [M["atras"] + 0.3, M["fila"] + 0.2, M["buzinando"] + 0.5]
APITOS = [M["agente"] + 0.2, M["desobedecendo"] - 0.3, M["obedece"]]


def sobrepor(img, t, proj):
    img = punch(img, t)
    nome, cn = cena(t), camera_nome(t)
    for fx in FLASHES:                    # clarão branco do radar
        if 0 <= t - fx < 0.18:
            a = 1 - (t - fx) / 0.18
            img = Image.blend(img, Image.new("RGB", img.size, (255, 255, 255)), 0.55 * a)

    def card(k, t0, y=120):
        colar_animado(img, CARDS[k], W / 2, y, t - t0)

    def ok(*i):
        return all(proj[j][2] for j in i)

    if nome in ("gancho", "comenta") or (nome == "loop" and t >= M["voce_f"] - 0.05):
        titulo(img, [[("VOCÊ", BRANCO)], [("PASSA?", VERMELHO)]], 130, 9, tam=150)
    if nome == "gancho":
        if cn == "alto" and t < M["radar"] and ok(1):
            g2.aponta(img, "O AGENTE", proj[1][:2], (W * 0.26, proj[1][1] + 330), t + 0.6, cor=AMARELO_VIVO, tam=64)
        if cn == "agente":
            g2.onomatopeia(img, "FIIIU!", W * 0.7, 820, t - M["agente"] - 0.2, tam=110, rot=8)
    elif nome == "acontece":
        if cn == "fila":
            g2.onomatopeia(img, "BI-BI!", W * 0.66, 900, t - M["atras"] - 0.3, tam=120, rot=-8)
        for fx in FLASHES[:1]:
            if t >= fx and cn == "radar_lado":
                g2.onomatopeia(img, "FLASH!", W * 0.66, 820, t - fx, tam=150, rot=-8)
        if cn == "agente":
            g2.onomatopeia(img, "FIIIU!", W * 0.7, 820, t - M["se2"], tam=110, rot=8)
    elif nome == "comenta":
        if ok(1):
            rotulo(img, "AGENTE", proj[1][0], proj[1][1] - 110, AMARELO_VIVO, t - M["comenta"] - 0.2, tam=60)
        if ok(2):
            rotulo(img, "RADAR", proj[2][0], proj[2][1] - 90, VERMELHO, t - M["comenta"] - 0.5, tam=60)
    elif nome == "passa":
        g2.carimbo(img, ["PASSA"], W / 2, 650, t - M["passa_r"], tam=150, cor=(30, 160, 70))
        if t >= M["ordem"] - 0.2:
            card("ordem", M["ordem"] - 0.2)
        if t >= M["artigo"] - 0.2:
            card("art", M["artigo"] - 0.2, 235)
    elif nome == "multa":
        g2.etiqueta(img, "NÃO OBEDECEU O AGENTE?", W / 2, 130, t - M["e_quem"], tam=52)
        if t >= M["multa"] - 0.1:
            g2.carimbo(img, ["MULTA GRAVE", "5 PONTOS"], W / 2, 660, t - M["multa"] + 0.1, tam=96)
    elif nome == "recorre":
        fx = FLASHES[2]
        if t >= fx and cn == "radar_lado":
            g2.onomatopeia(img, "FLASH!", W * 0.66, 820, t - fx, tam=150, rot=-8)
        if t >= M["recorre"] - 0.2:
            card("recorre", M["recorre"] - 0.2)
        if t >= M["anota"] - 0.1:
            card("l1", M["anota"] - 0.1, 235)
        if t >= M["guarda"] - 0.2:
            card("l2", M["guarda"] - 0.2, 350)
    elif nome == "falso":
        card("uni", M["so"])
        if t >= M["nao_manda"] - 0.3:
            g2.carimbo(img, ["NÃO MANDA", "EM NADA"], W / 2, 680, t - M["nao_manda"] + 0.3, tam=104)
    for t0, t1, txt in ETIQ:
        if t0 <= t < t1:
            g2.etiqueta(img, txt, W / 2, 470, t - t0, tam=54)
    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…"), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
    return img


# ------------------------------------------------------------------ som
def trilha_sfx(caminho):
    import sfx
    tr = sfx.Trilha(DUR)
    for fx in FLASHES:
        tr.add(fx, sfx.pop(1500), 0.35)
        tr.add(fx + 0.04, sfx.whoosh(0.15), 0.25)
    for b in BUZINAS:
        tr.add(b, sfx.buzina_carro(0.45), 0.2)
    for a in APITOS:
        tr.add(a, sfx.pop(2600), 0.18)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.32)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.1, sfx.whoosh(0.22), 0.12)
    tr.add(M["passa_r"], sfx.certo(), 0.25)
    tr.add(M["multa"], sfx.errado(), 0.22)
    tr.add(M["nao_manda"], sfx.errado(), 0.22)
    for i, p in enumerate([M["comenta"], M["recorre"] - 0.2, M["anota"] - 0.1, M["guarda"] - 0.2]):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.3)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    prev = sys.argv[1:] and sys.argv[1] == "preview"
    ts = ([float(x) for x in os.environ.get("TS", "0 1.0 2.0 3.0 4.3 5.4 6.5 8.0 9.3 9.7 11.0 12.4 13.6 14.6 15.3 16.5 17.6 19.0 21.0 22.2 23.4 24.6 25.9 26.4 27.6 29.0 30.8 32.0 33.0 34.6 35.6 36.6 37.6 38.8 40.0 41.2 42.6").split()]
          if prev else [i / FPS for i in range(int(math.ceil(DUR * FPS)))])
    estados = [estado(t)[0] for t in ts]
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
