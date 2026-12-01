# Mapa de animações

![todas as cenas](../assets/previa.png)

A folha acima é gerada por `.\.venv\Scripts\python scripts\previa.py`. Rode de novo depois de mexer em
qualquer cena e confira antes de abrir o app.

## Como uma cena é escolhida

`cenas.cena(ctx)` testa nesta ordem e para na primeira que servir:

1. **Interação** (chave `interacao`): arrastado, voando (arremesso), carinho, quicando, susto, dançando
2. **Caindo** (chave `movimento`): a janela de baixo sumiu no modo "em cima da janela ativa"
3. **Paraquedas** (chave `movimento`): descida de mais de 120 px
4. **Pulo:** impulso (chave `movimento`, 0,12 s) → saltando (sempre)
5. **Pousando** (chave `movimento`, 0,6 s)
6. **Freando** (chave `movimento`): últimos 30 px de uma corrida
7. **Andando** (chave `andar` para o passeio; mudar de lugar sempre anda)
8. **Precisa de você:** pulando → relógio → desconjuntar (ciclo de 6,4 s)
9. **Reação** (chave `reacoes`, 5 s depois do evento): comemorando, triste, dodói, carimbo, foguete
10. **Pronto:** acenando
11. **Extras** (chave `extras`): vassoura (15 s depois do `/compact`), oi (4 s depois de abrir sessão);
    bom dia (chave `ambiente`, 5 s); pausa e água (chave `produtividade`, 12 s)
12. **Trabalhando:** malabares (3+ sessões, metade do tempo) → clones (subagente nos últimos 20 s) →
    cena da ferramenta (8 s depois do evento) → modo plano (prancheta e pensando) → ciclo digitando /
    monitor / pensando (15 s)
13. **Ocioso:** cochilo (180 s, ou 60 s à noite) → a cada 9 s, às vezes um gesto de 3 s (detetive fica 7 s;
    guarda-chuva e leque, 6 s, só com chuva ou calor) → sentado (depois de 40 s parado) ou respirando

Fora da escolha de cena, os olhos seguem o mouse (a menos de 300 px) nas cenas paradas.

Por cima de qualquer cena, `cenas.enfeites` acrescenta suor (trabalhando há mais de 10 min, ou no
leque), olheiras (mais de 30 min), chapéu, óculos escuros (sexta das 14h às 22h, chave `datas`) e fones
de ouvido (não perturbe). Chapéu, do mais forte ao mais fraco: caçador (detetive), festa (aniversário),
gorro (dezembro), palha (junho), touca (22h às 5h). Guarda-chuva e paraquedas vão sem chapéu.

**Sentado** (chave `movimento`) é um desses enfeites, uma postura: depois de 40 s ocioso, fora da barra de
tarefas e sem espiar, o corpo desce um quadradinho, só os pés aparecem balançando e os gestos ociosos (e o
cochilo) acontecem sentado.

## Cenas

