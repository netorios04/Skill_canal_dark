"""
Motor de animação por código para shorts de trânsito (vista de cima).
Tudo é desenhado com Pillow: estrada, veículos, setas, faróis, cartões de título e legendas.
Renderiza em 2x (supersampling) e reduz para 1080x1920 para bordas suaves.
"""
import math, os, random, subprocess, json, wave
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
S = 2                      # supersampling
FPS = 30
FONT_DIR = "/usr/share/fonts/opentype/inter/"
F_BLACK = FONT_DIR + "Inter-Black.otf"
F_XBOLD = FONT_DIR + "Inter-ExtraBold.otf"

# paleta (cores de placa de trânsito)
AMARELO = (255, 205, 0)
PRETO = (17, 17, 17)
BRANCO = (255, 255, 255)
VERDE = (22, 163, 74)
VERMELHO = (220, 38, 38)
AZUL = (37, 99, 235)
LARANJA = (255, 150, 0)
ASFALTO = (58, 61, 66)
GRAMA = (86, 160, 72)
GRAMA2 = (74, 145, 62)

# geometria da estrada (coordenadas lógicas 1080x1920)
ROAD_L, ROAD_R = 270, 810
LANE_ESQ, LANE_DIR = 405, 675


def font(path, size):
    return _font(path, int(size * S))


@lru_cache(maxsize=64)
def _font(path, px):
    return ImageFont.truetype(path, px)


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def lerp(a, b, x):
    return a + (b - a) * x


# ---------------------------------------------------------------- fundo
@lru_cache(maxsize=1)
def tile_estrada():
    """Faixa de estrada repetível (altura H), desenhada em 2x."""
    img = Image.new("RGB", (W * S, H * S), GRAMA)
    d = ImageDraw.Draw(img)
    rnd = random.Random(7)
    # listras de grama
    for y in range(0, H, 160):
        d.rectangle([0, y * S, W * S, (y + 80) * S], fill=GRAMA2)
    # acostamento + asfalto
    d.rectangle([(ROAD_L - 26) * S, 0, (ROAD_R + 26) * S, H * S], fill=(110, 110, 105))
    d.rectangle([ROAD_L * S, 0, ROAD_R * S, H * S], fill=ASFALTO)
    # bordas brancas contínuas
    for x in (ROAD_L + 14, ROAD_R - 14):
        d.rectangle([(x - 5) * S, 0, (x + 5) * S, H * S], fill=(235, 235, 235))
    # árvores (periódicas no tile)
    for _ in range(14):
        lado = rnd.choice([0, 1])
        x = rnd.randint(40, ROAD_L - 80) if lado == 0 else rnd.randint(ROAD_R + 80, W - 40)
        y = rnd.randint(0, H)
        r = rnd.randint(38, 62)
        for yy in (y, y - H, y + H):
            d.ellipse([(x - r + 10) * S, (yy - r + 14) * S, (x + r + 10) * S, (yy + r + 14) * S], fill=(50, 95, 45))
            d.ellipse([(x - r) * S, (yy - r) * S, (x + r) * S, (yy + r) * S], fill=(40, 120, 50))
            d.ellipse([(x - r * .55) * S, (yy - r * .7) * S, (x + r * .25) * S, (yy - r * .05) * S], fill=(70, 150, 70))
    return img


def desenhar_fundo(base, scroll):
    tile = tile_estrada()
    off = int(scroll * S) % (H * S)
    base.paste(tile, (0, off - H * S))
    base.paste(tile, (0, off))
    d = ImageDraw.Draw(base)
    # faixa central amarela tracejada (permite ultrapassagem)
    per = 150
    o = scroll % per
    cx = (ROAD_L + ROAD_R) / 2
    y = -per + o
    while y < H + per:
        d.rounded_rectangle([(cx - 7) * S, y * S, (cx + 7) * S, (y + 80) * S], radius=4 * S, fill=AMARELO)
        y += per


# ---------------------------------------------------------------- sprites
def _sombra(sprite, blur=10, alpha=110, dx=10, dy=14):
    a = sprite.split()[-1].point(lambda v: alpha if v > 0 else 0)
    sh = Image.new("RGBA", (sprite.width + 80 * S, sprite.height + 80 * S), (0, 0, 0, 0))
    m = Image.new("L", sh.size, 0)
    m.paste(a, (40 * S + dx * S, 40 * S + dy * S))
    m = m.filter(ImageFilter.GaussianBlur(blur * S))
    sh.putalpha(m)
    sh.alpha_composite(sprite, (40 * S, 40 * S))
    return sh


