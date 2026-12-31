"""Capa do v42: carro quebrado na BR de noite, pisca-alerta, você no celular. Tudo entre y 260 e 1660 (recorte 3:4)."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v42_quebrou_br as v, grafico2 as g2
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
st = v.estado(0.0)
st["car"]["on"] = True
st["escudo"] = None
st["cars"] = [{"x": 1.8, "z": 14.0, "yaw": 0.0, "cor": "#3a6ea5", "farol": True}]
st["cam"] = {"x": -0.6, "y": 5.0, "z": 13.0, "lx": 5.0, "ly": 1.1, "lz": -3.0, "fov": 46}
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True, stdout=subprocess.DEVNULL)
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
v.titulo(img, [[("ONDE", v.BRANCO)], [("VOCÊ TÁ?", v.VERMELHO)]], 290, 9, tam=160)
g2.balao(img, "191, onde você está?", (v.W * 0.62, 1000), 1.0, tam=58, lado=1, dy=-200)
g2.etiqueta(img, "QUEBROU NA BR, DE NOITE", v.W / 2, 1540, 1.0, tam=54)
dest = os.path.normpath(os.path.join(v.AQUI, "..", "marca", "saida", "miniatura_quebrou_br.jpg"))
img.save(dest, quality=92)
img.crop((0, 240, 1080, 1680)).resize((540, 720)).save(os.path.join(out, "recorte34.jpg"))
print("ok", dest)
