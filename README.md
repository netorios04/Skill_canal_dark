# Canal Dark: Shorts de trânsito brasileiro (animação 3D por código)

Leia **[PROJETO.md](PROJETO.md)** primeiro: tem o método, as decisões, os dados dos canais estudados, a pauta e os próximos passos.

## Preparar o ambiente
```bash
pip install requests pillow numpy piper-tts faster-whisper
./vozes/baixar_vozes.sh
(cd motor3d && npm install)
```
Também é preciso ter `ffmpeg` e o Chromium do Playwright, e a chave da YouTube Data API configurada como segredo de rede do ambiente (host `www.googleapis.com`, header `X-Goog-Api-Key`).

## Gerar o vídeo 1
```bash
python3 videos/v01_caminhoneiros_3d.py     # versão 3D (~8 min)
python3 videos/v01_caminhoneiros.py        # versão 2D (~1 min)
```
