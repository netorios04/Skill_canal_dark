"""Capa do v11: quadro limpo (porta abrindo, moto chegando) + título."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v11_porta_aberta as v
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
cams = [
    {"x": 1.4, "y": 2.0, "z": -6.0, "lx": 3.8, "ly": 1.1, "lz": 2.5, "fov": 50},
    {"x": 0.6, "y": 3.2, "z": -5.0, "lx": 3.7, "ly": 0.8, "lz": 2.2, "fov": 54},
]
ests = []
for c in cams:
    st = v.estado(v.H0 + 0.72); st["cam"] = c; ests.append(st)
json.dump(ests, open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True)
for i in range(len(cams)):
    img = Image.open(os.path.join(out, f"{i+1:06d}.jpg")).convert("RGB")
    v.titulo(img, [[("QUEM PAGA?", v.BRANCO)], [("VOCÊ", v.VERMELHO), ("OU A MOTO?", v.AMARELO_VIVO)]], 200, 9, tam=140)
    img.save(os.path.join(out, f"capa{i}.jpg"), quality=92)
