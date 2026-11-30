"""Como o mascote se mexe: ir até o chão de agora, passear, ser arremessado.

Mixin do `app.Mascote`: usa os atributos criados no `__init__` de lá (não tem `__init__` próprio).
"""

import random

import cenas
import desenho
import efeitos
import rotina
from mundo import Mundo

ANDAR_DEPOIS, ANDAR_A_CADA, PASSO = 60, 40, 4
POEIRA_CORRIDA_A_CADA = 0.2
POEIRA_FREADA_A_CADA = 0.15
PE_ESQUERDO, PE_DIREITO = 3, 10                  # colunas das pernas das pontas


class Movimento:
    mundo = Mundo()        # o app troca no __init__; este serve aos falsos dos testes

    def _acompanhar_chao(self):
        """Vai até o lugar de agora como um bicho: anda até lá e, se mudar de altura, pula."""
        if self.modo == "livre" or self.voo is not None or self._arrasto is not None:
            self.pulo = None
            if self.modo != "livre":
                self.embalo = ""
            return
        if self.pulo:
            inicio, partida, chegada, tipo = self.pulo
            if tipo == "paraquedas":                      # antes do início, fração negativa: parado abrindo
                fracao = (self.mundo.agora() - inicio) / rotina.duracao_paraquedas(chegada - partida)
                trajeto = rotina.descida_paraquedas
            else:
                fracao = (self.mundo.agora() - inicio) / rotina.SALTO_DURA
                trajeto = rotina.salto
            self.move(self.x(), round(trajeto(partida, chegada, fracao)))
            if fracao >= 1:
                self.pulo = None
                self._pousar("pouso")                     # amassa e quica ao cair
            return
        x, y = self.x(), self.chao_y - self.height()
        alvo = x
        if self.modo == "topo" and self.janela_topo:
            esq, _, direita = self.janela_topo
            corpo = self.base_mascote
            alvo = int(max(esq, min(self.casa.x() + corpo.x(), direita - corpo.width())) - corpo.x())
        elif self.config["onde"] == "vazio":
            destino = self.x_barra if self.modo == "dentro" else self.x_vazio
            alvo = self.casa.x() if destino is None else destino
        if alvo != x:                                     # primeiro anda, depois pula
            self.andando = True
            self._correr(alvo)
            return
        if self.modo == "topo" or self.config["onde"] == "vazio":   # fora daqui o embalo é do passeio
            self.embalo = ""
        if abs(y - self.y()) > rotina.PULA_ACIMA_DE:
            tipo, espera = "salto", 0.0
            if self.recurso("movimento"):
                if y - self.y() > rotina.PARAQUEDAS_ACIMA_DE:
                    tipo, espera = "paraquedas", rotina.PARAQUEDAS_ABRE
                else:
                    espera = cenas.IMPULSO_DURA           # agacha antes de pular
            self.andando, self.embalo = False, ""
            self.pulo = (self.mundo.agora() + espera, self.y(), y, tipo)
        elif y != self.y():
            self.move(x, y)

    def _correr(self, alvo, a_pe=rotina.PASSO_A_PE, correndo=rotina.PASSO_CORRENDO, pressa=False):
        """Um quadro a caminho de `alvo` (x da janela): anda, corre ou derrapa, levantando poeira."""
        x = self.x()
        self.direcao = 1 if alvo > x else -1
        if not self.recurso("movimento"):                 # como antes: corre só enquanto está longe
            self.embalo = ""
            self.move(rotina.passo_andando(x, alvo), self.y())
            return
        antes = self.embalo
        novo, self.embalo = rotina.passo_corrida(x, alvo, antes, a_pe, correndo, pressa)
        self.move(novo, self.y())
        agora = self.mundo.agora()
        atras, frente = (PE_ESQUERDO, PE_DIREITO) if self.direcao > 0 else (PE_DIREITO, PE_ESQUERDO)
        if self.embalo == "freia":
            if antes != "freia":
                self.freada_ts, self.poeira_ts = agora, 0.0
            if agora - self.poeira_ts >= POEIRA_FREADA_A_CADA:
                self.poeira_ts = agora
                self._soltar_poeira("freada", frente, self.direcao)
        elif self.embalo == "corre" and agora - self.poeira_ts >= POEIRA_CORRIDA_A_CADA:
            self.poeira_ts = agora
            self._soltar_poeira("corrida", atras, self.direcao)

    # ---------------- arremesso ----------------

    def _limites_voo(self):
        """(esquerda, direita, teto, chão) da posição da janela para o mascote não sair da tela."""
        tela = self.mundo.tela_em(self.geometry().center())
        g = tela.availableGeometry()
        corpo_topo = self.base_mascote.y() + desenho.FOLGA * self.px
        piso = g.bottom() - self.height() + 1 if self.modo == "livre" else self.chao_y - self.height()
        return (g.left() - self.base_mascote.x(), g.right() - self.base_mascote.right(),
                g.top() - corpo_topo, piso)

    def _arremessar(self, vx, vy):
        self.voo = rotina.Voo(float(self.x()), float(self.y()), vx, vy)
        self.voo_ultimo, self.andando, self.embalo, self.queda = self.mundo.agora(), False, "", False
        self._interagir("voando")
        self.timer_voo.start(16)

    def _cair(self, agora):
        """A janela de baixo sumiu: um susto no ar e um tombo até o chão novo (sem mexer na casa)."""
        self.voo = rotina.Voo(float(self.x()), float(self.y()), 0.0, 0.0)
        self.queda, self.queda_desde, self.voo_ultimo = True, agora, agora
        self.andando, self.embalo, self.pulo = False, "", None
        self.timer_voo.start(16)

    def _passo_voo(self):
        if self.voo is None:
            self.timer_voo.stop()
            return
        agora = self.mundo.agora()
        if self.queda and agora - self.queda_desde < rotina.QUEDA_SUSTO:
            self.voo_ultimo = agora
            return
        dt, self.voo_ultimo = min(0.05, agora - self.voo_ultimo), agora
        evento = rotina.passo_voo(self.voo, dt, *self._limites_voo())
        self.move(int(self.voo.x), int(self.voo.y))
        if evento == "pousou":
            self.voo = None
            self.timer_voo.stop()
            if self.queda:                                # tombo não é você mudando ele de lugar
                self.queda = False
                self._pousar("pouso_forte")
                return
            self.settings.setValue("pos", self.pos())
            self.casa = self.pos()
            self._reiniciar_vazio()
            self.interacao = ""                           # "voando" não tem duração: sai aqui
            self._pousar("pouso_forte")

    def _pousar(self, tipo):
        """Fim de pulo ou voo: pouso próprio com poeira, ou o quique antigo com a chave desligada."""
        if not self.recurso("movimento"):
            self._interagir("soltou")
            return
        self.pouso_ts = self.mundo.agora()
        self._soltar_poeira(tipo, 6.5)

    def _soltar_poeira(self, tipo, coluna, direcao=0):
        """Nuvem no chão, embaixo da coluna dada do mascote, guardada em coordenadas de tela."""
        x = self.x() + self.area().x() + coluna * self.px
        self.poeiras.append((self.mundo.agora(), x, self.y() + self.height(), tipo, direcao))

    def _efeito_vivo(self, agora):
        """Algo nosso se mexendo fora do corpo: a análise de espaço vazio espera."""
        return (self.voo is not None or efeitos.poeira_viva(self.poeiras, agora)
                or bool(self.pulo) and self.pulo[3] == "paraquedas")

    # ---------------- passeio ----------------

    def _andar(self, agora):
        if self.voo is not None or self.pulo:             # no ar ele não passeia
            return
        if self.modo == "topo" or self.config["onde"] == "vazio":    # aqui o x vem da janela ou da foto
            self.andando = False
            return
        ocupado = self.estado != "ocioso" or bool(self.recados)
        if self.andando:
            self.direcao = 1 if self.alvo_x > self.x() else -1
            x = self.x()
            if self.recurso("movimento"):
                self._correr(self.alvo_x, a_pe=PASSO, correndo=3 * PASSO, pressa=ocupado)
            else:
                passo = PASSO * (3 if ocupado else 1)
                chegou = abs(self.alvo_x - x) <= passo
                self.embalo = ""
                self.move(self.alvo_x if chegou else x + (passo if self.alvo_x > x else -passo), self.y())
            if self.x() == self.alvo_x:
                self.andando = False
                self.proximo_passeio = agora + ANDAR_A_CADA * random.uniform(0.7, 1.3)
            return
        if self._arrasto is not None:
            return
        if ocupado and self.x() != self.casa.x():         # algo aconteceu: volta para casa
            self.alvo_x, self.andando = self.casa.x(), True
            return
        if (not self.recurso("andar") or self.modo == "dentro" or ocupado or self.hover_desde or self.espiar > 0
                or agora - self.desde < ANDAR_DEPOIS or agora < self.proximo_passeio):
            return
        tela = self.mundo.tela_em(self.geometry().center())
        g = tela.availableGeometry()
        minimo = max(g.left() - int(self.base_mascote.x()), self.casa.x() - 200)
        maximo = min(g.right() - int(self.base_mascote.right()), self.casa.x() + 200)
        alvo = self.x() + random.choice((-1, 1)) * random.randint(30, 120)
        self.alvo_x, self.andando = max(minimo, min(maximo, alvo)), True
