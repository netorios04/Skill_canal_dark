#!/usr/bin/env python3
"""v43 "Vaga de idoso, só 2 minutinhos pra comprar pão. Você para?" — ESTILO V2. Mundo 'mercado' (estacionamento), guincho, idoso de bengala.
Uso: python3 v43_vaga_idoso.py [preview]"""
import os, sys, json, math, subprocess, re
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
sys.path.insert(0, os.path.join(RAIZ, "motor")); sys.path.insert(0, AQUI)
import motor
from motor import (ease, cartao, colar_animado, palavra_grande, titulo, palavra_em, alinhar_roteiro, rotulo,
                   PRETO, BRANCO, VERDE, VERMELHO, AMARELO_VIVO, W, H, FPS)
import grafico2 as g2
from PIL import Image, ImageDraw

motor.S = 1
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v43_vaga_idoso.txt")).read()
AUDIO = os.path.join(RAIZ, "audios", "v43_narracao.mp3")
PAL = alinhar_roteiro(ROTEIRO, json.load(open(os.path.join(RAIZ, "audios", "v43_palavras.json"))))
_n = lambda w: re.sub(r"[^\wà-úç]", "", w.lower())
DUR = PAL[-1][2] + 0.25
TMP = os.path.join(AQUI, "_tmp_v43"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "43_vaga_idoso.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")
PRATA = (203, 210, 218)


def T(palavra, n=1, fim=False):
    achou = [p for p in PAL if _n(p[0]) == _n(palavra)]
    return achou[n - 1][2 if fim else 1]


def _cl(x):
    return max(0.0, min(1.0, x))


M = {k: T(*v) if isinstance(v, tuple) else T(v) for k, v in {
    "tudo": "tudo", "voce": ("você", 1), "dois": ("Dois", 1), "para1": ("para", 1), "estac": ("estacionamento", 1), "vaga2": ("vaga", 2),
    "ninguem": "ninguém", "e_rap": ("É", 1), "comenta": "Comenta", "nao": ("Não", 1), "vaga3": ("Vaga", 3), "grav": "gravíssima",
    "quase": "quase", "e_carro": ("e", 3), "guinchado": "guinchado", "dois2": ("Dois", 2), "duas": "duas", "e_se": ("se", 1),
    "ficar": "ficar", "tambem1": ("Também", 1), "no": "no", "particular": "particular", "vale": "Vale", "pode2": ("pode", 2),
    "a_cred": ("credencial", 2), "nao2": ("não", 2), "usar": "Usar", "da": "dá", "entao": "Então", "voce_f": ("Você", 5)}.items()}
M["a_cred"] -= 0.3

# ------------------------------------------------------------------ geometria (mundo mercado)
VX, VZ = 1.3, -22.6                    # vaga de idoso (centro)
AZ = -16.5                             # corredor
C0 = (4.6, AZ)                         # você no corredor, do lado da vaga
T_ESTAC = M["e_rap"] - 0.05            # entra na vaga
T_SAI = M["nao"] + 0.5                 # você desce e vai pro mercado (simulação da resposta)
FILA_A = [(i * 2.6 + 1.3) for i in range(-9, 9) if i != 0]
CORES_C = ["#3a6ea5", "#e9c46a", "#8e7dbe", "#2a9d8f", "#e76f51", "#f4f4f4", "#264653", "#b5838d", "#6d6875"]


def cena(t):
    for nome, a in (("loop", M["entao"]), ("credencial", M["a_cred"]), ("mercado", M["no"] - 0.1), ("dentro", M["e_se"] - 0.15),
                    ("resposta", M["nao"] - 0.1), ("comenta", M["comenta"]), ("acontece", M["estac"] - 0.1)):
        if t >= a:
            return nome
    return "gancho"


