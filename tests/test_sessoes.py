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
