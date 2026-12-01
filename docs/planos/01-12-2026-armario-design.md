# Armário de roupinhas: desenho

Data: 01/12/2026. Situação: aprovado em 01/12/2026; 22 roupas entregues. Falta a escolha de roupa no sandbox.

## Intenção

Dar ao mascote roupas e cosplays escolhidos pelo menu, por diversão. É o mesmo bichinho vestido, num
subprojeto isolado.

**Sucesso:** escolher uma roupa no menu, ele continuar com todas as animações e o PC não sentir.

**Fora do escopo:** trocar o formato do personagem, criar o personagem original, editor de roupas, janela de
armário com grade, roupa diferente por sessão, baixar roupas da internet.

**Fracasso, mesmo funcionando:** sem roupa ele ficar diferente de hoje; o rosto perder as expressões;
um arquivo de roupa errado derrubar o app.

## Abordagens

| | Como é | Ganha | Perde |
|---|---|---|---|
| A. Roupas no código | uma função Python por roupa | menos trabalho agora | roupa nova mexe no programa |
| **B. Um arquivo por roupa (escolhida)** | retângulos e cores em JSON | roupa nova é só um arquivo, não executa código, fácil de remover | precisa de leitor e conversão das 22 |

## Visual aprovado

- A roupa do tronco começa na linha 5 (um quadradinho abaixo dos olhos), deixando espaço de rosto.
- A manga pinta o braço no lugar atual. Nenhum gesto muda de posição. A mão continua laranja.
- Calça e sapato pintam as pernas.
- Cada roupa pode ter peças na cabeça e no rosto.

## Primeira leva (22)

- **`genericas/` (13):** ternos preto, branco e laranja, pirata, mago, astronauta, chef, Papai Noel,
  bombeiro, policial, formatura, cowboy, rei.
- **`personagens/` (9):** Mario, Luigi, Naruto, Homem-Aranha, Batman, Goku, Link, Harry Potter,
  Bob Esponja.

As pastas ficam em `assets/roupas/`.

## Menu e config

- Submenu **Armário**: "Sem roupa", depois "Roupas" e "Personagens", uma marcada por vez, com miniatura.
- Item **Manter chapéus automáticos** (liga e desliga).
- Config: `roupa` (nome do arquivo, vazio = sem roupa) e `chapeus_automaticos` (padrão: desligado).
- A troca vale na hora.

## Formato da roupa

Um JSON com `nome` e as peças, cada uma sendo uma lista de retângulos `[coluna, linha, largura, altura, cor]`
na grade do personagem (aceita fração):

| Peça | Conteúdo | Quando some |
|---|---|---|
| `tronco` | roupa do corpo | nunca |
| `manga`, `calca`, `sapato` | só a cor | nunca (opcionais) |
| `chapeu` | acima e em volta da cabeça | guarda-chuva, paraquedas ou chapéu automático no lugar |
| `rosto` | máscara, visor, barba: pintado **atrás** dos olhos | tela no rosto e boca aberta |
| `olhos` | olhos próprios (aranha, esponja) | quando a expressão não é a normal |
| `cor_olhos` | cor dos olhos sobre máscara escura | |

## Comportamento

- **Sem roupa:** pixels idênticos aos de hoje.
- **Expressões:** olhos felizes, fechados, de dor e arregalados continuam aparecendo por cima da máscara.
- **Movimento:** a roupa acompanha pulo, inclinação, achatamento, tremedeira, caminhada e postura sentada.
- **Objetos de cena** (notebook, prancheta, lupa, cachimbo, fones, carimbo): continuam na frente da roupa.
- **Chapéus automáticos** (detetive, festa, gorro, palha, touca):
  - Roupa sem chapéu: aparecem como hoje.
  - Roupa com chapéu e opção desligada: não aparecem.
  - Roupa com chapéu e opção ligada: o automático substitui o da roupa enquanto durar.
- **Óculos escuros de sexta:** não aparecem se a roupa tiver peça no rosto ou nos olhos.
- **Mini claudinhos e clones:** usam a mesma roupa (decisão minha).
- **Ícone da bandeja e imagens do README:** continuam sem roupa (decisão minha).
- **Arquivo inválido ou ausente:** a roupa fica fora do menu e o app segue. Roupa escolhida que sumiu vira
  "sem roupa". Leitura aceita só números na área pintável (colunas -2 a 16, linhas -6 a 10, onde cabem aba,
  capa e chapéu alto), cores `#RRGGBB`, até 200 retângulos e 64 KB.
- **"Tem chapéu"** vale para o automático e o da roupa: fones sem arco, nuvem e símbolos ("!", "zZ") mais altos.
- **Legibilidade:** cada roupa precisa ser reconhecível no tamanho real (6 px) e no dos minis (3 px).

## Desempenho

- Arquivos lidos uma vez, ao abrir. Nada de disco durante o desenho.
- Medir o tempo de `desenhar` com e sem roupa. Limite: até 0,3 ms a mais por quadro na roupa mais cheia.
- `hook.py` não muda.

## Partes

- `src/roupas.py`: lê e valida os arquivos (sem Qt, testável).
- `src/desenho.py`: pinta as peças nas camadas certas; a roupa viaja junto com a pose.
- `src/app.py`: submenu, config e minis.
- `scripts/`: folha de prévia de todas as roupas e escolha de roupa no sandbox.
- Testes: leitura e arquivo inválido, pixels sem roupa iguais aos de hoje, regras de chapéu e de peças.

## Personagens e publicação

- Todas vão ao git, por decisão do autor, ciente de que os personagens pertencem a terceiros e de que a
  governança do projeto restringe arte de terceiros sem permissão. É uma exceção registrada aqui.
- `assets/roupas/personagens/LEIAME.md` e o README avisam: arte de fã, não oficial, sem vínculo com os donos, fora
  da licença MIT, retirada a pedido.
- Pasta separada para remover sem tocar no resto. Remover não apaga o histórico do git.

## Entrega

CHANGELOG, ANIMACOES, ARQUITETURA e README atualizados. Commit e push só quando pedidos.

## Fica a cargo de quem implementa

Nomes internos, ordem das tarefas e ajustes de 1 quadradinho nas roupas para encaixar nas cenas.
