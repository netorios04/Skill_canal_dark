"""Capa do v34 (estilo v2): o cachorro caído no asfalto e você agachado com os braços estendidos. Tudo entre y 260 e 1660 (recorte 3:4)."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v34_cachorro as v, grafico2 as g2
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
st = v.estado(10.8)
dx, dz = v.DOG
st["cam"] = {"x": dx - 2.3, "y": 1.6, "z": dz - 2.2, "lx": dx + 0.1, "ly": 1.15, "lz": dz + 0.8, "fov": 54}
st["voce"]["cara"] = "nervoso"
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True, stdout=subprocess.DEVNULL)
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
v.titulo(img, [[("VOCÊ PEGA", v.BRANCO)], [("NO COLO?", v.VERMELHO)]], 290, 9, tam=150)
g2.etiqueta(img, "ATROPELADO NA SUA FRENTE", v.W / 2, 650, 1.0, tam=56)
dest = os.path.normpath(os.path.join(v.AQUI, "..", "marca", "saida", "miniatura_cachorro.jpg"))
img.save(dest, quality=92)
img.crop((0, 240, 1080, 1680)).save(os.path.join(out, "recorte34.jpg"))
print("ok", dest)
