"""Regras do dia a dia do mascote, sem Qt e sem relógio implícito (o `agora` entra como argumento).

Pausa e volta (pelo tempo sem teclado e mouse), física do arremesso, clima, datas e o olhar que segue
o mouse. Tudo aqui tem teste em tests/test_rotina.py.
"""

from dataclasses import dataclass

# ---------------- pausa e volta ----------------

PAUSA_ZERA = 5 * 60          # 5 min longe do teclado já conta como pausa
VOLTA_DEPOIS = 30 * 60       # 30 min longe (ou PC bloqueado) e voltou: cumprimenta


@dataclass
class Uso:
    """Acompanha o uso contínuo do teclado e mouse. `passo` roda a cada segundo."""
    pausa_a_cada: float = 50 * 60
    inicio: float | None = None          # quando começou o trecho atual de uso contínuo
    maior_ocioso: float = 0.0            # maior ociosidade vista desde o último passo ativo

    def passo(self, agora, ocioso):
        """Devolve "pausa" (hora de sugerir pausa), "voltou" (cumprimentar) ou ""."""
        evento = ""
        if ocioso >= PAUSA_ZERA:
            self.inicio = None
            self.maior_ocioso = max(self.maior_ocioso, ocioso)
            return ""
        if self.maior_ocioso >= VOLTA_DEPOIS:
            evento = "voltou"
        self.maior_ocioso = 0.0
        if self.inicio is None:
            self.inicio = agora - ocioso
        elif agora - self.inicio >= self.pausa_a_cada:
            self.inicio = agora                  # o próximo aviso só depois de mais um ciclo inteiro
            evento = evento or "pausa"
        return evento


def saudacao(hora):
    return "bom dia" if 5 <= hora < 12 else "boa tarde" if 12 <= hora < 18 else "boa noite"


# ---------------- arremesso ----------------

GRAVIDADE = 2600.0           # px/s²
QUIQUE_CHAO = 0.45           # quanto da velocidade sobra ao quicar no chão
QUIQUE_PAREDE = 0.6
ATRITO_CHAO = 0.75
PARA_ABAIXO_DE = 260.0       # px/s: abaixo disso, encosta no chão e para
ARREMESSO_MINIMO = 700.0     # px/s ao soltar: abaixo disso, só solta onde está
VELOCIDADE_MAXIMA = 4000.0


@dataclass
class Voo:
    x: float
    y: float
    vx: float
    vy: float


def velocidade_ao_soltar(amostras):
    """Velocidade (vx, vy) em px/s pelas últimas posições do arrasto [(t, x, y)]; None se lento."""
    if len(amostras) < 2:
        return None
    (t0, x0, y0), (t1, x1, y1) = amostras[0], amostras[-1]
    if t1 - t0 <= 0.005:
        return None
    vx, vy = (x1 - x0) / (t1 - t0), (y1 - y0) / (t1 - t0)
    rapidez = (vx * vx + vy * vy) ** 0.5
    if rapidez < ARREMESSO_MINIMO:
        return None
    escala = min(1.0, VELOCIDADE_MAXIMA / rapidez)
    return vx * escala, vy * escala


def passo_voo(voo, dt, esquerda, direita, teto, chao):
    """Avança o voo dt segundos dentro dos limites (posição da janela). Devolve "quicou", "pousou" ou ""."""
    voo.vy += GRAVIDADE * dt
    voo.x += voo.vx * dt
    voo.y += voo.vy * dt
    evento = ""
    if voo.x < esquerda or voo.x > direita:
        voo.x = max(esquerda, min(direita, voo.x))
        voo.vx = -voo.vx * QUIQUE_PAREDE
    if voo.y < teto:
        voo.y, voo.vy = teto, abs(voo.vy) * QUIQUE_PAREDE
    if voo.y >= chao:
        voo.y = chao
        if abs(voo.vy) < PARA_ABAIXO_DE:
            voo.vx = voo.vy = 0.0
            return "pousou"
        voo.vy = -abs(voo.vy) * QUIQUE_CHAO
        voo.vx *= ATRITO_CHAO
        evento = "quicou"
    return evento


