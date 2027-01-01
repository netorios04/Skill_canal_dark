# Plano: monetizar e chegar a R$ 1.000/mês (feito em 08/12/2026)

## A conta
- Meta: R$ 1.000/mês, cerca de US$ 180–190 (confirmar o câmbio).
- Short BR paga em torno de US$ 0,02–0,05 por mil views (estimativa; o valor real aparece no Studio).
- Views necessárias: 4 a 9 milhões por mês, cerca de 6 mi no meio (~200 mil por dia somando todos os vídeos).
- Isso já cumpre o piso de 10 mi a cada 90 dias com folga.

## Fase 1: até 31/01/2027 (regra atual: 1.000 inscritos + 10 mi em 90 dias)
- Ritmo: 1 Short por dia com qualidade; 2 nos dias em que a produção render. Total de 50–60 vídeos.
- Formato principal: "quem tá errado / quem paga", com conflito entre dois lados. Os temas óbvios ficam de fora.
- Lote semanal: escrevo 5–7 roteiros de uma vez, o usuário grava todos e eu monto um por dia.
- Meta certa: 1.000 inscritos. Meta bônus: 10 mi em 90 dias, que só sai se 2–3 vídeos estourarem.
- Ativar a verificação em duas etapas da conta Google desde já.

## Fase 2: fev–abr (regra nova: 20 mi em 90 dias OU 8.000 h em vídeo longo)
- Vídeo longo de 8–12 min, juntando 10 situações re-renderizadas em 16:9 (é a mesma cena 3D, só muda a câmera).
- Conta: cada 100 mil views com 5 min assistidos dá cerca de 8.300 h.
- Continuar 1/dia nos Shorts.

## Fase 3: manter R$ 1.000/mês
- ~6 mi de views por mês nos Shorts + vídeo longo, que paga muito mais por view.
- Expandir o tema aos poucos: "o que fazer se…" (segurança no dia a dia, como o Te Fuiste de Paso). Testar 1 a cada 5 vídeos, só depois que o trânsito estiver firme.

## O que o usuário traz
- Gravar a narração (em lote).
- Prints do Studio 48 h depois de cada vídeo: "Visualizado vs. deslizado" e o gráfico de retenção (a API não mostra isso).
- Comentários com ideias de tema.
- Shorts virais do nicho (print + link).

## Revisão
- A cada 10 vídeos: o que pegou e o que não pegou; ajustar o formato.

## Atualização 12/12 — plano acelerado (usuário assinou ElevenLabs e tem tempo livre)
Base: PESQUISA.md. Mudanças:
- **Shorts: 2 por dia** (11h e 17h30 — atualizado 18/12: 17h30 é o principal, 19h estava fraco), no YouTube e no TikTok. Não mais que isso: a qualidade e a variação vêm primeiro.
- **3 formatos girando** (contra a saturação): "quem paga?" (2–3/semana), "contra o instinto: seu instinto manda X, não faz" (2–3/semana; frase própria, não traduzir "lo peor que puedes hacer"), "quem tem a preferência?" (1–2/semana). Sempre com perigo nos primeiros 2 s.
- **Vídeo longo começa já, não em fevereiro**: as 4.000 h valem pela regra atual até 31/01. 1 por semana, 16:9, roteiro original:
  1. "15 coisas que dão multa e quase ninguém sabe (2027)" ilustrado em 3D.
  2. "Você passaria na nova prova do Detran? Simulado em 3D".
  Depois alternar os dois formatos e medir.
- Reconstrução de acidente famoso: só mais pra frente, com cuidado (morte de pessoa real, risco de anúncio limitado).
- Revisão semanal: Studio de cada vídeo; formato que bate 77%+ em "continuaram assistindo" ganha mais espaço.

## Regra anti-cópia (12/12)
- Antes de fechar cada tema, conferir os títulos do Te Fuiste de Paso, Rota Esperta e Procondutor (scratchpad/yt/titulos_*.json, refazer pela API).
- Se um deles já fez o MESMO tema, troca. Tema genérico de trânsito pode, mas não em sequência deles.
- Lote 1 revisado: porta aberta, pneu estourou (Te Fuiste), cruzamento sem placa e aquaplanagem (Rota Esperta) e fumaça no capô (onda de Shorts iguais em nov/dez) foram trocados por pedra do caminhão, cavalo na rodovia, acelerador travou, estacionamento do mercado e sono ao volante.
- v01 (idioma secreto dos caminhoneiros) fica guardado: a série "idioma secreto" é marca do Te Fuiste.


## Ferramentas (não esquecer)
- **API do YouTube Data v3 já configurada** no ambiente (secret de rede em www.googleapis.com). Usar curl direto em https://www.googleapis.com/youtube/v3/... sem chave no código. Canal: UCVsykx75C6PqhymwY2Qd_CQ. Não usar yt-dlp (o YouTube bloqueia o servidor).
- **Capas:** seguir a regra de recorte do TikTok em marca/estilo_v2.md (título e plaquinha na faixa central 3:4).

