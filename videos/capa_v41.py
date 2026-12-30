"""Capa do v41: trator na frente, linha amarela contínua e pista livre. Tudo entre y 260 e 1660 (recorte 3:4)."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v41_trator as v, grafico2 as g2
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
st = v.estado(0.0)
st["car"]["cara"] = "bravo"
st["cam"] = {"x": -1.2, "y": 4.0, "z": v.GAP + 8.0, "lx": 0.8, "ly": 1.6, "lz": -10.0, "fov": 52}
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True, stdout=subprocess.DEVNULL)
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
v.titulo(img, [[("VOCÊ", v.BRANCO)], [("ULTRAPASSA?", v.VERMELHO)]], 290, 9, tam=140)
g2.etiqueta(img, "LINHA CONTÍNUA E PISTA LIVRE", v.W / 2, 1540, 1.0, tam=52)
dest = os.path.normpath(os.path.join(v.AQUI, "..", "marca", "saida", "miniatura_trator.jpg"))
img.save(dest, quality=92)
img.crop((0, 240, 1080, 1680)).resize((540, 720)).save(os.path.join(out, "recorte34.jpg"))
print("ok", dest)