# ---------------- onde ficar ----------------

ONDE = {"vazio": "Procurar espaço vazio", "rodape": "Em cima do rodapé do programa", "dentro": "Dentro da barra de tarefas",
        "topo": "Em cima da janela ativa", "livre": "Onde eu soltar"}
# Altura (px lógicos) da barra de baixo de cada programa; "padrao" vale para os outros.
RODAPES = {"code.exe": 22, "cursor.exe": 22, "excel.exe": 24, "winword.exe": 24, "powerpnt.exe": 24, "spotify.exe": 81, "padrao": 24}
SOBRA_DO_RODAPE = 16         # a janela pode passar um pouco da área útil; mais que isso, o rodapé sumiu
ESPACO_NO_TOPO = 150         # acima da janela precisa caber o mascote e uns balões
BARRA_MINIMA = 24            # barra de tarefas escondida ou na lateral: não dá para morar nela


def altura_rodape(exe, base_da_janela, base_util, ajustes=None):
    """Quanto subir para não cobrir o rodapé da janela. exe vazio (área de trabalho) = 0."""
    if not exe or base_da_janela > base_util + SOBRA_DO_RODAPE:
        return 0
    tabela = {**RODAPES, **{str(k).lower(): v for k, v in (ajustes or {}).items()
                            if isinstance(v, (int, float)) and not isinstance(v, bool)}}
    return max(0, min(200, int(tabela.get(exe.lower(), tabela["padrao"]))))


def chao(onde, base_tela, topo_util, base_util, rodape, topo_janela=None):
    """(modo que vale agora, y dos pés). Sem condição para "dentro" ou "topo", cai para o rodapé."""
    if onde == "dentro" and base_tela - base_util >= BARRA_MINIMA:
        return "dentro", base_tela
    if onde == "topo" and topo_janela is not None and topo_util + ESPACO_NO_TOPO <= topo_janela < base_util:
        return "topo", topo_janela
    return "rodape", base_util - rodape


PASSO_A_PE, PASSO_CORRENDO = 5, 9     # px por quadro (80 ms)
CORRE_ACIMA_DE = 220                  # longe assim, ele aperta o passo
SALTO_DURA = 0.45                     # segundos para pular de uma altura para outra
PULA_ACIMA_DE = 6                     # diferença de altura menor que isso ele só ajeita


def passo_andando(atual, alvo):
    """Próximo x andando em velocidade constante (correndo se estiver longe), sem passar do alvo."""
    falta = alvo - atual
    passo = PASSO_CORRENDO if abs(falta) > CORRE_ACIMA_DE else PASSO_A_PE
    if abs(falta) <= passo:
        return alvo
    return atual + (passo if falta > 0 else -passo)


FREIA_EM = 30                         # px que faltam quando, correndo, ele começa a derrapar


