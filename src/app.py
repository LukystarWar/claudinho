"""claudinho: mascote na área de trabalho que mostra o que cada sessão do Claude Code está fazendo.

Lê os arquivos que o hook.py grava (e os recados do falar.py), anima o mascote conforme o estado e
empilha um balão por sessão. Clique no balão traz o VS Code daquele projeto para a frente.
Cada pacote de animação ou recurso pode ser desligado em Recursos (bandeja ou botão direito).
"""

import json
import random
import sys
import textwrap
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QEvent, QFileSystemWatcher, QLineF, QLockFile, QPoint, QRectF, Qt
from PySide6.QtGui import QAction, QColor, QFont, QFontMetrics, QIcon, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QToolTip, QWidget

import avisos
import cenas
import desenho
import efeitos
import rotina
import roupas
import sessoes
from hook import pasta_dados
from movimento import ANDAR_A_CADA, Movimento
from mundo import Mundo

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
URGENCIA = {"atencao": 0, "pronto": 1}
COR_TEXTO_BALAO = QColor("#FFFFFF")
COR_TEXTO_APAGADO = QColor(255, 255, 255, 200)
COR_PONTINHOS = QColor("#E8B86D")
COR_RODAPE = QColor(255, 255, 255, 170)
VAO = 5                                    # respiro entre título, corpo e rodapé do balão aberto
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
    "compacto": "Balões recolhidos (detalhe no mouse)",
    "movimento": "Movimento (poeira, freada, sentar, paraquedas, queda)",
    "pc": "Reações ao PC (música no Spotify)",
}
PADRAO = {"som": True, "som_pronto": "", "som_atencao": "", "som_info": "", "telegram": False,
          "telegram_script": "", "ausente_minutos": 15, "telegram_intervalo_minutos": 10, "tamanho_pixel": 6,
          "atalho": "ctrl+alt+c", "fim_expediente": 18, "pausa_minutos": 50, "aniversario": "",
          "latitude": -9.97, "longitude": -67.81, "contexto_limite": 0, "onde": "rodape", "rodapes": {},
          "mini_onde": "padrao", "musica_com": "headset", "roupa": "", "chapeus_automaticos": False}
MINI_ONDE = {"padrao": "Esconder no espaço vazio e na barra", "sempre": "Mostrar em todos os lugares"}
PASTA_SONS = RAIZ / "assets" / "sons"      # som_* vazio no config usa o 8-bit daqui
PASTA_ROUPAS = RAIZ / "assets" / "roupas"
ARQUIVO_HISTORICO = "historico.jsonl"
CLIMA_A_CADA = 30 * 60 * 1000
CONTEXTO_RELER = 20                        # segundos entre leituras do fim do transcript
SPOTIFY_A_CADA = 5                         # segundos entre as olhadas no título do Spotify
NAO_PERTURBE_SEMPRE = float("inf")
COR_CONTEXTO = ((0.85, QColor("#E8553D")), (0.7, QColor("#E8B86D")), (0.0, QColor("#7FD18B")))
FESTA_DURA = 6                             # s sem fotografar durante a comemoração
VAZIO_PAUSA = 120                          # s sem teclado e mouse: para de fotografar
VAZIO_A_CADA = 1.5                         # segundos entre fotos da faixa de baixo
VAZIO_ALCANCE = 500                        # px para cada lado de onde você deixou o mascote
VAZIO_SUBIDAS = range(0, 97, 8)            # quanto pode ficar acima da barra de tarefas
DISCRETO_DEPOIS = 600                      # segundos sem nada acontecendo até espiar da borda
ESPIAR_LINHAS = 5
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


def mini_onde(config):
    """Onde mostrar os mini claudinhos; valor desconhecido no config vale o padrão."""
    valor = config.get("mini_onde")
    return valor if valor in MINI_ONDE else "padrao"


