"""Capa do v21 (estilo v2): você na faixa vermelha de ônibus com a seta ligada, o de trás buzinando."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v21_faixa_onibus as v, grafico2 as g2
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
st = v.estado(3.3)
c = st["car"]; c["on"] = True; c["cara"] = "nervoso"
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True)
proj = json.load(open(os.path.join(out, "proj.json")))[0]
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
if proj[1][2]:
    g2.onomatopeia(img, "BIII!", proj[1][0] - 40, proj[1][1] - 260, 0.3, tam=150, rot=-8)
v.titulo(img, [[("QUEM TÁ", v.BRANCO)], [("ERRADO?", v.VERMELHO)]], 150, 9, tam=170)
g2.carimbo(img, ["FAIXA DE", "ÔNIBUS"], v.W * 0.62, 1560, 1.0, tam=92, rot=-8)
dest = os.path.normpath(os.path.join(v.AQUI, "..", "marca", "saida", "miniatura_faixa_onibus.jpg"))
img.save(dest, quality=92)
print("ok", dest)
