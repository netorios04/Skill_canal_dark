"""Capa do v31 (estilo v2): a viatura apagada furando o vermelho rumo à sua porta. Tudo entre y 260 e 1660 (recorte 3:4 do TikTok)."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v31_viatura as v, grafico2 as g2
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
st = v.estado(1.35)
eu = st["car"]; cz = eu["z"]
st["cam"] = {"x": eu["x"] + 1.5, "y": 6.5, "z": cz + 10, "lx": eu["x"] - 4.5, "ly": 0.5, "lz": cz - 6, "fov": 50}
eu["cara"] = "susto"
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True)
proj = json.load(open(os.path.join(out, "proj.json")))[0]
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
v.titulo(img, [[("QUEM TÁ", v.BRANCO)], [("ERRADO?", v.VERMELHO)]], 290, 9, tam=165)
g2.etiqueta(img, "SEM SIRENE · SEM LUZ", v.W / 2, 690, 1.0, tam=60)
g2.carimbo(img, ["VIATURA", "NO VERMELHO"], v.W * 0.6, 1480, 1.0, tam=88, rot=-8)
dest = os.path.normpath(os.path.join(v.AQUI, "..", "marca", "saida", "miniatura_viatura.jpg"))
img.save(dest, quality=92)
img.crop((0, (1920 - 1440) // 2, 1080, (1920 + 1440) // 2)).save(os.path.join(out, "recorte34.jpg"))
print("ok", dest)
