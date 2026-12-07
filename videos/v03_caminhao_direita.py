#!/usr/bin/env python3
"""Short 03: "O caminhão abriu pra esquerda: o pior que você pode fazer é passar pela direita".
Narração: ElevenLabs (audios/v03_narracao.mp3). Legendas pelos tempos de palavra (Whisper) em audios/v03_palavras.json.
Uso: python3 v03_caminhao_direita.py [preview]"""
import os, sys, json, math, subprocess
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "motor"))
import motor
from motor import ease, lerp, cartao, colar_animado, legenda, escurecer, palavra_grande, rotulo, palavra_em, alinhar_roteiro, AMARELO_VIVO, AMARELO, PRETO, BRANCO, VERDE, VERMELHO, AZUL, F_XBOLD, W, H, FPS
from PIL import Image

motor.S = 1
RAIZ = os.path.join(AQUI, "..")
AUDIO_V1 = os.path.join(RAIZ, "audios", "v03_narracao.mp3")          # 1ª narração (a animação foi coreografada nela)
PALAVRAS = json.load(open(os.path.join(RAIZ, "audios", "v03_palavras.json")))
# roteiro revisado (modelo dos hits): narração nova; os tempos são remapeados para a animação original
ROTEIRO = open(os.path.join(RAIZ, "roteiros", "v03_caminhao_direita.txt")).read()
_v2 = os.path.join(RAIZ, "audios", "v03_narracao_v2.mp3")
if os.path.exists(_v2):
    AUDIO, _PJ = _v2, os.path.join(RAIZ, "audios", "v03_v2_palavras.json")
else:
    AUDIO, _PJ = os.path.join(RAIZ, "audios", "v03_rascunho_piper.mp3"), os.path.join(RAIZ, "audios", "v03_rascunho_palavras.json")
PALN = alinhar_roteiro(ROTEIRO, json.load(open(_PJ)))
TMP = os.path.join(AQUI, "_tmp_v03"); os.makedirs(TMP, exist_ok=True)
SAIDA = os.path.join(AQUI, "03_caminhao_abriu_esquerda.mp4")
MOTOR3D = os.path.join(RAIZ, "motor3d")
DUR = 41.4                       # duração da animação original
DUR_N = PALN[-1][2] + 0.3        # duração nova (termina cortado: loop)

# ------------------------------------------------------------------ cinemática da carreta
ZC, RR, XL, LD = -100.0, 11.0, -0.6, 1.8
KP, L2 = 0.5, 10.5           # pino-rei à frente do eixo traseiro do cavalo; pino-rei -> eixo do reboque


def _trajeto():
    pts = [(LD, z) for z in np.arange(-40, -60, -0.05)]
    for i in range(300):
        k = i / 300; e = k * k * (3 - 2 * k); pts.append((LD + (XL - LD) * e, -60 - 14 * k))
    zs = ZC + LD + RR
    pts += [(XL, z) for z in np.arange(-74, zs, -0.05)]
    for i in range(400):
        a = math.pi / 2 * i / 400; pts.append((XL + RR - RR * math.cos(a), zs - RR * math.sin(a)))
    pts += [(x, ZC + LD) for x in np.arange(XL + RR, XL + RR + 90, 0.05)]
    return np.array(pts)


P = _trajeto()
SS = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
_hist, R = [], None
for i in range(len(P)):
    j = min(i + 1, len(P) - 1); v = P[j] - P[j - 1]
    yaw = math.atan2(-v[0], -v[1])                     # frente = (-sen, -cos)
    f = np.array([-math.sin(yaw), -math.cos(yaw)])
    K = P[i] + KP * f
    if R is None: R = K - L2 * f
    u = K - R; R = K - L2 * u / np.linalg.norm(u)
    _hist.append((P[i][0], P[i][1], yaw, K[0], K[1], math.atan2(-(K - R)[0], -(K - R)[1])))
HIST = np.array(_hist)
HIST[:, 2] = np.unwrap(HIST[:, 2]); HIST[:, 5] = np.unwrap(HIST[:, 5])


def pose(s):
    return {k: float(np.interp(s, SS, HIST[:, i])) for i, k in enumerate(("px", "pz", "yaw", "kx", "kz", "ty"))}


def local(o, ang, lx, lz):
    """ponto local (x à direita, z para trás) -> mundo, para objeto com origem o=(x,z) e rotação ang."""
    return (o[0] + lx * math.cos(ang) + lz * math.sin(ang), o[1] - lx * math.sin(ang) + lz * math.cos(ang))


