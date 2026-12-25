"""Capa do v35 (estilo v2): você abrindo caminho, o vilão rindo vindo pela direita e a ambulância atrás. Tudo entre y 260 e 1660 (recorte 3:4)."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v35_ambulancia_vilao as v, grafico2 as g2
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
st = v.estado(v.M["acerta"] - 0.9)
eu = st["car"]; cz = eu["z"]; vil = st["vilao"]
vil["z"] = cz + 3.4; vil["cara"] = "ri"; eu["cara"] = "nervoso"
st["amb"]["z"] = cz + 12
st["cam"] = {"x": eu["x"] + 2.6, "y": 3.3, "z": cz - 8.0, "lx": eu["x"] + 0.8, "ly": 1.1, "lz": cz + 5, "fov": 50}
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True, stdout=subprocess.DEVNULL)
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
v.titulo(img, [[("QUEM", v.BRANCO)], [("PAGA?", v.VERMELHO)]], 290, 9, tam=175)
g2.etiqueta(img, "VOCÊ ABRIU CAMINHO", v.W / 2, 700, 1.0, tam=58)
g2.carimbo(img, ["E ESSE AÍ", "BATEU"], v.W * 0.6, 1480, 1.0, tam=88, rot=-8)
dest = os.path.normpath(os.path.join(v.AQUI, "..", "marca", "saida", "miniatura_ambulancia_vilao.jpg"))
img.save(dest, quality=92)
img.crop((0, 240, 1080, 1680)).save(os.path.join(out, "recorte34.jpg"))
print("ok", dest)
