#!/usr/bin/env python3
"""Transcreve uma narração (MP3 do ElevenLabs) com tempo de cada palavra, para sincronizar as legendas.
Uso: HF_HUB_DISABLE_XET=1 python3 audios/transcrever.py audios/v04_narracao.mp3 audios/v04_palavras.json
Depois, revise o JSON: o Whisper erra palavras (ex.: "cumprido" -> "comprido")."""
import sys, json, subprocess
import numpy as np
from faster_whisper import WhisperModel

ent, sai = sys.argv[1], sys.argv[2]
raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", ent, "-ar", "16000", "-ac", "1", "-f", "f32le", "-"],
                     capture_output=True, check=True).stdout
audio = np.frombuffer(raw, dtype=np.float32)
modelo = WhisperModel("small", device="cpu", compute_type="int8")
segs, _ = modelo.transcribe(audio, language="pt", word_timestamps=True)
palavras = []
for s in segs:
    print(f"[{s.start:5.2f}-{s.end:5.2f}] {s.text}")
    palavras += [[w.word.strip(), round(w.start, 2), round(w.end, 2)] for w in s.words]
json.dump(palavras, open(sai, "w"), ensure_ascii=False)
print(len(palavras), "palavras ->", sai)
