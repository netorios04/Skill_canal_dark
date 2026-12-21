"""Capa do v32 (estilo v2): você cercado à noite, um carro freando na frente e outro colado do lado. Tudo entre y 260 e 1660 (recorte 3:4)."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v32_cerco as v, grafico2 as g2
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
st = v.estado(0.3)
eu = st["car"]; cz = eu["z"]
st["cam"] = {"x": eu["x"] + 2.6, "y": 6.0, "z": cz + 10.5, "lx": eu["x"] - 1.3, "ly": 0.6, "lz": cz - 4.0, "fov": 50}
eu["cara"] = "nervoso"
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True, stdout=subprocess.DEVNULL)
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
v.titulo(img, [[("VOCÊ", v.BRANCO)], [("FREIA?", v.VERMELHO)]], 290, 9, tam=175)
g2.etiqueta(img, "UM NA FRENTE · OUTRO DO LADO", v.W / 2, 700, 1.0, tam=54)
g2.carimbo(img, ["GOLPE NA", "ESTRADA"], v.W * 0.58, 1470, 1.0, tam=92, rot=-8)
dest = os.path.normpath(os.path.join(v.AQUI, "..", "marca", "saida", "miniatura_cerco.jpg"))
img.save(dest, quality=92)
img.crop((0, 240, 1080, 1680)).save(os.path.join(out, "recorte34.jpg"))
print("ok", dest)
