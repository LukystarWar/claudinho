<p align="center">
  <img src="assets/logo.png" alt="claudinho" width="120">
</p>

<h1 align="center">claudinho</h1>

<p align="center">
  Mascote em pixel art que fica no canto da tela e mostra o que cada sessão do Claude Code está fazendo,
  para trabalhar com o VS Code minimizado.
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=ffffff">
  <img alt="PySide6" src="https://img.shields.io/badge/PySide6-41CD52?style=flat-square&logo=qt&logoColor=ffffff">
  <img alt="Windows" src="https://img.shields.io/badge/Windows-0078D4?style=flat-square">
  <img alt="Licença MIT" src="https://img.shields.io/badge/Licen%C3%A7a-MIT-8A8780?style=flat-square">
</p>

<p align="center">
  <img src="assets/destaque.png" alt="Algumas cenas: trabalhando, lendo, precisa de você, teste passou, descendo e pausa">
</p>

<p align="center">
  <a href="docs/ARQUITETURA.md">Arquitetura</a> ·
  <a href="docs/ANIMACOES.md">Todas as animações</a> ·
  <a href="CHANGELOG.md">Histórico</a>
</p>

## O que ele mostra

| Estado | O mascote | Aviso |
|---|---|---|
| trabalhando | digita, vira monitor, pensa; ou a cena da ferramenta (terminal, detetive, lápis, globo, antena, clones) | balão grafite com pontinhos andando, título e tempo |
| pronto | acena, confete (fogos se passou de 10 min) | balão verde "✓ … pronto · 12 min" + som |
| precisa de você | pula com "!", olha o relógio batendo o pé, desconjunta | balão vermelho "! … pergunta" ou "permissão: Bash" + som |
| ocioso | respira, olha em volta, espreguiça, boceja, café de manhã, cochila | nenhum |

Extras: acena "oi" quando uma sessão abre, varre durante o `/compact`, sua em tarefa longa, faz malabares
com 3 sessões ou mais, touca à noite e gorro em dezembro. Cada outra sessão trabalhando ganha um mini
claudinho ao lado (até 3), igual ao grande; os subagentes aparecem como dois deles digitando.

Ele se mexe como um bicho: agacha antes de pular, levanta poeira ao pousar e ao correr, derrapa no fim da
corrida, senta na beirada depois de 40 s parado, abre o guarda-chuva de paraquedas em descida alta e, em
cima de uma janela que some, leva um susto e cai.

Reage ao que o Claude faz: comemora teste que passou, fica x_x com teste que falhou, faz cara de dor
quando uma ferramenta falha, bate um carimbo no `git commit` e solta um foguete no `git push`. No modo
plano segura uma prancheta com mapa; com lista de tarefas, risca os itens.

No dia a dia: diz bom dia quando você volta depois de 30 min, sugere pausa e água depois de 50 min de
uso contínuo, mostra o placar do dia às 18h ("hoje: 14 tarefas, 3 h 20 de Claude"), abre guarda-chuva
quando chove em Rio Branco e se abana no calor (Open-Meteo), usa chapéu de festa no seu aniversário
(`aniversario` no config), chapéu de palha em junho e óculos escuros na sexta à tarde. Sons próprios
8-bit (`assets/sons/`, gerados por `scripts/gerar_sons.py`).

**Balões:** recolhidos, só com a pasta e o tempo ou estado; cor do estado no fundo inteiro; barrinha na
base com quanto da janela de contexto a sessão já ocupa (verde, âmbar acima de 70%, vermelha acima de
85%). Mouse em cima abre o balão: título, tarefas, contexto, o comando que espera aprovação ou o resumo
da resposta. Quem prefere a linha completa desliga **Balões recolhidos** em Recursos.

## Onde ficar

No menu **Onde ficar** (config `onde`):

- **Procurar espaço vazio:** a cada 1,5 s olha a faixa de baixo da tela; se o lugar dele ficar ocupado por
  duas leituras, anda até a área lisa mais próxima de onde você o deixou, ou desce para a barra de
  tarefas se não houver. Não se mexe com o mouse em cima.
- **Em cima do rodapé do programa** (padrão): não cobre a barra de status. A altura por programa fica em
  `rodapes` (ex.: `{"code.exe": 28, "padrao": 24}`); aumente se os pés encostarem, por causa do zoom.
