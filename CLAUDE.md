# claudinho

Mascote de área de trabalho (PySide6-Essentials, Windows) que mostra o estado das sessões do Claude Code.
Visão geral, eventos e instalação: [README.md](README.md).

## Regras

- `hook.py` roda a cada ferramenta do Claude Code: **só biblioteca padrão**, nada de import pesado,
  nunca imprime e sempre sai com 0. Medir o tempo depois de qualquer mudança (hoje ~90 ms).
- Lógica de estado fica em `sessoes.py` (puro, sem Qt) e tem teste em `tests/`.
- A janela nunca rouba o foco (`WindowDoesNotAcceptFocus`, `WA_ShowWithoutActivating`).
- `instalar_hooks.py` só acrescenta ou remove as entradas que apontam para este `hook.py`; os hooks do
  Claude Notifier (`~/.claude/hooks/claude-notifier-*.ps1`) ficam intactos.
- Testes: `.\.venv\Scripts\python -m pytest -q`.