def _bez(p, u):
    a = [(1 - u) ** 3, 3 * (1 - u) ** 2 * u, 3 * (1 - u) * u * u, u ** 3]
    return sum(c * q[0] for c, q in zip(a, p)), sum(c * q[1] for c, q in zip(a, p))


def carro(t):
    nome = cena(t)
    if nome in ("gancho", "loop") or t < T_ESTAC:
        return {"x": C0[0], "z": C0[1], "yaw": math.pi / 2}
    u = ease(_cl((t - T_ESTAC) / 2.3))
    P = [(C0[0], AZ), (VX - 0.2, AZ), (VX, AZ - 2.2), (VX, VZ)]
    x, z = _bez(P, u)
    x2, z2 = _bez(P, min(1.0, u + 0.02)) if u < 0.98 else _bez(P, 1.0)
    if u >= 0.98:
        yaw = 0.0
    else:
        yaw = math.atan2(-(x2 - x), -(z2 - z))
    return {"x": x, "z": z, "yaw": yaw}


# ------------------------------------------------------------------ câmeras
CORTES_CAM = sorted([
    (0, "alto"), (M["voce"] - 0.15, "rosto"), (M["dois"] - 0.1, "vaga"),
    (M["estac"] - 0.1, "drone"), (M["vaga2"] - 0.1, "vaga"), (M["ninguem"] - 0.1, "calcada"), (M["e_rap"] - 0.1, "lateral"),
    (M["comenta"], "alto"),
    (M["nao"] - 0.1, "alto"), (M["vaga3"] - 0.1, "porta"), (M["quase"] - 0.1, "vaga"), (M["guinchado"] - 0.9, "guincho"), (M["dois2"] - 0.1, "drone"),
    (M["e_se"] - 0.15, "dentro"), (M["tambem1"] - 0.1, "dentro2"),
    (M["no"] - 0.1, "largo"), (M["vale"] - 0.1, "alto"),
    (M["a_cred"], "idoso"), (M["usar"] - 0.1, "vaga"),
    (M["entao"], "alto")], key=lambda x: x[0])
CORTES = [c for c, _ in CORTES_CAM[1:]]
CENAS = [M["estac"] - 0.1, M["comenta"], M["nao"] - 0.1, M["e_se"] - 0.15, M["no"] - 0.1, M["a_cred"], M["entao"]]


def camera_nome(t):
    return [n for c, n in CORTES_CAM if c <= t][-1]


def camera(t, c):
    nome = camera_nome(t)
    u = t - [a for a, n in CORTES_CAM if a <= t][-1]
    if nome == "alto":
        return {"x": 9.0, "y": 8.5, "z": -5.5, "lx": 2.0, "ly": 0.5, "lz": -21.5, "fov": 50}
    if nome == "rosto":                  # você no carro, olhando pra vaga
        return {"x": c["x"] - 2.2, "y": 2.4, "z": c["z"] - 0.9, "lx": c["x"] + 0.3, "ly": 1.7, "lz": c["z"] + 0.2, "fov": 52, "pov": True}
    if nome == "vaga":
        return {"x": VX + 0.2, "y": 2.2, "z": -13.5 + 0.3 * u, "lx": VX, "ly": 1.0, "lz": -26, "fov": 52, "pov": True}
    if nome == "drone":
        return {"x": 2.0, "y": 30 + 1.5 * u, "z": -4, "lx": 2.0, "ly": 0, "lz": -17, "fov": 52}
    if nome == "calcada":
        return {"x": -7.0, "y": 1.7, "z": -27.2, "lx": 9.0, "ly": 1.1, "lz": -27.0, "fov": 48, "pov": True}
    if nome == "lateral":
        return {"x": 9.5, "y": 3.6, "z": -12.5, "lx": 2.0, "ly": 0.8, "lz": -21.0, "fov": 50}
    if nome == "porta":
        return {"x": 3.0, "y": 5.5, "z": -14.0, "lx": 0.6, "ly": 0.8, "lz": -26.5, "fov": 50}
    if nome == "guincho":
        return {"x": 7.5, "y": 7.0, "z": -5.0, "lx": 2.0, "ly": 0.8, "lz": -20.0, "fov": 50}
    if nome == "dentro":
        return {"x": VX - 0.9, "y": 2.2, "z": -26.6, "lx": VX - 0.3, "ly": 1.6, "lz": VZ + 0.6, "fov": 42, "pov": True}
    if nome == "dentro2":
        return {"x": VX + 2.6, "y": 2.4, "z": VZ - 1.0, "lx": VX - 0.4, "ly": 1.6, "lz": VZ + 0.3, "fov": 46, "pov": True}
    if nome == "largo":
        return {"x": -15.0, "y": 8.0, "z": 3.0, "lx": 0.0, "ly": 3.0, "lz": -28.0, "fov": 50}
    if nome == "idoso":
        return {"x": 3.5, "y": 3.6, "z": -18.0, "lx": -1.5, "ly": 0.8, "lz": -27.0, "fov": 50, "pov": True}
    raise ValueError(nome)


