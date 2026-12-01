"""O mundo de mentira do sandbox: relógio virtual, área de trabalho desenhada e efeitos só anotados.

`MundoFalso` tem os mesmos métodos do `mundo.Mundo`, mas **não herda** dele: método esquecido aqui dá erro em
vez de chamar o Windows de verdade. O teste `test_falso_cobre_todo_o_mundo` cobra a lista.
"""

import calendar
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QRect, QSettings
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QApplication

UM_QUADRO = 0.08                  # s virtuais: um tick do mascote
MAX_EVENTOS, MAX_FOTOS = 200, 20


class TimerFalso:
    """Só os métodos do QTimer que o mascote usa, disparando no tempo virtual."""

    def __init__(self, mundo, ms, slot):
        self.mundo, self.ms, self.slot = mundo, ms, slot
        self.proximo = None

    def start(self, ms=None):
        if ms is not None:
            self.ms = ms
        self.proximo = self.mundo.t + self.ms / 1000

    def stop(self):
        self.proximo = None

    def isActive(self):
        return self.proximo is not None


@dataclass
class Bloco:
    id: int
    tipo: str                     # "texto" ou "janela"
    x: int
    y: int
    w: int
    h: int
    titulo: str = ""
    exe: str = "notepad.exe"
    maximizada: bool = False


@dataclass
class AreaDeTrabalho:
    largura: int = 1280
    altura: int = 720
    barra: int = 48
    blocos: list = field(default_factory=list)       # o último é o da frente
    frente: int | str | None = None                  # id da janela, "barra" ou None (área de trabalho)
    _ultimo_id: int = 0

    def geometria(self):
        return QRect(0, 0, self.largura, self.altura)

    def util(self):
        return QRect(0, 0, self.largura, self.altura - self.barra)

    def retangulo(self, b):
        return self.util() if b.maximizada else QRect(b.x, b.y, b.w, b.h)

    def novo(self, tipo, x=None, y=None):
        k = len(self.blocos)
        self._ultimo_id += 1
        canto, w, h = (80, 480, 320) if tipo == "janela" else (200, 240, 96)
        bloco = Bloco(self._ultimo_id, tipo, canto + 24 * k if x is None else x,
                      canto + 24 * k if y is None else y, w, h,
                      f"Janela {self._ultimo_id}" if tipo == "janela" else "")
        self.blocos.append(bloco)
        return bloco

    def bloco_em(self, x, y):
        return next((b for b in reversed(self.blocos) if self.retangulo(b).contains(x, y)), None)

    def trazer_para_frente(self, b):
        self.blocos.remove(b)
        self.blocos.append(b)
        if b.tipo == "janela":
            self.frente = b.id

    def remover(self, b):
        self.blocos.remove(b)
        if self.frente == b.id:
            self.frente = None

    def janela_no_ponto(self, x, y):
        """(programa, (esquerda, topo, direita, base)) como o RECT do Windows: direita e base de fora."""
        for b in reversed(self.blocos):
            r = self.retangulo(b)
            if b.tipo == "janela" and r.contains(x, y):
                return b.exe, (r.x(), r.y(), r.x() + r.width(), r.y() + r.height())
        return "", None

    def janela_da_frente(self):
        for b in self.blocos:
            if b.id == self.frente and b.tipo == "janela" and not b.maximizada:
                return b.x, b.y, b.x + b.w, b.y + b.h
        return None

    def frente_neutra(self):
        return self.frente == "barra"


class TelaFalsa:
    """O que o app recebe de `tela_em`: a foto é o widget da tela de mentira (as hitboxes ficam fora)."""

    def __init__(self, mundo):
        self.mundo = mundo
        self.fotos = []                              # [(instante, retângulo)] das últimas fotos

    def geometry(self):
        return self.mundo.area.geometria()

    def availableGeometry(self):
        return self.mundo.area.util()

    def devicePixelRatio(self):
        return 1.0

    def grabWindow(self, _id, x, y, w, h):
        retangulo = QRect(x, y, w, h)
        self.fotos = self.fotos[1 - MAX_FOTOS:] + [(self.mundo.t, retangulo)]
        return self.mundo.widget.grab(retangulo)


