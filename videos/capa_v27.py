"""Capa do v27 (estilo v2): você atrás da carreta com a seta da esquerda acesa."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v27_seta_caminhao as v, grafico2 as g2
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
st = v.estado(2.0)
st["rig"]["on"] = True; st["car"]["cara"] = "nervoso"
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True)
proj = json.load(open(os.path.join(out, "proj.json")))[0]
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
v.titulo(img, [[("PASSA OU", v.BRANCO)], [("ESPERA?", v.VERMELHO)]], 150, 9, tam=200)
g2.aponta(img, "SETA DA ESQUERDA", tuple(proj[0][:2]), (v.W * 0.47, proj[0][1] - 330), 1.0, tam=76)
g2.carimbo(img, ["ELE TÁ TE", "DEIXANDO?"], v.W * 0.5, 1560, 1.0, tam=100, rot=-8)
dest = os.path.normpath(os.path.join(v.AQUI, "..", "marca", "saida", "miniatura_seta_caminhao.jpg"))
img.save(dest, quality=92)
print("ok", dest)
