"""claudinho: mascote na área de trabalho que mostra o que cada sessão do Claude Code está fazendo.

Lê os arquivos que o hook.py grava, anima o mascote conforme o estado e empilha um balão por sessão
que terminou ou precisa de você. Clique no balão abre o VS Code daquele projeto.
"""

import json
import random
import sys
import time
from pathlib import Path

from PySide6.QtCore import QEvent, QFileSystemWatcher, QLockFile, QPoint, QRectF, QSettings, Qt, QTimer
from PySide6.QtGui import QAction, QColor, QFont, QFontMetrics, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QToolTip, QWidget

import avisos
import desenho
import sessoes
from hook import pasta_sessoes

PASTA = Path(__file__).resolve().parent
LARGURA, ALTURA = 360, 420                 # espaço para até 9 balões empilhados; o vazio é transparente
MAX_BALOES = 4
COR_BORDA = {"pronto": QColor("#3E9B5B"), "atencao": QColor("#E8553D")}
FUNDO_BALAO = QColor("#FAF9F5")
COR_TEXTO = QColor("#1F1E1D")
NOME_ESTADO = {"trabalhando": "trabalhando", "atencao": "precisa de você", "pronto": "pronto",
               "parado": "parado há muito tempo"}
PADRAO = {"som": True, "som_pronto": "", "som_atencao": "", "telegram": False, "telegram_script": "",
          "ausente_minutos": 5, "tamanho_pixel": 6}


