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
- **Nome do canal:** Segundo Errado (escolhido em 07/12). Marca em `marca/` (avatar, banner, descrição).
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
| Modo do Saber (@mododosaber) | 26/11 | 11,7 mil | 7 mil | "6 códigos de luz que todo motorista devia saber" 834 mil (05/12); "O pneu estourou: você ia pisar no freio?" 158 mil; "códigos de luz parte 2" 84 mil | Canal de "como funciona"/ar-condicionado que **migrou para trânsito** porque é o que pega; vídeos de 1:40–3:00 |
| Trânsitô (@Trânsitôctb) | 06/11 | 1,7 mil | 5 mil | "Tolerância do radar" 88 mil; "Ambulância na cola" 82 mil | Vídeos de 2–2,5 min; títulos sem gancho |
Outros sinais no BR: "3 sinais de luz secretos dos caminhoneiros" 9,4 mi; "códigos de luz" 791 mil.
**Conclusão:** demanda > oferta; ninguém domina; a vaga é foco + ≤60 s + fórmulas do Te Fuiste + 3D + CTB.

## Decisão (07/12): **NICHO = TRÂNSITO.** Martelo batido.

## Pauta dos 5 primeiros (07/12)
Regra: tema **já validado no BR** (hit de concorrente) + **fórmula do Te Fuiste** + ângulo próprio + base no CTB.
1. ✅ Idioma secreto dos caminhoneiros (pronto). Postar primeiro, porque "códigos de luz" tende a saturar logo.
2. "O idioma secreto do apito do guarda: X sinais que quase ninguém entende". Família validada: "policial nunca fala 'bê' no rádio" fez 1,29 mi (Vista Explodida); "idioma secreto do agente de trânsito" fez 538 mil (Te Fuiste). Base: CTB, Anexo II (sinais sonoros e gestos). **Conferir o texto oficial.**
3. "O caminhão abriu pra esquerda: o pior que você pode fazer é passar pela direita". BR: 812 mil (Rota Esperta), mas com outro título e outro formato.
4. "Se você está aqui, o caminhão não te vê: o ponto cego que mata motociclista". BR: 339 mil (Rota Esperta).
5. (aposta) "Você foi pelo acostamento e a carreta te pegou: quem paga?" Te Fuiste: 4,1 mi; no BR a busca não achou nada (pouca oferta, demanda no BR não provada).
Reserva: "pneu estourou: o pior é pisar no freio" (BR 158 mil); "lento na esquerda, passar pela direita: quem leva multa?" (BR 1,07 mi); "dirigir à noite na estrada" (BR 173 mil).
Fora da pauta: radar (flopa em todos os canais), ambulância, códigos de luz parte 2.

## Pauta (antiga)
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
2. Voz ElevenLabs: o usuário ainda vai criar a conta (Starter, por ter licença comercial). Depois, cadastrar a chave no ambiente `skill_canal_dark` (host `api.elevenlabs.io`, header `xi-api-key`) e também a do YouTube.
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

## Mineração ampla (07/12, ~11h30)
- 60 buscas (22 categorias × EN/ES + 8 DE + 8 FR, só Shorts, 1º vídeo ≤ 21 dias, ≥ 50 mil views): 2.173 canais → **138 validados**. Arquivo: `resultados/canais_validados_2026-12-07_1138.*`. Lista de termos: `nichos_amplos.json` (`python3 minerar.py --lista nichos_amplos.json --so-shorts`).
- Concorrência no BR dos finalistas: `resultados/validacao_br_finalistas_2026-12-07.json`.

