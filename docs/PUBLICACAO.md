# TODO: preparar o claudinho para publicação

Hoje o claudinho é **pessoal**: depende do `telegram-api` local, de caminhos como `C:\Python313` e
`c:\xampp\htdocs`, é só Windows e usa um personagem que lembra o Clawd (marca da Anthropic).
Para virar projeto público, precisa das fases abaixo. Levantado em 03/11/2026.

## Fase 0: decidir o posicionamento (antes de tudo)

Existe um concorrente maduro: **[Clawd on Desk](https://github.com/rullerzhou-afk/clawd-on-desk)**
(Electron, AGPL-3.0, Windows/macOS/Linux, ~30 agentes: Claude Code, Codex, Copilot, Gemini, Cursor...).
Ele já tem várias sessões, um painel, aprovar permissões por balão, atalho ou Telegram/Slack, modo mini
espiando da borda, temas, 7 idiomas e instaladores. Também usa o Clawd ("unofficial fan project").

Outros projetos parecidos não concorrem diretamente: [pet-clawd](https://github.com/advaitpaliwal/pet-clawd)
(Mac, chat com o pet, não lê sessões), [clawd-pet](https://github.com/abderrahimghazali/clawd-pet)
(galeria de SVGs) e [clawd-desktop](https://github.com/Adriyache32/clawd-desktop) (Linux/GTK).

- [x] **Decidido em 03/11/2026: caminho A.** O usuário achou o nosso mais bonito e refinado; vamos publicar
      e divulgar com vídeo. O personagem original precisa ser tão carismático quanto o atual (é o trabalho
      criativo principal da publicação).
- Caminhos que foram considerados:
  - **A. Alternativa leve:** Python puro (~2 mil linhas contra um app Electron), PT-BR primeiro,
    fácil de mexer (mapa de animações, `falar.py` para qualquer script), personagem original.
  - **B. Contribuir no Clawd on Desk:** levar o que temos de diferente (cena por ferramenta, recados de
    scripts, título e tempo no balão, tradução pt-BR se faltar) e manter o claudinho pessoal.
  - **C. Continuar só pessoal:** ele já resolve o problema; zero custo de manutenção pública.
- [ ] Ver se o Clawd on Desk tem pt-BR e como ele aceita contribuições.

## Fase 1: generalizar

- [ ] **Notificações plugáveis** no lugar do `telegram-api` pessoal: comando externo com `{texto}`,
      webhook HTTP (Discord, Slack, ntfy.sh) e Telegram nativo com token em variável de ambiente.
- [ ] **Config do usuário fora do repositório:** `%APPDATA%\<nome>\config.json` criado na primeira
      execução; no repositório só um `config.example.json`, sem caminhos pessoais.
- [ ] **`instalar_hooks`** sem `C:\Python313` fixo: usar o Python que roda o instalador e testar com
      espaços no caminho.
- [ ] **Personagem original + skins:** pasta `skins/` com mapa de pixels, cores e acessórios por skin;
      a skin parecida com o Clawd fica só local (`.gitignore`), nunca no repositório.
- [ ] **Nome do projeto** sem "Claude" ou "Clawd".
- [ ] **Plataforma:** declarar "só Windows" ou criar a camada `plataforma/` (windows, macos, linux) para
      tela cheia, ociosidade, foco de janela, som e início automático.
- [ ] **Foco de janela genérico:** VS Code, Cursor, Windows Terminal, JetBrains (lista configurável).
- [ ] **Idioma:** decidir entre PT-BR com README em inglês ou textos traduzíveis.
- [ ] (Depois) outros agentes além do Claude Code, por um endpoint ou arquivo genérico (o `falar.py`
      já é meio caminho).

## Fase 2: estrutura de pastas e empacotamento

- [x] Pastas `src/`, `scripts/` e `assets/` e pytest pelo `pyproject.toml` (05/11/2026, Padrão CastroLabs v1.0).
- [ ] Pacote `src/<nome>/` com `nucleo/` (sessoes, cenas), `desenho/` (desenho, efeitos, skins),
      `plataforma/`, `notificadores/`, `app.py`; ferramentas (`previa`, `instalar_hooks`) continuam em `scripts/`.
- [ ] `pyproject.toml` com versão única e comandos: `<nome>` (app), `<nome>-falar`, `<nome>-hooks install/remove`.
- [ ] Instalação por `pipx install` e um `.exe` (PyInstaller) nos releases.
- [ ] Manter `hook.py` e `falar.py` só com biblioteca padrão (regra de ouro do desempenho).

## Fase 3: documentação pública

- [ ] README público: GIF de demonstração, instalação em 3 passos, o que ele faz e o que não faz.
- [ ] **PRIVACIDADE.md:** o que é lido (estado das sessões, título do transcript, resumo da resposta)
      e o que pode sair do computador (só os notificadores que a pessoa ligar).
- [ ] Seção "Como foi feito" no README: desenvolvido com o Claude Code, o que foi decisão e revisão humana
      (os commits não levam trailer de IA; os 7 primeiros levam e ficam como estão).
- [ ] CLAUDE.md para quem contribui com IA: camadas, regras do hook, receita de cena.
- [ ] Atualizar ARQUITETURA e ANIMACOES para a nova estrutura.

## Fase 4: governança (padrão próprio de projeto open source, não o modelo Cooperacre)

- [ ] LICENSE (MIT ou GPL-3.0; decidir).
- [ ] CONTRIBUTING.md: um assunto por PR, testes e pyflakes passando, `previa.py` + mapa de animações
      atualizados quando mexer em cena, CHANGELOG, arte própria ou com licença compatível, nada de marca
      de terceiros, hook sem rede e sem dependência.
- [ ] CODE_OF_CONDUCT.md, SECURITY.md (o hook roda a cada ferramenta: como reportar falha).
- [ ] Templates de issue e de PR; CODEOWNERS.
- [ ] CI no GitHub Actions: pytest + pyflakes em `windows-latest` (e nos outros sistemas, se houver).
- [ ] Proteger a branch `main`; releases com tag e CHANGELOG.
- [ ] Aviso de não afiliação com a Anthropic.

## Fase 5: lançamento

- [ ] Repositório público na conta LukystarWar, release v1.0.0.
- [ ] Divulgar como "feito para o Claude Code"; opcional: e-mail para a Anthropic mostrando o projeto.

## Pendências do uso pessoal

- [ ] Testar tela cheia (vídeo em F11).
- [ ] Ver o Telegram agrupado numa ausência real de 15 min.
- [ ] Decidir se liga "Iniciar com o Windows".
- [ ] Acompanhar o PR #13 do Pestinha.
