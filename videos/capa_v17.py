"""Capa do v17: dia claro, caçamba de brita à frente, pedra voando no para-brisa + título."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v17_pedra as v
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
t = float(os.environ.get("TC", "1.6"))
st = v.estado(t)
cz, cx = st["car"]["z"], st["car"]["x"]
st["cars"] = []
st["cam"] = {"x": cx - 1.4, "y": 4.4, "z": cz + 9.5, "lx": cx - 0.3, "ly": 1.4, "lz": cz - 10, "fov": 46}
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True)
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
v.titulo(img, [[("QUEM PAGA?", v.VERMELHO)], [("PEDRA DO", v.BRANCO)], [("CAMINHÃO", v.BRANCO)]], 180, 9, tam=130)
dest = os.path.normpath(os.path.join(v.AQUI, "..", "marca", "saida", "miniatura_pedra.jpg"))
img.save(dest, quality=92)
print("ok", dest)
