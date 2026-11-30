"""O painel do sandbox: manda no relógio, nas sessões, na cena e na config, e mostra os números e eventos.

Cada controle chama o mesmo método que o app (ou o menu dele) chamaria.
"""

import time

from PySide6.QtCore import QSignalBlocker
from PySide6.QtGui import QColor, QFont, QPixmap
from PySide6.QtWidgets import (QCheckBox, QComboBox, QGroupBox, QHBoxLayout, QLabel, QListWidget, QPushButton,
                               QSpinBox, QVBoxLayout, QWidget)

import app
import cenas
import desenho
import previa
import rotina
from sandbox_sessoes import ESTADOS, REACOES
from sandbox_tela import CAMADAS, numeros

VELOCIDADES = (("0,1x", 0.1), ("0,25x", 0.25), ("0,5x", 0.5), ("1x", 1.0), ("2x", 2.0))
MOSTRAR_EVENTOS = 30


def cenas_conhecidas():
    """As cenas que a prévia desenha: toda cena nova ganha linha lá, então o combo cresce sozinho."""
    return sorted({desenho.quadro(ctx)["cena"] for _, ctx in previa.CENAS})


def _combo(itens, atual=None):
    """QComboBox com a chave em itemData; `itens` = [(rótulo, chave)]."""
    combo = QComboBox()
    for rotulo, chave in itens:
        combo.addItem(rotulo, chave)
    if atual is not None:
        combo.setCurrentIndex(combo.findData(atual))
    return combo