def passo_corrida(atual, alvo, embalo, a_pe=PASSO_A_PE, correndo=PASSO_CORRENDO, pressa=False):
    """(próximo x, embalo): quem começa a correr vai correndo até o fim e derrapa.

    embalo: "" (parado), "anda", "corre" ou "freia"; ao chegar volta a "".
    """
    falta = alvo - atual
    d = abs(falta)
    if not d:
        return alvo, ""
    if embalo in ("corre", "freia") and d <= FREIA_EM:
        passo, embalo = max(1, -(-d // 4)), "freia"         # divide por 4 arredondando para cima
    elif pressa or d > CORRE_ACIMA_DE or embalo == "corre":
        passo, embalo = correndo, "corre"
    else:
        passo, embalo = a_pe, "anda"
    if d <= passo:
        return alvo, ""
    return atual + (passo if falta > 0 else -passo), embalo


QUEDA_CONFIRMA = 2                    # leituras seguidas sem janela embaixo antes de perder o chão
QUEDA_SUSTO = 0.3                     # parado no ar, assustado, antes de cair


def perdeu_o_chao(modo_antes, modo_agora, chao_antes, chao_agora):
    """Estava em cima de uma janela, ela sumiu e o chão novo ficou bem mais embaixo."""
    return modo_antes == "topo" and modo_agora != "topo" and chao_agora - chao_antes > PULA_ACIMA_DE


PARAQUEDAS_ACIMA_DE = 120            # descida maior que isso (px) é de paraquedas
PARAQUEDAS_ABRE = 0.3                 # parado na beirada abrindo o guarda-chuva
PARAQUEDAS_ACELERA = 0.2              # fração do tempo ganhando velocidade; depois desce constante


def duracao_paraquedas(distancia):
    return min(3.0, max(1.0, distancia / 250))


def descida_paraquedas(y0, y1, fracao):
    """y descendo de y0 até y1: acelera no começo e segue em velocidade constante (fracao de 0 a 1)."""
    f, a = max(0.0, min(1.0, fracao)), PARAQUEDAS_ACELERA
    k = 1 / (a * (2 - a))
    e = k * f * f if f < a else k * a * a + 2 * k * a * (f - a)
    return y0 + (y1 - y0) * e


def salto(y0, y1, fracao):
    """y num pulo em arco de y0 até y1 (fracao de 0 a 1; na tela, menor é mais alto)."""
    f = max(0.0, min(1.0, fracao))
    altura = 18 + min(30, abs(y1 - y0) * 0.3)
    return y0 + (y1 - y0) * f - 4 * altura * f * (1 - f)


# ---------------- espaço vazio ----------------
# Trabalha numa foto em tons de cinza, a meia resolução. "Detalhe" é um pixel diferente do vizinho
# (texto, ícone, borda); área lisa não tem. Os pixels do próprio mascote não contam.

LIMIAR_DETALHE = 14          # diferença de cinza que conta como detalhe
LIVRE_ATE = 0.004            # fração máxima de detalhe para o lugar valer como vazio
SAIR_ACIMA_DE = 2 * LIVRE_ATE  # só sai de onde está com o dobro disso (não fica indo e voltando)
VISTO_MINIMO = 0.95          # lugar novo precisa estar à vista: atrás do próprio mascote não vale
LEITURAS = 2                 # quantas leituras seguidas antes de se mudar


def tabela_de_detalhe(cinza, largura, altura, passo, ignorar=()):
    """Somas acumuladas (detalhes, pixels vistos). ignorar: [(x, y, w, h)] que são o próprio mascote."""
    detalhes = [[0] * (largura + 1) for _ in range(altura + 1)]
    vistos = [[0] * (largura + 1) for _ in range(altura + 1)]
    def mascara(y):
        meu = bytearray(largura)
        for ix, iy, iw, ih in ignorar:
            if iy <= y < iy + ih:
                a, b = max(0, ix), min(largura, ix + iw)
                if b > a:
                    meu[a:b] = b"\x01" * (b - a)
        return meu

    meu_abaixo = mascara(0)
    for y in range(altura):
        linha, abaixo = y * passo, min(y + 1, altura - 1) * passo
        meu, meu_abaixo = meu_abaixo, mascara(min(y + 1, altura - 1))
        d_antes, v_antes, d_agora, v_agora = detalhes[y], vistos[y], detalhes[y + 1], vistos[y + 1]
        soma_d = soma_v = 0
        for x in range(largura):
            if not meu[x]:
                soma_v += 1
                v = cinza[linha + x]
                direita = x + 1 if x + 1 < largura and not meu[x + 1] else x
                baixo = linha + x if meu_abaixo[x] else abaixo + x      # borda nossa não conta
                if (abs(v - cinza[linha + direita]) > LIMIAR_DETALHE
                        or abs(v - cinza[baixo]) > LIMIAR_DETALHE):
                    soma_d += 1
            d_agora[x + 1] = d_antes[x + 1] + soma_d
            v_agora[x + 1] = v_antes[x + 1] + soma_v
    return detalhes, vistos


def avaliar(tabela, x, y, w, h):
    """(fração de detalhe no que dá para ver, fração visível) do retângulo, cortado na foto."""
    detalhes, vistos = tabela
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(len(detalhes[0]) - 1, x + w), min(len(detalhes) - 1, y + h)
    if x1 <= x0 or y1 <= y0:
        return 1.0, 0.0
    soma = lambda t: t[y1][x1] - t[y0][x1] - t[y1][x0] + t[y0][x0]
    n = soma(vistos)
    return (soma(detalhes) / n if n else 0.0), n / ((x1 - x0) * (y1 - y0))


def procurar_vazio(tabela, w, h, subidas, casa_x, passo_x=5):
    """(x, subida) do retângulo vazio mais perto de casa; a base da foto é a subida 0. None se não há."""
    largura, altura = len(tabela[0][0]) - 1, len(tabela[0]) - 1
    melhor = None
    for subida in subidas:
        y = altura - subida - h
        if y < 0:
            continue
        for x in range(0, largura - w + 1, passo_x):
            custo = abs(x - casa_x) + 3 * subida
            if melhor and custo >= melhor[0]:
                continue
            detalhe, visto = avaliar(tabela, x, y, w, h)
            if detalhe <= LIVRE_ATE and visto >= VISTO_MINIMO:
                melhor = (custo, x, subida)
    return (melhor[1], melhor[2]) if melhor else None


def ainda_livre(tabela, x, y, w, h):
    """O lugar onde ele está continua valendo?

    Mede o detalhe sobre a área inteira, não só sobre o pouco que sobra à vista em volta dele: assim um
    lugar aceito de longe não é recusado na chegada (o que fazia ele ir e voltar sem parar). A folga de
    SAIR_ACIMA_DE absorve um pixel de desalinhamento entre uma foto e outra.
    """
    detalhe, visto = avaliar(tabela, x, y, w, h)
    return detalhe * visto <= SAIR_ACIMA_DE


@dataclass
class Vigia:
    """Decide quando se mudar, sem ficar pulando: só depois de LEITURAS seguidas iguais."""
    na_barra: bool = False
    seguidas: int = 0

    def passo(self, atual_livre, achado):
        """"ir" (para o achado), "barra" (descer para a barra de tarefas) ou "" (ficar)."""
        quer_mudar = achado is not None if self.na_barra else not atual_livre
        self.seguidas = self.seguidas + 1 if quer_mudar else 0
        if self.seguidas < LEITURAS:
            return ""
        self.seguidas = 0
        self.na_barra = achado is None
        return "barra" if self.na_barra else "ir"


# ---------------- clima ----------------

CODIGOS_CHUVA = set(range(51, 68)) | set(range(80, 83)) | set(range(95, 100))   # WMO
CALOR_A_PARTIR = 33.0        # sensação térmica em °C


def clima_de(dados):
    """"chuva", "calor" ou None a partir da resposta do Open-Meteo (campo current)."""
    atual = dados.get("current") if isinstance(dados, dict) else None
    if not isinstance(atual, dict):
        return None
    codigo, chuva, sensacao = atual.get("weather_code"), atual.get("precipitation"), atual.get("apparent_temperature")
    if codigo in CODIGOS_CHUVA or (isinstance(chuva, (int, float)) and chuva >= 0.2):
        return "chuva"
    if isinstance(sensacao, (int, float)) and sensacao >= CALOR_A_PARTIR:
        return "calor"
    return None


# ---------------- datas ----------------

def eh_aniversario(texto, dia, mes):
    """texto no formato dd/mm (config "aniversario"); vazio ou inválido nunca é."""
    try:
        d, m = (int(p) for p in str(texto).strip().split("/")[:2])
    except ValueError:
        return False
    return (d, m) == (dia, mes)


# ---------------- olhar ----------------

OLHA_O_MOUSE_ATE = 300       # px do centro do mascote


def olhar_para(dx, dy):
    """Direção dos olhos (-1, 0 ou 1 em cada eixo) para um ponto a (dx, dy) px; None se longe."""
    if dx * dx + dy * dy > OLHA_O_MOUSE_ATE ** 2:
        return None
    sinal = lambda v, zona: 0 if abs(v) < zona else (1 if v > 0 else -1)
    return sinal(dx, 30), sinal(dy, 40)