def estado(t):
    nome = cena(t)
    c = carro(t)
    dentro = nome in ("dentro",) or t < T_SAI or nome in ("gancho", "loop", "comenta", "acontece")
    car = {"x": c["x"], "z": c["z"], "yaw": c["yaw"], "roll": 0.0, "conv": True, "cara": "normal", "freio": nome in ("gancho", "loop"),
           "pisca": None, "on": False, "semMot": not dentro}
    if nome == "dentro":
        car["cara"] = "normal"
    cars = [{"x": x, "z": -22.4, "yaw": 0.0, "cor": CORES_C[i % 9]} for i, x in enumerate(FILA_A)]
    cars += [{"x": i * 2.6 + 1.3, "z": -10.6, "yaw": math.pi, "cor": CORES_C[(i * 4) % 9]} for i in range(-9, 9)]
    peds = []
    if nome == "resposta" and t >= T_SAI:            # você desce e vai pro mercado
        k = _cl((t - T_SAI) / 3.4)
        if k < 1:
            peds.append({"x": VX - 1.2 + 0.4 * k, "z": -21.8 - 7.2 * k, "yaw": math.pi, "anda": 1.0, "fase": t * 9, "camisa": "#f2f2f2"})
    if nome == "credencial":
        u = t - M["a_cred"]
        peds.append({"x": -4.5 + 0.55 * u, "z": -27.0, "yaw": math.pi / 2, "anda": 0.5, "fase": t * 5, "velho": True})
    gu = None
    if nome == "resposta" and t >= M["guinchado"] - 0.9:
        k = ease(_cl((t - (M["guinchado"] - 0.9)) / 1.5))
        gu = {"x": 22 - 19.5 * k, "z": AZ, "yaw": math.pi / 2, "luz": int(t * 4) % 2 == 0}
    st = {"mundo": "mercado", "look": "v2", "contorno": True, "truck": None, "rig": None, "onc": None, "arrow": None,
          "zona": None, "xis": None, "pick": None, "tri": None, "placa": None, "fimFaixa": None, "moto": None, "fum": None, "tubo": None,
          "car": car, "peds": peds, "freada": None, "cars": cars, "cam": camera(t, c), "pedras": [], "guincho": gu}
    st["proj"] = [[c["x"], 2.0, c["z"]], [VX, 0.0, VZ], [VX, 3.0, -26.2], [2.5, 3.0, AZ], [0.0, 7.0, -29.8], [-4.5 + 0.55 * max(0, t - M["a_cred"]), 2.0, -27.0]]
    return st


