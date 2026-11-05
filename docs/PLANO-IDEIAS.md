# Plano: 18 ideias aprovadas (04/11/2026)

Lista proposta em 04/11/2026 e aprovada pelo usuário. Descartada: **nível e acessórios por XP** (achou
"mercenário"). Fica para depois: **vigia dos sistemas** (deploy do `_infra`, sync do meta-pipeline,
serviços da intranet chamando o `falar.py`), que só faz sentido num claudinho rodando na máquina host
de produção, não na de desenvolvimento.

Status: ✅ feito · ⏳ em andamento · ⬜ a fazer.

## Reação ao que o Claude faz (hook)

O hook passa a guardar uma `reacao` (com `reacao_ts`) classificada por `hook.reacao`, função pura e
testada. `PostToolUseFailure` entra em `instalar_hooks.EVENTOS`.

| # | Ideia | Como | Status |
|---|---|---|---|
| 1 | Teste verde ou vermelho | comando com pytest, unittest, npm test, vitest, jest, phpunit, go/cargo test: `PostToolUse` com "passed"/"OK" vira `teste_ok` (comemora, olhos ^^); `PostToolUseFailure` vira `teste_falhou` (olhos x_x e nuvenzinha) | ✅ |
| 2 | Git commit e push | `git commit` vira `commit` (carimbo batendo no papel); `git push` vira `push` (foguetinho subindo) | ✅ |
| 3 | Ferramenta falhou | `PostToolUseFailure` que não é teste vira `erro` (cara de dor e curativo); interrupção pelo usuário não conta | ✅ |
| 4 | Modo plano | o hook guarda `permission_mode`; em `plan`, ou nas ferramentas EnterPlanMode/ExitPlanMode, a cena é `planejando` (prancheta com mapa) | ✅ |
| 5 | Lista de tarefas | TodoWrite, TaskCreate e TaskUpdate viram a cena `checklist` (prancheta riscando itens; com TodoWrite mostra feitas/total) | ✅ |
| 6 | Medidor de contexto | o app lê o fim do transcript (uso de tokens da última resposta) e pinta uma barrinha na base do balão da sessão; verde, âmbar acima de 70%, vermelha acima de 85% | ✅ |

## Produtividade (app)

| # | Ideia | Como | Status |
|---|---|---|---|
| 7 | Placar do dia | o hook acrescenta cada `Stop` em `historico.jsonl`; no horário `fim_expediente` (config, padrão 18h) aparece "hoje: N tarefas, X h de Claude"; também no menu | ✅ |
| 8 | Histórico no clique | menu "Últimas tarefas" com as 10 últimas (hora, projeto, título, duração); clicar abre o VS Code | ✅ |
| 9 | Não perturbe | menu: 30 min, 1 h ou até desligar; só os balões vermelhos aparecem e tocam; o mascote usa fones de ouvido | ✅ |
| 10 | Atalho global | `RegisterHotKey` (padrão Ctrl+Alt+C, config `atalho`): vai para a sessão que precisa de você, senão a mais recente | ✅ |
| 11 | Prévia da permissão | o hook guarda `detalhe` (comando, arquivo ou URL) no `PermissionRequest`; o mouse no balão mostra o detalhe (e o resumo no pronto) | ✅ |
| 12 | Pausa e água | 50 min de uso contínuo do teclado e mouse (pausa de 5 min zera): o mascote se alonga e sugere pausa e água | ✅ |

## Vida e personalidade

| # | Ideia | Como | Status |
|---|---|---|---|
| 13 | Olhos seguem o mouse | cursor a menos de 300 px: os olhos olham para ele nas cenas paradas | ✅ |
| 14 | Arremessar | soltar o mascote arrastando rápido: voa com gravidade, bate nas bordas da tela e quica até a barra | ✅ |
| 15 | Bom dia | volta depois de 30 min longe do teclado (ou de desbloquear o PC): espreguiça, acena e diz "bom dia" / "boa tarde" / "boa noite" | ✅ |
| 17 | Clima de Rio Branco | Open-Meteo (sem chave) a cada 30 min, numa thread: guarda-chuva quando chove, leque no calor (gestos ociosos) | ✅ |
| 18 | Datas especiais | chapéu de festa no aniversário (config `aniversario`, "dd/mm"), chapéu de palha em junho, óculos escuros na sexta depois das 14h | ✅ |
| 20 | Som próprio | `scripts/gerar_sons.py` cria três .wav 8-bit em `assets/sons/`; config vazia usa esses | ✅ |

Cada pacote novo tem chave em `app.RECURSOS`: `reacoes`, `contexto`, `produtividade`, `clima`,
`datas`.