- **Dentro da barra de tarefas:** encolhe e põe os balões lado a lado. Arraste para um trecho vazio.
- **Em cima da janela ativa:** senta na borda de janelas não maximizadas; nas outras, volta ao rodapé.
- **Onde eu soltar:** posição livre.

## Mouse

- **Clique no balão** (ou no mascote): traz para a frente a janela do VS Code já aberta (a que tem o
  nome do projeto no título; senão, a usada por último) e marca como visto.
- **Botão direito no balão:** dispensa só ele. **Botão direito no mascote:** menu.
- Passar o mouse faz carinho; arrastar muda o lugar; soltar arrastando rápido arremessa (ele quica nas
  bordas e cai na barra); duplo clique faz ele dançar; clique sem aviso pendente dá um susto nele. Os
  olhos seguem o mouse quando ele chega perto. Passe o mouse para ver todas as sessões.
- **Ctrl+Alt+C** (config `atalho`), de qualquer lugar: vai para a sessão que precisa de você; sem
  nenhuma, para a mais recente.

## Recursos (liga e desliga)

No menu (bandeja ou botão direito) em **Recursos**, ou em `config.json` → `recursos`:
animação por ferramenta, interação, comemoração, mini claudinhos, ambiente, extras, título e tempo,
sumir em tela cheia, modo discreto (espia da borda depois de 10 min sem nada), andar pela barra,
recados do `falar.py`, reações, medidor de contexto, placar e pausa, clima, datas especiais, balões
recolhidos, movimento (poeira, freada, sentar, paraquedas, queda).

No menu **Mini claudinhos** (config `mini_onde`), escolha entre escondê-los no espaço vazio e na barra
(padrão) ou mostrar em todos os lugares; na barra os balões passam para a esquerda deles. O menu também
tem **Não perturbe** (30 min, 1 h ou até desligar: só os balões vermelhos aparecem e tocam, e ele põe
fones de ouvido), **Últimas tarefas** (as 10 últimas, clicar abre o VS Code), **Placar de hoje**,
**Iniciar com o Windows** e **Silenciar**.

## Armário

No menu **Armário** você veste o mascote (config `roupa`). Os mini claudinhos usam a mesma roupa. Roupa com
chapéu esconde os chapéus de data e de cena; para vê-los, ligue **Manter chapéus automáticos**. Cada roupa é
um arquivo em `assets/roupas/<grupo>/` com retângulos e cores (formato em `src/roupas.py`).

## Música

Com o app do Spotify tocando, ele usa um headset ou põe uma caixa de som no chão (menu **Ouvir música com**,
config `musica_com`; **Alternar sozinho** troca a cada 2 minutos), solta notas e, quando está parado, dança de tempos em tempos.
No modo não perturbe ele não dança. Desliga no menu **Recursos > Reações ao PC**.

## Telegram

Se você estiver longe do teclado há `ausente_minutos` (15), o que acontecer nesse tempo vai para o seu
bot pelo script indicado em `telegram_script` (desligado por padrão), agrupado em no máximo uma mensagem a cada
`telegram_intervalo_minutos` (10). Cada aviso vem num bloco, com o projeto, o título da conversa e o resumo
da resposta (ou o comando que espera permissão, que pode conter dados sensíveis). A mensagem usa
`**negrito**` e `> citação`: o seu script é quem converte para a formatação do Telegram.

## Recados de qualquer script

