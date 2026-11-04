"""Gera previa.png com todas as cenas do mascote, para conferir o desenho sem esperar o Claude Code."""

import sys
from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter

import desenho

# (estado, t, desde, legenda): t e desde escolhidos para cair em cada cena
CENAS = [
    ("ocioso", 1.0 + 3, 0, "respirando"), ("ocioso", 9 * 3 + 0.5, 0, "gesto"),
    ("ocioso", 500, 0, "dormindo"), ("trabalhando", 2.06, 0, "digitando"),
    ("trabalhando", 8.0, 0, "monitor"), ("trabalhando", 13.0, 0, "pensando"),
    ("atencao", 0.2, 0, "pulando"), ("atencao", 3.0, 0, "relogio"),
    ("atencao", 5.8, 0, "desconjuntar"), ("pronto", 5.0, 0, "acenando"),
]


def main(px=8):
    QGuiApplication(sys.argv)
    w, h = desenho.tamanho(px)
    celula_w, celula_h = w + 40, h + 30
    img = QImage(celula_w * 5, celula_h * 2, QImage.Format_ARGB32)
    img.fill(QColor("#2B2A27"))
    p = QPainter(img)
    for i, (estado, t, desde, legenda) in enumerate(CENAS):
        x, y = (i % 5) * celula_w + 20, (i // 5) * celula_h + 5
        pose = desenho.quadro(estado, t, False, desde)
        desenho.desenhar(p, x, y, px, pose)
        p.setPen(QColor("#F5F4EF"))
        p.setFont(QFont("Segoe UI", 9))
        p.drawText(QRectF(x - 20, y + h + 4, celula_w, 20), Qt.AlignCenter, f"{legenda} ({pose['cena']})")
    p.end()
    saida = Path(__file__).resolve().parent / "previa.png"
    img.save(str(saida))
    print(saida)


if __name__ == "__main__":
    main()
