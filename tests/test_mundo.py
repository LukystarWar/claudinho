"""O app só fala com tela, Windows, relógio e arquivos do usuário por `self.mundo`."""
import inspect
import json
import os
import re
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QObject, QPoint
from PySide6.QtWidgets import QApplication

import app
import mundo
import sandbox_mundo

APP = QApplication.instance() or QApplication([])

SRC = Path(__file__).resolve().parent.parent / "src"
FONTES = {"app": (SRC / "app.py").read_text(encoding="utf-8").split("\ndef main(")[0],
          "movimento": (SRC / "movimento.py").read_text(encoding="utf-8")}
PROIBIDOS = ("time.time(", "datetime.now(", "QApplication.screenAt", "QApplication.primaryScreen",
             "QCursor.pos", "QSettings(", "QTimer(", "threading.Thread", ".winId(")


def test_app_e_movimento_so_falam_com_o_mundo():
    for nome, fonte in FONTES.items():
        for proibido in PROIBIDOS:
            assert proibido not in fonte, (nome, proibido)
        assert set(re.findall(r"avisos\.(\w+)", fonte)) <= {"eh_atalho"}, nome
        for funcao in ("salvar_chave", "pasta_dados"):            # só pelo mundo
            assert not re.findall(rf"(?<!def )(?<!mundo\.)\b{funcao}\(", fonte), (nome, funcao)


def test_mundo_real_repassa():
    m = mundo.Mundo()
    assert abs(m.agora() - time.time()) < 1 and abs(m.agora_do_mouse() - time.time()) < 1
    assert m.tela_em() is QApplication.primaryScreen()
    assert m.tela_em(QPoint(-99999, -99999), padrao=False) is None
    dono = QObject()
    assert m.timer(dono, 50, lambda: None).isActive()
    parado = m.timer(dono, 50, lambda: None, ligado=False)
    assert not parado.isActive() and parado.parent() is dono


def test_mundo_real_do_app_grava_no_config(monkeypatch, tmp_path):
    monkeypatch.setattr(app, "ARQUIVO_CONFIG", tmp_path / "config.json")
    app.mundo_real().salvar_chave("onde", "topo")
    assert json.loads((tmp_path / "config.json").read_text(encoding="utf-8")) == {"onde": "topo"}


def test_falso_cobre_todo_o_mundo():
    publicos = {n for n in dir(mundo.Mundo) if not n.startswith("_")}
    assert publicos <= set(dir(sandbox_mundo.MundoFalso))
    assert not issubclass(sandbox_mundo.MundoFalso, mundo.Mundo)
    for nome in publicos:
        real = inspect.signature(getattr(mundo.Mundo, nome))
        falso = inspect.signature(getattr(sandbox_mundo.MundoFalso, nome))
        assert list(real.parameters) == list(falso.parameters), nome
