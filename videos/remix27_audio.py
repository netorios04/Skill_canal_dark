# Troca só o áudio do v27 seguindo a regra de som de 19/12 (sem estrada/motor contínuo, máx. 6 pops)
import os, sys, subprocess, shutil
import numpy as np
V = "/home/user/Skill_canal_dark/videos"
sys.path.insert(0, V); sys.argv = ["x"]
import v27_seta_caminhao as v
import sfx

def janela(x, fade=0.6):
    n = int(sfx.SR * fade); e = np.ones(len(x)); r = np.linspace(0, 1, n)
    e[:n] = r; e[-n:] = r[::-1]; return x * e

M, DUR = v.M, v.DUR
tr = sfx.Trilha(DUR)
a0 = max(2.5, M["pista"] + 0.6)                       # abertura
tr.add(0, janela(sfx.estrada(a0)), 0.04)
ev0, ev1 = M["e_pior"] - 0.3, M["sai"] + 2.0          # o acontecimento
tr.add(ev0, janela(sfx.estrada(ev1 - ev0)), 0.045)
tr.add(M["sai"] - 0.2, janela(sfx.motor_ronco(1.6, 50, 95), 0.3), 0.05)
t0 = 0.0
while t0 < DUR - 0.2:
    momento = t0 < M["pista"] or M["seta2"] - 0.3 <= t0 < M["passa"] or M["pior"] <= t0 < M["sai"] + 0.8 or v.cena(t0) == "loop"
    if v.mundo(t0)[3] and momento:
        tr.add(t0, sfx.pisca_tic(), 0.16)
    t0 += 1 / 1.7
for c in v.CENAS:
    tr.add(c - 0.18, sfx.whoosh(), 0.35)
for c in v.CORTES:
    if all(abs(c - x) > 0.3 for x in v.CENAS):
        tr.add(c - 0.12, sfx.whoosh(0.25), 0.16)
tr.add(M["vem"] - 0.6, sfx.buzina_carro(0.9), 0.35)
tr.add(M["contrario"] - 0.3, sfx.errado(), 0.35)
tr.add(M["sai"] + 0.45, sfx.freada(1.0), 0.5)
tr.add(M["sai"] + 0.5, sfx.buzina_caminhao(1.0), 0.4)
tr.add(M["responsa"] - 0.2, sfx.errado(), 0.35)
tr.add(M["sobra"] - 0.2, sfx.certo(), 0.35)
for i, p in enumerate([M["passa"] - 0.1, M["espera"] - 0.1, M["nao"] - 0.1, M["virar"] - 0.2, M["direita"] - 0.2, M["certo"] - 0.1]):
    tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.32)
SFX = "/tmp/claude-0/s/504883848337/scratchpad/sfx27.wav"; tr.salvar(SFX, DUR)
src = os.path.join(V, "27_seta_caminhao.mp4"); bak = "/tmp/claude-0/s/504883848337/scratchpad/27_seta_caminhao_ANTIGO.mp4"
shutil.copy(src, bak)
out = "/tmp/claude-0/s/504883848337/scratchpad/27_novo.mp4"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", bak, "-i", v.AUDIO, "-i", SFX, "-filter_complex",
    "[1:a]" + v.MIX.format(s=2) + f",afade=t=out:st={DUR - 0.06:.3f}:d=0.06[a]", "-map", "0:v", "-map", "[a]",
    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{DUR:.2f}", "-movflags", "+faststart", out], check=True)
shutil.move(out, src); print("OK", DUR, M["e_pior"], M["sai"])
