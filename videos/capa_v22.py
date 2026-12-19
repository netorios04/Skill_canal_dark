"""Capa do v22 (estilo v2): a árvore acabando de cair em cima do conversível estacionado."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v22_arvore as v, grafico2 as g2
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
st = v.estado(2.4)
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True)
proj = json.load(open(os.path.join(out, "proj.json")))[0]
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
if proj[0][2]:
    g2.onomatopeia(img, "CRAAASH!", v.W * 0.5, proj[0][1] - 420, 0.3, tam=150, rot=-8)
v.titulo(img, [[("QUEM", v.BRANCO)], [("PAGA?", v.VERMELHO)]], 290, 9, tam=200)
g2.carimbo(img, ["ÁRVORE NO", "SEU CARRO"], v.W * 0.5, 1450, 1.0, tam=92, rot=-8)
dest = os.path.normpath(os.path.join(v.AQUI, "..", "marca", "saida", "miniatura_arvore.jpg"))
img.save(dest, quality=92)
print("ok", dest)
