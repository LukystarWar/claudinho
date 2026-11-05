# claudinho

Mascote de área de trabalho (PySide6-Essentials, Windows) que mostra o estado das sessões do Claude Code.
Visão geral e instalação: [README.md](README.md). Fluxo, formatos, como estender e armadilhas:
[docs/ARQUITETURA.md](docs/ARQUITETURA.md). Cenas: [docs/ANIMACOES.md](docs/ANIMACOES.md).
Registrar mudanças no [CHANGELOG.md](CHANGELOG.md).

## Regras

- `hook.py` roda a cada ferramenta do Claude Code: **só biblioteca padrão**, nada de import pesado,
  nunca imprime e sempre sai com 0. Medir o tempo depois de qualquer mudança (hoje ~80 ms).
- Lógica fica em módulos puros com teste: `sessoes.py` (estado, título, Telegram, contexto, histórico),
  `cenas.py` (qual cena) e `rotina.py` (pausa, bom dia, arremesso, clima, datas). `desenho.py` só pinta a pose; cena nova = caso em `cenas.cena` + pose em
  `desenho.quadro` + linha no `previa.py` para conferir.
- Todo pacote novo ganha uma chave em `app.RECURSOS` (liga e desliga pelo menu).
- A janela nunca rouba o foco (`WindowDoesNotAcceptFocus`, `WA_ShowWithoutActivating`).
- `instalar_hooks.py` só acrescenta ou remove as entradas que apontam para este `hook.py`; os hooks do
  Claude Notifier (`~/.claude/hooks/claude-notifier-*.ps1`) ficam intactos.
- Testes: `.\.venv\Scripts\python -m pytest -q`.
