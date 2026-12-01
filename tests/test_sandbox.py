"""Sandbox: área de trabalho de mentira, relógio virtual, sessões, tela, hitboxes e isolamento."""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent, QPoint, QPointF, QRectF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication, QMenu

import app
import avisos
import desenho
import hook
import mundo
import sandbox
import sandbox_painel
import sessoes
from sandbox_mundo import AreaDeTrabalho, MundoFalso
from sandbox_sessoes import SessoesFalsas
from sandbox_tela import CAMADAS, TelaWidget

APP = QApplication.instance() or QApplication([])


def test_timers_falsos_andam_no_tempo_virtual(tmp_path):
    m = MundoFalso(AreaDeTrabalho(), tmp_path)
    batidas = []
    m.timer(None, 80, lambda: batidas.append(m.agora()))
    voo = m.timer(None, 16, lambda: None, ligado=False)
    t0 = m.t
    m.avancar(1.0)
    assert len(batidas) == 12 and batidas[0] == pytest.approx(t0 + 0.08, abs=1e-6) and not voo.isActive()
    m.pausado = True
    m.passo_real(500)
    assert len(batidas) == 12 and m.t == t0 + 1.0
    m.pausado, m.velocidade = False, 0.25
    m.passo_real(320)
    assert len(batidas) == 13


def test_hoje_com_hora_dia_e_mes_trocados(tmp_path):
    m = MundoFalso(AreaDeTrabalho(), tmp_path)
    m.hora, m.dia, m.mes = 23, 31, 2
    h = m.hoje()
    assert (h.hour, h.month) == (23, 2) and h.day in (28, 29)
    m.hora, m.dia, m.mes = None, None, 2              # só o mês: o dia de hoje pode não existir nele
    m.t = 1795964400.0                                # 29/11/2026
    assert (m.hoje().month, m.hoje().day) == (2, 28)


def test_area_janelas_frente_e_maximizar():
    a = AreaDeTrabalho()
    j1, t1, j2 = a.novo("janela"), a.novo("texto"), a.novo("janela")
    j2.x, j2.y = j1.x + 10, j1.y + 10
    assert a.janela_no_ponto(j1.x + 50, j1.y + 50)[1] == (j2.x, j2.y, j2.x + j2.w, j2.y + j2.h)
    assert a.janela_no_ponto(t1.x + 5, t1.y + 5) == ("notepad.exe", (j2.x, j2.y, j2.x + j2.w, j2.y + j2.h))
    assert a.janela_no_ponto(5, 5) == ("", None)                    # texto não é janela; fundo não tem
    a.trazer_para_frente(j1)
    assert a.frente == j1.id and a.janela_da_frente() == (j1.x, j1.y, j1.x + j1.w, j1.y + j1.h)
    j1.maximizada = True
    assert a.janela_da_frente() is None and a.retangulo(j1) == a.util()
    a.frente = "barra"
    assert a.frente_neutra() and a.janela_da_frente() is None
    a.frente = j2.id
    a.remover(j2)
    assert a.frente is None


def test_sessoes_falsas_pelo_hook(tmp_path):
    relogio = [1000.0]
    s = SessoesFalsas(tmp_path / "sessoes", lambda: relogio[0])
    s.definir("trabalhando", 3, "Read")
    lista = sessoes.ler_sessoes(tmp_path / "sessoes", 1000.0)
    assert len(lista) == 3 and lista[0].id == "sandbox-0" and lista[0].ferramenta == "Read"
    assert sessoes.estado_geral(lista, set()) == "trabalhando"
    relogio[0] = 1001.0
    s.definir("atencao", 1)
    lista = sessoes.ler_sessoes(tmp_path / "sessoes", 1001.0)
    assert len(lista) == 1 and sessoes.estado_geral(lista, set()) == "atencao"
    s.reagir("commit")
    assert sessoes.ler_sessoes(tmp_path / "sessoes", 1001.0)[0].reacao == "commit"
    assert sessoes.ler_sessoes(tmp_path / "sessoes", 1001.0)[0].estado == "atencao"    # a reação não muda o estado
    s.subagente()
    assert sessoes.ler_sessoes(tmp_path / "sessoes", 1001.0)[0].subagente_ts == 1001.0
    s.definir("ocioso")
    assert not sessoes.ler_sessoes(tmp_path / "sessoes", 1001.0)