class Painel(QWidget):
    def __init__(self, mascote, mundo, sessoes, tela, camadas):
        super().__init__()
        self.mascote, self.mundo, self.sessoes = mascote, mundo, sessoes
        self.tela, self._camadas = tela, camadas
        self._ultimo_evento = None
        self._coluna = QVBoxLayout(self)
        self._tempo()
        self._sessoes()
        self._cena()
        self._onde()
        self._hitboxes()
        self._recursos()
        self._tela_de_mentira()
        self._numeros()
        self._eventos()
        self._coluna.addStretch(1)
        self.atualizar()

    def _secao(self, titulo):
        grupo = QGroupBox(titulo)
        self._coluna.addWidget(grupo)
        return QVBoxLayout(grupo)

    @staticmethod
    def _linha(secao, *itens):
        """Uma linha horizontal; texto vira rótulo."""
        linha = QHBoxLayout()
        for item in itens:
            linha.addWidget(QLabel(item) if isinstance(item, str) else item)
        secao.addLayout(linha)

    # ---------------- seções ----------------

    def _tempo(self):
        secao = self._secao("Tempo")
        self.pausar = QPushButton("Pausar")
        self.pausar.setCheckable(True)
        self.avancar = QPushButton("Avançar um quadro")
        self.avancar.setEnabled(False)
        self.velocidade = _combo(VELOCIDADES, self.mundo.velocidade)
        self.pausar.toggled.connect(self._pausar)
        self.avancar.clicked.connect(self._um_quadro)
        self.velocidade.currentIndexChanged.connect(
            lambda _: setattr(self.mundo, "velocidade", self.velocidade.currentData()))
        self._linha(secao, self.pausar, self.avancar)
        self._linha(secao, "Velocidade", self.velocidade)

    def _sessoes(self):
        secao = self._secao("Sessões")
        self.estado = _combo([(nome, chave) for chave, nome in ESTADOS.items()], "ocioso")
        self.n_sessoes = QSpinBox()
        self.n_sessoes.setRange(1, len(self.sessoes.ids))
        ferramentas = [*cenas.FERRAMENTAS, "mcp__x__y"]
        self.ferramenta = _combo([("(nenhuma)", "")] + [(f, f) for f in ferramentas], "")
        self.reacao = _combo([(chave, chave) for chave in REACOES])
        self.botao_reacao = QPushButton("Disparar")
        self.botao_subagente = QPushButton("Subagente agora")
        for sinal in (self.estado.currentIndexChanged, self.n_sessoes.valueChanged,
                      self.ferramenta.currentIndexChanged):
            sinal.connect(self._definir_sessoes)
        self.botao_reacao.clicked.connect(lambda: self.sessoes.reagir(self.reacao.currentData()))
        self.botao_subagente.clicked.connect(lambda: self.sessoes.subagente())
        self._linha(secao, "Estado", self.estado)
        self._linha(secao, "Quantas", self.n_sessoes)
        self._linha(secao, "Ferramenta", self.ferramenta)
        self._linha(secao, "Reação", self.reacao, self.botao_reacao)
        self._linha(secao, self.botao_subagente)

    def _cena(self):
        secao = self._secao("Cena")
        self.cena = _combo([("(natural)", "")] + [(c, c) for c in cenas_conhecidas()], "")
        self.cena.currentIndexChanged.connect(
            lambda _: setattr(self.mascote, "cena_forcada", self.cena.currentData()))
        self._linha(secao, "Forçar", self.cena)

    def _onde(self):
        secao = self._secao("Onde ficar")
        self.onde = _combo([(nome, chave) for chave, nome in rotina.ONDE.items()], self.mascote.config["onde"])
        self.mini_onde = _combo([(nome, chave) for chave, nome in app.MINI_ONDE.items()],
                                app.mini_onde(self.mascote.config))
        self.onde.currentIndexChanged.connect(lambda _: self.mascote._mudar_onde(self.onde.currentData()))
        self.mini_onde.currentIndexChanged.connect(
            lambda _: self.mascote._mudar_mini_onde(self.mini_onde.currentData()))
        self._linha(secao, self.onde)
        self._linha(secao, "Mini claudinhos")
        self._linha(secao, self.mini_onde)

    def _hitboxes(self):
        secao = self._secao("Hitboxes")
        self.camadas = {}
        for camada in CAMADAS:
            cor = QPixmap(12, 12)
            cor.fill(QColor(camada.cor))
            quadrado = QLabel()
            quadrado.setPixmap(cor)
            quadrado.setFixedWidth(16)
            caixa = QCheckBox(f"{camada.nome} ({camada.estilo})")
            caixa.setChecked(camada.chave in self._camadas.ligadas)
            caixa.toggled.connect(lambda v, c=camada.chave: self._ligar_camada(c, v))
            self.camadas[camada.chave] = caixa
            self._linha(secao, quadrado, caixa)

    def _recursos(self):
        secao = self._secao("Recursos")
        self.recursos = {}
        for chave, nome in app.RECURSOS.items():
            caixa = QCheckBox(nome)
            caixa.setChecked(self.mascote.recurso(chave))
            caixa.toggled.connect(lambda v, c=chave: self.mascote._mudar_recurso(c, v))
            self.recursos[chave] = caixa
            secao.addWidget(caixa)

    def _tela_de_mentira(self):
        secao = self._secao("Tela")
        self.novo_texto = QPushButton("Novo bloco de texto")
        self.nova_janela = QPushButton("Nova janela")
        self.novo_texto.clicked.connect(lambda: self.tela.novo("texto"))
        self.nova_janela.clicked.connect(lambda: self.tela.novo("janela"))
        self._linha(secao, self.novo_texto, self.nova_janela)

    def _numeros(self):
        secao = self._secao("Números")
        self.numeros = QLabel()
        self.numeros.setFont(QFont("Consolas", 8))
        self.numeros.setWordWrap(True)
        secao.addWidget(self.numeros)

    def _eventos(self):
        secao = self._secao("Eventos")
        self.eventos = QListWidget()
        self.eventos.setFont(QFont("Consolas", 8))
        self.eventos.setMinimumHeight(200)
        secao.addWidget(self.eventos)

    # ---------------- ações ----------------

    def _pausar(self, pausado):
        self.mundo.pausado = pausado
        self.avancar.setEnabled(pausado)

    def _um_quadro(self):
        self.mundo.um_quadro()
        self.atualizar()

    def _definir_sessoes(self, _valor=None):
        self.sessoes.definir(self.estado.currentData(), self.n_sessoes.value(), self.ferramenta.currentData())

    def _ligar_camada(self, chave, ligada):
        (self._camadas.ligadas.add if ligada else self._camadas.ligadas.discard)(chave)
        self._camadas.update()

    # ---------------- leitura ----------------

    def _acompanhar(self):
        """O menu do mascote, o --cena e a demonstração também mudam estas coisas: reflete sem disparar de novo."""
        config = self.mascote.config
        escolhas = [(self.cena, self.mascote.cena_forcada), (self.onde, config["onde"]),
                    (self.mini_onde, app.mini_onde(config))]
        if self.sessoes.ultimo:
            estado, quantas, ferramenta = self.sessoes.ultimo
            escolhas += [(self.estado, estado), (self.ferramenta, ferramenta)]
            with QSignalBlocker(self.n_sessoes):
                self.n_sessoes.setValue(quantas)
        for combo, chave in escolhas:
            with QSignalBlocker(combo):
                combo.setCurrentIndex(combo.findData(chave))
        for chave, caixa in self.recursos.items():
            with QSignalBlocker(caixa):
                caixa.setChecked(self.mascote.recurso(chave))

    def atualizar(self):
        self._acompanhar()
        self.numeros.setText("\n".join(numeros(self.mascote, self.mundo)))
        eventos = self.mundo.eventos
        if eventos and eventos[-1] is not self._ultimo_evento:      # só refaz quando chega coisa nova
            self._ultimo_evento = eventos[-1]
            self.eventos.clear()
            self.eventos.addItems([f"{time.strftime('%H:%M:%S', time.localtime(t))} {tipo} {detalhe}".rstrip()
                                   for t, tipo, detalhe in eventos[-MOSTRAR_EVENTOS:]])
            self.eventos.scrollToBottom()
