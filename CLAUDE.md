# claudinho

Regras comuns dos projetos Castro Labs (mudanças, changelog, credenciais, IA): @GOVERNANCA.md

Mascote de área de trabalho (PySide6-Essentials, Windows) que mostra o estado das sessões do Claude Code.
Visão geral e instalação: [README.md](README.md). Fluxo, pastas, formatos, como estender e armadilhas:
[docs/ARQUITETURA.md](docs/ARQUITETURA.md). Cenas: [docs/ANIMACOES.md](docs/ANIMACOES.md). Plano de
publicação: [docs/PUBLICACAO.md](docs/PUBLICACAO.md). Registrar mudanças no [CHANGELOG.md](CHANGELOG.md).

Código em `src/`, utilitários (instalador, prévia, sons) em `scripts/`, imagens e sons em `assets/`.

## Regras

- `src/hook.py` roda a cada ferramenta do Claude Code: **só biblioteca padrão**, nada de import pesado,
  nunca imprime e sempre sai com 0. Medir o tempo depois de qualquer mudança (hoje ~85 ms).
- `hook.py` na raiz é só um repasse para `src/hook.py`, para as sessões abertas antes de 05/11/2026.
  Não pôr lógica nele; apagar quando todas as sessões tiverem sido reabertas.
- Lógica fica em módulos puros com teste: `sessoes.py` (estado, título, Telegram, contexto, histórico),
  `cenas.py` (qual cena) e `rotina.py` (pausa, bom dia, arremesso, clima, datas). `desenho.py` só pinta a
  pose; cena nova = caso em `cenas.cena` + pose em `desenho.quadro` + linha no `scripts/previa.py` para
  conferir.
- Todo pacote novo ganha uma chave em `app.RECURSOS` (liga e desliga pelo menu).
- A janela nunca rouba o foco (`WindowDoesNotAcceptFocus`, `WA_ShowWithoutActivating`).
- Nada em `app.py`/`movimento.py` fala direto com Windows, tela, relógio ou arquivos do usuário: tudo por
  `self.mundo` (o sandbox depende disso; `tests/test_mundo.py` cobra). Sandbox:
  `.\.venv\Scripts\python scripts\sandbox.py`.
- `scripts/instalar_hooks.py` só acrescenta ou remove as entradas que apontam para o `hook.py` do
  claudinho; os hooks do Claude Notifier (`~/.claude/hooks/claude-notifier-*.ps1`) ficam intactos.
- Caminho usado de fora (`src/hook.py` no settings.json, `src/app.py` no início com o Windows,
  `src/falar.py` em scripts) não muda sem a seção Implantação no CHANGELOG.
- `config.json` é local de cada máquina e fica fora do git; o versionado é `config.example.json`, sem
  caminhos nem dados pessoais. Chave nova de config: entra em `app.PADRAO` e no exemplo.
- Instalação em outra máquina: `scripts/instalar.ps1` (venv, dependências, config, hooks). Mantê-lo
  funcionando com `git clone` limpo.
- Testes: `.\.venv\Scripts\python -m pytest -q`.
- Mudou o que o projeto faz, a instalação ou a situação: levar para a ficha no catálogo do Manual Castro
  Labs (caminho no `CLAUDE.local.md`).
