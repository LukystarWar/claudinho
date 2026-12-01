"""Qual cena o mascote mostra agora. Puro (sem Qt): tudo vem do Contexto, então dá para testar.

Prioridade: interação com o mouse > andar > atenção > reação (teste, commit, push, erro) > pronto >
extras (vassoura, oi, bom dia, pausa) > trabalhando (malabares, clones, ferramenta, plano ou o ciclo
digitar/monitor/pensar) > ocioso (gestos, clima e cochilo).
"""

import random
from dataclasses import dataclass, field

DORMIR_DEPOIS = 180            # segundos ocioso até cochilar
DORMIR_DEPOIS_NOITE = 60
CENA_DA_FERRAMENTA_POR = 8     # segundos que a cena da ferramenta fica depois do evento
SUBAGENTE_RECENTE = 20
VARRER_POR = 15
OI_POR = 4
VOLTOU_POR = 5                 # bom dia: espreguiça e acena
PAUSA_POR = 12                 # sugestão de pausa: alonga e bebe água
REACAO_POR = 5                 # teste, commit, push, erro
GESTO_A_CADA, GESTO_POR = 9, 3   # a cada 9 s, às vezes um gesto de 3 s
GESTO_LONGO = {"detetive": 7, "guarda_chuva": 6, "leque": 6}   # os que precisam de mais tempo
DURACAO_INTERACAO = {"soltou": 0.6, "cutucou": 0.8, "danca": 3.0}
IMPULSO_DURA = 0.12            # agacha antes de pular
POUSO_POR = 0.6                # amassa e quica ao pousar
MUSICA_CICLO, MUSICA_DANCA = 30, 12   # com música, dança 12 s a cada 30 s
MUSICA_COM = {"headset": "Headset", "caixa": "Caixa de som", "alternar": "Alternar sozinho"}
MUSICA_TROCA = 120             # s com cada um quando alterna sozinho
EM_MOVIMENTO = {"arrastado", "voando", "quicando", "caindo", "paraquedas", "impulso", "saltando", "pousando",
                "freando", "andando"}                    # a caixa de som não sai do chão junto
SENTAR_DEPOIS = 40             # segundos ocioso até sentar na beirada
SENTA_EM = {"sentado", "respirando", "olhar", "relogio", "espreguicar", "bocejar", "cafe", "detetive",
            "guarda_chuva", "leque", "dormindo", "mole"}     # o que dá para fazer sentado

FERRAMENTAS = {
    "Bash": "terminal", "PowerShell": "terminal",
    "Read": "detetive", "Grep": "detetive", "Glob": "detetive",
    "Edit": "lapis", "Write": "lapis", "NotebookEdit": "lapis",
    "WebSearch": "globo", "WebFetch": "globo",
    "Agent": "clones", "Task": "clones",
    "EnterPlanMode": "planejando", "ExitPlanMode": "planejando",
    "TodoWrite": "checklist", "TaskCreate": "checklist", "TaskUpdate": "checklist",
}
CENA_DA_REACAO = {"teste_ok": "comemorando", "teste_falhou": "triste", "commit": "carimbo",
                  "push": "foguete", "erro": "dodoi"}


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
    mes: int = 3
    dia: int = 15
    dia_semana: int = 2              # 0 = segunda ... 4 = sexta
    interacao: str = ""              # carinho, arrastando, voando, soltou, cutucou, danca
    interacao_desde: float = 0.0
    andando: bool = False
    direcao: int = 0                 # para onde anda: -1 esquerda, 1 direita
    saltando: bool = False           # pulando para outra altura
    reacao: str = ""                 # da sessão mais recente (ver CENA_DA_REACAO)
    reacao_ts: float = 0.0
    modo: str = ""                   # permission_mode da sessão mais recente
    tarefas: tuple = ()              # (feitas, total) do TodoWrite
    voltou_ts: float = 0.0           # voltou depois de 30 min longe
    pausa_ts: float = 0.0            # 50 min de uso contínuo
    clima: str = ""                  # chuva, calor ou ""
    aniversario: bool = False
    nao_perturbe: bool = False
    olhar_mouse: tuple | None = None  # direção do cursor quando está perto
    impulso: bool = False            # agachado, prestes a pular
    pouso_ts: float = 0.0            # quando pousou de um pulo ou voo
    freando: bool = False            # derrapando no fim de uma corrida
    freada_ts: float = 0.0           # quando começou a derrapar
    pode_sentar: bool = False        # o lugar de agora deixa sentar (fora da barra e sem espiar)
    paraquedas: bool = False         # numa descida alta, de guarda-chuva
    caindo: bool = False             # a janela de baixo sumiu
    cena_forcada: str = ""           # só o sandbox usa: mostra esta cena e ignora o resto
    roupa: dict | None = None        # do armário (roupas.py)
    chapeus_automaticos: bool = False  # o chapéu da data ou da cena entra no lugar do da roupa
    musica: bool = False             # o Spotify está tocando
    musica_com: str = "headset"      # como ele ouve: headset, caixa (de som, no chão) ou alternar
    sem_espaco: bool = False         # na barra ou espiando: não cabe nada no chão ao lado
    recursos: dict = field(default_factory=dict)

    def ligado(self, chave):
        return self.recursos.get(chave, True)

    def noite(self):
        return self.hora >= 22 or self.hora < 5


