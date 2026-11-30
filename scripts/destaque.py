"""Gera as imagens do topo do README: assets/logo.png e assets/destaque.png (algumas cenas em fila)."""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter

import desenho  # noqa: E402  (depois do sys.path)
import previa  # noqa: E402

FUNDO = QColor("#2B2A27")
ESCOLHIDAS = (("digitando", "trabalhando"), ("detetive (Read)", "lendo"), ("pulando", "precisa de você"),
              ("teste passou", "teste passou"), ("paraquedas", "descendo"), ("sentado tomando café", "pausa"))


def tela(largura, altura, cor=Qt.transparent):
    img = QImage(largura, altura, QImage.Format_ARGB32)
    img.fill(cor)
    return img


def logo(px=12):
    """O mascote acenando, sem fundo."""
    largura, altura = desenho.tamanho(px)
    pose = desenho.quadro(dict(previa.CENAS)["acenando"])
    img = tela(largura, altura - 3 * px)
    p = QPainter(img)
    desenho.desenhar(p, 0, -3 * px, px, pose)
    p.end()
    return img


def destaque(px=7, celula=170, altura=170):
    cenas = dict(previa.CENAS)
    img = tela(celula * len(ESCOLHIDAS), altura, FUNDO)
    p = QPainter(img)
    largura = desenho.tamanho(px)[0]
    for i, (nome, legenda) in enumerate(ESCOLHIDAS):
        x = i * celula + (celula - largura) // 2 + px
        desenho.desenhar(p, x, 28, px, desenho.quadro(cenas[nome]))     # folga para o "!" e o "✓"
        p.setFont(QFont("Segoe UI", 10))
        p.setPen(QColor("#E8E6DF"))
        p.drawText(QRectF(i * celula, altura - 28, celula, 20), Qt.AlignCenter, legenda)
    p.end()
    return img


def main():
    app = QGuiApplication.instance() or QGuiApplication(sys.argv)
    for nome, img in (("logo.png", logo()), ("destaque.png", destaque())):
        saida = RAIZ / "assets" / nome
        img.save(str(saida))
        print(saida)
    return 0 if app else 1


if __name__ == "__main__":
    sys.exit(main())
