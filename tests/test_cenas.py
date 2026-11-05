import cenas
import desenho
from cenas import Contexto as C

_APP = None          # o QGuiApplication precisa ficar vivo enquanto pinta


def test_ciclo_trabalhando_e_atencao():
    assert [cenas.cena(C("trabalhando", t, 0)) for t in (1, 7, 13)] == ["digitando", "monitor", "pensando"]
    assert [cenas.cena(C("atencao", t, 0)) for t in (1, 3, 6)] == ["pulando", "relogio", "desconjuntar"]
    assert cenas.cena(C("pronto", 99, 0)) == "acenando"


def test_cena_da_ferramenta_dura_8_s():
    for ferramenta, esperado in (("Bash", "terminal"), ("Grep", "detetive"), ("Write", "lapis"),
                                 ("WebFetch", "globo"), ("mcp__github__x", "antena"), ("Agent", "clones")):
        assert cenas.cena(C("trabalhando", 100, 99, ferramenta=ferramenta, ferramenta_ts=95)) == esperado
    assert cenas.cena(C("trabalhando", 100, 99, ferramenta="Bash", ferramenta_ts=80)) == "digitando"
    assert cenas.cena(C("trabalhando", 100, 99, subagente_ts=90)) == "clones"


def test_chaves_desligam_os_pacotes():
    sem = {k: False for k in ("ferramentas", "interacao", "extras", "ambiente")}
    assert cenas.cena(C("trabalhando", 100, 99, ferramenta="Bash", ferramenta_ts=95, recursos=sem)) == "digitando"
    assert cenas.cena(C(t=104, desde=103, interacao="carinho", recursos=sem)) == "respirando"
    assert cenas.cena(C("trabalhando", 100, 99, compactando_ts=95)) == "varrendo"
    assert cenas.cena(C("trabalhando", 100, 99, compactando_ts=95, recursos=sem)) == "digitando"
    assert cenas.enfeites(C(mes=12, recursos=sem), "x")["chapeu"] is None


def test_interacao_tem_prioridade_e_expira():
    assert cenas.cena(C("atencao", 10, 0, interacao="arrastando")) == "arrastado"
    assert cenas.cena(C(t=10.5, interacao="danca", interacao_desde=10)) == "dancando"
    assert cenas.cena(C(t=14, desde=13, interacao="danca", interacao_desde=10)) == "respirando"
    assert cenas.cena(C(t=10, andando=True)) == "andando"


def test_malabares_noite_e_natal():
    assert cenas.cena(C("trabalhando", 16 * 70 + 1, 16 * 70, n_trabalhando=3)) == "malabarismo"
    assert cenas.cena(C(t=1000, desde=1000 - 70, hora=23)) == "dormindo"      # à noite cochila com 60 s
    assert cenas.cena(C(t=1000 + 4, desde=1000 - 70, hora=15)) != "dormindo"
    assert cenas.enfeites(C(mes=12), "x")["chapeu"] == "gorro"
    assert cenas.enfeites(C(hora=23), "x")["chapeu"] == "touca"
    assert cenas.enfeites(C("trabalhando", duracao=700), "digitando")["suor"]
    assert cenas.enfeites(C("trabalhando", duracao=2000), "digitando")["olheiras"]


def test_toda_pose_tem_os_mesmos_campos_e_pinta_sem_erro():
    from PySide6.QtGui import QGuiApplication, QImage, QPainter
    global _APP
    _APP = QGuiApplication.instance() or QGuiApplication([])
    img = QImage(400, 300, QImage.Format_ARGB32)
    p = QPainter(img)
    campos = set(desenho.quadro(C()))
    for estado in ("ocioso", "trabalhando", "atencao", "pronto"):
        for ferramenta in ("", "Bash", "Read", "Edit", "WebSearch", "mcp__a__b", "Agent"):
            for t in range(0, 400, 13):
                for interacao in ("", "carinho", "arrastando", "danca", "cutucou", "soltou"):
                    ctx = C(estado, t + 0.3, 0, ferramenta=ferramenta, ferramenta_ts=t, n_trabalhando=t % 4,
                            duracao=t * 10, interacao=interacao, interacao_desde=t, hora=t % 24, mes=t % 12 + 1)
                    pose = desenho.quadro(ctx)
                    assert set(pose) == campos
                    desenho.desenhar(p, 150, 10, 6, pose)
    p.end()
