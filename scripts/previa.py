"""Gera assets/previa.png com todas as cenas do mascote, para conferir o desenho sem esperar o Claude Code."""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter

import cenas  # noqa: E402  (depois do sys.path)
import desenho  # noqa: E402
import efeitos  # noqa: E402
from cenas import Contexto  # noqa: E402

T = 1000.0      # instante base; cada cena escolhe t e desde para cair onde queremos
C = Contexto


def gesto(nome, hora=15, recuo=0, **extra):
    """Os gestos ociosos são sorteados por janela de 9 s: procura uma janela que sorteie este.

    recuo: há quantos segundos, além disso, ele está parado (para já estar sentado).
    """
    for k in range(200, 2000):
        ctx = C(t=9 * k + 0.5, desde=9 * k - recuo, hora=hora, **extra)
        if cenas.cena(ctx) == nome:
            return ctx
    raise ValueError(nome)


def sentado():
    """Um instante de recheio (fora dos gestos) com ele já sentado."""
    for t in range(1800, 3000):
        ctx = C(t=t + 0.5, desde=t - 60, pode_sentar=True)
        if cenas.cena(ctx) == "sentado":
            return ctx
    raise ValueError("sentado")


def reacao(tipo, dt=0.5):
    return C("trabalhando", T + dt, T - 30, reacao=tipo, reacao_ts=T)


CENAS = [
    ("respirando", C(t=T + 4, desde=T)), ("olhar", gesto("olhar")),
    ("dormindo", C(t=T + 500, desde=T)), ("café (manhã)", gesto("cafe", hora=8)),
    ("espreguiçar", gesto("espreguicar")), ("bocejar", gesto("bocejar")),
    ("digitando", C("trabalhando", T + 2.06, T)), ("monitor", C("trabalhando", T + 8, T)),
    ("pensando", C("trabalhando", T + 13, T)), ("terminal (Bash)", C("trabalhando", T + 2, T, ferramenta="Bash", ferramenta_ts=T + 1)),
    ("detetive (Read)", C("trabalhando", T + 2, T, ferramenta="Grep", ferramenta_ts=T + 1)), ("lápis (Edit)", C("trabalhando", T + 2.4, T, ferramenta="Edit", ferramenta_ts=T + 1)),
    ("globo (web)", C("trabalhando", T + 2, T, ferramenta="WebSearch", ferramenta_ts=T + 1)), ("antena (MCP)", C("trabalhando", T + 2, T, ferramenta="mcp__x__y", ferramenta_ts=T + 1)),
    ("clones (subagente)", C("trabalhando", T + 2, T, subagente_ts=T + 1)), ("malabares (3 sessões)", C("trabalhando", 16 * 70 + 1, 16 * 70, n_trabalhando=3)),
    ("vassoura (/compact)", C("trabalhando", T + 2, T, compactando_ts=T + 1)), ("suor (> 10 min)", C("trabalhando", T + 2.06, T, duracao=700)),
    ("pulando", C("atencao", T + 0.2, T)), ("relógio", C("atencao", T + 3, T)),
    ("desconjuntar", C("atencao", T + 5.8, T)), ("acenando", C("pronto", T + 5, T)),
    ("carinho", C(t=T, desde=T, interacao="carinho")), ("arrastado", C(t=T, desde=T, interacao="arrastando")),
    ("susto", C(t=T + 0.1, desde=T, interacao="cutucou", interacao_desde=T)), ("dançando", C(t=T + 0.5, desde=T, interacao="danca", interacao_desde=T)),
    ("música", C(t=T + 1, desde=T - 100, musica=True)),
    ("headset (música)", C("trabalhando", T + 2.06, T, musica=True)),
    ("caixa de som", C(t=T + 1, desde=T - 100, musica=True, musica_com="caixa")),
    ("touca (noite)", C(t=T + 4, desde=T, hora=23)), ("gorro (dezembro)", C("trabalhando", T + 2.06, T, mes=12)),
    ("andando", C(t=T, desde=T, andando=True, direcao=-1)), ("confete", C("pronto", T + 5, T)),
    ("detetive (ocioso)", gesto("detetive")), ("detetive (pausa)", C("trabalhando", 5.6 * 200 + 4.8, 0, ferramenta="Read", ferramenta_ts=5.6 * 200 + 4.5)),
    ("teste passou", reacao("teste_ok", 0.2)), ("teste falhou", reacao("teste_falhou")),
    ("erro na ferramenta", reacao("erro", 1.5)), ("commit (carimbo)", reacao("commit", 0.1)),
    ("push (foguete)", reacao("push", 1.2)), ("modo plano", C("trabalhando", T + 2, T, ferramenta="ExitPlanMode", ferramenta_ts=T + 1)),
    ("tarefas (2 de 4)", C("trabalhando", T + 2, T, ferramenta="TodoWrite", ferramenta_ts=T + 1, tarefas=(2, 4))), ("voando", C(t=T, desde=T, interacao="voando")),
    ("pausa e água", C(t=T + 4, desde=T - 100, pausa_ts=T)), ("bom dia", C(t=T + 1, desde=T - 100, voltou_ts=T)),
    ("chuva", gesto("guarda_chuva", clima="chuva")), ("calor", gesto("leque", clima="calor")),
    ("aniversário", C(t=T + 4, desde=T, aniversario=True)), ("festa junina", C(t=T + 4, desde=T, mes=6)),
    ("sexta à tarde", C(t=T + 4, desde=T, dia_semana=4, hora=16)), ("não perturbe", C("trabalhando", T + 2.06, T, nao_perturbe=True)),
    ("olhando o mouse", C(t=T + 4, desde=T, olhar_mouse=(1, -1))),
    ("saltando", C(t=T, desde=T, saltando=True, direcao=1)),
    ("impulso", C(t=T, saltando=True, impulso=True)),
    ("pousando", C(t=T + 0.05, desde=T, pouso_ts=T)),
    ("freando", C(t=T, freando=True, andando=True, direcao=1)),
    ("paraquedas", C(t=T, paraquedas=True)),
    ("caindo", C(t=T, caindo=True)),
    ("sentado", sentado()),
    ("sentado tomando café", gesto("cafe", hora=8, recuo=60, pode_sentar=True)),
]

COLUNAS = 6


def main(px=7):
    QGuiApplication(sys.argv)
    w, h = desenho.tamanho(px)
    margem = 15 * px                              # acessórios e clones saem pela esquerda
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
    saida = RAIZ / "assets" / "previa.png"
    img.save(str(saida))
    print(saida)


if __name__ == "__main__":
    main()
