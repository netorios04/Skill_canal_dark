#!/usr/bin/env bash
# Baixa as vozes Piper pt_BR (Hugging Face) usadas pelo motor.
set -e
cd "$(dirname "$0")"
for v in faber/medium/pt_BR-faber-medium cadu/medium/pt_BR-cadu-medium jeff/medium/pt_BR-jeff-medium; do
  n=$(basename "$v")
  for ext in onnx onnx.json; do
    [ -f "$n.$ext" ] || curl -sSfL -o "$n.$ext" "https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR/$v.$ext"
  done
done
echo "vozes ok"
