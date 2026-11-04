"""Pixel art do mascote: um mapa de pixels pintado com QPainter, sem nenhuma imagem.

Cada estado tem cenas que se alternam com o tempo (digitar, rosto de monitor, olhar o relógio...).
Tudo depende só do instante t, então o desenho não guarda estado e é fácil de testar.
"""

import math
import random

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont

LARANJA = QColor("#D97757")
LARANJA_CLARO = QColor("#F0A283")
ESCURO = QColor("#1F1E1D")
CINZA = QColor("#4A4945")
CINZA_CLARO = QColor("#8A8780")
BRANCO = QColor("#F5F4EF")
ALERTA = QColor("#E8553D")
CORES_CODIGO = (QColor("#7FD18B"), QColor("#E8B86D"), QColor("#8AB4F8"), BRANCO)

COLUNAS, LINHAS = 14, 9
FOLGA = 6                                        # linhas de grade acima do corpo: pulo, "!", "zZ"
CORPO_COLS, CORPO_LINS = range(2, 12), range(0, 7)
PERNAS = (3, 5, 8, 10)
OLHOS = (4, 9)                                   # coluna de cada olho (1 x 2, a partir da linha 2)
BRACOS = {
    "esq_baixo": ((0, 3), (1, 3)),
    "esq_relogio": ((1, 3), (0, 2)),             # o pulso sobe até a altura dos olhos
    "dir_baixo": ((12, 3), (13, 3)),
    "dir_cima": ((12, 2), (13, 1)),              # tchauzinho
}
LINHAS_DE_CODIGO = (5, 3, 6, 2, 4, 6, 3, 5, 1, 4)
DORMIR_DEPOIS = 180                              # segundos ocioso até cochilar


