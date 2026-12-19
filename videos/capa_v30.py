"""Capa do v30 (estilo v2): painel com a setinha da bomba piscando, carro no posto ao fundo."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v30_setinha_bomba as v, grafico2 as g2
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
st = v.estado(9.0)
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True)
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
v.titulo(img, [[("PRA QUE", v.BRANCO)], [("SERVE?", v.VERMELHO)]], 290, 9, tam=200)
v.colar(img, v.painel_comb(0.45, "esq", 0.1), v.W / 2, 935, 0.82)
g2.aponta(img, "ESSA SETINHA", (v.W / 2 - 131, 1078), (v.W * 0.27, 1305), 1.0, tam=66)
g2.carimbo(img, ["QUASE NINGUÉM", "SABE"], v.W * 0.5, 1450, 1.0, tam=100, rot=-8)
dest = os.path.normpath(os.path.join(v.AQUI, "..", "marca", "saida", "miniatura_setinha_bomba.jpg"))
img.save(dest, quality=92)
print("ok", dest)
