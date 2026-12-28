"""Capa do v40: sinal vermelho, radar e o agente acenando pra você passar. Tudo entre y 260 e 1660 (recorte 3:4)."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v40_agente_radar as v, grafico2 as g2
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
st, _ = v.estado(0.0)
st["agente"]["aceno"] = 0.25
st["cam"] = {"x": -1.6, "y": 4.2, "z": v.ZP + 6.5, "lx": 2.4, "ly": 1.9, "lz": v.ZC + 2.0, "fov": 50}
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True, stdout=subprocess.DEVNULL)
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
v.titulo(img, [[("VOCÊ", v.BRANCO)], [("PASSA?", v.VERMELHO)]], 290, 9, tam=175)
g2.etiqueta(img, "O AGENTE MANDOU, MAS TEM RADAR", v.W / 2, 1540, 1.0, tam=52)
dest = os.path.normpath(os.path.join(v.AQUI, "..", "marca", "saida", "miniatura_agente_radar.jpg"))
img.save(dest, quality=92)
img.crop((0, 240, 1080, 1680)).resize((540, 720)).save(os.path.join(out, "recorte34.jpg"))
print("ok", dest)
