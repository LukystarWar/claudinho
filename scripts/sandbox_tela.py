"""A tela de mentira do sandbox (fundo, janelas, textos e barra), as hitboxes por cima e os números.

A `TelaWidget` é o que o mascote "fotografa". As hitboxes (`Camadas`) são um widget irmão, por cima, que
nunca entra na foto.
"""

import random
from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QApplication, QMenu, QWidget

import app
import desenho
import rotina

# cores fixas; o fundo é liso de propósito (o teste do sobe e desce depende disso)
FUNDO = QColor("#3A6EA5")
TEXTO_SOLTO = QColor("#1F1E1D")
CORPO = QColor("#F3F3F3")
TITULO = QColor("#DADADA")
TITULO_FRENTE = QColor("#CCE4F7")
TEXTO_JANELA = QColor("#4A4945")
BARRA_DO_PROGRAMA = QColor("#007ACC")
BARRA = QColor("#202020")
ICONE = QColor("#5A5A5A")
RELOGIO = QColor("#F5F4EF")

TITULO_H = 28                  # título da janela e lado dos botões □ e X
ALCA = 14                      # alça de redimensionar e X do bloco de texto
MINIMO = {"janela": (120, 80), "texto": (60, 30)}
ICONES, ICONE_LADO, ICONE_ESPACO = 8, 24, 8
CLIQUES = (QEvent.MouseButtonPress, QEvent.MouseButtonDblClick)