@lru_cache(maxsize=8)
def sprite_carro(cor, inv=False):
    w, h = 96, 176
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    escuro = tuple(int(c * .7) for c in cor)
    d.rounded_rectangle([0, 0, w * S, h * S], radius=30 * S, fill=cor)
    d.rounded_rectangle([8 * S, 46 * S, (w - 8) * S, 128 * S], radius=18 * S, fill=escuro)      # teto
    d.rounded_rectangle([12 * S, 30 * S, (w - 12) * S, 62 * S], radius=10 * S, fill=(160, 210, 240))   # para-brisa
    d.rounded_rectangle([14 * S, 122 * S, (w - 14) * S, 146 * S], radius=8 * S, fill=(130, 180, 210))  # vidro traseiro
    for x in (10, w - 26):  # faróis
        d.rounded_rectangle([x * S, 4 * S, (x + 16) * S, 14 * S], radius=4 * S, fill=(255, 250, 220))
    for x in (8, w - 26):   # lanternas
        d.rounded_rectangle([x * S, (h - 12) * S, (x + 18) * S, (h - 4) * S], radius=3 * S, fill=(200, 20, 20))
    if inv:
        im = im.rotate(180)
    return _sombra(im)


@lru_cache(maxsize=2)
def sprite_caminhao():
    w, cab, gap, carr = 132, 128, 10, 400
    h = cab + gap + carr
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # cabine
    d.rounded_rectangle([4 * S, 0, (w - 4) * S, cab * S], radius=22 * S, fill=(30, 90, 200))
    d.rounded_rectangle([14 * S, 14 * S, (w - 14) * S, 44 * S], radius=8 * S, fill=(160, 210, 240))
    d.rounded_rectangle([14 * S, 56 * S, (w - 14) * S, (cab - 10) * S], radius=10 * S, fill=(20, 70, 170))
    for x in (10, w - 30):
        d.rounded_rectangle([x * S, 3 * S, (x + 20) * S, 11 * S], radius=3 * S, fill=(255, 250, 220))
    # engate
    d.rectangle([(w / 2 - 12) * S, cab * S, (w / 2 + 12) * S, (cab + gap) * S], fill=(40, 40, 40))
    # carreta
    y0 = cab + gap
    d.rounded_rectangle([0, y0 * S, w * S, h * S], radius=8 * S, fill=(236, 236, 230))
    for i in range(1, 8):
        yy = y0 + i * carr / 8
        d.line([6 * S, yy * S, (w - 6) * S, yy * S], fill=(205, 205, 198), width=3 * S)
    d.rectangle([0, (h - 8) * S, w * S, h * S], fill=(90, 90, 90))
    return _sombra(im, blur=12, dx=12, dy=16), (w, h, cab, gap)


def colar_centro(base, sprite, cx, cy):
    """cx, cy lógicos = centro do veículo (sprite tem 40px de margem de sombra)."""
    x = int(cx * S - (sprite.width - 80 * S) / 2 - 40 * S)
    y = int(cy * S - (sprite.height - 80 * S) / 2 - 40 * S)
    base.paste(sprite, (x, y), sprite)


