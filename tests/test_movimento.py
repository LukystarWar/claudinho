"""Movimento do mascote com uma janela de mentira: sem Qt de verdade, só posição e estado."""
import os
import time
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPoint, QRect, QRectF
from PySide6.QtWidgets import QApplication

import app
import rotina
from movimento import Movimento

APP = QApplication.instance() or QApplication([])


class Relogio:
    ligado = False

    def start(self, _ms):
        self.ligado = True

    def stop(self):
        self.ligado = False


class Falso(Movimento):
    _largura_dos_minis = app.Mascote._largura_dos_minis

    def __init__(self, x=0, y=360, movimento=True, **estado):
        self._x, self._y, self.px = x, y, 6
        self.config = {"onde": "rodape", "recursos": {"movimento": movimento}}
        self.modo, self.chao_y, self.janela_topo = "rodape", 800, None
        self.voo, self.pulo, self._arrasto, self.andando, self.direcao = None, None, None, False, 0
        self.pouso_ts, self.poeiras, self.interacao = 0.0, [], ""
        self.embalo, self.poeira_ts, self.freada_ts = "", 0.0, 0.0
        self.casa = QPoint(x, y)
        self.interacoes = []
        self.queda, self.queda_desde, self.sem_topo, self.voo_ultimo = False, 0.0, 0, 0.0
        self.timer_voo, self._menu_bandeja = Relogio(), None
        self.settings = None                              # a queda não pode gravar posição
        self.base_mascote = self.area()
        self.subida, self.vigia_vazio = 0, rotina.Vigia()
        self.px_config, self.barra_h, self.chao_lido = 6, 0, 0.0
        for chave, valor in estado.items():
            setattr(self, chave, valor)

    def recurso(self, chave):
        return self.config["recursos"].get(chave, True)

    def x(self):
        return self._x

    def y(self):
        return self._y

    def pos(self):
        return QPoint(self._x, self._y)

    def move(self, x, y):
        self._x, self._y = x, y

    def height(self):
        return 440

    def width(self):
        return 420

    def geometry(self):
        return QRect(self._x, self._y, 420, 440)

    def isVisible(self):
        return False

    def area(self):
        return QRectF(328, 350, 84, 90)

    def _interagir(self, tipo):
        self.interacoes.append(tipo)


def ate_chegar(m, alvo, **passos):
    vistos = []
    for _ in range(300):
        m._correr(alvo, **passos)
        vistos.append(m.embalo)
        if m.x() == alvo:
            return vistos
    raise AssertionError("não chegou")


def test_correndo_solta_poeira_e_derrapa_no_fim():
    m = Falso()
    vistos = ate_chegar(m, 500)
    assert "corre" in vistos and "freia" in vistos and m.embalo == ""
    assert {n[3] for n in m.poeiras} == {"corrida", "freada"}
    assert m.freada_ts > 0 and m.direcao == 1


def test_andando_perto_nao_levanta_poeira():
    m = Falso()
    ate_chegar(m, 100)
    assert not m.poeiras and m.freada_ts == 0


def test_movimento_desligado_anda_como_antes():
    m = Falso(movimento=False)
    ate_chegar(m, 500)
    assert not m.poeiras and m.embalo == ""


def test_chao_leva_correndo_e_para_sem_embalo():
    m = Falso(y=360, modo="vazio", x_vazio=400, x_barra=None)
    m.config["onde"] = "vazio"
    m._acompanhar_chao()
    assert m.andando and m.embalo == "corre" and m.x() == rotina.PASSO_CORRENDO
    m.x_vazio = m.x()                                   # o destino mudou para onde ele já está
    m._acompanhar_chao()
    assert m.embalo == ""


def test_descida_alta_abre_o_paraquedas_e_a_baixa_so_pula():
    alto, baixo = Falso(y=0), Falso(y=300)          # o chão (pés em 800, janela em 360) está abaixo
    alto._acompanhar_chao()
    baixo._acompanhar_chao()
    assert alto.pulo[3] == "paraquedas" and baixo.pulo[3] == "salto"
    sobe = Falso(y=700)
    sobe._acompanhar_chao()
    assert sobe.pulo[3] == "salto"                   # subindo é sempre salto
    desligado = Falso(y=0, movimento=False)
    desligado._acompanhar_chao()
    assert desligado.pulo[3] == "salto"


