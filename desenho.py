"""Pixel art do mascote: um mapa de pixels pintado com QPainter, sem nenhuma imagem."""

import math

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont

LARANJA = QColor("#D97757")
ESCURO = QColor("#1F1E1D")
ALERTA = QColor("#E8553D")

COLUNAS, LINHAS = 14, 9
# corpo 10 x 7 com 4 perninhas; olhos e braços são desenhados por cima, conforme o quadro
CORPO = [
    "..##########..",
    "..##########..",
    "..##########..",
    "..##########..",
    "..##########..",
    "..##########..",
    "..##########..",
    "...#.#..#.#...",
    "...#.#..#.#...",
]
OLHOS = ((4, 2), (9, 2))                         # pixel de cima de cada olho (1 x 2)
BRACO_ESQ = ((0, 3), (1, 3))
BRACO_DIR_BAIXO = ((12, 3), (13, 3))
BRACO_DIR_CIMA = ((12, 2), (13, 1))              # tchauzinho: na diagonal para cima


def quadro(estado, t, piscando, desde):
    """Pose do mascote no instante t: deslocamento vertical (px de grade), braço e enfeite."""
    dt = t - desde                               # segundos desde que o estado mudou
    pose = {"dy": 0.0, "braco_cima": False, "olhos": not piscando, "enfeite": None, "pernas": False}
    if estado == "trabalhando":
        pose["dy"] = -1 if int(t * 4) % 2 else 0
        pose["pernas"] = int(t * 8) % 2 == 0
        pose["enfeite"] = ("digitando", int(t * 3) % 4)
    elif estado == "pronto":
        pose["braco_cima"] = int(t * 4) % 2 == 0
        if dt < 1.2:                             # pulinho de comemoração
            pose["dy"] = -abs(math.sin(dt * math.pi * 2.5)) * 3
    elif estado == "atencao":
        ciclo = t % 2.4                          # pula por 1,2 s e descansa 1,2 s
        if ciclo < 1.2:
            pose["dy"] = -abs(math.sin(ciclo * math.pi * 2.5)) * 4
        pose["enfeite"] = ("exclamacao", 0)
        pose["braco_cima"] = int(t * 6) % 2 == 0
    else:                                        # ocioso: respira devagar
        pose["dy"] = -1 if (t % 3.0) < 1.5 else 0
    return pose


def tamanho(px):
    """Largura e altura do mascote em pixels de tela, com folga para o pulo e o enfeite."""
    return COLUNAS * px, (LINHAS + 6) * px


def desenhar(p, x0, y0, px, pose):
    """Pinta o mascote com o canto superior esquerdo da área (com folga) em (x0, y0)."""
    p.setRenderHint(p.RenderHint.Antialiasing, False)
    p.setPen(Qt.NoPen)
    base_y = y0 + 6 * px                         # a folga de cima é para o pulo e o "!"
    corpo_y = base_y + pose["dy"] * px

    def pixel(col, lin, cor, y=None):
        p.setBrush(cor)
        p.drawRect(QRectF(x0 + col * px, (corpo_y if y is None else y) + lin * px, px, px))

    for lin, linha in enumerate(CORPO):
        for col, c in enumerate(linha):
            if c != "#":
                continue
            if lin >= 7:                         # pernas ficam no chão, mesmo no pulo
                deslocar = pose["pernas"] and col in (3, 8)
                pixel(col, lin, LARANJA, y=base_y + (-px if deslocar and lin == 7 else 0))
            else:
                pixel(col, lin, LARANJA)

    for col, lin in BRACO_ESQ:
        pixel(col, lin, LARANJA)
    for col, lin in (BRACO_DIR_CIMA if pose["braco_cima"] else BRACO_DIR_BAIXO):
        pixel(col, lin, LARANJA)

    for col, lin in OLHOS:
        if pose["olhos"]:
            pixel(col, lin, ESCURO)
        pixel(col, lin + 1, ESCURO)              # piscando: sobra só a linha de baixo

    enfeite = pose["enfeite"]
    if enfeite and enfeite[0] == "digitando":
        for i in range(enfeite[1]):
            p.setBrush(LARANJA)
            p.drawRect(QRectF(x0 + (4 + i * 2) * px, corpo_y - 2.5 * px, px, px))
    elif enfeite and enfeite[0] == "exclamacao":
        p.setPen(ALERTA)
        fonte = QFont("Segoe UI", int(px * 3.2))
        fonte.setBold(True)
        p.setFont(fonte)
        p.drawText(QRectF(x0, corpo_y - 6 * px, COLUNAS * px, 5.5 * px), Qt.AlignCenter, "!")
        p.setPen(Qt.NoPen)
