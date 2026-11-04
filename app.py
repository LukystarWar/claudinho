"""claudinho: mascote na área de trabalho que mostra o que cada sessão do Claude Code está fazendo.

Lê os arquivos que o hook.py grava (e os recados do falar.py), anima o mascote conforme o estado e
empilha um balão por sessão. Clique no balão traz o VS Code daquele projeto para a frente.
Cada pacote de animação ou recurso pode ser desligado em Recursos (bandeja ou botão direito).
"""

import json
import random
import sys
import time
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QEvent, QFileSystemWatcher, QLockFile, QPoint, QRectF, QSettings, Qt, QTimer
from PySide6.QtGui import QAction, QColor, QFont, QFontMetrics, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QToolTip, QWidget

import avisos
import cenas
import desenho
import efeitos
import sessoes
from hook import pasta_dados

PASTA = Path(__file__).resolve().parent
APP_PY = PASTA / "app.py"
ARQUIVO_CONFIG = PASTA / "config.json"
LARGURA, ALTURA = 420, 440                 # espaço para balões e mini claudinhos; o vazio é transparente
MAX_BALOES = 4
COR_BORDA = {"pronto": QColor("#3E9B5B"), "atencao": QColor("#E8553D"), "info": QColor("#4A86C5"),
             "trabalhando": QColor("#8A8780"), "oi": QColor("#D97757")}
FUNDO_BALAO = QColor("#FAF9F5")
FUNDO_DISCRETO = QColor(245, 244, 239, 200)
COR_TEXTO = QColor("#1F1E1D")
RECURSOS = {
    "ferramentas": "Animação por ferramenta",
    "interacao": "Interação com o mouse",
    "comemoracao": "Comemoração (confete e fogos)",
    "mini": "Mini claudinhos (outras sessões)",
    "ambiente": "Ambiente (café, noite, gestos)",
    "extras": "Extras (oi, vassoura, suor, malabares, Natal)",
    "titulo_tempo": "Título e tempo nos balões",
    "tela_cheia": "Sumir em tela cheia",
    "discreto": "Modo discreto",
    "andar": "Andar pela barra",
    "falar": "Recados do falar.py",
}
PADRAO = {"som": True, "som_pronto": "", "som_atencao": "", "som_info": "", "telegram": False,
          "telegram_script": "", "ausente_minutos": 15, "telegram_intervalo_minutos": 10, "tamanho_pixel": 6}
DISCRETO_DEPOIS = 600                      # segundos sem nada acontecendo até espiar da borda
ESPIAR_LINHAS = 5
ANDAR_DEPOIS, ANDAR_A_CADA, PASSO = 60, 40, 4
SOM_DO_HUMOR = {"info": "som_info", "pronto": "som_pronto", "atencao": "som_atencao"}


