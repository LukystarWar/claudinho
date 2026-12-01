# Arquitetura

## Fluxo

```
Claude Code ──hook (stdin JSON)──> hook.py ──┐
                                             ├─> %LOCALAPPDATA%\claudinho\sessoes\<session_id>.json
script qualquer ──> falar.py ────────────────┴─> %LOCALAPPDATA%\claudinho\recados\<id>.json
                                                              │
                     app.py ── QFileSystemWatcher + timer de 1 s ──> atualizar()
                        │
                        ├─ sessoes.py   lê arquivos, título, frases, Telegram agrupado   (puro)
                        ├─ cenas.py     Contexto -> nome da cena + enfeites              (puro)
                        ├─ rotina.py    pausa, bom dia, arremesso, clima, datas, olhar  (puro)
                        ├─ movimento.py como ele se mexe: chão, passeio, voo, tombo (mixin do Mascote)
                        ├─ roupas.py    lê e valida assets/roupas/*/*.json                    (puro)
                        ├─ desenho.py   pose -> pixels (corpo, rosto, acessórios, mini claudinhos)
                        ├─ efeitos.py   confete, fogos e poeira
                        └─ mundo.py     tela, janelas, cursor, relógio, timers, arquivos e efeitos (self.mundo)
                             └─ avisos.py  som, VS Code, Telegram, ociosidade, tela cheia, Spotify, registro
```

Os produtores (hook e falar) e o app só conversam por arquivo. Assim o hook não depende do app estar
aberto, e o app pode ser fechado, reaberto ou trocado sem mexer nos hooks.

## Pastas

| Pasta | O que tem |
|---|---|
| `src/` | todos os módulos do app, do hook e do `falar.py` (rodam com `src/` no `sys.path`) |
| `scripts/` | `instalar_hooks.py`, `previa.py`, `tiras.py`, `gerar_sons.py` e o sandbox (`sandbox*.py`): rodam à mão, não fazem parte do app |
| `assets/` | `previa.png` e `sons/` |
| `tests/` | pytest; o `pyproject.toml` põe `src/` e `scripts/` no caminho |
| raiz | `config.json` (lido e gravado pelo app) e `hook.py`, repasse temporário para `src/hook.py` |

## Camadas

| Camada | Arquivos | Regra |
|---|---|---|
| Produtores | `hook.py`, `falar.py` | só biblioteca padrão; nada importado do projeto (com `-I` a pasta do script sai do `sys.path`); sempre `exit 0` no hook |
| Lógica pura | `sessoes.py`, `cenas.py`, `rotina.py` | sem Qt, sem relógio implícito (o `agora` entra como argumento); é onde ficam os testes |
| Desenho | `desenho.py`, `efeitos.py` | só pintam; não guardam estado; tudo depende do instante `t` |
| Integração | `avisos.py` | tudo que fala com o Windows (ctypes, winreg, winsound, subprocess) |
| Mundo | `mundo.py` | única porta do app para tela, janelas, cursor, relógio, timers, threads, arquivos do usuário e efeitos; cada método só repassa. O sandbox troca por `MundoFalso` |
| App | `app.py`, `movimento.py` | janela, mouse, timers, menu; junta as outras camadas. `movimento.py` é um mixin sem `__init__`: o estado dele nasce no `Mascote.__init__` |

## Arquivo de sessão (`sessoes/<session_id>.json`)

```jsonc
{
  "estado": "trabalhando",        // trabalhando | atencao | pronto | aberta
  "cwd": "C:\\xampp\\htdocs\\contabil",   // pasta do começo da sessão (herdada)
  "projeto": "contabil",
  "evento": "PostToolUse",        // último evento que mudou o estado
  "ferramenta": "Bash",           // tool_name do evento ("" no Stop)
  "ts": 1793761928.06,            // quando o evento chegou
  "inicio": 1793761400.00,        // último UserPromptSubmit/SessionStart (herdado)
  "transcript": "C:\\Users\\...\\<id>.jsonl",  // herdado; o app lê o título dele
  "resumo": "Pronto! Fiz o relatório.",       // só depois do Stop, 200 caracteres
  "subagente_ts": 0,              // último evento vindo de um subagente
  "compactando_ts": 0,            // PreCompact; zera no SessionStart source=compact
  "reacao": "teste_ok",           // hook.reacao: teste_ok, teste_falhou, commit, push, erro (herdado)
  "reacao_ts": 1793761927.0,      // quando a reação aconteceu (o app mostra por 5 s)
  "modo": "plan",                 // permission_mode do último evento (herdado)
  "detalhe": "git push origin main",  // só no PermissionRequest: comando, arquivo ou URL pedido
  "tarefas": [2, 5]               // feitas/total do último TodoWrite (herdado)
}
```

## Histórico (`historico.jsonl`)

O hook acrescenta uma linha a cada `Stop`: `{"ts", "id", "projeto", "cwd", "inicio", "transcript"}`.
Alimenta o placar do dia e o menu Últimas tarefas. O app guarda só as 1000 mais recentes ao abrir.