class TelaWidget(QWidget):
    def __init__(self, area, mundo, parent=None):
        super().__init__(parent)
        self.area, self.mundo = area, mundo
        self.arrasto = None                      # (bloco, "mover" ou "redimensionar", deslocamento)
        self.setFixedSize(area.largura, area.altura)

    # ---------------- mouse ----------------

    def mousePressEvent(self, e):
        self.tratar_mouse(e.type(), e.position().toPoint(), e.button())

    mouseDoubleClickEvent = mouseMoveEvent = mouseReleaseEvent = mousePressEvent

    def tratar_mouse(self, tipo, pos, botao):
        """Também chamado pelo `Repassador`, quando o clique atravessa o mascote."""
        if tipo in CLIQUES:
            if botao == Qt.LeftButton:
                self._apertar(pos)
            elif botao == Qt.RightButton:
                self._menu(pos)
        elif tipo == QEvent.MouseMove and self.arrasto:
            bloco, acao, desloc = self.arrasto
            if acao == "mover":
                bloco.x, bloco.y = pos.x() - desloc.x(), pos.y() - desloc.y()
            else:
                minimo_w, minimo_h = MINIMO[bloco.tipo]
                bloco.w = max(minimo_w, pos.x() + desloc.x() - bloco.x)
                bloco.h = max(minimo_h, pos.y() + desloc.y() - bloco.y)
        elif tipo == QEvent.MouseButtonRelease and botao == Qt.LeftButton:
            self.arrasto = None
        self.update()

    def _apertar(self, pos):
        area = self.area
        if pos.y() >= area.util().height():      # a barra de tarefas fica por cima de tudo
            area.frente = "barra"
            return
        bloco = area.bloco_em(pos.x(), pos.y())
        if bloco is None:
            area.frente = None
            return
        r = area.retangulo(bloco)
        dx, dy = pos.x() - r.x(), pos.y() - r.y()
        janela = bloco.tipo == "janela"
        fechar = TITULO_H if janela else ALCA
        if dy < fechar and dx >= r.width() - fechar:
            area.remover(bloco)
            return
        area.trazer_para_frente(bloco)
        if not janela:
            area.frente = None                   # texto é conteúdo da área de trabalho, não janela
        elif dy < TITULO_H and dx >= r.width() - 2 * TITULO_H:
            bloco.maximizada = not bloco.maximizada
            return
        if bloco.maximizada:
            return
        if dx >= r.width() - ALCA and dy >= r.height() - ALCA:
            self.arrasto = (bloco, "redimensionar", QPoint(bloco.x + bloco.w, bloco.y + bloco.h) - pos)
        elif not janela or dy < TITULO_H:
            self.arrasto = (bloco, "mover", pos - QPoint(bloco.x, bloco.y))

    def _menu(self, pos):
        if pos.y() >= self.area.util().height() or self.area.bloco_em(pos.x(), pos.y()):
            return
        menu = QMenu(self)
        menu.setAttribute(Qt.WA_DeleteOnClose)
        for rotulo, tipo in (("Novo bloco de texto aqui", "texto"), ("Nova janela aqui", "janela")):
            menu.addAction(rotulo, lambda t=tipo: self.novo(t, pos.x(), pos.y()))
        menu.popup(self.mapToGlobal(pos))

    def novo(self, tipo, x=None, y=None):
        self.area.novo(tipo, x, y)
        self.update()

    # ---------------- pintura ----------------

    def paintEvent(self, _evento):
        p = QPainter(self)
        p.fillRect(self.rect(), FUNDO)
        for bloco in self.area.blocos:
            p.save()
            r = self.area.retangulo(bloco)
            p.setClipRect(r)
            (self._janela if bloco.tipo == "janela" else self._texto)(p, bloco, r)
            p.restore()
        self._barra(p)
        p.end()

    @staticmethod
    def _linhas(p, semente, r, cor):
        """Barras de 6 px a cada 14 px, com larguras sorteadas (sempre as mesmas para o mesmo bloco)."""
        sorteio = random.Random(semente)
        for y in range(r.y(), r.y() + r.height() - 5, 14):
            p.fillRect(r.x(), y, int(r.width() * sorteio.uniform(0.35, 0.95)), 6, cor)

    @staticmethod
    def _alca(p, r, cor):
        p.setPen(QPen(cor, 1))
        for recuo in (4, 8, 12):
            p.drawLine(r.x() + r.width() - recuo, r.y() + r.height() - 1,
                       r.x() + r.width() - 1, r.y() + r.height() - recuo)

    def _texto(self, p, bloco, r):
        self._linhas(p, bloco.id, r.adjusted(0, 2, -ALCA - 2, 0), TEXTO_SOLTO)
        x = r.x() + r.width() - ALCA
        p.setPen(QPen(TEXTO_SOLTO, 2))
        p.drawLine(x + 3, r.y() + 3, x + ALCA - 4, r.y() + ALCA - 4)
        p.drawLine(x + 3, r.y() + ALCA - 4, x + ALCA - 4, r.y() + 3)
        self._alca(p, r, TEXTO_SOLTO)

    def _janela(self, p, bloco, r):
        p.fillRect(r, CORPO)
        titulo = QRect(r.x(), r.y(), r.width(), TITULO_H)
        p.fillRect(titulo, TITULO_FRENTE if self.area.frente == bloco.id else TITULO)
        p.setPen(TEXTO_SOLTO)
        p.setFont(QFont("Segoe UI", 9))
        p.drawText(titulo.adjusted(10, 0, -2 * TITULO_H, 0), Qt.AlignVCenter | Qt.AlignLeft, bloco.titulo)
        maximizar = r.x() + r.width() - 2 * TITULO_H
        fechar = maximizar + TITULO_H
        p.setPen(QPen(TEXTO_SOLTO, 1))
        p.drawRect(maximizar + 9, r.y() + 9, 10, 10)
        p.drawLine(fechar + 9, r.y() + 9, fechar + 19, r.y() + 19)
        p.drawLine(fechar + 9, r.y() + 19, fechar + 19, r.y() + 9)
        rodape = rotina.RODAPES.get(bloco.exe, rotina.RODAPES["padrao"])
        self._linhas(p, bloco.id, r.adjusted(12, TITULO_H + 10, -12, -rodape - 4), TEXTO_JANELA)
        p.fillRect(r.x(), r.y() + r.height() - rodape, r.width(), rodape, BARRA_DO_PROGRAMA)
        self._alca(p, r, RELOGIO)

    def _barra(self, p):
        area = self.area
        if not area.barra:
            return
        topo = area.util().height()
        p.fillRect(0, topo, area.largura, area.barra, BARRA)
        total = ICONES * ICONE_LADO + (ICONES - 1) * ICONE_ESPACO
        for i in range(ICONES):
            p.fillRect((area.largura - total) // 2 + i * (ICONE_LADO + ICONE_ESPACO),
                       topo + (area.barra - ICONE_LADO) // 2, ICONE_LADO, ICONE_LADO, ICONE)
        p.setPen(RELOGIO)
        p.setFont(QFont("Segoe UI", 9))
        p.drawText(QRect(0, topo, area.largura - 12, area.barra), Qt.AlignVCenter | Qt.AlignRight,
                   f"{self.mundo.hoje():%H:%M}")


# ---------------- hitboxes ----------------

@dataclass(frozen=True)
class Camada:
    chave: str
    nome: str
    cor: str
    estilo: str                      # "cheio", "contorno", "tracejado" ou "linha"
    retangulos: Callable             # (mascote, mundo) -> [QRectF] na tela de mentira; altura 0 = linha


def _no_lugar(m, retangulos):
    """De px da janela do mascote para px da tela de mentira."""
    return [r.translated(QPointF(m.pos())) for r in retangulos]


def _pintado(m, _mundo):
    if not m.pose:
        return []
    corpo = m.area()
    r = desenho.caixa_pintada(m.pose, corpo.x(), corpo.y(), m.px, app.LARGURA, app.ALTURA)
    return [] if r.isEmpty() else _no_lugar(m, [r])


def _base_util(mundo):
    util = mundo.area.util()
    return util.y() + util.height()


def _pegada(m, mundo):
    if m.config["onde"] != "vazio":
        return []
    w, h = m._pegada()
    return [QRectF(m.x() + app.LARGURA - w, _base_util(mundo) - m.subida - h, w, h)]


def _faixas(_m, mundo):
    return [QRectF(r) for instante, r in mundo.tela.fotos if mundo.t - instante <= 2]


def _escolhido(m, mundo):
    if m.config["onde"] != "vazio":
        return []
    w, h = m._pegada()
    base, achados = _base_util(mundo), []
    if m.x_vazio is not None:
        achados.append(QRectF(m.x_vazio + app.LARGURA - w, base - m.subida - h, w, h))
    if m.x_barra is not None:
        achados.append(QRectF(m.x_barra + app.LARGURA - w, base, w, mundo.area.barra))
    return achados


def _chao(m, mundo):
    linhas = [QRectF(0, m.chao_y, mundo.area.largura, 0)]
    if m.janela_topo:
        esq, topo, direita = m.janela_topo
        linhas.append(QRectF(esq, topo, direita - esq, 0))
    return linhas


CAMADAS = (
    Camada("clique_mascote", "Área clicável do mascote", "#FF8C00", "contorno",
           lambda m, _: _no_lugar(m, [m.area()])),
    Camada("clique_baloes", "Balões (clique)", "#3A9BDC", "contorno",
           lambda m, _: _no_lugar(m, [c for c, _alvo in m.baloes])),
    Camada("clique_minis", "Minis (clique)", "#00C8C8", "contorno",
           lambda m, _: _no_lugar(m, [c for c, _sessao in m.minis])),
    Camada("ignorado", "Ignorado na foto", "#2ECC71", "cheio",
           lambda m, _: _no_lugar(m, m._meus_retangulos())),
    Camada("pintado", "Tudo que a pose pinta", "#2ECC71", "tracejado", _pintado),
    Camada("pegada", "Pegada procurada (lugar atual)", "#E84393", "tracejado", _pegada),
    Camada("faixas", "Faixas fotografadas", "#F1C40F", "tracejado", _faixas),
    Camada("escolhido", "Lugar escolhido", "#E84393", "contorno", _escolhido),
    Camada("chao", "Chão e janela de baixo", "#E74C3C", "linha", _chao),
)


class Camadas(QWidget):
    """Irmã da tela, por cima dela: se fosse filha, entraria na foto e mudaria a decisão que mostra."""

    def __init__(self, tela, mascote, mundo):
        super().__init__(tela.parentWidget())
        self.tela, self.mascote, self.mundo = tela, mascote, mundo
        self.ligadas = {c.chave for c in CAMADAS}
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setGeometry(tela.geometry())
        self.raise_()

    def paintEvent(self, _evento):
        p = QPainter(self)
        for camada in CAMADAS:
            if camada.chave not in self.ligadas:
                continue
            cor = QColor(camada.cor)
            pena = QPen(cor, 2 if camada.estilo == "linha" else 1.5)
            if camada.estilo == "tracejado":
                pena.setStyle(Qt.DashLine)
            fundo = QColor(cor)
            fundo.setAlpha(60)
            for r in camada.retangulos(self.mascote, self.mundo):
                if camada.estilo == "cheio":
                    p.fillRect(r, fundo)
                    continue
                p.setPen(pena)
                p.setBrush(Qt.NoBrush)
                if r.height() == 0:
                    p.drawLine(r.topLeft(), r.topRight())
                else:
                    p.drawRect(r)
        p.end()


# ---------------- clique que atravessa o mascote ----------------

class Repassador(QObject):
    """No Windows, o clique em pixel transparente da janela do mascote vai para o que está embaixo."""

    def __init__(self, mascote, tela):
        super().__init__(mascote)
        self.mascote, self.tela = mascote, tela
        self.dono = None             # "mascote" ou "tela", do aperto até soltar (a captura do Windows)
        self.sobre = False           # o ponteiro estava num pixel pintado

    def _pintado(self, pos):
        imagem = self.mascote.grab(QRect(pos, QSize(1, 1))).toImage()
        return imagem.pixelColor(0, 0).alpha() > 0

    def eventFilter(self, alvo, e):
        tipo = e.type()
        if tipo not in (*CLIQUES, QEvent.MouseMove, QEvent.MouseButtonRelease):
            return False
        pos = e.position().toPoint()
        if tipo in CLIQUES:
            if self.dono is None:
                self.dono = "mascote" if self.mascote._arrasto is not None or self._pintado(pos) else "tela"
            dono = self.dono
        elif self.dono:
            dono = self.dono
            if tipo == QEvent.MouseButtonRelease:
                self.dono = None
        else:                                        # movimento sem botão
            pintado = self._pintado(pos)
            if self.sobre and not pintado:           # como sair da janela real
                QApplication.sendEvent(self.mascote, QEvent(QEvent.Leave))
            self.sobre = pintado
            dono = "mascote" if pintado else "tela"
        if dono == "mascote":
            return False
        self.tela.tratar_mouse(tipo, self.mascote.mapTo(self.tela, pos), e.button())
        return True


# ---------------- números ----------------

def numeros(m, mundo):
    """Uma informação por linha, para o painel."""
    sim = lambda v: "sim" if v else "não"
    d = m.diagnostico
    detalhe = "-" if not d else (f"{d['detalhe']:.4f} (visto {d['visto']:.0%}, livre: {sim(d['livre'])}; "
                                 f"LIVRE_ATE {rotina.LIVRE_ATE}, SAIR_ACIMA_DE {rotina.SAIR_ACIMA_DE})")
    voo = "-" if m.voo is None else f"{m.voo.vx:.0f}, {m.voo.vy:.0f}"
    return [
        f"modo: {m.modo} (onde: {m.config['onde']}, cena forçada: {m.cena_forcada or '-'})",
        f"estado: {m.estado} (cena: {m.pose['cena'] if m.pose else '-'})",
        f"posição: {m.x()}, {m.y()}",
        f"casa: {m.casa.x()}, {m.casa.y()}",
        f"chão: {m.chao_y} (janela de baixo: {m.janela_topo or '-'})",
        f"na_barra: {sim(m.vigia_vazio.na_barra)} (seguidas: {m.vigia_vazio.seguidas})",
        f"subida: {m.subida} (x_vazio: {m.x_vazio}, x_barra: {m.x_barra})",
        f"detalhe: {detalhe}",
        f"decisão: {d.get('decisao', '-')}",
        f"pulo: {m.pulo[3] if m.pulo else '-'} (voo: {voo}, queda: {sim(m.queda)}, "
        f"embalo: {m.embalo or '-'}, andando: {sim(m.andando)})",
        f"relógio: {mundo.hoje():%d/%m/%Y %H:%M:%S} (velocidade: {mundo.velocidade}x, "
        f"pausado: {sim(mundo.pausado)})",
    ]
