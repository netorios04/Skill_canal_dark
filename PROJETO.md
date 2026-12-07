# Projeto: Canal Dark de Shorts sobre Trânsito Brasileiro

Diário do projeto (atualizado em 07/12/2026). Se abrir numa conversa nova, cole este arquivo para o Claude retomar daqui.

## Método (do vídeo de referência)
1. Achar canais **validados lá fora**: primeiro vídeo há ≤ 3 semanas e já performando (EN/ES/DE/FR).
2. **Adaptar para a cultura brasileira**, sem só traduzir.
3. Conferir a **concorrência no Brasil**: oferta alta + views baixas = fuja; vários canais novos acertando = demanda > oferta, entre.
4. Produzir com **animação por código** (sem IA geradora de imagem), em velocidade: vários vídeos por semana.
5. A IA não faz título, roteiro nem nicho bons sozinha: quem direciona é você.

## Decisões tomadas
- **Idioma/país:** português, Brasil. **Formato:** Shorts (≤ 60 s).
- **Nicho escolhido:** trânsito brasileiro (regras, sinais, "quem paga", o que fazer em emergência), sempre com base no **CTB**.
- **Descartados:** "e se o crime fosse liberado" e "e se o mar subisse 100 m" (muita oferta e views baixas no BR: exemplo de tutorial copiado em massa).
- **Visual:** 3D low-poly por código (Three.js), aprovado ("1 milhão de vezes melhor" que o 2D).
- **Voz:** trocar por uma melhor (ElevenLabs). A atual é Piper/Faber (grátis). A voz da Microsoft é bloqueada na rede do ambiente.
- **Copiar tema/formato:** OK (modelar). Não copiar título nem thumbnail ao pé da letra; entregar algo a mais (ex.: o CTB).

## Referência principal (validação lá fora)
**Te Fuiste de Paso** (México, @? / 1º vídeo 18/11/2026): 52 vídeos, 33 mi de views, mediana de 228 mil. Só funciona no trânsito.
Três formatos de título:
1. "Se X acontecer, o pior que você pode fazer é Y" (4,3 mi / 3,3 mi / 2,3 mi)
2. "¿Quién tiene la culpa? / ¿Quién paga?" (4,1 mi / 1,9 mi / 1,1 mi)
3. "El idioma secreto de X: 4 mensajes que casi nadie entiende" (3,2 mi / 2,3 mi)
O que flopa lá: tudo fora do trânsito (casas pequenas, "e se a pimenta...").

## Concorrentes no Brasil (estudados)
| Canal | 1º vídeo | Inscritos | Mediana | Hits | Fraqueza |
|---|---|---|---|---|---|
| Rota Esperta (@rotaespertaguia) | 06/11 | 26,8 mil | 7,9 mil | "5 sinais da estrada (parte 2)" 1,1 mi; "Caminhão abriu pra esquerda? NÃO passe pela direita" 812 mil; "Seta do caminhão: 5 sinais" 390 mil; "Ponto cego do caminhão (moto)" 339 mil | Vídeos longos (1–7 min); atira em tudo (elétrico, revenda...); não usa as fórmulas do Te Fuiste |
| Vista Explodida (@Vista_Explodida) | 15/10 | 10,5 mil | 8 mil | "Sirene atrás no vermelho" 1,39 mi; "Policial não fala 'bê' no rádio" 1,29 mi; "Passar o lento pela direita dá multa?" 1,07 mi | Sem foco (micro-ondas, pombo, Pix...) |
| Trânsitô (@Trânsitôctb) | 06/11 | 1,7 mil | 5 mil | "Tolerância do radar" 88 mil; "Ambulância na cola" 82 mil | Vídeos de 2–2,5 min; títulos sem gancho |
Outros sinais no BR: "3 sinais de luz secretos dos caminhoneiros" 9,4 mi; "códigos de luz" 791 mil.
**Conclusão:** demanda > oferta; ninguém domina; a vaga é foco + ≤60 s + fórmulas do Te Fuiste + 3D + CTB.

