"""Capa do v26 (estilo v2): conversível estacionado com poça colorida embaixo e as gotas de cor."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v26_carro_pingando as v, grafico2 as g2
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
st = v.estado(0.5)
st["poca"]["cor"] = "#3fbf4a"
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True)
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
v.titulo(img, [[("QUAL A COR", v.BRANCO)], [("DA POÇA?", v.VERMELHO)]], 150, 9, tam=190)
from PIL import ImageDraw
d = ImageDraw.Draw(img)
for i, (c, x) in enumerate([("#cfe9f7", 0.14), ("#3fbf4a", 0.32), ("#4a2c12", 0.5), ("#d8333a", 0.68), ("#e3c23a", 0.86)]):
    gx, gy, r = v.W * x, 1270, 72
    rgb = v._hex(c)
    d.polygon([(gx, gy - r * 2.05), (gx - r * 0.93, gy - r * 0.38), (gx + r * 0.93, gy - r * 0.38)], fill=rgb)
    d.ellipse([gx - r, gy - r, gx + r, gy + r], fill=rgb, outline=v.PRETO, width=8)
    d.line([(gx - r * 0.95, gy - r * 0.35), (gx, gy - r * 2.05), (gx + r * 0.95, gy - r * 0.35)], fill=v.PRETO, width=8)
    d.ellipse([gx - r * 0.55, gy - r * 0.55, gx - r * 0.55 + 26, gy - r * 0.55 + 40], fill=(255, 255, 255))
g2.carimbo(img, ["NORMAL OU", "PROBLEMA?"], v.W * 0.5, 1560, 1.0, tam=100, rot=-8)
dest = os.path.normpath(os.path.join(v.AQUI, "..", "marca", "saida", "miniatura_carro_pingando.jpg"))
img.save(dest, quality=92)
print("ok", dest)
