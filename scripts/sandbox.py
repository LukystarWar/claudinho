"""Sandbox do claudinho: o mascote de verdade numa tela de mentira, com hitboxes, cenas e relógio virtual.

    python scripts/sandbox.py                      abre a janela
    python scripts/sandbox.py --foto [ARQUIVO]     salva uma imagem da janela, sem abrir nada
                              [--cena dormindo] [--segundos 8]

Não lê nem grava nada seu: a config sai de `app.PADRAO`, os arquivos ficam numa pasta temporária e som,
Telegram, VS Code, atalho e início com o Windows só aparecem na lista de eventos.
"""

import argparse
import copy
import os
import shutil
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

from PySide6.QtCore import QElapsedTimer, QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication, QHBoxLayout, QScrollArea, QWidget  # noqa: E402

import app  # noqa: E402  (depois do sys.path)
from sandbox_mundo import AreaDeTrabalho, MundoFalso  # noqa: E402
from sandbox_painel import Painel  # noqa: E402
from sandbox_sessoes import SessoesFalsas  # noqa: E402
from sandbox_tela import Camadas, Repassador, TelaWidget  # noqa: E402

PASSO_MS = 16                 # o metrônomo de verdade que empurra o relógio virtual
MAIOR_PASSO_MS = 100          # janela parada (arrastando, menu aberto) não vira um salto no tempo
PAINEL_A_CADA_MS = 100        # números e eventos
LARGURA_PAINEL = 380


@dataclass
class Sandbox:
    mundo: MundoFalso
    area: AreaDeTrabalho
    mascote: app.Mascote
    tela: TelaWidget
    camadas: Camadas
    painel: Painel
    janela: QWidget
    sessoes: SessoesFalsas
    pasta: Path
    pasta_propria: bool = False                   # criada pelo montar: é apagada na saída

    def apagar_pasta(self):
        if not self.pasta_propria:
            return
        self.mascote.vigia.removePaths(self.mascote.vigia.directories())    # solta a pasta no Windows
        self.mascote.settings.sync()              # senão o QSettings recria o arquivo ao ser destruído
        shutil.rmtree(self.pasta, ignore_errors=True)


def config_do_sandbox():
    """Nunca lê o config.json: parte dos padrões do app."""
    config = copy.deepcopy(app.PADRAO)
    config.update(onde="vazio", som=True, telegram=False, rodapes={},
                  recursos={chave: True for chave in app.RECURSOS})
    return config


def montar(largura=1280, altura=720, barra=48, sincrono=False, metronomo=True, pasta=None, mostrar=True,
           inicio=None):
    """Monta a janela do sandbox. Precisa de um QApplication já criado."""
    pasta_propria = pasta is None
    pasta = Path(tempfile.mkdtemp(prefix="claudinho-sandbox-") if pasta_propria else pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    area = AreaDeTrabalho(largura, altura, barra)
    mundo = MundoFalso(area, pasta, sincrono, inicio)

    janela = QWidget()
    janela.setWindowTitle("claudinho: sandbox")
    linha = QHBoxLayout(janela)
    rolagem = QScrollArea()
    recipiente = QWidget()                        # a tela e as camadas são irmãs aqui dentro
    recipiente.setFixedSize(largura, altura)
    tela = TelaWidget(area, mundo, recipiente)
    mundo.widget = tela
    mascote = app.Mascote(config_do_sandbox(), mundo)
    posicao = mascote.pos()
    mascote.setParent(tela)                       # agora x(), y() e move() falam em px da tela de mentira
    mascote.move(posicao)
    camadas = Camadas(tela, mascote, mundo)
    mascote.installEventFilter(Repassador(mascote, tela))
    rolagem.setWidget(recipiente)
    linha.addWidget(rolagem, 1)
    sessoes = SessoesFalsas(pasta / "sessoes", mundo.agora)
    painel = Painel(mascote, mundo, sessoes, tela, camadas)
    lateral = QScrollArea()
    lateral.setWidgetResizable(True)
    lateral.setFixedWidth(LARGURA_PAINEL)
    lateral.setWidget(painel)
    linha.addWidget(lateral)
    sandbox = Sandbox(mundo, area, mascote, tela, camadas, painel, janela, sessoes, pasta, pasta_propria)
    janela.resize(largura + LARGURA_PAINEL + 40, altura + 24)

    if metronomo:
        relogio = QElapsedTimer()
        relogio.start()

        def passo():
            mundo.passo_real(min(MAIOR_PASSO_MS, relogio.restart()))
            camadas.update()

        QTimer(janela, timeout=passo).start(PASSO_MS)
        QTimer(janela, timeout=painel.atualizar).start(PAINEL_A_CADA_MS)
    if mostrar:
        janela.show()
        mascote.show()
    if pasta_propria:
        QApplication.instance().aboutToQuit.connect(sandbox.apagar_pasta)
    return sandbox


def demonstrar(s):
    """Um pouco de tudo na tela: uma janela, um texto, três sessões e os minis à mostra."""
    janela = s.area.novo("janela", 80, 120)
    janela.w, janela.h, janela.titulo = 520, 360, "Bloco de Notas"
    texto = s.area.novo("texto", 700, 380)
    texto.w, texto.h = 260, 120
    s.sessoes.definir("trabalhando", 3, "Read")
    s.mascote._mudar_mini_onde("sempre")
    s.tela.update()


def preparar_foto():
    """Antes do QApplication: desenha sem abrir janela, achando as fontes do Windows (sem elas o texto sai
    como quadradinhos)."""
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    os.environ.setdefault("QT_QPA_FONTDIR", os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts"))


def main(argv=None):
    leitor = argparse.ArgumentParser(description="Sandbox de hitboxes e cenas do claudinho.")
    leitor.add_argument("--foto", nargs="?", const="", metavar="ARQUIVO",
                        help="salva uma imagem da janela depois da cena de demonstração e sai")
    leitor.add_argument("--segundos", type=float, default=8, help="tempo virtual antes da foto (padrão: 8)")
    leitor.add_argument("--cena", default="", help="força uma cena (ex.: dormindo)")
    args = leitor.parse_args(argv)
    foto = args.foto is not None
    if foto:
        preparar_foto()
    qt = QApplication.instance() or QApplication(sys.argv[:1])
    s = montar(sincrono=foto, metronomo=not foto)
    s.mascote.cena_forcada = args.cena
    if not foto:
        return qt.exec()
    destino = Path(args.foto or Path(tempfile.gettempdir()) / "claudinho-sandbox"
                   / (f"sandbox-{args.cena}.png" if args.cena else "sandbox.png"))
    demonstrar(s)
    s.mundo.avancar(args.segundos)
    s.camadas.update()
    s.painel.atualizar()
    QApplication.processEvents()
    destino.parent.mkdir(parents=True, exist_ok=True)
    salvou = s.janela.grab().save(str(destino))
    s.apagar_pasta()                              # sem exec(), o aboutToQuit não dispara
    s.janela.close()
    print(destino if salvou else f"não consegui salvar {destino}")
    return 0 if salvou else 1


if __name__ == "__main__":
    sys.exit(main())
