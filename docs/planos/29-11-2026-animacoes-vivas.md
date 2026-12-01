# Animações vivas: design curto e plano de implementação (29/11/2026)

> **Para quem executa:** siga tarefa por tarefa, na ordem. Passos com caixa (`- [ ]`). Use
> superpowers:executing-plans (ou subagent-driven-development). **Não fazer commit nem push**: o usuário
> pede quando quiser subir. Ao fim de cada leva, reiniciar o app e parar para ele ver.

**Objetivo:** 11 ideias aprovadas em três levas: movimento (poeira, impulso e freada, sentar, paraquedas,
perder o chão, mini claudinhos fiéis), reações ao PC (bateria, espiar, Spotify) e bichinhos (borboleta,
bolinha).

**Arquitetura:** a regra do projeto continua: decisão em módulo puro com teste (`rotina.py`, `cenas.py`,
um `bichinhos.py` novo), `desenho.py`/`efeitos.py` só pintam, `avisos.py` fala com o Windows. Para o
`app.py` (1169 linhas) não crescer, o movimento vai para um mixin `src/movimento.py` e as brincadeiras
para um mixin `src/brincar.py`.

**Tecnologia:** Python 3.13, PySide6-Essentials, ctypes. Nenhuma dependência nova.

**Origem:** pedido do coordenador em 29/11/2026, com as 10 ideias aprovadas pelo usuário e o item 11
(mini claudinhos fiéis) aprovado depois. As rodadas de pergunta do brainstorming não foram feitas: as
ideias já vinham aprovadas e o planejador não fala direto com o usuário. As escolhas que sobraram estão
marcadas como **chamada minha** e listadas no fim.

---

## Situação em 29/11/2026

- **Leva 1 (Tarefas 0 a 8): feita.** Falta conferir com o mouse na tela real: poeira, derrapada, sentar,
  paraquedas, tombo no topo (inclusive sem cair ao abrir menus) e o submenu dos mini claudinhos.
- **Tarefa 11 (Spotify): feita em 01/12/2026.** Medido: tocando (inclusive minimizado) o título da janela
  `Chrome_WidgetWin_1` é "artista - faixa"; pausado é "Spotify Premium"; fechar no X encerra o app.
- **Restante das levas 2 e 3: não começado.** A medição do Spotify precisa de play e pause durante o teste.
- Pendências menores: desligar `movimento` no meio de uma descida deixa a pose de parado; o carinho do
  mouse pode substituir a pose de queda; o último quadro da poeira pode entrar numa foto do modo vazio;
  com os minis em todos os lugares, na barra e com 3 deles, os balões viram só "+N".

## 1. Medições feitas em 29/11/2026 (nesta máquina)

Scripts descartáveis no scratchpad, nada gravado no projeto.

| O que | Resultado | Consequência no plano |
|---|---|---|
| `GetSystemPowerStatus` | funciona; AC 1, BatteryFlag 1, 100%, economia 0. 100 chamadas em 0,25 ms | ler a cada 10 s na thread da interface. Para ver o "mole" ao vivo é preciso tirar o carregador (passo de verificação, não decisão do usuário) |
| Janelas do `spotify.exe` | 12 janelas; só uma `Chrome_WidgetWin_1` visível com título (33 caracteres, contém " - "); as outras são `GDI+ Hook Window Class`, `MSCTFIME UI`, `IME`. **Não sei se estava tocando ou pausado** (não mexi no Spotify) | a Tarefa 11 começa medindo tocando, pausado, minimizado e fechado na bandeja. Filtrar por classe |
| Custo de achar a janela do Spotify | olhando o exe de toda janela: ~25 ms; filtrando antes por classe `Chrome_WidgetWin_1` e título não vazio: ~2 ms | filtrar classe primeiro; a cada 5 s na thread da interface |
| Chute da bola com `rotina.passo_voo` (passos de 16 ms) | vx -260, vy -550: 142 px, 0,59 s · vx -300, vy -600: 178 px, 0,64 s · vx -380, vy -700: 285 px | chute sorteado entre vx -240 e -300 com vy -600 (~130 a 180 px), cabe nos 244 px livres à esquerda até com `tamanho_pixel` 12 |
| Queda com `passo_voo` | 300 px: 1,07 s e 2 quiques · 700 px: 1,79 s e 3 quiques | "perder o chão" usa o `Voo` sem mudar a física |
| Trajetória da borboleta (keyframes da Tarefa 13, Catmull-Rom + tremido) | colunas -18,2 a 11,5; linhas -18,5 a -1,1; maior passo em 80 ms: 1,2 quadradinho; ao alcance da mão em 5,44 a 7,74 s e 12,38 a 13,44 s | cabe na janela com qualquer `tamanho_pixel` até 12; dá duas tentativas de pegar |
| App rodando agora | dois `pythonw.exe` com linha de comando `"<projeto>\.venv\Scripts\pythonw.exe" src\app.py` (o lançador do venv e o filho) | o filtro `*claudinho\src\app.py*` **não pega nada**: usar o comando da seção 3 |

Não medido: se `janela_da_frente()` devolve `None` com o menu do Qt aberto. A Tarefa 6 se protege nos dois
casos (ignora a leitura com menu aberto), então a resposta não muda o plano.

## 2. Restrições globais

- Português do Brasil, sem travessão, datas dd/mm/aaaa nos textos e no CHANGELOG.
- `src/hook.py` não muda. A janela nunca rouba o foco (nada de janela nova: a bola fica na própria janela).
- Lógica pura com teste; `desenho.py` e `efeitos.py` só pintam, sem estado; o instante `t` entra como argumento.
- Todo pacote novo tem chave em `app.RECURSOS` (aparece no menu Recursos) e entra em `config.example.json`.
  Chave nova de config entra em `app.PADRAO`, no exemplo e no `_ajuda`.
- Movimento novo **nunca** passa por `recurso("interacao")`: usa a chave `movimento`.
- Toda pose nova usa só as chaves do dicionário base de `desenho.quadro` (o teste
  `test_toda_pose_tem_os_mesmos_campos_e_pinta_sem_erro` exige o mesmo conjunto). Chave nova de pose entra
  no dicionário base ou vem de `cenas.enfeites`.
- No modo `vazio`, tudo que for desenhado fora de `_meus_retangulos` pausa as fotos (`_efeito_vivo`), ou
  então precisa ficar dentro dele (notas da música, pilha e raio ficam dentro: colunas -2 a 15, linhas
  -4 a 8 da grade).
- Correções de 29/11/2026 que não podem ser desfeitas: `_meus_retangulos` também cobre tudo que a pose
  atual pinta (`desenho.caixa_pintada(self.pose, ...)`, com `self.pose` guardada no `paintEvent`), e o lugar
  atual é medido por `rotina.ainda_livre` (área inteira, com folga). Sem isso ele sobe e desce sem parar.
  Linhas citadas neste plano podem ter mudado: conferir no código.
- Sentar e espiar são só deslocamento de desenho (`dy` da pose e `self.espiar`), nunca `self.move`. Assim a
  condição `self.y() != chao` de `_olhar_a_tela` não muda e `_pegada` continua usando `base_mascote`.
- Testes: `.\.venv\Scripts\python -m pytest -q`. Prévia: `.\.venv\Scripts\python scripts\previa.py`
  (abre `assets\previa.png` no Edge).
- Consulta nova ao sistema (bateria, Spotify e outras) passa por `self.mundo`, com par no `MundoFalso`
  (`self.mundo.bateria()`, `self.mundo.spotify_tocando()`; ver `docs/planos/29-11-2026-sandbox.md`, Leva 3).

## 3. Reiniciar o app (fim de cada leva)

PowerShell, na raiz do projeto. O filtro pega a forma relativa (`src\app.py`, como está rodando hoje) e a
do "Iniciar com o Windows" (caminho completo), e mata os dois processos (lançador e filho):

```powershell
Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" |
  Where-Object { $_.CommandLine -like '*claudinho*app.py*' } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
Start-Process -FilePath (Resolve-Path '.\.venv\Scripts\pythonw.exe') -ArgumentList 'src\app.py' -WorkingDirectory (Get-Location)
```

Conferir depois com o mesmo `Get-CimInstance` que há de novo dois processos e que o mascote apareceu.

## 4. Mapa de arquivos

