# Estilo v2 (padrão a partir do v18 – Roda)

Aprovado em 15/12. Referências: vídeo da ponte (desenho com contorno, personagens com emoção, medidas dentro da cena)
e TeoriaAceita (carimbos, balões). Não copiar nenhum dos dois; o que é nosso continua.

## Motor (estado de cada quadro)
- `s["look"] = "v2"`: céu em degradê, horizonte quente, luz de tarde (só de dia; à noite ignora).
- `s["contorno"] = True`: contorno de desenho em tudo.
- `s["car"]["cara"]`: normal | susto | nervoso | bravo | feliz | sono — aparece em câmera de frente.

## Camada gráfica (`videos/grafico2.py`)
- `medida(img, p1, p2, "11 m", dt, cor)`: seta dupla dentro da cena (pontos via `s["proj"]`).
- `onomatopeia(img, "CRÉC!", x, y, dt)`: só em impacto/batida (máx. 2 por vídeo).
- `balao(img, "EITA!", cabeça_proj, dt)`: reação do motorista ("você").
- `carimbo(img, ["INFRAÇÃO", "GRAVÍSSIMA"], x, y, dt)`: multa/infração/veredito.

## Continua igual (identidade)
Conversível vermelho, palavra grande colorida no meio, cartões no topo, título fixo desde o quadro 0,
cronômetro "O SEGUNDO ERRADO", card verde "O CERTO É:". Primeiro quadro claro, perigo visível.
Títulos: branco + vermelho (amarelo só na palavra falada).

## Regras de uso
- Pelo menos 1 close de reação (câmera "rosto") no momento do perigo.
- Toda distância/velocidade importante vira `medida` dentro da cena, não cartão.

## Capas (regra do usuário, 19/12)
- O TikTok mostra a capa cortada em ~3:4 (1080×1440, centro da imagem 1080×1920). Na capa antiga, a plaquinha de baixo (ex.: "NORMAL OU PROBLEMA?") era cortada.
- Daqui em diante: título E plaquinha dentro da faixa segura central, y entre ~260 e ~1660 (com margem). Nada importante acima de 260 nem abaixo de 1660.
- A capa continua 1080×1920 (boa pro YouTube); só o conteúdo fica concentrado no meio.
- Conferir sempre gerando um recorte 3:4 central da capa antes de entregar.

## Som (regra do usuário, 19/12)
- Nada de som contínuo ou repetido o vídeo todo (chuva, água, estrada, pisca, gota, faísca, pops): o usuário ouve como chiado/loop.
- Ambiente só na abertura e no momento do acontecimento, baixo (≤0,05) e grave. Pops: no máximo ~6 por vídeo.

## Título de abertura no vídeo (regra 19/12, dados do Studio)
- Fio (título-afirmação "FIO DE ALTA TENSÃO NO SEU CARRO"): 60,7% continuaram, 39,3% passaram direto.
- Faixa de ônibus (título-pergunta "QUEM TÁ ERRADO?"): 78,7% continuaram, 21,3% passaram direto.
- Daqui em diante: o título fixo do frame 0 é SEMPRE uma pergunta curta e grande ("QUEM PAGA?", "QUEM TÁ ERRADO?", "SAI OU FICA?"), igual à capa. Perigo grande e fácil de ler no celular (nada de elemento fino), e o motorista já com cara de susto.
- Lote 3 (árvore, bomba, serra) ficou com afirmação, por decisão do usuário: não refazer.

## Teste do mudo (20/12, ver PESQUISA.md)
- Antes de entregar: ver o primeiro quadro sem som. Tem que dar pra entender o que está acontecendo e por que é perigoso/estranho sem ouvir nada. Se não der, refazer o quadro 0.