# ------------------------------------------------------------------ sobreposições
def credencial(img, cx, cy, dt, xis=0.0):
    if dt < 0:
        return
    Wc, Hc = 520, 330
    lay = Image.new("RGBA", (Wc + 20, Hc + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([12, 14, Wc + 12, Hc + 14], radius=26, fill=(0, 0, 0, 150))
    d.rounded_rectangle([2, 2, Wc, Hc], radius=26, fill=(255, 255, 255, 255), outline=(20, 20, 24, 255), width=7)
    d.rounded_rectangle([2, 2, Wc, 92], radius=26, fill=(30, 90, 170, 255))
    d.rectangle([2, 60, Wc, 92], fill=(30, 90, 170, 255))
    d.text((Wc / 2, 48), "CREDENCIAL", font=g2._f(52), fill=(255, 255, 255, 255), anchor="mm")
    d.text((Wc / 2, 165), "IDOSO", font=g2._f(96), fill=(20, 20, 24, 255), anchor="mm")
    d.text((Wc / 2, 262), "válida só com ele no carro", font=g2._f(34), fill=(60, 60, 70, 255), anchor="mm")
    if xis > 0:
        k = _cl(xis / 0.25)
        d.line([(40, 40), (40 + (Wc - 80) * k, 40 + (Hc - 80) * k)], fill=(220, 40, 40, 255), width=26)
        if xis > 0.25:
            k2 = _cl((xis - 0.25) / 0.25)
            d.line([(Wc - 40, 40), (Wc - 40 - (Wc - 80) * k2, 40 + (Hc - 80) * k2)], fill=(220, 40, 40, 255), width=26)
    sc = 0.6 + 0.4 * ease(_cl(dt / 0.25))
    lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.BILINEAR)
    img.paste(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)), lay)


def _c(txt, fundo, cor=BRANCO, tam=56, **kw):
    return cartao([txt], fundo=fundo, cor_txt=cor, tam=tam, **kw)


CARDS = {
    "grav": _c("GRAVÍSSIMA: 7 PONTOS", VERMELHO, tam=54),
    "multa": _c("MULTA: R$ 293,47", VERMELHO, tam=56),
    "guincho": _c("E PODE SER GUINCHADO", BRANCO, PRETO, 50),
    "tempo": _c("2 MINUTOS = 2 HORAS", BRANCO, PRETO, 54),
    "merc": _c("PARTICULAR? MESMA REGRA", VERMELHO, tam=50),
}
CORES = {"idoso": AMARELO_VIVO, "lotado": VERMELHO, "pão": AMARELO_VIVO, "dois": AMARELO_VIVO, "minutinhos": AMARELO_VIVO,
         "para": VERMELHO, "cheio": VERMELHO, "vazia": VERDE, "ninguém": VERDE, "rapidinho": AMARELO_VIVO, "não": VERMELHO,
         "credencial": AMARELO_VIVO, "gravíssima": VERMELHO, "sete": VERMELHO, "pontos": VERMELHO, "trezentos": VERMELHO, "reais": VERMELHO,
         "guinchado": VERMELHO, "minutos": AMARELO_VIVO, "duas": AMARELO_VIVO, "horas": AMARELO_VIVO, "esperando": AMARELO_VIVO,
         "conta": VERMELHO, "mercado": VERDE, "particular": VERDE, "mesma": VERMELHO, "regra": VERMELHO, "multa": VERMELHO,
         "avô": AMARELO_VIVO, "junto": AMARELO_VIVO, "parava": VERMELHO}

ETIQ = [
    (M["tudo"] - 0.05, M["voce"] - 0.15, "TUDO LOTADO"),
    (M["voce"] - 0.15, M["dois"] - 0.1, "SÓ VAI COMPRAR PÃO"),
    (M["dois"] - 0.1, M["estac"] - 0.1, "2 MINUTINHOS"),
    (M["estac"] - 0.1, M["vaga2"] - 0.1, "ESTACIONAMENTO CHEIO"),
    (M["ninguem"] - 0.1, M["e_rap"] - 0.1, "NENHUM IDOSO À VISTA"),
    (M["e_rap"] - 0.1, M["comenta"], "É RAPIDINHO..."),
]


