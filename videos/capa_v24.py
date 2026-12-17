"""Capa do v24 (estilo v2): painel com a luz do óleo acesa, estrada à frente."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v24_luz_oleo as v, grafico2 as g2
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
st = v.estado(0.5)
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True)
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
pn = v.painel(0.17)
pn = pn.resize((int(pn.width * 1.08), int(pn.height * 1.08)))
img = v.colar_rgba(img, pn, v.W / 2, 1020, 9)
v.titulo(img, [[("ENCOSTA OU", v.BRANCO)], [("CONTINUA?", v.VERMELHO)]], 150, 9, tam=150)
g2.aponta(img, "ESSA LUZ", (v.W / 2 + 60, 900), (v.W * 0.7, 600), 1.0, cor=v.VERM_CLARO, tam=90)
g2.carimbo(img, ["LUZ DO ÓLEO"], v.W * 0.5, 1560, 1.0, tam=110, rot=-8)
dest = os.path.normpath(os.path.join(v.AQUI, "..", "marca", "saida", "miniatura_luz_oleo.jpg"))
img.save(dest, quality=92)
print("ok", dest)
