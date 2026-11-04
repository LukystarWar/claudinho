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
                        ├─ desenho.py   pose -> pixels (corpo, rosto, acessórios)
                        ├─ efeitos.py   confete e fogos
                        └─ avisos.py    som, VS Code, Telegram, ociosidade, tela cheia, registro
```

Os produtores (hook e falar) e o app só conversam por arquivo. Assim o hook não depende do app estar
aberto, e o app pode ser fechado, reaberto ou trocado sem mexer nos hooks.

## Camadas

| Camada | Arquivos | Regra |
|---|---|---|
| Produtores | `hook.py`, `falar.py` | só biblioteca padrão; nada importado do projeto (com `-I` a pasta do script sai do `sys.path`); sempre `exit 0` no hook |
| Lógica pura | `sessoes.py`, `cenas.py` | sem Qt, sem relógio implícito (o `agora` entra como argumento); é onde ficam os testes |
| Desenho | `desenho.py`, `efeitos.py` | só pintam; não guardam estado; tudo depende do instante `t` |
| Integração | `avisos.py` | tudo que fala com o Windows (ctypes, winreg, winsound, subprocess) |
| App | `app.py` | janela, mouse, timers, menu; junta as outras camadas |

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
  "compactando_ts": 0             // PreCompact; zera no SessionStart source=compact
}
```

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
- `tick()` (80 ms): expira interações, liga o carinho, anima o espiar e o andar, repinta.
- `paintEvent`: monta o `Contexto`, pinta mini claudinhos, mascote, efeitos e balões, e guarda as
  áreas clicáveis (`self.baloes`, `self.minis`).
- Ao abrir, alertas que já estavam na pasta contam como vistos (não toca nada de ontem).

## Configuração

`config.json` ao lado do app. `carregar_config` aceita só tipos válidos; o resto fica com o padrão de
`app.PADRAO`. `recursos` tem uma chave bool por pacote (`app.RECURSOS`); o menu grava de volta só essa
chave, preservando o resto do arquivo. Posição do mascote fica no `QSettings` (registro, HKCU).

## Como estender

**Cena nova:** caso em `cenas.cena` (respeitando a prioridade), pose em `desenho.quadro`, acessório como
função `_nome` em `desenho.py` se precisar, linha em `previa.py`, linha no
[mapa de animações](ANIMACOES.md) e teste em `tests/test_cenas.py`.

**Ferramenta com cena própria:** uma linha em `cenas.FERRAMENTAS` (e a cena, se for nova).

**Pacote novo que o usuário pode desligar:** chave em `app.RECURSOS` (o menu e o `config.json` vêm
de graça) e `ctx.ligado("chave")` onde a cena é escolhida.

**Evento novo do hook:** tratar em `hook.processar`, acrescentar em `instalar_hooks.EVENTOS`, rodar
`C:\Python313\python.exe instalar_hooks.py` (idempotente, faz backup) e medir o tempo do hook.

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
| Qt offscreen não carrega fontes | `previa.py` roda com a plataforma normal do Windows |
| Gestos ociosos são sorteados por janela de 9 s | `previa.gesto()` procura a janela que sorteia a cena |
