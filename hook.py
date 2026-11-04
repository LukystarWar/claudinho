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
    "SessionStart": "aberta",
}
# idle_prompt chega 60 s depois do Stop e viraria um falso "atenção"; permission_prompt repete o
# PermissionRequest, só que sem o nome da ferramenta (apagaria a do balão)
NOTIFICACOES_IGNORADAS = {"idle_prompt", "auth_success", "permission_prompt"}
ID_VALIDO = re.compile(r"^[A-Za-z0-9_-]{1,80}$")    # vira nome de arquivo
TAMANHO_RESUMO = 200


def pasta_dados():
    """%LOCALAPPDATA%/claudinho (ou CLAUDINHO_DADOS, usado nos testes)."""
    return Path(os.environ.get("CLAUDINHO_DADOS") or os.path.join(
        os.environ.get("LOCALAPPDATA") or str(Path.home()), "claudinho"))


def pasta_sessoes():
    return pasta_dados() / "sessoes"


def processar(dados, pasta, agora):
    """Aplica um evento do hook à sessão. Devolve o que foi gravado, "fim", ou None se nada mudou."""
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
    anterior = _registro_anterior(arquivo)
    # subagente e /compact só marcam o instante: o estado continua sendo o da sessão principal
    if dados.get("agent_id"):
        return _gravar(pasta, sid, {**anterior, "subagente_ts": agora}, "subagente") if anterior else None
    if evento == "PreCompact" or (evento == "SessionStart" and dados.get("source") == "compact"):
        if not anterior:
            return None
        return _gravar(pasta, sid, {**anterior, "compactando_ts": agora if evento == "PreCompact" else 0},
                       "compactando")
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
    cwd = str(anterior.get("cwd") or dados.get("cwd") or "")
    if evento == "UserPromptSubmit":
        resumo = ""
    elif evento == "Stop":
        resumo = " ".join(str(dados.get("last_assistant_message") or "").split())[:TAMANHO_RESUMO]
    else:
        resumo = anterior.get("resumo", "")
    registro = {
        "estado": estado,
        "cwd": cwd,
        "projeto": Path(cwd).name or cwd or sid[:8],
        "evento": evento,
        "ferramenta": str(dados.get("tool_name") or ""),
        "ts": agora,
        "inicio": agora if evento in ("UserPromptSubmit", "SessionStart") else anterior.get("inicio", agora),
        "transcript": str(dados.get("transcript_path") or anterior.get("transcript") or ""),
        "resumo": resumo,
        "subagente_ts": anterior.get("subagente_ts", 0),
        "compactando_ts": anterior.get("compactando_ts", 0),
    }
    return _gravar(pasta, sid, registro, estado)


def _gravar(pasta, sid, registro, resultado):
    pasta.mkdir(parents=True, exist_ok=True)
    tmp = pasta / f".{sid}.{os.getpid()}.tmp"
    tmp.write_text(json.dumps(registro, ensure_ascii=False), encoding="utf-8")
    # o app nunca lê um arquivo pela metade; no Windows o replace falha se ele estiver lendo bem agora
    for _ in range(50):
        try:
            os.replace(tmp, pasta / f"{sid}.json")
            return resultado
        except PermissionError:
            time.sleep(0.01)
    tmp.unlink(missing_ok=True)
    return None


def _registro_anterior(arquivo):
    try:
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return dados if isinstance(dados, dict) else {}


def main():
    try:
        bruto = sys.stdin.buffer.read().decode("utf-8-sig", "replace")    # -sig: aceita entrada com BOM
        processar(json.loads(bruto or "{}"), pasta_sessoes(), time.time())
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