def carregar_config():
    """config.json ao lado do app; valor faltando ou de tipo errado fica com o padrão."""
    try:
        dados = json.loads(ARQUIVO_CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        dados = {}
    if not isinstance(dados, dict):
        dados = {}

    def aceita(valor, padrao):
        if isinstance(padrao, bool) or not isinstance(padrao, int):
            return isinstance(valor, type(padrao))
        return isinstance(valor, (int, float)) and not isinstance(valor, bool)    # número: 0.5 min vale
    config = {k: dados[k] if aceita(dados.get(k), v) else v for k, v in PADRAO.items()}
    pedidos = dados.get("recursos") if isinstance(dados.get("recursos"), dict) else {}
    config["recursos"] = {k: pedidos[k] if isinstance(pedidos.get(k), bool) else True for k in RECURSOS}
    return config


def salvar_recursos(recursos):
    """Grava só a chave "recursos" no config.json, preservando o resto do arquivo."""
    try:
        dados = json.loads(ARQUIVO_CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        dados = {}
    dados["recursos"] = dict(recursos)
    ARQUIVO_CONFIG.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class Mascote(QWidget):
    """A janela transparente com o mascote e os balões. Nunca rouba o foco."""

    def __init__(self, config):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setMouseTracking(True)
        self.setFixedSize(LARGURA, ALTURA)
        self.config = config
        self.px = int(max(3, min(12, config["tamanho_pixel"])))
        mw, mh = desenho.tamanho(self.px)
        self.base_mascote = QRectF(LARGURA - mw - 8, ALTURA - mh, mw, mh)
        self.fonte = QFont("Segoe UI", 9)

        dados = pasta_dados()
        self.pasta, self.pasta_recados = dados / "sessoes", dados / "recados"
        for pasta in (self.pasta, self.pasta_recados):
            pasta.mkdir(parents=True, exist_ok=True)
        self.sessoes, self.vistos, self.conhecidos, self.saudados = [], set(), None, set()
        self.recados, self.recados_conhecidos = [], None
        self.telegrafados, self.ultimo_telegram = set(), 0.0
        self.titulos = {}                                 # id -> (título, quando foi lido)
        self.estado, self.desde = "ocioso", time.time()
        self.silencio = False
        self.proxima_piscada, self.piscando_ate = time.time() + random.uniform(3, 6), 0.0
        self.baloes, self.minis = [], []                  # áreas clicáveis do último desenho
        self._arrasto, self._moveu, self._inicio = None, False, QPoint()
        self.interacao, self.interacao_desde, self.hover_desde = "", 0.0, None
        self.festa, self.oi = (0.0, False), (0.0, "")
        self.espiar, self.ultimo_movimento = 0.0, time.time()
        self.andando, self.alvo_x, self.proximo_passeio = False, 0, time.time() + ANDAR_A_CADA
        self.escondido_tela_cheia = False

        self.settings = QSettings("claudinho", "claudinho")
        self._posicionar()
        self.casa = self.pos()
        self.vigia = QFileSystemWatcher([str(self.pasta), str(self.pasta_recados)], self)
        self.vigia.directoryChanged.connect(self.atualizar)
        self._timer(1000, self.atualizar)                 # reserva, caso o vigia perca algum evento
        self._timer(80, self.tick)                        # animação (~12 quadros/s, é pixel art)
        self.bandeja = self._criar_bandeja()
        self.atualizar()

    # ---------------- estado ----------------

    def _timer(self, ms, slot):
        timer = QTimer(self)
        timer.timeout.connect(slot)
        timer.start(ms)

    def recurso(self, chave):
        return self.config["recursos"].get(chave, True)

    def area(self):
        """Onde o mascote está agora (desce quando está espiando)."""
        return self.base_mascote.translated(0, self.espiar)

    def trabalhando(self):
        return [s for s in self.sessoes if s.estado == "trabalhando"]

    def atualizar(self):
        """Relê sessões e recados, toca som para o que é novo, ajusta o humor, Telegram e tela cheia."""
        agora = time.time()
        lista = sessoes.ler_sessoes(self.pasta, agora)
        if self.conhecidos is None:                       # ao abrir: o que já estava lá conta como visto
            self.conhecidos = {s.chave for s in lista if s.estado in sessoes.ALERTAS}
            self.vistos |= self.conhecidos
            self.saudados = {s.chave for s in lista if s.evento == "SessionStart"}
        else:
            novos = sessoes.novos_alertas(lista, self.conhecidos)
            if novos:
                self._som("som_atencao" if any(s.estado == "atencao" for s in novos) else "som_pronto")
                prontos = [s for s in novos if s.estado == "pronto"]
                if prontos and self.recurso("comemoracao"):
                    self.festa = (agora, any(s.ts - s.inicio > 600 for s in prontos))
            self.conhecidos |= {s.chave for s in novos}
            for s in lista:
                if s.evento == "SessionStart" and s.chave not in self.saudados:
                    self.saudados.add(s.chave)
                    self.oi = (agora, s.projeto)
        self.sessoes = lista
        self._ler_recados(agora)
        self._mudar_estado(sessoes.estado_geral(lista, self.vistos))
        if self.estado != "ocioso" or self.recados:
            self.ultimo_movimento = agora
        self._telegram(agora)
        self._tela_cheia()
        if self.bandeja:
            self.bandeja.setToolTip(self._resumo()[:120])

    def _ler_recados(self, agora):
        if not self.recurso("falar"):
            self.recados = []
            return
        recados, lixo = sessoes.ler_recados(self.pasta_recados, agora)
        for arquivo in lixo:
            arquivo.unlink(missing_ok=True)
        if self.recados_conhecidos is None:
            self.recados_conhecidos = {r.chave for r in recados}
        novos = [r for r in recados if r.chave not in self.recados_conhecidos]
        if novos:
            humor = "atencao" if any(r.humor == "atencao" for r in novos) else novos[-1].humor
            self._som(SOM_DO_HUMOR[humor])
            self.recados_conhecidos |= {r.chave for r in novos}
        self.recados = recados

    def _som(self, chave):
        if self.config["som"] and not self.silencio:
            avisos.tocar(self.config.get(chave))

    def _mudar_estado(self, novo):
        if novo != self.estado:
            self.estado, self.desde = novo, time.time()

    def _titulo(self, sessao):
        """Título da conversa com cache: relê a cada 30 s enquanto vazio, e a cada 5 min depois."""
        if not self.recurso("titulo_tempo") or not sessao.transcript:
            return ""
        agora = time.time()
        guardado = self.titulos.get(sessao.id)
        if guardado and agora - guardado[1] < (300 if guardado[0] else 30):
            return guardado[0]
        titulo = sessoes.titulo(sessao.transcript)
        self.titulos[sessao.id] = (titulo, agora)
        return titulo

    def _frase(self, sessao, agora):
        return sessoes.frase(sessao, self._titulo(sessao), agora, com_tempo=self.recurso("titulo_tempo"))

    def _telegram(self, agora):
        """Agrupado: só com você longe há `ausente_minutos`, uma mensagem a cada `telegram_intervalo_minutos`."""
        if not self.config["telegram"] or self.silencio:
            return
        itens = sessoes.pendentes(self.sessoes, self.vistos) + list(self.recados)
        enviar = sessoes.para_telegram(itens, self.telegrafados, avisos.ocioso_segundos(), agora,
                                       self.ultimo_telegram, self.config["ausente_minutos"] * 60,
                                       self.config["telegram_intervalo_minutos"] * 60)
        if not enviar:
            return
        linhas = []
        for item in enviar:
            if isinstance(item, sessoes.Recado):
                linhas.append(f"💬 {item.texto}")
                continue
            linhas.append(self._frase(item, agora))
            if item.estado == "pronto" and item.resumo:
                linhas.append(f"    {item.resumo[:150]}")
        if avisos.telegram(self.config["telegram_script"], "🤖 claudinho\n" + "\n".join(linhas)):
            self.telegrafados |= {i.chave for i in enviar}
            self.ultimo_telegram = agora

    def _tela_cheia(self):
        cheia = self.recurso("tela_cheia") and avisos.tela_cheia()
        if cheia and self.isVisible():
            self.hide()
            self.escondido_tela_cheia = True
        elif not cheia and self.escondido_tela_cheia:
            self.escondido_tela_cheia = False
            self.show()

    def _resumo(self):
        if not self.sessoes:
            return "claudinho: nenhuma sessão do Claude Code"
        agora, linhas = time.time(), []
        for s in self.sessoes:
            linhas.append(self._frase(s, agora))
            if s.estado == "pronto" and s.resumo:
                linhas.append(f"    {s.resumo[:120]}")
        return "\n".join(linhas)

    def abrir(self, sessao):
        self.vistos.add(sessao.chave)
        avisos.focar_vscode(sessao.projeto, sessao.cwd)
        self.atualizar()

    def apagar_recado(self, recado):
        (self.pasta_recados / f"{recado.id}.json").unlink(missing_ok=True)
        self.atualizar()

    def dispensar(self, sessao=None):
        if sessao is None:
            for recado in self.recados:
                (self.pasta_recados / f"{recado.id}.json").unlink(missing_ok=True)
        alvo = [sessao] if sessao else sessoes.pendentes(self.sessoes, self.vistos)
        self.vistos |= {s.chave for s in alvo}
        self.atualizar()

    # ---------------- animação, andar e espiar ----------------

    def tick(self):
        agora = time.time()
        duracao = cenas.DURACAO_INTERACAO.get(self.interacao)
        if duracao and agora - self.interacao_desde > duracao:
            self.interacao = ""
        if (self.recurso("interacao") and self.hover_desde and self._arrasto is None
                and agora - self.hover_desde > 0.3 and self.interacao == ""):
            self.interacao, self.interacao_desde = "carinho", agora
        espiar = (self.recurso("discreto") and agora - self.ultimo_movimento > DISCRETO_DEPOIS
                  and self.hover_desde is None and self._arrasto is None)
        alvo = ESPIAR_LINHAS * self.px if espiar else 0.0
        self.espiar += max(-3.0, min(1.5, alvo - self.espiar))   # desce devagar, sobe rápido
        self._andar(agora)
        self.update()

    def _andar(self, agora):
        ocupado = self.estado != "ocioso" or bool(self.recados)
        if self.andando:
            passo = PASSO * (3 if ocupado else 1)
            x = self.x()
            if abs(self.alvo_x - x) <= passo:
                self.move(self.alvo_x, self.y())
                self.andando = False
                self.proximo_passeio = agora + ANDAR_A_CADA * random.uniform(0.7, 1.3)
            else:
                self.move(x + (passo if self.alvo_x > x else -passo), self.y())
            return
        if self._arrasto is not None:
            return
        if ocupado and self.x() != self.casa.x():         # algo aconteceu: volta para casa
            self.alvo_x, self.andando = self.casa.x(), True
            return
        if (not self.recurso("andar") or ocupado or self.hover_desde or self.espiar > 0
                or agora - self.desde < ANDAR_DEPOIS or agora < self.proximo_passeio):
            return
        tela = QApplication.screenAt(self.geometry().center()) or QApplication.primaryScreen()
        g = tela.availableGeometry()
        minimo = max(g.left() - int(self.base_mascote.x()), self.casa.x() - 200)
        maximo = min(g.right() - int(self.base_mascote.right()), self.casa.x() + 200)
        alvo = self.x() + random.choice((-1, 1)) * random.randint(30, 120)
        self.alvo_x, self.andando = max(minimo, min(maximo, alvo)), True

    # ---------------- desenho ----------------

    def _contexto(self, agora):
        trab = self.trabalhando()
        recente = trab[0] if trab else None
        hoje = datetime.now()
        return cenas.Contexto(
            estado=self.estado, t=agora, desde=self.desde, piscando=agora < self.piscando_ate,
            ferramenta=recente.ferramenta if recente and recente.evento == "PostToolUse" else "",
            ferramenta_ts=recente.ts if recente else 0.0, n_trabalhando=len(trab),
            duracao=max((agora - s.inicio for s in trab), default=0.0),
            subagente_ts=max((s.subagente_ts for s in trab), default=0.0),
            compactando_ts=max((s.compactando_ts for s in self.sessoes), default=0.0),
            oi_ts=self.oi[0], hora=hoje.hour, mes=hoje.month, interacao=self.interacao,
            interacao_desde=self.interacao_desde, andando=self.andando, recursos=self.config["recursos"])

    def paintEvent(self, _evento):
        agora = time.time()
        if agora >= self.proxima_piscada:
            self.piscando_ate = agora + 0.15
            self.proxima_piscada = agora + random.uniform(3, 6)
        p = QPainter(self)
        area = self.area()
        self._desenhar_minis(p, agora, area)
        desenho.desenhar(p, area.x(), area.y(), self.px, desenho.quadro(self._contexto(agora)))
        if self.recurso("comemoracao"):
            efeitos.desenhar(p, area.center().x(), area.y() + desenho.FOLGA * self.px, self.px,
                             self.festa[0], agora, self.festa[1])
        self._desenhar_baloes(p, agora, area)
        p.end()

    def _desenhar_minis(self, p, agora, area):
        """Um claudinho pequeno para cada outra sessão trabalhando (até 3)."""
        self.minis = []
        if not self.recurso("mini"):
            return
        mpx = max(2, self.px // 2)
        mw, mh = desenho.tamanho(mpx)
        sem_extras = {**self.config["recursos"], "extras": False}
        for i, s in enumerate(self.trabalhando()[1:4]):
            x = area.x() - 11 * self.px - (i + 1) * (mw + 4)
            y = area.bottom() - mh
            ctx = cenas.Contexto(estado="trabalhando", t=agora + i * 1.7, desde=s.inicio,
                                 ferramenta=s.ferramenta if s.evento == "PostToolUse" else "",
                                 ferramenta_ts=s.ts + i * 1.7, recursos=sem_extras)
            desenho.desenhar(p, x, y, mpx, desenho.quadro(ctx))
            self.minis.append((QRectF(x, y + desenho.FOLGA * mpx, mw, mh - desenho.FOLGA * mpx), s))

    def _desenhar_baloes(self, p, agora, area):
        itens = []                                        # (texto, cor, discreto, alvo), de baixo para cima
        if self.oi[0] and agora - self.oi[0] < cenas.OI_POR and self.recurso("extras"):
            itens.append((f"oi, {self.oi[1]}!", "oi", True, None))
        itens += [(self._frase(s, agora), "trabalhando", True, ("sessao", s))
                  for s in self.trabalhando()[:MAX_BALOES]]
        itens += [(f"💬 {r.texto}", r.humor, False, ("recado", r)) for r in self.recados[-MAX_BALOES:]]
        pend = sessoes.pendentes(self.sessoes, self.vistos)
        itens += [(self._frase(s, agora), s.estado, False, ("sessao", s)) for s in pend[:MAX_BALOES]]
        if len(pend) > MAX_BALOES:
            itens.append((f"+{len(pend) - MAX_BALOES} (botão direito no mascote para dispensar)",
                          "trabalhando", False, None))
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setFont(self.fonte)
        fm = QFontMetrics(self.fonte)
        self.baloes = []
        base = area.y() - 4                               # acima da folga do pulo e do "!"
        for texto, cor, discreto, alvo in itens:
            texto = fm.elidedText(texto, Qt.ElideMiddle, LARGURA - 40)
            w, h = fm.horizontalAdvance(texto) + 22, fm.height() + (6 if discreto else 12)
            caixa = QRectF(LARGURA - w - 6, base - h, w, h)
            p.setPen(QPen(COR_BORDA.get(cor, COR_BORDA["trabalhando"]), 1 if discreto else 2))
            p.setBrush(FUNDO_DISCRETO if discreto else FUNDO_BALAO)
            p.drawRoundedRect(caixa, 8, 8)
            p.setPen(COR_TEXTO)
            p.drawText(caixa, Qt.AlignCenter, texto)
            if alvo:
                self.baloes.append((caixa, alvo))
            base -= h + 6

    # ---------------- mouse ----------------

    def _balao_em(self, pos):
        return next((alvo for caixa, alvo in self.baloes if caixa.contains(pos)), None)

    def _interagir(self, tipo):
        if self.recurso("interacao"):
            self.interacao, self.interacao_desde = tipo, time.time()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self.area().contains(e.position()):
            self._arrasto = e.globalPosition().toPoint() - self.pos()
            self._inicio, self._moveu = e.globalPosition().toPoint(), False

    def mouseMoveEvent(self, e):
        if self._arrasto is not None:
            atual = e.globalPosition().toPoint()
            if not self._moveu and (atual - self._inicio).manhattanLength() > 4:
                self._moveu, self.andando = True, False
                self._interagir("arrastando")
            if self._moveu:
                self.move(atual - self._arrasto)
            return
        if self.area().contains(e.position()):
            if self.hover_desde is None:
                self.hover_desde = time.time()
        else:
            self._sair_do_mascote()

    def leaveEvent(self, _e):
        self._sair_do_mascote()

    def _sair_do_mascote(self):
        self.hover_desde = None
        if self.interacao == "carinho":
            self.interacao = ""

    def mouseReleaseEvent(self, e):
        pos = e.position()
        if self._arrasto is not None and e.button() == Qt.LeftButton:
            self._arrasto = None
            if self._moveu:
                self.settings.setValue("pos", self.pos())
                self.casa = self.pos()
                self._interagir("soltou")
                return
            pend = sessoes.pendentes(self.sessoes, self.vistos)
            if pend:
                self.abrir(pend[0])
            elif self.recados:
                self.apagar_recado(self.recados[-1])
            else:
                self._interagir("cutucou")
            return
        alvo = self._balao_em(pos)
        if alvo:
            tipo, item = alvo
            if tipo == "recado":
                self.apagar_recado(item)
            elif e.button() == Qt.LeftButton:
                self.abrir(item)
            elif e.button() == Qt.RightButton:
                self.dispensar(item)
        elif e.button() == Qt.RightButton and self.area().contains(pos):
            menu = QMenu(self)
            self._preencher_menu(menu)
            menu.exec(e.globalPosition().toPoint())

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton and self.area().contains(e.position()):
            self._interagir("danca")

    def event(self, e):
        if e.type() == QEvent.ToolTip:
            pos = e.position() if hasattr(e, "position") else e.pos()
            mini = next((s for caixa, s in self.minis if caixa.contains(pos)), None)
            if self.area().contains(pos):
                QToolTip.showText(e.globalPos(), self._resumo(), self)
            elif mini:
                QToolTip.showText(e.globalPos(), self._frase(mini, time.time()), self)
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
        self.move(g.right() - LARGURA - 16, g.bottom() - ALTURA + 1)   # encostado na barra de tarefas

    def _mudar_recurso(self, chave, ligado):
        self.config["recursos"][chave] = ligado
        salvar_recursos(self.config["recursos"])
        self.atualizar()

    def _preencher_menu(self, menu):
        menu.clear()
        menu.addAction("Dispensar avisos", self.dispensar)
        silenciar = QAction("Silenciar (som e Telegram)", menu, checkable=True, checked=self.silencio)
        silenciar.toggled.connect(lambda v: setattr(self, "silencio", v))
        menu.addAction(silenciar)
        submenu = menu.addMenu("Recursos")
        for chave, nome in RECURSOS.items():
            acao = QAction(nome, submenu, checkable=True, checked=self.recurso(chave))
            acao.toggled.connect(lambda v, c=chave: self._mudar_recurso(c, v))
            submenu.addAction(acao)
        inicio = QAction("Iniciar com o Windows", menu, checkable=True,
                         checked=avisos.inicia_com_windows(APP_PY))
        inicio.toggled.connect(lambda v: avisos.definir_inicio_com_windows(v, APP_PY))
        menu.addAction(inicio)
        menu.addAction("Mostrar / esconder", lambda: self.setVisible(not self.isVisible()))
        menu.addSeparator()
        menu.addAction("Sair", QApplication.quit)

    def _criar_bandeja(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return None
        imagem = QPixmap(32, 32)
        imagem.fill(Qt.transparent)
        p = QPainter(imagem)
        desenho.desenhar(p, 2, -10, 2, desenho.quadro(cenas.Contexto(t=4.0)))
        p.end()
        bandeja = QSystemTrayIcon(QIcon(imagem), self)
        self._menu_bandeja = QMenu()                      # referência guardada: o Qt não é dono do menu
        self._menu_bandeja.aboutToShow.connect(lambda: self._preencher_menu(self._menu_bandeja))
        self._preencher_menu(self._menu_bandeja)
        bandeja.setContextMenu(self._menu_bandeja)
        bandeja.activated.connect(lambda motivo: motivo == QSystemTrayIcon.Trigger
                                  and self.setVisible(not self.isVisible()))
        bandeja.show()
        return bandeja


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    pasta_dados().mkdir(parents=True, exist_ok=True)
    trava = QLockFile(str(pasta_dados() / "claudinho.lock"))
    if not trava.tryLock(100):
        return 0                                          # já tem um claudinho aberto
    mascote = Mascote(carregar_config())
    mascote.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
