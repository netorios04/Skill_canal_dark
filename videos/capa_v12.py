"""Capa do v12: quadro limpo (cavalo no farol, de noite) + título."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v12_cavalo_rodovia as v
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
r = 2.35
cams = [
    {"x": 0.2, "y": 3.8, "z": v.zcar(r) + 10.0, "lx": 1.8, "ly": 1.0, "lz": -1.0, "fov": 36},
    {"x": -2.2, "y": 1.6, "z": -6.0, "lx": 2.6, "ly": 1.6, "lz": 3.0, "fov": 48},
]
ests = []
for c in cams:
    st = v.estado(v.H0 + r); st["cam"] = c; ests.append(st)
json.dump(ests, open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True)
for i in range(len(cams)):
    img = Image.open(os.path.join(out, f"{i+1:06d}.jpg")).convert("RGB")
    v.titulo(img, [[("QUEM PAGA?", v.BRANCO)], [("VOCÊ", v.VERMELHO), ("OU O DONO?", v.VERDE)]], 200, 9, tam=140)
    img.save(os.path.join(out, f"capa{i}.jpg"), quality=92)
