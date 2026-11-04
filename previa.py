"""Gera previa.png com todas as cenas do mascote, para conferir o desenho sem esperar o Claude Code."""

import sys
from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter

import cenas
import desenho
import efeitos
from cenas import Contexto

T = 1000.0      # instante base; cada cena escolhe t e desde para cair onde queremos
C = Contexto


def gesto(nome, hora=15):
    """Os gestos ociosos são sorteados por janela de 9 s: procura uma janela que sorteie este."""
    for k in range(200, 2000):
        ctx = C(t=9 * k + 0.5, desde=9 * k, hora=hora)
        if cenas.cena(ctx) == nome:
            return ctx
    raise ValueError(nome)


CENAS = [
    ("respirando", C(t=T + 4, desde=T)), ("olhar", gesto("olhar")),
    ("dormindo", C(t=T + 500, desde=T)), ("café (manhã)", gesto("cafe", hora=8)),
    ("espreguiçar", gesto("espreguicar")), ("bocejar", gesto("bocejar")),
    ("digitando", C("trabalhando", T + 2.06, T)), ("monitor", C("trabalhando", T + 8, T)),
    ("pensando", C("trabalhando", T + 13, T)), ("terminal (Bash)", C("trabalhando", T + 2, T, ferramenta="Bash", ferramenta_ts=T + 1)),
    ("lupa (Read)", C("trabalhando", T + 2, T, ferramenta="Grep", ferramenta_ts=T + 1)), ("lápis (Edit)", C("trabalhando", T + 2.4, T, ferramenta="Edit", ferramenta_ts=T + 1)),
    ("globo (web)", C("trabalhando", T + 2, T, ferramenta="WebSearch", ferramenta_ts=T + 1)), ("antena (MCP)", C("trabalhando", T + 2, T, ferramenta="mcp__x__y", ferramenta_ts=T + 1)),
    ("clones (subagente)", C("trabalhando", T + 2, T, subagente_ts=T + 1)), ("malabares (3 sessões)", C("trabalhando", 16 * 70 + 1, 16 * 70, n_trabalhando=3)),
    ("vassoura (/compact)", C("trabalhando", T + 2, T, compactando_ts=T + 1)), ("suor (> 10 min)", C("trabalhando", T + 2.06, T, duracao=700)),
    ("pulando", C("atencao", T + 0.2, T)), ("relógio", C("atencao", T + 3, T)),
    ("desconjuntar", C("atencao", T + 5.8, T)), ("acenando", C("pronto", T + 5, T)),
    ("carinho", C(t=T, desde=T, interacao="carinho")), ("arrastado", C(t=T, desde=T, interacao="arrastando")),
    ("susto", C(t=T + 0.1, desde=T, interacao="cutucou", interacao_desde=T)), ("dançando", C(t=T + 0.5, desde=T, interacao="danca", interacao_desde=T)),
    ("touca (noite)", C(t=T + 4, desde=T, hora=23)), ("gorro (dezembro)", C("trabalhando", T + 2.06, T, mes=12)),
    ("andando", C(t=T, desde=T, andando=True)), ("confete", C("pronto", T + 5, T)),
]
COLUNAS = 6


def main(px=7):
    QGuiApplication(sys.argv)
    w, h = desenho.tamanho(px)
    margem = 11 * px                              # acessórios saem pela esquerda
    celula_w, celula_h = w + margem + 20, h + 26
    linhas = (len(CENAS) + COLUNAS - 1) // COLUNAS
    img = QImage(celula_w * COLUNAS, celula_h * linhas, QImage.Format_ARGB32)
    img.fill(QColor("#2B2A27"))
    p = QPainter(img)
    for i, (legenda, ctx) in enumerate(CENAS):
        x, y = (i % COLUNAS) * celula_w + margem, (i // COLUNAS) * celula_h + 4
        desenho.desenhar(p, x, y, px, desenho.quadro(ctx))
        if legenda == "confete":
            efeitos.desenhar(p, x + w / 2, y + desenho.FOLGA * px, px, ctx.t - 0.6, ctx.t)
        p.setPen(QColor("#F5F4EF"))
        p.setFont(QFont("Segoe UI", 8))
        p.drawText(QRectF(x - margem, y + h + 2, celula_w, 18), Qt.AlignCenter, legenda)
    p.end()
    saida = Path(__file__).resolve().parent / "previa.png"
    img.save(str(saida))
    print(saida)


if __name__ == "__main__":
    main()
