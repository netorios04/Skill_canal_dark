"""Efeitos sonoros sintetizados por código (sem bancos de som de terceiros).
Uso: trilha = Trilha(dur); trilha.add(t, som); trilha.salvar("x.wav")"""
import wave
import numpy as np

SR = 48000
_rng = np.random.default_rng(7)


def _t(d):
    return np.arange(int(SR * d)) / SR


def _env(n, ataque=0.005, decai=6.0):
    t = np.arange(n) / SR
    a = np.clip(t / max(ataque, 1e-4), 0, 1)
    return a * np.exp(-decai * t)


def _lp(x, fc):
    """passa-baixa de 1 polo"""
    a = np.exp(-2 * np.pi * fc / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc = (1 - a) * v + a * acc
        y[i] = acc
    return y


def _bp(x, lo, hi):
    return _lp(x, hi) - _lp(x, lo)


def _ruido(d):
    return _rng.standard_normal(int(SR * d))


def batida(forca=1.0):
    """impacto: grave + estalo + metal amassando"""
    d = 1.4
    t = _t(d)
    f = 70 * np.exp(-3 * t) + 38
    grave = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(len(t), 0.002, 4.5)
    estalo = _lp(_ruido(d), 3500) * _env(len(t), 0.001, 14)
    metal = np.zeros_like(t)
    for fr in (523, 787, 1130, 1640, 2210):
        metal += np.sin(2 * np.pi * fr * t + _rng.uniform(0, 6)) * _env(len(t), 0.002, 7 + fr / 300)
    vidro = _bp(_ruido(d), 3000, 9000) * _env(len(t), 0.01, 5) * (_rng.random(len(t)) < 0.02)
    s = 1.0 * grave + 0.9 * estalo + 0.18 * metal + 0.5 * vidro
    return forca * s / np.abs(s).max()


def buzina_carro(d=0.75):
    t = _t(d)
    s = np.zeros_like(t)
    for fr in (415, 523):                      # par de buzinas, intervalo de terça
        s += np.sign(np.sin(2 * np.pi * fr * t)) * 0.5 + np.sin(2 * np.pi * 2 * fr * t) * 0.2
    s = _lp(s, 2500)
    env = np.clip(t / 0.02, 0, 1) * np.clip((d - t) / 0.05, 0, 1)
    return 0.7 * s * env / np.abs(s).max()


def pisca_tic():
    t = _t(0.03)
    s = _bp(_ruido(0.03), 1500, 5000) * _env(len(t), 0.0005, 180)
    return 0.35 * s / np.abs(s).max()


def whoosh(d=0.38):
    t = _t(d)
    x = _ruido(d)
    # varredura: mistura de passa-baixas com corte subindo
    lo, hi = _lp(x, 400), _lp(x, 3000)
    k = t / d
    s = lo * (1 - k) + hi * k
    env = np.sin(np.pi * np.clip(k, 0, 1)) ** 2
    return 0.55 * s * env / np.abs(s * env).max()


def pop(tom=880):
    t = _t(0.09)
    f = tom * (1 + 0.6 * np.exp(-40 * t))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(len(t), 0.001, 45)
    return 0.4 * s


def errado():
    """dois tons descendentes (resposta errada)"""
    out = []
    for fr, d in ((300, 0.17), (220, 0.32)):
        t = _t(d)
        s = (np.sign(np.sin(2 * np.pi * fr * t)) * 0.6 + np.sin(2 * np.pi * fr * t) * 0.4)
        s = _lp(s, 1800) * np.clip(t / 0.01, 0, 1) * np.clip((d - t) / 0.04, 0, 1)
        out.append(s)
    s = np.concatenate([out[0], np.zeros(int(0.03 * SR)), out[1]])
    return 0.45 * s / np.abs(s).max()


def certo():
    """ding positivo"""
    out = np.zeros(int(0.7 * SR))
    for i, fr in enumerate((660, 990)):
        t = _t(0.6)
        s = (np.sin(2 * np.pi * fr * t) + 0.3 * np.sin(2 * np.pi * 2 * fr * t)) * _env(len(t), 0.003, 5)
        o = int(i * 0.09 * SR)
        out[o:o + len(s)] += s
    return 0.35 * out / np.abs(out).max()


def estrada(d):
    """ronco de estrada / motor ao fundo"""
    x = _lp(_lp(_ruido(d), 180), 180)
    t = _t(d)
    motor = np.sin(2 * np.pi * 42 * t) * 0.3 + np.sin(2 * np.pi * 84 * t + 1) * 0.15
    s = x / np.abs(x).max() + motor
    return 0.5 * s / np.abs(s).max()


class Trilha:
    def __init__(self, dur):
        self.buf = np.zeros(int(SR * (dur + 2)))

    def add(self, t, som, vol=1.0):
        i = int(t * SR)
        if i < 0:
            som, i = som[-i:], 0
        n = min(len(som), len(self.buf) - i)
        if n > 0:
            self.buf[i:i + n] += vol * som[:n]

    def salvar(self, caminho, dur):
        """grava em float 32 (sem normalizar: o limitador da mixagem cuida dos picos)"""
        import subprocess
        b = self.buf[:int(SR * dur)].astype(np.float32)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                        "-c:a", "pcm_f32le", caminho], input=b.tobytes(), check=True)


