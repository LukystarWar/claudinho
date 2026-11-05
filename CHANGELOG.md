# Histórico de versões

## Não lançado

### Animações
- Detetive: chapéu de caçador xadrez, cachimbo com fumaça e lupa de latão lendo a tela em linhas, da
  esquerda para a direita, com pausa para pensar no fim da página. Substitui a lupa simples em
  Read/Grep/Glob e entra como gesto ocioso de 7 s (chave `extras`).

### Balões
- Fundo inteiro na cor do estado, não só a borda: grafite com pontinhos andando (trabalhando), verde
  com ✓ (pronto), vermelho com ! (precisa de você), azul (recado). Texto branco.
- Mais compactos: largura máxima de 300 px, o título é cortado no fim e o status curto ("2 min",
  "pronto · 24 s", "permissão: Bash") fica sempre inteiro, em negrito, à direita
  (`sessoes.partes_balao`).
- Barrinha de contexto na base do balão da sessão (verde, âmbar acima de 70%, vermelha acima de 85%),
  lida do fim do transcript (chave `contexto`).
- Mouse em cima do balão: o comando que a permissão quer rodar, o resumo da resposta, a última
  ferramenta, tarefas e contexto.

### Reações ao que o Claude faz (chave `reacoes`)
- Teste que passou (pytest, unittest, npm test, vitest, jest, phpunit, go/cargo test): comemora com ✓.
  Teste que falhou: olhos x_x e nuvenzinha chovendo. Ferramenta que falhou: cara de dor e curativo.
- `git commit`: carimbo batendo no papel. `git push`: foguetinho subindo.
- Modo plano: prancheta com mapa. TodoWrite/TaskCreate/TaskUpdate: prancheta riscando a lista.

### Dia a dia
- Placar do dia às 18h (`fim_expediente`) e no menu; menu **Últimas tarefas** com as 10 últimas.
- **Não perturbe** (30 min, 1 h, até desligar): só balão vermelho aparece e toca; ele põe fones.
- Atalho global **Ctrl+Alt+C** (`atalho`): vai para a sessão que precisa de você.
- Pausa e água depois de 50 min de uso contínuo (`pausa_minutos`); bom dia, boa tarde ou boa noite
  ao voltar depois de 30 min longe.
- Olhos seguem o mouse; arremessar (soltar arrastando rápido) faz ele voar, bater nas bordas e quicar.
- Clima de Rio Branco pelo Open-Meteo (sem chave, só as coordenadas): guarda-chuva na chuva, leque no
  calor (chave `clima`).
- Datas (chave `datas`): chapéu de festa no aniversário (`aniversario`, dd/mm), chapéu de palha em
  junho, óculos escuros na sexta à tarde.
- Sons próprios 8-bit em `sons/` (`tools/gerar_sons.py`); `som_*` vazio no config usa esses.

### Implantação
- Rodar `C:\Python313\python.exe instalar_hooks.py` de novo: entra o evento `PostToolUseFailure`
  (faz backup do settings.json e não mexe em outros hooks). Para desfazer: `--remover` e instalar a
  versão anterior.
- O hook passa a gravar `%LOCALAPPDATA%\claudinho\historico.jsonl` (uma linha por tarefa concluída).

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
