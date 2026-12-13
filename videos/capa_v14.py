"""Capa do v14: carro acelerando na rodovia + velocímetro no vermelho + título."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v14_acelerador as v
import painel
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
t = v.M["sozinho"]
st = v.estado(t)
cz, cx = st["car"]["z"], st["car"]["x"]
st["cam"] = {"x": cx - 2.6, "y": 2.6, "z": cz + 8.0, "lx": cx - 0.4, "ly": 0.6, "lz": cz - 3, "fov": 50}
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True)
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
v.titulo(img, [[("ACELERADOR", v.BRANCO)], [("TRAVOU!", v.VERMELHO)]], 200, 9, tam=140)
vel = painel.velocimetro(160); vel = vel.resize((int(vel.width * 1.1), int(vel.height * 1.1)), Image.LANCZOS)
painel.colar(img, vel, v.W / 2, 1330, 9)
dest = os.path.join(os.path.dirname(v.TMP), "..", "marca", "saida", "miniatura_acelerador.jpg")
img.save(os.path.normpath(dest), quality=92)
print("ok", os.path.normpath(dest))
