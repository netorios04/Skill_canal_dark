#!/usr/bin/env python3
"""Gera avatar (800x800) e banners (2560x1440) do canal a partir dos renders 3D em _av/ e _bn/."""
import os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "motor"))
import motor
motor.S = 1
from motor import cartao, AMARELO, PRETO, BRANCO, F_XBOLD

NOMES = {
    "segundo_errado":   (["SEGUNDO", "ERRADO"],   "Um segundo errado no trânsito muda tudo."),
    "na_hora_do_susto": (["NA HORA", "DO SUSTO"], "O que fazer quando o instinto erra."),
    "o_lado_cego":      (["O LADO", "CEGO"],      "O que você não vê no trânsito."),
}
OUT = os.path.join(AQUI, "saida"); os.makedirs(OUT, exist_ok=True)

# avatar: render quadrado + anel amarelo e preto
av = Image.open(os.path.join(AQUI, "_av", "000001.jpg")).convert("RGB").resize((800, 800), Image.LANCZOS)
d = ImageDraw.Draw(av)
d.ellipse([14, 14, 786, 786], outline=AMARELO, width=34)
d.ellipse([4, 4, 796, 796], outline=PRETO, width=12)
d.ellipse([46, 46, 754, 754], outline=PRETO, width=6)
av.save(os.path.join(OUT, "avatar.png"))
prev = av.copy(); m = Image.new("L", av.size, 0); ImageDraw.Draw(m).ellipse([0, 0, 799, 799], fill=255)
circ = Image.new("RGB", av.size, (255, 255, 255)); circ.paste(prev, (0, 0), m); circ.save(os.path.join(OUT, "avatar_previa_redonda.png"))

bg = Image.open(os.path.join(AQUI, "_bn", "000001.jpg")).convert("RGB")
for slug, (linhas, tag) in NOMES.items():
    img = bg.copy()
    placa = cartao(linhas, tam=108)
    sub = cartao([tag], fundo=PRETO, cor_txt=BRANCO, tam=34, pad=16, fonte=F_XBOLD)
    x0, ytop = 540, 520
    total = placa.height + 14 + sub.height
    y = 508 + (423 - total) // 2
    for el, yy in ((placa, y), (sub, y + placa.height + 14)):
        sh = Image.new("RGBA", el.size, (0, 0, 0, 0)); sh.putalpha(el.split()[-1].point(lambda a: a * 0.45))
        img.paste(sh.filter(ImageFilter.GaussianBlur(10)), (x0 + 8, yy + 12), sh.filter(ImageFilter.GaussianBlur(10)))
        img.paste(el, (x0, yy), el)
    img.save(os.path.join(OUT, f"banner_{slug}.png"))
    print(slug, placa.size, sub.size)
