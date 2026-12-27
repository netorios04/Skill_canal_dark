"""Capa do v39: você e o tiozão chegando juntos no cruzamento sem placa. Tudo entre y 260 e 1660 (recorte 3:4)."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x"]
import v39_cruzamento_tiozao as v, grafico2 as g2
from PIL import Image
out = os.path.join(v.TMP, "capa"); os.makedirs(out, exist_ok=True)
st = v.estado(0.0)
st["tio"]["z"] = v.ZTI + 6.5; st["car"]["x"] = v.XE + 3.2
st["tio"]["cara"] = "ri"; st["car"]["cara"] = "susto"; st["car"]["freio"] = True
st["cam"] = {"x": -4.5, "y": 9.5, "z": v.ZC + 22.0, "lx": 3.6, "ly": 0.5, "lz": v.ZC + 1.0, "fov": 50}
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(v.MOTOR3D, "render3d.js"), os.path.join(out, "e.json"), out], check=True, stdout=subprocess.DEVNULL)
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
v.titulo(img, [[("QUEM", v.BRANCO)], [("PAGA?", v.VERMELHO)]], 290, 9, tam=175)
g2.etiqueta(img, "SEM PLACA E SEM SEMÁFORO", v.W / 2, 700, 1.0, tam=58)
g2.carimbo(img, ["CHEGARAM", "JUNTOS"], v.W * 0.36, 1480, 1.0, tam=90, rot=-8)
dest = os.path.normpath(os.path.join(v.AQUI, "..", "marca", "saida", "miniatura_cruzamento_tiozao.jpg"))
img.save(dest, quality=92)
img.crop((0, 240, 1080, 1680)).resize((540, 720)).save(os.path.join(out, "recorte34.jpg"))
print("ok", dest)