## Leitura 19/12 (API)
- 11h: todos os Shorts entre 28k e 90k (ambulância 90k, ultrapassagem 62k, óleo 39k, pedra 30k, acelerador 28k).
- Noite (19h/17h30): 1,5k–8,6k, com UMA exceção: faixa de ônibus (17h20, 152k). Provável que tenha sido o tema, não o horário: fio às 17h30 fez 3,4k em 28h.
- Temas que ganham: briga/dúvida do dia a dia ("quem tá errado?", "quem paga?", "você avança?"). Temas raros de catástrofe (fio, roda, cavalo, água) rendem menos.
- Ação: vídeo mais forte (formato "quem paga/quem tá errado") sempre às 11h. Lote 4: priorizar situações do dia a dia com conflito.
- 19/12: o usuário agenda tudo que falta do lote 3 em 20/12 e abre um chat novo. No chat novo: ler PLANO.md e marca/estilo_v2.md (regras de capa, som e título-pergunta), depois roteiros do lote 4 focados em conflito do dia a dia.

## Ajustes 20/12 (vídeo "3.098 Shorts", detalhes em PESQUISA.md)
- Revisão a cada 10 vídeos: normal = mediana dos últimos 20 Shorts; acerto = 3x a mediana. Ver o que os acertos têm em comum.
- Depois de um acerto, os próximos 5 no mesmo formato (lote 4 = variações de "quem tá errado?" / "quem paga?" do dia a dia, a receita da faixa de ônibus).
- Teste de horário (decisão do usuário): 1 semana alternando o vídeo mais forte entre 11h e 17h30, pra separar horário de tema.
- Chave da API do YouTube salva de novo em 20/12: network secret em www.googleapis.com, caminho /youtube/v3/, cabeçalho X-Goog-Api-Key sem prefixo (o formulário do chat não aceita esse cabeçalho; tem que ser nas configurações do ambiente).

## Normal do canal (API, 20/12 manhã)
- Mediana dos últimos 20 Shorts com mais de 48 h: **~20,6 mil**. Acerto (3x) = **62 mil ou mais**.
- Acertos: faixa de ônibus 167k ("quem tá errado?", 17h20), ambulância 90k ("você avança?", 11h), ultrapassagem 63k ("quem tá errado?", 11h). Quase lá: caminhão abriu pra esquerda 54k, luz do óleo 47k, acostamento 38k.
- Em comum: briga com outro motorista/veículo numa situação que todo mundo já viveu, e uma decisão rápida ("avança?", "quem tá errado?"). Nada de catástrofe rara.
- Piores: roda 1,5k, água 1,5k, porta/moto 2,9k, furando fila 3,1k (título sem conflito claro), cavalo 3,5k, poça 3,6k, fio 4k.
- Erro de sequência: depois da faixa de ônibus (acerto), vieram fio, poça e água, três catástrofes, o contrário de "repetir a receita por 5 vídeos". Lote 4 corrige isso.
- Horário: os temas de conflito postados às 19h também foram mal (porta 2,9k, carreta 7,6k, pedestre 8,6k), então o horário da noite pesa, sim. Mas o 17h30 só recebeu UM tema de conflito (faixa, 167k); os outros foram catástrofe. Teste: colocar "quem tá errado?" às 17h30 no lote 4.

## TikTok (informado pelo usuário em 20/12)
- Começou depois do YouTube: 9 posts, 214 seguidores. Faixa de ônibus passou de 50 mil views lá também; os dois melhores no TikTok são faixa de ônibus e pedra do caminhão, e a maioria dos seguidores veio deles.
- No YouTube a pedra fez 30k (1,5x o normal; bom, não acerto).

## Por que a faixa de ônibus estourou (hipóteses, 20/12 — conferir no lote 4)
1. **Situação de cidade que todo mundo já viu**, até quem não dirige (passageiro de ônibus, motoboy). A maioria dos outros é de rodovia, que pouca gente vive.
2. **Crença comum virada:** quase todo mundo acha que entrar na faixa de ônibus é multa sempre. A resposta ("pra virar, no tracejado, pode") surpreende e dá razão a quem tava "errado". A pedra tem o mesmo efeito ("depende de onde a pedra saiu").
3. **Briga com emoção conhecida:** a buzina, a irritação do de trás. Todo mundo já buzinou ou levou buzinada.
4. **Dá pra escolher um lado no primeiro segundo**, sem saber nada de lei.
- Dado da API: os acertos têm MENOS curtida e comentário por mil views (faixa: 12 curtidas e 0,1 comentário por mil) que os vídeos médios (20–30 curtidas). Ou seja, o estouro não veio de comentário: veio de gente de fora parando no primeiro segundo e assistindo até o fim. Quem decide é o título-pergunta + a cena, não o "comenta aí".
- Lote 4: pelo menos 3 temas que cumprem 1+2+3+4 (cidade, crença errada, briga com emoção, lado fácil de escolher).