### Tabela de pontuação (1 = ruim, 5 = ótimo)
| Nicho | Demanda lá fora | Demanda BR | Concorrência BR (5 = fraca) | Adaptável | Encaixa no motor 3D | RPM | Risco (5 = baixo) | Total |
|---|---|---|---|---|---|---|---|---|
| **Trânsito + emergência (Te Fuiste)** | 5 (2 mi/dia; JJFLIMSS-FR "drivers talk with lights" 2,5 mi) | 5 | 3 (3–4 canais novos, nenhum dominante) | 5 | 5 (pronto) | 3 | 3 (lei) | **29** |
| Golpes no formato "o pior que você pode fazer" | 4 (Numeronauta-ES "tarjeta atorada en el cajero" 2,8 mi em 2 dias) | 3 (golpe do Pix até 640 mil; fragmentado, só jornal/especialista) | 5 (ninguém faz no formato) | 5 | 3 (precisa de pessoas, celular, caixa) | 4 | 3 | **27** |
| Como funciona por dentro | 4 | 5 | 1 (**Desmontando o Mundo**: criado jul/2026, 596 mil inscritos, domina) | 2 (tema universal = tradução) | 2 (cada objeto é um modelo novo) | 3 | 4 | 21 |
| Comida "você faz errado" | 5 (Platopedia 1,4 mi/dia) | 2 | 4 | 4 | 1 | 3 | 5 | 24 |
| Corpo/saúde "o que acontece com seu corpo" | 3 (saturado lá fora) | 2 (Corpo em 3D flopou) | 2 | 2 | 2 | 3 | 1 (saúde) | 15 |
| Mapas "e se" | 4 | 4 | 2 | 4 | 3 | 2 | 4 | 23 |

**Conclusão:** trânsito continua em 1º. Golpes no formato "o pior que você pode fazer" é um **segundo canal** promissor (lacuna real no BR, mas a demanda no BR nesse formato ainda não está provada).

## Ambiente
- Criado o ambiente pessoal **`skill_canal_dark`** (ligado ao repositório; rede: YouTube e Hugging Face). Use nas próximas sessões. Cadastre lá as chaves do YouTube e da ElevenLabs (ainda estão/estarão no Default).

## Nome do canal (07/12): @ livres no YouTube
Livres: @pontocego (mas @pontocegobr/@opontocego/@pontocegooficial estão ocupados), @segundoerrado, @antesdefrear, @eagoramotorista, @reacaocerta, @oerroquemata, @naonahorah, @seuinstintoerra.
Ocupados: setaligada, olhonapista, pistalivre, leidaestrada, naofacaisso, saidessa, instintoerrado, quempaga, contraoinstinto...
**Aprendizado no caminho:** "Instinto Errado" (BR, desde 30/11) copia o Te Fuiste em **emergências genéricas** (cobra, abelha, kit da Defesa Civil) e está **flopando** (9 a 1,7 mil views). "Contra o Instinto" (sobrevivência "e se") fez um hit de 392 mil (tornado) e o resto ficou entre 200 e 6 mil. Confirma: **o que pega é trânsito**, e emergência genérica não pega.

## Vídeo 3 (07/12): "O caminhão abriu pra esquerda: o pior que você pode fazer é passar pela direita"
- Narração: ElevenLabs, voz **Davi Andrei** (gerada pelo usuário no plano grátis) -> `audios/v03_narracao.mp3` (40,7 s).
- Legendas: `audios/transcrever.py` (Whisper `small`, tempos por palavra) -> `audios/v03_palavras.json`, revisado à mão.
- Cena: `videos/v03_caminhao_direita.py`. Motor 3D ganhou o mundo "cruz" (cruzamento urbano), a carreta articulada (cavalo + semirreboque com cinemática real de arrasto), um tubo de trajeto livre e a zona de ponto cego.
- Lei citada: CTB art. 29, IX (ultrapassar pela direita só se o da frente sinalizar que vai à esquerda) e art. 199 (multa, infração média). **Conferir antes de postar.**
- Fluxo novo: o usuário manda o MP3 -> transcrever -> corrigir palavras -> coreografar a cena pelos tempos.