| Cena | Quando aparece | Chave | Pose e acessório em `desenho.py` |
|---|---|---|---|
| respirando | ocioso, padrão | | `dy` alterna a cada 1,5 s |
| olhar | gesto ocioso | | `olhar` ±1 |
| relogio | gesto ocioso; 2ª parte do "precisa de você" (bate o pé) | | `esq_relogio` + `relogio` |
| espreguicar | gesto ocioso | `ambiente` | dois braços para cima, olhos fechados |
| bocejar | gesto ocioso | `ambiente` | olhos fechados + `boca` |
| cafe | gesto ocioso das 6h às 10h | `ambiente` | `caneca` com fumacinha |
| dormindo | ocioso há 180 s (60 s à noite) | | olhos fechados + "zZ" |
| digitando | ciclo trabalhando | | `notebook` + mãos |
| monitor | ciclo trabalhando | | `_monitor`: código rolando |
| pensando | ciclo trabalhando | | olhar para cima + "?" |
| terminal | Bash, PowerShell | `ferramentas` | `_terminal`: `>_` |
| detetive | Read, Grep, Glob; gesto ocioso de 7 s (bisbilhota a tela) | `ferramentas` / `extras` | chapéu `cacador`, `cachimbo` com fumaça, `lupa` lendo em linhas (`desenho.leitura`) |
| lapis | Edit, Write, NotebookEdit | `ferramentas` | `lapis` rabiscando folha |
| globo | WebSearch, WebFetch | `ferramentas` | `globo` girando à esquerda |
| antena | qualquer `mcp__*` | `ferramentas` | `antena` com ondinhas |
| clones | Agent/Task ou subagente recente | `ferramentas` | `_clones` (dois claudinhos inteiros digitando) + `notebook` |
| malabarismo | 3+ sessões trabalhando | `extras` | `malabares` |
| varrendo | `PreCompact` | `extras` | `vassoura` + poeira |
| pulando | precisa de você (1ª parte) | | pulo + "!" |
| desconjuntar | precisa de você (3ª parte) | | `glitch`: pixels tremem |
| acenando | pronto; "oi" ao abrir sessão | | `dir_cima` alternando |
| carinho | mouse parado em cima por 0,3 s | `interacao` | olhos `^^` + "♥" |
| arrastado | arrastando | `interacao` | olhos arregalados, pernas balançando |
| quicando | 0,6 s depois de soltar | `interacao` | `achatado` e pulinho |
| susto | clique sem aviso pendente | `interacao` | olhos arregalados + "!" |
| dancando | duplo clique (3 s) | `interacao` | `inclinar` ±1, braços alternando |
| musica | ocioso com o Spotify tocando, 12 s a cada 30 s (não dorme) | `pc` | dança calma, olhos `feliz` e `fechado`; enfeite `headset` ou `caixa` (config `musica_com`) com notas em qualquer cena, menos no não perturbe |
| andando | passeio pela barra e mudança de lugar | `andar` | inclina, olha para onde vai, pés alternando; corre se for longe, levantando poeira |
| freando | fim de uma corrida (últimos 30 px) | `movimento` | corpo para trás, pé da frente travando, olhos arregalados no começo, poeira |
| impulso | 0,12 s antes de um pulo | `movimento` | `achatado`, olhos fechados |
| saltando | muda de altura (rodapé, barra, janela) | sempre | pulo em arco de braços para cima |
| pousando | 0,6 s depois de um pulo, paraquedas, arremesso ou tombo | `movimento` | `achatado`, pulinho e poeira (com a chave desligada, o quique antigo) |
| paraquedas | descida de mais de 120 px; 0,3 s abrindo na beirada, depois 1 a 3 s | `movimento` | `guarda_chuva` sem pingos, com `cordas`, braços para cima, balançando |
| caindo | a janela embaixo sumiu (duas leituras) no modo topo; 0,3 s de susto no ar | `movimento` | olhos arregalados, braços e pernas se debatendo |
| sentado | recheio do ocioso depois de 40 s | `movimento` | corpo baixo, pés balançando, olha para os lados |
| voando | arremessado (soltou arrastando rápido) | `interacao` | olhos arregalados, braços para cima |
| comemorando | teste passou (pytest, unittest, npm test...) | `reacoes` | pulinhos, olhos `^^`, "✓" |
| triste | teste falhou | `reacoes` | olhos `x` + `nuvem` chovendo |
| dodoi | ferramenta falhou (`PostToolUseFailure`) | `reacoes` | olhos `dor` (> <) + `curativo`, treme |
| carimbo | `git commit` | `reacoes` | `carimbo` batendo no papel |
| foguete | `git push` | `reacoes` | `foguete` subindo com fumaça |
| planejando | modo plano; EnterPlanMode/ExitPlanMode | `ferramentas` | `prancheta` com `mapa` |
| checklist | TodoWrite, TaskCreate, TaskUpdate | `ferramentas` | `prancheta` com `lista` (feitas/total) |
| agua | lembrete de pausa | `produtividade` | `copo` d'água, alterna com espreguiçar |
| guarda_chuva | gesto ocioso com chuva | `clima` | `guarda_chuva` + pingos |
| leque | gesto ocioso com calor | `clima` | `leque` abanando + suor |

Fora do mascote: confete e fogos em `efeitos.py` (chave `comemoracao`); poeira em `efeitos.poeira`
(chave `movimento`: pouso, pouso forte, corrida e freada; nasce nos pés e fica no chão, em coordenadas de
tela); mini claudinhos das outras sessões em `app._desenhar_minis` (chave `mini`; desenho igual ao do
grande, em fila à esquerda, no máximo 3; no espaço vazio e na barra só com **Mini claudinhos > Mostrar em
todos os lugares**); balões em `app._desenhar_baloes`.

As animações com tempo podem ser conferidas quadro a quadro com `.\.venv\Scripts\python scripts\tiras.py`.

## Coordenadas

Grade de 14 x 9 com folga de 6 linhas acima (`desenho.FOLGA`). Corpo nas colunas 2 a 11 e linhas 0 a 6,
pernas nas linhas 7 e 8 (esticam até o corpo; em pulo
alto os pés saem do chão junto: `desenho.linhas_da_perna`), olhos nas colunas 4 e 9. Acessórios podem usar
colunas negativas (à esquerda, onde há espaço na janela) e linhas negativas (acima da cabeça). Pixels
podem ter coordenada fracionária (malabares, poeira). Mini claudinho usa a mesma grade com metade do
tamanho do pixel, com os pés no mesmo chão.

## Receita: cena nova

1. Caso em `cenas.cena`, no ponto certo da prioridade (e `ctx.ligado("chave")` se for desligável).
2. Pose em `desenho.quadro`; acessório como `_nome` em `_props_atras` ou `_props_frente`.
3. Linha em `previa.CENAS` (use `gesto("nome")` se for gesto ocioso sorteado).
4. Linha na tabela acima.
5. Teste em `tests/test_cenas.py`. O teste que pinta todas as combinações pega erro de desenho.
