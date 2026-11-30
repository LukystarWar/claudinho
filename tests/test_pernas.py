import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import desenho


def test_pernas_continuam_ligadas_ao_corpo_em_qualquer_altura():
    for passo in range(0, 41):                              # corpo de 0 a 4 quadradinhos acima
        for levantado in (0, -1):
            dy = -passo / 10
            linhas = sorted(desenho.linhas_da_perna(dy, levantado))
            assert linhas[0] <= 7 + dy + 1e-9, (dy, levantado)      # encosta no corpo
            assert all(b - a <= 1 + 1e-9 for a, b in zip(linhas, linhas[1:])), (dy, linhas)


def test_pe_fica_no_chao_no_balanco_e_sai_no_pulo_alto():
    assert max(desenho.linhas_da_perna(0)) == 8
    assert max(desenho.linhas_da_perna(-1)) == 8
    assert max(desenho.linhas_da_perna(-4)) == 5
