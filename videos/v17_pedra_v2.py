#!/usr/bin/env python3
"""v17 Pedra do caminhão no ESTILO V2 (ver marca/estilo_v2.md): mesma narração/roteiro/cinemática do v17_pedra.py,
com contorno de desenho, luz de tarde, closes de reação com rosto, balões, CRÉC!, carimbo e medidas dentro da cena.
Uso: python3 v17_pedra_v2.py [preview]   (TS="1 2 3" escolhe os tempos da prévia)"""
import sys, os, json, math, subprocess
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
_argv = sys.argv[:]; sys.argv = ["x"]
import v17_pedra as v, grafico2 as g2, motor, painel
sys.argv = _argv
from PIL import Image
M, W, H, FPS, DUR = v.M, v.W, v.H, v.FPS, v.DUR
TMP = os.path.join(AQUI, "_tmp_v17v2"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "17_pedra_caminhao_v2.mp4")
VERDE_CLARO = (74, 222, 128)

# ---- closes de reação (câmera "rosto"): (início, fim, cara, fala)
CLOSES = [(M["trincou"] + 0.35, M["quem"], "susto", "EITA!"),
          (M["acerta"] + 0.55, M["decide"], "bravo", "DE NOVO?!"),
          (M["dono"], M["o_cod"], "feliz", "UFA!"),
          (M["dificil"], M["em"], "nervoso", "E AGORA?")]
base = [c for c in v.CORTES_CAM if not any(a <= c[0] < b for a, b, _, _ in CLOSES)]
for a, b, _, _ in CLOSES:
    depois = [n for c, n in v.CORTES_CAM if c <= b][-1]          # o que estava valendo no fim do close continua
    base += [(a, "rosto"), (b, depois)]
base = [(c, "tras_alto" if c == M["porque"] else n) for c, n in base]       # final = mesmo enquadramento do gancho (loop)
v.CORTES_CAM = sorted(set(base), key=lambda x: x[0])
v.CORTES = [c for c, _ in v.CORTES_CAM[1:]]

_cam0 = v.camera
def camera(t, car, truck):
    c0, nome = [(c, n) for c, n in v.CORTES_CAM if c <= t][-1]
    if nome == "rosto":                                            # de frente pro motorista, chegando devagar
        k = min(1.0, (t - c0) / 1.2); cx, cz = car["x"], car["z"]
        return {"x": cx - 0.35, "y": 2.35, "z": cz - 3.3 + 0.5 * motor.ease(k), "lx": cx - 0.4, "ly": 2.05, "lz": cz, "fov": 40}
    return _cam0(t, car, truck)
v.camera = camera


def cara(t):
    for a, b, c, _ in CLOSES:
        if a <= t < b:
            return c
    if M["trincou"] <= t < M["quem"] + 0.6 or M["acerta"] <= t < M["acerta"] + 0.55:
        return "susto"
    if M["consegue"] <= t < M["entao"] or M["longe"] <= t < M["porque"]:
        return "feliz"
    if t >= M["porque"]:
        return "nervoso"
    return "normal"


_est0 = v.estado
def estado(t):
    s = _est0(t); s["look"] = "v2"; s["contorno"] = True
    c = s["car"]; tz = v.z_truck(t); c["cara"] = cara(t)
    s["proj"] = [[c["x"] - 0.4, 2.15, c["z"] + 0.12], [c["x"], 0.06, c["z"] - 2.2], [c["x"], 0.06, tz + 6.9]]
    return s
v.estado = estado

# títulos: branco + vermelho (amarelo só na palavra falada)
_tit0 = v.titulo
v.titulo = lambda img, linhas, *a, **k: _tit0(img, [[(txt, v.VERMELHO if cor == v.AMARELO_VIVO else cor) for txt, cor in l] for l in linhas], *a, **k)
# o carimbo substitui o cartão "gravíssima"; a seta dentro da cena substitui o relógio de distância
_vazio = Image.new("RGBA", (2, 2), (0, 0, 0, 0))
v.CARDS["gravissima"] = _vazio
v.painel.relogio = lambda *a, **k: _vazio


def sobrepor(img, t, proj):
    img = v.sobrepor(img, t, proj)
    nome = v.camera_nome(t)
    ok = proj[1][2] and proj[2][2]
    if t < M["voou"] + 0.2 and ok:                                  # gancho: você colado
        g2.medida(img, proj[1][:2], proj[2][:2], f"{v.gap(t):.0f} m", t - 0.1, lado=-1)
    if M["e_pra"] <= t < M["porque"] and ok:                        # afastando: a distância cresce
        gp = v.gap(t)
        g2.medida(img, proj[1][:2], proj[2][:2], f"{gp:.0f} m", t - M["e_pra"] - 0.2,
                  cor=VERDE_CLARO if gp > 30 else v.BRANCO, lado=-1)
    if t >= M["porque"] and ok:                                     # colou de novo: o loop
        g2.medida(img, proj[1][:2], proj[2][:2], f"{v.gap(t):.0f} m", t - M["porque"], cor=(248, 113, 113), lado=-1)
    for b in v.IMPACTOS:
        g2.onomatopeia(img, "CRÉC!", 300, 560, t - b, rot=-10, dur=0.75)
    if t >= M["gravissima"] - 0.1 and t < M["agora"]:
        g2.carimbo(img, ["INFRAÇÃO", "GRAVÍSSIMA"], W / 2, 820, t - M["gravissima"] + 0.1)
    if nome == "rosto":
        for a, b, _, fala in CLOSES:
            if a <= t < b:
                g2.balao(img, fala, proj[0][:2], t - a - 0.15, lado=1, dy=-300)
    return img


if __name__ == "__main__":
    prev = sys.argv[1:] and sys.argv[1] == "preview"
    ts = ([float(x) for x in os.environ.get("TS", "0.3 2.5 5 8 11.5 15 18 20.8 22 24 26 27.8 29 30.4 33.5 35.5 37 39.5 41 43 45 46.6 48.3").split()]
          if prev else [i / FPS for i in range(int(math.ceil(DUR * FPS)))])
    estados = [v.estado(t) for t in ts]
    json.dump(estados, open(os.path.join(TMP, "e.json"), "w"))
    fr = os.path.join(TMP, "fr_prev" if prev else "fr")
    subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(TMP, "e.json"), fr], check=True)
    projs = json.load(open(os.path.join(fr, "proj.json")))
    if prev:
        ims = [sobrepor(Image.open(os.path.join(fr, f"{i+1:06d}.jpg")).convert("RGB"), t, projs[i]).resize((270, 480)) for i, t in enumerate(ts)]
        sh = Image.new("RGB", (270 * 6, 480 * math.ceil(len(ims) / 6)))
        for i, im in enumerate(ims): sh.paste(im, ((i % 6) * 270, (i // 6) * 480))
        sh.save(os.path.join(TMP, "contato.png")); print("preview ok"); sys.exit()
    SFX = os.path.join(TMP, "sfx.wav"); v.trilha_sfx(ts, estados, SFX)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", v.AUDIO, "-i", SFX, "-filter_complex", "[1:a]" + v.MIX.format(s=2) + f",afade=t=out:st={DUR - 0.06:.3f}:d=0.06[a]",
           "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-t", f"{DUR:.2f}", "-movflags", "+faststart", SAIDA]
    pp = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i, t in enumerate(ts):
        pp.stdin.write(sobrepor(Image.open(os.path.join(fr, f"{i+1:06d}.jpg")).convert("RGB"), t, projs[i]).tobytes())
    pp.stdin.close(); pp.wait(); print("OK", SAIDA)
