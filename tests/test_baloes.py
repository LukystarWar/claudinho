import os
import textwrap
from dataclasses import replace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

import sandbox
import sessoes

APP = QApplication.instance() or QApplication([])
PAUSA = "50 min direto: que tal uma pausa e um copo d'água? 💧"


def test_cortar_nunca_parte_palavra():
    assert sessoes.cortar("que tal uma pausa agora", 40, len) == "que tal uma pausa agora"
    assert sessoes.cortar("que tal uma pausa agora", 16, len) == "que tal uma…"      # não "que tal uma pau…"
    assert sessoes.cortar("que tal uma pausa agora", 18, len) == "que tal uma pausa…"
    assert sessoes.cortar("pausa: beba água", 7, len) == "pausa…"                    # sem ":" antes das reticências
    assert sessoes.cortar("ConferênciaContábil", 8, len) == "Conferê…"               # palavra única: não há onde


def test_balao_de_sessao_aberto_nao_repete_o_titulo(tmp_path, monkeypatch):
    s = sandbox.montar(sincrono=True, metronomo=False, pasta=tmp_path)
    m = s.mascote
    try:
        m.config["recursos"]["compacto"] = True
        s.sessoes.definir("pronto", 2)
        s.mundo.avancar(1.5)
        m.sessoes = [replace(x, projeto="code") for x in m.sessoes]     # mesma pasta: o título vai no cabeçalho
        m.vistos.clear()
        titulo = "Balão de correção crítica truncado"
        monkeypatch.setattr(m, "_titulo", lambda _s: titulo)
        pintados = []
        original = m._balao
        monkeypatch.setattr(m, "_balao", lambda p, caixa, texto, status, cor, alvo, medidas, linhas, agora, **k: (
            pintados.append((texto, list(linhas), alvo)),
            original(p, caixa, texto, status, cor, alvo, medidas, linhas, agora, **k)))

        m.grab()
        assert pintados[-1][0] != "code"                                # fechado: leva um pedaço do título

        m.aberto = m._chave(pintados[-1][2])
        pintados.clear()
        m.grab()
        cabeca, linhas, _ = pintados[-1]
        assert cabeca == "code" and linhas[0] == titulo
    finally:
        m.vigia.removePaths(m.vigia.directories())
        s.janela.close()
        s.janela.deleteLater()
        APP.processEvents()


def test_balao_aberto_nao_repete_a_frase(tmp_path, monkeypatch):
    s = sandbox.montar(sincrono=True, metronomo=False, pasta=tmp_path)
    m = s.mascote
    try:
        m.config["recursos"]["compacto"] = True
        pintados = []
        original = m._balao
        monkeypatch.setattr(m, "_balao", lambda p, caixa, texto, status, cor, alvo, medidas, linhas, agora, **k: (
            pintados.append((texto, list(linhas))),
            original(p, caixa, texto, status, cor, alvo, medidas, linhas, agora, **k)))
        m._avisar(PAUSA, "info", 40)

        m.grab()
        fechado, linhas = pintados[-1]
        assert not linhas and fechado.endswith("…")
        assert set(fechado[:-1].split()) <= set(PAUSA.replace(":", "").split())       # só palavras inteiras

        m.aberto = m._chave(m.baloes[-1][1])
        pintados.clear()
        m.grab()
        cabeca, linhas = pintados[-1]
        assert " ".join([cabeca, *linhas]) == " ".join(textwrap.wrap(PAUSA, 46))      # uma vez só, inteira
    finally:
        m.vigia.removePaths(m.vigia.directories())
        s.janela.close()
        s.janela.deleteLater()
        APP.processEvents()