def mouse(widget, tipo, ponto, botao=Qt.LeftButton, botoes=Qt.LeftButton):
    """Um evento de mouse entregue ao widget, com a posição em px dele."""
    local = QPointF(ponto)
    glob = QPointF(widget.mapToGlobal(ponto))
    QApplication.sendEvent(widget, QMouseEvent(tipo, local, glob, botao, botoes, Qt.NoModifier))


def clicar(widget, x, y, ate=None):
    mouse(widget, QEvent.MouseButtonPress, QPoint(x, y))
    fim = QPoint(x, y)
    if ate:
        fim = QPoint(*ate)
        mouse(widget, QEvent.MouseMove, fim, Qt.NoButton)
    mouse(widget, QEvent.MouseButtonRelease, fim, botoes=Qt.NoButton)


@pytest.fixture
def area():
    return AreaDeTrabalho()


@pytest.fixture
def tela(area, tmp_path):
    widget = TelaWidget(area, MundoFalso(area, tmp_path))
    widget.show()
    yield widget
    widget.close()


def test_tela_arrasta_redimensiona_fecha_e_maximiza(area, tela):
    j = area.novo("janela")
    clicar(tela, j.x + 60, j.y + 10, ate=(j.x + 160, j.y + 60))     # título
    assert (j.x, j.y) == (80 + 100, 80 + 50) and area.frente == j.id
    clicar(tela, j.x + j.w - 4, j.y + j.h - 4, ate=(j.x + j.w + 36, j.y + j.h + 16))   # alça
    assert (j.w, j.h) == (520, 340)
    clicar(tela, j.x + j.w - 42, j.y + 10)                          # □
    assert j.maximizada and area.retangulo(j) == area.util()
    clicar(tela, area.util().width() - 10, 10)                      # X da maximizada
    assert j not in area.blocos and area.frente is None


def test_texto_nao_vira_frente_e_barra_e_neutra(area, tela):
    t = area.novo("texto")
    clicar(tela, t.x + 20, t.y + 40)
    assert area.frente is None
    clicar(tela, 10, area.altura - 10)
    assert area.frente_neutra()


def test_texto_arrasta_redimensiona_com_minimo_e_fecha(area, tela):
    t = area.novo("texto")
    clicar(tela, t.x + 20, t.y + 40, ate=(t.x + 50, t.y + 50))
    assert (t.x, t.y) == (230, 210)
    clicar(tela, t.x + t.w - 4, t.y + t.h - 4, ate=(0, 0))          # alça: não passa do mínimo
    assert (t.w, t.h) == (60, 30)
    clicar(tela, t.x + t.w - 5, t.y + 5)                            # X pequeno
    assert t not in area.blocos


def test_tela_pinta_fundo_liso_e_barra(area, tela):
    foto = tela.grab().toImage()
    assert foto.pixelColor(10, 10).name() == foto.pixelColor(1200, 600).name() == "#3a6ea5"
    assert foto.pixelColor(10, area.altura - 10).name() == "#202020"


# ---------------- o sandbox montado, com o Mascote de verdade ----------------

@pytest.fixture
def montar(tmp_path):
    """Monta o sandbox (análise na mesma thread, sem metrônomo) e fecha tudo no fim do teste."""
    montados = []

    def criar(**opcoes):
        s = sandbox.montar(sincrono=True, metronomo=False, pasta=tmp_path / f"s{len(montados)}", **opcoes)
        montados.append(s)
        return s

    yield criar
    for s in montados:
        s.mascote.vigia.removePaths(s.mascote.vigia.directories())
        s.janela.close()
        s.janela.deleteLater()
    APP.processEvents()


