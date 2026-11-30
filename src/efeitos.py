"""Confete, fogos e poeira. Tudo calculado só a partir do instante de início (sem estado)."""

import math
import random

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor

CORES = ("#D97757", "#7FD18B", "#E8B86D", "#6FA8DC", "#E86A8F", "#F5F4EF")
DURACAO_CONFETE = 2.0
DURACAO_FOGOS = 2.6
POEIRA_DURA = {"pouso": 0.45, "pouso_forte": 0.6, "corrida": 0.3, "freada": 0.3}
COR_POEIRA = "#8A8780"


def poeira_viva(nuvens, t):
    """Alguma nuvem (início, x de tela, y de tela, tipo, direção) ainda está no ar."""
    return any(0 <= t - inicio < POEIRA_DURA[tipo] for inicio, _x, _y, tipo, _d in nuvens)


def _bolinhas(tipo, direcao):
    """[(quanto anda para o lado, em quadradinhos, ao fim da vida; tamanho inicial)] de uma nuvem."""
    if tipo == "pouso":                     # do meio dos pés (coluna 6,5) até as colunas -3 e 13,5
        return ((-9.5, 1.0), (7.0, 1.0))
    if tipo == "pouso_forte":               # três para cada lado, até -5 e 13,5
        return ((-11.5, 1.0), (-8.0, 0.75), (-4.5, 0.5), (7.0, 1.0), (5.0, 0.75), (3.0, 0.5))
    if tipo == "corrida":                   # fica para trás
        return ((-1.5 * direcao, 1.0),)
    return ((1.5 * direcao, 1.0), (0.75 * direcao, 0.5))      # freada: empurrada para a frente


def poeira(p, origem_x, origem_y, px, nuvens, t):
    """Pinta as nuvens. (origem_x, origem_y) é o canto da janela na tela: a poeira fica onde nasceu."""
    p.setPen(Qt.NoPen)
    for inicio, x_tela, y_tela, tipo, direcao in nuvens:
        vida = (t - inicio) / POEIRA_DURA[tipo]
        if not 0 <= vida < 1:
            continue
        cor = QColor(COR_POEIRA)
        cor.setAlpha(int(200 * (1 - vida)))
        p.setBrush(cor)
        for anda, tamanho in _bolinhas(tipo, direcao):
            lado = min(2.0, tamanho + vida) * px
            x = x_tela - origem_x + anda * vida * px
            y = y_tela - origem_y - vida * px                    # sobe um quadradinho
            p.drawRect(QRectF(x - lado / 2, y - lado, lado, lado))


def ativo(inicio, t, fogos):
    return inicio and 0 <= t - inicio < (DURACAO_FOGOS if fogos else DURACAO_CONFETE)


def desenhar(p, cx, cy, px, inicio, t, fogos=False):
    """Confete saindo de (cx, cy) ou, se fogos, três estouros acima do mascote."""
    if not ativo(inicio, t, fogos):
        return
    p.setPen(Qt.NoPen)
    sorteio = random.Random(int(inicio * 1000))
    tam = max(2.0, px * 0.6)
    if not fogos:
        dt = t - inicio
        for _ in range(26):
            angulo = sorteio.uniform(math.pi * 1.1, math.pi * 1.9)      # para cima, abrindo em leque
            vel = sorteio.uniform(4, 9) * px
            cor = QColor(sorteio.choice(CORES))
            cor.setAlpha(int(255 * max(0.0, 1 - dt / DURACAO_CONFETE)))
            x = cx + math.cos(angulo) * vel * dt
            y = cy + math.sin(angulo) * vel * dt + 6 * px * dt * dt      # gravidade
            p.setBrush(cor)
            p.drawRect(QRectF(x, y, tam, tam * 0.6))
        return
    for estouro in range(3):
        comeco = inicio + estouro * 0.6
        dt = t - comeco
        if not 0 <= dt < 1.4:
            continue
        ox = cx + sorteio.uniform(-9, 9) * px
        oy = cy - sorteio.uniform(6, 11) * px
        cor_base = QColor(CORES[estouro % len(CORES)])
        for k in range(16):
            angulo = k * math.pi / 8
            raio = dt * 5 * px
            cor = QColor(cor_base)
            cor.setAlpha(int(255 * max(0.0, 1 - dt / 1.4)))
            p.setBrush(cor)
            p.drawRect(QRectF(ox + math.cos(angulo) * raio, oy + math.sin(angulo) * raio + 2 * px * dt * dt,
                              tam, tam))
