import json
import subprocess
import sys
from pathlib import Path

import hook
import instalar_hooks

RAIZ = Path(__file__).resolve().parent.parent


def ler(pasta, sid="s1"):
    return json.loads((pasta / f"{sid}.json").read_text(encoding="utf-8"))


def evento(nome, **extra):
    return {"session_id": "s1", "cwd": "c:/xampp/htdocs/contabil", "hook_event_name": nome, **extra}


def test_ciclo_completo(tmp_path):
    assert hook.processar(evento("UserPromptSubmit"), tmp_path, 1.0) == "trabalhando"
    assert hook.processar(evento("PermissionRequest", tool_name="Bash"), tmp_path, 2.0) == "atencao"
    assert ler(tmp_path)["ferramenta"] == "Bash"
    assert hook.processar(evento("PostToolUse", tool_name="Bash"), tmp_path, 3.0) == "trabalhando"
    assert hook.processar(evento("Stop"), tmp_path, 4.0) == "pronto"
    registro = ler(tmp_path)
    assert registro["projeto"] == "contabil" and registro["ts"] == 4.0
    assert hook.processar(evento("SessionEnd"), tmp_path, 5.0) == "fim"
    assert not (tmp_path / "s1.json").exists()


def test_eventos_que_nao_mudam_nada(tmp_path):
    hook.processar(evento("UserPromptSubmit"), tmp_path, 1.0)
    assert hook.processar(evento("Stop", stop_hook_active=True), tmp_path, 2.0) is None
    assert hook.processar(evento("PermissionRequest", agent_id="sub"), tmp_path, 2.0) == "subagente"
    assert hook.processar(evento("PreToolUse", tool_name="Read"), tmp_path, 2.0) is None
    assert hook.processar(evento("Notification", notification_type="idle_prompt"), tmp_path, 2.0) is None
    assert hook.processar(evento("Notification", notification_type="permission_prompt"), tmp_path, 2.0) is None
    assert hook.processar(evento("SubagentStop"), tmp_path, 2.0) is None
    assert ler(tmp_path)["estado"] == "trabalhando"


def test_pergunta_conta_como_atencao(tmp_path):
    assert hook.processar(evento("PreToolUse", tool_name="AskUserQuestion"), tmp_path, 1.0) == "atencao"


def test_session_id_perigoso_e_ignorado(tmp_path):
    for sid in ("../fora", "a/b", "", None, "x" * 200):
        assert hook.processar({"session_id": sid, "hook_event_name": "Stop"}, tmp_path, 1.0) is None
    assert list(tmp_path.iterdir()) == []


def test_entrada_lixo_nao_quebra_e_sai_com_zero(tmp_path):
    for entrada in (b"", b"{nao e json", b"[1, 2]", b'{"session_id": 5}'):
        r = subprocess.run([sys.executable, "-I", str(RAIZ / "src" / "hook.py")], input=entrada,
                           capture_output=True, env={"CLAUDINHO_DADOS": str(tmp_path), "SYSTEMROOT": "C:\\Windows"})
        assert r.returncode == 0 and r.stdout == b"" and r.stderr == b""


def test_repasse_da_raiz_grava_e_sai_com_zero(tmp_path):
    env = {"CLAUDINHO_DADOS": str(tmp_path), "SYSTEMROOT": "C:\\Windows"}
    for entrada in (json.dumps(evento("Stop")).encode(), b"{nao e json"):
        r = subprocess.run([sys.executable, "-I", str(RAIZ / "hook.py")], input=entrada, capture_output=True, env=env)
        assert r.returncode == 0 and r.stdout == b"" and r.stderr == b""
    assert ler(tmp_path / "sessoes")["estado"] == "pronto"


def test_instalador_troca_o_caminho_antigo_da_raiz():
    antigo = {"hooks": [{"type": "command", "command": '"C:/Python313/python.exe" -I "C:/xampp/htdocs/claudinho/hook.py"'}]}
    instalado = instalar_hooks.aplicar({"hooks": {"Stop": [antigo]}}, True)
    assert [g["hooks"][0]["command"] for g in instalado["hooks"]["Stop"]] == [instalar_hooks.comando()]
    assert "claudinho/src/hook.py" in instalar_hooks.comando()


