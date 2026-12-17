"""Capa do v25 (estilo v2): cabo de alta tensão em cima do conversível, faíscas, você assustado."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v25_fio_eletrico as v, grafico2 as g2
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
st = v.estado(0.3)
st["car"]["cara"] = "susto"
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True)
proj = json.load(open(os.path.join(out, "proj.json")))[0]
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
P = lambda i: tuple(proj[i][:2])
v.raio(img, [P(1), P(2), P(6)], 0.3, larg=10, seed=2); v.raio(img, [P(1), P(4), P(8)], 0.3, larg=10, seed=3)
g2.onomatopeia(img, "BZZZT!", P(1)[0] + 80, P(1)[1] - 330, 0.3, tam=150, rot=-8)
v.titulo(img, [[("SAI OU", v.BRANCO)], [("FICA?", v.VERMELHO)]], 150, 9, tam=200)
g2.carimbo(img, ["ALTA TENSÃO", "NO CARRO"], v.W * 0.5, 1560, 1.0, tam=96, rot=-8)
dest = os.path.normpath(os.path.join(v.AQUI, "..", "marca", "saida", "miniatura_fio_eletrico.jpg"))
img.save(dest, quality=92)
print("ok", dest)