def cena_da_ferramenta(nome):
    if nome.startswith("mcp__"):
        return "antena"
    return FERRAMENTAS.get(nome)


def recente(ts, t, por):
    return ts and 0 <= t - ts < por


def cena(ctx):
    if ctx.cena_forcada:
        return ctx.cena_forcada
    t = ctx.t
    if ctx.ligado("interacao") and ctx.interacao:
        dt = t - ctx.interacao_desde
        if ctx.interacao == "arrastando":
            return "arrastado"
        if ctx.interacao == "voando":
            return "voando"
        if ctx.interacao == "carinho":
            return "carinho"
        if dt < DURACAO_INTERACAO.get(ctx.interacao, 0):
            return {"soltou": "quicando", "cutucou": "susto", "danca": "dancando"}[ctx.interacao]
    if ctx.caindo and ctx.ligado("movimento"):
        return "caindo"
    if ctx.paraquedas and ctx.ligado("movimento"):
        return "paraquedas"
    if ctx.saltando:
        return "impulso" if ctx.impulso and ctx.ligado("movimento") else "saltando"
    if ctx.ligado("movimento") and recente(ctx.pouso_ts, t, POUSO_POR):
        return "pousando"
    if ctx.freando and ctx.ligado("movimento"):
        return "freando"
    if ctx.andando:
        return "andando"

    dt = t - ctx.desde
    if ctx.estado == "atencao":
        ciclo = dt % 6.4
        return "pulando" if ciclo < 2.4 else "relogio" if ciclo < 5.4 else "desconjuntar"
    if ctx.ligado("reacoes") and ctx.reacao in CENA_DA_REACAO and recente(ctx.reacao_ts, t, REACAO_POR):
        return CENA_DA_REACAO[ctx.reacao]
    if ctx.estado == "pronto":
        return "acenando"
    if ctx.ligado("extras"):
        if recente(ctx.compactando_ts, t, VARRER_POR):
            return "varrendo"
        if recente(ctx.oi_ts, t, OI_POR):
            return "acenando"
    if ctx.ligado("ambiente") and recente(ctx.voltou_ts, t, VOLTOU_POR):
        return "espreguicar" if t - ctx.voltou_ts < 2.2 else "acenando"
    if ctx.ligado("produtividade") and recente(ctx.pausa_ts, t, PAUSA_POR):
        return "espreguicar" if (t - ctx.pausa_ts) % 6 < 2.5 else "agua"

    if ctx.estado == "trabalhando":
        if ctx.ligado("extras") and ctx.n_trabalhando >= 3 and (t // 8) % 2 == 0:
            return "malabarismo"
        if ctx.ligado("ferramentas"):
            if recente(ctx.subagente_ts, t, SUBAGENTE_RECENTE):
                return "clones"
            propria = cena_da_ferramenta(ctx.ferramenta)
            if propria and t - ctx.ferramenta_ts < CENA_DA_FERRAMENTA_POR:
                return propria
            if ctx.modo == "plan":
                return "planejando" if dt % 15 < 9 else "pensando"
        ciclo = dt % 15
        return "digitando" if ciclo < 6 else "monitor" if ciclo < 12 else "pensando"

    dormir = DORMIR_DEPOIS_NOITE if ctx.ligado("ambiente") and ctx.noite() else DORMIR_DEPOIS
    tocando = com_musica(ctx)
    if tocando and t % MUSICA_CICLO < MUSICA_DANCA:
        return "musica"
    if dt > dormir and not tocando:
        return "dormindo"
    gesto = random.Random(int(t // GESTO_A_CADA)).choice(gestos(ctx))
    if t % GESTO_A_CADA < GESTO_LONGO.get(gesto, GESTO_POR):
        return gesto
    return "sentado" if sentado(ctx, "sentado") else "respirando"


def com_musica(ctx):
    """Há música para curtir: não perturbe tem precedência."""
    return bool(ctx.ligado("pc") and ctx.musica and not ctx.nao_perturbe)


def ouve_com(ctx):
    """"headset" ou "caixa" agora; valor desconhecido no config vale headset."""
    if ctx.musica_com == "alternar":
        return "caixa" if int(ctx.t // MUSICA_TROCA) % 2 else "headset"
    return "caixa" if ctx.musica_com == "caixa" else "headset"


def sentado(ctx, nome):
    """Sentar é postura: depois de um tempo parado, a cena (e os gestos) acontecem sentado."""
    return bool(ctx.ligado("movimento") and ctx.pode_sentar and ctx.estado == "ocioso" and nome in SENTA_EM
                and ctx.t - ctx.desde >= SENTAR_DEPOIS)


def gestos(ctx):
    """Gestos ociosos que podem ser sorteados agora."""
    lista = ["olhar", "relogio", "respirando"]
    if ctx.ligado("ambiente"):
        lista += ["espreguicar", "bocejar"]
        if 6 <= ctx.hora < 10:
            lista += ["cafe", "cafe"]
    if ctx.ligado("extras"):
        lista += ["detetive"]                    # bisbilhota a tela de quem usa
    if ctx.ligado("clima") and ctx.clima == "chuva":
        lista += ["guarda_chuva", "guarda_chuva"]
    elif ctx.ligado("clima") and ctx.clima == "calor":
        lista += ["leque", "leque"]
    return lista


def enfeites(ctx, nome):
    """Detalhes por cima da cena: suor, olheiras, chapéu, óculos escuros, fones e a postura sentada."""
    trabalhando = ctx.estado == "trabalhando" and ctx.ligado("extras")
    datas = ctx.ligado("datas")
    chapeu = None
    if nome == "detetive":
        chapeu = "cacador"
    elif nome in ("guarda_chuva", "paraquedas"):
        chapeu = None                           # o guarda-chuva já cobre a cabeça
    elif datas and ctx.aniversario:
        chapeu = "festa"
    elif ctx.ligado("extras") and ctx.mes == 12:
        chapeu = "gorro"
    elif datas and ctx.mes == 6:
        chapeu = "palha"                         # festa junina
    elif ctx.ligado("ambiente") and ctx.noite():
        chapeu = "touca"
    return {
        "suor": (trabalhando and ctx.duracao > 600 and nome not in ("monitor", "terminal")) or nome == "leque",
        "olheiras": trabalhando and ctx.duracao > 1800,
        "chapeu": chapeu,
        "oculos": datas and ctx.dia_semana == 4 and 14 <= ctx.hora < 22 and nome not in ("dormindo", "detetive"),
        "fones": ctx.nao_perturbe,
        "headset": com_musica(ctx) and (ouve_com(ctx) == "headset" or ctx.sem_espaco),
        "caixa": com_musica(ctx) and ouve_com(ctx) == "caixa" and not ctx.sem_espaco and nome not in EM_MOVIMENTO,
        "sentado": sentado(ctx, nome),
    }