def carregar_config():
    """config.json ao lado do app; valor faltando ou de tipo errado fica com o padrão."""
    try:
        dados = json.loads((PASTA / "config.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        dados = {}
    if not isinstance(dados, dict):
        dados = {}
    def aceita(valor, padrao):
        if isinstance(padrao, bool) or not isinstance(padrao, int):
            return isinstance(valor, type(padrao))
        return isinstance(valor, (int, float)) and not isinstance(valor, bool)    # número: 0.5 min vale
    return {k: dados[k] if aceita(dados.get(k), v) else v for k, v in PADRAO.items()}


class Mascote(QWidget):
    """A janela transparente com o mascote e os balões. Nunca rouba o foco."""

    def __init__(self, config):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(LARGURA, ALTURA)
        self.config = config
        self.px = max(3, min(12, config["tamanho_pixel"]))
        mw, mh = desenho.tamanho(self.px)
        self.area_mascote = QRectF(LARGURA - mw - 8, ALTURA - mh, mw, mh)
        self.fonte = QFont("Segoe UI", 9)

        self.pasta = pasta_sessoes()
        self.pasta.mkdir(parents=True, exist_ok=True)
        self.sessoes, self.vistos, self.conhecidos, self.telegrafados = [], set(), None, set()
        self.estado, self.desde = "ocioso", time.time()
        self.silencio = False
        self.proxima_piscada, self.piscando_ate = time.time() + random.uniform(3, 6), 0.0
        self.baloes = []                                  # [(QRectF, Sessao)] do último desenho
        self._arrasto, self._moveu = None, False

        self.settings = QSettings("claudinho", "claudinho")
        self._posicionar()
        self.vigia = QFileSystemWatcher([str(self.pasta)], self)
        self.vigia.directoryChanged.connect(self.atualizar)
        self._timer(1000, self.atualizar)                 # reserva, caso o vigia perca algum evento
        self._timer(80, self.update)                      # animação (~12 quadros/s, é pixel art)
        self.bandeja = self._criar_bandeja()
        self.atualizar()

    # ---------------- estado ----------------

    def _timer(self, ms, slot):
        timer = QTimer(self)
        timer.timeout.connect(slot)
        timer.start(ms)

    def atualizar(self):
        """Relê as sessões, toca som para alerta novo, ajusta o humor e avisa no Telegram se precisar."""
        lista = sessoes.ler_sessoes(self.pasta)
        if self.conhecidos is None:                       # ao abrir: o que já estava lá conta como visto
            self.conhecidos = {s.chave for s in lista if s.estado in sessoes.ALERTAS}
            self.vistos |= self.conhecidos
        else:
            novos = sessoes.novos_alertas(lista, self.conhecidos)
            if novos and self.config["som"] and not self.silencio:
                atencao = any(s.estado == "atencao" for s in novos)
                avisos.tocar(self.config["som_atencao" if atencao else "som_pronto"])
            self.conhecidos |= {s.chave for s in novos}
        self.sessoes = lista
        self._mudar_estado(sessoes.estado_geral(lista, self.vistos))
        self._telegram()
        if self.bandeja:
            self.bandeja.setToolTip(self._resumo())

    def _mudar_estado(self, novo):
        if novo != self.estado:
            self.estado, self.desde = novo, time.time()

    def _telegram(self):
        """Avisa só o que aconteceu enquanto você já estava longe do teclado, uma vez por evento."""
        if not self.config["telegram"] or self.silencio:
            return
        ocioso = avisos.ocioso_segundos()
        if ocioso < self.config["ausente_minutos"] * 60:
            return
        desde = time.time() - ocioso
        pend = [s for s in sessoes.pendentes(self.sessoes, self.vistos)
                if s.chave not in self.telegrafados and s.ts >= desde]
        if pend:
            texto = "🤖 claudinho\n" + "\n".join(sessoes.frase(s) for s in pend)
            avisos.telegram(self.config["telegram_script"], texto)
            self.telegrafados |= {s.chave for s in pend}

    def _resumo(self):
        if not self.sessoes:
            return "claudinho: nenhuma sessão do Claude Code"
        return "\n".join(f"{s.projeto}: {NOME_ESTADO[s.estado]}" for s in self.sessoes)

    def abrir(self, sessao):
        self.vistos.add(sessao.chave)
        avisos.focar_vscode(sessao.projeto, sessao.cwd)
        self.atualizar()

    def dispensar(self, sessao=None):
        alvo = [sessao] if sessao else sessoes.pendentes(self.sessoes, self.vistos)
        self.vistos |= {s.chave for s in alvo}
        self.atualizar()

    # ---------------- desenho ----------------

    def paintEvent(self, _evento):
        agora = time.time()
        if agora >= self.proxima_piscada:
            self.piscando_ate = agora + 0.15
            self.proxima_piscada = agora + random.uniform(3, 6)
        p = QPainter(self)
        pose = desenho.quadro(self.estado, agora, agora < self.piscando_ate, self.desde)
        desenho.desenhar(p, self.area_mascote.x(), self.area_mascote.y(), self.px, pose)
        self._desenhar_baloes(p)
        p.end()

    def _desenhar_baloes(self, p):
        pend = sessoes.pendentes(self.sessoes, self.vistos)
        textos = [(sessoes.frase(s), s) for s in pend[:MAX_BALOES]]
        if len(pend) > MAX_BALOES:
            textos.append((f"+{len(pend) - MAX_BALOES} (botão direito no mascote para dispensar)", None))
        # quem está trabalhando também aparece, discreto, embaixo dos alertas (o mais perto do mascote)
        trabalhando = [s for s in self.sessoes if s.estado == "trabalhando"]
        textos = [(f"{s.projeto}  ⋯ trabalhando", s) for s in trabalhando[:MAX_BALOES]] + textos
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setFont(self.fonte)
        fm = QFontMetrics(self.fonte)
        self.baloes = []
        base = self.area_mascote.y() - 4                   # acima da folga do pulo e do "!"
        for texto, sessao in textos:
            texto = fm.elidedText(texto, Qt.ElideMiddle, LARGURA - 40)
            discreto = sessao is not None and sessao.estado == "trabalhando"
            w, h = fm.horizontalAdvance(texto) + 22, fm.height() + (6 if discreto else 12)
            caixa = QRectF(LARGURA - w - 6, base - h, w, h)
            borda = COR_BORDA.get(sessao.estado if sessao else "", QColor("#8A8780"))
            p.setPen(QPen(borda, 1 if discreto else 2))
            p.setBrush(QColor(245, 244, 239, 200) if discreto else FUNDO_BALAO)
            p.drawRoundedRect(caixa, 8, 8)
            p.setPen(COR_TEXTO)
            p.drawText(caixa, Qt.AlignCenter, texto)
            if sessao:
                self.baloes.append((caixa, sessao))
            base -= h + 6

    # ---------------- mouse ----------------

    def _balao_em(self, pos):
        return next((s for caixa, s in self.baloes if caixa.contains(pos)), None)

    def mousePressEvent(self, e):
        pos = e.position()
        if e.button() == Qt.LeftButton and self.area_mascote.contains(pos):
            self._arrasto = e.globalPosition().toPoint() - self.pos()
            self._inicio, self._moveu = e.globalPosition().toPoint(), False

    def mouseMoveEvent(self, e):
        if self._arrasto is not None:
            atual = e.globalPosition().toPoint()
            if (atual - self._inicio).manhattanLength() > 4:
                self._moveu = True
            if self._moveu:
                self.move(atual - self._arrasto)

    def mouseReleaseEvent(self, e):
        pos = e.position()
        if self._arrasto is not None and e.button() == Qt.LeftButton:
            self._arrasto = None
            if self._moveu:
                self.settings.setValue("pos", self.pos())
            else:
                pend = sessoes.pendentes(self.sessoes, self.vistos)
                if pend:
                    self.abrir(pend[0])
            return
        sessao = self._balao_em(pos)
        if sessao and e.button() == Qt.LeftButton:
            self.abrir(sessao)
        elif sessao and e.button() == Qt.RightButton:
            self.dispensar(sessao)
        elif e.button() == Qt.RightButton and self.area_mascote.contains(pos):
            self._menu().exec(e.globalPosition().toPoint())

    def event(self, e):
        if e.type() == QEvent.ToolTip:
            if self.area_mascote.contains(e.pos()):
                QToolTip.showText(e.globalPos(), self._resumo(), self)
            else:
                QToolTip.hideText()
            return True
        return super().event(e)

    # ---------------- janela, menu e bandeja ----------------

    def _posicionar(self):
        salvo = self.settings.value("pos")
        if isinstance(salvo, QPoint) and QApplication.screenAt(salvo + QPoint(LARGURA - 40, ALTURA - 20)):
            self.move(salvo)
            return
        g = QApplication.primaryScreen().availableGeometry()
        self.move(g.right() - LARGURA - 16, g.bottom() - ALTURA - 4)

    def _menu(self):
        menu = QMenu(self)
        menu.addAction("Dispensar avisos", self.dispensar)
        silenciar = QAction("Silenciar (som e Telegram)", menu, checkable=True, checked=self.silencio)
        silenciar.toggled.connect(lambda v: setattr(self, "silencio", v))
        menu.addAction(silenciar)
        menu.addAction("Mostrar / esconder", lambda: self.setVisible(not self.isVisible()))
        menu.addSeparator()
        menu.addAction("Sair", QApplication.quit)
        return menu

    def _criar_bandeja(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return None
        imagem = QPixmap(32, 32)
        imagem.fill(Qt.transparent)
        p = QPainter(imagem)
        desenho.desenhar(p, 2, -10, 2, desenho.quadro("ocioso", 0, False, 0))
        p.end()
        bandeja = QSystemTrayIcon(QIcon(imagem), self)
        self._menu_bandeja = self._menu()                 # referência guardada: o Qt não é dono do menu
        bandeja.setContextMenu(self._menu_bandeja)
        bandeja.activated.connect(lambda motivo: motivo == QSystemTrayIcon.Trigger
                                  and self.setVisible(not self.isVisible()))
        bandeja.show()
        return bandeja


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    pasta_sessoes().mkdir(parents=True, exist_ok=True)
    trava = QLockFile(str(pasta_sessoes().parent / "claudinho.lock"))
    if not trava.tryLock(100):
        return 0                                          # já tem um claudinho aberto
    mascote = Mascote(carregar_config())
    mascote.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