def traseira_z(s):
    p = pose(s); return local((p["kx"], p["kz"]), p["ty"], 0, 12.6)[1]


# carro que se enfia no espaço
CX, CZ = 2.4, -85.0
CAR_W, CAR_L = 1.85, 4.3


def bate(s):
    p = pose(s)
    x0, x1, z0, z1 = CX - CAR_W / 2, CX + CAR_W / 2, CZ - CAR_L / 2, CZ + CAR_L / 2
    for (o, ang, xs, zs) in (((p["kx"], p["kz"]), p["ty"], (-1.3, 1.3), np.linspace(-0.8, 12.5, 60)),
                             ((p["px"], p["pz"]), p["yaw"], (-1.25, 1.25), np.linspace(-6.2, 1.2, 30))):
        for lx in np.linspace(xs[0], xs[1], 8):
            for lz in zs:
                x, z = local(o, ang, lx, lz)
                if x0 < x < x1 and z0 < z < z1:
                    return True
    return False


S_HIT = next(s for s in np.arange(46, 80, 0.05) if bate(s))
T_HIT = 19.9


def seg(t, t0, t1, a, b, f=lambda k: k):
    k = min(1, max(0, (t - t0) / (t1 - t0))); return a + (b - a) * f(k)


def s_take_a(t):
    if t < 5.2: return 24 + 3.4 * t
    if t < 9.4: return seg(t, 5.2, 9.4, 41.68, 46)
    if t < 16.0: return seg(t, 9.4, 16.0, 46, 47.5)
    s18 = min(49.5, S_HIT - 1.5)
    if t < 18.6: return seg(t, 16.0, 18.6, 47.5, s18)
    return seg(t, 18.6, T_HIT, s18, S_HIT, lambda k: k ** 1.4)


def pisca_on(t, hz=1.7):
    return (t * hz) % 1.0 < 0.55


def cam_chase(fx, fz, dist=22, alt=15, lado=9, olhar=10, shake=0.0, t=0):
    sx = math.sin(t * 61) * shake; sy = math.cos(t * 47) * shake
    return {"x": fx + lado + sx, "y": alt + sy, "z": fz + dist, "lx": fx, "ly": 0, "lz": fz - olhar}


def mix_cam(a, b, k):
    return {kk: lerp(a[kk], b[kk], k) for kk in a}


TOPO = {"x": 4.5, "y": 50, "z": -76, "lx": 4.5, "ly": 0, "lz": -93}


