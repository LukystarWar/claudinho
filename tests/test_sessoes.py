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


def test_frase_com_titulo_e_tempo():
    s = sessoes.Sessao("x", "trabalhando", "", "contabil", "", 100.0, inicio=10.0)
    assert sessoes.frase(s, "Conferência", agora=250.0) == "contabil · Conferência  ⋯ 4 min"
    assert sessoes.frase(s, com_tempo=False) == "contabil  ⋯ trabalhando"
    pronto = sessoes.Sessao("x", "pronto", "", "contabil", "", 4000.0, inicio=10.0)
    assert sessoes.frase(pronto) == "contabil: pronto em 1 h 06 ✓"