def test_sandbox_nao_toca_no_usuario(monkeypatch, tmp_path):
    def proibido(*_a, **_k):
        raise AssertionError("o sandbox tocou no mundo real")
    for nome in ("tocar", "telegram", "focar_vscode", "registrar_atalho", "manter_no_topo", "buscar_clima",
                 "inicia_com_windows", "definir_inicio_com_windows", "ocioso_segundos", "tela_cheia",
                 "janela_no_ponto", "janela_da_frente", "frente_neutra", "spotify_tocando"):
        monkeypatch.setattr(avisos, nome, proibido)
    for alvo, nome in ((app, "salvar_chave"), (app, "carregar_config"), (app, "QLockFile"),
                       (app, "QSystemTrayIcon"), (hook, "pasta_dados"), (mundo, "QSettings")):
        monkeypatch.setattr(alvo, nome, proibido)
    config_antes = app.ARQUIVO_CONFIG.read_bytes() if app.ARQUIVO_CONFIG.exists() else None
    s = sandbox.montar(sincrono=True, metronomo=False, pasta=tmp_path)
    m = s.mascote
    m.config.update(telegram=True, telegram_script="nao-existe.py")
    s.sessoes.definir("trabalhando", 2, "Bash")
    s.mundo.avancar(1.5)
    s.sessoes.definir("pronto", 1)
    s.mundo.avancar(1.5)
    s.mundo.ocioso = 3600
    s.sessoes.definir("atencao", 1)
    s.mundo.avancar(1.5)
    m._mudar_onde("dentro")
    m._mudar_recurso("andar", False)
    m._mudar_mini_onde("sempre")
    m._preencher_menu(QMenu())
    m.abrir(m.sessoes[0])
    s.mundo.avancar(1.0)
    tipos = {e[1] for e in s.mundo.eventos}
    assert {"som", "telegram", "vscode", "salvar_chave", "atalho", "manter_no_topo",
            "inicio_com_windows"} <= tipos
    assert s.mundo.config_gravada["onde"] == "dentro"
    assert Path(m.pasta).is_relative_to(tmp_path)
    assert Path(m.settings.fileName()).is_relative_to(tmp_path)
    assert m.bandeja is None and m.atalho_ok is False
    assert (app.ARQUIVO_CONFIG.read_bytes() if app.ARQUIVO_CONFIG.exists() else None) == config_antes
    s.janela.close()


# O vai e vem é horizontal (x do lugar escolhido), não de altura: no fundo liso, sair 100 px de lado sai mais
# barato que subir. A cena é "pensando" e o relógio começa num instante fixo, porque o resultado depende da
# fase da animação na hora de cada foto.
INICIO_FIXO = 1795964400.0                                   # 29/11/2026, fase fixa do relógio virtual


def simular(s, cena="pensando", segundos=30.0):
    s.mascote.cena_forcada = cena                            # tela lisa, sem blocos, onde vazio
    lugares, ys = [], set()
    for _ in range(int(segundos / 0.08)):
        s.mundo.avancar(0.08)
        lugar = (s.mascote.x_vazio, s.mascote.subida)
        if not lugares or lugares[-1] != lugar:
            lugares.append(lugar)
        ys.add(s.mascote.y())
    return lugares, ys


def test_relogio_virtual_comeca_no_instante_pedido(montar):
    s = montar(inicio=INICIO_FIXO)
    assert s.mundo.t == INICIO_FIXO and s.mundo.hoje().year == 2026


def test_sandbox_sem_vai_e_vem_pensando_no_vazio(montar):
    s = montar(inicio=INICIO_FIXO)
    lugares, ys = simular(s)
    assert len(s.mundo.tela.fotos) >= 10                     # fotografou de verdade
    assert lugares == [(None, 0)] and len(ys) == 1
    assert s.mascote.diagnostico["livre"] and s.mascote.diagnostico["decisao"] == "ficar"


def test_sandbox_reproduz_o_vai_e_vem_sem_a_caixa_pintada(montar, monkeypatch):
    monkeypatch.setattr(desenho, "caixa_pintada", lambda *a, **k: QRectF())   # como era antes da correção
    s = montar(inicio=INICIO_FIXO)
    lugares, _ys = simular(s)
    assert len(lugares) >= 3                                 # se mudou pelo menos duas vezes
    assert len({x for x, _ in lugares}) >= 2                 # de um lado para o outro


def demonstrado(s):
    sandbox.demonstrar(s)
    s.mundo.avancar(3)
    return s


def test_camadas_nao_entram_na_foto(montar):
    s = demonstrado(montar())
    s.camadas.ligadas = {c.chave for c in CAMADAS}
    s.camadas.update()
    APP.processEvents()
    foto_com = s.mundo.tela.grabWindow(0, 0, 0, 1280, 720).toImage()
    desenho_com = s.camadas.grab().toImage()
    s.camadas.ligadas = set()
    s.camadas.update()
    APP.processEvents()
    foto_sem = s.mundo.tela.grabWindow(0, 0, 0, 1280, 720).toImage()
    desenho_sem = s.camadas.grab().toImage()
    assert foto_com == foto_sem                              # a foto do app não vê as hitboxes
    assert desenho_com != desenho_sem                        # e elas desenham de fato quando ligadas
    assert s.camadas.parent() is not s.tela