def estado(t):
    st = {"mundo": "cruz", "truck": None, "onc": None, "arrow": None, "xis": None, "tubo": None, "zona": None}
    take_b = t >= 33.5
    if not take_b:
        s = s_take_a(t)
        p = pose(s)
        rz = traseira_z(min(s, 47.5))
        # carro: atrás do caminhão, tenta o espaço, depois se enfia
        if t < 16.0:
            cz = rz + 2.15 + 4.5 + (traseira_z(s) - rz)
            cx = seg(t, 2.8, 4.6, LD, CX, ease)
            yaw = -math.sin(seg(t, 2.8, 4.6, 0, 1) * math.pi) * 0.06
        else:
            cz0 = traseira_z(47.5) + 2.15 + 4.5
            cz = seg(t, 16.0, 18.4, cz0, CZ, ease); cx = CX; yaw = 0
        st["car"] = {"x": cx, "z": cz, "pisca": None, "on": False, "yaw": yaw}
        st["rig"] = {**p, "pisca": "dir", "on": pisca_on(t)}
        fz = (cz + p["pz"]) / 2
        chase = cam_chase(1.0, fz, dist=24, alt=17, lado=9, olhar=12)
        if t < 5.2:
            cam = cam_chase(0.8, cz * 0.6 + p["pz"] * 0.4, dist=lerp(30, 24, ease(t / 5.2)), alt=17, lado=9, olhar=12)
        elif t < 9.4:
            pr = pose(s); td = local((pr["kx"], pr["kz"]), pr["ty"], 1.32, 12.55)
            close = {"x": td[0] + 4.0, "y": 2.6, "z": td[1] + 6.5, "lx": td[0] - 0.3, "ly": 1.3, "lz": td[1] - 3}
            cam = mix_cam(chase, close, ease(seg(t, 6.9, 7.8, 0, 1)))
            if t < 7.2:
                st["tubo"] = {"pts": [[cx, cz - 2.5], [CX, cz - 8], [CX, CZ - 2]], "cor": "#facc15", "prog": ease(seg(t, 5.4, 6.6, 0, 1)), "r": 0.35}
        elif t < 16.0:
            k = ease(seg(t, 9.4, 10.4, 0, 1))
            pr = pose(s); td = local((pr["kx"], pr["kz"]), pr["ty"], 1.32, 12.55)
            close = {"x": td[0] + 4.0, "y": 2.6, "z": td[1] + 6.5, "lx": td[0] - 0.3, "ly": 1.3, "lz": td[1] - 3}
            cam = mix_cam(close, TOPO, k)
            if t > 11.9:
                fut = [[float(np.interp(q, SS, P[:, 0])), float(np.interp(q, SS, P[:, 1]))] for q in np.arange(s + 1, s + 32, 2.0)]
                st["tubo"] = {"pts": fut, "cor": "#2563eb", "prog": ease(seg(t, 11.9, 15.4, 0, 1)), "r": 0.4}
        else:
            alto = {"x": 10, "y": 21, "z": -68, "lx": 2.5, "ly": 0, "lz": -93}
            cam = mix_cam(TOPO, alto, ease(seg(t, 16.0, 17.2, 0, 1)))
            if t > T_HIT:
                cam = dict(cam); sh = 0.35 * max(0, 1 - (t - T_HIT) / 0.6)
                cam["x"] += math.sin(t * 61) * sh; cam["y"] += math.cos(t * 47) * sh
                st["xis"] = {"x": CX, "y": 3.4, "z": CZ, "esc": 0.5 * ease(seg(t, T_HIT, T_HIT + 0.3, 0, 1))}
            if t > 20.45:
                pz_ = pose(S_HIT); c = local((pz_["kx"], pz_["kz"]), pz_["ty"], 3.0, 5.5)
                st["zona"] = {"x": c[0], "z": c[1], "yaw": pz_["ty"], "w": 3.4, "d": 12, "op": 0.25 + 0.2 * (0.5 + 0.5 * math.sin(t * 6))}
                st["xis"] = None
            if t > 23.4:  # câmera lenta empurrando durante a explicação da lei
                cam = dict(cam); k = seg(t, 23.4, 33.5, 0, 1)
                cam["y"] -= 3 * k; cam["z"] -= 4 * k
    else:
        s = seg(t, 33.5, 38.4, 34, 84, lambda k: k ** 1.15)
        p = pose(s)
        wait_z = traseira_z(34) + 2.15 + 3.0
        cz = seg(t, 37.6, DUR, wait_z, wait_z - 40, lambda k: k * k)
        st["car"] = {"x": LD, "z": cz, "pisca": None, "on": False, "yaw": 0}
        st["rig"] = {**p, "pisca": "dir", "on": pisca_on(t)}
        cam = {"x": 9, "y": 34, "z": -22 + seg(t, 37.4, DUR, 0, -22), "lx": 2, "ly": 0, "lz": -76 + seg(t, 37.4, DUR, 0, -14)}
    st["cam"] = cam
    rg = st["rig"]; meio = local((rg["kx"], rg["kz"]), rg["ty"], 0, 6)
    st["proj"] = [[st["car"]["x"], 2.4, st["car"]["z"]], [meio[0], 4.6, meio[1]]]
    return st




# ------------------------------------------------------------------ remapeamento: tempo novo -> tempo da animação original
import re as _re
_nn = lambda w: _re.sub(r"[^\wà-úç]", "", w.lower())


def TN(palavra, n=1, desloc=0):
    idx = [i for i, p in enumerate(PALN) if _nn(p[0]) == _nn(palavra)][n - 1] + desloc
    return PALN[idx][1]


PARES = [(0.0, 0.0), (TN("Parece"), 5.28), (TN("Carreta"), 9.4), (TN("Se"), 16.08), (TN("fecha"), 18.98),
         (TN("cima", desloc=2), 19.88), (TN("motorista,"), 20.7), (TN("Pela", 2), 24.32), (TN("Aqui,"), 29.72),
         (TN("infração"), 31.78), (TN("Já"), 33.45)]
T_JA, T_REGRA, T_ESPERA = TN("Já"), TN("Regra"), TN("espera")


