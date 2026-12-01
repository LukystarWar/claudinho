import json
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication

import app
import cenas
import desenho
import roupas

APP = QApplication.instance() or QApplication([])


def link():
    return roupas.carregar(app.PASTA_ROUPAS)["link"]


def pose(roupa=None, **campos):
    return desenho.quadro(cenas.Contexto(t=4.0, roupa=roupa, **campos))


def pintar(p_):
    imagem = QImage(180, 140, QImage.Format_ARGB32)
    imagem.fill(Qt.transparent)
    p = QPainter(imagem)
    desenho.desenhar(p, 48, 0, 6, p_)
    p.end()
    return imagem


def test_todo_arquivo_do_armario_e_valido():
    arquivos = list(app.PASTA_ROUPAS.glob("*/*.json"))
    assert arquivos and len(roupas.carregar(app.PASTA_ROUPAS)) == len(arquivos)


@pytest.mark.parametrize("ruim", [
    [], {"nome": ""}, {"nome": "x", "tronco": "oi"}, {"nome": "x", "tronco": [[2, 5, 10, 2]]},
    {"nome": "x", "tronco": [[2, 5, 10, 2, "red"]]}, {"nome": "x", "tronco": [[99, 5, 1, 1, "#000000"]]},
    {"nome": "x", "tronco": [["2", 5, 1, 1, "#000000"]]}, {"nome": "x", "manga": 3},
    {"nome": "x", "chapeu": [[0, 0, 1, 1, "#000000"]] * 201},
])
def test_roupa_fora_do_formato(ruim):
    with pytest.raises(ValueError):
        roupas.validar(ruim)


def test_arquivo_com_problema_fica_de_fora(tmp_path):
    pasta = tmp_path / "genericas"
    pasta.mkdir()
    (pasta / "quebrada.json").write_text("{", encoding="utf-8")
    (pasta / "boa.json").write_text(json.dumps({"nome": "Boa"}), encoding="utf-8")
    assert list(roupas.carregar(tmp_path)) == ["boa"]


def test_roupa_pinta_e_sem_roupa_nao_muda():
    assert pintar(pose()) == pintar(pose(None))
    assert pintar(pose(link())) != pintar(pose())


def test_chapeu_da_roupa_ou_automatico():
    dezembro = pose(link(), mes=12)
    assert dezembro["chapeu"] is None and dezembro["chapeu_roupa"]
    mantido = pose(link(), mes=12, chapeus_automaticos=True)
    assert mantido["chapeu"] == "gorro" and not mantido["chapeu_roupa"]
    assert pose(None, mes=12)["chapeu"] == "gorro"
    sem_chapeu = {**link(), "chapeu": ()}
    assert pose(sem_chapeu, mes=12)["chapeu"] == "gorro"
    assert not pose(link(), cena_forcada="guarda_chuva")["chapeu_roupa"]
