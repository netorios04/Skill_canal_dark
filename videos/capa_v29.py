"""Capa do v29 (estilo v2): conversível descendo a serra, alavanca em N vermelha."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v29_cambio_serra as v, grafico2 as g2
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
st = v.estado(0.5)
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True)
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
v.titulo(img, [[("SERRA EM N", v.BRANCO)], [("ECONOMIZA?", v.VERMELHO)]], 290, 9, tam=170)
v.colar(img, v.alavanca(2, v.VERMELHO), v.W * 0.82, 1010, 0.85)
g2.carimbo(img, ["É O", "CONTRÁRIO"], v.W * 0.5, 1450, 1.0, tam=110, rot=-8)
dest = os.path.normpath(os.path.join(v.AQUI, "..", "marca", "saida", "miniatura_cambio_serra.jpg"))
img.save(dest, quality=92)
print("ok", dest)
