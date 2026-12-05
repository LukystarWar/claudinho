"""Lê sessões e recados e resume o que o mascote deve mostrar. Sem Qt, para testar."""

import json
import re
import textwrap
import time
from dataclasses import dataclass
from pathlib import Path

EXPIRA = 6 * 3600          # sessão sem evento há 6 h some (VS Code fechado sem SessionEnd)
PARADO = 30 * 60           # "trabalhando" sem evento há 30 min provavelmente morreu
ESTADOS = ("trabalhando", "atencao", "pronto", "aberta")
ALERTAS = ("atencao", "pronto")
HUMORES = ("info", "pronto", "atencao")
LINHAS_DO_TITULO = 400     # o título fica no começo do transcript, que pode ter dezenas de MB
TAMANHO_TITULO = 60


@dataclass(frozen=True)
class Sessao:
    id: str
    estado: str            # trabalhando, atencao, pronto, aberta ou parado
    cwd: str
    projeto: str
    ferramenta: str
    ts: float
    evento: str = ""
    inicio: float = 0.0
    transcript: str = ""
    resumo: str = ""
    subagente_ts: float = 0.0
    compactando_ts: float = 0.0
    reacao: str = ""       # teste_ok, teste_falhou, commit, push, erro (ver hook.reacao)
    reacao_ts: float = 0.0
    modo: str = ""         # permission_mode: default, plan, acceptEdits...
    detalhe: str = ""      # o que a permissão pendente quer fazer (comando, arquivo, URL)
    tarefas: tuple = ()    # (feitas, total) da lista do TodoWrite

    @property
    def chave(self):
        """Identifica este evento da sessão: um evento novo tem outra chave e volta a avisar."""
        return (self.id, self.ts)


@dataclass(frozen=True)
class Recado:
    """Balão pedido por um script via falar.py."""
    id: str
    texto: str
    humor: str
    ts: float
    expira: float

    @property
    def chave(self):
        return (self.id, self.ts)


def _numero(dados, chave, padrao=0.0):
    valor = dados.get(chave)
    return float(valor) if isinstance(valor, (int, float)) and not isinstance(valor, bool) else padrao


def _ler_json(arquivo):
    try:
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return dados if isinstance(dados, dict) else None


def ler_sessoes(pasta, agora=None):
    """Sessões válidas da pasta, mais recentes primeiro. Arquivo ilegível ou antigo é ignorado."""
    agora = time.time() if agora is None else agora
    sessoes = []
    for arquivo in Path(pasta).glob("*.json"):
        dados = _ler_json(arquivo)
        if dados is None:
            continue
        estado, ts = dados.get("estado"), _numero(dados, "ts", None)
        if estado not in ESTADOS or ts is None or agora - ts > EXPIRA:
            continue
        if estado == "trabalhando" and agora - ts > PARADO:
            estado = "parado"
        texto = lambda k: str(dados.get(k) or "")
        tarefas = dados.get("tarefas")
        tarefas = tuple(tarefas) if (isinstance(tarefas, list) and len(tarefas) == 2
                                     and all(isinstance(n, int) for n in tarefas)) else ()
        sessoes.append(Sessao(arquivo.stem, estado, texto("cwd"), texto("projeto") or arquivo.stem[:8],
                              texto("ferramenta"), ts, texto("evento"), _numero(dados, "inicio", ts),
                              texto("transcript"), texto("resumo"), _numero(dados, "subagente_ts"),
                              _numero(dados, "compactando_ts"), texto("reacao"), _numero(dados, "reacao_ts"),
                              texto("modo"), texto("detalhe"), tarefas))
    return sorted(sessoes, key=lambda s: s.ts, reverse=True)


def ler_recados(pasta, agora=None):
    """(recados válidos do mais antigo ao mais novo, arquivos vencidos ou quebrados para apagar)."""
    agora = time.time() if agora is None else agora
    validos, lixo = [], []
    for arquivo in Path(pasta).glob("*.json"):
        dados = _ler_json(arquivo)
        texto = str(dados.get("texto") or "").strip() if dados else ""
        ts, expira = (_numero(dados, "ts", None), _numero(dados, "expira", None)) if dados else (None, None)
        if not texto or ts is None or expira is None or expira <= agora:
            lixo.append(arquivo)
            continue
        humor = dados.get("humor") if dados.get("humor") in HUMORES else "info"
        validos.append(Recado(arquivo.stem, texto[:200], humor, ts, expira))
    return sorted(validos, key=lambda r: r.ts), lixo


