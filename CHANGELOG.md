# Histórico de versões

## 0.3.0 (2026-11-03): animações, título e tempo, recados

### Animações
- `cenas.py` escolhe a cena pelo contexto, com prioridade fixa (ver [docs/ANIMACOES.md](docs/ANIMACOES.md)).
- Por ferramenta: terminal (Bash/PowerShell), lupa (Read/Grep/Glob), lápis (Edit/Write), globo (web),
  antena (MCP), clones (subagentes).
- Interação: carinho, arrastar, quicar ao soltar, susto no clique, dança no duplo clique.
- Ambiente: café de manhã, espreguiçar, bocejar, touca e cochilo mais cedo à noite.
- Extras: "oi" ao abrir sessão, vassoura no `/compact`, suor e olheiras em tarefa longa, malabares com
  3 sessões ou mais, gorro em dezembro.
- Confete ao terminar e fogos em tarefa de mais de 10 min (`efeitos.py`).
- Mini claudinhos para as outras sessões trabalhando.
- Andar pela barra quando ocioso; modo discreto (espia da borda depois de 10 min sem nada).

### Recursos
- Balões com o título da conversa e o tempo ("pronto em 12 min ✓"); tooltip com o resumo da resposta.
- `falar.py`: qualquer script mostra um recado (`info`, `pronto` ou `atencao`).
- Some em tela cheia (vídeo, jogo, apresentação); som e Telegram continuam.
- Iniciar com o Windows (HKCU, pelo menu).
- Menu **Recursos**: cada pacote liga e desliga na hora, gravando no `config.json`.
- Hook grava `inicio`, `transcript`, `resumo`, `subagente_ts`, `compactando_ts`; eventos novos
  `SessionStart` e `PreCompact`.

### Mudanças
- Telegram só depois de 15 min de ausência, agrupado em no máximo uma mensagem a cada 10 min.

## 0.2.0 (2026-11-03): todas as sessões

### Correções
- Clique no balão traz a janela do VS Code já aberta. Antes, `code <pasta>` abria uma janela nova quando
  o workspace tinha várias pastas.
- O hook tenta de novo quando o app está lendo o arquivo (no Windows o `os.replace` falhava e o estado
  se perdia em silêncio).
- O projeto da sessão é a pasta onde ela começou, mesmo depois de um `cd` para subpasta.
- O hook aceita entrada com BOM.

### Melhorias
- Sessões trabalhando aparecem em balões discretos.
- Cenas: digitar, rosto de monitor, pensar, olhar o relógio, desconjuntar, cochilar.
- `previa.py` gera a folha com todas as cenas.

## 0.1.0 (2026-11-03): primeira versão

- Hook do Claude Code (só biblioteca padrão) grava o estado de cada sessão.
- Mascote em pixel art com balões por sessão, som, clique que abre o VS Code e Telegram quando ausente.
- `instalar_hooks.py` acrescenta os hooks sem mexer nos existentes.
