import json
import subprocess
import sys
from pathlib import Path

import falar
import sessoes

RAIZ = Path(__file__).resolve().parent.parent


def test_gravar_e_ler_recado(tmp_path):
    falar.gravar_recado(tmp_path, "  build   pronto ", "pronto", 20, agora=100.0)
    [r], lixo = sessoes.ler_recados(tmp_path, 110.0)
    assert (r.texto, r.humor, r.expira) == ("build pronto", "pronto", 120.0) and lixo == []
    validos, lixo = sessoes.ler_recados(tmp_path, 121.0)
    assert validos == [] and len(lixo) == 1                       # vencido vai para a lixeira


def test_recado_quebrado_ou_humor_estranho(tmp_path):
    (tmp_path / "a.json").write_text("{nao", encoding="utf-8")
    (tmp_path / "b.json").write_text(json.dumps({"texto": "", "ts": 1, "expira": 999}), encoding="utf-8")
    (tmp_path / "c.json").write_text(json.dumps({"texto": "oi", "humor": "furioso", "ts": 1, "expira": 999}),
                                     encoding="utf-8")
    validos, lixo = sessoes.ler_recados(tmp_path, 10.0)
    assert [(r.texto, r.humor) for r in validos] == [("oi", "info")]
    assert sorted(a.name for a in lixo) == ["a.json", "b.json"]


def test_linha_de_comando_com_I(tmp_path):
    r = subprocess.run([sys.executable, "-I", str(RAIZ / "src" / "falar.py"), "deploy", "ok", "--humor", "atencao"],
                       capture_output=True, env={"CLAUDINHO_DADOS": str(tmp_path), "SYSTEMROOT": r"C:\Windows"})
    assert r.returncode == 0, r.stderr
    [recado], _ = sessoes.ler_recados(tmp_path / "recados")
    assert (recado.texto, recado.humor) == ("deploy ok", "atencao")