## Lote 4 e fim de ano (decisão do usuário, 20/12)
- De 22/12 a 04/01: **1 Short por dia, às 11h** (semana de Natal corrida). Sem vídeo longo até 04/01; depois volta pros longos (o da batida é o primeiro candidato).
- ElevenLabs: ~13 mil créditos. Roteiros de ~670 caracteres e **final curto**: só a pergunta, sem repetir o gancho inteiro (pedido do usuário).
- **Lição (usuário reprovou a primeira lista de 14):** fugir demais de tema já feito gerou ideias sem graça ("buzinou no verde", "celular no sinal"). Regra nova: **partir de outlier provado lá fora (milhões de views) que ainda não existe em português**, adaptar pro Brasil (sem traduzir). Anti-cópia vale pra canal brasileiro e pra título/roteiro, não pra ideia de outro país.
- Fazer em **lotes de 5**, revisar e só então seguir.
- **No máximo 2 ideias do Te Fuiste a cada 5** (regra aprovada 20/12); o resto de outros países/canais, até de outros nichos adaptados. Se aparecer muita ideia boa dele, avisar o usuário.
- Parte 1 (22 a 25/12, 11h): viatura, cerco na estrada, cachorro atropelado, desceu furioso. Na fila: moto com garupa, ambulância (abriu caminho e bateram). Ver roteiros/lote4_gravar.md. A primeira lista ficou em roteiros/descartados_lote4/.
- Aviso: o v27 (seta da esquerda do caminhão, agendado 21/12) tem o mesmo tema de um Short da Rota Esperta de 09/12. Já está agendado; só fica o registro.
- Observação: temas do Te Fuiste que nós fizemos à noite (porta/moto 2,9k; pedestre 8,6k) foram mal, e lá fizeram 1 mi+. O horário/execução pesou; agora tudo às 11h.
- Meta do usuário: 1.200 a 2.000 inscritos até 04/01 (hoje 597).

## Rotina de garimpagem (pedido do usuário, 20/12)
- Quando o trabalho do dia acabar e o usuário estiver com tempo, **oferecer**: "quer que eu garimpe temas virais novos?". Buscar outliers em vários países e também fora do nicho (ideias que dá pra adaptar pro trânsito).
- Fontes fixas: Te Fuiste de Paso, Desarmado, Numeronauta (MX); Drive Smart Academy, Rideshare Coach (EUA); Le Code Facile (FR). Conferir sempre se já existe em português.
- Cota da API: 10 mil/dia (~90 buscas), zera ~5h de Brasília.

## Duração e loop (combinado em 21/12)
- Duração varia de 35 a 50 s conforme o tema: não deixar todos com ~40 s. Ritmo da voz (Davi Andrei): ~16 caracteres/s → 560 a 800 caracteres.
- O loop fica: o fim emenda no começo (a última frase é a pergunta curta e a imagem volta pro quadro 0). É bom pra retenção.
- Nada de parágrafo extra gravado só pra cortar (gastava crédito do ElevenLabs). Só a frase curta final do loop, que entra no vídeo.
- Gancho: a pergunta vem antes da resposta; a resposta ("Não freia", "Não pega") só depois do "comenta aí".

## Plano do usuário pros vídeos longos (22/12)
- Até 04/01: 1 Short por dia (voz do ElevenLabs, a voz goiana criada no Voice Design + vilão fixo).
- Primeiro longo lá pro dia 6 ou 7/01. Depois, a meta é 1 longo por dia, gravado com a voz do próprio usuário (não dá crédito de ElevenLabs pra longo). É o caminho escolhido pra monetizar (4.000 h), mesmo que passe de 01/02.
- Antes disso (umas 2 semanas): busca profunda de temas de longo, inclusive fora do nicho de carro (ex.: canais de documentário feitos com IA que estão crescendo), pra achar o que está bombando e faz sentido.
- Ideias iniciais (brainstorm de 22/12): dia com o pior motorista do Brasil (vilão, contar infrações), prova do Detran em quiz, 12 emergências no carro, mitos do trânsito, bati o carro passo a passo, golpes no trânsito.
- Conta: ~20 longos até 01/02 precisariam de ~200 h cada (ex.: 8 min, 3 min de média assistida, ~4 mil views). Possível, não garantido.

