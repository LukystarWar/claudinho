# claudinho

Mascote em pixel art que fica no canto da tela e mostra o que cada sessão do Claude Code está fazendo,
para trabalhar com o VS Code minimizado.

![todas as cenas](previa.png)

Documentação: [arquitetura](docs/ARQUITETURA.md) · [mapa de animações](docs/ANIMACOES.md) · [histórico](CHANGELOG.md)

## O que ele mostra

| Estado | O mascote | Aviso |
|---|---|---|
| trabalhando | digita, vira monitor, pensa; ou a cena da ferramenta (terminal, lupa, lápis, globo, antena, clones) | balão cinza com título e tempo |
| pronto | acena, confete (fogos se passou de 10 min) | balão verde "pronto em 12 min ✓" + som |
| precisa de você | pula com "!", olha o relógio batendo o pé, desconjunta | balão vermelho + som |
| ocioso | respira, olha em volta, espreguiça, boceja, café de manhã, cochila | nenhum |

Extras: acena "oi" quando uma sessão abre, varre durante o `/compact`, sua em tarefa longa, faz malabares
com 3 sessões ou mais, touca à noite e gorro em dezembro. Cada outra sessão trabalhando ganha um mini
claudinho ao lado.

## Mouse

- **Clique no balão** (ou no mascote): traz para a frente a janela do VS Code já aberta (a que tem o
  nome do projeto no título; senão, a usada por último) e marca como visto.
- **Botão direito no balão:** dispensa só ele. **Botão direito no mascote:** menu.
- Passar o mouse faz carinho; arrastar muda o lugar; duplo clique faz ele dançar; clique sem aviso
  pendente dá um susto nele. Passe o mouse para ver todas as sessões e o resumo da última resposta.

## Recursos (liga e desliga)

No menu (bandeja ou botão direito) em **Recursos**, ou em `config.json` → `recursos`:
animação por ferramenta, interação, comemoração, mini claudinhos, ambiente, extras, título e tempo,
sumir em tela cheia, modo discreto (espia da borda depois de 10 min sem nada), andar pela barra,
recados do `falar.py`. O menu também tem **Iniciar com o Windows** e **Silenciar**.

## Telegram

Se você estiver longe do teclado há `ausente_minutos` (15), o que acontecer nesse tempo vai para o seu
bot via `c:\xampp\htdocs\telegram-api\telegram.py`, agrupado em no máximo uma mensagem a cada
`telegram_intervalo_minutos` (10), com o resumo da resposta.

## Recados de qualquer script

```powershell
python -I c:\xampp\htdocs\claudinho\falar.py "backup concluído" --humor pronto --segundos 60
```

Humor `info` (azul, padrão), `pronto` ou `atencao`. Serve para scripts longos, tarefas agendadas ou
para o Claude avisar algo quando um CLAUDE.md pedir.

## Como funciona

```
Claude Code ──hook──> hook.py ──grava──> %LOCALAPPDATA%\claudinho\sessoes\<sessão>.json
falar.py ─────────────────────grava──> %LOCALAPPDATA%\claudinho\recados\<recado>.json
                                                  │
                         app.py lê as pastas (vigia + 1 s) e anima o mascote
```

| Evento do Claude Code | Efeito |
|---|---|
| `UserPromptSubmit`, `PostToolUse` | trabalhando (e a ferramenta da cena) |
| `PermissionRequest`, `Notification`, `PreToolUse` (só `AskUserQuestion`) | precisa de você |
| `Stop` | pronto (com o resumo da resposta) |
| `SessionStart` / `SessionEnd` | sessão aberta / some |
| `PreCompact`, eventos de subagente | vassoura / clones, sem mudar o estado |

`hook.py` só usa a biblioteca padrão (~80 ms por chamada) e sempre sai com 0. O título da conversa vem do
começo do transcript (custom-title > ai-title > primeira mensagem).

| Arquivo | Papel |
|---|---|
| `hook.py` | grava o estado de cada sessão |
| `sessoes.py` | lê sessões e recados, título, frases, Telegram agrupado (puro) |
| `cenas.py` | escolhe a cena pelo contexto (puro) |
| `desenho.py`, `efeitos.py` | pintam o mascote, acessórios, confete e fogos |
| `app.py` | janela, mouse, andar, discreto, tela cheia, menu e bandeja |
| `avisos.py` | som, VS Code, Telegram, ociosidade, tela cheia, início com o Windows |

## Instalar

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\pip install -r requirements-dev.txt
C:\Python313\python.exe instalar_hooks.py          # --remover desfaz; faz backup do settings.json
.\.venv\Scripts\pythonw.exe app.py                  # abre sem terminal
```

## Testes

```powershell
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python previa.py                    # folha com todas as cenas
```

Uso pessoal: o visual lembra o Clawd, mascote do Claude Code (marca da Anthropic). Não distribuir o personagem.
