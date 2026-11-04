"""Qual cena o mascote mostra agora. Puro (sem Qt): tudo vem do Contexto, então dá para testar.

Prioridade: interação com o mouse > andar > atenção > pronto > extras (vassoura, oi) > trabalhando
(ferramenta, clones, malabares ou o ciclo digitar/monitor/pensar) > ocioso (gestos e cochilo).
"""

import random
from dataclasses import dataclass, field

DORMIR_DEPOIS = 180            # segundos ocioso até cochilar
DORMIR_DEPOIS_NOITE = 60
CENA_DA_FERRAMENTA_POR = 8     # segundos que a cena da ferramenta fica depois do evento
SUBAGENTE_RECENTE = 20
VARRER_POR = 15
OI_POR = 4
DURACAO_INTERACAO = {"soltou": 0.6, "cutucou": 0.8, "danca": 3.0}

FERRAMENTAS = {
    "Bash": "terminal", "PowerShell": "terminal",
    "Read": "lupa", "Grep": "lupa", "Glob": "lupa",
    "Edit": "lapis", "Write": "lapis", "NotebookEdit": "lapis",
    "WebSearch": "globo", "WebFetch": "globo",
    "Agent": "clones", "Task": "clones",
}


@dataclass
class Contexto:
    estado: str = "ocioso"
    t: float = 0.0
    desde: float = 0.0               # quando o estado mudou
    piscando: bool = False
    ferramenta: str = ""
    ferramenta_ts: float = 0.0
    n_trabalhando: int = 0
    duracao: float = 0.0             # da tarefa mais longa em andamento
    subagente_ts: float = 0.0
    compactando_ts: float = 0.0
    oi_ts: float = 0.0
    hora: int = 12
    mes: int = 6
    interacao: str = ""              # carinho, arrastando, soltou, cutucou, danca
    interacao_desde: float = 0.0
    andando: bool = False
    recursos: dict = field(default_factory=dict)

    def ligado(self, chave):
        return self.recursos.get(chave, True)

    def noite(self):
        return self.hora >= 22 or self.hora < 5


def cena_da_ferramenta(nome):
    if nome.startswith("mcp__"):
        return "antena"
    return FERRAMENTAS.get(nome)


def cena(ctx):
    t = ctx.t
    if ctx.ligado("interacao") and ctx.interacao:
        dt = t - ctx.interacao_desde
        if ctx.interacao == "arrastando":
            return "arrastado"
        if ctx.interacao == "carinho":
            return "carinho"
        if dt < DURACAO_INTERACAO.get(ctx.interacao, 0):
            return {"soltou": "quicando", "cutucou": "susto", "danca": "dancando"}[ctx.interacao]
    if ctx.andando:
        return "andando"

    dt = t - ctx.desde
    if ctx.estado == "atencao":
        ciclo = dt % 6.4
        return "pulando" if ciclo < 2.4 else "relogio" if ciclo < 5.4 else "desconjuntar"
    if ctx.estado == "pronto":
        return "acenando"
    if ctx.ligado("extras"):
        if ctx.compactando_ts and t - ctx.compactando_ts < VARRER_POR:
            return "varrendo"
        if ctx.oi_ts and t - ctx.oi_ts < OI_POR:
            return "acenando"

    if ctx.estado == "trabalhando":
        if ctx.ligado("extras") and ctx.n_trabalhando >= 3 and (t // 8) % 2 == 0:
            return "malabarismo"
        if ctx.ligado("ferramentas"):
            if ctx.subagente_ts and t - ctx.subagente_ts < SUBAGENTE_RECENTE:
                return "clones"
            propria = cena_da_ferramenta(ctx.ferramenta)
            if propria and t - ctx.ferramenta_ts < CENA_DA_FERRAMENTA_POR:
                return propria
        ciclo = dt % 15
        return "digitando" if ciclo < 6 else "monitor" if ciclo < 12 else "pensando"

    dormir = DORMIR_DEPOIS_NOITE if ctx.ligado("ambiente") and ctx.noite() else DORMIR_DEPOIS
    if dt > dormir:
        return "dormindo"
    if t % 9 < 3:                                # a cada 9 s, às vezes um gesto de 3 s
        gestos = ["olhar", "relogio", "respirando"]
        if ctx.ligado("ambiente"):
            gestos += ["espreguicar", "bocejar"]
            if 6 <= ctx.hora < 10:
                gestos += ["cafe", "cafe"]
        return random.Random(int(t // 9)).choice(gestos)
    return "respirando"


def enfeites(ctx, nome):
    """Detalhes por cima da cena: suor, olheiras, chapéu."""
    trabalhando = ctx.estado == "trabalhando" and ctx.ligado("extras")
    chapeu = None
    if ctx.ligado("extras") and ctx.mes == 12:
        chapeu = "gorro"
    elif ctx.ligado("ambiente") and ctx.noite():
        chapeu = "touca"
    return {
        "suor": trabalhando and ctx.duracao > 600 and nome not in ("monitor", "terminal"),
        "olheiras": trabalhando and ctx.duracao > 1800,
        "chapeu": chapeu,
    }