def test_camadas_dao_os_retangulos_certos(montar):
    s = demonstrado(montar())
    r = {c.chave: c.retangulos(s.mascote, s.mundo) for c in CAMADAS}
    assert r["clique_mascote"] == [s.mascote.area().translated(QPointF(s.mascote.pos()))]
    assert len(r["clique_baloes"]) >= 1 and len(r["clique_minis"]) == 2
    assert r["ignorado"] and r["faixas"] and r["pegada"] and r["pintado"]
    assert any(q.height() == 0 and q.y() == s.mascote.chao_y for q in r["chao"])
    s.mascote.x_vazio, s.mascote.x_barra = 100, 200
    escolhido = {c.chave: c for c in CAMADAS}["escolhido"].retangulos(s.mascote, s.mundo)
    w, _h = s.mascote._pegada()
    assert [q.x() for q in escolhido] == [100 + app.LARGURA - w, 200 + app.LARGURA - w]


def test_mascote_continua_widget_comum(montar):
    s = montar()
    s.mascote._mudar_onde("dentro")
    s.mundo.avancar(1.0)
    assert s.mascote.modo == "dentro" and not s.mascote.isWindow()
    assert not s.mascote.testAttribute(Qt.WA_NativeWindow)
    assert "manter_no_topo" in {e[1] for e in s.mundo.eventos}


def no_ponto(widget, tipo, glob, botao=Qt.LeftButton, botoes=Qt.LeftButton):
    """Como o `mouse`, mas com a posição na tela: o mascote anda debaixo do ponteiro."""
    local = QPointF(widget.mapFromGlobal(glob))
    QApplication.sendEvent(widget, QMouseEvent(tipo, local, QPointF(glob), botao, botoes, Qt.NoModifier))


def test_arremesso_com_mouse_funciona_pausado(montar):
    s = montar()
    s.mundo.avancar(0.5)
    s.mundo.pausado = True                                   # relógio virtual parado
    m = s.mascote
    inicio = m.mapToGlobal(m.area().center().toPoint())
    no_ponto(m, QEvent.MouseButtonPress, inicio)
    for i in range(1, 7):
        time.sleep(0.01)
        no_ponto(m, QEvent.MouseMove, inicio + QPoint(-40 * i, 0), Qt.NoButton)
    no_ponto(m, QEvent.MouseButtonRelease, inicio + QPoint(-240, 0), botoes=Qt.NoButton)
    assert m.voo is not None                     # com amostras no relógio virtual, dt = 0: não voaria


def test_clique_em_pixel_transparente_vai_para_a_tela(montar):
    s = montar()
    s.mundo.avancar(0.5)
    m = s.mascote
    j = s.area.novo("janela", m.x() + 5, m.y() + 5)          # o título fica sob o canto transparente
    clique = QPoint(10, 15)
    mouse(m, QEvent.MouseButtonPress, clique)
    assert s.tela.arrasto is not None and s.tela.arrasto[0] is j and m._arrasto is None
    mouse(m, QEvent.MouseMove, clique + QPoint(7, 3), Qt.NoButton)
    assert (j.x, j.y) == (m.x() + 12, m.y() + 8)             # o arrasto segue pela tela
    mouse(m, QEvent.MouseButtonRelease, clique + QPoint(7, 3), botoes=Qt.NoButton)
    assert s.tela.arrasto is None
    corpo = m.area().center().toPoint()
    mouse(m, QEvent.MouseButtonPress, corpo)
    assert m._arrasto is not None and s.tela.arrasto is None
    mouse(m, QEvent.MouseButtonRelease, corpo, botoes=Qt.NoButton)


def test_foto_pelo_comando_grava_a_imagem_e_apaga_a_pasta(tmp_path, monkeypatch):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    destino = tmp_path / "saida" / "foto.png"
    assert sandbox.main(["--foto", str(destino), "--segundos", "2", "--cena", "dormindo"]) == 0
    assert destino.stat().st_size > 10_000
    assert not list(tmp_path.glob("claudinho-sandbox-*"))


# ---------------- painel ----------------

def test_painel_muda_o_mascote(montar):
    s = montar()
    p, m = s.painel, s.mascote
    p.estado.setCurrentIndex(p.estado.findData("trabalhando"))
    s.mundo.avancar(1.5)
    assert m.estado == "trabalhando"
    p.recursos["andar"].setChecked(False)
    assert m.config["recursos"]["andar"] is False and s.mundo.config_gravada["recursos"]["andar"] is False
    p.cena.setCurrentIndex(p.cena.findData("dormindo"))
    assert m.cena_forcada == "dormindo"
    p.onde.setCurrentIndex(p.onde.findData("topo"))
    assert m.config["onde"] == "topo"
    p.camadas["ignorado"].setChecked(False)
    assert "ignorado" not in s.camadas.ligadas
    p.pausar.setChecked(True)
    t0 = s.mundo.t
    s.mundo.passo_real(500)
    assert s.mundo.t == t0
    p.avancar.click()
    assert s.mundo.t == pytest.approx(t0 + 0.08, abs=1e-6)     # relógio na casa de 1,8e9: nada de 1e-9
    p.atualizar()
    assert "decisão:" in p.numeros.text() and p.eventos.count() > 0
    assert "dormindo" in sandbox_painel.cenas_conhecidas()