## Referência do usuário (20/12): Short 3D "fila na obra" (Guilherme × Seu Osmar)
Vídeo de ~60 s, 3D low-poly sem contorno, cores pastel, rodovia com obra. Usar como inspiração, sem copiar personagem, história nem texto.
O que faz ele prender:
1. **História com gente e com o que está em jogo:** "ESSE É O GUILHERME" (o apressado), "SEU OSMAR" (idoso, "HEMODIÁLISE 14H", "FALTAM 9 MIN"). Tem nome, motivo e relógio. O nosso é sempre "você", sem nada em jogo.
2. **Etiquetas amarelas no topo com fatos curtos** (tempo, distância, dinheiro): "2 KM DE FILA", "20 MIN NA FILA", "R$ 7 MIL", "NEM UMA FOLHA". Contam a história sem narração.
3. **Personagens com idade e jeito diferentes** (idoso de barba, senhora de óculos, motorista bravo), close dentro do carro com câmera no painel, olhos grandes e expressão forte.
4. **Câmera muito variada e cortes a cada ~1–2 s:** rente ao pneu, cone em primeiro plano, para-choque do caminhão a "MEIO METRO", vista de cima, ponto de vista do motorista.
5. **Multa como papel de autuação:** cartão branco com faixa laranja "GRAVE", a infração por extenso, "Art. 192 do CTB", "R$ 195,23"; depois encolhe pro canto. Mais legível e "real" que o carimbo.
6. **Castigo no final (justiça):** quem furou a fila quase entra embaixo do caminhão de brita, leva R$ 7 mil de funilaria + multa. Termina com pergunta: "E A FILA?".
7. Fumaça/poeira em bolinhas low-poly na freada e no impacto.

Decisão do usuário (20/12):
- **Contorno preto FICA** (é a nossa marca; ele gosta). Nada de versão pastel sem contorno.
- **Carimbo FICA** (é nosso). Cartão de autuação descartado.
- **Adotar:** closes colados (pneu, para-choque, retrovisor, rosto) e **corte a cada ~1,5 s**.
- **Adotar:** etiquetas amarelas de contexto no topo, só visuais (não gastam ElevenLabs). Ex.: "SINAL VERDE PRA VOCÊ", "SEM SIRENE", "BR-116, 23H40".
- **Nome pro outro personagem: não por enquanto.** O que prende é o que está em jogo (motivo, relógio, dinheiro), e isso cabe na etiqueta. Nome só se a história depender dele.
- O estilo v2 já está funcionando (faixa de ônibus 167k, ambulância 90k, ultrapassagem 63k): mudar aos poucos, não refazer.
- Primeiro teste: v31 viatura (22/12).

### Resultado do teste (21/12)
v31 viatura aprovado pelo usuário com: etiquetas amarelas no topo (`g2.etiqueta`, fatos curtos, só visual, fora das cenas com título/cards), closes colados e corte a cada ~1,5 s, viatura no motor 3D (`s.viat`). Vira padrão dos próximos (v32 em diante).

## Vilão fixo (estreia no v35, 25/12)
- No motor: `s.vilao = {x,z,yaw,roll,cara,freio,pisca,on,braco,cabeca,olha}` (cena.html, fazVilao).
- Visual fixo: conversível verde-limão (#9bdc28) com aerofólio preto e faixa preta no capô; moicano verde-limão (laterais raspadas), óculos escuros, sobrancelha grossa franzida, bigode, regata laranja (braços de fora), cordão de ouro com pingente.
- Caras: normal (meio sorriso de folgado), ri (gargalhada), susto, murcho (perdeu).
- Papel varia por vídeo (nunca policial). Cor da palavra dele na legenda: verde-limão. Ele ganha um "UAI, SÔ!" verde-limão no momento da piada.
- Na narração ele é "o moicano" (descreve o que se vê, então funciona pra quem nunca viu o canal). Nome próprio: deixar o público escolher no comentário fixado e adotar o mais curtido.

## Vilão oficial: o tiozão da caminhonete (escolhido em 26/12, substitui o moicano)
- Motivo: o público é mais velho; o moicano ficou com cara de desenho infantil. O tiozão é um tipo real que todo mundo reconhece ("meu sogro é igualzinho").
- No motor: `s.tio = {x,z,yaw,roll,cara,freio,pisca,on,cabeca,olha}` (cena.html, fazTio). Caras: normal (sorrisinho de quem tem razão), ri, susto, murcho.
- Visual: caminhonete prata cabine dupla com santo antônio cromado; careca em cima, grisalho dos lados; bigodão grisalho; óculos espelhados de armação dourada; camisa polo azul de gola branca; braço esquerdo pra fora da janela.
- Na narração: "o tiozão da caminhonete" na primeira vez, depois "o tiozão". Nome próprio: o público escolhe no comentário fixado.
- Regra: sempre o folgado confiante (infração, falta de educação, esperteza que dá errado). Nunca o velho atrapalhado, nunca criminoso, nunca policial.
- Close dele: câmera pela frente, pelo para-brisa (a coluna lateral tapa de lado).
- O moicano (s.vilao) fica no motor, mas não é mais usado.
