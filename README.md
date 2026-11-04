# claudinho

Mascote em pixel art que fica no canto da tela e mostra o que cada sessão do Claude Code está fazendo,
para trabalhar com o VS Code minimizado.

| Estado | O mascote | Aviso |
|---|---|---|
| trabalhando | balança e digita "..." | nenhum |
| pronto | acena e dá um pulinho | balão verde + som |
| precisa de você (permissão ou pergunta) | pula com um "!" | balão vermelho + som |
| ocioso | respira e pisca | nenhum |

- **Clique no balão** (ou no mascote): traz para a frente a janela do VS Code já aberta (a que tem o
  nome do projeto no título; senão, a usada por último) e marca como visto. Só abre uma janela nova se
  não houver nenhum VS Code aberto.
- **Botão direito no balão:** dispensa só ele. **Botão direito no mascote:** menu (dispensar tudo,
  silenciar, esconder, sair). Arraste o mascote para mudar de lugar.
- **Passe o mouse no mascote:** lista todas as sessões.
- **Telegram:** se você estiver longe do teclado há `ausente_minutos`, o que acontecer nesse tempo vai
  para o seu bot, via `c:\xampp\htdocs\telegram-api\telegram.py`.

## Como funciona

```
Claude Code ──hook──> hook.py ──grava──> %LOCALAPPDATA%\claudinho\sessoes\<sessão>.json
                                                    │
                                    app.py lê a pasta (vigia + 1 s) e anima o mascote
```

`hook.py` só usa a biblioteca padrão (~90 ms por chamada) e sempre sai com 0: nunca trava o Claude Code.

| Evento do Claude Code | Estado |
|---|---|
| `UserPromptSubmit`, `PostToolUse` | trabalhando |
| `PermissionRequest`, `Notification`, `PreToolUse` (só `AskUserQuestion`) | atenção |
| `Stop` | pronto |
| `SessionEnd` | some |

Subagentes não mudam o estado da sessão principal. Sessão sem evento há 30 min vira "parado"; há 6 h, some.

## Instalar

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\pip install -r requirements-dev.txt
C:\Python313\python.exe instalar_hooks.py          # --remover desfaz; faz backup do settings.json
.\.venv\Scripts\pythonw.exe app.py                  # abre sem terminal
```

Os hooks entram ao lado dos que já existem em `~/.claude/settings.json`, sem alterar nenhum.

## Ajustes

`config.json`: sons, Telegram ligado ou não, minutos de ausência e tamanho do mascote.

## Testes

```powershell
.\.venv\Scripts\python -m pytest -q
```

Uso pessoal: o visual lembra o Clawd, mascote do Claude Code (marca da Anthropic). Não distribuir o personagem.
