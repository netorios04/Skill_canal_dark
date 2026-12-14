"""Capa do v16: rodovia à noite, motorista cochilando + cronômetro do segundo errado + título."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v16_sono as v
import painel
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
t = v.M["corpo"] + 1.2
st = v.estado(t)
cz, cx = st["car"]["z"], st["car"]["x"]
st["car"]["cabeca"] = 0.6; st["car"]["x"] = 0.2; st["car"]["yaw"] = -0.12; st["cars"] = []
cx = 0.2
st["cam"] = {"x": cx - 3.0, "y": 6.0, "z": cz + 12.0, "lx": cx + 0.4, "ly": 0.0, "lz": cz - 7, "fov": 44}
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True)
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
v.titulo(img, [[("DORMIU", v.BRANCO)], [("3 SEGUNDOS", v.VERMELHO)]], 200, 9, tam=140)
cr = painel.cronometro(2.9); cr = cr.resize((cr.width * 4 // 5, cr.height * 4 // 5), Image.LANCZOS)
painel.colar(img, cr, v.W / 2, 1420, 9)
dest = os.path.normpath(os.path.join(v.AQUI, "..", "marca", "saida", "miniatura_sono.jpg"))
img.save(dest, quality=92)
print("ok", dest)