def test_paraquedas_espera_abrir_desce_devagar_e_pousa():
    m = Falso(y=0)
    m._acompanhar_chao()
    m._acompanhar_chao()
    assert m.y() == 0                                # ainda abrindo, parado na beirada
    inicio, partida, chegada, tipo = m.pulo
    m.pulo = (time.time() - 0.7, partida, chegada, tipo)
    m._acompanhar_chao()
    assert 0 < m.y() < 360 and m.pulo                # com salto comum já teria chegado
    m.pulo = (time.time() - 10, partida, chegada, tipo)
    m._acompanhar_chao()
    assert m.y() == 360 and m.pulo is None and m.pouso_ts > 0
    assert [n[3] for n in m.poeiras] == ["pouso"]


def no_topo(monkeypatch, janela, **estado):
    """Mascote em cima de uma janela, com o que o Windows responde trocado por `janela[0]`."""
    m = Falso(x=0, y=0, **estado)
    m.config["onde"], m.config["rodapes"] = "topo", {}
    monkeypatch.setattr(app.avisos, "janela_no_ponto", lambda *a: ("", None))
    monkeypatch.setattr(app.avisos, "janela_da_frente", lambda: janela[0])
    monkeypatch.setattr(app.avisos, "frente_neutra", lambda: False, raising=False)
    return m


def ler(m):
    app.Mascote._ler_chao(m, time.time())


JANELA = (0, 300, 800)


def test_perder_o_chao_pede_duas_leituras_e_derruba(monkeypatch):
    janela = [JANELA]
    m = no_topo(monkeypatch, janela)
    ler(m)
    assert m.modo == "topo"
    alto = m.chao_y
    janela[0] = None
    ler(m)
    assert m.modo == "topo" and m.chao_y == alto and m.janela_topo and m.voo is None
    ler(m)
    assert m.modo == "rodape" and m.queda and m.voo is not None and m.timer_voo.ligado


def test_uma_leitura_sem_janela_nao_acumula(monkeypatch):
    janela = [JANELA]
    m = no_topo(monkeypatch, janela)
    ler(m)
    for _ in range(3):
        janela[0] = None
        ler(m)
        janela[0] = JANELA
        ler(m)
    assert m.modo == "topo" and m.voo is None


def test_menu_aberto_no_topo_nao_mexe_em_nada(monkeypatch):
    janela = [JANELA]
    m = no_topo(monkeypatch, janela)
    ler(m)
    antes = (m.modo, m.chao_y, m.janela_topo)
    janela[0] = None
    m._menu_bandeja = SimpleNamespace(isVisible=lambda: True)
    for _ in range(4):
        ler(m)
    assert (m.modo, m.chao_y, m.janela_topo) == antes and m.voo is None


def test_movimento_desligado_desce_sem_cair(monkeypatch):
    janela = [JANELA]
    m = no_topo(monkeypatch, janela, movimento=False)
    ler(m)
    janela[0] = None
    ler(m)
    ler(m)
    assert m.modo == "rodape" and m.voo is None


def test_queda_espera_o_susto_cai_e_nao_muda_a_casa():
    m = Falso(x=100, y=0)
    casa = QPoint(m.casa)
    m._cair(time.time())
    assert m.queda and not m.interacoes
    m._passo_voo()
    assert m.y() == 0                                    # parado no ar, assustado
    m.queda_desde = time.time() - 1
    for _ in range(2000):
        m.voo_ultimo = time.time() - 0.016
        m._passo_voo()
        if m.voo is None:
            break
    assert m.voo is None and not m.queda and not m.timer_voo.ligado
    assert m.y() == 360 and m.casa == casa and m.pouso_ts > 0
    assert m.poeiras[-1][3] == "pouso_forte"