def cena(estado, t, desde):
    """Qual cena está passando agora para o estado (dt = tempo desde que o estado mudou)."""
    dt = t - desde
    if estado == "trabalhando":
        ciclo = dt % 15
        return "digitando" if ciclo < 6 else "monitor" if ciclo < 12 else "pensando"
    if estado == "atencao":
        ciclo = dt % 6.4
        return "pulando" if ciclo < 2.4 else "relogio" if ciclo < 5.4 else "desconjuntar"
    if estado == "pronto":
        return "acenando"
    if dt > DORMIR_DEPOIS:
        return "dormindo"
    if t % 9 < 3:                                # a cada 9 s, às vezes um gesto de 3 s
        return random.Random(int(t // 9)).choice(("olhar", "relogio", "respirando"))
    return "respirando"


def quadro(estado, t, piscando, desde):
    """Pose do mascote no instante t."""
    nome = cena(estado, t, desde)
    pose = {"cena": nome, "dy": 0.0, "olhos": not piscando, "olhar": (0, 0), "braco_esq": "esq_baixo",
            "braco_dir": "dir_baixo", "enfeite": None, "pe_batendo": False, "notebook": False,
            "monitor": False, "glitch": None, "t": t}
    if nome == "respirando":
        pose["dy"] = -1 if t % 3.0 < 1.5 else 0
    elif nome == "olhar":
        pose["olhar"] = (-1, 0) if t % 3.0 < 1.5 else (1, 0)
    elif nome == "relogio":
        pose["braco_esq"], pose["olhar"] = "esq_relogio", (-1, -1)
        pose["pe_batendo"] = estado == "atencao" and int(t * 6) % 2 == 0
    elif nome == "dormindo":
        pose["olhos"], pose["enfeite"] = False, "zz"
        pose["dy"] = -1 if t % 4.0 < 2 else 0
    elif nome == "digitando":
        pose["notebook"], pose["olhar"] = True, (0, 1)
    elif nome == "monitor":
        pose["monitor"] = True
    elif nome == "pensando":
        pose["olhar"], pose["enfeite"] = (1, -1), "?"
    elif nome == "pulando":
        ciclo = (t - desde) % 6.4
        pose["dy"] = -abs(math.sin(ciclo * math.pi * 2.5)) * 4
        pose["enfeite"] = "!"
        pose["braco_dir"] = "dir_cima" if int(t * 6) % 2 == 0 else "dir_baixo"
    elif nome == "desconjuntar":
        pose["glitch"], pose["enfeite"] = int(t * 15), "!"
    elif nome == "acenando":
        pose["braco_dir"] = "dir_cima" if int(t * 4) % 2 == 0 else "dir_baixo"
        if t - desde < 1.2:                      # pulinho de comemoração
            pose["dy"] = -abs(math.sin((t - desde) * math.pi * 2.5)) * 3
    return pose


def tamanho(px):
    """Largura e altura da área do mascote em pixels de tela, com a folga de cima."""
    return COLUNAS * px, (LINHAS + FOLGA) * px


def desenhar(p, x0, y0, px, pose):
    """Pinta o mascote com o canto superior esquerdo da área (com folga) em (x0, y0)."""
    p.setRenderHint(p.RenderHint.Antialiasing, False)
    p.setPen(Qt.NoPen)
    chao = y0 + FOLGA * px                       # topo da linha 0 com o mascote parado
    topo = chao + pose["dy"] * px
    tremor = random.Random(pose["glitch"]) if pose["glitch"] is not None else None

    def pixel(col, lin, cor, base=None):
        dx = dy = 0.0
        if tremor and tremor.random() < 0.22:   # desconjuntar: pixels escapam do lugar
            dx, dy = tremor.choice((-0.5, 0.5, 0)), tremor.choice((-0.5, 0.5, 0))
        p.setBrush(cor)
        p.drawRect(QRectF(x0 + (col + dx) * px, (topo if base is None else base) + (lin + dy) * px, px, px))

    for lin in CORPO_LINS:
        for col in CORPO_COLS:
            pixel(col, lin, LARANJA)
    for col in PERNAS:                           # pernas no chão, mesmo no pulo
        sobe = pose["pe_batendo"] and col == 10
        for lin in (7, 8):
            pixel(col, lin - (1 if sobe and lin == 8 else 0), LARANJA, base=chao)

    for col, lin in BRACOS[pose["braco_esq"]] + BRACOS[pose["braco_dir"]]:
        pixel(col, lin, LARANJA)
    if pose["braco_esq"] == "esq_relogio":
        pixel(0, 1, BRANCO)                      # o relógio no pulso

    if pose["monitor"]:
        _monitor(pixel, pose["t"])
    else:
        _olhos(pixel, pose)
    if pose["notebook"]:
        _notebook(pixel, pose["t"])
    _enfeite(p, x0, topo, px, pose)


def _olhos(pixel, pose):
    dx, dy = pose["olhar"]
    for col in OLHOS:
        if pose["olhos"]:
            pixel(col + dx, 2 + dy, ESCURO)
            pixel(col + dx, 3 + dy, ESCURO)
        else:                                    # fechados: um tracinho
            pixel(col - 1, 3, ESCURO)
            pixel(col, 3, ESCURO)


def _monitor(pixel, t):
    """O rosto vira uma tela com código rolando e o cursor piscando."""
    for lin in range(1, 6):
        for col in range(3, 11):
            pixel(col, lin, ESCURO)
    rolagem = int(t * 4)
    for i, lin in enumerate(range(2, 5)):
        n = (i + rolagem) % len(LINHAS_DE_CODIGO)
        recuo = 1 if n % 3 == 1 else 0
        for k in range(min(LINHAS_DE_CODIGO[n], 7 - recuo)):
            pixel(4 + recuo + k, lin, CORES_CODIGO[n % len(CORES_CODIGO)])
    if int(t * 2) % 2 == 0:
        pixel(4, 5, LARANJA_CLARO)


def _notebook(pixel, t):
    """Notebook visto por trás (a tampa) e as mãos batendo no teclado."""
    for lin in (5, 6):
        for col in range(3, 11):
            pixel(col, lin, CINZA)
    pixel(6, 5, CINZA_CLARO)
    pixel(7, 5, CINZA_CLARO)
    vez = int(t * 8) % 2
    pixel(3 + vez, 4, LARANJA_CLARO)
    pixel(10 - (1 - vez), 4, LARANJA_CLARO)


def _enfeite(p, x0, topo, px, pose):
    enfeite = pose["enfeite"]
    if not enfeite:
        return
    fonte = QFont("Segoe UI", max(6, int(px * (3.2 if enfeite != "zz" else 1.8))))
    fonte.setBold(True)
    p.setFont(fonte)
    if enfeite == "zz":
        p.setPen(CINZA_CLARO)
        sobe = (pose["t"] % 2.0) * px
        p.drawText(QRectF(x0 + 9 * px, topo - 4 * px - sobe, 6 * px, 4 * px), Qt.AlignLeft, "z")
        p.drawText(QRectF(x0 + 11 * px, topo - 6 * px - sobe, 6 * px, 4 * px), Qt.AlignLeft, "Z")
    else:
        p.setPen(ALERTA if enfeite == "!" else LARANJA)
        p.drawText(QRectF(x0, topo - 6 * px, COLUNAS * px, 5.5 * px), Qt.AlignCenter, enfeite)
    p.setPen(Qt.NoPen)
