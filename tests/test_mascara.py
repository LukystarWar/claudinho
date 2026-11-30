import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from PySide6.QtWidgets import QApplication

import cenas
import desenho

APP = QApplication.instance() or QApplication([])
T = 1000.0


def caixa(**contexto):
    pose = desenho.quadro(cenas.Contexto(t=T + 1, desde=T, **contexto))
    return desenho.caixa_pintada(pose, 300, 300, 6, 420, 440)


def test_caixa_pintada_cobre_o_corpo():
    c = caixa()
    assert c.left() <= 300 + 2 * 6 and c.right() >= 300 + 12 * 6
    assert c.bottom() >= 300 + (desenho.FOLGA + 8) * 6


def test_caixa_pintada_cresce_com_os_acessorios():
    parado = caixa()
    detetive = caixa(estado="trabalhando", ferramenta="Read", ferramenta_ts=T)
    clones = caixa(estado="trabalhando", ferramenta="Agent", ferramenta_ts=T)
    assert detetive.left() < parado.left() - 2 * 6          # a lupa fica à esquerda do corpo
    assert clones.left() < parado.left() - 2 * 6