def com_minis(monkeypatch, onde="rodape", modo="rodape", mini_onde="padrao", cena="digitando"):
    """Chama a parte do app que posiciona os minis de duas outras sessões trabalhando."""
    from PySide6.QtGui import QImage, QPainter
    sessao = SimpleNamespace(ferramenta="Agent", evento="PostToolUse", ts=0.0, inicio=0.0)
    m = Falso(modo=modo, trabalhando=lambda: [sessao, sessao, sessao])
    m.config.update(onde=onde, mini_onde=mini_onde)
    img = QImage(420, 440, QImage.Format_ARGB32)
    p = QPainter(img)
    app.Mascote._desenhar_minis(m, p, 1000.0, m.area(), cena)
    p.end()
    return m


def test_minis_escondidos_no_vazio_e_na_barra_ou_sempre(monkeypatch):
    assert len(com_minis(monkeypatch).minis) == 2
    assert not com_minis(monkeypatch, onde="vazio", modo="vazio").minis
    assert not com_minis(monkeypatch, modo="dentro").minis
    assert len(com_minis(monkeypatch, onde="vazio", modo="vazio", mini_onde="sempre").minis) == 2


def test_clones_entram_nos_meus_retangulos_em_qualquer_lugar(monkeypatch):
    m = com_minis(monkeypatch, onde="vazio", modo="vazio", cena="clones")
    assert len(m.caixas_minis) == 2 and not m.minis
    m.pose, m.baloes = None, []
    retangulos = app.Mascote._meus_retangulos(m)
    assert all(c in retangulos for c in m.caixas_minis)


def test_pegada_cresce_so_com_os_minis_de_sessao(monkeypatch):
    for modo in ("vazio", "dentro"):
        pegada = {}
        for mini_onde in ("padrao", "sempre"):
            m = com_minis(monkeypatch, onde="vazio", modo=modo, mini_onde=mini_onde, cena="clones")
            m.baloes = []
            pegada[mini_onde] = app.Mascote._pegada(m)
        assert pegada["sempre"][0] > pegada["padrao"][0], modo
        so_mascote = com_minis(monkeypatch, onde="vazio", modo=modo, cena="digitando")
        so_mascote.baloes = []
        assert app.Mascote._pegada(so_mascote) == pegada["padrao"], modo     # clones não entram


def test_no_ar_o_passeio_nao_arrasta_de_lado():
    m = Falso(x=300, y=0, estado="trabalhando", recados=[], desde=0.0, alvo_x=0, proximo_passeio=0.0,
              hover_desde=None, espiar=0.0)
    m.casa = QPoint(0, 360)
    m._acompanhar_chao()                                 # começa o paraquedas
    assert m.pulo[3] == "paraquedas"
    for _ in range(5):
        m._andar(time.time())
    assert m.x() == 300 and not m.andando and not m.poeiras


def test_pegada_ignora_os_clones_tambem_com_sempre(monkeypatch):
    pegadas = []
    for cena in ("digitando", "clones"):
        m = com_minis(monkeypatch, onde="vazio", modo="vazio", mini_onde="sempre", cena=cena)
        m.baloes = []
        pegadas.append(app.Mascote._pegada(m))
    assert pegadas[0] == pegadas[1]


def test_barra_ou_janela_propria_na_frente_nao_derruba(monkeypatch):
    janela = [JANELA]
    m = no_topo(monkeypatch, janela)
    neutra = [False]
    monkeypatch.setattr(app.avisos, "frente_neutra", lambda: neutra[0], raising=False)
    ler(m)
    antes = (m.modo, m.chao_y, m.janela_topo)
    janela[0], neutra[0] = None, True                    # menu da bandeja fechou: a barra ficou na frente
    for _ in range(4):
        ler(m)
    assert (m.modo, m.chao_y, m.janela_topo) == antes and m.voo is None
    neutra[0] = False                                    # agora é um programa maximizado: tombo
    ler(m)
    ler(m)
    assert m.queda


def test_menu_aberto_recomeca_a_contagem(monkeypatch):
    janela = [JANELA]
    m = no_topo(monkeypatch, janela)
    monkeypatch.setattr(app.avisos, "frente_neutra", lambda: False, raising=False)
    ler(m)
    janela[0] = None
    ler(m)
    m._menu_bandeja = SimpleNamespace(isVisible=lambda: True)
    ler(m)
    m._menu_bandeja = None
    ler(m)
    assert m.modo == "topo" and m.voo is None