## Medidor de contexto

O app lê os últimos 512 KB do transcript a cada 20 s por sessão e soma `input_tokens`,
`cache_read_input_tokens` e `cache_creation_input_tokens` da última resposta do assistente. O transcript
não diz o tamanho da janela: `contexto_limite` no config manda; 0 chuta 1 milhão (200 mil para Haiku).

O app ainda deriva `parado` (trabalhando sem evento há 30 min) e descarta sessões sem evento há 6 h.
A chave de um alerta é `(id, ts)`: um evento novo da mesma sessão volta a avisar.

## Arquivo de recado (`recados/<id>.json`)

```jsonc
{"texto": "backup concluído", "humor": "pronto", "ts": 1793760000.0, "expira": 1793760060.0}
```

O app apaga o recado ao expirar, ao ser clicado ou em "Dispensar avisos". Arquivo quebrado vai para o lixo.

## Ciclo do app

- `atualizar()` (vigia + 1 s): relê sessões e recados, toca som para alerta novo, dispara confete,
  "oi", humor geral, Telegram agrupado e tela cheia.
- `tick()` (80 ms): expira interações, liga o carinho, olhar seguindo o mouse, espiar e andar, descarta a
  poeira que acabou e repinta.
- Movimento (`movimento.py`): `_correr` usa `rotina.passo_corrida` (quem começa a correr derrapa no fim);
  `self.pulo` é `(início, y de partida, y de chegada, "salto" ou "paraquedas")`, com o início no futuro
  enquanto agacha ou abre o guarda-chuva. A poeira é `(início, x, y, tipo, direção)` em coordenadas de tela.
  Sentar é só deslocamento de desenho (`dy` da pose), nunca `self.move`.
- Tombo: no modo topo, `_ler_chao` espera `rotina.QUEDA_CONFIRMA` leituras sem janela (janela maximizada na
  frente também conta) e, se o chão novo ficou mais baixo, `_cair` reaproveita o voo do arremesso, sem
  gravar posição nem mudar a casa.
- `_rotina()` (dentro do `atualizar`): pausa e bom dia (`rotina.Uso` sobre o tempo sem teclado e mouse),
  placar no `fim_expediente`, aniversário, fim do não perturbe. Clima: thread a cada 30 min.
- Onde ficar: `_ler_chao` (4x por segundo) pergunta a `self.mundo.janela_no_ponto` qual janela está embaixo
  do mascote e `rotina.altura_rodape`/`rotina.chao` dão o y dos pés; `_acompanhar_chao` sobe suave. O
  Windows responde em px físicos e o Qt usa lógicos. Fora do modo `livre`, o y salvo não manda.
- Espaço vazio: `_fotografar` (a cada 1,5 s, na thread da interface) pega a faixa de baixo e a da barra;
  `_analisar` (outra thread) usa `rotina.tabela_de_detalhe` e `procurar_vazio`; `rotina.Vigia` só muda
  depois de duas leituras. Os pixels do mascote, dos balões e as caixas inteiras dos minis
  (`self.caixas_minis`) são ignorados, então o que está exatamente atrás deles não é visto, só o entorno.
  Acessórios dos minis que saem da caixa deles (copo, carimbo, globo) ficam de fora. Enquanto há poeira,
  voo ou paraquedas (`_efeito_vivo`), as fotos pausam. Os clones da cena de subagente não entram na pegada.
- Arremesso e tombo: `timer_voo` (16 ms) só roda enquanto voa (`rotina.passo_voo`).
- Atalho global: `RegisterHotKey` na janela; o `WM_HOTKEY` chega no `nativeEvent`.
- `paintEvent`: monta o `Contexto`, pinta mini claudinhos, mascote, efeitos e balões, e guarda as
  áreas clicáveis (`self.baloes`, `self.minis`).
- Ao abrir, alertas que já estavam na pasta contam como vistos (não toca nada de ontem).

## Configuração

`config.json` ao lado do app. `carregar_config` aceita só tipos válidos; o resto fica com o padrão de
`app.PADRAO`. `recursos` tem uma chave bool por pacote (`app.RECURSOS`); o menu grava de volta só essa
chave, preservando o resto do arquivo. Posição do mascote fica no `QSettings` (registro, HKCU).

## Sandbox

`scripts/sandbox.py` abre uma janela com uma tela de mentira à esquerda e um painel à direita, rodando o
**mesmo** `app.Mascote`, agora como widget filho da tela de mentira.

```
scripts/sandbox.py  (montar, main, --foto)
 ├─ sandbox_mundo.MundoFalso: relógio virtual, timers falsos, AreaDeTrabalho (blocos, barra, frente), TelaFalsa
 ├─ janela do sandbox
 │   ├─ recipiente (dentro de um QScrollArea)
 │   │   ├─ sandbox_tela.TelaWidget  (fundo, blocos, barra; mexe nos blocos com o mouse)
 │   │   │    └─ app.Mascote (filho; fala só com self.mundo)
 │   │   └─ sandbox_tela.Camadas     (hitboxes: irmã por cima, transparente ao mouse, fora da foto)
 │   └─ sandbox_painel.Painel        (controles, legenda, números, eventos)
 └─ sandbox_sessoes.SessoesFalsas: grava sessões com hook.processar na pasta temporária
```