def salvar_chave(chave, valor):
    """Grava só uma chave no config.json, preservando o resto do arquivo."""
    try:
        dados = json.loads(ARQUIVO_CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        dados = {}
    dados[chave] = valor
    ARQUIVO_CONFIG.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def mundo_real():
    """O mundo de verdade do app: o único que grava no config.json."""
    return Mundo(salvar=salvar_chave)


class Mascote(Movimento, QWidget):
    """A janela transparente com o mascote e os balões. Nunca rouba o foco."""

    def __init__(self, config, mundo=None):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowDoesNotAcceptFocus)
        self.mundo = mundo if mundo is not None else mundo_real()
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setMouseTracking(True)
        self.setFixedSize(LARGURA, ALTURA)
        self.config = config
        self._menu_bandeja = None                         # nasce na bandeja; _ler_chao roda antes dela
        self.px_config = int(max(3, min(12, config["tamanho_pixel"])))
        self._aplicar_tamanho(self.px_config)
        self.modo, self.chao_y, self.janela_topo = "livre", 0, None   # onde ele está de fato agora
        self.barra_h, self.chao_lido = 0, 0.0
        self.aberto = None                                # balão recolhido com o mouse em cima
        self.vigia_vazio = rotina.Vigia()
        self.subida, self.x_vazio, self.x_barra = 0, None, None
        self.cena_forcada = ""                            # só o sandbox muda
        self.musica, self.musica_lida = False, 0.0
        self.armario = roupas.carregar(PASTA_ROUPAS)      # lido uma vez, ao abrir
        self.diagnostico = {}                             # o que a última foto viu (o sandbox mostra)
        self.foto_lida, self.analise, self.analisando, self.geracao = 0.0, None, False, 0
        self.fonte = QFont("Segoe UI", 9)
        self.fonte_negrito = QFont("Segoe UI", 9, QFont.Bold)

        dados = self.mundo.pasta_dados()
        self.pasta, self.pasta_recados = dados / "sessoes", dados / "recados"
        for pasta in (self.pasta, self.pasta_recados):
            pasta.mkdir(parents=True, exist_ok=True)
        self.sessoes, self.vistos, self.conhecidos, self.saudados = [], set(), None, set()
        self.recados, self.recados_conhecidos = [], None
        self.telegrafados, self.ultimo_telegram = set(), 0.0
        self.titulos = {}                                 # id -> (título, quando foi lido)
        self.estado, self.desde = "ocioso", self.mundo.agora()
        self.silencio = False
        self.proxima_piscada, self.piscando_ate = self.mundo.agora() + random.uniform(3, 6), 0.0
        self.baloes, self.minis = [], []                  # áreas clicáveis do último desenho
        self.caixas_minis = []                            # tudo que os minis ocupam (clones incluídos)
        self.pose = None                                   # a última pintada: é o que aparece na foto
        self._arrasto, self._moveu, self._inicio = None, False, QPoint()
        self.interacao, self.interacao_desde, self.hover_desde = "", 0.0, None
        self.festa, self.oi = (0.0, False), (0.0, "")
        self.espiar, self.ultimo_movimento = 0.0, self.mundo.agora()
        self.andando, self.alvo_x, self.proximo_passeio = False, 0, self.mundo.agora() + ANDAR_A_CADA
        self.direcao, self.pulo = 0, None                 # pulo: (início, y de partida, y de chegada, tipo)
        self.pouso_ts, self.poeiras = 0.0, []
        self.embalo, self.poeira_ts, self.freada_ts = "", 0.0, 0.0   # corrida: ver rotina.passo_corrida
        self.perseguir = None                             # x que ele persegue numa brincadeira
        self.queda, self.queda_desde, self.sem_topo = False, 0.0, 0   # perdeu o chão no modo topo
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

        self.settings = self.mundo.settings()
        self._posicionar()
        self.casa = self.pos()
        self.vigia = QFileSystemWatcher([str(self.pasta), str(self.pasta_recados)], self)
        self.vigia.directoryChanged.connect(self.atualizar)
        self._timer(1000, self.atualizar)                 # reserva, caso o vigia perca algum evento
        self._timer(80, self.tick)                        # animação (~12 quadros/s, é pixel art)
        # arremesso: só roda enquanto voa
        self.timer_voo = self.mundo.timer(self, 16, self._passo_voo, ligado=False)
        self._timer(CLIMA_A_CADA, self._buscar_clima)
        self._buscar_clima()
        self._ler_chao(self.mundo.agora())
        if self.modo != "livre":                          # já abre no lugar, sem subir deslizando
            self.move(self.x(), self.chao_y - ALTURA)
        self.bandeja = self._criar_bandeja()
        self.atualizar()

    def showEvent(self, evento):
        super().showEvent(evento)
        if not self.atalho_ok:                            # o atalho precisa da janela nativa já criada
            self.atalho_ok = self.mundo.registrar_atalho(self, self.config["atalho"])

    def nativeEvent(self, tipo, mensagem):
        if tipo == b"windows_generic_MSG" and avisos.eh_atalho(mensagem):
            self.ir_para_sessao()
            return True, 0
        return super().nativeEvent(tipo, mensagem)

    # ---------------- estado ----------------

    def _timer(self, ms, slot):
        self.mundo.timer(self, ms, slot)

    def recurso(self, chave):
        return self.config["recursos"].get(chave, True)

    def area(self):
        """Onde o mascote está agora (desce quando está espiando)."""
        return self.base_mascote.translated(0, self.espiar)

    def trabalhando(self):
        return [s for s in self.sessoes if s.estado == "trabalhando"]

    def atualizar(self):
        """Relê sessões e recados, toca som para o que é novo, ajusta o humor, Telegram e tela cheia."""
        agora = self.mundo.agora()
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
        ocioso = self.mundo.ocioso_segundos()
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
        if not self.recurso("pc"):
            self.musica, self.musica_lida = False, 0.0
        elif agora - self.musica_lida >= SPOTIFY_A_CADA:
            self.musica, self.musica_lida = self.mundo.spotify_tocando(), agora
        if self.musica:
            self.ultimo_movimento = agora                 # com música ele não vai espiar da borda
        hoje = self.mundo.hoje()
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
        self.avisos_app.append((texto, humor, self.mundo.agora() + segundos))
        if som and not self.nao_perturbe():
            self._som(SOM_DO_HUMOR.get(humor, "som_info"))

    def _aniversario(self, hoje):
        return rotina.eh_aniversario(self.config["aniversario"], hoje.day, hoje.month)

    def _placar(self):
        inicio = self.mundo.hoje().replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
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
        self.mundo.em_segundo_plano(
            lambda: setattr(self, "clima", rotina.clima_de(self.mundo.buscar_clima(lat, lon)) or ""))

    def nao_perturbe(self):
        return self.mundo.agora() < self.nao_perturbe_ate

    def _ligar_nao_perturbe(self, minutos):
        self.nao_perturbe_ate = 0.0 if minutos == 0 else (
            NAO_PERTURBE_SEMPRE if minutos is None else self.mundo.agora() + minutos * 60)
        self.update()

    def _uso_contexto(self, sessao):
        """(tokens, fração) da sessão, relido do transcript a cada CONTEXTO_RELER segundos."""
        if not self.recurso("contexto") or not sessao.transcript:
            return None
        agora = self.mundo.agora()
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
            self.mundo.tocar(self.config.get(chave) or str(PASTA_SONS / f"{chave.removeprefix('som_')}.wav"))

    def _mudar_estado(self, novo):
        if novo != self.estado:
            self.estado, self.desde = novo, self.mundo.agora()

    def _titulo(self, sessao):
        """Título da conversa com cache: relê a cada 30 s enquanto vazio, e a cada 5 min depois."""
        if not self.recurso("titulo_tempo") or not sessao.transcript:
            return ""
        agora = self.mundo.agora()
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
        if self.mundo.telegram(self.config["telegram_script"], "🤖 claudinho\n" + "\n".join(linhas)):
            self.telegrafados |= {i.chave for i in enviar}
            self.ultimo_telegram = agora

    def _tela_cheia(self):
        cheia = self.recurso("tela_cheia") and self.mundo.tela_cheia()
        if cheia and self.isVisible():
            self.hide()
            self.escondido_tela_cheia = True
        elif not cheia and self.escondido_tela_cheia:
            self.escondido_tela_cheia = False
            self.show()

    def _resumo(self):
        if not self.sessoes:
            return "claudinho: nenhuma sessão do Claude Code"
        agora, linhas = self.mundo.agora(), []
        for s in self.sessoes:
            linhas.append(self._frase(s, agora))
            if s.estado == "pronto" and s.resumo:
                linhas.append(f"    {s.resumo[:120]}")
        return "\n".join(linhas)

    def abrir(self, sessao):
        self.vistos.add(sessao.chave)
        self.mundo.focar_vscode(sessao.projeto, sessao.cwd)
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
        agora = self.mundo.agora()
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
            cursor = self.mundo.cursor()
            self.olhar_mouse = rotina.olhar_para(cursor.x() - centro.x(), cursor.y() - centro.y())
        if self.config["onde"] == "vazio":
            self._olhar_a_tela(agora)
        if agora - self.chao_lido > 0.25:
            self._ler_chao(agora)
        self._andar(agora)
        self._acompanhar_chao()
        self.poeiras = [n for n in self.poeiras if agora - n[0] < efeitos.POEIRA_DURA[n[3]]]
        if self.aberto:                                  # o mouse saiu do balão aberto
            cursor = self.mapFromGlobal(self.mundo.cursor())
            if not any(self._chave(alvo) == self.aberto and caixa.contains(cursor) for caixa, alvo in self.baloes):
                self.aberto = None
        self.update()

    # ---------------- onde ficar ----------------

    def _aplicar_tamanho(self, px):
        self.px = px
        mw, mh = desenho.tamanho(px)
        self.base_mascote = QRectF(LARGURA - mw - 8, ALTURA - mh, mw, mh)

    def _ler_chao(self, agora):
        """Descobre a altura em que os pés devem ficar, pela janela que está embaixo do mascote."""
        self.chao_lido = agora
        onde = self.config["onde"]
        if onde not in rotina.ONDE or onde == "livre":
            self.modo = "livre"
            if self.px != self.px_config:
                self._aplicar_tamanho(self.px_config)
            return
        if self.voo is not None or self._arrasto is not None:
            return
        if onde == "topo" and (QApplication.activePopupWidget()          # com menu aberto não há "janela
                               or self._menu_bandeja is not None         # da frente": não mexe em nada
                               and self._menu_bandeja.isVisible()):
            self.sem_topo = 0
            return
        modo_antes, chao_antes = self.modo, self.chao_y
        meio = self.x() + int(self.base_mascote.center().x())
        pes = QPoint(meio, self.y() + ALTURA - 2)
        tela = self.mundo.tela_em(pes, self.geometry().center())
        g, util = tela.geometry(), tela.availableGeometry()
        base_tela, base_util = g.y() + g.height(), util.y() + util.height()
        escala = tela.devicePixelRatio()                  # Windows fala em px físicos; o Qt, em lógicos
        fisico = lambda v, origem: int(origem + (v - origem) * escala)
        logico = lambda v, origem: round(origem + (v - origem) / escala)
        pedido = onde
        if onde == "vazio":                               # a altura vem da foto, não da lista de rodapés
            pedido = "dentro" if self.vigia_vazio.na_barra else "rodape"
            rodape = self.subida
        else:
            exe, r = self.mundo.janela_no_ponto(fisico(meio, g.x()), fisico(base_util - 3, g.y()))
            rodape = rotina.altura_rodape(exe, logico(r[3], g.y()) if r else 0, base_util,
                                          self.config["rodapes"])
        frente = self.mundo.janela_da_frente() if onde == "topo" else None
        sumiu = onde == "topo" and not frente and modo_antes == "topo"
        if sumiu and self.mundo.frente_neutra():              # barra ou o próprio menu: a janela segue lá
            self.sem_topo = 0
            return
        self.sem_topo = self.sem_topo + 1 if sumiu else 0
        if sumiu and self.sem_topo < rotina.QUEDA_CONFIRMA:      # pode ser só uma piscada: espera
            return
        self.janela_topo = None
        if frente:
            self.janela_topo = (logico(frente[0], g.x()), logico(frente[1], g.y()), logico(frente[2], g.x()))
        self.modo, self.chao_y = rotina.chao(pedido, base_tela, util.y(), base_util, rodape,
                                             self.janela_topo[1] if self.janela_topo else None)
        self.barra_h = base_tela - base_util
        if onde == "vazio" and self.modo == "rodape":
            self.modo = "vazio"
        px = self.px_config
        if self.modo == "dentro":                         # encolhe até o corpo caber na barra
            px = max(3, min(px, self.barra_h // desenho.LINHAS))
        if px != self.px:
            self._aplicar_tamanho(px)
        if self.modo == "dentro" and self.isVisible() and not QApplication.activePopupWidget():
            self.mundo.manter_no_topo(self)
        if (sumiu and self.recurso("movimento")                  # a janela de baixo sumiu: tombo
                and rotina.perdeu_o_chao(modo_antes, self.modo, chao_antes, self.chao_y)):
            self._cair(agora)

    # ---------------- espaço vazio ----------------

    def _reiniciar_vazio(self):
        """Você mudou o mascote de lugar: esquece o que a foto tinha decidido."""
        self.geracao += 1
        self.vigia_vazio = rotina.Vigia()
        self.x_vazio = self.x_barra = self.analise = None
        tela = self.mundo.tela_em(self.geometry().center())
        util = tela.availableGeometry()
        solto = util.y() + util.height() - (self.y() + ALTURA)
        self.subida = max(0, min(VAZIO_SUBIDAS[-1], solto))

    def _olhar_a_tela(self, agora):
        """Aplica a última análise e, a cada VAZIO_A_CADA, fotografa a faixa de baixo para a próxima.
        A foto fica só na memória: nada é salvo nem enviado."""
        ocupado = (self.voo is not None or self._arrasto is not None or self.hover_desde is not None
                   or self.aberto or not self.isVisible() or QApplication.activePopupWidget()
                   or agora - self.festa[0] < FESTA_DURA        # confete e fogos contariam como conteúdo
                   or self._efeito_vivo(agora)                  # poeira e paraquedas também
                   or self.mundo.ocioso_segundos() > VAZIO_PAUSA)  # ninguém olhando (ou tela bloqueada)
        if ocupado:                                       # nunca foge de quem está usando o mascote
            self.analise = None
            return
        if self.analise:
            self._decidir(*self.analise)
            self.analise = None
        if self.analisando or agora - self.foto_lida < VAZIO_A_CADA:
            return
        chao = self.chao_y - ALTURA
        if self.andando or self.pulo or self.y() != chao:   # a caminho: a foto sairia errada
            return
        self.foto_lida = agora
        self._fotografar()

    def _pegada(self):
        """(largura, altura) do que está desenhado fora da barra de tarefas, com 8 px de respiro.
        Encosta na direita e na base da janela."""
        if self.modo == "dentro":                         # os balões estão deitados: imagina a pilha
            mw, mh = desenho.tamanho(self.px_config)
            larguras = [c.width() for c, _ in self.baloes]
            esq = LARGURA - max([mw + 8 + self._largura_dos_minis(self.px_config)] + [w + 6 for w in larguras])
            topo = ALTURA - mh - 28 * max(1, len(larguras))
        else:
            caixas = [self.base_mascote] + [c for c, _ in self.baloes]
            esq, topo = min(c.x() for c in caixas), min(c.y() for c in caixas)
            # os minis contam pela fila sem os clones, que passam logo
            esq = min(esq, self.base_mascote.x() - self._largura_dos_minis(self.px))
        return min(int(LARGURA - esq) + 8, LARGURA), min(int(ALTURA - topo) + 8, 220)

    def _largura_dos_minis(self, px):
        """Quanto os minis de sessão ocupam à esquerda do mascote (0 fora do "mostrar sempre")."""
        if mini_onde(self.config) != "sempre" or not self.minis:
            return 0
        return -int(desenho.caixas_das_sessoes(0, 0, px, len(self.minis), False)[-1][0])

    def _meus_retangulos(self):
        """Onde há desenho nosso, em px da janela: não conta como conteúdo da tela."""
        corpo = self.area()
        topo = corpo.y() + (desenho.FOLGA - 4) * self.px
        meus = [QRectF(corpo.x() - 2 * self.px, topo, corpo.width() + 4 * self.px, ALTURA - topo)]
        if self.pose:                                     # acessórios saem do corpo: lupa, vassoura, clones
            pintado = desenho.caixa_pintada(self.pose, corpo.x(), corpo.y(), self.px, LARGURA, ALTURA)
            meus.append(pintado.adjusted(-self.px, -self.px, self.px, self.px))     # folga da animação
        meus += [c.adjusted(-3, -3, 3, 3) for c, _ in self.baloes]
        meus += self.caixas_minis
        return meus

    def _fotografar(self):
        tela = self.mundo.tela_em(self.geometry().center())
        g, util = tela.geometry(), tela.availableGeometry()
        base_util = util.y() + util.height()
        w, h = self._pegada()
        casa_dir = self.casa.x() + LARGURA                # a pegada encosta na direita da janela
        esq = max(util.x(), casa_dir - w - VAZIO_ALCANCE)
        direita = min(util.x() + util.width(), casa_dir + VAZIO_ALCANCE)
        meus = self._meus_retangulos()
        faixas = [(base_util - h - VAZIO_SUBIDAS[-1], base_util, w, h, VAZIO_SUBIDAS)]
        barra = g.y() + g.height() - base_util
        if barra >= rotina.BARRA_MINIMA:
            largura_barra = min(LARGURA, desenho.tamanho(self.px)[0] + self._largura_dos_minis(self.px)
                                + sum(int(c.width()) + 4 for c, _ in self.baloes[:2]) + 24)
            faixas.append((base_util, base_util + barra, largura_barra, barra - 6, range(0, 7, 3)))
        pedidos = []
        for topo, base, pw, ph, subidas in faixas:
            foto = tela.grabWindow(0, esq - g.x(), topo - g.y(), direita - esq, base - topo).toImage()
            if foto.isNull():
                return
            cinza = foto.scaled((direita - esq) // 2, (base - topo) // 2, Qt.IgnoreAspectRatio,
                                Qt.FastTransformation).convertToFormat(QImage.Format_Grayscale8)
            ignorar = [(int(self.x() + r.x() - esq) // 2, int(self.y() + r.y() - topo) // 2,
                        int(r.width()) // 2 + 1, int(r.height()) // 2 + 1) for r in meus]
            pedidos.append((bytes(cinza.constBits()), cinza.width(), cinza.height(), cinza.bytesPerLine(),
                            ignorar, pw // 2, ph // 2, [s // 2 for s in subidas], (casa_dir - pw - esq) // 2))
        atual = ((self.x() + LARGURA - w - esq) // 2, (base_util - self.subida - h - faixas[0][0]) // 2,
                 w // 2, h // 2)
        self.analisando = True
        self.mundo.em_segundo_plano(self._analisar, self.geracao, pedidos, atual, esq)

    def _analisar(self, geracao, pedidos, atual, esq):
        """Roda numa thread (Python puro), para a animação não engasgar."""
        try:
            resultados, atual_livre = [], True
            detalhe, visto = 0.0, 0.0
            for i, (cinza, cw, ch, passo, ignorar, pw, ph, subidas, casa) in enumerate(pedidos):
                tabela = rotina.tabela_de_detalhe(cinza, cw, ch, passo, ignorar)
                if i == 0:
                    atual_livre = rotina.ainda_livre(tabela, *atual)
                    detalhe, visto = rotina.avaliar(tabela, *atual)
                achado = rotina.procurar_vazio(tabela, pw, ph, subidas, casa)
                resultados.append(achado and (esq + achado[0] * 2 + pw * 2 - LARGURA, achado[1] * 2))
            self.diagnostico = {"detalhe": detalhe, "visto": visto, "livre": atual_livre,    # um dict novo por vez
                                "achado": resultados[0], "decisao": "esperando",
                                "achado_barra": resultados[1] if len(resultados) > 1 else None}
            self.analise = (geracao, atual_livre, resultados)
        finally:
            self.analisando = False

    def _decidir(self, geracao, atual_livre, resultados):
        if geracao != self.geracao:
            return
        achado = resultados[0]
        na_barra = resultados[1] if len(resultados) > 1 else None
        if achado is None and na_barra is None:           # nem em cima nem na barra: fica onde está
            self.vigia_vazio.seguidas = 0
            self.diagnostico = {**self.diagnostico, "decisao": "sem lugar"}
            return
        decisao = self.vigia_vazio.passo(atual_livre, achado)
        self.diagnostico = {**self.diagnostico, "decisao": decisao or "ficar"}
        if decisao == "ir":
            self.x_vazio, self.subida = achado
            self.x_barra = None
        elif decisao == "barra":
            self.x_barra = na_barra[0] if na_barra else None
        if decisao:
            self.foto_lida = self.mundo.agora() + 1.5            # dá tempo de chegar antes de olhar de novo

    # ---------------- desenho ----------------

    def _contexto(self, agora):
        trab = self.trabalhando()
        recente = trab[0] if trab else None
        reagiu = max(self.sessoes, key=lambda s: s.reacao_ts, default=None)
        hoje = self.mundo.hoje()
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
            interacao_desde=self.interacao_desde, andando=self.andando, direcao=self.direcao,
            saltando=bool(self.pulo) and self.pulo[3] == "salto", pouso_ts=self.pouso_ts,
            paraquedas=bool(self.pulo) and self.pulo[3] == "paraquedas", caindo=self.queda,
            freando=self.andando and self.embalo == "freia", freada_ts=self.freada_ts,
            pode_sentar=self.modo != "dentro" and self.espiar == 0 and self.perseguir is None,
            impulso=bool(self.pulo) and self.pulo[3] == "salto" and agora < self.pulo[0],
            recursos=self.config["recursos"], cena_forcada=self.cena_forcada, musica=self.musica,
            musica_com=self.config["musica_com"], sem_espaco=self.modo == "dentro" or self.espiar != 0,
            **self._traje())

    def _traje(self):
        """O que o armário acrescenta ao contexto; roupa que não existe mais vale "sem roupa"."""
        return {"roupa": self.armario.get(self.config["roupa"]),
                "chapeus_automaticos": self.config["chapeus_automaticos"]}

    def paintEvent(self, _evento):
        agora = self.mundo.agora()
        if agora >= self.proxima_piscada:
            self.piscando_ate = agora + 0.15
            self.proxima_piscada = agora + random.uniform(3, 6)
        p = QPainter(self)
        area = self.area()
        self.pose = desenho.quadro(self._contexto(agora))
        self._desenhar_minis(p, agora, area, self.pose["cena"])
        desenho.desenhar(p, area.x(), area.y(), self.px, self.pose)
        if self.recurso("comemoracao"):
            efeitos.desenhar(p, area.center().x(), area.y() + desenho.FOLGA * self.px, self.px,
                             self.festa[0], agora, self.festa[1])
        efeitos.poeira(p, self.x(), self.y(), self.px, self.poeiras, agora)
        self._desenhar_baloes(p, agora, area)
        p.end()

    def _desenhar_minis(self, p, agora, area, cena):
        """Um claudinho pequeno para cada outra sessão trabalhando (até 3), numa fila à esquerda.

        Os clones da cena de subagente quem pinta é o desenho.desenhar; aqui só entram nas caixas.
        """
        self.minis, self.caixas_minis = [], []
        clones = cena == "clones"
        if clones:
            self.caixas_minis = [QRectF(*c) for c in desenho.caixas_dos_clones(area.x(), area.y(), self.px)
                                 if c[0] >= 0]
        if not self.recurso("mini") or (mini_onde(self.config) == "padrao" and (
                self.modo == "dentro"                          # na barra, o lado é dos balões
                or self.config["onde"] == "vazio")):           # procurando vazio, quanto menor melhor
            return
        mpx = max(2, self.px // 2)
        sem_extras = {**self.config["recursos"], "extras": False}
        outras = self.trabalhando()[1:4]
        vagas = desenho.caixas_das_sessoes(area.x(), area.y(), self.px, len(outras), clones)
        for i, (s, (x, y, mw, mh)) in enumerate(zip(outras, vagas)):
            if x < 0:                                          # não cabe na janela
                continue
            ctx = cenas.Contexto(estado="trabalhando", t=agora + i * 1.7, desde=s.inicio,
                                 ferramenta=s.ferramenta if s.evento == "PostToolUse" else "",
                                 ferramenta_ts=s.ts + i * 1.7, recursos=sem_extras,
                                 roupa=(getattr(self, "pose", None) or {}).get("roupa"))   # a mesma do grande
            desenho.desenhar(p, x, y, mpx, desenho.quadro(ctx), com_clones=False)
            self.caixas_minis.append(QRectF(x, y, mw, mh))
            self.minis.append((QRectF(x, y + desenho.FOLGA * mpx, mw, mh - desenho.FOLGA * mpx), s))

    def _itens_dos_baloes(self, agora):
        """[(texto, status, cor, alvo)], de baixo para cima."""
        compacto = self.recurso("compacto")
        pend = sessoes.pendentes(self.sessoes, self.vistos)
        mostradas = self.trabalhando()[:MAX_BALOES] + pend[:MAX_BALOES]
        projetos = [s.projeto for s in mostradas]

        def partes(s):
            if not compacto:
                return self._partes(s, agora)
            return sessoes.partes_compactas(s, self._titulo(s), agora, com_tempo=self.recurso("titulo_tempo"),
                                            repetido=projetos.count(s.projeto) > 1)

        itens = []
        if self.oi[0] and agora - self.oi[0] < cenas.OI_POR and self.recurso("extras"):
            itens.append((f"oi, {self.oi[1]}!", "", "oi", None))
        itens += [(texto, "", humor, ("aviso", (texto, humor, ate))) for texto, humor, ate in self.avisos_app]
        itens += [(*partes(s), "trabalhando", ("sessao", s)) for s in mostradas if s.estado == "trabalhando"]
        itens += [(r.texto, "", r.humor, ("recado", r)) for r in self.recados[-MAX_BALOES:]]
        itens += [(*partes(s), s.estado, ("sessao", s)) for s in pend[:MAX_BALOES]]
        if len(pend) > MAX_BALOES:
            extra = len(pend) - MAX_BALOES
            texto = f"+{extra}" if compacto else f"+{extra} (botão direito no mascote para dispensar)"
            itens.append((texto, "", "trabalhando", None))
        if self.nao_perturbe():                           # só o que precisa de você passa
            itens = [i for i in itens if i[2] == "atencao"]
        return itens

    @staticmethod
    def _chave(alvo):
        """Identifica o balão entre um desenho e outro."""
        if not alvo:
            return None
        tipo, item = alvo
        return (tipo, item[0] if tipo == "aviso" else item.id)

    def _linhas_abertas(self, alvo, agora):
        """O que o balão recolhido mostra a mais com o mouse em cima."""
        tipo, item = alvo
        if tipo == "sessao":
            return sessoes.detalhes(item, self._titulo(item), agora, self._uso_contexto(item))
        texto = item[0] if tipo == "aviso" else item.texto
        return textwrap.wrap(texto, 46, max_lines=5, placeholder=" …")

    def _desenhar_baloes(self, p, agora, area):
        p.setRenderHint(QPainter.Antialiasing, True)
        fm, fmb = QFontMetrics(self.fonte), QFontMetrics(self.fonte_negrito)
        compacto = self.recurso("compacto")
        deitado = self.modo == "dentro"                   # na barra de tarefas: lado a lado, sem empilhar
        itens = self._itens_dos_baloes(agora)
        if deitado:
            itens.sort(key=lambda i: URGENCIA.get(i[2], len(URGENCIA)))   # o mais urgente junto do mascote
        self.baloes = []
        folga, icone_w, h = 9, 17, fm.height() + 8
        base = area.y() - 4                               # acima da folga do pulo e do "!"
        direita = area.x() - 3 * self.px
        if deitado and mini_onde(self.config) == "sempre" and self.caixas_minis:
            direita = min(direita, min(c.x() for c in self.caixas_minis) - 6)   # à esquerda dos minis
        base_deitado = ALTURA - max(0, (self.barra_h - h) // 2)
        maximo = 190 if compacto else LARGURA_BALAO
        aberto = None                                     # na barra, desenhado por último, por cima dos outros
        for n, (texto, status, cor, alvo) in enumerate(itens):
            com_icone = cor in ICONE_ESTADO or cor == "trabalhando"
            esq = folga + (icone_w if com_icone else 0)
            status_w = fmb.horizontalAdvance(status) + 8 if status else 0
            curto = sessoes.cortar(texto, maximo - esq - status_w - folga, fm.horizontalAdvance)
            w = esq + fm.horizontalAdvance(curto) + status_w + folga
            linhas = []
            if compacto and alvo and self._chave(alvo) == self.aberto:
                linhas = self._linhas_abertas(alvo, agora)
            if deitado:
                resto = len(itens) - n
                reserva = 40 if resto > 1 else 0          # lugar para o "+N"
                if direita - w < reserva:
                    mais = f"+{resto}"
                    largura = fm.horizontalAdvance(mais) + 2 * folga
                    self._balao(p, QRectF(max(0.0, direita - largura), base_deitado - h, largura, h), mais, "",
                                "trabalhando", None, (folga, 0, h), [], agora, icone=False)
                    break
                caixa = QRectF(direita - w, base_deitado - h, w, h)
                direita -= w + 4
            else:
                caixa = QRectF(LARGURA - w - 6, base - h, w, h)
            if linhas:
                if alvo[0] == "sessao":                    # o título já abre os detalhes: no cabeçalho,
                    curto = sessoes.cortar(alvo[1].projeto, maximo - esq - status_w - folga,    # só o projeto
                                           fm.horizontalAdvance)
                else:                                      # aviso ou recado: o detalhe é a própria frase,
                    curto = linhas.pop(0)                  # que passa a ocupar o cabeçalho (sem repetir)
                w = esq + fm.horizontalAdvance(curto) + status_w + folga
                largo = min(LARGURA_BALAO, max([w] + [
                    (fmb if getattr(t, "estilo", "") == "titulo" else fm).horizontalAdvance(t) + 2 * folga
                    for t in linhas]))
                alto = h + (self._alturas(linhas, fm.height())[1] + 6 if linhas else 0)
                x = max(0.0, caixa.right() - largo)
                caixa = QRectF(x, caixa.bottom() - alto, largo, alto)
            pintura = (caixa, curto, status, cor, alvo, (esq, status_w, h), linhas)
            if deitado and compacto and alvo and self._chave(alvo) == self.aberto:
                aberto = pintura
            else:
                self._balao(p, *pintura, agora)
                if alvo:
                    self.baloes.append((caixa, alvo))
            if not deitado:
                base -= caixa.height() + 4
        if aberto:
            self._balao(p, *aberto, agora)
            self.baloes.insert(0, (aberto[0], aberto[4]))  # primeiro no clique também

    @staticmethod
    def _alturas(linhas, passo):
        """(y de cada linha abaixo do cabeçalho, altura total), com um respiro entre os blocos."""
        ys, y, anterior = [], 0, None
        for linha in linhas:
            estilo = getattr(linha, "estilo", None)       # texto solto (aviso, recado) não tem blocos
            if estilo != anterior:
                y += VAO
            ys.append(y)
            y += passo
            anterior = estilo
        return ys, y

    def _balao(self, p, caixa, texto, status, cor, alvo, medidas, linhas, agora, icone=True):
        """Pinta um balão: cabeçalho de uma linha e, se estiver aberto, as linhas de detalhe."""
        esq, status_w, h = medidas
        folga, icone_w = 9, 17
        fm = QFontMetrics(self.fonte)
        fundo = QColor(FUNDO_ESTADO.get(cor, FUNDO_ESTADO["trabalhando"]))
        if linhas or (alvo and self._chave(alvo) == self.aberto):    # aberto, mesmo com uma linha só
            fundo.setAlpha(255)
        p.setPen(QPen(fundo.darker(140), 1))
        p.setBrush(fundo)
        raio = 10 if linhas else h / 2
        p.drawRoundedRect(caixa, raio, raio)
        if icone and cor == "trabalhando":
            self._pontinhos(p, caixa.x() + folga + 1, caixa.y() + h / 2, agora)
        elif icone and cor in ICONE_ESTADO:
            p.setFont(self.fonte_negrito)
            p.setPen(COR_TEXTO_BALAO)
            p.drawText(QRectF(caixa.x() + folga - 2, caixa.y(), icone_w, h), Qt.AlignCenter, ICONE_ESTADO[cor])
        p.setFont(self.fonte)
        p.setPen(COR_TEXTO_APAGADO if cor == "trabalhando" else COR_TEXTO_BALAO)
        p.drawText(QRectF(caixa.x() + esq, caixa.y(), caixa.width(), h), Qt.AlignVCenter | Qt.AlignLeft, texto)
        largura = int(caixa.width()) - 2 * folga
        if linhas and alvo and alvo[0] == "sessao":       # risco fino separando o cabeçalho
            p.setPen(QPen(QColor(255, 255, 255, 60), 1))
            p.drawLine(QLineF(caixa.x() + folga, caixa.y() + h, caixa.right() - folga, caixa.y() + h))
        for linha, y in zip(linhas, self._alturas(linhas, fm.height())[0]):
            estilo = getattr(linha, "estilo", "corpo")
            fonte = self.fonte_negrito if estilo == "titulo" else self.fonte
            p.setFont(fonte)
            p.setPen(COR_RODAPE if estilo == "rodape" else COR_TEXTO_BALAO)
            p.drawText(QRectF(caixa.x() + folga, caixa.y() + h + y, largura, fm.height()),
                       Qt.AlignVCenter | Qt.AlignLeft,
                       sessoes.cortar(linha, largura, QFontMetrics(fonte).horizontalAdvance))
        if status:
            p.setFont(self.fonte_negrito)
            p.setPen(COR_PONTINHOS if cor == "trabalhando" else COR_TEXTO_BALAO)
            p.drawText(QRectF(caixa.right() - folga - status_w + 8, caixa.y(), status_w, h),
                       Qt.AlignVCenter | Qt.AlignLeft, status)
        if alvo and alvo[0] == "sessao":
            self._barra_contexto(p, caixa, self._uso_contexto(alvo[1]), min(h, caixa.height()) / 2)

    @staticmethod
    def _barra_contexto(p, caixa, uso, margem):
        """Barrinha na base do balão: quanto da janela de contexto a sessão já ocupa."""
        if not uso:
            return
        fracao = uso[1]
        cor = next(c for limite, c in COR_CONTEXTO if fracao >= limite)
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
            self.interacao, self.interacao_desde = tipo, self.mundo.agora()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self.area().contains(e.position()):
            if self.queda:                                # pegou no meio do tombo
                self.voo, self.queda = None, False
                self.timer_voo.stop()
            self._arrasto = e.globalPosition().toPoint() - self.pos()
            self._inicio, self._moveu = e.globalPosition().toPoint(), False

    def mouseMoveEvent(self, e):
        if self._arrasto is not None:
            atual = e.globalPosition().toPoint()
            if not self._moveu and (atual - self._inicio).manhattanLength() > 4:
                self._moveu, self.andando, self.embalo = True, False, ""
                self._interagir("arrastando")
            if self._moveu:
                self.move(atual - self._arrasto)
                agora = self.mundo.agora_do_mouse()       # as últimas posições dão a velocidade ao soltar
                self.amostras = [a for a in self.amostras if agora - a[0] < 0.1] + [(agora, atual.x(), atual.y())]
            return
        if self.recurso("compacto"):
            alvo = self._balao_em(e.position())
            if alvo:
                self.aberto = self._chave(alvo)
        if self.area().contains(e.position()):
            if self.hover_desde is None:
                self.hover_desde = self.mundo.agora()
        else:
            self._sair_do_mascote()

    def leaveEvent(self, _e):
        self.aberto = None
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
                agora = self.mundo.agora_do_mouse()
                recentes = [a for a in self.amostras if agora - a[0] < 0.1]
                self.amostras = []
                velocidade = rotina.velocidade_ao_soltar(recentes) if self.recurso("interacao") else None
                if velocidade:                            # soltou rápido: voa e quica até a barra
                    self._arremessar(*velocidade)
                    return
                self.settings.setValue("pos", self.pos())
                self.casa = self.pos()
                self._reiniciar_vazio()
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
            elif balao and not self.recurso("compacto"):  # recolhido abre no próprio balão
                QToolTip.showText(e.globalPos(), self._dica_do_balao(*balao), self)
            elif mini:
                QToolTip.showText(e.globalPos(), self._frase(mini, self.mundo.agora()), self)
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
        agora = self.mundo.agora()
        return "\n".join([self._frase(item, agora)]
                         + sessoes.detalhes(item, "", agora, self._uso_contexto(item)))

    # ---------------- janela, menu e bandeja ----------------

    def _posicionar(self):
        salvo = self.settings.value("pos")
        if isinstance(salvo, QPoint) and self.mundo.tela_em(salvo + QPoint(LARGURA - 40, ALTURA - 20),
                                                           padrao=False):
            self.move(salvo)
            return
        g = self.mundo.tela_em().availableGeometry()
        self.move(g.right() - LARGURA - 16, g.bottom() - ALTURA + 1)   # encostado na barra de tarefas

    def _mudar_recurso(self, chave, ligado):
        self.config["recursos"][chave] = ligado
        self.mundo.salvar_chave("recursos", dict(self.config["recursos"]))
        self.atualizar()

    def _mudar_onde(self, onde):
        self.config["onde"] = onde
        self.mundo.salvar_chave("onde", onde)
        self._reiniciar_vazio()
        self._ler_chao(self.mundo.agora())

    def _mudar_mini_onde(self, valor):
        self.config["mini_onde"] = valor
        self.mundo.salvar_chave("mini_onde", valor)
        self.update()

    def _vestir(self, chave, valor):
        self.config[chave] = valor
        self.mundo.salvar_chave(chave, valor)
        self.update()

    def _miniatura(self, roupa):
        imagem = QPixmap(16 * 3, 15 * 3)
        imagem.fill(Qt.transparent)
        p = QPainter(imagem)
        desenho.desenhar(p, 3, 0, 3, desenho.quadro(cenas.Contexto(t=4.0, roupa=roupa)), com_clones=False)
        p.end()
        return QIcon(imagem)

    def _menu_armario(self, submenu):
        atual = self.config["roupa"] if self.config["roupa"] in self.armario else ""

        def item(menu, chave, nome, roupa):
            acao = QAction(self._miniatura(roupa), nome + ("  ✓" if chave == atual else ""), menu)
            acao.triggered.connect(lambda _=False: self._vestir("roupa", chave))
            menu.addAction(acao)

        item(submenu, "", "Sem roupa", None)
        for grupo, titulo in roupas.GRUPOS.items():
            do_grupo = sorted(((r["nome"], c, r) for c, r in self.armario.items() if r["grupo"] == grupo),
                              key=lambda x: x[0])
            if not do_grupo:
                continue
            vestido = any(chave == atual for _, chave, _ in do_grupo)
            menu = submenu.addMenu(titulo + ("  ✓" if vestido else ""))
            for nome, chave, roupa in do_grupo:
                item(menu, chave, nome, roupa)
        submenu.addSeparator()
        manter = QAction("Manter chapéus automáticos", submenu, checkable=True,
                         checked=self.config["chapeus_automaticos"])
        manter.toggled.connect(lambda v: self._vestir("chapeus_automaticos", v))
        submenu.addAction(manter)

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
        self._menu_armario(menu.addMenu("Armário"))
        musica = menu.addMenu("Ouvir música com")
        for chave, nome in cenas.MUSICA_COM.items():
            atual = self.config["musica_com"]
            marcado = chave == (atual if atual in cenas.MUSICA_COM else "headset")
            acao = QAction(nome, musica, checkable=True, checked=marcado)
            acao.triggered.connect(lambda _=False, c=chave: self._vestir("musica_com", c))
            musica.addAction(acao)
        lugar = menu.addMenu("Onde ficar")
        for chave, nome in rotina.ONDE.items():
            acao = QAction(nome, lugar, checkable=True, checked=self.config["onde"] == chave)
            acao.triggered.connect(lambda _=False, c=chave: self._mudar_onde(c))
            lugar.addAction(acao)
        minis = menu.addMenu("Mini claudinhos")
        for chave, nome in MINI_ONDE.items():
            acao = QAction(nome, minis, checkable=True, checked=mini_onde(self.config) == chave)
            acao.triggered.connect(lambda _=False, c=chave: self._mudar_mini_onde(c))
            minis.addAction(acao)
        submenu = menu.addMenu("Recursos")
        for chave, nome in RECURSOS.items():
            acao = QAction(nome, submenu, checkable=True, checked=self.recurso(chave))
            acao.toggled.connect(lambda v, c=chave: self._mudar_recurso(c, v))
            submenu.addAction(acao)
        inicio = QAction("Iniciar com o Windows", menu, checkable=True,
                         checked=self.mundo.inicia_com_windows(APP_PY))
        inicio.toggled.connect(lambda v: self.mundo.definir_inicio_com_windows(v, APP_PY))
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
                self.titulos[sid] = (sessoes.titulo(transcript), self.mundo.agora())
            titulo = self.titulos.get(sid, ("", 0))[0]
            quando = datetime.fromtimestamp(item["ts"])
            dia = "" if quando.date() == self.mundo.hoje().date() else quando.strftime("%d/%m ")
            nome = f"{dia}{quando:%H:%M}  {item.get('projeto', '?')}" + (f" · {titulo}" if titulo else "")
            nome += f"  ({sessoes.duracao(sessoes.duracao_da_tarefa(item))})"
            projeto, cwd = str(item.get("projeto") or ""), str(item.get("cwd") or "")
            submenu.addAction(nome.replace("&", "&&"), lambda p=projeto, c=cwd: self.mundo.focar_vscode(p, c))

    def _criar_bandeja(self):
        if not self.mundo.bandeja_disponivel():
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
