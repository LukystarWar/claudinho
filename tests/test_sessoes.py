import json

import sessoes


def gravar(pasta, sid, estado, ts, **extra):
    (pasta / f"{sid}.json").write_text(json.dumps({"estado": estado, "ts": ts, "projeto": sid, **extra}),
                                       encoding="utf-8")


def test_le_ignora_lixo_e_expira(tmp_path):
    agora = 100_000.0
    gravar(tmp_path, "ok", "pronto", agora - 10)
    gravar(tmp_path, "velho", "pronto", agora - sessoes.EXPIRA - 1)
    gravar(tmp_path, "estranho", "dancando", agora)
    (tmp_path / "quebrado.json").write_text("{nao", encoding="utf-8")
    (tmp_path / "lista.json").write_text("[1]", encoding="utf-8")
    (tmp_path / ".s1.99.tmp").write_text("{}", encoding="utf-8")
    assert [s.id for s in sessoes.ler_sessoes(tmp_path, agora)] == ["ok"]


def test_trabalhando_sem_evento_vira_parado(tmp_path):
    agora = 100_000.0
    gravar(tmp_path, "s", "trabalhando", agora - sessoes.PARADO - 1)
    [s] = sessoes.ler_sessoes(tmp_path, agora)
    assert s.estado == "parado"
    assert sessoes.estado_geral([s], set()) == "ocioso"


def test_prioridade_e_vistos(tmp_path):
    agora = 100_000.0
    gravar(tmp_path, "a", "trabalhando", agora - 5)
    gravar(tmp_path, "b", "pronto", agora - 4)
    gravar(tmp_path, "c", "atencao", agora - 30, ferramenta="Bash")
    lista = sessoes.ler_sessoes(tmp_path, agora)
    assert sessoes.estado_geral(lista, set()) == "atencao"
    assert [s.id for s in sessoes.pendentes(lista, set())] == ["c", "b"]       # atenção primeiro
    vistos = {s.chave for s in lista if s.id == "c"}
    assert sessoes.estado_geral(lista, vistos) == "pronto"
    vistos |= {s.chave for s in lista if s.id == "b"}
    assert sessoes.estado_geral(lista, vistos) == "trabalhando"


def test_evento_novo_volta_a_avisar(tmp_path):
    gravar(tmp_path, "s", "pronto", 10.0)
    [antes] = sessoes.ler_sessoes(tmp_path, 20.0)
    conhecidos = {antes.chave}
    assert sessoes.novos_alertas([antes], conhecidos) == []
    gravar(tmp_path, "s", "pronto", 15.0)                      # terminou outra tarefa
    [depois] = sessoes.ler_sessoes(tmp_path, 20.0)
    assert sessoes.novos_alertas([depois], conhecidos) == [depois]
    assert sessoes.pendentes([depois], conhecidos) == [depois]


def test_frases():
    s = sessoes.Sessao("x", "atencao", "", "contabil", "AskUserQuestion", 1.0)
    assert sessoes.frase(s) == "contabil: tem uma pergunta"
    assert sessoes.frase(s.__class__("x", "atencao", "", "contabil", "Bash", 1.0)) == "contabil: pede permissão (Bash)"
    assert sessoes.frase(s.__class__("x", "pronto", "", "contabil", "", 1.0)) == "contabil: pronto ✓"


def test_titulo_prioridade_e_falhas(tmp_path):
    t = tmp_path / "t.jsonl"
    linhas = [{"type": "user", "message": {"content": "<system-reminder>x</system-reminder>"}},
              {"type": "user", "message": {"content": [{"type": "text", "text": "Arruma o   relatório"}]}},
              "quebrada {", {"type": "ai-title", "aiTitle": "Relatório de vendas"}]
    t.write_text("\n".join(l if isinstance(l, str) else json.dumps(l) for l in linhas), encoding="utf-8")
    assert sessoes.titulo(t) == "Relatório de vendas"
    with t.open("a", encoding="utf-8") as f:
        f.write("\n" + json.dumps({"type": "custom-title", "customTitle": "Meu nome"}))
    assert sessoes.titulo(t) == "Meu nome"
    t.write_text(json.dumps(linhas[1]), encoding="utf-8")
    assert sessoes.titulo(t) == "Arruma o relatório"
    t.write_text(json.dumps({"type": "ai-title", "aiTitle": "x" * 100}), encoding="utf-8")
    assert len(sessoes.titulo(t)) == sessoes.TAMANHO_TITULO
    assert sessoes.titulo(tmp_path / "nao-existe.jsonl") == "" and sessoes.titulo("") == ""