- O tempo é virtual: pausar não avança, "avançar um quadro" são 0,08 s. Só as amostras do arrasto usam o
  tempo real (`agora_do_mouse`), para o arremesso sair igual em câmera lenta.
- A foto do modo vazio é o `TelaWidget.grab`; as `Camadas` nunca entram.
- `Repassador`: clique em pixel transparente do mascote vai para a tela de mentira, como no Windows.
- Limites: um monitor, escala 1,0, e combo aberto no painel conta como menu aberto (pausa foto e topo).
- O teste do "vai e vem" (`tests/test_sandbox.py`) reproduz só o movimento **horizontal**, com a cena
  `pensando` e o relógio fixo; a parte vertical do relato não é coberta.

| App real | No sandbox |
|---|---|
| `config.json` | config montada de `app.PADRAO` na memória; `salvar_chave` só anota |
| `QSettings` (registro, posição salva) | arquivo `settings.ini` na pasta temporária |
| `%LOCALAPPDATA%\claudinho` | pasta temporária `claudinho-sandbox-*`, apagada ao sair |
| som, Telegram, VS Code, clima, atalho, manter no topo, início com o Windows | uma linha na lista de eventos |
| bandeja | sem ícone |
| trava de instância única | não é criada |

Com o app real em modo vazio ou topo, a janela do sandbox é conteúdo comum na tela de verdade: ele pode
fugir dela ou subir nela. É o comportamento certo.

## Como estender

**Cena nova:** caso em `cenas.cena` (respeitando a prioridade), pose em `desenho.quadro`, acessório como
função `_nome` em `desenho.py` se precisar, linha em `previa.py`, linha no
[mapa de animações](ANIMACOES.md) e teste em `tests/test_cenas.py`.

**Ferramenta com cena própria:** uma linha em `cenas.FERRAMENTAS` (e a cena, se for nova).

**Pacote novo que o usuário pode desligar:** chave em `app.RECURSOS` (o menu e o `config.json` vêm
de graça) e `ctx.ligado("chave")` onde a cena é escolhida.

**Acesso novo a tela, Windows, relógio ou arquivo do usuário:** método no `Mundo` (repassando) e no
`MundoFalso` (valor controlado pelo sandbox), chamado no app por `self.mundo`. `tests/test_mundo.py` cobra.

**Evento novo do hook:** tratar em `hook.processar`, acrescentar em `instalar_hooks.EVENTOS`, rodar
`C:\Python313\python.exe scripts\instalar_hooks.py` (idempotente, faz backup) e medir o tempo do hook.

## Armadilhas já resolvidas (não reintroduzir)

| Armadilha | Solução |
|---|---|
| `os.replace` falha no Windows se o app está lendo o arquivo | o hook tenta 50 vezes com 10 ms e apaga o `.tmp` se desistir |
| `python -I` (3.11+) tira a pasta do script do `sys.path` | `hook.py` e `falar.py` não importam nada do projeto |
| PowerShell manda stdin com BOM | `decode("utf-8-sig")` |
| `code <pasta>` abre janela nova em workspace com várias pastas | foca a janela existente via Win32 (`avisos.focar_vscode`) |
| `Notification` `idle_prompt` chega 60 s depois do Stop | ignorada (seria um falso "precisa de você") |
| `Notification` `permission_prompt` vem sem `tool_name` | ignorada; o `PermissionRequest` já cobre |
| `SessionStart` com `source=compact` no meio do trabalho | não muda o estado, só encerra a vassoura |
| Claude entra em subpasta com `cd` | `cwd` é herdado do primeiro evento da sessão |
| Qt offscreen não carrega fontes | `previa.py` roda com a plataforma normal do Windows; o `--foto` do sandbox aponta `QT_QPA_FONTDIR` para as fontes do Windows |
| Gestos ociosos são sorteados por janela de 9 s | `previa.gesto()` procura a janela que sorteia a cena |
| Teste com `\| tail` sai com 0 mesmo falhando | `hook.reacao` olha a saída ("1 failed") antes do código de saída |
| Com o menu aberto no modo topo não há "janela da frente" e ele cairia | `_ler_chao` não mexe em nada com menu aberto (botão direito ou bandeja), nem enquanto a barra de tarefas ou uma janela do próprio claudinho está na frente (`avisos.frente_neutra`) |
| Sessão cuja última ferramenta é `Agent` desenharia clones dentro do mini | minis são pintados com `desenhar(..., com_clones=False)` |
| Comando que falha não chega no `PostToolUse` | evento `PostToolUseFailure` (campos `error`, `is_interrupt`); interrupção pelo usuário não conta como erro |