def freada(d=1.0):
    """pneu cantando"""
    t = _t(d)
    f = 1900 + 120 * np.sin(2 * np.pi * 13 * t) + 200 * t
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.6 + _bp(_ruido(d), 1500, 4000) * 0.8
    env = np.clip(t / 0.06, 0, 1) * np.clip((d - t) / 0.1, 0, 1)
    return 0.35 * s * env / np.abs(s * env).max()


def sirene(d=2.0, f1=760.0, f2=1020.0, troca=0.42):
    """sirene de dois tons (ambulância), com leve vibrato"""
    t = _t(d)
    alto = (np.floor(t / troca) % 2).astype(float)
    f = f1 + (f2 - f1) * alto + 12 * np.sin(2 * np.pi * 6 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = 0.55 * np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)
    env = np.clip(t / 0.08, 0, 1) * np.clip((d - t) / 0.15, 0, 1)
    return _lp(s * env, 3500) * 0.5


def buzina_caminhao(d=1.2):
    """buzina a ar de caminhão: grave, dois tons"""
    t = _t(d)
    s = np.zeros_like(t)
    for fr in (185, 233, 277):
        s += np.sign(np.sin(2 * np.pi * fr * t)) * 0.45 + np.sin(2 * np.pi * 2 * fr * t) * 0.15
    s = _lp(s, 1600)
    env = np.clip(t / 0.04, 0, 1) * np.clip((d - t) / 0.08, 0, 1)
    return 0.8 * s * env / np.abs(s).max()


def motor_ronco(d=2.0, f0=55.0, f1=110.0):
    """motor acelerando (rotação subindo de f0 a f1 Hz)"""
    t = _t(d)
    f = f0 + (f1 - f0) * np.clip(t / max(0.01, d * 0.6), 0, 1)
    fase = 2 * np.pi * np.cumsum(f) / SR
    s = ((fase / np.pi) % 2 - 1) * 0.6 + np.sin(2 * fase) * 0.3 + np.sin(3 * fase + 0.5) * 0.15
    s = _lp(s, 900) + 0.15 * _lp(_ruido(d), 400)
    env = np.clip(t / 0.08, 0, 1) * np.clip((d - t) / 0.15, 0, 1)
    return 0.8 * s * env / np.abs(s).max()


def clique(d=0.06):
    """clique seco (chave, câmbio)"""
    t = _t(d)
    s = _bp(_ruido(d), 1500, 6000) * np.exp(-t * 90)
    return 0.9 * s / np.abs(s).max()


def vidro_trinca(d=0.5):
    """pedra batendo no para-brisa: estalo seco + trinca chiando"""
    t = _t(d)
    estalo = _bp(_ruido(d), 1800, 7000) * np.exp(-60 * t) * 1.4
    trinca = _bp(_ruido(d), 3000, 9000) * np.exp(-9 * t) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 37 * t))) * 0.5
    bate = np.sin(2 * np.pi * 220 * t) * np.exp(-35 * t) * 0.5
    s = estalo + trinca + bate
    return s / (np.max(np.abs(s)) + 1e-9) * 0.9


def splash(d=0.7):
    """respingo d'água: ruído filtrado com ataque rápido e cauda borbulhante"""
    n = _ruido(d)
    x = _bp(n, 500, 4500) * _env(len(n), 0.004, 5.5)
    t = _t(d)
    bolhas = np.sin(2 * np.pi * (900 + 500 * np.sin(2 * np.pi * 13 * t)) * t) * np.exp(-t * 7) * 0.25
    y = x + bolhas[:len(x)]
    return y / (np.abs(y).max() + 1e-9) * 0.9
