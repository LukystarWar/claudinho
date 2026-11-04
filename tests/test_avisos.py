import avisos

JANELAS = [(1, "Sem título (Workspace) - Ressalvas"), (2, "app.py - contabil - Visual Studio Code")]


def test_prefere_a_janela_com_o_nome_do_projeto():
    assert avisos.escolher_janela(JANELAS, "contabil") == 2
    assert avisos.escolher_janela(JANELAS, "CONTABIL") == 2


def test_sem_nome_no_titulo_usa_a_mais_recente():
    assert avisos.escolher_janela(JANELAS, "relatorios-totvs") == 1
    assert avisos.escolher_janela(JANELAS, "") == 1


def test_sem_vscode_aberto():
    assert avisos.escolher_janela([], "contabil") is None


def test_lista_janelas_reais_sem_erro():
    for hwnd, titulo in avisos.janelas_vscode():
        assert hwnd and isinstance(titulo, str)
