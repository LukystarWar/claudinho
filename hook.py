"""Repasse temporário para src/hook.py (reorganização de 05/11/2026).

As sessões do Claude Code abertas antes da mudança guardaram este caminho. Apagar este arquivo quando
todas tiverem sido reabertas (o settings.json já aponta para src/hook.py). Só biblioteca padrão; sempre
sai com 0.
"""

import runpy
import sys
from pathlib import Path

try:
    runpy.run_path(str(Path(__file__).resolve().parent / "src" / "hook.py"), run_name="__main__")
except BaseException:
    pass
sys.exit(0)