def test_telegram_agrupado():
    s = lambda sid, ts: sessoes.Sessao(sid, "pronto", "", sid, "", ts)
    itens = [s("a", 950.0), s("b", 990.0), s("velho", 50.0)]
    args = dict(ausente_seg=900, intervalo_seg=600)
    assert sessoes.para_telegram(itens, set(), 300, 1000.0, 0, **args) == []          # ainda perto
    enviar = sessoes.para_telegram(itens, set(), 920, 1000.0, 0, **args)
    assert [i.id for i in enviar] == ["a", "b"]                                     # o antigo não entra
    enviados = {i.chave for i in enviar}
    novo = itens + [s("c", 1100.0)]
    assert sessoes.para_telegram(novo, enviados, 1100, 1200.0, 1000.0, **args) == []  # intervalo de 10 min
    assert [i.id for i in sessoes.para_telegram(novo, enviados, 900, 1700.0, 1000.0, **args)] == ["c"]


def test_mensagem_do_telegram_em_blocos():
    pronto = sessoes.Sessao("a", "pronto", "", "loja", "", 730.0, inicio=10.0,
                            resumo="Fiz as **22 roupas** em `roupas.py`. " + "palavra " * 40)
    permissao = sessoes.Sessao("b", "atencao", "", "site", "Bash", 800.0, detalhe="git  status")
    pergunta = sessoes.Sessao("c", "atencao", "", "app", "AskUserQuestion", 800.0, detalhe="x")
    recado = sessoes.Recado("r", "build  terminou", "info", 800.0, 900.0)
    titulos = {"a": "Armário"}
    texto = sessoes.mensagem_telegram([permissao, pronto, pergunta, recado], lambda s: titulos.get(s.id, ""))
    cabecalho, b, a, c, r = texto.split("\n\n")
    assert cabecalho == "🤖 claudinho"
    assert b == "🔔 **site** · pede permissão (Bash)\n> quer rodar: git status"
    linha, titulo, resumo = a.split("\n")
    assert (linha, titulo) == ("✅ **loja** · pronto em 12 min", "Armário")
    assert resumo.startswith("> Fiz as 22 roupas em roupas.py.") and resumo.endswith("palavra…")
    assert len(resumo) <= sessoes.RESUMO_NO_TELEGRAM + 2
    assert c == "🔔 **app** · tem uma pergunta"
    assert r == "💬 build terminou"
    curinga = sessoes.Sessao("d", "atencao", "", "site", "Bash", 800.0, detalhe="ls src/**/*.py")
    assert "> quer rodar: `ls src/**/*.py`" in sessoes.mensagem_telegram([curinga], lambda s: "")
    sem_tempo = sessoes.mensagem_telegram([pronto], lambda s: "", com_tempo=False)
    assert "✅ **loja** · pronto\n> " in sem_tempo


def test_frase_com_titulo_e_tempo():
    s = sessoes.Sessao("x", "trabalhando", "", "contabil", "", 100.0, inicio=10.0)
    assert sessoes.frase(s, "Conferência", agora=250.0) == "contabil · Conferência  ⋯ 4 min"
    assert sessoes.frase(s, com_tempo=False) == "contabil  ⋯ trabalhando"
    pronto = sessoes.Sessao("x", "pronto", "", "contabil", "", 4000.0, inicio=10.0)
    assert sessoes.frase(pronto) == "contabil: pronto em 1 h 06 ✓"


def test_partes_do_balao():
    s = sessoes.Sessao("x", "trabalhando", "", "contabil", "", 100.0, inicio=10.0)
    assert sessoes.partes_balao(s, "Conferência", agora=250.0) == ("contabil · Conferência", "4 min")
    assert sessoes.partes_balao(s, com_tempo=False) == ("contabil", "trabalhando")
    pronto = sessoes.Sessao("x", "pronto", "", "contabil", "", 4000.0, inicio=10.0)
    assert sessoes.partes_balao(pronto) == ("contabil", "pronto · 1 h 06")
    assert sessoes.partes_balao(sessoes.Sessao("x", "atencao", "", "contabil", "Bash", 1.0)) == ("contabil", "permissão: Bash")
    assert sessoes.partes_balao(sessoes.Sessao("x", "atencao", "", "contabil", "AskUserQuestion", 1.0))[1] == "pergunta"


