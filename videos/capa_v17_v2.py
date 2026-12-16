"""Capa do v17 no estilo v2: caçamba de brita, pedra voando, contorno de desenho, CRÉC! + título branco/vermelho."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v17_pedra as v, grafico2 as g2
from PIL import Image
out = os.path.join(v.TMP, "capa_v2"); os.makedirs(out, exist_ok=True)
t = 1.6
st = v.estado(t)
cz, cx = st["car"]["z"], st["car"]["x"]
st["cars"] = []; st["look"] = "v2"; st["contorno"] = True
st["cam"] = {"x": cx - 1.4, "y": 4.4, "z": cz + 9.5, "lx": cx - 0.3, "ly": 1.4, "lz": cz - 10, "fov": 46}
p = [q for q in st["pedras"]][-1] if st["pedras"] else None
st["proj"] = [[p["x"], p["y"], p["z"]]] if p else []
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True)
proj = json.load(open(os.path.join(out, "proj.json")))[0]
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
if proj:
    g2.onomatopeia(img, "CRÉC!", 270, 1130, 0.3, tam=150, rot=-10)
v.titulo(img, [[("QUEM PAGA?", v.VERMELHO)], [("PEDRA DO", v.BRANCO)], [("CAMINHÃO", v.BRANCO)]], 180, 9, tam=130)
dest = os.path.normpath(os.path.join(v.AQUI, "..", "marca", "saida", "miniatura_pedra_v2.jpg"))
img.save(dest, quality=92)
print("ok", dest)
