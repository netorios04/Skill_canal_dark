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
