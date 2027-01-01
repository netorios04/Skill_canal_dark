"""Capa do v43: vaga de idoso vazia no mercado lotado, você do lado. Tudo entre y 260 e 1660 (recorte 3:4)."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v43_vaga_idoso as v, grafico2 as g2
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
st = v.estado(0.0)
st["car"]["cara"] = "normal"
st["cam"] = {"x": 7.5, "y": 6.0, "z": -9.0, "lx": 1.6, "ly": 0.6, "lz": -23.0, "fov": 48}
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True, stdout=subprocess.DEVNULL)
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
v.titulo(img, [[("VOCÊ", v.BRANCO)], [("PARA?", v.VERMELHO)]], 290, 9, tam=175)
g2.etiqueta(img, "SÓ 2 MINUTINHOS PRA COMPRAR PÃO", v.W / 2, 1540, 1.0, tam=46)
dest = os.path.normpath(os.path.join(v.AQUI, "..", "marca", "saida", "miniatura_vaga_idoso.jpg"))
img.save(dest, quality=92)
img.crop((0, 240, 1080, 1680)).resize((540, 720)).save(os.path.join(out, "recorte34.jpg"))
print("ok", dest)
