# CHANGELOG

Formato: [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/). Versionamento: [SemVer](https://semver.org/lang/pt-BR/) (MAJOR.MINOR.PATCH).

## [Não lançado]

### Alterado (Telegram)
- Mensagem mais fácil de ler: um bloco por aviso, com ícone (🔔 precisa de você, ✅ pronto, 💬 recado), projeto
  em negrito, título da conversa e resumo em citação, sem símbolos de Markdown e cortado em palavra inteira.
- Pedido de permissão agora mostra o comando que espera aprovação.
- A mensagem passa a usar `**negrito**` e `> citação`; script de Telegram sem suporte mostra os símbolos.

### Alterado (música)
- Menu **Ouvir música com** (config `musica_com`): headset maior, com microfone, caixa de som no chão ou
  **Alternar sozinho** (troca a cada 2 minutos). Na
  barra de tarefas a caixa vira headset; andando, no ar ou com acessório à esquerda ela some.

### Corrigido (digitando)
- Ao digitar ele parecia ter quatro braços: os dois laterais agora descem até o teclado.
- Escrevendo e com a prancheta os braços seguram o lápis e a prancheta; bebendo água não sobra mais um
  terceiro braço. Lupa e carimbo ganham a manga da roupa.

### Adicionado (música)
- Com o Spotify tocando ele usa fones, solta notas e, parado, dança 12 s a cada 30 s sem cochilar. Recurso
  **Reações ao PC** (chave `pc`). Só o título da janela é lido, para saber se há música.

### Adicionado (armário)
- Submenu **Armário** com roupas lidas de `assets/roupas/` (config `roupa`) e a opção **Manter chapéus
  automáticos** (config `chapeus_automaticos`). 22 roupas: 13 genéricas e 9
  personagens. Mini claudinhos usam a mesma.
- Personagens são arte de fã, não oficial, fora da licença MIT e retirados a pedido: exceção à regra de
  arte de terceiros, decidida pelo autor em 01/12/2026.

### Alterado (balão aberto)
- Título em negrito, risco separando o cabeçalho, respiro entre os blocos e rodapé discreto numa linha só
  (tempo, tarefas e contexto). O resumo aparece sem os símbolos de Markdown.

### Corrigido (balões)
- O balão recolhido cortava o texto no meio da palavra ("pausa" virava outra palavra). Agora o corte é
  sempre em palavra inteira.
- Aviso ou recado aberto com o mouse mostrava a frase cortada e, embaixo, a completa. Agora aparece só a
  completa.
- Balão de sessão aberto repetia o título da conversa (cortado no cabeçalho e inteiro embaixo). Aberto, o
  cabeçalho mostra só o projeto.

### Alterado (página do projeto)
- README com novo topo (mascote, selos e algumas cenas, geradas por `scripts/destaque.py`), seção do que
  ele não faz e rodapé só com a marca. Padrão Castro Labs v1.3 (era v1.0). Caminhos locais saíram do
  README, do CLAUDE.md e de dois comentários no código.

### Adicionado (sandbox)
- `scripts/sandbox.py`: o mascote de verdade numa tela de mentira, com hitboxes ligáveis, estados, cenas,
  sessões, onde ficar e recursos forçados, janelas e textos de mentira, pausa, quadro a quadro e câmera
  lenta. `--foto` salva uma imagem sem abrir janela. Não lê nem grava nada do usuário.
- Interno: tela, janelas, cursor, ociosidade, foto, relógio e efeitos passam por `src/mundo.py`.

### Adicionado (movimento)
- **Movimento** (chave `movimento`): agacha antes de pular e tem pouso próprio; poeira ao pousar e ao
  correr; quem começa a correr vai até o fim e derrapa nos últimos 30 px.
- **Sentar:** depois de 40 s parado senta na beirada, balançando os pés, e faz os gestos sentado.
- **Paraquedas:** em descida de mais de 120 px abre o guarda-chuva e desce devagar.
- **Perder o chão:** em cima da janela ativa, se ela some (fechada, minimizada ou outra maximizada na
  frente) ele leva um susto e cai. Menu aberto não derruba; a posição salva não muda. Enquanto a barra
  de tarefas estiver em primeiro plano ele espera no lugar, mesmo que a janela já tenha sumido.
- **Mini claudinhos:** iguais ao grande (corpo, pernas, olhos e cena), em fila à esquerda; os subagentes
  viram dois deles digitando. Menu **Mini claudinhos** (config `mini_onde`): esconder no espaço vazio e na
  barra (padrão) ou mostrar em todos os lugares.
- **Prévia:** `scripts/tiras.py` gera quadros em sequência das animações com tempo.
- Interno: o movimento saiu do `app.py` para `src/movimento.py`.

### Adicionado (sair da frente)
- **Procurar espaço vazio** (`onde: vazio`): analisa a faixa de baixo da tela, ignorando os próprios
  pixels, e se muda quando o lugar fica ocupado; sem vazio, vai para a barra de tarefas. A imagem não é
  salva nem enviada.
- **Onde ficar** (menu, config `onde`): em cima do rodapé do programa (padrão), dentro da barra de
  tarefas (menor, balões lado a lado), em cima da janela ativa (só janela não maximizada com espaço
  acima) ou onde você soltar (como antes). Altura de cada rodapé ajustável em `rodapes`.
- **Balões recolhidos** (chave `compacto`): só pasta e tempo ou estado; com o mouse em cima o balão abre
  com título, comando ou resumo, tarefas e contexto.

### Corrigido (espaço vazio)
- Ficava subindo e descendo (visto no Spotify): a lupa, a vassoura, os clones e outros acessórios eram
  vistos na foto como conteúdo da tela. Agora tudo que ele está desenhando é ignorado.
- Ia e voltava a cada 13 s: um lugar aceito de longe era recusado na chegada, porque o corpo tapava
  quase tudo e uma pontinha de texto na beirada pesava demais. Agora a medida é sobre a área inteira.

### Corrigido (pulos)
- As pernas não se separam mais do corpo nos pulos: esticam e, no pulo alto, saem do chão junto.

### Alterado (sair da frente)
- **Animações:** ao mudar de lugar ele anda (corre se for longe) e pula quando muda de altura, em vez de
  deslizar. Não foge enquanto os fogos estão no ar.
- Por padrão ele agora sobe para não cobrir a barra de baixo do programa; antes ficava sobre ela.

### Implantação
- `config.json` deixou de ser versionado (agora no `.gitignore`); o arquivo desta máquina continua onde
  está. O repositório traz `config.example.json`. Outras máquinas: rodar `scripts\instalar.ps1`.
- Voltar atrás: `git revert` do commit e `git add -f config.json`.

### Adicionado (publicação)
- `LICENSE` (MIT), seções Privacidade e Aviso de não afiliação no README (substituem o "não distribuir").

### Alterado
- **Instalação:** `scripts/instalar.ps1` faz venv, dependências, config e hooks de uma vez; README com
  instalar, atualizar, desinstalar e configurar, sem caminhos fixos de Python.
- **Telegram:** vem desligado e sem script no exemplo de config.

### Adicionado
- **Projeto:** `GOVERNANCA.md` (Padrão CastroLabs v1.0), bloco de segredos no `.gitignore` e rodapé no
  README. Ficha no Manual CastroLabs (`castrolabs-manual`).
- **Animações:** detetive, com chapéu de caçador xadrez, cachimbo com fumaça e lupa de latão lendo a tela
  em linhas, da esquerda para a direita, com pausa para pensar no fim da página. Substitui a lupa simples
  em Read/Grep/Glob e entra como gesto ocioso de 7 s (chave `extras`).
- **Balões:** barrinha de contexto na base do balão da sessão (verde, âmbar acima de 70%, vermelha acima
  de 85%), lida do fim do transcript (chave `contexto`).
- **Balões:** mouse em cima mostra o comando que a permissão quer rodar, o resumo da resposta, a última
  ferramenta, tarefas e contexto.
- **Reações** (chave `reacoes`): teste que passou (pytest, unittest, npm test, vitest, jest, phpunit,
  go/cargo test) comemora com ✓; teste que falhou deixa os olhos x_x com nuvenzinha chovendo; ferramenta
  que falhou faz cara de dor com curativo.
- **Reações:** `git commit` bate um carimbo no papel; `git push` solta um foguetinho.
- **Reações:** modo plano mostra a prancheta com mapa; TodoWrite/TaskCreate/TaskUpdate, a prancheta
  riscando a lista.
- **Dia a dia:** placar do dia às 18h (`fim_expediente`) e no menu; menu **Últimas tarefas** com as 10
  últimas.
- **Dia a dia:** **Não perturbe** (30 min, 1 h, até desligar): só balão vermelho aparece e toca; ele põe
  fones.
- **Dia a dia:** atalho global **Ctrl+Alt+C** (`atalho`) vai para a sessão que precisa de você.
- **Dia a dia:** pausa e água depois de 50 min de uso contínuo (`pausa_minutos`); bom dia, boa tarde ou
  boa noite ao voltar depois de 30 min longe.
- **Interação:** olhos seguem o mouse; arremessar (soltar arrastando rápido) faz ele voar, bater nas
  bordas e quicar.
- **Ambiente:** clima de Rio Branco pelo Open-Meteo (sem chave, só as coordenadas): guarda-chuva na
  chuva, leque no calor (chave `clima`).
- **Ambiente:** datas (chave `datas`): chapéu de festa no aniversário (`aniversario`, dd/mm), chapéu de
  palha em junho, óculos escuros na sexta à tarde.
- **Som:** sons próprios 8-bit em `assets/sons/` (`scripts/gerar_sons.py`); `som_*` vazio no config usa
  esses.

### Alterado
- **Projeto:** pastas reorganizadas no Padrão CastroLabs. Módulos em `src/`, utilitários em `scripts/`
  (`instalar_hooks.py`, `previa.py`, `gerar_sons.py`, antes na raiz e em `tools/`), imagens e sons em
  `assets/`, plano de publicação em `docs/PUBLICACAO.md` (era `TODO.md`). O `conftest.py` deu lugar ao
  `pyproject.toml` (só configuração do pytest). `config.json` continua na raiz.
- **Projeto:** changelog no formato Keep a Changelog, com datas DD/MM/AAAA.
- **Instalador:** reconhece também o caminho antigo (`claudinho/hook.py`), e por isso troca a entrada em
  vez de duplicar.
- **Balões:** fundo inteiro na cor do estado, não só a borda: grafite com pontinhos andando
  (trabalhando), verde com ✓ (pronto), vermelho com ! (precisa de você), azul (recado). Texto branco.
- **Balões:** mais compactos. Largura máxima de 300 px, o título é cortado no fim e o status curto
  ("2 min", "pronto · 24 s", "permissão: Bash") fica sempre inteiro, em negrito, à direita
  (`sessoes.partes_balao`).

### Implantação
- **Hooks:** `C:\Python313\python.exe scripts\instalar_hooks.py` aponta o settings.json para
  `src/hook.py` e acrescenta o evento `PostToolUseFailure` (faz backup e não mexe em outros hooks).
  Feito nesta máquina em 05/11/2026.
- **Repasse:** `hook.py` na raiz encaminha para `src/hook.py`, porque as sessões do Claude Code abertas
  antes da mudança guardaram o caminho antigo (sem ele, o Python sai com 2 e o Claude Code entende como
  bloqueio). Apagar o arquivo depois de reabrir todas as sessões.
- **Início com o Windows:** a entrada `claudinho` do registro (HKCU\...\Run) passa a abrir
  `src\app.py`. Atualizada nesta máquina; em outra, desligar e ligar de novo pelo menu.
- **Recados:** quem chama o `falar.py` passa a usar `src\falar.py`.
- **Histórico:** o hook passa a gravar `%LOCALAPPDATA%\claudinho\historico.jsonl` (uma linha por tarefa
  concluída).
- **Desfazer:** primeiro `scripts\instalar_hooks.py --remover` (o instalador antigo não reconhece
  `src/hook.py`), depois voltar o código para o commit anterior, rodar o `instalar_hooks.py` da raiz e
  desligar e ligar o "Iniciar com o Windows" pelo menu.

## [0.3.0] - 03/11/2026

Animações, título e tempo, recados.

### Adicionado
- **Animações:** `cenas.py` escolhe a cena pelo contexto, com prioridade fixa (ver
  [docs/ANIMACOES.md](docs/ANIMACOES.md)).
- **Animações:** por ferramenta: terminal (Bash/PowerShell), lupa (Read/Grep/Glob), lápis (Edit/Write),
  globo (web), antena (MCP), clones (subagentes).
- **Interação:** carinho, arrastar, quicar ao soltar, susto no clique, dança no duplo clique.
- **Ambiente:** café de manhã, espreguiçar, bocejar, touca e cochilo mais cedo à noite.
- **Extras:** "oi" ao abrir sessão, vassoura no `/compact`, suor e olheiras em tarefa longa, malabares
  com 3 sessões ou mais, gorro em dezembro.
- **Animações:** confete ao terminar e fogos em tarefa de mais de 10 min (`efeitos.py`).
- **Animações:** mini claudinhos para as outras sessões trabalhando.
- **Animações:** andar pela barra quando ocioso; modo discreto (espia da borda depois de 10 min sem nada).
- **Balões:** título da conversa e tempo ("pronto em 12 min ✓"); tooltip com o resumo da resposta.
- **Recados:** `falar.py`, para qualquer script mostrar um recado (`info`, `pronto` ou `atencao`).
- **Tela cheia:** some em vídeo, jogo ou apresentação; som e Telegram continuam.
- **Início com o Windows:** pelo menu (HKCU).
- **Menu:** **Recursos**, em que cada pacote liga e desliga na hora, gravando no `config.json`.
- **Hook:** grava `inicio`, `transcript`, `resumo`, `subagente_ts`, `compactando_ts`; eventos novos
  `SessionStart` e `PreCompact`.

### Alterado
- **Telegram:** só depois de 15 min de ausência, agrupado em no máximo uma mensagem a cada 10 min.

## [0.2.0] - 03/11/2026

Todas as sessões.

### Adicionado
- **Balões:** sessões trabalhando aparecem em balões discretos.
- **Animações:** digitar, rosto de monitor, pensar, olhar o relógio, desconjuntar, cochilar.
- **Prévia:** `previa.py` gera a folha com todas as cenas.

### Corrigido
- **Clique:** o balão traz a janela do VS Code já aberta. Antes, `code <pasta>` abria uma janela nova
  quando o workspace tinha várias pastas.
- **Hook:** tenta de novo quando o app está lendo o arquivo (no Windows o `os.replace` falhava e o estado
  se perdia em silêncio).
- **Hook:** o projeto da sessão é a pasta onde ela começou, mesmo depois de um `cd` para subpasta.
- **Hook:** aceita entrada com BOM.

## [0.1.0] - 03/11/2026

Primeira versão.

### Adicionado
- **Hook:** hook do Claude Code (só biblioteca padrão) grava o estado de cada sessão.
- **Mascote:** pixel art com balões por sessão, som, clique que abre o VS Code e Telegram quando ausente.
- **Instalador:** `instalar_hooks.py` acrescenta os hooks sem mexer nos existentes.
