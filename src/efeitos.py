"""Confete e fogos de artifício. Partículas calculadas só a partir do instante de início (sem estado)."""

import math
import random

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor

CORES = ("#D97757", "#7FD18B", "#E8B86D", "#6FA8DC", "#E86A8F", "#F5F4EF")
DURACAO_CONFETE = 2.0
DURACAO_FOGOS = 2.6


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