| Arquivo | Papel nesta mudança |
|---|---|
| `src/movimento.py` (novo) | mixin `Movimento` do `Mascote`: `_acompanhar_chao`, `_andar`, `_arremessar`, `_passo_voo`, `_limites_voo` (movidos do app sem mudar nada) + `_pousar`, `_soltar_poeira`, `_cair`, `_efeito_vivo`. Usa `self.width()`/`self.height()` em vez de `LARGURA`/`ALTURA` (tamanho fixo, evita import circular). `ANDAR_DEPOIS`, `ANDAR_A_CADA`, `PASSO` vêm para cá |
| `src/brincar.py` (novo) | mixin `Brincar`: borboleta e bola (iniciar, passo no `tick`, encerrar, pintar) |
| `src/bichinhos.py` (novo, puro) | trajetória da borboleta, sorteio, máquina de estados da bola |
| `src/rotina.py` | `passo_corrida`, `duracao_paraquedas`, `descida_paraquedas`, `perdeu_o_chao`, `Bateria`, `Vigia` com espiar, `olhar_para(..., alcance)` |
| `src/cenas.py` | campos novos no `Contexto`, cenas novas, enfeites `sentado`, `pilha`, `fones_musica`, `notas` |
| `src/desenho.py` | poses novas, pernas `sentado`/`chute`, mini clones fiéis, cordas do paraquedas, fones verdes, notas, pilha, raio |
| `src/efeitos.py` | `poeira`, `borboleta`, `bola` |
| `src/avisos.py` | `bateria()`, `titulos_musica()`/`spotify_tocando()` |
| `src/app.py` | chaves em `RECURSOS`/`PADRAO`, `Contexto` novo, menu Brincar, submenu dos minis, minis fiéis, ligações |
| `scripts/previa.py` | uma linha por cena nova |
| `scripts/tiras.py` (novo) | quadros em sequência das animações com tempo (salva em `%TEMP%\claudinho-tiras\`, imprime o caminho) |
| `tests/test_rotina.py`, `tests/test_cenas.py`, `tests/test_bichinhos.py` (novo), `tests/test_avisos.py` | testes de cada tarefa |
| `docs/ANIMACOES.md`, `docs/ARQUITETURA.md`, `README.md`, `CHANGELOG.md`, `config.example.json` | documentação de cada leva |

Ordem de herança: `class Mascote(Movimento, Brincar, QWidget)`. **Chamada minha:** mixin em vez de objeto
controlador, porque os métodos mexem em muitos atributos do `Mascote` e a mudança fica só de recortar e colar.

## 5. Prioridade das cenas (como `cenas.cena` fica no fim)

```
1. interação (inalterado): arrastado, voando, carinho, quicando, susto, dançando
2. caindo            ctx.caindo                                  [movimento]
3. paraquedas        ctx.paraquedas                              [movimento]
4. impulso/saltando  ctx.saltando (impulso se ctx.impulso)       [saltando sempre; impulso: movimento]
5. pousando          pouso_ts há menos de POUSO_POR              [movimento]
6. chutando          chute_ts há menos de CHUTE_POR              [bichinhos]
7. freando           ctx.freando                                 [movimento]
8. andando           ctx.andando
9. brincando         ctx.brincando                               [bichinhos]
10. precisa de você, reação, carregou (bateria, chave pc), pronto, extras, ambiente, produtividade
11. trabalhando (inalterado)
12. ocioso: pegando (borboleta ao alcance) [bichinhos] > mole [pc] > música (12 s a cada 30 s) [pc]
    > dormindo (não dorme com música) > gesto sorteado > sentado (a partir de 40 s) ou respirando
```

O app só liga `caindo`, `paraquedas`, `freando` com a chave `movimento` ligada; mesmo assim `cenas` confere
`ctx.ligado(...)` em cada um (o teste de chaves desligadas cobre).

## 6. Review Focus (o que nenhum teste de unidade pega e mais pode incomodar)

1. **Fugir dos próprios efeitos no modo vazio:** com poeira, paraquedas, borboleta ou bola na tela, ele não
   pode se mudar. Teste: `test_efeito_vivo_pausa_as_fotos` (Tarefa 2) e a conferência ao vivo de cada leva.
2. **Menu aberto no modo topo:** abrir o menu (botão direito ou bandeja) não pode derrubar o mascote.
   Teste ao vivo na Tarefa 6 e `test_perdeu_o_chao` para a regra pura.
3. **Mini dentro de mini:** sessão cuja última ferramenta é `Agent` não pode desenhar clones dentro do mini.
   Teste `test_mini_nao_desenha_clones` (Tarefa 7).
4. **Espiar oscilando:** esconder os balões encolhe a pegada; sem cuidado ele acha lugar, muda, os balões
   voltam e afunda de novo. Pegada congelada (Tarefa 10) e teste `test_vigia_espiar_e_subir`.
5. **Bola fora da janela:** só há 8 px à direita dele. A bola nunca passa do pé esquerdo dele nem da borda
   esquerda da janela. Teste `test_bola_fica_entre_a_borda_e_o_pe` (Tarefa 14).

---

# Leva 1: movimento

### Tarefa 0: abrir `src/movimento.py` (sem mudar comportamento)

**Arquivos:** criar `src/movimento.py`; mudar `src/app.py` (linhas 521 a 549, 669 a 732 e constantes 81).

- [ ] Antes de tudo, guardar a linha de base: a árvore já tinha 10 arquivos modificados e sem commit antes
  deste plano (`app.py`, `cenas.py`, `avisos.py`, CHANGELOG, docs e outros). Rodar
  `git diff > $env:TEMP\claudinho-antes.diff` e `git status --short > $env:TEMP\claudinho-antes.txt`. A
  revisão final compara com isso, para não misturar o trabalho anterior com este.
- [ ] **Regra para todas as tarefas:** os mixins não têm `__init__`. Todo atributo novo de estado (`sem_topo`,
  `queda`, `queda_desde`, `embalo`, `poeiras`, `pouso_ts`, `perseguir`, `bola`, `borboleta_inicio`,
  `borboleta_ultima`, `pegada_espiar`, `caixas_minis`, `bateria`, `bateria_lida`, `musica`, `musica_lida`,
  `carregou_ts`) é criado no `Mascote.__init__` **antes** de `self._posicionar()` e de `self._ler_chao(...)`.
  Também `self._menu_bandeja = None` logo no começo, porque `_ler_chao` roda antes de `_criar_bandeja` e
  a bandeja pode não existir.
- [ ] Recortar para `class Movimento:` os métodos `_acompanhar_chao`, `_limites_voo`, `_arremessar`,
  `_passo_voo`, `_andar` e as constantes `ANDAR_DEPOIS, ANDAR_A_CADA, PASSO = 60, 40, 4`. Trocar `ALTURA`
  por `self.height()` e `LARGURA` por `self.width()` dentro deles.
- [ ] `app.py`: `from movimento import ANDAR_A_CADA, Movimento` (o `__init__` usa `ANDAR_A_CADA`) e
  `class Mascote(Movimento, QWidget)`.
- [ ] Rodar `.\.venv\Scripts\python -m pytest -q`: tudo passa. Abrir o app à mão um instante e arrastar,
  arremessar e soltar: igual a antes.

### Tarefa 1: chave `movimento`, impulso e pouso próprio

**Arquivos:** `src/app.py` (`RECURSOS`), `config.example.json`, `src/cenas.py`, `src/desenho.py`,
`src/movimento.py`, `scripts/previa.py`, `tests/test_cenas.py`.

**Interfaces produzidas:**
- `RECURSOS["movimento"] = "Movimento (poeira, freada, sentar, paraquedas, queda)"`.
- `Contexto.impulso: bool = False`, `Contexto.pouso_ts: float = 0.0`.
- `cenas.IMPULSO_DURA = 0.12`, `cenas.POUSO_POR = 0.6`.
- `Movimento._pousar(self, tipo: str) -> None`, tipo `"pouso"` ou `"pouso_forte"`.
- `self.pulo` passa a ser `(inicio, partida, chegada, tipo)` com tipo `"salto"` ou `"paraquedas"`.

- [ ] **Teste** em `tests/test_cenas.py`:

```python
def test_impulso_e_pouso_sao_do_movimento():
    assert cenas.cena(C(t=10, saltando=True, impulso=True)) == "impulso"
    assert cenas.cena(C(t=10, saltando=True)) == "saltando"
    assert cenas.cena(C(t=10.3, pouso_ts=10)) == "pousando"
    assert cenas.cena(C(t=10.7, desde=0, pouso_ts=10)) != "pousando"
    sem = {"movimento": False, "interacao": False}
    assert cenas.cena(C(t=10.3, pouso_ts=10, recursos=sem)) != "pousando"   # não depende de interacao
    assert cenas.cena(C(t=10.3, pouso_ts=10, recursos={"interacao": False})) == "pousando"
    assert cenas.cena(C(t=10, saltando=True, impulso=True, recursos=sem)) == "saltando"
```

- [ ] Rodar e ver falhar (`TypeError` no campo novo).
- [ ] `cenas.py`: campos novos e os casos 4 e 5 da seção 5.
- [ ] `desenho.quadro`: `impulso` = `achatado=True`, olhos `fechado`, braços para baixo; `pousando` = igual
  ao `quicando` de hoje, mas medindo de `ctx.pouso_ts`.
- [ ] `movimento.py`: no começo do salto (`_acompanhar_chao`), com `movimento` ligado,
  `self.pulo = (agora + IMPULSO_DURA, self.y(), y, "salto")`; a fração negativa já fica presa em 0 no
  `rotina.salto`. No fim do salto, `self._pousar("pouso")` no lugar de `self._interagir("soltou")`. No
  `_passo_voo` do arremesso, `self._pousar("pouso_forte")` no lugar do `_interagir("soltou")`.
- [ ] `_pousar`: com `movimento` ligado, `self.pouso_ts = time.time()` e `self._soltar_poeira(tipo, ...)`
  (a poeira chega na Tarefa 2; aqui o método pode ficar vazio); desligado, `self._interagir("soltou")`
  (comportamento antigo).
- [ ] `app._contexto`: `impulso=bool(self.pulo) and self.pulo[3] == "salto" and agora < self.pulo[0]`,
  `pouso_ts=self.pouso_ts`.
- [ ] `config.example.json`: `"movimento": true` em `recursos`. `previa.py`: linhas `("impulso", C(t=T,
  saltando=True, impulso=True))` e `("pousando", C(t=T + 0.05, desde=T, pouso_ts=T))`.
- [ ] Testes passam.

### Tarefa 2: poeira (pouso e corrida), em coordenadas de tela

**Arquivos:** `src/efeitos.py`, `src/movimento.py`, `src/app.py` (`paintEvent`, `_olhar_a_tela`),
`scripts/tiras.py` (novo), `tests/test_cenas.py`.

**Decisão:** a poeira guarda o ponto de origem **na tela** e é pintada em `origem - self.pos()`. Assim fica
no chão enquanto ele corre ou cai. **Chamada minha:** vida curta, porque correndo para a esquerda a poeira
fica à direita dele, onde a janela só tem 8 px: o fim da nuvem é cortado já quase transparente.

**Interfaces produzidas:**
- `efeitos.POEIRA_DURA = {"pouso": 0.45, "pouso_forte": 0.6, "corrida": 0.3, "freada": 0.3}`.
- `efeitos.poeira(p, origem_x: float, origem_y: float, px: int, nuvens: list, t: float) -> None`, nuvem
  `(inicio, x_tela, y_tela, tipo, direcao)`.
- `efeitos.poeira_viva(nuvens, t) -> bool`.
- `Movimento._soltar_poeira(self, tipo: str, coluna: float, direcao: int = 0) -> None`: ponto de tela
  `(self.x() + area.x() + coluna * px, self.y() + self.height())`.
- `Movimento._efeito_vivo(self, agora: float) -> bool`: poeira viva, `self.voo`, pulo de paraquedas,
  borboleta ou bola ativas (as duas últimas valem a partir da leva 3).

**Desenho (efeitos.poeira):** cor `#8A8780` (CINZA_CLARO) com alfa de 200 caindo a 0 na vida da nuvem;
bolinhas de 1 a 2 px de grade crescendo e subindo 1 quadradinho.
- `pouso`: 2 bolinhas saindo da coluna 6,5, uma até a coluna -3 e outra até a 13,5 (não passar da 13,5:
  a janela acaba em 14).
- `pouso_forte`: 3 de cada lado, até -5 e até 13,5.
- `corrida`: 1 bolinha no pé de trás (coluna 3 indo para a direita, 10 indo para a esquerda), indo 1,5
  para trás.
- `freada`: 2 bolinhas no pé da frente, empurradas 1,5 para a frente.

- [ ] **Teste** em `tests/test_cenas.py` (efeitos é Qt, mas `poeira_viva` é pura):

```python
def test_efeito_vivo_pausa_as_fotos():
    import efeitos
    nuvens = [(10.0, 500, 900, "pouso", 0)]
    assert efeitos.poeira_viva(nuvens, 10.2)
    assert not efeitos.poeira_viva(nuvens, 10.5)
    assert not efeitos.poeira_viva([], 10.0)
```

- [ ] Implementar `poeira`, `poeira_viva`, `_soltar_poeira`, `_efeito_vivo`; `self.poeiras` aparada a cada
  `tick` (vida passou). Pintar no `paintEvent` logo depois do mascote, antes dos balões.
- [ ] `_olhar_a_tela`: acrescentar `or self._efeito_vivo(agora)` no `ocupado`.
- [ ] `scripts/tiras.py`: `main()` pinta, para cada animação com tempo, 8 quadros lado a lado
  (`desenho.quadro` + `efeitos`) em `%TEMP%\claudinho-tiras\<nome>.png` e imprime os caminhos. Começa com
  `pousando` (com poeira) e cresce em cada tarefa.
- [ ] Testes passam; rodar `tiras.py` e abrir no Edge: poeira nasce nos pés e some em 0,45 s.

### Tarefa 3: correr até o fim e derrapar (freada)

**Arquivos:** `src/rotina.py`, `src/movimento.py`, `src/cenas.py`, `src/desenho.py`, `scripts/previa.py`,
`tests/test_rotina.py`, `tests/test_cenas.py`.

**Decisão:** quando começa a correr, corre até faltar `FREIA_EM = 30` px e então freia, com passo
`max(1, ceil(falta / 4))`. Antes ele corria só enquanto faltava mais de 220 px e andava o resto.
**Chamada minha:** a freada só existe depois de correr (andando ele só para). Vale nos dois caminhos: em
`_acompanhar_chao` (passo 5 a pé, 9 correndo) e em `_andar` (passeio 4 px; voltando para casa ocupado,
12 px, que conta como correndo pela `pressa`). Com `movimento` desligado, o código de hoje
(`rotina.passo_andando` e o passo fixo de `_andar`).

**Interfaces produzidas:**
- `rotina.FREIA_EM = 30`.
- `rotina.passo_corrida(atual: int, alvo: int, embalo: str, a_pe: int = PASSO_A_PE, correndo: int =
  PASSO_CORRENDO, pressa: bool = False) -> tuple[int, str]`. `embalo` é `""`, `"anda"`, `"corre"` ou
  `"freia"`; ao chegar devolve `(alvo, "")`.
- `self.embalo` no `Mascote`; `Contexto.freando: bool = False`.

Regra (a ordem importa):

```
d = |alvo - atual|; d == 0 -> (alvo, "")
embalo em ("corre", "freia") e d <= FREIA_EM -> passo = max(1, ceil(d / 4)), "freia"
pressa ou d > CORRE_ACIMA_DE ou embalo == "corre" -> passo = correndo, "corre"
senão -> passo = a_pe, "anda"
d <= passo -> (alvo, "") ; senão anda passo na direção do alvo
```

- [ ] **Testes** em `tests/test_rotina.py`:

```python
def test_corre_ate_o_fim_e_freia_sem_passar():
    x, embalo, passos = 0, "", []
    while True:
        novo, embalo = rotina.passo_corrida(x, 500, embalo)
        passos.append((novo - x, embalo)); x = novo
        if embalo == "": break
    assert x == 500
    assert passos[0] == (rotina.PASSO_CORRENDO, "corre")
    freada = [p for p, e in passos if e == "freia"]
    assert freada and freada == sorted(freada, reverse=True) and len(freada) <= 12
    assert all(e != "anda" for _, e in passos)

def test_andando_nao_freia_e_pressa_corre():
    assert rotina.passo_corrida(0, 100, "") == (rotina.PASSO_A_PE, "anda")
    assert rotina.passo_corrida(0, 100, "", a_pe=4, correndo=12, pressa=True) == (12, "corre")
    assert rotina.passo_corrida(0, -500, "") == (-rotina.PASSO_CORRENDO, "corre")
    assert rotina.passo_corrida(98, 98, "corre") == (98, "")
```

- [ ] Rodar e ver falhar; implementar; passar.
- [ ] `self.embalo = ""` também ao começar arrasto, arremesso e queda, e ao acabar a brincadeira da bola:
  um `"corre"` que sobrou faria o próximo passeio curto sair correndo e derrapar.
- [ ] `movimento.py`: os dois caminhos usam `passo_corrida`; poeira `corrida` a cada `POEIRA_CORRIDA_A_CADA
  = 0.2` s com `embalo == "corre"`; ao virar `"freia"`, poeira `freada` e de novo a cada 0,15 s.
- [ ] `cenas.py`: caso 7 da seção 5. **Teste:** `cenas.cena(C(t=1, freando=True, andando=True)) ==
  "freando"` e, com `recursos={"movimento": False}`, `"andando"`.
- [ ] `desenho.quadro` `freando`: `inclinar = -0.75 * direcao` (corpo para trás), pernas normais com o pé
  da frente `dx = 0.5 * direcao`, olhos `arregalado` nos primeiros 0,15 s de freada (aberto depois),
  `olhar = (direcao, 0)`. `Contexto` já tem `direcao`.
- [ ] `previa.py`: `("freando", C(t=T, freando=True, andando=True, direcao=1))`; `tiras.py`: freada com poeira.

### Tarefa 4: sentar na beirada

**Arquivos:** `src/cenas.py`, `src/desenho.py`, `src/app.py` (`_contexto`), `scripts/previa.py`,
`tests/test_cenas.py`.

**Decisão:** sentar é um **modificador de postura** calculado em `cenas.enfeites` (chave `sentado`), e
`sentado` também é a cena de recheio do ocioso (no lugar de `respirando`). Assim os gestos sorteados
continuam acontecendo, só que sentado, e ele não fica levantando e sentando a cada 9 s. **Chamada minha.**
- `cenas.SENTAR_DEPOIS = 40` s de ocioso.
- `cenas.SENTA_EM = {"sentado", "respirando", "olhar", "relogio", "espreguicar", "bocejar", "cafe",
  "detetive", "guarda_chuva", "leque", "dormindo", "mole"}`. A `musica` (Tarefa 11) fica de fora: a dança
  é em pé.
- `Contexto.pode_sentar: bool = False`. O app manda `True` só com `self.modo != "dentro"`,
  `self.espiar == 0` e sem brincadeira (`self.perseguir is None`). Espiando, sentado afundaria mais uma
  linha e esconderia os olhos.
- `cenas.sentado(ctx, nome) -> bool`: `ctx.ligado("movimento") and ctx.pode_sentar and ctx.estado ==
  "ocioso" and nome in SENTA_EM and ctx.t - ctx.desde >= SENTAR_DEPOIS`.
- Pose: em `quadro`, depois do `if/elif`, se `pose["sentado"]`: `dy = 1` (sobrescreve a respiração) e
  `pernas = "sentado"`. Em `_pernas`, `"sentado"` pinta só a linha 8 de cada perna (a 7 fica atrás do
  corpo), com `dx = 0.5` ou `-0.5` alternando entre pernas vizinhas a 2,4 Hz: os pés balançam e nada passa
  da linha 8 (a última da janela).
- Cena `sentado`: `olhar` de (-1, 0) a (1, 0) a (0, 0) a cada 2,5 s; entra na lista do olhar que segue o
  mouse.

- [ ] **Testes:**

```python
def test_senta_depois_de_40_s_e_so_ocioso():
    ok = dict(pode_sentar=True)
    assert cenas.cena(C(t=10 + 45, desde=10, **ok)) in ("sentado",) + tuple(cenas.SENTA_EM)
    assert cenas.enfeites(C(t=55, desde=10, **ok), "respirando")["sentado"]
    assert not cenas.enfeites(C(t=30, desde=10, **ok), "respirando")["sentado"]      # cedo
    assert not cenas.enfeites(C(t=55, desde=10), "respirando")["sentado"]            # na barra / espiando
    assert not cenas.enfeites(C("trabalhando", 55, 10, **ok), "digitando")["sentado"]
    assert not cenas.enfeites(C(t=55, desde=10, recursos={"movimento": False}, **ok), "respirando")["sentado"]

def test_sentado_nao_passa_da_linha_do_chao():
    import desenho
    pose = desenho.quadro(C(t=55, desde=10, pode_sentar=True))
    assert pose["sentado"] and pose["dy"] == 1 and pose["pernas"] == "sentado"
```

  O primeiro caso aceita gesto, porque a janela de 9 s pode sortear um. Para o recheio, achar um `t` em que
  `cena` devolve `"sentado"` (como `previa.gesto`) e conferir.
- [ ] Implementar; no teste que pinta todas as combinações, acrescentar `pode_sentar=t % 2 == 0` ao `C(...)`.
- [ ] `previa.py`: `gesto(nome, hora=15, recuo=0, **extra)` ganha o parâmetro `recuo` (o contexto passa a
  ter `desde=9 * k - recuo`), porque `gesto` já fixa o `desde`. Linhas: `("sentado", <contexto que dá
  "sentado">)` e `("sentado tomando café", gesto("cafe", hora=8, recuo=60, pode_sentar=True))`.
  `tiras.py`: 8 quadros em 1 s.

### Tarefa 5: paraquedas (guarda-chuva) em descida alta

**Arquivos:** `src/rotina.py`, `src/movimento.py`, `src/cenas.py`, `src/desenho.py`, `scripts/previa.py`,
testes.

**Decisão:** descida maior que `PARAQUEDAS_ACIMA_DE = 120` px (y de chegada maior que o de partida) vira
`self.pulo = (agora + PARAQUEDAS_ABRE, y_atual, y, "paraquedas")` com `PARAQUEDAS_ABRE = 0.3` s parado
abrindo o guarda-chuva na beirada. Subidas e descidas menores continuam sendo salto. **Chamada minha:** é
o guarda-chuva da chuva segurado com os dois braços para cima, sem pingos, com cordinhas.
- `rotina.duracao_paraquedas(distancia: float) -> float` = `min(3.0, max(1.0, distancia / 250))`.
- `rotina.descida_paraquedas(y0, y1, fracao) -> float`: acelera nos primeiros 20% e depois desce em
  velocidade constante. Com `a = 0.2` e `k = 1 / (a * (2 - a))`: `e = k * f²` se `f < a`, senão
  `e = k * a² + 2 * k * a * (f - a)`; `y = y0 + (y1 - y0) * e`, com `f` preso entre 0 e 1.
- No fim, `self._pousar("pouso")`.
- `Contexto.paraquedas: bool = False` (verdadeiro durante todo o pulo de paraquedas, abertura incluída).
- Pose: `props = ["guarda_chuva", "cordas"]`, braços `esq_cima` e `dir_cima`, pernas `balanca`,
  `inclinar = 0.5 * sin(t * 2π * 0.8)`, `olhar = (0, 1)`. Em `desenho._guarda_chuva(pixel, t, pingos=True)`:
  com `"cordas"` em props, `pingos=False` e cordinhas CINZA_CLARO nas colunas 0 e 13, linhas -2, -1 e 0.

- [ ] **Testes:**

```python
def test_descida_de_paraquedas():
    assert rotina.descida_paraquedas(100, 700, 0) == 100
    assert rotina.descida_paraquedas(100, 700, 1) == 700
    ys = [rotina.descida_paraquedas(100, 700, k / 50) for k in range(51)]
    assert ys == sorted(ys)
    meio = [b - a for a, b in zip(ys[20:], ys[21:])]
    assert max(meio) - min(meio) < 1e-6                          # constante depois da aceleração
    assert rotina.duracao_paraquedas(100) == 1.0 and rotina.duracao_paraquedas(2000) == 3.0
```

  e em `test_cenas.py`: `cena(C(t=1, paraquedas=True, saltando=True)) == "paraquedas"`; com
  `{"movimento": False}`, `"saltando"`.
- [ ] Implementar. `app._contexto`: `saltando` só para pulo `"salto"`, `paraquedas` para o outro.
- [ ] `previa.py`: `("paraquedas", C(t=T, paraquedas=True))`; `tiras.py`: 8 quadros.

### Tarefa 6: perder o chão no modo topo

**Arquivos:** `src/rotina.py`, `src/movimento.py`, `src/app.py` (`_ler_chao`, `mousePressEvent`),
`src/cenas.py`, `src/desenho.py`, `scripts/previa.py`, testes.

**Decisões:**
- `QUEDA_CONFIRMA = 2` leituras seguidas sem janela (0,5 s, o `_ler_chao` roda a cada 0,25 s).
  `QUEDA_SUSTO = 0.3` s parado no ar, de olhos arregalados, antes de cair.
- No começo de `_ler_chao`, depois do teste de voo e arrasto: com `onde == "topo"` e menu aberto
  (`QApplication.activePopupWidget()` ou `self._menu_bandeja.isVisible()`), **retorna sem mexer em nada**
  (mantém `janela_topo`, `modo` e `chao_y`). Escrever o teste do menu da bandeja como
  `self._menu_bandeja is not None and self._menu_bandeja.isVisible()`.
- **Chamada minha:** janela maximizada na frente também conta como "sem chão" (`janela_da_frente()` devolve
  `None`), então clicar num programa maximizado derruba o mascote com o tombo. Hoje ele já desce nesse caso
  (com o salto); só muda o jeito. Está na seção 7 para o usuário confirmar.
- Leitura sem janela e `self.modo == "topo"`: `self.sem_topo += 1`; enquanto for menor que
  `QUEDA_CONFIRMA`, retorna mantendo tudo. Leitura com janela: `self.sem_topo = 0`.
- Na leitura que confirma, calcula o chão novo normalmente e, se
  `rotina.perdeu_o_chao(modo_antes, self.modo, chao_antes, self.chao_y)` e `movimento` ligado, chama
  `self._cair(agora)` **ainda dentro de `_ler_chao`**. Como o `tick` roda `_ler_chao` antes de
  `_acompanhar_chao`, que retorna cedo com `self.voo`, o salto antigo nunca chega a começar.
- `_cair`: `self.voo = rotina.Voo(x, y, 0.0, 0.0)`, `self.queda = True`, `self.queda_desde = agora`,
  `self.voo_ultimo = agora`, `self.andando = False`, `timer_voo.start(16)`. Não chama `_interagir`.
- `_passo_voo`: com `self.queda` e menos de `QUEDA_SUSTO`, só atualiza `voo_ultimo` e retorna. No
  `"pousou"` de uma queda: `voo = None`, para o timer, `queda = False`, `self._pousar("pouso_forte")` e
  retorna **sem** gravar `settings["pos"]`, sem mudar `casa` e sem `_reiniciar_vazio`.
- `mousePressEvent` durante a queda: cancela (`voo = None`, timer parado, `queda = False`) antes de começar
  o arrasto.
- `rotina.perdeu_o_chao(modo_antes: str, modo_agora: str, chao_antes: int, chao_agora: int) -> bool`:
  `modo_antes == "topo" and modo_agora != "topo" and chao_agora - chao_antes > PULA_ACIMA_DE`.
- `Contexto.caindo: bool = False`; pose: olhos `arregalado`, braços alternando cima e baixo a 8 Hz,
  pernas `balanca`.

- [ ] **Testes:** `test_perdeu_o_chao` (topo para rodapé 300 px abaixo: `True`; topo para topo: `False`;
  rodapé para rodapé: `False`; descida de 4 px: `False`) e `cena(C(t=1, caindo=True)) == "caindo"`.
- [ ] Implementar; `previa.py`: `("caindo", C(t=T, caindo=True))`.
- [ ] **Ao vivo** (depois do reinício da leva): `onde` = topo, uma janela não maximizada (Bloco de Notas)
  na frente. (a) Abrir o menu com o botão direito no mascote e esperar 2 s: ele não cai. (b) Abrir o menu
  da bandeja: não cai. (c) Fechar o Bloco de Notas: susto, queda com quiques e poeira; o `casa` e a
  posição salva não mudam (reabrir o app: ele volta para a mesma casa).

### Tarefa 7: mini claudinhos fiéis (item 11)

**Arquivos:** `src/desenho.py`, `src/app.py` (`PADRAO`, `_desenhar_minis`, `paintEvent`,
`_meus_retangulos`, `_pegada`, `_fotografar`, `_desenhar_baloes`, `_preencher_menu`),
`config.example.json`, `scripts/previa.py`, `tests/test_cenas.py`.

**Decisões:**
- Mini = `desenho.desenhar` de verdade, com `mpx = max(2, px // 2)`; pés no mesmo chão do mascote
  (`y_mini = y0 + (FOLGA + LINHAS) * px - (FOLGA + LINHAS) * mpx`). Corpo, braços, 4 pernas, olhos e cena
  são os do mascote.
- **Clones (cena de subagente):** sai o blob de `_props_atras`. `desenhar(p, x0, y0, px, pose,
  com_clones=True)` chama `_clones(p, x0, y0, px, t)` antes de `_props_atras`, com `p`, `x0` e `y0` que
  `_props_atras` não recebe. Cada clone usa a pose de `quadro(Contexto("trabalhando", t + i * 0.37,
  t - 1, recursos={"extras": False, "ferramentas": False}))`, que dá `digitando`. O mini é pintado com
  `com_clones=False`, a **trava contra mini dentro de mini** (sessão com ferramenta `Agent` vira cena
  `clones`).
- **Uma fila só à esquerda**, com `MINI_ESPACO = 12` px entre minis. Vaga 0: borda direita em `x0 - 4`; cada
  vaga seguinte fica `14 * mpx + 12` px mais à esquerda. Os clones ocupam as vagas 0 e 1. As sessões
  começam na vaga 2 quando a cena é `clones`; senão, com a borda direita em `x0 - 11 * px - 4` (o lugar de
  hoje, que deixa espaço para globo, carimbo, copo). Mini que começaria em x < 0 não é pintado (com
  `tamanho_pixel` 12 cabem os 2 clones e nenhuma sessão, ou 1 sessão sem clones). Continua no máximo 3
  sessões. `desenho.caixas_dos_clones(x0, y0, px) -> list[tuple[float, float, float, float]]` dá as duas
  caixas para o app.
- O app calcula a pose antes (`pose = desenho.quadro(ctx)`) e passa `pose["cena"]` para
  `_desenhar_minis`. Os minis de sessão continuam herdando a cena da sessão (como hoje).
- `_meus_retangulos` ganha as caixas inteiras de todos os minis pintados (`self.caixas_minis`, preenchida no
  `paintEvent`, clones incluídos). Fica de fora, como já é hoje, o que outros acessórios desenham à esquerda
  da coluna -2 (copo, carimbo, globo): só anotar em ARQUITETURA, sem mudar.
- **Submenu "Mini claudinhos"** e chave nova `PADRAO["mini_onde"] = "padrao"`. Valores: `"padrao"`
  ("Esconder no espaço vazio e na barra", como hoje) e `"sempre"` ("Mostrar em todos os lugares").
  Valor fora da lista vale `"padrao"` (`carregar_config` só confere o tipo, então a conferência fica em
  `app.mini_onde(config) -> str`). A chave `mini` de Recursos continua ligando e desligando tudo.
- Com `"sempre"`: no `vazio`, `_pegada` soma as caixas dos minis em `caixas`; na barra (`dentro`), os balões
  deitados começam em `min(area.x() - 3 * px, esquerda_dos_minis - 6)` (**os balões vão para a esquerda dos
  minis; chamada minha**), `_pegada` (ramo `dentro`) e `largura_barra` de `_fotografar` somam a largura dos
  minis. Os clones da cena de subagente aparecem em qualquer modo (como hoje), agora cobertos por
  `_meus_retangulos`, mas não entram na pegada (duram 20 s).

- [ ] **Testes** (`tests/test_cenas.py`, com o `QImage` do teste de pintura):

```python
def test_mini_nao_desenha_clones():
    # pinta um mini com cena clones e com_clones=False: nenhum pixel à esquerda da coluna -1 do mini
    ...
def test_caixas_dos_clones_nao_se_sobrepoem_e_ficam_a_esquerda():
    caixas = desenho.caixas_dos_clones(328, 0, 6)
    (x1, _, w1, _), (x2, _, w2, _) = caixas
    assert x1 + w1 <= 328 - 4 and x2 + w2 + 12 <= x1 + 1e-9 and w1 == 14 * 3

def test_mini_onde_aceita_so_valores_conhecidos():
    import app
    assert app.mini_onde({"mini_onde": "sempre"}) == "sempre"
    assert app.mini_onde({"mini_onde": "xyz"}) == "padrao"
```

  (O primeiro: pintar em `QImage` transparente com `desenho.desenhar(p, 200, 10, 3, pose_clones,
  com_clones=False)` e conferir que a área x < 197 continua transparente.)
- [ ] Implementar; `config.example.json` (`"mini_onde": "padrao"` e a explicação no `_ajuda`).
- [ ] `previa.py`: a linha "clones (subagente)" já existe; regerar e conferir no Edge que são dois
  claudinhos digitando, separados e iguais ao grande.

### Tarefa 8: fechar a leva 1

- [ ] `.\.venv\Scripts\python -m pytest -q` passa; `previa.py` e `tiras.py` regerados e conferidos no Edge.
- [ ] `docs/ANIMACOES.md`: prioridade (seção 5 até o item 9) e linhas `impulso`, `pousando`, `freando`,
  `sentado`, `paraquedas`, `caindo`; parágrafo dos enfeites com `sentado`; poeira e minis em "Fora do
  mascote". `docs/ARQUITETURA.md`: `movimento.py` na figura e nas camadas, ciclo (poeira, queda), armadilha
  "menu aberto no topo". `README.md`: Recursos e Mini claudinhos. `CHANGELOG.md`, em `[Não lançado]`:
  "Adicionado (movimento)".
- [ ] Reiniciar o app (seção 3). Parar e avisar o coordenador do que conferir: poeira ao pousar e ao
  correr, derrapada, sentar com 40 s parado, paraquedas (topo, trocar de janela alta para baixa), queda
  (Tarefa 6), clones e submenu dos minis.

---

# Leva 2: reações ao PC (chave `pc`)

### Tarefa 9: bateria

**Arquivos:** `src/app.py` (`RECURSOS`, `_rotina`, `_contexto`), `config.example.json`, `src/avisos.py`,
`src/rotina.py`, `src/cenas.py`, `src/desenho.py`, `scripts/previa.py`, testes.

**Interfaces produzidas:**
- `RECURSOS["pc"] = "Reações ao PC (bateria, música, espiar)"`.
- `avisos.bateria() -> tuple[int, int, int] | None`: `(ACLineStatus, BatteryFlag, BatteryLifePercent)` de
  `GetSystemPowerStatus` (estrutura `SYSTEM_POWER_STATUS`: 4 `c_ubyte` + 2 `DWORD`), `None` se falhar.
- `rotina.BATERIA_FRACA = 20`, `rotina.Bateria` (dataclass): `tomada: bool | None = None`,
  `fraca: bool = False`, `passo(ac: int, flag: int, porcentagem: int) -> str` (`"carregou"` ou `""`).
- Leitura desconhecida: `flag == 255`, `flag & 128` (sem bateria), `ac` fora de (0, 1) ou `porcentagem >
  100` (255 = desconhecida). Desconhecida: `fraca = False`, `tomada = None` (a próxima boa vira linha de
  base de novo) e `""`.
- Primeira leitura boa: só linha de base, nunca `"carregou"`. **Chamada minha:** `fraca` vale já na primeira
  leitura (é um estado, não uma transição).
- `"carregou"` quando `tomada` era `False` e agora `ac == 1`. `fraca = ac == 0 and porcentagem <= 20`.
- App: `BATERIA_A_CADA = 10` s dentro de `_rotina`; `self.carregou_ts`. `Contexto.bateria_fraca: bool =
  False`, `Contexto.carregou_ts: float = 0.0`. `cenas.CARREGOU_POR = 4`.

- [ ] **Testes** em `tests/test_rotina.py`:

```python
def test_bateria_linha_de_base_fraca_e_carregou():
    b = rotina.Bateria()
    assert b.passo(1, 1, 100) == "" and not b.fraca            # base: não comemora
    assert b.passo(0, 0, 50) == "" and not b.fraca
    assert b.passo(0, 2, 20) == "" and b.fraca
    assert b.passo(1, 8, 20) == "carregou" and not b.fraca
    assert b.passo(1, 8, 25) == ""

def test_bateria_sem_bateria_ou_desconhecida_nunca_dispara():
    for leitura in ((1, 128, 255), (0, 255, 10), (255, 1, 10), (0, 1, 255)):
        b = rotina.Bateria()
        b.passo(0, 0, 10)
        assert b.passo(*leitura) == "" and not b.fraca
        assert b.passo(1, 1, 50) == ""                       # depois do desconhecido, é base de novo

def test_bateria_fraca_logo_na_primeira_leitura():
    b = rotina.Bateria()
    assert b.passo(0, 2, 15) == "" and b.fraca
```

  `tests/test_avisos.py`: `test_bateria_real_sem_erro` (devolve `None` ou três inteiros de 0 a 255).
- [ ] Implementar. Cenas: `carregou` depois das reações e antes de pronto (seção 5); `mole` no ocioso.
- [ ] Poses: `mole` = olhos fechados 1,5 s a cada 2,5 s, `dy = 0.5`, braços para baixo, `inclinar = -0.25`.
  `carregou` = como `comemorando`, medindo de `ctx.carregou_ts`, com prop `raio`: pixels AMARELO em
  (-1, -4), (-1.5, -3), (-2, -2), (-1, -2), (-1.5, -1), (-2, 0). Enfeite `pilha` (`cenas.enfeites`:
  `ctx.ligado("pc") and ctx.bateria_fraca`), em qualquer cena: contorno CINZA_CLARO nas colunas -2 a 0,
  linhas -3 a -2, polo em (0.5, -2.5) e 1 pixel ALERTA dentro, piscando a 1 Hz. Raio e pilha ficam dentro
  de `_meus_retangulos` (colunas a partir de -2, linhas a partir de -4).
- [ ] Teste de cena: `cena(C(t=10, desde=0, bateria_fraca=True)) == "mole"`;
  `cena(C("trabalhando", 12, 0, carregou_ts=10)) == "carregou"`; com `{"pc": False}` nenhum dos dois.
- [ ] `previa.py`: `("bateria fraca", C(t=T + 4, desde=T, bateria_fraca=True))`, `("carregou",
  C(t=T + 0.3, desde=T - 10, carregou_ts=T))`.

### Tarefa 10: espiar quando não há lugar (modo vazio)

**Arquivos:** `src/rotina.py` (`Vigia`), `src/app.py` (`tick`, `_decidir`, `_pegada`, `_itens_dos_baloes`,
`_reiniciar_vazio`, `_contexto`), `tests/test_rotina.py`.

**Interfaces:** `rotina.Vigia` ganha `espiando: bool = False`; `passo(atual_livre, achado, tem_barra=True)
-> str` devolve `"ir"`, `"barra"`, `"espiar"`, `"subir"` ou `""`. Regra:

```
na_barra:  quer = achado is not None;                            destino = "ir"
espiando:  quer = achado is not None or tem_barra or atual_livre; destino = "ir" se achado, "barra" se tem_barra, senão "subir"
senão:     quer = not atual_livre;                                destino = "ir" se achado, "barra" se tem_barra, senão "espiar"
seguidas conta como hoje (LEITURAS = 2); ao decidir: na_barra = destino == "barra", espiando = destino == "espiar"
```

O padrão `tem_barra=True` mantém o teste de hoje igual. Na barra ele **não** afunda: lá não dá para saber
se o lugar atual está livre (**chamada minha**).

- [ ] **Teste:**

```python
def test_vigia_espiar_e_subir():
    v = rotina.Vigia()
    assert [v.passo(False, None, tem_barra=False) for _ in range(2)] == ["", "espiar"] and v.espiando
    assert v.passo(False, None, tem_barra=False) == ""                       # continua espiando
    assert [v.passo(True, None, tem_barra=False) for _ in range(2)] == ["", "subir"] and not v.espiando
    v = rotina.Vigia(espiando=True)
    assert [v.passo(False, (5, 0), tem_barra=False) for _ in range(2)] == ["", "ir"] and not v.espiando
    v = rotina.Vigia(espiando=True)
    assert [v.passo(False, None, tem_barra=True) for _ in range(2)] == ["", "barra"] and v.na_barra
```

- [ ] `_decidir`: com `pc` ligado, sai o retorno cedo de "nem em cima nem na barra" e chama
  `passo(atual_livre, achado, tem_barra=na_barra is not None)`; com `pc` desligado, como hoje. `"espiar"`:
  guarda `self.pegada_espiar = self._pegada()` **antes** de esconder os balões; `"subir"`, `"ir"`, `"barra"`
  e `_reiniciar_vazio` apagam. `_pegada` devolve `self.pegada_espiar` enquanto existir: a pegada não
  encolhe com os balões escondidos, e ele não oscila.
- [ ] `tick`: `espiar = discreto(...) or (onde == "vazio" and self.vigia_vazio.espiando)`, sempre com
  `hover_desde is None and _arrasto is None`; alvo `ESPIAR_LINHAS * px` (5 linhas: sobra o topo da cabeça
  com os olhos, linhas 0 a 3). É o mesmo `self.espiar` do modo discreto.
- [ ] `_itens_dos_baloes`: no vazio espiando, fica só o que tem humor `"atencao"` (como no não perturbe).
- [ ] Ao vivo: modo vazio, cobrir a faixa de baixo e a barra com janelas (por exemplo, duas janelas do
  Explorer lado a lado na altura do mascote e a barra cheia de ícones): ele afunda, os balões comuns somem;
  mexer uma janela abre lugar e ele sobe e vai.

### Tarefa 11: Spotify

**Arquivos:** `src/avisos.py`, `src/app.py`, `src/cenas.py`, `src/desenho.py`, `scripts/previa.py`,
`tests/test_avisos.py`, `tests/test_cenas.py`.

- [ ] **Passo 1, medir antes de escrever o reconhecimento.** Script descartável no scratchpad que lista as
  janelas de `spotify.exe` (classe, visível, título **mascarado**: o título inteiro só se for
  "Spotify", "Spotify Premium" ou "Spotify Free"; senão só o tamanho e se tem " - "). Rodar com o usuário em
  quatro situações: tocando, pausado, tocando minimizado, tocando com a janela fechada (na bandeja). Se
  der, também um podcast. Anotar a tabela na seção 1 deste documento. Nada de nome de música no
  documento, no log ou na saída do teste.
- [ ] **Hipótese a confirmar:** pausado = "Spotify Premium" ou "Spotify Free" (ou "Spotify"); tocando =
  qualquer outro título não vazio da janela `Chrome_WidgetWin_1`. Não exigir `IsWindowVisible` (fechado na
  bandeja a janela pode ficar oculta). Se a medição contrariar, ajustar `TITULOS_PARADO` e a regra e
  registrar aqui.
- [ ] Interfaces: `avisos.TITULOS_PARADO = {"Spotify", "Spotify Premium", "Spotify Free"}`;
  `avisos.musica_nos_titulos(titulos: list[str]) -> bool` (pura, como `escolher_janela`);
  `avisos.spotify_tocando() -> bool`: `EnumWindows`, filtra classe `Chrome_WidgetWin_1` e título não vazio
  **antes** de `_exe_da_janela`, junta os títulos numa lista local e devolve só o bool. O título não sai da
  função.
- [ ] Testes: `musica_nos_titulos(["Spotify Premium"])` é `False`; `([""])`, `([])` `False`;
  `(["Artista - Faixa"])` `True`; `(["Spotify Free", "Artista - Faixa"])` `True`; e
  `test_spotify_real_sem_erro` (devolve bool).
- [ ] App: `SPOTIFY_A_CADA = 5` s em `_rotina` (2 ms por consulta, medido), `self.musica`.
  `Contexto.musica: bool = False`. `cenas.MUSICA_CICLO, MUSICA_DANCA = 30, 12`.
- [ ] Cenas (ocioso, seção 5): `mole` > `musica` (quando `t % 30 < 12`) > `dormindo`, que não acontece
  com música. Com não perturbe ele não dança (`ctx.musica and not ctx.nao_perturbe`).
- [ ] Enfeites: `fones_musica = ctx.ligado("pc") and ctx.musica and not ctx.nao_perturbe` (os fones do não
  perturbe têm precedência); `notas` igual. Desenho: fones de música com arco BRANCO e conchas VERDE de
  contorno ESCURO, nos mesmos lugares de `_fones` (os do não perturbe são arco CINZA e conchas VERMELHO).
  Notas em pixel (cabeça + haste de 2 pixels), duas, subindo da linha 0 à -3 em 1,6 s e sumindo, nas
  colunas -2 a 0: dentro de `_meus_retangulos`, porque a música pode tocar por horas e não pode pausar o
  vazio.
- [ ] Pose `musica`: dança mais lenta que a do duplo clique: `lado = alterna(1.5)`, `inclinar ±1`, olhos
  `feliz` e `fechado` trocando a cada 2 s, pernas `anda`, `dy = -0.5` a cada batida (`alterna(3)`).
- [ ] Teste de cena: `enfeites(C(t=55, desde=10, pode_sentar=True, musica=True), "musica")["sentado"]` é
  `False` (dança em pé); ocioso com `musica=True` em `t % 30 < 12` dá `"musica"`; em `t % 30 >= 12`, não;
  `desde` 500 s antes com música não dá `"dormindo"`; com `nao_perturbe=True`, não dança;
  `enfeites(C(musica=True), "x")["fones_musica"]` é `True` e, com `nao_perturbe=True`, `False`.
- [ ] `previa.py`: `("música", C(t=T + 1, desde=T - 100, musica=True))` (ajustar `t` para cair no ciclo) e
  `("fones de música", C("trabalhando", T + 2.06, T, musica=True))`.

### Tarefa 12: fechar a leva 2

- [ ] Testes, prévia e tiras (`musica`, `mole`, `carregou`).
- [ ] Docs: ANIMACOES (linhas `mole`, `carregou`, `musica`; enfeites `pilha`, `fones_musica`, `notas`;
  espiar no vazio), ARQUITETURA (bateria e Spotify em `avisos`; espiar em "Espaço vazio"), README
  (Recursos; Privacidade: "lê o título da janela do Spotify só para saber se há música; o nome não é guardado
  nem mostrado"), CHANGELOG "Adicionado (reações ao PC)", `config.example.json` (`"pc": true`).
- [ ] Reiniciar (seção 3). Conferir com o usuário: tirar o carregador com 20% ou menos (ou só ver a pilha se
  estiver baixa), pôr o carregador (comemora), dar play e pause no Spotify, espiar (Tarefa 10).

---

# Leva 3: bichinhos (chave `bichinhos`)

### Tarefa 13: borboleta

**Arquivos:** `src/bichinhos.py` (novo), `src/brincar.py` (novo), `src/app.py` (`RECURSOS`, herança,
`tick`, `paintEvent`, menu), `src/cenas.py`, `src/desenho.py`, `src/efeitos.py`, `config.example.json`,
`scripts/previa.py`, `tests/test_bichinhos.py`.

**Decisões:**
- `RECURSOS["bichinhos"] = "Bichinhos (borboleta e bolinha)"`.
- Trajetória em quadradinhos da grade do mascote (coluna, linha a partir do topo do corpo), presa à janela
  (há espaço à esquerda e acima). `bichinhos.BORBOLETA_DURA = 16.0`. Keyframes `(t, coluna, linha)`:
  `(0.0, -18, -17), (2.0, -12, -9), (4.0, -4, -13), (5.5, 3, -9), (7.0, 8, -6), (8.5, 11, -12),
  (10.0, 2, -15), (11.5, -8, -5), (13.0, -2, -2), (14.5, -11, -12), (16.0, -18, -18)`. Catmull-Rom uniforme
  entre keyframes (pontas repetidas), com tremido `coluna += 0.4 * sin(dt * 3.1)` e `linha += 0.6 *
  sin(dt * 7.0)`. Medido: cabe em colunas -19 a 13 e linhas -20 a 6, que cabem na janela com qualquer
  `tamanho_pixel` até 12.
- `bichinhos.borboleta(dt: float) -> tuple[float, float, bool, float] | None`: `(coluna, linha, asa_aberta,
  alfa)`, `None` fora de 0 a 16 s; asa aberta quando `int(dt * 8) % 2 == 0`; `alfa = min(1, dt / 0.8,
  (16 - dt) / 1.0)`.
- Alcance para pegar (`cenas`): coluna de -4 a 15 e linha de -9 a 0. Dá duas tentativas (5,44 a 7,74 s e
  12,38 a 13,44 s).
- Rara: `bichinhos.sortear_borboleta(agora, ultima, hora, sorteio) -> bool` = `7 <= hora < 18 and agora -
  ultima >= BORBOLETA_INTERVALO and sorteio < BORBOLETA_CHANCE`, com `BORBOLETA_INTERVALO = 2400` (40 min),
  `BORBOLETA_CHANCE = 0.05` e consulta a cada `BORBOLETA_CHECA = 60` s (em média uma por hora no máximo).
  `ultima` começa na hora em que o app abriu.
- O app só sorteia com `bichinhos` ligado, estado ocioso, parado (sem andar, voo, pulo nem bola), fora da
  barra (`modo != "dentro"`) e sem espiar. Menu **Brincar > Soltar uma borboleta**: solta na hora (sem
  sorteio nem horário), desabilitado na barra, espiando ou com ele em movimento (`andando`, `pulo` ou
  `voo`). Sem isso, no rodapé o `_andar` retornaria cedo com `andando=True` e ele ficaria 16 s marchando
  no lugar.
- Enquanto ela voa, `_andar` retorna cedo (sem passeio). Se a janela mudar de lugar (arrasto, decisão do
  topo, voo) ou ele entrar na barra, a borboleta acaba na hora (**chamada minha**: sem animação de saída).
- `Contexto.borboleta: tuple | None = None`, `(coluna, linha)`. `cenas`: `pegando` no topo do ocioso,
  quando ao alcance. Pose `pegando`: braços `esq_cima` e `dir_cima`, olhos `arregalado`,
  `dy = -abs(sin(t * π * 2.2)) * 3`. Em `quadro`, com `ctx.borboleta`, nas cenas `respirando`, `olhar`,
  `sentado`, `acenando`, `carinho`, `mole`, `pegando`, o olhar vai para ela (sinal de `coluna - 6.5` e
  `linha - 2.5`, zona morta de 2) e tem prioridade sobre o mouse.
- Pintura `efeitos.borboleta(p, x0, y0, px, estado)`, com a mesma origem da grade de `desenho.desenhar`
  (linha 0 em `y0 + FOLGA * px`) e meio pixel de grade por quadradinho: corpo ESCURO 1x2; asa aberta 2x2
  ROSA de cada lado com um ponto AMARELO; asa fechada 1x2. Pintada depois do mascote e antes dos balões.
- `_efeito_vivo` passa a contar a borboleta.

- [ ] **Testes** (`tests/test_bichinhos.py`):

```python
def test_borboleta_cabe_na_janela_e_nao_pula():
    pontos = [bichinhos.borboleta(k * 0.02) for k in range(800)]
    assert all(-19 <= c <= 13 and -20 <= l <= 6 for c, l, _, _ in pontos)
    for k in range(199):
        a, b = bichinhos.borboleta(k * 0.08), bichinhos.borboleta(k * 0.08 + 0.08)
        assert math.dist(a[:2], b[:2]) < 1.5
    assert bichinhos.borboleta(-0.1) is None and bichinhos.borboleta(16.0) is None
    assert bichinhos.borboleta(0.0)[3] == 0 and bichinhos.borboleta(8.0)[3] == 1

def test_borboleta_passa_ao_alcance_duas_vezes():
    perto = [k * 0.02 for k in range(800) if cenas.ao_alcance(bichinhos.borboleta(k * 0.02)[:2])]
    assert any(5.4 <= t <= 7.8 for t in perto) and any(12.3 <= t <= 13.5 for t in perto)

def test_borboleta_e_rara():
    assert bichinhos.sortear_borboleta(5000, 0, 10, 0.01)
    assert not bichinhos.sortear_borboleta(5000, 0, 10, 0.5)
    assert not bichinhos.sortear_borboleta(1000, 0, 10, 0.01)          # menos de 40 min
    assert not bichinhos.sortear_borboleta(5000, 0, 20, 0.01)          # de noite
```

  `cenas.ao_alcance(posicao) -> bool` é a regra de alcance acima. Em `test_cenas.py`:
  `cena(C(t=10, desde=0, borboleta=(5, -7))) == "pegando"`; `(-15, -15)` não; com `{"bichinhos": False}`
  não.
- [ ] Implementar `bichinhos.py` e o mixin `Brincar` (`_soltar_borboleta()`, `_passo_borboleta(agora)`,
  `_encerrar_borboleta()`, `_desenhar_bichos(p, area, agora)`), `class Mascote(Movimento, Brincar,
  QWidget)`, submenu Brincar em `_preencher_menu` depois de "Placar de hoje".
- [ ] `previa.py`: `("pegando a borboleta", C(t=T + 6, desde=T - 50, borboleta=(5, -7)))`, pintando também
  `efeitos.borboleta` nessa célula; `tiras.py`: a trajetória inteira em pontos sobre uma célula e 8 quadros.

### Tarefa 14: bolinha

**Arquivos:** `src/bichinhos.py`, `src/brincar.py`, `src/movimento.py` (`_acompanhar_chao`, `_andar`),
`src/cenas.py`, `src/desenho.py`, `src/efeitos.py`, `src/app.py` (`_contexto`, menu, `_tela_cheia`,
`mousePressEvent`), `scripts/previa.py`, `tests/test_bichinhos.py`, `tests/test_cenas.py`.

**Decisão: bola só para a esquerda, na própria janela** (**chamada minha**). Não abre janela nova (sem
risco de foco, ordem de janelas, DPI nem tela cheia). À esquerda há 328 px com `tamanho_pixel` 6 e 244
px com 12, e o chute medido anda 130 a 180 px. A bola vive **em coordenadas de tela** (ela não pode andar
junto quando ele corre) e é pintada em `posição - self.pos()`. Ela quica entre uma parede na borda esquerda
da janela (ou da tela, ou da janela do topo, a que estiver mais à direita) e outra no pé esquerdo dele:
nunca passa por trás dele para o lado de 8 px.

**Constantes (`bichinhos`):** `BOLA_LADO = 3` quadradinhos (lado em px = `3 * px`); `BOLA_CHUTES = 3`;
`BOLA_CHUTE_VX = (-300, -240)` (sorteado); `BOLA_CHUTE_VY = -600`; `CHUTE_PREPARO = 0.15` s;
`ALCANCE_CHUTE = 3` px; `BOLA_SOME = 0.6` s; `BOLA_MAXIMO = 25` s; `BOLA_SUBPASSOS = 5` de 0,016 s por
`tick` de 80 ms (dá o mesmo resultado da simulação de 16 ms da seção 1). Começa caindo: `x = pe_esq - 120 -
lado`, `y = piso - 150`, `vx = -60`, `vy = 0`. `cenas.CHUTE_POR = 0.35`.

**Interfaces produzidas:**
- `bichinhos.Bola` (dataclass): `voo: rotina.Voo`, `lado: float`, `inicio: float`, `fase: str = "no_ar"`
  (`no_ar`, `parada`, `preparo`, `sumindo`, `fim`), `chutes: int = 0`, `desde: float = 0.0`.
- `bichinhos.nova_bola(agora, pe_esq, piso, px) -> Bola`.
- `bichinhos.passo_bola(bola, agora, pe_esq, piso, esquerda, sorteio) -> str`: devolve `"quicou"`,
  `"parou"`, `"preparou"`, `"chutou"`, `"sumiu"` ou `""`. `pe_esq` = x de tela da coluna 2 do corpo dele;
  `piso` = y de tela do topo da bola no chão (`self.y() + self.height() - lado`); `esquerda` = limite
  esquerdo de tela da bola. `no_ar`: `BOLA_SUBPASSOS` de `rotina.passo_voo(voo, 0.016, esquerda,
  pe_esq - lado, piso - 400, piso)`; no `"pousou"`: `parada`, ou `sumindo` se já tem `BOLA_CHUTES`.
  `parada` e `pe_esq - (voo.x + lado) <= ALCANCE_CHUTE`: `preparo`. `preparo` depois de `CHUTE_PREPARO`:
  `vx` entre os dois valores pelo `sorteio`, `vy = BOLA_CHUTE_VY`, `chutes += 1`, `no_ar`. Passou de
  `BOLA_MAXIMO`: `sumindo`. `sumindo` depois de `BOLA_SOME`: `fim`.
- `bichinhos.alvo_da_bola(bola, deslocamento_pe: float) -> float | None`: x da **janela** que encosta o pé
  dele na bola (`voo.x + lado + ALCANCE_CHUTE / 2 - deslocamento_pe`), `None` em `sumindo` e `fim`.
- `self.perseguir: float | None`, **o único alvo de perseguição**. `_acompanhar_chao` confere primeiro,
  antes até do `modo == "livre"`: com `perseguir`, sem voo e sem arrasto, `rotina.passo_corrida` até ele
  (com freada e poeira), e retorna. `_andar` retorna cedo com `perseguir` ou borboleta.
- `Contexto.brincando: bool = False`, `Contexto.chute_ts: float = 0.0`, `Contexto.olhar_bicho: tuple |
  None = None`. Olhos: `rotina.olhar_para(dx, dy, alcance=float("inf"))` (parâmetro novo, padrão
  `OLHA_O_MOUSE_ATE`) do centro do mascote até a bola, aplicado como o olhar da borboleta.

**Fluxo no mixin `Brincar`:** `_jogar_bola()` (menu **Brincar > Jogar a bolinha**, desabilitado na barra
ou com `bichinhos` desligado); `_passo_bola(agora)` no `tick`, antes de `_andar` e `_acompanhar_chao`:
chama `passo_bola`, atualiza `self.perseguir` e `self.chute_ts` (no `"preparou"`); poeira `pouso` onde a bola
some. No `"sumiu"`: `bola = None`, `perseguir = None` e, fora de `vazio` e `topo`, `self.alvo_x,
self.andando = self.casa.x(), True` (volta para casa andando; no vazio e no topo o `_acompanhar_chao` já
leva). `_encerrar_bola()` em: arrasto (`mousePressEvent`), arremesso, entrar na barra, `_tela_cheia`
escondendo, estado `atencao`, chave desligada. `_efeito_vivo` conta a bola.

**Cenas e poses:** `chutando` (caso 6): `pernas = "chute"` (perna da coluna 3 vai `dx = +0.5` e sobe uma
linha nos primeiros 0,15 s, depois `dx = -1.5`), braços `esq_cima` e `dir_baixo`, `inclinar = -0.5`,
`olhar = (-1, 1)`. `brincando` (caso 9): `dy = -0.5` alternando a 4 Hz, olhar na bola. Correndo atrás
dela é o `andando`/`freando` de sempre. Bola em `efeitos.bola(p, x, y, lado, alfa)`: quadrado de 3x3
quadradinhos BRANCO com os cantos cortados e 2 pontos ESCURO; no `sumindo`, alfa cai até 0.

- [ ] **Testes** (`tests/test_bichinhos.py`), com um mascote de mentira que anda com
  `rotina.passo_corrida` até `alvo_da_bola` a cada 0,08 s:

```python
def test_bola_fica_entre_a_borda_e_o_pe():
    # simula até "sumiu"; a cada tick: esquerda <= bola.voo.x e bola.voo.x + bola.lado <= pe_esq + 1e-6
    ...
def test_bola_tem_tres_chutes_de_100_a_220_px_e_acaba():
    # chutes == 3; cada chute anda entre 100 e 220 px; termina em menos de BOLA_MAXIMO + BOLA_SOME
    ...
def test_bola_desiste_se_ele_nao_chega():
    # pe parado longe: em BOLA_MAXIMO vira "sumindo" e depois "fim"
    ...
```

  Em `test_cenas.py`: `cena(C(t=10.2, chute_ts=10, brincando=True)) == "chutando"`; `cena(C(t=11, brincando=
  True)) == "brincando"`; `cena(C(t=11, brincando=True, andando=True)) == "andando"`; com
  `{"bichinhos": False}`, nenhum dos dois. Acrescentar `brincando`, `chute_ts`, `borboleta` ao laço do teste
  que pinta tudo.
- [ ] Implementar; `previa.py`: `("chutando", C(t=T + 0.2, chute_ts=T, brincando=True))`,
  `("brincando", C(t=T, brincando=True, olhar_bicho=(-1, 1)))`; `tiras.py`: um jogo simulado (12 quadros).
- [ ] Ao vivo: Brincar > Jogar a bolinha nos modos rodapé, vazio e topo; arrastar no meio encerra;
  na barra o item fica desabilitado.

### Tarefa 15: fechar a leva 3 e o conjunto

- [ ] Testes, prévia e tiras.
- [ ] Docs: ANIMACOES (prioridade completa da seção 5, linhas `pegando`, `chutando`, `brincando`;
  borboleta e bola em "Fora do mascote"), ARQUITETURA (`bichinhos.py`, `brincar.py`, o alvo único de
  perseguição, a bola presa à esquerda e por quê), README (Mouse e menu: Brincar), CHANGELOG
  "Adicionado (bichinhos)", `config.example.json` (`"bichinhos": true`), `docs/PLANO-IDEIAS.md` (uma seção
  "Animações vivas (29/11/2026)" com os 11 itens e status).
- [ ] Conferir a ficha do catálogo (no Manual CastroLabs)
  e, se ela lista recursos, acrescentar os três pacotes.
- [ ] Revisão independente antes de entregar (regra global): pedir a um agente mais capaz, ou ao Codex só
  leitura, para revisar o que mudou **desde a linha de base da Tarefa 0** (`claudinho-antes.diff`), não o
  diff inteiro, que inclui trabalho anterior sem commit.
- [ ] Reiniciar (seção 3) e avisar o coordenador. **Sem commit.**

---

## 7. Chamadas minhas para o usuário conferir

1. **Bola só para a esquerda, na mesma janela** (em vez de janelinha própria): mais simples e sem risco de
   foco; o custo é que ele sempre chuta para a esquerda e volta para a direita.
2. **Sentar é postura**, não só cena: depois de 40 s parado ele faz os gestos sentado e cochila sentado.
3. **Corre até o fim e derrapa** nos últimos 30 px (antes andava os últimos 220 px). A freada só vem depois
   de correr.
4. **Paraquedas = o guarda-chuva** segurado com os dois braços, em descidas de mais de 120 px, de 1 a 3 s.
   A queda (perder o chão) é sem guarda-chuva, de propósito: é um tombo, com susto de 0,3 s.
5. **Bateria fraca vale já na primeira leitura**; só a comemoração do carregador espera a linha de base.
6. **Música:** dança 12 s a cada 30 s, não dorme com música, e não dança com não perturbe. Fones verdes
   e notas.
7. **Espiar não acontece dentro da barra** e congela a pegada para não oscilar.
8. **Borboleta:** só das 7h às 18h, no máximo uma a cada 40 min (média de uma por hora), e acaba na hora se
   ele precisar se mexer.
9. **Minis em "mostrar sempre" na barra:** os balões deitados passam para a esquerda dos minis.
10. **Programa maximizado na frente conta como "sem chão"** no modo topo: clicar no VS Code ou no
    navegador maximizado faz ele levar o tombo até o rodapé. A alternativa seria cair só quando a janela
    fecha ou minimiza, o que exige guardar o hwnd da janela de baixo.
11. **Módulos novos:** `movimento.py` e `brincar.py` (mixins do `Mascote`) e `bichinhos.py` (puro). Na
    Tarefa 0, cinco métodos de movimento saem do `app.py` sem mudar nada.

## 8. Em aberto

- **Títulos do Spotify** (Tarefa 11, passo 1): a única leitura desta sessão não diz se estava tocando.
  Precisa do usuário dar play e pause durante a medição.
- **Bateria ao vivo:** esta máquina está na tomada com 100%; ver o "mole" depende de usar na bateria até 20%.
- **Menu aberto e `janela_da_frente`:** não medido; a proteção da Tarefa 6 vale nos dois casos.
- Nenhuma decisão bloqueia o começo da leva 1.