def warp(tn):
    """-> (tempo na animação original, modo)"""
    if tn >= T_REGRA:
        if tn < T_ESPERA: return lerp(33.6, 36.88, (tn - T_REGRA) / (T_ESPERA - T_REGRA)), "ouro"
        return min(38.45, 36.88 + (tn - T_ESPERA) * (38.45 - 36.88) / max(0.1, DUR_N - T_ESPERA)), "ouro"
    if tn >= T_JA:
        return 33.4, "cta"
    for (a0, b0), (a1, b1) in zip(PARES, PARES[1:]):
        if tn < a1:
            return b0 + (b1 - b0) * (tn - a0) / (a1 - a0), None
    return PARES[-1][1], None

# ------------------------------------------------------------------ cartões, legendas
CENAS = [  # (nome, início, fim visual)
    ("abre", 0.0, 5.2), ("espaco", 5.2, 9.4), ("explica", 9.4, 16.0), ("enfia", 16.0, 23.4),
    ("lei", 23.4, 33.5), ("ouro", 33.5, 38.5), ("cta", 38.5, DUR)]


def cena_em(t):
    for n, a, b in CENAS:
        if t < b: return n, t - a
    return CENAS[-1][0], t - CENAS[-1][1]


C = lambda linhas, **k: cartao(linhas, **k)
CART = {
    "abre1": C(["CAMINHÃO ABRIU", "PRA ESQUERDA?"], tam=84),
    "abre2": C(["NÃO PASSE PELA DIREITA"], fundo=VERMELHO, cor_txt=BRANCO, tam=58),
    "esp1": C(["PARECE ESPAÇO..."], tam=78),
    "esp2": C(["OLHA A SETA: DIREITA"], fundo=PRETO, cor_txt=AMARELO, tam=62),
    "exp1": C(["CARRETA NÃO", "VIRA FECHADO"], tam=80),
    "exp2": C(["ABRE À ESQUERDA", "PRA ENTRAR À DIREITA"], fundo=AZUL, cor_txt=BRANCO, tam=54),
    "enf1": C(["E SE VOCÊ", "SE ENFIAR AÍ?"], tam=80),
    "enf2": C(["A CARRETA FECHA", "EM CIMA DE VOCÊ"], fundo=VERMELHO, cor_txt=BRANCO, tam=58),
    "enf3": C(["PONTO CEGO", "O MOTORISTA NÃO TE VÊ"], fundo=PRETO, cor_txt=BRANCO, tam=54),
    "lei1": C(["CTB, ART. 29, IX"], tam=88),
    "lei2": C(["PELA DIREITA, SÓ SE", "O DA FRENTE SINALIZAR", "QUE VAI À ESQUERDA"], fundo=BRANCO, cor_txt=PRETO, tam=54, pad=26, fonte=F_XBOLD),
    "lei3": C(["AQUI A SETA DIZ", "O CONTRÁRIO"], fundo=PRETO, cor_txt=AMARELO, tam=58),
    "lei4": C(["INFRAÇÃO MÉDIA", "4 PONTOS · CTB, ART. 199"], fundo=VERMELHO, cor_txt=BRANCO, tam=56),
    "our1": C(["REGRA DE OURO"], tam=88),
    "our2": C(["OLHA A SETA"], fundo=PRETO, cor_txt=AMARELO, tam=62),
    "our3": C(["ESPERA ELE", "TERMINAR A CURVA"], fundo=VERDE, cor_txt=BRANCO, tam=58),
    "cta1": C(["VOCÊ JÁ VIU", "ALGUÉM FAZER ISSO?"], tam=80),
    "cta2": C(["COMENTA AÍ"], fundo=PRETO, cor_txt=AMARELO, tam=62),
}

# legendas: blocos de até 3 palavras, quebrando na pontuação
BLOCOS, cur = [], []
for w in PALAVRAS:
    cur.append(w)
    if len(cur) == 3 or w[0][-1] in ".,?!:":
        BLOCOS.append(cur); cur = []
if cur: BLOCOS.append(cur)


def bloco_em(t):
    for i, b in enumerate(BLOCOS):
        fim = BLOCOS[i + 1][0][1] if i + 1 < len(BLOCOS) else b[-1][2] + 0.3
        fim = min(fim, b[-1][2] + 0.45)
        if b[0][1] - 0.05 <= t < fim:
            ativa = max([k for k, w in enumerate(b) if w[1] <= t] or [0])
            return [w[0].upper().rstrip(",.:!?") for w in b], ativa
    return None, None


def vermelho(img, a):
    if a <= 0: return img
    return Image.blend(img, Image.new("RGB", img.size, (220, 20, 20)), a)