def punch(img, t):
    c = max([c for c in CORTES if c <= t], default=-9)
    k = (t - c) / 0.3
    if k >= 1:
        return img
    z = 1 + 0.07 * (1 - ease(k))
    w, h = img.size
    cw, ch = int(w / z), int(h / z)
    x0, y0 = (w - cw) // 2, (h - ch) // 2
    return img.crop((x0, y0, x0 + cw, y0 + ch)).resize((w, h), Image.BILINEAR)


def sobrepor(img, t, proj):
    img = punch(img, t)
    nome, cn = cena(t), camera_nome(t)

    def card(k, t0, y=120):
        colar_animado(img, CARDS[k], W / 2, y, t - t0)

    def ok(*i):
        return all(proj[j][2] for j in i)

    if nome == "gancho" or (nome == "loop" and t >= M["voce_f"] - 0.05):
        titulo(img, [[("VOCÊ", BRANCO)], [("PARA?", VERMELHO)]], 130, 9, tam=150)
    if nome == "comenta":
        titulo(img, [[("VOCÊ", BRANCO)], [("PARAVA?", VERMELHO)]], 130, 9, tam=150)
    if nome == "gancho" and cn == "alto" and ok(1):
        g2.aponta(img, "VAGA DE IDOSO", (proj[1][0], proj[1][1] - 20), (W * 0.36, proj[1][1] + 330), t + 0.6, cor=AMARELO_VIVO, tam=60)
    elif nome == "acontece" and cn == "vaga" and ok(1):
        g2.aponta(img, "VAZIA", (proj[1][0], proj[1][1]), (W * 0.62, proj[1][1] - 330), t - M["vaga2"], cor=VERDE, tam=70)
    elif nome == "resposta":
        if t < M["vaga3"] - 0.1:
            g2.carimbo(img, ["NÃO", "PARA"], W / 2, 680, t - M["nao"], tam=140)
        if t >= M["grav"] - 0.1:
            card("grav", M["grav"] - 0.1)
        if t >= M["quase"] - 0.1:
            card("multa", M["quase"] - 0.1, 235)
        if t >= M["e_carro"] - 0.1:
            card("guincho", M["e_carro"] - 0.1, 350)
        if t >= M["dois2"] - 0.1:
            g2.etiqueta(img, "2 MINUTOS = 2 HORAS", W / 2, 520, t - M["dois2"] + 0.1, tam=60)
    elif nome == "dentro":
        g2.etiqueta(img, "E SE FICAR ESPERANDO NO CARRO?", W / 2, 130, t - M["e_se"] + 0.15, tam=46)
        if t >= M["tambem1"] - 0.1:
            g2.carimbo(img, ["TAMBÉM", "CONTA"], W / 2, 700, t - M["tambem1"] + 0.1, tam=130)
    elif nome == "mercado":
        card("merc", M["vale"] - 0.1) if t >= M["vale"] - 0.1 else None
        if cn == "largo":
            g2.etiqueta(img, "ESTACIONAMENTO PARTICULAR", W / 2, 470, t - M["no"] + 0.1, tam=52)
    elif nome == "credencial":
        if cn == "idoso" and ok(5):
            rotulo(img, "IDOSO", proj[5][0], proj[5][1] - 60, AMARELO_VIVO, t - M["a_cred"] - 0.2, tam=62)
        if t >= M["usar"] - 0.1:
            credencial(img, W / 2, 620, t - M["usar"] + 0.1, xis=t - (M["da"] - 0.1))
    for t0, t1, txt in ETIQ:
        if t0 <= t < t1:
            g2.etiqueta(img, txt, W / 2, 470, t - t0, tam=56)
    p, ini = palavra_em(PAL, t)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:…"), t - ini, y=1440, cor=CORES.get(_n(p), BRANCO))
    return img