@lru_cache(maxsize=8)
def sprite_brilho(raio, cor):
    r = raio * S
    im = Image.new("RGBA", (r * 4, r * 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([r, r, r * 3, r * 3], fill=cor + (200,))
    im = im.filter(ImageFilter.GaussianBlur(r * .45))
    d = ImageDraw.Draw(im)
    d.ellipse([r * 1.6, r * 1.6, r * 2.4, r * 2.4], fill=(255, 255, 230, 255))
    return im


def brilho(base, cx, cy, raio=22, cor=LARANJA):
    g = sprite_brilho(raio, cor)
    base.paste(g, (int(cx * S - g.width / 2), int(cy * S - g.height / 2)), g)


def pisca_on(t, hz=1.7):
    return (t * hz) % 1.0 < 0.55


@lru_cache(maxsize=2)
def sprite_facho(compr=300):
    w0, w1 = 40, 170
    im = Image.new("RGBA", ((w1 + 60) * S, (compr + 60) * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = (w1 + 60) / 2
    d.polygon([((cx - w0 / 2) * S, (compr + 30) * S), ((cx + w0 / 2) * S, (compr + 30) * S),
               ((cx + w1 / 2) * S, 30 * S), ((cx - w1 / 2) * S, 30 * S)], fill=(255, 250, 200, 150))
    return im.filter(ImageFilter.GaussianBlur(14 * S))


def facho(base, cx, y_frente, compr=300):
    f = sprite_facho(compr)
    base.paste(f, (int(cx * S - f.width / 2), int((y_frente - compr - 30) * S)), f)


# ---------------------------------------------------------------- veículos com luzes
CARRO_W, CARRO_H = 96, 176


def carro(base, cx, cy, cor=VERMELHO, seta=None, t=0.0, inv=False):
    """seta: None | 'esq' | 'dir' | 'alerta'"""
    colar_centro(base, sprite_carro(cor, inv), cx, cy)
    if seta and pisca_on(t):
        lados = {"esq": [-1], "dir": [1], "alerta": [-1, 1]}[seta]
        for s in lados:
            for yy in (cy - CARRO_H / 2 + 8, cy + CARRO_H / 2 - 8):
                brilho(base, cx + s * (CARRO_W / 2 - 6), yy, 20)


def caminhao(base, cx, cy, seta=None, t=0.0, farol=False):
    spr, (w, h, cab, gap) = sprite_caminhao()
    topo = cy - h / 2
    if farol:
        for dx in (-w / 2 + 20, w / 2 - 20):
            facho(base, cx + dx, topo + 4, 320)
    colar_centro(base, spr, cx, cy)
    if farol:
        for dx in (-w / 2 + 20, w / 2 - 20):
            brilho(base, cx + dx, topo + 7, 30, (255, 245, 200))
    if seta and pisca_on(t):
        lados = {"esq": [-1], "dir": [1], "alerta": [-1, 1]}[seta]
        for s in lados:
            for yy in (topo + 16, cy + h / 2 - 12):
                brilho(base, cx + s * (w / 2 - 2), yy, 26)


# ---------------------------------------------------------------- setas de trajetória
def bezier(p0, p1, p2, p3, n=60):
    pts = []
    for i in range(n + 1):
        u = i / n
        a = (1 - u) ** 3; b = 3 * u * (1 - u) ** 2; c = 3 * u * u * (1 - u); e = u ** 3
        pts.append((a * p0[0] + b * p1[0] + c * p2[0] + e * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + e * p3[1]))
    return pts


def seta_trajeto(base, pts, prog, cor, largura=16):
    d = ImageDraw.Draw(base)
    n = max(2, int(len(pts) * ease(prog)))
    pp = pts[:n]
    # tracejado
    for i in range(0, len(pp) - 1, 3):
        a, b = pp[i], pp[min(i + 2, len(pp) - 1)]
        d.line([a[0] * S, a[1] * S, b[0] * S, b[1] * S], fill=cor, width=largura * S)
        d.ellipse([(a[0] - largura / 2) * S, (a[1] - largura / 2) * S, (a[0] + largura / 2) * S, (a[1] + largura / 2) * S], fill=cor)
    if n >= 3:
        (x1, y1), (x2, y2) = pp[-3], pp[-1]
        ang = math.atan2(y2 - y1, x2 - x1)
        L = 46
        p = [(x2 + math.cos(ang) * 18, y2 + math.sin(ang) * 18),
             (x2 + math.cos(ang + 2.5) * L, y2 + math.sin(ang + 2.5) * L),
             (x2 + math.cos(ang - 2.5) * L, y2 + math.sin(ang - 2.5) * L)]
        d.polygon([(a * S, b * S) for a, b in p], fill=cor)


def xis(base, cx, cy, tam, prog):
    if prog <= 0:
        return
    d = ImageDraw.Draw(base)
    k = ease(prog) * tam
    for s in (1, -1):
        d.line([(cx - k) * S, (cy - s * k) * S, (cx + k) * S, (cy + s * k) * S], fill=BRANCO, width=44 * S)
    for s in (1, -1):
        d.line([(cx - k) * S, (cy - s * k) * S, (cx + k) * S, (cy + s * k) * S], fill=VERMELHO, width=30 * S)


# ---------------------------------------------------------------- textos
def texto_tam(txt, f):
    b = f.getbbox(txt)
    return b[2] - b[0], b[3] - b[1], b


def cartao(linhas, fundo=AMARELO, cor_txt=PRETO, tam=86, pad=36, raio=30, badge=None, fonte=F_BLACK):
    """Cartão RGBA (2x) com várias linhas centralizadas. badge = número no círculo à esquerda."""
    f = font(fonte, tam)
    medidas = [texto_tam(l, f) for l in linhas]
    lh = int(tam * 1.12 * S)
    tw = max(m[0] for m in medidas)
    bw = int(tam * 1.25 * S) if badge else 0
    w = tw + 2 * pad * S + (bw + pad * S if badge else 0)
    h = lh * len(linhas) + 2 * pad * S
    im = Image.new("RGBA", (w + 24 * S, h + 24 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([12 * S, 18 * S, w + 12 * S, h + 18 * S], radius=raio * S, fill=(0, 0, 0, 120))
    d.rounded_rectangle([6 * S, 6 * S, w + 6 * S, h + 6 * S], radius=raio * S, fill=fundo, outline=PRETO, width=6 * S)
    x0 = 6 * S + pad * S
    if badge:
        cy = 6 * S + h / 2
        d.ellipse([x0, cy - bw / 2, x0 + bw, cy + bw / 2], fill=PRETO)
        fb = font(F_BLACK, tam * .8)
        bt = texto_tam(str(badge), fb)
        d.text((x0 + bw / 2 - bt[0] / 2 - bt[2][0], cy - bt[1] / 2 - bt[2][1]), str(badge), font=fb, fill=fundo)
        x0 += bw + pad * S
    for i, (l, m) in enumerate(zip(linhas, medidas)):
        y = 6 * S + pad * S + i * lh + (lh - m[1]) / 2 - m[2][1]
        x = x0 + (tw - m[0]) / 2 - m[2][0]
        d.text((x, y), l, font=f, fill=cor_txt)
    return im


def colar_animado(base, img, cx, top, t, dur=0.35):
    """Entrada com 'pop' (escala) nos primeiros `dur` segundos."""
    if t < 0:
        return
    k = ease(t / dur)
    esc = 0.6 + 0.4 * k + 0.08 * math.sin(min(1, t / dur) * math.pi)
    if esc != 1:
        img = img.resize((max(1, int(img.width * esc)), max(1, int(img.height * esc))), Image.BILINEAR)
    if k < 1:
        a = img.split()[-1].point(lambda v: int(v * k))
        img = img.copy(); img.putalpha(a)
    base.paste(img, (int(cx * S - img.width / 2), int(top * S)), img)


def legenda(base, palavras, idx_ativa, y=1610, tam=74):
    """Mostra um bloco de palavras; a ativa em amarelo."""
    f = font(F_BLACK, tam)
    d = ImageDraw.Draw(base)
    esp = texto_tam(" ", f)[0] + 4 * S
    ws = [texto_tam(p, f) for p in palavras]
    total = sum(w[0] for w in ws) + esp * (len(palavras) - 1)
    x = W * S / 2 - total / 2
    for i, (p, m) in enumerate(zip(palavras, ws)):
        cor = AMARELO if i == idx_ativa else BRANCO
        d.text((x - m[2][0], y * S - m[1] / 2 - m[2][1]), p, font=f, fill=cor,
               stroke_width=9 * S, stroke_fill=PRETO)
        x += m[0] + esp


def escurecer(base, alpha):
    if alpha <= 0:
        return base
    ov = Image.new("RGB", base.size, (0, 0, 0))
    return Image.blend(base, ov, alpha)


# ---------------------------------------------------------------- áudio
def tts(texto, saida, voz, length_scale=0.9):
    subprocess.run(["python3", "-m", "piper", "-m", voz, "-f", saida, "--length-scale", str(length_scale),
                    "--sentence-silence", "0.12"], input=texto.encode(), check=True,
                   stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
    with wave.open(saida) as w:
        return w.getnframes() / w.getframerate()


def blocos_legenda(texto, max_chars=18):
    """Quebra o texto em blocos curtos de palavras para a legenda."""
    palavras = texto.split()
    blocos, atual = [], []
    for p in palavras:
        if atual and (len(" ".join(atual + [p])) > max_chars or atual[-1][-1] in ".!?:"):
            blocos.append(atual); atual = []
        atual.append(p)
    if atual:
        blocos.append(atual)
    return blocos


def tempos_palavras(texto, ini, dur):
    """Distribui o tempo da fala entre as palavras, proporcional ao tamanho (+ pausa em pontuação)."""
    palavras = texto.split()
    pesos = [len(p) + 2 + (4 if p[-1] in ".!?" else 2 if p[-1] in ",:" else 0) for p in palavras]
    tot = sum(pesos)
    t, out = ini, []
    for p, w in zip(palavras, pesos):
        d = dur * w / tot
        out.append((p, t, t + d))
        t += d
    return out


def render(frame_fn, duracao, audio, saida):
    n = int(math.ceil(duracao * FPS))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", audio, "-c:v", "libx264", "-preset", "medium", "-crf", "19",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", saida]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        im = frame_fn(i / FPS)
        p.stdin.write(im.tobytes())
        if i % 150 == 0:
            print(f"  frame {i}/{n}", flush=True)
    p.stdin.close()
    p.wait()