## Balanço do canal (API, 24/12)
- 1.110 inscritos, 1,08 mi de views, 27 vídeos.
- Viatura (v31): 237 mil em 75 h (maior começo do canal). Cerco (v32): 40 mil em 27 h. Seta do caminhão: 59 mil.
- Padrão confirmado: o que estoura é "quem tá errado / quem paga" com conflito entre duas partes e resposta que surpreende, de preferência com veículo de autoridade ou situação que todo mundo vive (faixa de ônibus 243 mil, viatura 237 mil, ambulância 91 mil, ultrapassagem 69 mil). Dica técnica/curiosidade flopa (setinha da bomba 2,6 mil, poça 5,9 mil, fio 4,4 mil, carro na água 2,3 mil, roda 1,7 mil).
- Busca de 24/12 (último mês lá fora): patrulha Te Fuiste 4,47 mi; "who has the right of way" (Drive Smart) 3,29 mi; "dormiu no volante e bateram" (EUA) 2,69 mi; "se te mete y frena" 2,0 mi; "abres paso a la ambulancia y te chocan" 1,13 mi; moto na troca de faixa 544 mil; fila dupla 297 mil; engavetamento (toca o da frente e batem atrás) 266 mil.
- "Quem passa primeiro" já existe em português (Procondutor 2,87 mi em 11/2025): demanda provada no Brasil, mas não é lacuna. "Abriu caminho pra ambulância e bateram" não tem versão em português.
- Próximo escolhido: v35 ambulância (continuação dos dois maiores sucessos de autoridade) com a estreia do vilão (ele é quem acelera pela direita e bate) e da voz goiana.

## Aprendizados até 27/12 (v35 ambulância 11,5 mil em 40 h; v38 tiozão 3,1 mil em 20 h, 0 comentários)
- Funciona: autoridade ou tensão forte, perigo visível no quadro 0, resposta que vira a crença comum (viatura 257 mil, faixa de ônibus 243 mil).
- Fraco: situação comum sem susto, começo calmo (dois carros andando), título longo que conta a história.
- A cena tem que concordar com a resposta (lição do comentário da ambulância).
- Vilão (tiozão) entra como coadjuvante, não como o motivo do vídeo. Esperando prints do Studio (ficaram pra assistir / % assistido) pra separar gancho de tema.
- Próximo: v39 cruzamento sem sinalização, quem paga (demanda provada no Brasil: Procondutor 2,9 mi em 11/2025; EUA 3,3 mi em 11/2026). Quadro 0: os dois carros em rota de colisão.

## Selo de IA (decisão 27/12)
- Marcar SIM em todos os vídeos: YouTube ("Conteúdo alterado" = Sim) e TikTok ("Conteúdo gerado por IA" ligado).
- Motivo: animação + voz sintética genérica provavelmente nem exige, mas marcar não afeta alcance nem monetização, e deixar de marcar quando era exigido pode dar punição. Na dúvida, SIM.
- Selo ≠ revisão de monetização (conteúdo inautêntico/em série): são regras separadas.
- Retroativo no YouTube: Studio > Conteúdo > vídeo > Detalhes > Conteúdo alterado > Sim (começar pelos principais).

## Teste do selo de IA (28/12) — EM ANDAMENTO
- v40 (agente/radar) foi o 1º vídeo com selo de IA = SIM, e o único. Os antigos estão sem selo.
- Todo Short do canal pega ~200 views nos primeiros 10 min. O v40 ficou com 21 views em 2 h. Configurações iguais às do v38/v39 (kids=não, 44 s, HD, categoria 2, mesmo horário). A única diferença é o selo.
- Plano: esperar ~24 h. Se continuar travado, desmarcar o selo só no v40 e ver se destrava.
- Se ficar provado: Shorts sem selo (animação não realista + voz genérica, sem pessoa real, provavelmente não exigem). TikTok à parte.
- 30/12: decisão do usuário: NÃO desmarcar o v40 (medo de bugar mais). Daqui pra frente, todos os vídeos com selo = SIM, aceitando um possível limite de alcance. Acompanhar se os próximos Shorts com selo também começam devagar.
- 31/12: o usuário postou o v41 (trator) SEM selo. Resultado: 6,4 mil views, 147 curtidas e 7 comentários em 16,6 h. O v40 (com selo) tem 665 views em 68 h. Fortíssimo indício de que o selo segura a entrega dos Shorts.
  Regra a partir daqui: Shorts sem selo (animação claramente não realista + voz genérica não clonada: fora dos casos em que o YouTube exige). Nunca usar IA realista (pessoa real, lugar/evento real, voz clonada) sem selo.
- 01/01: v42 (quebrou na BR, 191 + números da BR) foi bem no TikTok; no YouTube, 1,7 mil em 18 h (começo mais lento). v41 (trator, sem selo) chegou a 17,9 mil em 43 h, o melhor desde a ambulância.
  Aprendizado: tema útil do dia a dia + pergunta direta ("onde você tá?", "você ultrapassa?") funciona; curiosidade pura (número da BR) só quando embrulhada num dilema.
