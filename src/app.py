"""claudinho: mascote na área de trabalho que mostra o que cada sessão do Claude Code está fazendo.

Lê os arquivos que o hook.py grava (e os recados do falar.py), anima o mascote conforme o estado e
empilha um balão por sessão. Clique no balão traz o VS Code daquele projeto para a frente.
Cada pacote de animação ou recurso pode ser desligado em Recursos (bandeja ou botão direito).
"""

import json
import random
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QEvent, QFileSystemWatcher, QLockFile, QPoint, QRectF, QSettings, Qt, QTimer
from PySide6.QtGui import QAction, QColor, QCursor, QFont, QFontMetrics, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QToolTip, QWidget

import avisos
import cenas
import desenho
import efeitos
import rotina
import sessoes
from hook import pasta_dados

PASTA = Path(__file__).resolve().parent     # src/
RAIZ = PASTA.parent
APP_PY = PASTA / "app.py"
ARQUIVO_CONFIG = RAIZ / "config.json"
LARGURA, ALTURA = 420, 440                 # espaço para balões e mini claudinhos; o vazio é transparente
MAX_BALOES = 4
# Balão pintado por inteiro na cor do estado, para bater o olho e saber: trabalhando (grafite com
# pontinhos andando), pronto (verde ✓), precisa de você (vermelho !).
FUNDO_ESTADO = {"pronto": QColor("#2E8B4F"), "atencao": QColor("#D2442E"), "info": QColor("#3A72B0"),
                "trabalhando": QColor(52, 51, 48, 225), "oi": QColor("#C8663F")}
ICONE_ESTADO = {"pronto": "✓", "atencao": "!"}
COR_TEXTO_BALAO = QColor("#FFFFFF")
COR_TEXTO_APAGADO = QColor(255, 255, 255, 200)
COR_PONTINHOS = QColor("#E8B86D")
LARGURA_BALAO = 300                        # máximo; o título corta no fim e o status fica sempre inteiro
RECURSOS = {
    "ferramentas": "Animação por ferramenta",
    "interacao": "Interação com o mouse",
    "comemoracao": "Comemoração (confete e fogos)",
    "mini": "Mini claudinhos (outras sessões)",
    "ambiente": "Ambiente (café, noite, gestos)",
    "extras": "Extras (oi, vassoura, suor, malabares, Natal)",
    "titulo_tempo": "Título e tempo nos balões",
    "tela_cheia": "Sumir em tela cheia",
    "discreto": "Modo discreto",
    "andar": "Andar pela barra",
    "falar": "Recados do falar.py",
    "reacoes": "Reações (teste, commit, push, erro)",
    "contexto": "Medidor de contexto nos balões",
    "produtividade": "Placar do dia e lembrete de pausa",
    "clima": "Clima (chuva e calor)",
    "datas": "Datas especiais",
}
PADRAO = {"som": True, "som_pronto": "", "som_atencao": "", "som_info": "", "telegram": False,
          "telegram_script": "", "ausente_minutos": 15, "telegram_intervalo_minutos": 10, "tamanho_pixel": 6,
          "atalho": "ctrl+alt+c", "fim_expediente": 18, "pausa_minutos": 50, "aniversario": "",
          "latitude": -9.97, "longitude": -67.81, "contexto_limite": 0}
PASTA_SONS = RAIZ / "assets" / "sons"      # som_* vazio no config usa o 8-bit daqui
ARQUIVO_HISTORICO = "historico.jsonl"
CLIMA_A_CADA = 30 * 60 * 1000
CONTEXTO_RELER = 20                        # segundos entre leituras do fim do transcript
NAO_PERTURBE_SEMPRE = float("inf")
COR_CONTEXTO = ((0.85, QColor("#E8553D")), (0.7, QColor("#E8B86D")), (0.0, QColor("#7FD18B")))
DISCRETO_DEPOIS = 600                      # segundos sem nada acontecendo até espiar da borda
ESPIAR_LINHAS = 5
ANDAR_DEPOIS, ANDAR_A_CADA, PASSO = 60, 40, 4
SOM_DO_HUMOR = {"info": "som_info", "pronto": "som_pronto", "atencao": "som_atencao"}


