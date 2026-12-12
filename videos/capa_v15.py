import sys, os, json, subprocess
sys.path.insert(0, "/home/user/skill_canal_dark/videos")
sys.argv = ["x"]
import v15_ambulancia as v
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
t = v.M["amb2"] + 1.5          # ambulância colada atrás, sinal vermelho
ests = []
cams = [  # de frente, baixo, sinal vermelho em cima e ambulância atrás do carro
    {"x": -0.6, "y": 3.2, "z": v.ZPARA - 9.0, "lx": v.LD, "ly": 1.4, "lz": v.ZPARA + 4.5, "fov": 46},
    {"x": -1.6, "y": 2.4, "z": v.ZPARA - 7.5, "lx": v.LD, "ly": 1.6, "lz": v.ZPARA + 4.0, "fov": 50},
    {"x": 3.6, "y": 2.0, "z": v.ZPARA - 6.5, "lx": v.LD - 0.3, "ly": 1.7, "lz": v.ZPARA + 4.0, "fov": 52},
]
for c in cams:
    st = v.estado(t); st["cam"] = c; st["zona"] = None; ests.append(st)
json.dump(ests, open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True)
for i in range(len(cams)):
    img = Image.open(os.path.join(out, f"{i+1:06d}.jpg")).convert("RGB")
    v.titulo(img, [[("VOCÊ", v.VERMELHO), ("AVANÇA?", v.BRANCO)]], 1320, 9, tam=150)
    img.save(os.path.join(out, f"capa{i}.jpg"), quality=92)