```powershell
python -I <pasta-do-claudinho>\src\falar.py "backup concluído" --humor pronto --segundos 60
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

Código em `src/`, utilitários em `scripts/`, imagens e sons em `assets/`.

| Arquivo | Papel |
|---|---|
| `hook.py` | grava o estado de cada sessão |
| `sessoes.py` | lê sessões e recados, título, frases, Telegram agrupado (puro) |
| `cenas.py` | escolhe a cena pelo contexto (puro) |
| `desenho.py`, `efeitos.py` | pintam o mascote, acessórios, minis, confete, fogos e poeira |
| `app.py` | janela, mouse, discreto, tela cheia, menu e bandeja |
| `movimento.py` | ir até o chão, passeio, arremesso, poeira e tombo |
| `avisos.py` | som, VS Code, Telegram, ociosidade, tela cheia, início com o Windows |
| `mundo.py` | porta única do app para tela, relógio, arquivos e efeitos |
| `scripts/sandbox.py` | janela de testes com tela de mentira e hitboxes |
| `scripts/instalar_hooks.py` | acrescenta ou remove os hooks no `~/.claude/settings.json` |
| `scripts/previa.py`, `scripts/destaque.py`, `scripts/gerar_sons.py` | folha de cenas, imagens do README, sons 8-bit |

## Instalar

Requisitos: **Windows 10 ou 11**, **Python 3.10 ou mais novo** (python.org, com o "py launcher"), git e o
Claude Code.

```powershell
git clone https://github.com/LukystarWar/claudinho.git
cd claudinho
powershell -ExecutionPolicy Bypass -File scripts\instalar.ps1
.\.venv\Scripts\pythonw.exe src\app.py          # abre o mascote sem terminal
```

O `instalar.ps1` cria o `.venv`, instala o PySide6, copia `config.example.json` para `config.json` e liga
os hooks em `~/.claude/settings.json` (com backup; os seus outros hooks ficam intactos). Pode rodar de novo
sem medo. Depois **reinicie as sessões do Claude Code que já estavam abertas**, para elas lerem os hooks.

Para abrir junto com o Windows: botão direito no mascote > **Iniciar com o Windows**.

### Atualizar

```powershell
cd claudinho
git pull
powershell -ExecutionPolicy Bypass -File scripts\instalar.ps1
```

Feche o mascote (bandeja > Sair) antes e abra de novo depois. O `config.json` é seu e o `git pull` não o
toca; opções novas entram sozinhas com o valor padrão.

### Desinstalar

```powershell
.\.venv\Scripts\python.exe scripts\instalar_hooks.py --remover
```

### Configurar

Edite o `config.json` (a explicação de cada chave está em `_ajuda`) ou use o menu do mascote. O que mais
vale ajustar: `latitude` e `longitude` (clima; o padrão é Rio Branco), `aniversario` (`"dd/mm"`),
`tamanho_pixel` e `atalho`. O Telegram vem desligado: para usar, ponha `"telegram": true` e em
`telegram_script` o caminho de um script que aceite `python script.py texto "mensagem"`.

## Testes

```powershell
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python scripts\previa.py            # folha com todas as cenas
```

### Sandbox

Para testar sem mexer no que é seu: o mascote de verdade numa tela de mentira, com hitboxes ligáveis,
estados e cenas forçados, janelas e textos que dá para arrastar, tempo pausável e em câmera lenta.

```powershell
.\.venv\Scripts\python scripts\sandbox.py
.\.venv\Scripts\python scripts\sandbox.py --foto [ARQUIVO] [--cena dormindo] [--segundos 8]
```

Pode rodar junto com o claudinho aberto. Não lê o `config.json` nem grava nada seu: som, Telegram, VS Code e
atalho só aparecem na lista de eventos. O `--foto` não abre janela; salva a imagem em
`%TEMP%\claudinho-sandbox\` (ou no arquivo indicado).

## Privacidade

Tudo roda na sua máquina. Com **Procurar espaço vazio** ligado, ele fotografa a faixa de baixo da tela
só para achar área sem conteúdo: a imagem fica na memória, não é salva nem enviada. Com **Reações ao PC**
ligado, ele lê o título da janela do Spotify só para saber se há música: o nome não é guardado nem
mostrado. O claudinho lê o estado das sessões gravado pelos hooks, o título da conversa e o
resumo da resposta (do transcript local do Claude Code). Nada sai do computador, a não ser que você ligue o
Telegram (`telegram_script`) ou o clima (consulta o Open-Meteo com a latitude e a longitude do config).

## O que ele não faz

- Não roda fora do Windows.
- Não responde nem aprova nada no Claude Code: só mostra o estado e leva você até a janela.
- Não substitui as notificações do sistema: se estiver fechado, nada é avisado.

## Aviso

Projeto independente, **sem vínculo com a Anthropic**. "Claude" e "Claude Code" são marcas da Anthropic, e
o visual do mascote é inspirado no Clawd, o mascote do Claude Code. Código sob licença [MIT](LICENSE); a
licença cobre o código, não dá direito sobre marcas ou personagens de terceiros. Feito com o Claude Code
(código escrito com IA, decisões e revisão humanas).

As roupas em `assets/roupas/personagens/` são arte de fã, como homenagem: não são oficiais, não têm vínculo
com os donos dos personagens, ficam fora da licença MIT e são retiradas a pedido.

---

<p align="center">
  <sub>
    Um projeto <b>Castro Labs</b>.
  </sub>
</p>
