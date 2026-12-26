"""Capa do v38: o tiozão cortando na frente; você jogando pro poste. Tudo entre y 260 e 1660 (recorte 3:4)."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v38_fechou_tiozao as v, grafico2 as g2
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
st = v.estado(v.TH_A - 0.3)
st["tio"]["cara"] = "ri"; st["car"]["cara"] = "susto"
eu = st["car"]
st["cam"] = {"x": eu["x"] - 3.6, "y": 5.2, "z": eu["z"] + 7.5, "lx": eu["x"] + 0.2, "ly": 0.9, "lz": eu["z"] - 7.0, "fov": 52}
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True, stdout=subprocess.DEVNULL)
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
v.titulo(img, [[("QUEM", v.BRANCO)], [("PAGA?", v.VERMELHO)]], 290, 9, tam=175)
g2.etiqueta(img, "ELE NEM ENCOSTOU", v.W / 2, 700, 1.0, tam=62)
g2.carimbo(img, ["TE FECHOU", "SEM SETA"], v.W * 0.38, 1480, 1.0, tam=86, rot=-8)
dest = os.path.normpath(os.path.join(v.AQUI, "..", "marca", "saida", "miniatura_fechou_tiozao.jpg"))
img.save(dest, quality=92)
img.crop((0, 240, 1080, 1680)).resize((540, 720)).save(os.path.join(out, "recorte34.jpg"))
print("ok", dest)