def carregar_config():
    """config.json na raiz do projeto; valor faltando ou de tipo errado fica com o padrão."""
    try:
        dados = json.loads(ARQUIVO_CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        dados = {}
    if not isinstance(dados, dict):
        dados = {}

    def aceita(valor, padrao):
        if isinstance(padrao, bool) or not isinstance(padrao, (int, float)):
            return isinstance(valor, type(padrao))
        return isinstance(valor, (int, float)) and not isinstance(valor, bool)    # número: 0.5 min vale
    config = {k: dados[k] if aceita(dados.get(k), v) else v for k, v in PADRAO.items()}
    pedidos = dados.get("recursos") if isinstance(dados.get("recursos"), dict) else {}
    config["recursos"] = {k: pedidos[k] if isinstance(pedidos.get(k), bool) else True for k in RECURSOS}
    return config


def salvar_recursos(recursos):
    """Grava só a chave "recursos" no config.json, preservando o resto do arquivo."""
    try:
        dados = json.loads(ARQUIVO_CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        dados = {}
    dados["recursos"] = dict(recursos)
    ARQUIVO_CONFIG.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class Mascote(QWidget):
    """A janela transparente com o mascote e os balões. Nunca rouba o foco."""

    def __init__(self, config):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setMouseTracking(True)
        self.setFixedSize(LARGURA, ALTURA)
        self.config = config
        self.px = int(max(3, min(12, config["tamanho_pixel"])))
        mw, mh = desenho.tamanho(self.px)
        self.base_mascote = QRectF(LARGURA - mw - 8, ALTURA - mh, mw, mh)
        self.fonte = QFont("Segoe UI", 9)
        self.fonte_negrito = QFont("Segoe UI", 9, QFont.Bold)

        dados = pasta_dados()
        self.pasta, self.pasta_recados = dados / "sessoes", dados / "recados"
        for pasta in (self.pasta, self.pasta_recados):
            pasta.mkdir(parents=True, exist_ok=True)
        self.sessoes, self.vistos, self.conhecidos, self.saudados = [], set(), None, set()
        self.recados, self.recados_conhecidos = [], None
        self.telegrafados, self.ultimo_telegram = set(), 0.0
        self.titulos = {}                                 # id -> (título, quando foi lido)
        self.estado, self.desde = "ocioso", time.time()
        self.silencio = False
        self.proxima_piscada, self.piscando_ate = time.time() + random.uniform(3, 6), 0.0
        self.baloes, self.minis = [], []                  # áreas clicáveis do último desenho
        self._arrasto, self._moveu, self._inicio = None, False, QPoint()
        self.interacao, self.interacao_desde, self.hover_desde = "", 0.0, None
        self.festa, self.oi = (0.0, False), (0.0, "")
        self.espiar, self.ultimo_movimento = 0.0, time.time()
        self.andando, self.alvo_x, self.proximo_passeio = False, 0, time.time() + ANDAR_A_CADA
        self.escondido_tela_cheia = False
        self.arquivo_historico = dados / ARQUIVO_HISTORICO
        self.avisos_app = []                              # balões do próprio app: [(texto, humor, até)]
        self.nao_perturbe_ate = 0.0
        self.uso = rotina.Uso(pausa_a_cada=max(5, config["pausa_minutos"]) * 60)
        self.pausa_ts = self.voltou_ts = 0.0
        self.clima = ""
        self.contextos = {}                               # id -> (lido em, (tokens, fração) ou None)
        self.placar_do_dia = self.aniversario_do_dia = ""  # dia (dd/mm/aaaa) em que já mostrou
        self.amostras, self.voo, self.voo_ultimo = [], None, 0.0
        self.olhar_mouse = None
        self.atalho_ok = False
        self._aparar_historico()

        self.settings = QSettings("claudinho", "claudinho")
        self._posicionar()
        self.casa = self.pos()
        self.vigia = QFileSystemWatcher([str(self.pasta), str(self.pasta_recados)], self)
        self.vigia.directoryChanged.connect(self.atualizar)
        self._timer(1000, self.atualizar)                 # reserva, caso o vigia perca algum evento
        self._timer(80, self.tick)                        # animação (~12 quadros/s, é pixel art)
        self.timer_voo = QTimer(self)                     # arremesso: só roda enquanto voa
        self.timer_voo.timeout.connect(self._passo_voo)
        self._timer(CLIMA_A_CADA, self._buscar_clima)
        self._buscar_clima()
        self.bandeja = self._criar_bandeja()
        self.atualizar()

    def showEvent(self, evento):
        super().showEvent(evento)
        if not self.atalho_ok:                            # o atalho precisa da janela nativa já criada
            self.atalho_ok = avisos.registrar_atalho(int(self.winId()), self.config["atalho"])

    def nativeEvent(self, tipo, mensagem):
        if tipo == b"windows_generic_MSG" and avisos.eh_atalho(mensagem):
            self.ir_para_sessao()
            return True, 0
        return super().nativeEvent(tipo, mensagem)

    # ---------------- estado ----------------

    def _timer(self, ms, slot):
        timer = QTimer(self)
        timer.timeout.connect(slot)
        timer.start(ms)

    def recurso(self, chave):
        return self.config["recursos"].get(chave, True)

    def area(self):
        """Onde o mascote está agora (desce quando está espiando)."""
        return self.base_mascote.translated(0, self.espiar)

    def trabalhando(self):
        return [s for s in self.sessoes if s.estado == "trabalhando"]

    def atualizar(self):
        """Relê sessões e recados, toca som para o que é novo, ajusta o humor, Telegram e tela cheia."""
        agora = time.time()
        lista = sessoes.ler_sessoes(self.pasta, agora)
        if self.conhecidos is None:                       # ao abrir: o que já estava lá conta como visto
            self.conhecidos = {s.chave for s in lista if s.estado in sessoes.ALERTAS}
            self.vistos |= self.conhecidos
            self.saudados = {s.chave for s in lista if s.evento == "SessionStart"}
        else:
            novos = sessoes.novos_alertas(lista, self.conhecidos)
            if novos:
                if any(s.estado == "atencao" for s in novos):
                    self._som("som_atencao")
                elif not self.nao_perturbe():
                    self._som("som_pronto")
                prontos = [s for s in novos if s.estado == "pronto"]
                if prontos and self.recurso("comemoracao") and not self.nao_perturbe():
                    self.festa = (agora, any(s.ts - s.inicio > 600 for s in prontos))
            self.conhecidos |= {s.chave for s in novos}
            for s in lista:
                if s.evento == "SessionStart" and s.chave not in self.saudados:
                    self.saudados.add(s.chave)
                    self.oi = (agora, s.projeto)
        self.sessoes = lista
        self._ler_recados(agora)
        self._mudar_estado(sessoes.estado_geral(lista, self.vistos))
        if self.estado != "ocioso" or self.recados:
            self.ultimo_movimento = agora
        ocioso = avisos.ocioso_segundos()
        self._rotina(agora, ocioso)
        self._telegram(agora, ocioso)
        self._tela_cheia()
        if self.bandeja:
            self.bandeja.setToolTip(self._resumo()[:120])

    # ---------------- rotina: pausa, bom dia, placar, aniversário, clima ----------------

    def _rotina(self, agora, ocioso):
        self.avisos_app = [a for a in self.avisos_app if a[2] > agora]
        if self.nao_perturbe_ate and agora >= self.nao_perturbe_ate:
            self.nao_perturbe_ate = 0.0
        evento = self.uso.passo(agora, ocioso)
        hoje = datetime.now()
        if evento == "voltou" and self.recurso("ambiente"):
            self.voltou_ts = agora
            self._avisar(f"{rotina.saudacao(hoje.hour)}!", "oi", 8)
        elif evento == "pausa" and self.recurso("produtividade"):
            self.pausa_ts = agora
            minutos = int(self.uso.pausa_a_cada // 60)
            self._avisar(f"{minutos} min direto: que tal uma pausa e um copo d'água? 💧", "info", 40, som=True)
        dia = hoje.strftime("%d/%m/%Y")
        if (self.recurso("produtividade") and self.placar_do_dia != dia and ocioso < 60
                and hoje.hour >= self.config["fim_expediente"]):
            self.placar_do_dia = dia
            n, segundos = self._placar()
            if n:
                self._avisar(sessoes.frase_placar(n, segundos), "info", 120, som=True)
        if self.recurso("datas") and self.aniversario_do_dia != dia and self._aniversario(hoje):
            self.aniversario_do_dia = dia
            self._avisar("feliz aniversário! 🎂", "oi", 30)
            if self.recurso("comemoracao"):
                self.festa = (agora, True)

    def _avisar(self, texto, humor, segundos, som=False):
        """Balão do próprio app (bom dia, pausa, placar). Não perturbe esconde, só atenção passa."""
        self.avisos_app.append((texto, humor, time.time() + segundos))
        if som and not self.nao_perturbe():
            self._som(SOM_DO_HUMOR.get(humor, "som_info"))

    def _aniversario(self, hoje):
        return rotina.eh_aniversario(self.config["aniversario"], hoje.day, hoje.month)

    def _placar(self):
        inicio = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
        return sessoes.placar(sessoes.ler_historico(self.arquivo_historico), inicio)

    def _aparar_historico(self):
        """O histórico só cresce (uma linha por tarefa): guarda as 1000 mais recentes."""
        try:
            linhas = self.arquivo_historico.read_text(encoding="utf-8").splitlines()
            if len(linhas) > 2000:
                self.arquivo_historico.write_text("\n".join(linhas[-1000:]) + "\n", encoding="utf-8")
        except OSError:
            pass

    def _buscar_clima(self):
        """Numa thread, para nunca travar a animação; o resultado só troca um texto."""
        if not self.recurso("clima"):
            self.clima = ""
            return
        lat, lon = self.config["latitude"], self.config["longitude"]
        threading.Thread(target=lambda: setattr(self, "clima", rotina.clima_de(avisos.buscar_clima(lat, lon)) or ""),
                         daemon=True).start()

    def nao_perturbe(self):
        return time.time() < self.nao_perturbe_ate

    def _ligar_nao_perturbe(self, minutos):
        self.nao_perturbe_ate = 0.0 if minutos == 0 else (
            NAO_PERTURBE_SEMPRE if minutos is None else time.time() + minutos * 60)
        self.update()

    def _uso_contexto(self, sessao):
        """(tokens, fração) da sessão, relido do transcript a cada CONTEXTO_RELER segundos."""
        if not self.recurso("contexto") or not sessao.transcript:
            return None
        agora = time.time()
        guardado = self.contextos.get(sessao.id)
        if guardado and agora - guardado[0] < CONTEXTO_RELER:
            return guardado[1]
        uso = sessoes.uso_contexto(sessao.transcript, self.config["contexto_limite"])
        self.contextos[sessao.id] = (agora, uso)
        return uso

    def ir_para_sessao(self):
        """Atalho global: a sessão que precisa de você; senão a mais recente."""
        pend = sessoes.pendentes(self.sessoes, self.vistos)
        alvo = pend[0] if pend else (self.sessoes[0] if self.sessoes else None)
        if alvo:
            self.abrir(alvo)
        else:
            self._interagir("cutucou")

    def _ler_recados(self, agora):
        if not self.recurso("falar"):
            self.recados = []
            return
        recados, lixo = sessoes.ler_recados(self.pasta_recados, agora)
        for arquivo in lixo:
            arquivo.unlink(missing_ok=True)
        if self.recados_conhecidos is None:
            self.recados_conhecidos = {r.chave for r in recados}
        novos = [r for r in recados if r.chave not in self.recados_conhecidos]
        if novos:
            humor = "atencao" if any(r.humor == "atencao" for r in novos) else novos[-1].humor
            if humor == "atencao" or not self.nao_perturbe():
                self._som(SOM_DO_HUMOR[humor])
            self.recados_conhecidos |= {r.chave for r in novos}
        self.recados = recados

    def _som(self, chave):
        if self.config["som"] and not self.silencio:
            avisos.tocar(self.config.get(chave) or str(PASTA_SONS / f"{chave.removeprefix('som_')}.wav"))

    def _mudar_estado(self, novo):
        if novo != self.estado:
            self.estado, self.desde = novo, time.time()

    def _titulo(self, sessao):
        """Título da conversa com cache: relê a cada 30 s enquanto vazio, e a cada 5 min depois."""
        if not self.recurso("titulo_tempo") or not sessao.transcript:
            return ""
        agora = time.time()
        guardado = self.titulos.get(sessao.id)
        if guardado and agora - guardado[1] < (300 if guardado[0] else 30):
            return guardado[0]
        titulo = sessoes.titulo(sessao.transcript)
        self.titulos[sessao.id] = (titulo, agora)
        return titulo

    def _partes(self, sessao, agora):
        return sessoes.partes_balao(sessao, self._titulo(sessao), agora, com_tempo=self.recurso("titulo_tempo"))

    def _frase(self, sessao, agora):
        return sessoes.frase(sessao, self._titulo(sessao), agora, com_tempo=self.recurso("titulo_tempo"))

    def _telegram(self, agora, ocioso):
        """Agrupado: só com você longe há `ausente_minutos`, uma mensagem a cada `telegram_intervalo_minutos`."""
        if not self.config["telegram"] or self.silencio:
            return
        itens = sessoes.pendentes(self.sessoes, self.vistos) + list(self.recados)
        enviar = sessoes.para_telegram(itens, self.telegrafados, ocioso, agora,
                                       self.ultimo_telegram, self.config["ausente_minutos"] * 60,
                                       self.config["telegram_intervalo_minutos"] * 60)
        if not enviar:
            return
        linhas = []
        for item in enviar:
            if isinstance(item, sessoes.Recado):
                linhas.append(f"💬 {item.texto}")
                continue
            linhas.append(self._frase(item, agora))
            if item.estado == "pronto" and item.resumo:
                linhas.append(f"    {item.resumo[:150]}")
        if avisos.telegram(self.config["telegram_script"], "🤖 claudinho\n" + "\n".join(linhas)):
            self.telegrafados |= {i.chave for i in enviar}
            self.ultimo_telegram = agora

    def _tela_cheia(self):
        cheia = self.recurso("tela_cheia") and avisos.tela_cheia()
        if cheia and self.isVisible():
            self.hide()
            self.escondido_tela_cheia = True
        elif not cheia and self.escondido_tela_cheia:
            self.escondido_tela_cheia = False
            self.show()

    def _resumo(self):
        if not self.sessoes:
            return "claudinho: nenhuma sessão do Claude Code"
        agora, linhas = time.time(), []
        for s in self.sessoes:
            linhas.append(self._frase(s, agora))
            if s.estado == "pronto" and s.resumo:
                linhas.append(f"    {s.resumo[:120]}")
        return "\n".join(linhas)

    def abrir(self, sessao):
        self.vistos.add(sessao.chave)
        avisos.focar_vscode(sessao.projeto, sessao.cwd)
        self.atualizar()

    def apagar_recado(self, recado):
        (self.pasta_recados / f"{recado.id}.json").unlink(missing_ok=True)
        self.atualizar()

    def dispensar(self, sessao=None):
        if sessao is None:
            for recado in self.recados:
                (self.pasta_recados / f"{recado.id}.json").unlink(missing_ok=True)
        alvo = [sessao] if sessao else sessoes.pendentes(self.sessoes, self.vistos)
        self.vistos |= {s.chave for s in alvo}
        self.atualizar()

    # ---------------- animação, andar e espiar ----------------

    def tick(self):
        agora = time.time()
        duracao = cenas.DURACAO_INTERACAO.get(self.interacao)
        if duracao and agora - self.interacao_desde > duracao:
            self.interacao = ""
        if (self.recurso("interacao") and self.hover_desde and self._arrasto is None
                and agora - self.hover_desde > 0.3 and self.interacao == ""):
            self.interacao, self.interacao_desde = "carinho", agora
        espiar = (self.recurso("discreto") and agora - self.ultimo_movimento > DISCRETO_DEPOIS
                  and self.hover_desde is None and self._arrasto is None)
        alvo = ESPIAR_LINHAS * self.px if espiar else 0.0
        self.espiar += max(-3.0, min(1.5, alvo - self.espiar))   # desce devagar, sobe rápido
        self.olhar_mouse = None
        if self.recurso("interacao") and self.hover_desde is None and self.voo is None:
            centro = self.mapToGlobal(self.area().center().toPoint())
            cursor = QCursor.pos()
            self.olhar_mouse = rotina.olhar_para(cursor.x() - centro.x(), cursor.y() - centro.y())
        self._andar(agora)
        self.update()

    # ---------------- arremesso ----------------

    def _limites_voo(self):
        """(esquerda, direita, teto, chão) da posição da janela para o mascote não sair da tela."""
        tela = QApplication.screenAt(self.geometry().center()) or QApplication.primaryScreen()
        g = tela.availableGeometry()
        corpo_topo = self.base_mascote.y() + desenho.FOLGA * self.px
        return (g.left() - self.base_mascote.x(), g.right() - self.base_mascote.right(),
                g.top() - corpo_topo, g.bottom() - ALTURA + 1)

    def _arremessar(self, vx, vy):
        self.voo = rotina.Voo(float(self.x()), float(self.y()), vx, vy)
        self.voo_ultimo, self.andando = time.time(), False
        self._interagir("voando")
        self.timer_voo.start(16)

    def _passo_voo(self):
        if self.voo is None:
            self.timer_voo.stop()
            return
        agora = time.time()
        dt, self.voo_ultimo = min(0.05, agora - self.voo_ultimo), agora
        evento = rotina.passo_voo(self.voo, dt, *self._limites_voo())
        self.move(int(self.voo.x), int(self.voo.y))
        if evento == "pousou":
            self.voo = None
            self.timer_voo.stop()
            self.settings.setValue("pos", self.pos())
            self.casa = self.pos()
            self.interacao = ""
            self._interagir("soltou")

    def _andar(self, agora):
        if self.voo is not None:
            return
        ocupado = self.estado != "ocioso" or bool(self.recados)
        if self.andando:
            passo = PASSO * (3 if ocupado else 1)
            x = self.x()
            if abs(self.alvo_x - x) <= passo:
                self.move(self.alvo_x, self.y())
                self.andando = False
                self.proximo_passeio = agora + ANDAR_A_CADA * random.uniform(0.7, 1.3)
            else:
                self.move(x + (passo if self.alvo_x > x else -passo), self.y())
            return
        if self._arrasto is not None:
            return
        if ocupado and self.x() != self.casa.x():         # algo aconteceu: volta para casa
            self.alvo_x, self.andando = self.casa.x(), True
            return
        if (not self.recurso("andar") or ocupado or self.hover_desde or self.espiar > 0
                or agora - self.desde < ANDAR_DEPOIS or agora < self.proximo_passeio):
            return
        tela = QApplication.screenAt(self.geometry().center()) or QApplication.primaryScreen()
        g = tela.availableGeometry()
        minimo = max(g.left() - int(self.base_mascote.x()), self.casa.x() - 200)
        maximo = min(g.right() - int(self.base_mascote.right()), self.casa.x() + 200)
        alvo = self.x() + random.choice((-1, 1)) * random.randint(30, 120)
        self.alvo_x, self.andando = max(minimo, min(maximo, alvo)), True

    # ---------------- desenho ----------------

    def _contexto(self, agora):
        trab = self.trabalhando()
        recente = trab[0] if trab else None
        reagiu = max(self.sessoes, key=lambda s: s.reacao_ts, default=None)
        hoje = datetime.now()
        return cenas.Contexto(
            dia=hoje.day, dia_semana=hoje.weekday(), reacao=reagiu.reacao if reagiu else "",
            reacao_ts=reagiu.reacao_ts if reagiu else 0.0, modo=recente.modo if recente else "",
            tarefas=recente.tarefas if recente else (), voltou_ts=self.voltou_ts, pausa_ts=self.pausa_ts,
            clima=self.clima if self.recurso("clima") else "", aniversario=self._aniversario(hoje),
            nao_perturbe=self.nao_perturbe(), olhar_mouse=self.olhar_mouse,
            estado=self.estado, t=agora, desde=self.desde, piscando=agora < self.piscando_ate,
            ferramenta=recente.ferramenta if recente and recente.evento == "PostToolUse" else "",
            ferramenta_ts=recente.ts if recente else 0.0, n_trabalhando=len(trab),
            duracao=max((agora - s.inicio for s in trab), default=0.0),
            subagente_ts=max((s.subagente_ts for s in trab), default=0.0),
            compactando_ts=max((s.compactando_ts for s in self.sessoes), default=0.0),
            oi_ts=self.oi[0], hora=hoje.hour, mes=hoje.month, interacao=self.interacao,
            interacao_desde=self.interacao_desde, andando=self.andando, recursos=self.config["recursos"])

    def paintEvent(self, _evento):
        agora = time.time()
        if agora >= self.proxima_piscada:
            self.piscando_ate = agora + 0.15
            self.proxima_piscada = agora + random.uniform(3, 6)
        p = QPainter(self)
        area = self.area()
        self._desenhar_minis(p, agora, area)
        desenho.desenhar(p, area.x(), area.y(), self.px, desenho.quadro(self._contexto(agora)))
        if self.recurso("comemoracao"):
            efeitos.desenhar(p, area.center().x(), area.y() + desenho.FOLGA * self.px, self.px,
                             self.festa[0], agora, self.festa[1])
        self._desenhar_baloes(p, agora, area)
        p.end()

    def _desenhar_minis(self, p, agora, area):
        """Um claudinho pequeno para cada outra sessão trabalhando (até 3)."""
        self.minis = []
        if not self.recurso("mini"):
            return
        mpx = max(2, self.px // 2)
        mw, mh = desenho.tamanho(mpx)
        sem_extras = {**self.config["recursos"], "extras": False}
        for i, s in enumerate(self.trabalhando()[1:4]):
            x = area.x() - 11 * self.px - (i + 1) * (mw + 4)
            y = area.bottom() - mh
            ctx = cenas.Contexto(estado="trabalhando", t=agora + i * 1.7, desde=s.inicio,
                                 ferramenta=s.ferramenta if s.evento == "PostToolUse" else "",
                                 ferramenta_ts=s.ts + i * 1.7, recursos=sem_extras)
            desenho.desenhar(p, x, y, mpx, desenho.quadro(ctx))
            self.minis.append((QRectF(x, y + desenho.FOLGA * mpx, mw, mh - desenho.FOLGA * mpx), s))

    def _desenhar_baloes(self, p, agora, area):
        itens = []                                        # (texto, status, cor, alvo), de baixo para cima
        if self.oi[0] and agora - self.oi[0] < cenas.OI_POR and self.recurso("extras"):
            itens.append((f"oi, {self.oi[1]}!", "", "oi", None))
        itens += [(texto, "", humor, ("aviso", (texto, humor, ate))) for texto, humor, ate in self.avisos_app]
        itens += [(*self._partes(s, agora), "trabalhando", ("sessao", s))
                  for s in self.trabalhando()[:MAX_BALOES]]
        itens += [(r.texto, "", r.humor, ("recado", r)) for r in self.recados[-MAX_BALOES:]]
        pend = sessoes.pendentes(self.sessoes, self.vistos)
        itens += [(*self._partes(s, agora), s.estado, ("sessao", s)) for s in pend[:MAX_BALOES]]
        if len(pend) > MAX_BALOES:
            itens.append((f"+{len(pend) - MAX_BALOES} (botão direito no mascote para dispensar)",
                          "", "trabalhando", None))
        if self.nao_perturbe():                           # só o que precisa de você passa
            itens = [i for i in itens if i[2] == "atencao"]
        p.setRenderHint(QPainter.Antialiasing, True)
        fm, fmb = QFontMetrics(self.fonte), QFontMetrics(self.fonte_negrito)
        self.baloes = []
        base = area.y() - 4                               # acima da folga do pulo e do "!"
        folga, icone_w, h = 9, 17, fm.height() + 8
        for texto, status, cor, alvo in itens:
            com_icone = cor in ICONE_ESTADO or cor == "trabalhando"
            esq = folga + (icone_w if com_icone else 0)
            status_w = fmb.horizontalAdvance(status) + 8 if status else 0
            texto = fm.elidedText(texto, Qt.ElideRight, LARGURA_BALAO - esq - status_w - folga)
            w = esq + fm.horizontalAdvance(texto) + status_w + folga
            caixa = QRectF(LARGURA - w - 6, base - h, w, h)
            fundo = FUNDO_ESTADO.get(cor, FUNDO_ESTADO["trabalhando"])
            p.setPen(QPen(fundo.darker(140), 1))
            p.setBrush(fundo)
            p.drawRoundedRect(caixa, h / 2, h / 2)
            meio = caixa.center().y()
            if cor == "trabalhando":
                self._pontinhos(p, caixa.x() + folga + 1, meio, agora)
            elif com_icone:
                p.setFont(self.fonte_negrito)
                p.setPen(COR_TEXTO_BALAO)
                p.drawText(QRectF(caixa.x() + folga - 2, caixa.y(), icone_w, h), Qt.AlignCenter,
                           ICONE_ESTADO[cor])
            p.setFont(self.fonte)
            p.setPen(COR_TEXTO_APAGADO if cor == "trabalhando" else COR_TEXTO_BALAO)
            p.drawText(QRectF(caixa.x() + esq, caixa.y(), w, h), Qt.AlignVCenter | Qt.AlignLeft, texto)
            if status:
                p.setFont(self.fonte_negrito)
                p.setPen(COR_PONTINHOS if cor == "trabalhando" else COR_TEXTO_BALAO)
                p.drawText(QRectF(caixa.right() - folga - status_w + 8, caixa.y(), status_w, h),
                           Qt.AlignVCenter | Qt.AlignLeft, status)
            if alvo and alvo[0] == "sessao":
                self._barra_contexto(p, caixa, self._uso_contexto(alvo[1]))
            if alvo:
                self.baloes.append((caixa, alvo))
            base -= h + 4

    @staticmethod
    def _barra_contexto(p, caixa, uso):
        """Barrinha na base do balão: quanto da janela de contexto a sessão já ocupa."""
        if not uso:
            return
        fracao = uso[1]
        cor = next(c for limite, c in COR_CONTEXTO if fracao >= limite)
        margem = caixa.height() / 2
        trilho = QRectF(caixa.x() + margem, caixa.bottom() - 4, caixa.width() - 2 * margem, 2)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 50))
        p.drawRect(trilho)
        p.setBrush(cor)
        p.drawRect(QRectF(trilho.x(), trilho.y(), max(2.0, trilho.width() * fracao), trilho.height()))

    @staticmethod
    def _pontinhos(p, x, meio, agora):
        """Três pontinhos acendendo em sequência: está trabalhando."""
        p.setPen(Qt.NoPen)
        vez = int(agora * 3) % 3
        for i in range(3):
            cor = QColor(COR_PONTINHOS)
            cor.setAlpha(255 if i == vez else 90)
            p.setBrush(cor)
            p.drawEllipse(QRectF(x + i * 4, meio - 1.5, 3, 3))

    # ---------------- mouse ----------------

    def _balao_em(self, pos):
        return next((alvo for caixa, alvo in self.baloes if caixa.contains(pos)), None)

    def _interagir(self, tipo):
        if self.recurso("interacao"):
            self.interacao, self.interacao_desde = tipo, time.time()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self.area().contains(e.position()):
            self._arrasto = e.globalPosition().toPoint() - self.pos()
            self._inicio, self._moveu = e.globalPosition().toPoint(), False

    def mouseMoveEvent(self, e):
        if self._arrasto is not None:
            atual = e.globalPosition().toPoint()
            if not self._moveu and (atual - self._inicio).manhattanLength() > 4:
                self._moveu, self.andando = True, False
                self._interagir("arrastando")
            if self._moveu:
                self.move(atual - self._arrasto)
                agora = time.time()                       # as últimas posições dão a velocidade ao soltar
                self.amostras = [a for a in self.amostras if agora - a[0] < 0.1] + [(agora, atual.x(), atual.y())]
            return
        if self.area().contains(e.position()):
            if self.hover_desde is None:
                self.hover_desde = time.time()
        else:
            self._sair_do_mascote()

    def leaveEvent(self, _e):
        self._sair_do_mascote()

    def _sair_do_mascote(self):
        self.hover_desde = None
        if self.interacao == "carinho":
            self.interacao = ""

    def mouseReleaseEvent(self, e):
        pos = e.position()
        if self._arrasto is not None and e.button() == Qt.LeftButton:
            self._arrasto = None
            if self._moveu:
                agora = time.time()
                recentes = [a for a in self.amostras if agora - a[0] < 0.1]
                self.amostras = []
                velocidade = rotina.velocidade_ao_soltar(recentes) if self.recurso("interacao") else None
                if velocidade:                            # soltou rápido: voa e quica até a barra
                    self._arremessar(*velocidade)
                    return
                self.settings.setValue("pos", self.pos())
                self.casa = self.pos()
                self._interagir("soltou")
                return
            pend = sessoes.pendentes(self.sessoes, self.vistos)
            if pend:
                self.abrir(pend[0])
            elif self.recados:
                self.apagar_recado(self.recados[-1])
            else:
                self._interagir("cutucou")
            return
        alvo = self._balao_em(pos)
        if alvo:
            tipo, item = alvo
            if tipo == "recado":
                self.apagar_recado(item)
            elif tipo == "aviso":
                self.avisos_app = [a for a in self.avisos_app if a != item]
            elif e.button() == Qt.LeftButton:
                self.abrir(item)
            elif e.button() == Qt.RightButton:
                self.dispensar(item)
        elif e.button() == Qt.RightButton and self.area().contains(pos):
            menu = QMenu(self)
            self._preencher_menu(menu)
            menu.exec(e.globalPosition().toPoint())

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton and self.area().contains(e.position()):
            self._interagir("danca")

    def event(self, e):
        if e.type() == QEvent.ToolTip:
            pos = e.position() if hasattr(e, "position") else e.pos()
            mini = next((s for caixa, s in self.minis if caixa.contains(pos)), None)
            balao = self._balao_em(pos)
            if self.area().contains(pos):
                QToolTip.showText(e.globalPos(), self._resumo(), self)
            elif balao:
                QToolTip.showText(e.globalPos(), self._dica_do_balao(*balao), self)
            elif mini:
                QToolTip.showText(e.globalPos(), self._frase(mini, time.time()), self)
            else:
                QToolTip.hideText()
            return True
        return super().event(e)

    def _dica_do_balao(self, tipo, item):
        """Mouse em cima do balão: o que a permissão quer rodar, o resumo da resposta, o contexto."""
        if tipo == "recado":
            return item.texto
        if tipo == "aviso":
            return item[0]
        linhas = [self._frase(item, time.time())]
        if item.estado == "atencao" and item.detalhe:
            linhas.append(f"quer rodar: {item.detalhe}")
        elif item.estado == "pronto" and item.resumo:
            linhas.append(item.resumo)
        elif item.estado == "trabalhando" and item.ferramenta:
            linhas.append(f"última ferramenta: {item.ferramenta}")
        if item.tarefas and item.tarefas[1]:
            linhas.append(f"tarefas: {item.tarefas[0]} de {item.tarefas[1]}")
        uso = self._uso_contexto(item)
        if uso:
            linhas.append(f"contexto: {uso[0] // 1000} mil tokens ({uso[1]:.0%})")
        return "\n".join(linhas)

    # ---------------- janela, menu e bandeja ----------------

    def _posicionar(self):
        salvo = self.settings.value("pos")
        if isinstance(salvo, QPoint) and QApplication.screenAt(salvo + QPoint(LARGURA - 40, ALTURA - 20)):
            self.move(salvo)
            return
        g = QApplication.primaryScreen().availableGeometry()
        self.move(g.right() - LARGURA - 16, g.bottom() - ALTURA + 1)   # encostado na barra de tarefas

    def _mudar_recurso(self, chave, ligado):
        self.config["recursos"][chave] = ligado
        salvar_recursos(self.config["recursos"])
        self.atualizar()

    def _preencher_menu(self, menu):
        menu.clear()
        menu.addAction("Dispensar avisos", self.dispensar)
        silenciar = QAction("Silenciar (som e Telegram)", menu, checkable=True, checked=self.silencio)
        silenciar.toggled.connect(lambda v: setattr(self, "silencio", v))
        menu.addAction(silenciar)
        perturbe = menu.addMenu("Não perturbe" + (f" (até {datetime.fromtimestamp(self.nao_perturbe_ate):%H:%M})"
                                                  if self.nao_perturbe() and self.nao_perturbe_ate != NAO_PERTURBE_SEMPRE
                                                  else " (ligado)" if self.nao_perturbe() else ""))
        for nome, minutos in (("30 minutos", 30), ("1 hora", 60), ("Até eu desligar", None), ("Desligar", 0)):
            perturbe.addAction(nome, lambda m=minutos: self._ligar_nao_perturbe(m))
        self._menu_tarefas(menu.addMenu("Últimas tarefas"))
        menu.addAction("Placar de hoje", lambda: self._avisar(sessoes.frase_placar(*self._placar()), "info", 20))
        atalho = QAction(f"Atalho {self.config['atalho']}" + ("" if self.atalho_ok else " (indisponível)"), menu)
        atalho.setEnabled(False)
        menu.addAction(atalho)
        menu.addSeparator()
        submenu = menu.addMenu("Recursos")
        for chave, nome in RECURSOS.items():
            acao = QAction(nome, submenu, checkable=True, checked=self.recurso(chave))
            acao.toggled.connect(lambda v, c=chave: self._mudar_recurso(c, v))
            submenu.addAction(acao)
        inicio = QAction("Iniciar com o Windows", menu, checkable=True,
                         checked=avisos.inicia_com_windows(APP_PY))
        inicio.toggled.connect(lambda v: avisos.definir_inicio_com_windows(v, APP_PY))
        menu.addAction(inicio)
        menu.addAction("Mostrar / esconder", lambda: self.setVisible(not self.isVisible()))
        menu.addSeparator()
        menu.addAction("Sair", QApplication.quit)

    def _menu_tarefas(self, submenu):
        """As 10 últimas tarefas concluídas; clicar traz o VS Code do projeto."""
        historico = sessoes.ler_historico(self.arquivo_historico, limite=10)
        if not historico:
            vazio = submenu.addAction("nenhuma tarefa concluída ainda")
            vazio.setEnabled(False)
            return
        for item in historico:
            sid, transcript = str(item.get("id") or ""), str(item.get("transcript") or "")
            if sid not in self.titulos and transcript:
                self.titulos[sid] = (sessoes.titulo(transcript), time.time())
            titulo = self.titulos.get(sid, ("", 0))[0]
            quando = datetime.fromtimestamp(item["ts"])
            dia = "" if quando.date() == datetime.now().date() else quando.strftime("%d/%m ")
            nome = f"{dia}{quando:%H:%M}  {item.get('projeto', '?')}" + (f" · {titulo}" if titulo else "")
            nome += f"  ({sessoes.duracao(sessoes.duracao_da_tarefa(item))})"
            projeto, cwd = str(item.get("projeto") or ""), str(item.get("cwd") or "")
            submenu.addAction(nome.replace("&", "&&"), lambda p=projeto, c=cwd: avisos.focar_vscode(p, c))

    def _criar_bandeja(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return None
        imagem = QPixmap(32, 32)
        imagem.fill(Qt.transparent)
        p = QPainter(imagem)
        desenho.desenhar(p, 2, -10, 2, desenho.quadro(cenas.Contexto(t=4.0)))
        p.end()
        bandeja = QSystemTrayIcon(QIcon(imagem), self)
        self._menu_bandeja = QMenu()                      # referência guardada: o Qt não é dono do menu
        self._menu_bandeja.aboutToShow.connect(lambda: self._preencher_menu(self._menu_bandeja))
        self._preencher_menu(self._menu_bandeja)
        bandeja.setContextMenu(self._menu_bandeja)
        bandeja.activated.connect(lambda motivo: motivo == QSystemTrayIcon.Trigger
                                  and self.setVisible(not self.isVisible()))
        bandeja.show()
        return bandeja


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    pasta_dados().mkdir(parents=True, exist_ok=True)
    trava = QLockFile(str(pasta_dados() / "claudinho.lock"))
    if not trava.tryLock(100):
        return 0                                          # já tem um claudinho aberto
    mascote = Mascote(carregar_config())
    mascote.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
