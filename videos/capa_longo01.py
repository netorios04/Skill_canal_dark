"""Capa 16:9 do vídeo longo 01 (10 multas): cachorro voando na freada, motorista assustado, título branco/vermelho."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
arg = sys.argv[1:]; sys.argv = ["x"]
import longo01_multas as L, grafico2 as g2, motor
from PIL import Image
motor.W, motor.H, motor.S = 1920, 1080, 1
out = os.path.join(L.TMP, "capa"); os.makedirs(out, exist_ok=True)
I = L.IT[4]
t = I["freada"] + 1.2
c = L.carro_av(t - I["t"], v=10, cara="susto", cao={"voa": 0.8, "fase": t})
cx, cz = c["x"], c["z"]
st = L.base("av", c, cam=L.CAM(cx - 3.4, 2.7, cz - 4.4, cx + 1.7, 1.45, cz + 0.4, 38))
st["cars"] = []
json.dump([st], open(os.path.join(out, "e.json"), "w"))
subprocess.run(["node", os.path.join(L.AQUI, "..", "motor3d", "render3d.js"), os.path.join(out, "e.json"), out, "1920", "1080"], check=True)
img = Image.open(os.path.join(out, "000001.jpg")).convert("RGB")
g2.onomatopeia(img, "IIHHH!", 1640, 170, 0.3, tam=130, rot=8)
motor.W = 1040  # centraliza o título na metade esquerda
motor.titulo(img, [[("10 COISAS", L.BRANCO)], [("QUE DÃO", L.BRANCO)], [("MULTA", L.VERMELHO)]], 150, 8, tam=170)
motor.W = 1920
g2.carimbo(img, ["E QUASE", "NINGUÉM SABE"], 520, 880, 1.0, cor=L.VERMELHO, tam=62, rot=-6)
dest = os.path.normpath(os.path.join(L.AQUI, "..", "marca", "saida", "miniatura_longo01.jpg"))
img.save(dest, quality=92)
print("ok", dest)