## Pauta
- [x] V1: O idioma secreto dos caminhoneiros (4 sinais), com a virada "nenhum desses códigos está na lei". Pronto em 2D e 3D.
- [ ] V2: "Ele te fechou e freou do nada: quem paga?" (checar concorrência: `fechou e freou quem paga`)
- [ ] V3: "Se uma moto com garupa te seguir, o pior que você pode fazer é ir pra casa" (checar: `moto te seguindo o que fazer`)
- Ideias: caminhão abriu pra esquerda/não passe pela direita; ponto cego; alagamento ("parece pouca água"); rotatória; faixa de ônibus; motoboy no corredor/porta aberta; golpe do pneu; pedágio free flow; idioma secreto do agente de trânsito.
- Evitar no começo: ambulância/sirene no sinal vermelho (já feito 3x no BR).

## Arquivos e como rodar
- `minerar.py`: mineração de canais validados (YouTube Data API). `python3 minerar.py --idiomas en,es,de,fr`
- `validar_br.py`, `estudar_canais.py`: concorrência no BR / estudo de canais.
- `resultados/`: planilhas e JSONs (70 canais validados, estudos).
- `motor/motor.py`: motor 2D (Pillow): estrada, veículos, cartões, legendas, TTS (Piper), render.
- `motor3d/cena.html` + `render3d.js`: motor 3D (Three.js + Chromium headless). `npm i` dentro de `motor3d/`.
- `videos/v01_caminhoneiros.py` (2D) e `videos/v01_caminhoneiros_3d.py` (3D): roteiro, cenas e render.
- `vozes/`: modelos Piper pt_BR (baixados do Hugging Face; não precisam ir pro Git).
- **Chave da API do YouTube:** fica no ambiente (Network secret: host `www.googleapis.com`, header `X-Goog-Api-Key`). Nunca no código.
- **Cota da API:** 10.000 unidades/dia + limite de cerca de 100 buscas/dia. Zera por volta das 5h (Brasília). Busca = 100 unidades; o resto = 1.

## Próximos passos
1. Guardar o projeto de forma permanente (GitHub privado ou download).
2. Voz ElevenLabs.
3. Música e efeitos sonoros.
4. Roteiros V2/V3 e os temas validados.
5. Nome do canal, ritmo de postagem (meta: 1 a 3 por dia).

## Plano para 08/12 (definido pelo usuário em 07/12)
Objetivo: **não bater o martelo às pressas**. Achar um modelo com espaço real para crescer no Brasil. Sem resposta para agradar.
1. **GitHub:** o usuário cria um repositório **privado e vazio** (sugestão: `canal-dark`); o Claude conecta e sobe o projeto.
2. **Mineração ampla** (a cota de busca zera por volta das 5h de Brasília):
   - Rodar `minerar.py` com **termos de nichos variados** (não só "dark"): trânsito/carros, segurança e sobrevivência, dinheiro, saúde/corpo, animais, ciência, curiosidades do dia a dia, profissões, "o que acontece se", história. Foco em ES e EN. Usar ~80 buscas.
   - Comparar cada nicho candidato com o de trânsito numa **tabela de pontuação**: demanda lá fora · demanda no BR · concorrência no BR (mediana dos concorrentes) · dá pra adaptar (cultura BR) · encaixa no motor 3D · potencial de RPM · risco (informação errada/política).
   - O usuário confere a concorrência dos finalistas manualmente no YouTube (a API não vê tudo).
3. **Decisão:** se o trânsito seguir na frente, produzir. Se outro nicho ganhar, adaptar o motor.
4. **ElevenLabs:** integrar via chave (host `api.elevenlabs.io`, header `xi-api-key`, pelo formulário seguro). Lembrete: o plano grátis não permite uso comercial; para monetizar, é preciso um plano pago (o Starter é barato).

### Avaliação honesta do nicho de trânsito (07/12)
- A favor: demanda provada no BR (vários vídeos com 0,8–9 mi de views); nenhum canal domina (medianas de 5–8 mil); o formato encaixa perfeitamente no motor 3D; dá para adaptar de verdade (CTB, situações brasileiras).
- Contra: **a concorrência está crescendo rápido** (3–4 canais começaram entre out e nov/2026), então a janela fecha; Shorts no BR pagam pouco por view; exige checar a lei em todo roteiro (risco de informação errada); a mediana alta do Te Fuiste veio de foco absoluto e postagem de 2–3 vídeos por dia, o que exige ritmo.
