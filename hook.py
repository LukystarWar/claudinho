"""Hook do Claude Code: grava o estado de cada sessão num arquivo que o claudinho lê.

Só biblioteca padrão, para abrir rápido. Nunca imprime nada e sempre sai com 0: um erro aqui não pode
travar nem atrasar o Claude Code.
"""

import json
import os
import re
import sys
import time
from pathlib import Path

ESTADO_DO_EVENTO = {
    "UserPromptSubmit": "trabalhando",
    "PostToolUse": "trabalhando",       # tira o "atenção" depois que a permissão é dada
    "PermissionRequest": "atencao",
    "Notification": "atencao",
    "PreToolUse": "atencao",            # registrado só com matcher AskUserQuestion
    "Stop": "pronto",
}
# idle_prompt chega 60 s depois do Stop e viraria um falso "atenção"; permission_prompt repete o
# PermissionRequest, só que sem o nome da ferramenta (apagaria a do balão)
NOTIFICACOES_IGNORADAS = {"idle_prompt", "auth_success", "permission_prompt"}
ID_VALIDO = re.compile(r"^[A-Za-z0-9_-]{1,80}$")    # vira nome de arquivo


def pasta_sessoes():
    """%LOCALAPPDATA%/claudinho/sessoes (ou CLAUDINHO_DADOS, usado nos testes)."""
    base = os.environ.get("CLAUDINHO_DADOS") or os.path.join(
        os.environ.get("LOCALAPPDATA") or str(Path.home()), "claudinho")
    return Path(base) / "sessoes"


def processar(dados, pasta, agora):
    """Aplica um evento do hook à sessão. Devolve o estado gravado, "fim", ou None se nada mudou."""
    if not isinstance(dados, dict):
        return None
    sid = str(dados.get("session_id") or "")
    if not ID_VALIDO.match(sid):
        return None
    evento = dados.get("hook_event_name")
    arquivo = pasta / f"{sid}.json"

    if evento == "SessionEnd":
        arquivo.unlink(missing_ok=True)
        return "fim"
    if dados.get("agent_id"):                                # subagente: quem manda é a sessão principal
        return None
    if evento == "Stop" and dados.get("stop_hook_active"):
        return None
    if evento == "PreToolUse" and dados.get("tool_name") != "AskUserQuestion":
        return None
    if evento == "Notification" and dados.get("notification_type") in NOTIFICACOES_IGNORADAS:
        return None
    estado = ESTADO_DO_EVENTO.get(evento)
    if estado is None:
        return None

    # a pasta do começo da sessão é o projeto; depois o Claude pode entrar em subpastas (cd)
    cwd = _cwd_anterior(arquivo) or str(dados.get("cwd") or "")
    registro = {
        "estado": estado,
        "cwd": cwd,
        "projeto": Path(cwd).name or cwd or sid[:8],
        "evento": evento,
        "ferramenta": str(dados.get("tool_name") or ""),
        "ts": agora,
    }
    pasta.mkdir(parents=True, exist_ok=True)
    tmp = pasta / f".{sid}.{os.getpid()}.tmp"
    tmp.write_text(json.dumps(registro, ensure_ascii=False), encoding="utf-8")
    # o app nunca lê um arquivo pela metade; no Windows o replace falha se ele estiver lendo bem agora
    for _ in range(50):
        try:
            os.replace(tmp, arquivo)
            return estado
        except PermissionError:
            time.sleep(0.01)
    tmp.unlink(missing_ok=True)
    return None


def _cwd_anterior(arquivo):
    try:
        cwd = json.loads(arquivo.read_text(encoding="utf-8")).get("cwd")
    except (OSError, ValueError, AttributeError):
        return ""
    return cwd if isinstance(cwd, str) else ""


def main():
    try:
        bruto = sys.stdin.buffer.read().decode("utf-8-sig", "replace")    # -sig: aceita entrada com BOM
        dados = json.loads(bruto or "{}")
        processar(dados, pasta_sessoes(), time.time())
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
