"""Gera os três sons 8-bit do claudinho em assets/sons/ (pronto, atencao, info). Só biblioteca padrão.

    python scripts/gerar_sons.py

Onda quadrada com envelope curto, no espírito do pixel art. Os .wav ficam versionados; rode de novo só
para mudar as notas.
"""

import math
import struct
import wave
from pathlib import Path

TAXA = 22050
VOLUME = 0.28
PASTA = Path(__file__).resolve().parent.parent / "assets" / "sons"

# nota em Hz, duração em segundos (0 Hz = pausa)
SONS = {
    "pronto": [(659.25, 0.07), (783.99, 0.07), (1046.50, 0.16)],             # mi, sol, dó: subindo, alegre
    "atencao": [(880.0, 0.09), (0, 0.04), (880.0, 0.09), (0, 0.04), (1174.66, 0.18)],  # lá lá ré: chama
    "info": [(1318.51, 0.05), (1567.98, 0.09)],                               # blip curtinho
}


def amostras(notas):
    saida = []
    for freq, duracao in notas:
        n = int(TAXA * duracao)
        for i in range(n):
            if not freq:
                saida.append(0.0)
                continue
            fase = (i * freq / TAXA) % 1.0
            quadrada = 1.0 if fase < 0.5 else -1.0
            ataque = min(1.0, i / (TAXA * 0.004))            # sem estalo no começo
            soltura = min(1.0, (n - i) / (TAXA * 0.02))      # nem no fim
            saida.append(quadrada * ataque * soltura * VOLUME)
    return saida


def gravar(nome, valores):
    PASTA.mkdir(exist_ok=True)
    with wave.open(str(PASTA / f"{nome}.wav"), "wb") as arquivo:
        arquivo.setnchannels(1)
        arquivo.setsampwidth(2)
        arquivo.setframerate(TAXA)
        arquivo.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, v)) * 32767)) for v in valores))


def main():
    for nome, notas in SONS.items():
        gravar(nome, amostras(notas))
        print(PASTA / f"{nome}.wav")


if __name__ == "__main__":
    main()
