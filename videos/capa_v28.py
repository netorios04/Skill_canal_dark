"""Capa do v28 (estilo v2): conversível boiando no rio, você nervoso empurrando a porta, setas de pressão."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v28_carro_agua as v, grafico2 as g2
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
st = v.estado(2.2)
st["car"]["cara"] = "susto"; st["car"]["porta"] = 0.0
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True)
proj = json.load(open(os.path.join(out, "proj.json")))[0]
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
P = lambda i: tuple(proj[i][:2])
v.setas_pressao(img, P(1), 0.0)
v.titulo(img, [[("ABRE A", v.BRANCO)], [("PORTA?", v.VERMELHO)]], 150, 9, tam=200)
g2.carimbo(img, ["CAIU NA", "ÁGUA"], v.W * 0.5, 1560, 1.0, tam=110, rot=-8)
dest = os.path.normpath(os.path.join(v.AQUI, "..", "marca", "saida", "miniatura_carro_agua.jpg"))
img.save(dest, quality=92)
print("ok", dest)
