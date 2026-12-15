"""Teste de ~12 s do estilo v2 em cima do v17 Pedra (gancho + 1ª e 2ª pedrada)."""
import sys, os, json, math, subprocess
V = "/home/user/skill_canal_dark/videos"; sys.path.insert(0, V); sys.argv = ["x"]
import v17_pedra as v, grafico2 as g2, motor
from PIL import Image
M, W, H, FPS = v.M, v.W, v.H, v.FPS
FIM = 12.0
TMP = os.path.join(v.TMP, "teste_v2"); os.makedirs(TMP, exist_ok=True)
SAIDA = "/home/user/skill_canal_dark/marca/testes/teste_estilo_v2.mp4"

# ---- cortes novos: closes de reação depois de cada pedrada
ROSTO1, ROSTO2 = M["trincou"] + 0.35, M["acerta"] + 0.55
v.CORTES_CAM = sorted([(0, "tras_alto"), (M["voou"] + 0.2, "olhos"), (ROSTO1, "rosto"), (M["quem"], "olhos"),
                       (M["rodovia"], "drone"), (M["brita"], "cacamba"), (M["repente"], "tras_baixo"),
                       (M["pula"] - 0.1, "lado"), (M["acerta"], "olhos"), (ROSTO2, "rosto")], key=lambda x: x[0])
v.CORTES = [c for c, _ in v.CORTES_CAM[1:]]
_cam0 = v.camera
def camera(t, car, truck):
    c0, nome = [(c, n) for c, n in v.CORTES_CAM if c <= t][-1]
    if nome == "rosto":                       # de frente pro motorista, chegando devagar
        k = min(1.0, (t - c0) / 1.2); cx, cz = car["x"], car["z"]
        return {"x": cx - 0.35, "y": 2.35, "z": cz - 3.3 + 0.5 * motor.ease(k), "lx": cx - 0.4, "ly": 2.05, "lz": cz, "fov": 40}
    return _cam0(t, car, truck)
v.camera = camera

_est0 = v.estado
def estado(t):
    s = _est0(t); s["look"] = "v2"; s["contorno"] = True
    c = s["car"]; tz = v.z_truck(t)
    c["cara"] = "bravo" if t >= M["acerta"] else ("susto" if t >= M["trincou"] else "normal")
    s["proj"] = [[c["x"] - 0.4, 2.15, c["z"] + 0.12], [c["x"], 0.06, c["z"] - 2.2], [c["x"], 0.06, tz + 6.9]]
    return s
v.estado = estado

# títulos: branco + vermelho (amarelo só na palavra falada)
_tit0 = v.titulo
v.titulo = lambda img, linhas, *a, **k: _tit0(img, [[(txt, v.VERMELHO if cor == v.AMARELO_VIVO else cor) for txt, cor in l] for l in linhas], *a, **k)

def sobrepor(img, t, proj):
    img = v.sobrepor(img, t, proj)
    nome = v.camera_nome(t)
    if t < M["voou"] + 0.2 and proj[1][2] and proj[2][2]:
        g2.medida(img, proj[1][:2], proj[2][:2], f"{v.gap(t):.0f} m", t - 0.1, lado=-1)
    for b in v.IMPACTOS:
        g2.onomatopeia(img, "CRÉC!", 300, 560, t - b, rot=-10, dur=0.75)
    if nome == "rosto":
        c0 = ROSTO1 if t < M["quem"] else ROSTO2
        g2.balao(img, "EITA!" if t < M["quem"] else "DE NOVO?!", proj[0][:2], t - c0 - 0.15, lado=1, dy=-300)
    return img

ts = [i / FPS for i in range(int(FIM * FPS))]
if os.environ.get("TS"):
    ts = [float(x) for x in os.environ["TS"].split()]
estados = [v.estado(t) for t in ts]
json.dump(estados, open(os.path.join(TMP, "e.json"), "w"))
fr = os.path.join(TMP, "fr")
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(TMP, "e.json"), fr], check=True)
projs = json.load(open(os.path.join(fr, "proj.json")))
if os.environ.get("TS"):
    ims = [sobrepor(Image.open(os.path.join(fr, f"{i+1:06d}.jpg")).convert("RGB"), t, projs[i]).resize((270, 480)) for i, t in enumerate(ts)]
    sh = Image.new("RGB", (270 * 6, 480 * math.ceil(len(ims) / 6)))
    for i, im in enumerate(ims): sh.paste(im, ((i % 6) * 270, (i // 6) * 480))
    sh.save(os.path.join(TMP, "contato.png")); print("preview ok"); sys.exit()
SFX = os.path.join(TMP, "sfx.wav"); v.trilha_sfx(ts, estados, SFX)
cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
       "-i", v.AUDIO, "-i", SFX, "-filter_complex", "[1:a]" + v.MIX.format(s=2) + f",afade=t=out:st={FIM - 0.4:.2f}:d=0.4[a]",
       "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "192k", "-t", f"{FIM:.2f}", "-movflags", "+faststart", SAIDA]
pp = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for i, t in enumerate(ts):
    pp.stdin.write(sobrepor(Image.open(os.path.join(fr, f"{i+1:06d}.jpg")).convert("RGB"), t, projs[i]).tobytes())
pp.stdin.close(); pp.wait(); print("OK", SAIDA)
