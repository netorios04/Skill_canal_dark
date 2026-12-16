"""Capa do v19 (estilo v2): conversível com as rodas da direita caídas no degrau do acostamento, carinha de susto."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v19_roda as v, grafico2 as g2
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
t = 1.2
st = v.estado(t)
c = st["car"]; c["cara"] = "susto"; c["roll"] = v.ROLL * 1.15
cx, cz = c["x"], c["z"]
st["cam"] = {"x": cx + 3.0, "y": 3.0, "z": cz + 7.0, "lx": cx - 0.3, "ly": 0.7, "lz": cz - 0.5, "fov": 46}
st["proj"] = [[3.6, v.HD, cz - 0.4], [cx - 0.4, 2.15 + c["y"], cz + 0.12]]
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True)
proj = json.load(open(os.path.join(out, "proj.json")))[0]
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
if proj[0][2]:
    v.aponta(img, "DEGRAU", proj[0][:2], (proj[0][0] + 230, proj[0][1] + 300), 9)
v.titulo(img, [[("NÃO", v.BRANCO)], [("PUXA!", v.VERMELHO)]], 170, 9, tam=190)
g2.carimbo(img, ["RODA NO", "ACOSTAMENTO"], v.W / 2, 1560, 1.0, tam=86, rot=-8)
dest = os.path.normpath(os.path.join(v.AQUI, "..", "marca", "saida", "miniatura_roda.jpg"))
img.save(dest, quality=92)
print("ok", dest)