## 07/12 (tarde): qualidade acima de volume
- **Diretriz do usuário:** prefere 1 vídeo por semana que faça 1 milhão a 10 vídeos de 20-30 mil. Nada vai ao ar sem estar bom; pedir mais referências sempre que houver dúvida.
- **Análise hits x flops:** `analise_roteiros/ANALISE.md` (modelo de roteiro em 6 partes, legenda de 1 palavra, rótulos coloridos, loop).
- **Motor atualizado:** pista dupla com acostamento, carretas coloridas, conversível com motorista ("VOCÊ"), caminhonete quebrada, triângulo, fumaça, projeção 3D→tela para rótulos; `palavra_grande`, `rotulo`, `titulo`, `alinhar_roteiro` (roteiro exato + tempos do Whisper).
- **Vídeo 5 (acostamento, quem paga?)**: novo carro-chefe, no modelo completo. Roteiro: `roteiros/v05_acostamento.txt`. Leis citadas (conferir): CTB art. 202 (ultrapassar pelo acostamento, gravíssima, multa x5), art. 61 (caminhão na pista dupla: 90 km/h), art. 30 (quem é ultrapassado não acelera).
- **Vídeos 1 e 3**: roteiros revisados (`roteiros/`), com número surpresa (pisca-alerta andando = infração média, art. 251; passar pela direita = média, 4 pontos, art. 199) e loop. O código remapeia a narração nova na animação existente: basta salvar `audios/v01_narracao_v2.mp3` / `v03_narracao_v2.mp3`, transcrever e renderizar.

## Checklist de postagem (LEMBRAR O USUÁRIO ANTES DE CADA VÍDEO)
Vídeo do acostamento postado em 07/12/2026: https://www.youtube.com/shorts/CE1PDl7HmFI
(saiu na categoria "Pessoas e blogs" e sem comentário fixado; o usuário preferiu não mexer).
Antes do próximo:
1. Configurar a categoria padrão uma vez: Studio > Configurações > Envio padrão > Configurações avançadas > Categoria = Autos e veículos.
2. Ao subir: título, descrição (com "Voz: elevenlabs.io" + artigos do CTB), "não é para crianças", conteúdo alterado = Não, miniatura 1080x1920.
3. Logo depois de publicar: comentar a pergunta do vídeo (ex.: "Vermelho, azul ou amarelo? 👇") e fixar.
4. 24 h depois: print do Analytics (retenção + "Visualizado x Deslizado").

## Aprendizados do concorrente Rota Esperta (07/12)
- Canal BR no mesmo nicho (3D low-poly parecido com o nosso). "O caminhão abriu pra esquerda? NÃO passe pela direita" = 848 mil views.
- Gancho deles: câmera BAIXA atrás do carro e contexto escrito desde o 1º quadro. Nós: câmera baixa ok, mas o texto do 1º quadro é a NOSSA pergunta (ex.: "PASSA OU ESPERA?") + rótulos VOCÊ/CARRETA; não repetir frases/setas deles.
- Legenda deles fica no meio da tela (~65%). A nossa estava a 81% (y=1560), onde no celular a interface (título/canal) cobre.
  -> A partir do vídeo do caminhão: legenda em y≈1440. Usar isso nos próximos.
- Antes de produzir um tema: pesquisar se já foi feito no BR (API: search regionCode=BR) e ver o canal Rota Esperta.

## Feedback do usuário (07/12, noite): vídeo do caminhão "informação demais"
- Tic-tic do pisca tocando o vídeo todo, whoosh em todo corte, pop em todo rótulo, zoom+flash em todo corte = cansativo.
- Regra nova: efeito sonoro só onde conta a história (batida, freada, buzina, errado/certo); pisca só em close;
  whoosh só nas trocas grandes de cena; pisca só quando a narração fala dele.
- Cortes de câmera (2-3 s) + zoom rápido em cada corte + flash na troca de cena: o usuário GOSTA, manter (Shorts precisa de dinamismo).
  O incômodo era só o excesso de SOM e de coisa piscando sem motivo. "Excesso faz parte, só não pode ser exagerado."
