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
