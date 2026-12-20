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