- Comparação (contagem pelo código): acostamento = 18 cortes c/ zoom, 18 whoosh, 24 pops, pisca ~19 s -> deu certo (17 mil views em ~1 dia).
  Caminhão 1ª versão = pisca da carreta ~165 tic-tics e luz piscando 49 s (isso era o excesso). Versão final: 18 cortes c/ zoom, 7 whoosh, 4 pops, pisca ~5 s.
  => Referência de equilíbrio: nível do acostamento. Nada repetindo sem parar no fundo (som ou luz).
- Comentários do acostamento: gente respondendo a cor e discutindo culpa. Pauta tirada dos comentários: "caminhão na faixa da esquerda: pode?" (conferir CTB).

## Desempenho (08/12/2026, ~20h)
- Acostamento (CE1PDl7HmFI): 31,2 mil views em ~31h, 858 likes, ainda subindo.
- Caminhão "passa ou espera" (9Tr5xINPhdg): 2,2 mil em ~8h. Hipótese: a resposta é óbvia (pouca discordância) e o tema já tinha sido feito (Rota Esperta, 848 mil).
- Lição: temas de "um contra o outro" em que cada lado acha uma coisa engajam mais que perguntas com resposta óbvia.
- Carreta na esquerda (v06) postado às ~20h20. O tema existe no BR (vídeo real com 5,8 mi views), mas o ângulo "os dois erraram" é nosso.

## Correção (09/12/2026, 13h40)
- Caminhão (9Tr5xINPhdg) saiu de 2,2 mil (8 h) para 42,1 mil (26 h), 801 likes, e passou o acostamento (33,8 mil).
- O diagnóstico de 08/12 ("resposta óbvia, tema já feito") estava errado. Short pode demorar 1 dia pra decolar.
- Regra: não julgar vídeo antes de 48 h.
- Carreta (g9lSKRa3gBA): 1,5 mil em 17 h, ritmo parecido com o do caminhão no início.
- Canal: 88 inscritos.

## Studio (10/12/2026): carreta x caminhão
- Caminhão: 78,8% continuaram assistindo, ~27 s de 49 s em média, +50 inscritos, 48,3 mil views vindas do feed.
- Carreta: 74,5% continuaram assistindo, ~22 s de 45 s em média, +3 inscritos, 5,8 mil views vindas do feed.
- Leitura: os dois vídeos são bons. ~4 pontos de diferença no "continuaram assistindo" parecem decidir se o YouTube amplia o teste.
- Hipótese de gancho: pergunta de AÇÃO pra quem assiste ("passa ou espera?") > pergunta de JULGAMENTO ("quem tá errado?").
- Meta: ficar perto de 80% em "continuaram assistindo".

## Padrão (11/12/2026)
- Os vídeos que melhor foram têm perigo ou susto: caminhão 50 mil, acostamento 36,7 mil, batida 9,3 mil em 25 h.
- Os mais fracos são de regra ou etiqueta: zíper 2,5 mil em 42 h, carreta na esquerda 7,1 mil.
- A hipótese do "gancho de ação" não se confirmou: o zíper tinha esse gancho e foi o pior.
- Regra daqui pra frente: priorizar temas em que dá pra mostrar o perigo ou a batida já nos primeiros 2 s.

### Studio 12/12 (48 h) — zíper x batida
- Zíper: 75,4% continuaram assistindo, ~1,2 mil no feed, 57 likes (4,7% dos views), +4 inscritos. O feed parou de empurrar.
- Batida: 78,8% continuaram assistindo, 25,2 mil no feed, 621 pela pesquisa, 689 likes, +38 inscritos, 2ª onda (pico ~3,2 mil/h perto das 48 h).
- Junto com caminhão (78,8%) e carreta (74,5%), o corte parece ficar perto de ~77%: abaixo disso o feed para; acima disso ele continua testando.
- Zíper teve proporção de likes MAIOR: quem ficou gostou. O problema foi a rolagem no 1º segundo (sem perigo no gancho).
- Regra: batida/susto no 1º segundo; tema de "regra/etiqueta" só se tiver perigo visível no gancho.