def test_instalador_preserva_outros_hooks_e_remove_so_os_seus():
    outro = {"hooks": [{"type": "command", "command": "powershell -File notifier.ps1"}]}
    config = {"model": "opus", "hooks": {"Stop": [outro]}}
    instalado = instalar_hooks.aplicar(json.loads(json.dumps(config)), True)
    assert instalado["hooks"]["Stop"][0] == outro and len(instalado["hooks"]["Stop"]) == 2
    assert instalado["hooks"]["PreToolUse"][0]["matcher"] == "AskUserQuestion"
    de_novo = instalar_hooks.aplicar(json.loads(json.dumps(instalado)), True)
    assert len(de_novo["hooks"]["Stop"]) == 2                      # instalar duas vezes não duplica
    removido = instalar_hooks.aplicar(de_novo, False)
    assert removido == config


def test_projeto_e_a_pasta_do_inicio_mesmo_depois_de_cd(tmp_path):
    hook.processar(evento("UserPromptSubmit", cwd="c:/xampp/htdocs/relatorios-totvs"), tmp_path, 1.0)
    hook.processar(evento("PostToolUse", cwd="c:/xampp/htdocs/relatorios-totvs/treinamentos/x"), tmp_path, 2.0)
    assert ler(tmp_path)["projeto"] == "relatorios-totvs"


def test_replace_ocupado_tenta_de_novo_e_nao_deixa_tmp(tmp_path, monkeypatch):
    original, falhas = hook.os.replace, {"n": 0}

    def ocupado(origem, destino):
        if falhas["n"] < 3:                      # o app está lendo o arquivo nas 3 primeiras tentativas
            falhas["n"] += 1
            raise PermissionError("em uso")
        original(origem, destino)

    monkeypatch.setattr(hook.os, "replace", ocupado)
    assert hook.processar(evento("Stop"), tmp_path, 1.0) == "pronto"
    assert [a.name for a in tmp_path.iterdir()] == ["s1.json"]


def test_replace_sempre_ocupado_desiste_sem_lixo(tmp_path, monkeypatch):
    monkeypatch.setattr(hook.os, "replace", lambda a, b: (_ for _ in ()).throw(PermissionError()))
    monkeypatch.setattr(hook.time, "sleep", lambda s: None)
    assert hook.processar(evento("Stop"), tmp_path, 1.0) is None
    assert list(tmp_path.iterdir()) == []


def test_campos_novos_inicio_resumo_e_transcript(tmp_path):
    hook.processar(evento("UserPromptSubmit", transcript_path="c:/t.jsonl"), tmp_path, 10.0)
    hook.processar(evento("PostToolUse", tool_name="Bash"), tmp_path, 20.0)
    hook.processar(evento("Stop", last_assistant_message="Pronto!\n\nFiz   o relatório."), tmp_path, 30.0)
    r = ler(tmp_path)
    assert (r["inicio"], r["transcript"], r["resumo"]) == (10.0, "c:/t.jsonl", "Pronto! Fiz o relatório.")
    hook.processar(evento("UserPromptSubmit"), tmp_path, 40.0)
    r = ler(tmp_path)
    assert (r["inicio"], r["resumo"], r["transcript"]) == (40.0, "", "c:/t.jsonl")


def test_session_start_subagente_e_compact(tmp_path):
    assert hook.processar(evento("SessionStart", source="startup"), tmp_path, 1.0) == "aberta"
    hook.processar(evento("UserPromptSubmit"), tmp_path, 2.0)
    assert hook.processar(evento("PostToolUse", agent_id="sub1"), tmp_path, 3.0) == "subagente"
    assert hook.processar(evento("PreCompact"), tmp_path, 4.0) == "compactando"
    r = ler(tmp_path)
    assert (r["estado"], r["ts"], r["subagente_ts"], r["compactando_ts"]) == ("trabalhando", 2.0, 3.0, 4.0)
    hook.processar(evento("SessionStart", source="compact"), tmp_path, 5.0)   # depois do /compact
    assert ler(tmp_path)["estado"] == "trabalhando" and ler(tmp_path)["compactando_ts"] == 0