def titulo(transcript):
    """Título da conversa: custom-title > ai-title > primeira mensagem do usuário. "" se não houver."""
    personalizado = automatico = primeira = ""
    try:
        with open(transcript, encoding="utf-8", errors="replace") as arquivo:
            for i, linha in enumerate(arquivo):
                if i >= LINHAS_DO_TITULO:
                    break
                try:
                    registro = json.loads(linha)
                except ValueError:
                    continue
                if not isinstance(registro, dict):
                    continue
                tipo = registro.get("type")
                if tipo == "custom-title" and registro.get("customTitle"):
                    personalizado = str(registro["customTitle"])
                elif tipo == "ai-title" and registro.get("aiTitle"):
                    automatico = str(registro["aiTitle"])
                elif tipo == "user" and not primeira:
                    primeira = _texto_do_usuario(registro.get("message"))
    except (OSError, TypeError):
        return ""
    escolhido = " ".join((personalizado or automatico or primeira).split())
    return escolhido if len(escolhido) <= TAMANHO_TITULO else escolhido[:TAMANHO_TITULO - 1] + "…"


def _texto_do_usuario(mensagem):
    conteudo = mensagem.get("content") if isinstance(mensagem, dict) else None
    if isinstance(conteudo, list):
        conteudo = next((c.get("text") for c in conteudo if isinstance(c, dict) and c.get("type") == "text"), "")
    conteudo = str(conteudo or "").strip()
    return "" if conteudo.startswith("<") else conteudo         # <system-reminder>, <ide_selection>...


FIM_DO_TRANSCRIPT = 512 * 1024    # o uso de tokens da última resposta está sempre no fim


def limite_contexto(modelo, configurado=0):
    """Tamanho da janela de contexto. O transcript não diz; o config manda, senão chuta pelo modelo."""
    if configurado:
        return int(configurado)
    return 200_000 if "haiku" in (modelo or "") else 1_000_000


