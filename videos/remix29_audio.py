# Troca só o áudio do v29 seguindo a regra de som de 19/12 (sem estrada/motor contínuo, máx. 6 pops)
import os, sys, subprocess, shutil
import numpy as np
V = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, V); sys.argv = ["x"]
import v29_cambio_serra as v
import sfx
SCR = os.environ.get("SCR", "/tmp")

def janela(x, fade=0.6):
    n = int(sfx.SR * fade); e = np.ones(len(x)); r = np.linspace(0, 1, n)
    e[:n] = r; e[-n:] = r[::-1]; return x * e

M, DUR = v.M, v.DUR
tr = sfx.Trilha(DUR)
tr.add(0, janela(sfx.estrada(2.8)), 0.04)                    # abertura
ev0, ev1 = M["e_pior"] - 0.3, M["mole"] + 1.0                 # freio esquentando / pedal mole
tr.add(ev0, janela(sfx.estrada(ev1 - ev0)), 0.045)
for c in v.CENAS:
    tr.add(c - 0.18, sfx.whoosh(), 0.35)
for c in v.CORTES:
    if all(abs(c - x) > 0.3 for x in v.CENAS):
        tr.add(c - 0.12, sfx.whoosh(0.25), 0.16)
for t0 in (M["n1"] - 0.25, M["ponto"] - 0.1, M["d1"] - 0.2, M["n2"] - 0.1, M["l"] - 0.2):
    tr.add(t0, sfx.clique(), 0.6)
tr.add(M["nao"] - 0.1, sfx.errado(), 0.4)
tr.add(M["e_"], sfx.errado(), 0.3)
tr.add(M["injecao"] - 0.15, sfx.certo(), 0.3)
tr.add(M["n2"] - 0.1, sfx.errado(), 0.3)
tr.add(M["todo"] - 0.3, sfx.freada(1.6), 0.18)
tr.add(M["esquenta"] - 0.1, sfx._bp(sfx._ruido(1.2), 2500, 7000) * sfx._env(int(sfx.SR * 1.2), 0.05, 2.0), 0.25)
tr.add(M["mole"] - 0.2, sfx.errado(), 0.4)
tr.add(M["certo"] - 0.1, sfx.certo(), 0.35)
tr.add(M["infracao"] - 0.15, sfx.errado(), 0.4)
for i, p in enumerate([M["e_pior"], M["perde"] - 0.15, M["forca"] - 0.2, M["forte"] - 0.2, M["manual"] - 0.2, M["e_inf"]]):
    tr.add(p, sfx.pop(760 + 120 * (i % 3)), 0.32)
SFX = os.path.join(SCR, "sfx29.wav"); tr.salvar(SFX, DUR)
src = v.SAIDA; bak = os.path.join(SCR, "29_cambio_serra_ANTIGO.mp4"); out = os.path.join(SCR, "29_novo.mp4")
shutil.copy(src, bak)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", bak, "-i", v.AUDIO, "-i", SFX, "-filter_complex",
    "[1:a]" + v.MIX.format(s=2) + f",afade=t=out:st={DUR - 0.06:.3f}:d=0.06[a]", "-map", "0:v", "-map", "[a]",
    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{DUR:.2f}", "-movflags", "+faststart", out], check=True)
shutil.move(out, src); print("OK", round(DUR, 2))