def sobrepor(img, t, legendas=True):
    n, tl = cena_em(t)
    if n == "lei":
        img = escurecer(img, min(0.62, tl / 0.4 * 0.62))
    if n == "cta":
        img = escurecer(img, min(0.55, tl / 0.4 * 0.55))
    if T_HIT <= t < T_HIT + 0.5:
        img = vermelho(img, 0.45 * (1 - (t - T_HIT) / 0.5))
    top = lambda k, y, dt: colar_animado(img, CART[k], W / 2, y, dt)
    if n == "abre":
        top("abre1", 110, tl); top("abre2", 380, tl - 1.8)
    elif n == "espaco":
        top("esp1", 110, tl)
        if t >= 7.0: top("esp2", 290, t - 7.0)
    elif n == "explica":
        top("exp1", 110, tl)
        if t >= 12.0: top("exp2", 380, t - 12.0)
    elif n == "enfia":
        if t < 18.6: top("enf1", 110, tl)
        elif t < 20.45: top("enf2", 110, t - 18.6)
        else: top("enf3", 110, t - 20.45)
    elif n == "lei":
        top("lei1", 300, tl - 0.8)
        top("lei2", 520, t - 24.9)
        if t >= 29.7: top("lei3", 860, t - 29.7)
        if t >= 31.7: top("lei4", 1080, t - 31.7)
    elif n == "ouro":
        top("our1", 110, tl)
        if t >= 35.6: top("our2", 300, t - 35.6)
        if t >= 36.8: top("our3", 460, t - 36.8)
    elif n == "cta":
        top("cta1", 600, tl); top("cta2", 940, tl - 1.3)
    if legendas:
        pals, ativa = bloco_em(t)
        if pals:
            legenda(img, pals, ativa, y=1660)
    return img


def sobrepor_novo(img, tn, proj):
    to, modo = warp(tn)
    if modo == "cta":
        lt = tn - T_JA
        img = escurecer(img, min(0.55, lt / 0.4 * 0.55))
        colar_animado(img, CART["cta1"], W / 2, 600, lt)
        colar_animado(img, CART["cta2"], W / 2, 940, tn - TN("Comenta"))
    else:
        img = sobrepor(img, to, legendas=False)
    (cx, cy, cv), (rx, ry, rv) = proj
    if tn < TN("Parece"):
        if cv: rotulo(img, "VOCÊ", cx, cy - 40, VERMELHO, tn)
        if rv and tn >= TN("caminhão"): rotulo(img, "CARRETA", rx, ry - 40, AMARELO_VIVO, tn - TN("caminhão"))
    p, ini = palavra_em(PALN, tn)
    if p:
        palavra_grande(img, p.upper().strip(",.?!:"), tn - ini, y=1560)
    return img


if __name__ == "__main__":
    print(f"S_HIT={S_HIT:.2f}")
    so = sys.argv[1:] and sys.argv[1] == "preview"
    if so:
        ts = [float(x) for x in os.environ.get("TS", " ".join(str(round(DUR_N * k / 18, 2)) for k in range(18))).split()]
    else:
        ts = [i / FPS for i in range(int(math.ceil(DUR_N * FPS)))]
    est = os.path.join(TMP, "estados.json")
    json.dump([estado(warp(t)[0]) for t in ts], open(est, "w"))
    frames = os.path.join(TMP, "frames_prev" if so else "frames")
    subprocess.run(["node", os.path.join(MOTOR3D, "render3d.js"), est, frames], check=True)
    projs = json.load(open(os.path.join(frames, "proj.json")))
    if so:
        ims = [sobrepor_novo(Image.open(os.path.join(frames, f"{i+1:06d}.jpg")).convert("RGB"), t, projs[i]).resize((270, 480)) for i, t in enumerate(ts)]
        sheet = Image.new("RGB", (270 * 6, 480 * 3))
        for i, im in enumerate(ims):
            sheet.paste(im, ((i % 6) * 270, (i // 6) * 480))
        sheet.save(os.path.join(TMP, "contato.png")); print("preview ok")
        sys.exit()
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", AUDIO, "-filter:a", f"loudnorm=I=-14:TP=-1.5,apad=whole_dur={DUR_N}",
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-t", f"{DUR_N:.2f}", "-movflags", "+faststart", SAIDA]
    pp = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i, t in enumerate(ts):
        img = Image.open(os.path.join(frames, f"{i+1:06d}.jpg")).convert("RGB")
        pp.stdin.write(sobrepor_novo(img, t, projs[i]).tobytes())
    pp.stdin.close(); pp.wait()
    print("OK", SAIDA)
