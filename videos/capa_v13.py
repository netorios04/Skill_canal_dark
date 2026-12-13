"""Capa do v13: quadro limpo (lado a lado, caminhão vindo de frente) + título."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v13_ultrapassagem as v
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
st0 = v.estado(v.M["vindo"])
cz = st0["car"]["z"]
cams = [
    {"x": 0.6, "y": 4.0, "z": cz + 10.5, "lx": -0.8, "ly": 1.4, "lz": cz - 30, "fov": 42},
]
ests = []
for c in cams:
    st = v.estado(v.M["vindo"]); st["cam"] = c; st["trucks"]["amarelo"]["z"] += 20; ests.append(st)
json.dump(ests, open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True)
for i in range(len(cams)):
    img = Image.open(os.path.join(out, f"{i+1:06d}.jpg")).convert("RGB")
    v.titulo(img, [[("QUEM TÁ", v.BRANCO)], [("ERRADO?", v.VERMELHO)]], 200, 9, tam=150)
    img.save(os.path.join(out, f"capa{i}.jpg"), quality=92)
