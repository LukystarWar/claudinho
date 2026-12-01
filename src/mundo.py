"""O mundo fora da janela do mascote: tela, janelas, cursor, relógio, timers, arquivos e efeitos.

O `app.Mascote` só fala com isso por `self.mundo`. Aqui cada método apenas repassa para o que já existe; o
sandbox (`scripts/sandbox_mundo.py`) tem um `MundoFalso` com os mesmos métodos.
"""

import threading
import time
from datetime import datetime

from PySide6.QtCore import QSettings, QTimer
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QApplication, QSystemTrayIcon

import avisos
import hook


class Mundo:
    """O construtor não toca no Qt: roda na importação, antes de existir QApplication."""

    def __init__(self, salvar=None):
        self._salvar = salvar                             # função (chave, valor) que grava no config.json

    # ---------------- relógio, timers e threads ----------------

    def agora(self):
        return time.time()

    def agora_do_mouse(self):
        """Relógio das amostras do arrasto: sempre o tempo real, mesmo no sandbox."""
        return time.time()

    def hoje(self):
        return datetime.now()

    def timer(self, dono, ms, slot, ligado=True):
        timer = QTimer(dono)
        timer.timeout.connect(slot)
        if ligado:
            timer.start(ms)
        return timer

    def em_segundo_plano(self, funcao, *args):
        threading.Thread(target=funcao, args=args, daemon=True).start()

    # ---------------- tela, janelas e cursor ----------------

    def tela_em(self, *pontos, padrao=True):
        """A tela do primeiro ponto que cai em alguma; senão a principal (ou None com padrao=False)."""
        for ponto in pontos:
            tela = QApplication.screenAt(ponto)
            if tela:
                return tela
        return QApplication.primaryScreen() if padrao else None

    def janela_no_ponto(self, x, y):
        return avisos.janela_no_ponto(x, y)

    def janela_da_frente(self):
        return avisos.janela_da_frente()

    def frente_neutra(self):
        return avisos.frente_neutra()

    def tela_cheia(self):
        return avisos.tela_cheia()

    def ocioso_segundos(self):
        return avisos.ocioso_segundos()

    def spotify_tocando(self):
        return avisos.spotify_tocando()

    def cursor(self):
        return QCursor.pos()

    # ---------------- arquivos do usuário ----------------

    def pasta_dados(self):
        return hook.pasta_dados()

    def settings(self):
        return QSettings("claudinho", "claudinho")

    def salvar_chave(self, chave, valor):
        if self._salvar:
            self._salvar(chave, valor)

    # ---------------- efeitos ----------------

    def tocar(self, caminho):
        return avisos.tocar(caminho)

    def telegram(self, script, texto):
        return avisos.telegram(script, texto)

    def focar_vscode(self, projeto, cwd):
        return avisos.focar_vscode(projeto, cwd)

    def buscar_clima(self, latitude, longitude):
        return avisos.buscar_clima(latitude, longitude)

    def inicia_com_windows(self, app_py):
        return avisos.inicia_com_windows(app_py)

    def definir_inicio_com_windows(self, ligado, app_py):
        return avisos.definir_inicio_com_windows(ligado, app_py)

    def registrar_atalho(self, janela, texto):
        return avisos.registrar_atalho(int(janela.winId()), texto)

    def manter_no_topo(self, janela):
        avisos.manter_no_topo(int(janela.winId()))

    def bandeja_disponivel(self):
        return QSystemTrayIcon.isSystemTrayAvailable()