# ------------------------------------------------------------------ som
def trilha_sfx(caminho):
    import sfx
    tr = sfx.Trilha(DUR)
    for c in CENAS:
        tr.add(c - 0.18, sfx.whoosh(), 0.32)
    for c in CORTES:
        if all(abs(c - x) > 0.3 for x in CENAS):
            tr.add(c - 0.1, sfx.whoosh(0.22), 0.12)
    tr.add(M["nao"], sfx.errado(), 0.25)
    tr.add(M["tambem1"], sfx.errado(), 0.22)
    tr.add(M["da"] - 0.1, sfx.errado(), 0.22)
    tr.add(M["guinchado"] - 0.5, sfx.buzina_carro(0.35), 0.15)
    for i, p in enumerate([M["comenta"], M["grav"] - 0.1, M["quase"] - 0.1, M["e_carro"] - 0.1, M["vale"] - 0.1, M["usar"] - 0.1]):
        tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.3)
    tr.salvar(caminho, DUR)


MIX = ("loudnorm=I=-12.5:TP=-1.5,aresample=48000,asetpts=N/SR/TB[n];[{s}:a]volume=0.6,aresample=48000,asetpts=N/SR/TB[s];"
       "[n][s]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.84:level=false")


if __name__ == "__main__":
    print("DUR", round(DUR, 2))
    print({k: round(v, 2) for k, v in sorted(M.items(), key=lambda x: x[1])})
    prev = sys.argv[1:] and sys.argv[1] == "preview"
    ts = ([float(x) for x in os.environ.get("TS", "0 1.5 2.8 4.5 6.3 8.0 9.3 10.6 11.8 12.6 13.4 15.0 16.4 18.4 20.0 21.0 22.0 23.6 25.0 27.0 28.2 30.0 31.6 33.2 34.6 36.0 37.0 38.2 39.0 41.9").split()]
          if prev else [i / FPS for i in range(int(math.ceil(DUR * FPS)))])
    estados = [estado(t) for t in ts]
    json.dump(estados, open(os.path.join(TMP, "e.json"), "w"))
    fr = os.path.join(TMP, "fr_prev" if prev else "fr")
    subprocess.run(["node", os.path.join(MOTOR3D, "render3d.js"), os.path.join(TMP, "e.json"), fr], check=True,
                   stdout=subprocess.DEVNULL)
    projs = json.load(open(os.path.join(fr, "proj.json")))
    if prev:
        ims = [sobrepor(Image.open(os.path.join(fr, f"{i+1:06d}.jpg")).convert("RGB"), t, projs[i]).resize((270, 480)) for i, t in enumerate(ts)]
        cols = 7
        sh = Image.new("RGB", (270 * cols, 480 * math.ceil(len(ims) / cols)))
        dr = ImageDraw.Draw(sh)
        for i, (im, t) in enumerate(zip(ims, ts)):
            sh.paste(im, ((i % cols) * 270, (i // cols) * 480)); dr.text(((i % cols) * 270 + 6, (i // cols) * 480 + 4), f"{t:.1f}", fill=(255, 255, 0))
        sh.save(os.path.join(TMP, "contato.png")); print("preview ok"); sys.exit()
    SFX = os.path.join(TMP, "sfx.wav"); trilha_sfx(SFX)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", AUDIO, "-i", SFX, "-filter_complex", "[1:a]" + MIX.format(s=2) + f",afade=t=out:st={DUR - 0.06:.3f}:d=0.06[a]",
           "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-t", f"{DUR:.2f}", "-movflags", "+faststart", SAIDA]
    pp = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i, t in enumerate(ts):
        pp.stdin.write(sobrepor(Image.open(os.path.join(fr, f"{i+1:06d}.jpg")).convert("RGB"), t, projs[i]).tobytes())
    pp.stdin.close(); pp.wait()
    subprocess.run(["rm", "-rf", fr])
    print("OK", SAIDA)
