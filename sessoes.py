"""Lê a pasta de sessões e resume o que o mascote deve mostrar. Sem Qt, para testar."""

import json
import time
from dataclasses import dataclass
from pathlib import Path

EXPIRA = 6 * 3600          # sessão sem evento há 6 h some (VS Code fechado sem SessionEnd)
PARADO = 30 * 60           # "trabalhando" sem evento há 30 min provavelmente morreu
ESTADOS = ("trabalhando", "atencao", "pronto")
ALERTAS = ("atencao", "pronto")


@dataclass(frozen=True)
class Sessao:
    id: str
    estado: str            # trabalhando, atencao, pronto ou parado
    cwd: str
    projeto: str
    ferramenta: str
    ts: float

    @property
    def chave(self):
        """Identifica este evento da sessão: um evento novo tem outra chave e volta a avisar."""
        return (self.id, self.ts)


def ler_sessoes(pasta, agora=None):
    """Sessões válidas da pasta, mais recentes primeiro. Arquivo ilegível ou antigo é ignorado."""
    agora = time.time() if agora is None else agora
    sessoes = []
    for arquivo in Path(pasta).glob("*.json"):
        try:
            dados = json.loads(arquivo.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(dados, dict):
            continue
        estado, ts = dados.get("estado"), dados.get("ts")
        if estado not in ESTADOS or not isinstance(ts, (int, float)) or agora - ts > EXPIRA:
            continue
        if estado == "trabalhando" and agora - ts > PARADO:
            estado = "parado"
        sessoes.append(Sessao(arquivo.stem, estado, str(dados.get("cwd") or ""),
                              str(dados.get("projeto") or arquivo.stem[:8]),
                              str(dados.get("ferramenta") or ""), float(ts)))
    return sorted(sessoes, key=lambda s: s.ts, reverse=True)


def pendentes(sessoes, vistos):
    """Alertas que ainda não foram vistos (vistos: conjunto de chaves). Atenção vem antes de pronto."""
    lista = [s for s in sessoes if s.estado in ALERTAS and s.chave not in vistos]
    return sorted(lista, key=lambda s: (s.estado != "atencao", -s.ts))


def estado_geral(sessoes, vistos):
    """O humor do mascote: atencao > pronto > trabalhando > ocioso."""
    pend = pendentes(sessoes, vistos)
    if pend:
        return pend[0].estado
    if any(s.estado == "trabalhando" for s in sessoes):
        return "trabalhando"
    return "ocioso"


def novos_alertas(sessoes, conhecidos):
    """Alertas que surgiram desde a última leitura (conhecidos: chaves já avisadas)."""
    return [s for s in sessoes if s.estado in ALERTAS and s.chave not in conhecidos]


def frase(sessao):
    """Texto do balão e do Telegram."""
    if sessao.estado == "pronto":
        return f"{sessao.projeto}: pronto ✓"
    if sessao.ferramenta == "AskUserQuestion":
        return f"{sessao.projeto}: tem uma pergunta"
    if sessao.ferramenta:
        return f"{sessao.projeto}: pede permissão ({sessao.ferramenta})"
    return f"{sessao.projeto}: precisa de você"