def test_painel_controles_de_sessoes_tempo_e_tela(montar):
    s = montar()
    p = s.painel
    assert not p.avancar.isEnabled() and p.velocidade.currentData() == 1.0
    p.velocidade.setCurrentIndex(p.velocidade.findData(0.1))
    assert s.mundo.velocidade == 0.1
    p.estado.setCurrentIndex(p.estado.findData("trabalhando"))
    p.n_sessoes.setValue(3)
    p.ferramenta.setCurrentIndex(p.ferramenta.findData("Bash"))
    s.mundo.avancar(1.5)
    assert len(s.mascote.sessoes) == 3 and s.mascote.sessoes[0].ferramenta == "Bash"
    p.reacao.setCurrentIndex(p.reacao.findData("commit"))
    p.botao_reacao.click()
    p.botao_subagente.click()
    s.mundo.avancar(1.5)
    assert s.mascote.sessoes[0].reacao == "commit" and s.mascote.sessoes[0].subagente_ts > 0
    p.novo_texto.click()
    p.nova_janela.click()
    assert [b.tipo for b in s.area.blocos] == ["texto", "janela"]


def test_painel_acompanha_o_que_mudou_por_fora(montar):
    s = montar()
    s.mascote.cena_forcada = "dormindo"                     # como o --cena e o menu do próprio mascote
    s.mascote._mudar_mini_onde("sempre")
    s.mascote._mudar_onde("rodape")
    s.mascote._mudar_recurso("clima", False)
    gravado = dict(s.mundo.config_gravada)
    s.mundo.config_gravada.clear()
    s.painel.atualizar()
    p = s.painel
    assert (p.cena.currentData(), p.mini_onde.currentData(), p.onde.currentData()) == (
        "dormindo", "sempre", "rodape")
    assert not p.recursos["clima"].isChecked() and gravado
    assert not s.mundo.config_gravada                        # acompanhar não é mudar


def test_toda_cena_do_combo_pinta_no_mascote(montar, capfd):
    s = montar()
    p = s.painel
    for i in range(p.cena.count()):
        p.cena.setCurrentIndex(i)
        s.mundo.avancar(0.16)
        s.mascote.grab()
        if p.cena.currentData():
            assert s.mascote.pose["cena"] == p.cena.currentData()
    assert "Traceback" not in capfd.readouterr().err


def test_foto_tem_letras_de_verdade_e_nao_quadradinhos(tmp_path):
    """No offscreen sem fontes todo caractere vira o mesmo quadrado: "iiii" fica tão largo quanto "WWWW"."""
    scripts = Path(__file__).resolve().parent.parent / "scripts"
    codigo = "; ".join((
        "import sys, tempfile", "sys.path.insert(0, sys.argv[1])", "import sandbox",
        "tempfile.tempdir = sys.argv[2]", "sandbox.preparar_foto()",
        "from PySide6.QtWidgets import QApplication", "qt = QApplication([])",
        "sandbox.main(['--foto', sys.argv[2] + '/f.png', '--segundos', '0.5'])",
        "from PySide6.QtGui import QFont, QFontMetrics", "m = QFontMetrics(QFont('Segoe UI', 9))",
        "print(m.horizontalAdvance('iiii'), m.horizontalAdvance('WWWW'))"))
    ambiente = {k: v for k, v in os.environ.items() if not k.startswith("QT_QPA")}
    saida = subprocess.run([sys.executable, "-c", codigo, str(scripts), str(tmp_path)], env=ambiente,
                           capture_output=True, text=True, timeout=60)
    assert saida.returncode == 0, saida.stderr
    fino, largo = map(int, saida.stdout.split()[-2:])
    assert 0 < fino < largo


def test_painel_mostra_as_sessoes_da_demonstracao(montar):
    s = demonstrado(montar())
    s.painel.atualizar()
    p = s.painel
    assert (p.estado.currentData(), p.n_sessoes.value(), p.ferramenta.currentData()) == ("trabalhando", 3, "Read")
