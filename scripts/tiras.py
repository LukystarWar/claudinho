"""Quadros em sequência das animações com tempo, para conferir o movimento.

Salva em %TEMP%\\claudinho-tiras (ou na pasta passada como argumento) e imprime os caminhos.
"""

import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter

import cenas  # noqa: E402  (depois do sys.path)
import desenho  # noqa: E402
import efeitos  # noqa: E402
from cenas import Contexto as C  # noqa: E402

T = 1000.0
QUADROS = 8
ESQUERDA, DIREITA, ACIMA = 8, 4, 1       # quadradinhos de folga em volta da área do mascote


def pousando(dt, pe):
    """(contexto, nuvens de poeira) no instante dt; pe(coluna) dá o ponto de tela no chão."""
    return C(t=T + dt, desde=T - 5, pouso_ts=T), [(T, *pe(6.5), "pouso", 0)]


def freando(dt, pe):
    nuvens = [(T + k * 0.15, *pe(10), "freada", 1) for k in range(3) if k * 0.15 <= dt]
    return C(t=T + dt, desde=T - 5, freando=True, andando=True, direcao=1, freada_ts=T), nuvens


def sentado(dt, pe):
    recheio = lambda t, dt: C(t=t + dt, desde=t - 60, pode_sentar=True)
    base = next(t for t in range(1000, 3000)           # um segundo inteiro sem gesto sorteado
                if all(cenas.cena(recheio(t, k / QUADROS)) == "sentado" for k in range(QUADROS)))
    return recheio(base, dt), []


def paraquedas(dt, pe):
    return C(t=T + dt, desde=T - 5, paraquedas=True), []


def caindo(dt, pe):
    return C(t=T + dt, desde=T - 5, caindo=True), []


# nome: (duração em segundos, função do instante)
ANIMACOES = {
    "caindo": (0.5, caindo),
    "paraquedas": (1.25, paraquedas),
    "pousando": (0.5, pousando),
    "freando": (0.6, freando),
    "sentado": (1.0, sentado),
}


def tira(nome, px=7):
    duracao, quadro = ANIMACOES[nome]
    w, h = desenho.tamanho(px)
    cw, ch = w + (ESQUERDA + DIREITA) * px, h + ACIMA * px + 20
    img = QImage(cw * QUADROS, ch, QImage.Format_ARGB32)
    img.fill(QColor("#2B2A27"))
    p = QPainter(img)
    for i in range(QUADROS):
        dt = duracao * i / QUADROS
        x, y = i * cw + ESQUERDA * px, ACIMA * px
        ctx, nuvens = quadro(dt, lambda coluna: (x + coluna * px, y + h))
        desenho.desenhar(p, x, y, px, desenho.quadro(ctx))
        efeitos.poeira(p, 0, 0, px, nuvens, ctx.t)
        p.setPen(QColor("#F5F4EF"))
        p.setFont(QFont("Segoe UI", 8))
        p.drawText(QRectF(i * cw, y + h + 2, cw, 18), Qt.AlignCenter, f"{dt:.2f} s")
    p.end()
    return img


def main(pasta=None):
    QGuiApplication.instance() or QGuiApplication(sys.argv)
    pasta = Path(pasta) if pasta else Path(tempfile.gettempdir()) / "claudinho-tiras"
    pasta.mkdir(parents=True, exist_ok=True)
    for nome in ANIMACOES:
        saida = pasta / f"{nome}.png"
        tira(nome).save(str(saida))
        print(saida)


if __name__ == "__main__":
    main(*sys.argv[1:2])
