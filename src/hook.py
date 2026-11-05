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
    "PostToolUseFailure": "trabalhando",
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
TAMANHO_DETALHE = 200
# reações do mascote ao resultado de uma ferramenta (ver reacao())
TESTE = re.compile(r"\b(pytest|unittest|vitest|jest|phpunit|(npm|yarn|pnpm)( run)? test|go test|cargo test)\b")
TESTE_FALHOU = re.compile(r"\b[1-9]\d* (failed|errors?)\b|\bFAILED\b|^FAIL\b|Tests:.*\bfailed", re.M)
TESTE_PASSOU = re.compile(r"\b\d+ passed\b|^OK\b|Tests:.*\bpassed|^PASS\b|^ok\s", re.M)
GIT_PUSH = re.compile(r"\bgit\b[^|;&\n]*\bpush\b")
GIT_COMMIT = re.compile(r"\bgit\b[^|;&\n]*\bcommit\b")
SHELL = ("Bash", "PowerShell")


def pasta_dados():
    """%LOCALAPPDATA%/claudinho (ou CLAUDINHO_DADOS, usado nos testes)."""
    return Path(os.environ.get("CLAUDINHO_DADOS") or os.path.join(
        os.environ.get("LOCALAPPDATA") or str(Path.home()), "claudinho"))


def pasta_sessoes():
    return pasta_dados() / "sessoes"


def _saida(resposta):
    """stdout + stderr do Bash/PowerShell (o tool_response pode vir como dict ou texto)."""
    if isinstance(resposta, dict):
        return f"{resposta.get('stdout') or ''}\n{resposta.get('stderr') or ''}"
    return str(resposta or "")


def reacao(evento, ferramenta, entrada, resposta="", erro="", interrompido=False):
    """Como o mascote reage ao resultado: teste_ok, teste_falhou, commit, push, erro ou ""."""
    if interrompido:
        return ""
    comando = str(entrada.get("command") or "") if isinstance(entrada, dict) and ferramenta in SHELL else ""
    teste = bool(TESTE.search(comando))
    if evento == "PostToolUseFailure":
        return "teste_falhou" if teste else "erro"
    if evento != "PostToolUse" or not comando:
        return ""
    saida = _saida(resposta)[-4000:]
    if teste:                                   # com "| tail" o comando sai com 0 mesmo falhando
        return "teste_falhou" if TESTE_FALHOU.search(saida) else "teste_ok" if TESTE_PASSOU.search(saida) else ""
    if GIT_PUSH.search(comando):
        return "push"
    if GIT_COMMIT.search(comando) and "nothing to commit" not in saida:
        return "commit"
    return ""


def detalhe(ferramenta, entrada):
    """O que a ferramenta quer fazer, para a prévia da permissão: comando, arquivo, URL ou busca."""
    if not isinstance(entrada, dict):
        return ""
    for chave in ("command", "file_path", "notebook_path", "url", "query", "pattern", "description"):
        if entrada.get(chave):
            return " ".join(str(entrada[chave]).split())[:TAMANHO_DETALHE]
    return ""


def tarefas(ferramenta, entrada, anterior):
    """[feitas, total] da lista do TodoWrite; as outras ferramentas mantêm o que havia."""
    if ferramenta == "TodoWrite" and isinstance(entrada, dict) and isinstance(entrada.get("todos"), list):
        itens = [t for t in entrada["todos"] if isinstance(t, dict)]
        return [sum(1 for t in itens if t.get("status") == "completed"), len(itens)]
    return anterior


def anotar_historico(arquivo, registro, sid):
    """Uma linha por tarefa concluída (Stop), para o placar do dia e as últimas tarefas."""
    linha = {"ts": registro["ts"], "id": sid, "projeto": registro["projeto"], "cwd": registro["cwd"],
             "inicio": registro["inicio"], "transcript": registro["transcript"]}
    try:
        with open(arquivo, "a", encoding="utf-8") as saida:
            saida.write(json.dumps(linha, ensure_ascii=False) + "\n")
    except OSError:
        pass


def processar(dados, pasta, agora, historico=None):
    """Aplica um evento do hook à sessão. Devolve o que foi gravado, "fim", ou None se nada mudou.
    historico: arquivo .jsonl das tarefas concluídas (padrão: ao lado da pasta das sessões)."""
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
    ferramenta = str(dados.get("tool_name") or "")
    entrada = dados.get("tool_input")
    nova_reacao = reacao(evento, ferramenta, entrada, dados.get("tool_response"), dados.get("error"),
                         bool(dados.get("is_interrupt")))
    registro = {
        "estado": estado,
        "cwd": cwd,
        "projeto": Path(cwd).name or cwd or sid[:8],
        "evento": evento,
        "ferramenta": ferramenta,
        "ts": agora,
        "inicio": agora if evento in ("UserPromptSubmit", "SessionStart") else anterior.get("inicio", agora),
        "transcript": str(dados.get("transcript_path") or anterior.get("transcript") or ""),
        "resumo": resumo,
        "subagente_ts": anterior.get("subagente_ts", 0),
        "compactando_ts": anterior.get("compactando_ts", 0),
        "reacao": nova_reacao or anterior.get("reacao", ""),
        "reacao_ts": agora if nova_reacao else anterior.get("reacao_ts", 0),
        "modo": str(dados.get("permission_mode") or anterior.get("modo") or ""),
        "detalhe": detalhe(ferramenta, entrada) if evento == "PermissionRequest" else "",
        "tarefas": tarefas(ferramenta, entrada, anterior.get("tarefas")),
    }
    resultado = _gravar(pasta, sid, registro, estado)
    if resultado and evento == "Stop":
        anotar_historico(historico or pasta.parent / "historico.jsonl", registro, sid)
    return resultado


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