def test_reacao_a_testes_git_e_erro():
    bash = lambda cmd: {"command": cmd}
    r = hook.reacao
    assert r("PostToolUse", "Bash", bash("python -m pytest -q"), {"stdout": "34 passed in 1.8s"}) == "teste_ok"
    assert r("PostToolUse", "Bash", bash("pytest -q | tail -3"), {"stdout": "1 failed, 3 passed"}) == "teste_falhou"
    assert r("PostToolUse", "Bash", bash("python -m unittest discover"), {"stderr": "Ran 5 tests\n\nOK"}) == "teste_ok"
    assert r("PostToolUse", "Bash", bash("npm test"), {"stdout": "Tests:  2 passed, 2 total"}) == "teste_ok"
    assert r("PostToolUseFailure", "Bash", bash("npm run test"), erro="Exit code 1") == "teste_falhou"
    assert r("PostToolUseFailure", "Bash", bash("ls nada"), erro="Exit code 2") == "erro"
    assert r("PostToolUseFailure", "Edit", {"file_path": "x"}, erro="String not found") == "erro"
    assert r("PostToolUseFailure", "Bash", bash("pytest"), interrompido=True) == ""
    assert r("PostToolUse", "Bash", bash('git add -A && git commit -m "x"'), {"stdout": "[main 1a2b] x"}) == "commit"
    assert r("PostToolUse", "Bash", bash("git commit -m x"), {"stdout": "nothing to commit"}) == ""
    assert r("PostToolUse", "Bash", bash("git commit -m x && git push origin main"), {}) == "push"
    assert r("PostToolUse", "PowerShell", bash("git push"), "") == "push"
    assert r("PostToolUse", "Bash", bash("echo git; ls push"), {}) == ""
    assert r("PostToolUse", "Read", {"file_path": "pytest.ini"}, "") == ""


def test_hook_guarda_reacao_modo_detalhe_e_tarefas(tmp_path):
    hist = tmp_path / "historico.jsonl"
    pasta = tmp_path / "sessoes"
    hook.processar(evento("UserPromptSubmit", permission_mode="plan"), pasta, 1.0, hist)
    hook.processar(evento("PostToolUseFailure", tool_name="Bash", tool_input={"command": "pytest"},
                          error="Exit code 1"), pasta, 2.0, hist)
    r = ler(pasta)
    assert (r["estado"], r["reacao"], r["reacao_ts"], r["modo"]) == ("trabalhando", "teste_falhou", 2.0, "plan")
    hook.processar(evento("PermissionRequest", tool_name="Bash", tool_input={"command": "rm -rf  build\n"},
                          permission_mode="default"), pasta, 3.0, hist)
    r = ler(pasta)
    assert (r["detalhe"], r["reacao"], r["modo"]) == ("rm -rf build", "teste_falhou", "default")
    todos = [{"status": "completed"}, {"status": "in_progress"}, {"status": "pending"}]
    hook.processar(evento("PostToolUse", tool_name="TodoWrite", tool_input={"todos": todos}), pasta, 4.0, hist)
    assert ler(pasta)["tarefas"] == [1, 3] and ler(pasta)["detalhe"] == ""
    assert not hist.exists()
    hook.processar(evento("Stop", transcript_path="c:/t.jsonl"), pasta, 9.0, hist)
    linha = json.loads(hist.read_text(encoding="utf-8"))
    assert (linha["ts"], linha["inicio"], linha["projeto"], linha["id"]) == (9.0, 1.0, "contabil", "s1")


def test_subagente_sem_sessao_nao_cria_arquivo(tmp_path):
    assert hook.processar(evento("PostToolUse", agent_id="x"), tmp_path, 1.0) is None
    assert hook.processar(evento("PreCompact"), tmp_path, 1.0) is None
    assert list(tmp_path.iterdir()) == []