def test_uso_de_contexto_pela_ultima_resposta(tmp_path):
    t = tmp_path / "t.jsonl"
    uso = lambda n, modelo="claude-opus-5-5": json.dumps({"type": "assistant", "message": {
        "model": modelo, "usage": {"input_tokens": 2, "cache_read_input_tokens": n, "cache_creation_input_tokens": 98}}})
    t.write_text("\n".join([uso(1000), uso(399_900), json.dumps({"type": "user", "message": {}}), "{quebrada"]),
                 encoding="utf-8")
    assert sessoes.uso_contexto(t) == (400_000, 0.4)
    assert sessoes.uso_contexto(t, configurado=200_000) == (400_000, 1.0)
    t.write_text(uso(49_900, "claude-haiku-5-5"), encoding="utf-8")
    assert sessoes.uso_contexto(t) == (50_000, 0.25)
    assert sessoes.uso_contexto(tmp_path / "nao-existe.jsonl") is None


def test_historico_e_placar(tmp_path):
    h = tmp_path / "historico.jsonl"
    linhas = [{"ts": 100.0, "inicio": 40.0, "projeto": "a"}, {"ts": 5000.0, "inicio": 4000.0, "projeto": "b"},
              {"ts": 6000.0, "inicio": 0, "projeto": "c"}]
    h.write_text("\n".join(json.dumps(l) for l in linhas) + "\nlixo\n", encoding="utf-8")
    hist = sessoes.ler_historico(h)
    assert [i["projeto"] for i in hist] == ["c", "b", "a"]
    assert sessoes.placar(hist, 1000.0) == (2, 1000.0)
    assert sessoes.frase_placar(2, 1000.0) == "hoje: 2 tarefas, 16 min de Claude"
    assert sessoes.frase_placar(0, 0) == "hoje ainda não teve tarefa concluída"
    assert sessoes.ler_historico(tmp_path / "nada.jsonl") == []


def test_le_campos_novos_da_sessao(tmp_path):
    (tmp_path / "s.json").write_text(json.dumps({
        "estado": "atencao", "ts": 100.0, "projeto": "p", "reacao": "commit", "reacao_ts": 99.0,
        "modo": "plan", "detalhe": "git push", "tarefas": [2, 5]}), encoding="utf-8")
    s = sessoes.ler_sessoes(tmp_path, agora=110.0)[0]
    assert (s.reacao, s.reacao_ts, s.modo, s.detalhe, s.tarefas) == ("commit", 99.0, "plan", "git push", (2, 5))


def test_resumo_sem_simbolos_de_markdown():
    bruto = "Corrigi o `app.py`. Fica assim: > ✓ **code** · pronto. - **Balão:** ver [o teste](t.py) de __init__"
    assert sessoes.sem_marcacao(bruto) == ("Corrigi o app.py. Fica assim: ✓ code · pronto. "
                                           "Balão: ver o teste de __init__")
    assert sessoes.sem_marcacao("## Pronto: 3 - 1 > 0") == "Pronto: 3 - 1 > 0"


def test_detalhes_em_blocos():
    s = sessoes.Sessao("x", "pronto", "", "code", "", 70.0, inicio=10.0, resumo="Feito.")
    linhas = sessoes.detalhes(s, "Título", uso=(50000, 0.25))
    assert [(t.estilo, str(t)) for t in linhas] == [
        ("titulo", "Título"), ("corpo", "Feito."), ("rodape", "levou 1 min · contexto: 50 mil (25%)")]


def test_balao_recolhido():
    s = sessoes.Sessao("x", "trabalhando", "", "code", "Bash", 1.0, inicio=10.0)
    assert sessoes.partes_compactas(s, "Conferência de razão", agora=250.0) == ("code", "4 min")
    repetido = sessoes.partes_compactas(s, "Conferência de razão", agora=250.0, repetido=True)
    assert repetido[0] == "code · Conferência d…"
    permissao = sessoes.Sessao("x", "atencao", "", "code", "Bash", 1.0)
    assert sessoes.partes_compactas(permissao) == ("code", "permissão")
    assert sessoes.detalhes(permissao, "Título")[:2] == ["Título", "permissão: Bash"]
    assert sessoes.detalhes(s, uso=(50000, 0.25))[-1] == "contexto: 50 mil (25%)"
