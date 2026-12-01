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


def test_ler_atalho():
    assert avisos.ler_atalho("ctrl+alt+c") == (0x0003, ord("C"))
    assert avisos.ler_atalho("Ctrl + Shift + F9") == (0x0006, 0x78)
    assert avisos.ler_atalho("win+1") == (0x0008, ord("1"))
    for ruim in ("", "c", "ctrl+", "hiper+c", "ctrl+alt+enter", None):
        assert avisos.ler_atalho(ruim) is None


def test_musica_pelo_titulo_do_spotify():
    assert not avisos.musica_nos_titulos(["Spotify Premium"])
    assert not avisos.musica_nos_titulos([""]) and not avisos.musica_nos_titulos([])
    assert avisos.musica_nos_titulos(["Artista - Faixa"])
    assert avisos.musica_nos_titulos(["Spotify Free", "Artista - Faixa"])


def test_spotify_real_sem_erro():
    assert avisos.spotify_tocando() in (True, False)


def test_frente_neutra_real_sem_erro():
    assert avisos.frente_neutra() in (True, False)