class MundoFalso:
    def __init__(self, area, pasta, sincrono=False, inicio=None):
        self.area, self.pasta, self.sincrono = area, Path(pasta), sincrono
        # começa no relógio real (ou no instante pedido, nos testes) e só anda quando mandam
        self.t = time.time() if inicio is None else inicio
        self.velocidade, self.pausado = 1.0, False
        self.hora = self.dia = self.mes = None       # None: o do relógio virtual
        self.ocioso, self.cheia = 0.0, False
        self.musica = False
        self.widget = None                           # a TelaWidget, posta por quem monta o sandbox
        self.tela = TelaFalsa(self)
        self.timers = []
        self.eventos = []                            # [(instante, tipo, detalhe)]
        self.config_gravada = {}
        self._avancando = False

    # ---------------- relógio ----------------

    def agora(self):
        return self.t

    def agora_do_mouse(self):
        return time.time()                           # arremesso igual em câmera lenta e pausado

    def hoje(self):
        d = datetime.fromtimestamp(self.t)
        mes = d.month if self.mes is None else self.mes
        dia = min(d.day if self.dia is None else self.dia, calendar.monthrange(d.year, mes)[1])
        return d.replace(month=mes, day=dia, hour=d.hour if self.hora is None else self.hora)

    def timer(self, dono, ms, slot, ligado=True):
        timer = TimerFalso(self, ms, slot)
        self.timers.append(timer)
        if ligado:
            timer.start()
        return timer

    def em_segundo_plano(self, funcao, *args):
        if self.sincrono:
            funcao(*args)
        else:
            threading.Thread(target=funcao, args=args, daemon=True).start()

    def avancar(self, segundos, processar=True):
        """Anda o tempo virtual disparando os timers em ordem (empate: ordem de criação)."""
        if self._avancando:                          # um slot abriu um laço de eventos (menu): não reentra
            return
        self._avancando = True
        try:
            fim = self.t + segundos
            while True:
                vencidos = [t for t in self.timers if t.isActive() and t.proximo <= fim + 1e-6]
                if not vencidos:
                    break
                timer = min(vencidos, key=lambda t: t.proximo)
                self.t = timer.proximo
                timer.proximo += timer.ms / 1000
                timer.slot()
                if processar:
                    QApplication.processEvents()
            self.t = fim
        finally:
            self._avancando = False

    def passo_real(self, ms_reais):
        if not self.pausado:
            self.avancar(ms_reais / 1000 * self.velocidade, processar=False)

    def um_quadro(self):
        self.avancar(UM_QUADRO)

    # ---------------- tela, janelas e cursor ----------------

    def tela_em(self, *pontos, padrao=True):
        if padrao or any(self.area.geometria().contains(p) for p in pontos):
            return self.tela
        return None

    def janela_no_ponto(self, x, y):
        return self.area.janela_no_ponto(x, y)

    def janela_da_frente(self):
        return self.area.janela_da_frente()

    def frente_neutra(self):
        return self.area.frente_neutra()

    def tela_cheia(self):
        return self.cheia

    def ocioso_segundos(self):
        return self.ocioso

    def spotify_tocando(self):
        return self.musica

    def cursor(self):
        return QCursor.pos()                         # o cursor é o de verdade: o mascote está debaixo dele

    # ---------------- arquivos (só a pasta temporária) ----------------

    def pasta_dados(self):
        return self.pasta

    def settings(self):
        return QSettings(str(self.pasta / "settings.ini"), QSettings.IniFormat)

    def salvar_chave(self, chave, valor):
        self.config_gravada[chave] = valor
        self._anotar("salvar_chave", f"{chave}={valor!r}"[:60])

    # ---------------- efeitos: só anotam ----------------

    def _anotar(self, tipo, detalhe=""):
        self.eventos = self.eventos[1 - MAX_EVENTOS:] + [(self.t, tipo, detalhe)]

    def tocar(self, caminho):
        self._anotar("som", Path(caminho).name)

    def telegram(self, script, texto):
        self._anotar("telegram", texto[:60])
        return True                                  # o app marca como enviado

    def focar_vscode(self, projeto, cwd):
        self._anotar("vscode", projeto)
        return True

    def buscar_clima(self, latitude, longitude):
        self._anotar("clima")
        return None

    def inicia_com_windows(self, app_py):
        self._anotar("inicio_com_windows", "consulta")
        return False

    def definir_inicio_com_windows(self, ligado, app_py):
        self._anotar("inicio_com_windows", "ligar" if ligado else "desligar")
        return True

    def registrar_atalho(self, janela, texto):
        self._anotar("atalho", texto)
        return False

    def manter_no_topo(self, janela):
        self._anotar("manter_no_topo")

    def bandeja_disponivel(self):
        return False