def uso_contexto(transcript, configurado=0):
    """(tokens, fração da janela) da última resposta do assistente, ou None se não der para saber.
    Tokens = entrada + cache lido + cache criado: é o que a próxima chamada já carrega."""
    try:
        with open(transcript, "rb") as arquivo:
            arquivo.seek(0, 2)
            tamanho = arquivo.tell()
            arquivo.seek(max(0, tamanho - FIM_DO_TRANSCRIPT))
            linhas = arquivo.read().decode("utf-8", "replace").splitlines()
    except (OSError, TypeError, ValueError):
        return None
    for linha in reversed(linhas):
        if '"usage"' not in linha:
            continue
        try:
            registro = json.loads(linha)
        except ValueError:
            continue                                 # a primeira linha pode ter vindo cortada
        mensagem = registro.get("message") if isinstance(registro, dict) else None
        uso = mensagem.get("usage") if isinstance(mensagem, dict) else None
        if registro.get("type") != "assistant" or not isinstance(uso, dict):
            continue
        tokens = sum(int(uso.get(k) or 0) for k in
                     ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
        return tokens, min(1.0, tokens / limite_contexto(mensagem.get("model"), configurado))
    return None


def ler_historico(arquivo, limite=500):
    """Tarefas concluídas (o hook anota cada Stop), da mais recente para a mais antiga."""
    try:
        linhas = Path(arquivo).read_text(encoding="utf-8").splitlines()[-limite:]
    except OSError:
        return []
    itens = []
    for linha in linhas:
        try:
            item = json.loads(linha)
        except ValueError:
            continue
        if isinstance(item, dict) and isinstance(item.get("ts"), (int, float)):
            itens.append(item)
    return sorted(itens, key=lambda i: i["ts"], reverse=True)


def duracao_da_tarefa(item):
    inicio = item.get("inicio")
    return max(0.0, item["ts"] - inicio) if isinstance(inicio, (int, float)) and inicio > 0 else 0.0


def placar(historico, inicio_do_dia):
    """(tarefas concluídas, segundos de Claude trabalhando) a partir de inicio_do_dia."""
    hoje = [i for i in historico if i["ts"] >= inicio_do_dia]
    return len(hoje), sum(duracao_da_tarefa(i) for i in hoje)


def frase_placar(n, segundos):
    if not n:
        return "hoje ainda não teve tarefa concluída"
    return f"hoje: {n} tarefa{'s' if n > 1 else ''}, {duracao(segundos)} de Claude"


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


def para_telegram(itens, enviados, ocioso, agora, ultimo_envio, ausente_seg, intervalo_seg):
    """O que mandar agora: só com você longe há ausente_seg, uma mensagem a cada intervalo_seg,
    juntando o que surgiu durante a ausência e ainda não foi enviado."""
    if ocioso < ausente_seg or agora - ultimo_envio < intervalo_seg:
        return []
    desde = agora - ocioso
    return [i for i in itens if i.chave not in enviados and i.ts >= desde]


def duracao(segundos):
    segundos = max(0, int(segundos))
    if segundos < 60:
        return f"{segundos} s"
    if segundos < 3600:
        return f"{segundos // 60} min"
    return f"{segundos // 3600} h {segundos % 3600 // 60:02d}"


def cortar(texto, maximo, medir):
    """Encurta até caber em maximo (medido por medir) sem partir palavra: meia palavra vira outra palavra
    ("pausa" cortada dá o que não se quer ler). Só uma palavra maior que o espaço é cortada no meio."""
    if medir(texto) <= maximo:
        return texto
    fim = len(texto)
    while fim > 0 and medir(texto[:fim].rstrip() + "…") > maximo:
        fim -= 1
    pedaco = texto[:fim]
    if not texto[fim:fim + 1].isspace() and " " in pedaco:     # parou no meio de uma palavra: volta uma
        pedaco = pedaco.rsplit(" ", 1)[0]
    return pedaco.rstrip(" .,;:·-") + "…"


def partes_balao(sessao, titulo_conversa="", agora=None, com_tempo=True):
    """Balão em duas partes: (nome, status). O nome pode ser cortado; o status, curto, nunca é."""
    nome = sessao.projeto + (f" · {titulo_conversa}" if titulo_conversa else "")
    if sessao.estado == "trabalhando":
        agora = time.time() if agora is None else agora
        return nome, duracao(agora - sessao.inicio) if com_tempo else "trabalhando"
    if sessao.estado == "pronto":
        gasto = sessao.ts - sessao.inicio if sessao.inicio > 0 else 0
        return nome, f"pronto · {duracao(gasto)}" if com_tempo and gasto >= 1 else "pronto"
    if sessao.estado == "atencao":
        if sessao.ferramenta == "AskUserQuestion":
            return nome, "pergunta"
        return nome, f"permissão: {sessao.ferramenta}" if sessao.ferramenta else "precisa de você"
    return nome, "parado" if sessao.estado == "parado" else "aberta"


def partes_compactas(sessao, titulo_conversa="", agora=None, com_tempo=True, repetido=False):
    """Balão recolhido: ("code", "4 min"). Duas sessões na mesma pasta ganham um pedaço do título."""
    nome = sessao.projeto
    if repetido and titulo_conversa:
        curto = titulo_conversa if len(titulo_conversa) <= 14 else titulo_conversa[:13].rstrip() + "…"
        nome += f" · {curto}"
    if sessao.estado == "pronto":
        return nome, "pronto"
    if sessao.estado == "atencao" and sessao.ferramenta not in ("", "AskUserQuestion"):
        return nome, "permissão"
    return nome, partes_balao(sessao, "", agora, com_tempo)[1]


class Linha(str):
    """Linha do balão aberto; o estilo ("titulo", "corpo" ou "rodape") diz como o app a pinta."""

    def __new__(cls, texto, estilo="corpo"):
        linha = super().__new__(cls, texto)
        linha.estilo = estilo
        return linha


def sem_marcacao(texto):
    """O resumo vem em Markdown e já numa linha só: tira o que no balão é só símbolo."""
    texto = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", texto)           # [texto](endereço) -> texto
    texto = re.sub(r"```\w*|`|\*\*", "", texto)                         # código e negrito
    texto = re.sub(r"(^|[.:;!?])(?:\s*(?:#{1,6}|>|[-*•])(?=\s))+", r"\1", texto)   # título, citação, lista
    return " ".join(texto.split())


def detalhes(sessao, titulo_conversa="", agora=None, uso=None, largura=46):
    """Linhas que aparecem com o mouse em cima do balão: título, corpo e rodapé."""
    def bloco(texto, estilo="corpo", linhas=3):
        return [Linha(t, estilo) for t in textwrap.wrap(texto, largura, max_lines=linhas, placeholder=" …")]

    saida = bloco(titulo_conversa, "titulo", 2)
    rodape = []
    if sessao.estado == "atencao":
        if sessao.ferramenta not in ("", "AskUserQuestion"):
            saida += bloco(f"permissão: {sessao.ferramenta}")
        if sessao.detalhe:
            saida += bloco(f"quer rodar: {sessao.detalhe}")
    elif sessao.estado == "pronto":
        if sessao.inicio > 0 and sessao.ts - sessao.inicio >= 1:
            rodape.append(f"levou {duracao(sessao.ts - sessao.inicio)}")
        saida += bloco(sem_marcacao(sessao.resumo))
    elif sessao.estado == "trabalhando" and sessao.ferramenta:
        saida += bloco(f"última ferramenta: {sessao.ferramenta}")
    if sessao.tarefas and sessao.tarefas[1]:
        rodape.append(f"tarefas: {sessao.tarefas[0]} de {sessao.tarefas[1]}")
    if uso:
        rodape.append(f"contexto: {uso[0] // 1000} mil ({uso[1]:.0%})")
    return saida + bloco(" · ".join(rodape), "rodape", 2)


def frase(sessao, titulo_conversa="", agora=None, com_tempo=True):
    """Frase de uma sessão: "projeto · título: pronto em 12 min ✓"."""
    nome = sessao.projeto + (f" · {titulo_conversa}" if titulo_conversa else "")
    if sessao.estado == "trabalhando":
        if not com_tempo:
            return f"{nome}  ⋯ trabalhando"
        agora = time.time() if agora is None else agora
        return f"{nome}  ⋯ {duracao(agora - sessao.inicio)}"
    if sessao.estado == "pronto":
        gasto = sessao.ts - sessao.inicio if sessao.inicio > 0 else 0      # 0 = início desconhecido
        return f"{nome}: pronto em {duracao(gasto)} ✓" if com_tempo and gasto >= 1 else f"{nome}: pronto ✓"
    if sessao.estado == "atencao":
        if sessao.ferramenta == "AskUserQuestion":
            return f"{nome}: tem uma pergunta"
        if sessao.ferramenta:
            return f"{nome}: pede permissão ({sessao.ferramenta})"
        return f"{nome}: precisa de você"
    return f"{nome}: {'parado há muito tempo' if sessao.estado == 'parado' else 'aberta'}"


RESUMO_NO_TELEGRAM = 150


def mensagem_telegram(itens, titulo_de, com_tempo=True):
    """Mensagem agrupada, um bloco por aviso. Usa **negrito** e "> " (citação), que o script formata."""
    blocos = ["🤖 claudinho"]
    for item in itens:
        if isinstance(item, Recado):
            blocos.append(f"💬 {sem_marcacao(item.texto)}")
            continue
        citacao = ""
        if item.estado == "pronto":
            icone, status = "✅", "pronto"
            gasto = item.ts - item.inicio if item.inicio > 0 else 0
            if com_tempo and gasto >= 1:
                status += f" em {duracao(gasto)}"
            citacao = cortar(sem_marcacao(item.resumo), RESUMO_NO_TELEGRAM, len) if item.resumo else ""
        elif item.ferramenta == "AskUserQuestion":
            icone, status = "🔔", "tem uma pergunta"
        else:
            icone = "🔔"
            status = f"pede permissão ({item.ferramenta})" if item.ferramenta else "precisa de você"
            comando = " ".join(item.detalhe.split()).replace("`", "'")
            if comando:                               # ** num comando viraria negrito: vai como código
                citacao = "quer rodar: " + (f"`{comando}`" if "**" in comando else comando)
        linhas = [f"{icone} **{item.projeto}** · {status}", sem_marcacao(titulo_de(item))]
        if citacao:
            linhas.append(f"> {citacao}")
        blocos.append("\n".join(l for l in linhas if l))
    return "\n\n".join(blocos)
