"""Mostra um recado no claudinho a partir de qualquer script.

    python -I c:/xampp/htdocs/claudinho/src/falar.py "build pronto" [--humor info|pronto|atencao] [--segundos 20]

Só biblioteca padrão e nada importado do projeto (com -I a pasta do script não entra no sys.path).
"""

import argparse
import json
import os
import sys
import time
import uuid
from pathlib import Path

HUMORES = ("info", "pronto", "atencao")


def pasta_recados():
    base = os.environ.get("CLAUDINHO_DADOS") or os.path.join(
        os.environ.get("LOCALAPPDATA") or str(Path.home()), "claudinho")
    return Path(base) / "recados"


def gravar_recado(pasta, texto, humor="info", segundos=20, agora=None):
    """Grava o recado de forma atômica e devolve o caminho."""
    agora = time.time() if agora is None else agora
    texto = " ".join(str(texto).split())[:200]
    if not texto:
        raise ValueError("recado vazio")
    pasta.mkdir(parents=True, exist_ok=True)
    nome = f"{int(agora * 1000)}-{uuid.uuid4().hex[:6]}"
    registro = {"texto": texto, "humor": humor if humor in HUMORES else "info", "ts": agora,
                "expira": agora + max(3, min(3600, segundos))}
    tmp = pasta / f".{nome}.tmp"
    tmp.write_text(json.dumps(registro, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, pasta / f"{nome}.json")
    return pasta / f"{nome}.json"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Mostra um recado no claudinho.")
    parser.add_argument("texto", nargs="+")
    parser.add_argument("--humor", choices=HUMORES, default="info")
    parser.add_argument("--segundos", type=int, default=20)
    args = parser.parse_args(argv)
    gravar_recado(pasta_recados(), " ".join(args.texto), args.humor, args.segundos)
    return 0


if __name__ == "__main__":
    sys.exit(main())
