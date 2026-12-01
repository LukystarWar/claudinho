import cenas
import desenho
from cenas import Contexto as C


def test_cena_forcada_vence_tudo():
    assert cenas.cena(C(t=10, cena_forcada="dormindo")) == "dormindo"
    assert cenas.cena(C(t=10, interacao="arrastando", cena_forcada="detetive")) == "detetive"
    assert desenho.quadro(C(t=10, cena_forcada="dormindo"))["cena"] == "dormindo"
    assert cenas.cena(C(t=10)) != "dormindo"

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


def test_impulso_e_pouso_sao_do_movimento():
    assert cenas.cena(C(t=10, saltando=True, impulso=True)) == "impulso"
    assert cenas.cena(C(t=10, saltando=True)) == "saltando"
    assert cenas.cena(C(t=10.3, pouso_ts=10)) == "pousando"
    assert cenas.cena(C(t=10.7, desde=0, pouso_ts=10)) != "pousando"
    sem = {"movimento": False, "interacao": False}
    assert cenas.cena(C(t=10.3, pouso_ts=10, recursos=sem)) != "pousando"   # não depende de interacao
    assert cenas.cena(C(t=10.3, pouso_ts=10, recursos={"interacao": False})) == "pousando"
    assert cenas.cena(C(t=10, saltando=True, impulso=True, recursos=sem)) == "saltando"


def test_efeito_vivo_pausa_as_fotos():
    from types import SimpleNamespace

    import efeitos
    from movimento import Movimento
    nuvens = [(10.0, 500, 900, "pouso", 0)]
    assert efeitos.poeira_viva(nuvens, 10.2)
    assert not efeitos.poeira_viva(nuvens, 10.5)
    assert not efeitos.poeira_viva([], 10.0)
    vivo = lambda **m: Movimento._efeito_vivo(SimpleNamespace(**{"poeiras": [], "voo": None, "pulo": None, **m}), 10.2)
    assert not vivo()
    assert not vivo(pulo=(10, 0, 100, "salto"))
    assert vivo(poeiras=nuvens)
    assert vivo(voo=object())
    assert vivo(pulo=(10, 0, 400, "paraquedas"))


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
                            duracao=t * 10, interacao=interacao, interacao_desde=t, hora=t % 24, mes=t % 12 + 1,
                            pode_sentar=t % 2 == 0)
                    pose = desenho.quadro(ctx)
                    assert set(pose) == campos
                    desenho.desenhar(p, 150, 10, 6, pose)
    p.end()


def test_freada_vem_antes_de_andar_e_e_do_movimento():
    assert cenas.cena(C(t=1, freando=True, andando=True)) == "freando"
    assert cenas.cena(C(t=1, freando=True, andando=True, recursos={"movimento": False})) == "andando"


def test_freada_arregala_so_no_comeco():
    cedo = desenho.quadro(C(t=10.1, freando=True, freada_ts=10, direcao=1))
    tarde = desenho.quadro(C(t=10.3, freando=True, freada_ts=10, direcao=1))
    assert cedo["olhos"] == "arregalado" and tarde["olhos"] == "aberto"
    assert cedo["inclinar"] == -0.75 and cedo["olhar"] == (1, 0) and cedo["pernas"] == "freia"


def test_senta_depois_de_40_s_e_so_ocioso():
    ok = dict(pode_sentar=True)
    assert cenas.cena(C(t=10 + 45, desde=10, **ok)) in ("sentado",) + tuple(cenas.SENTA_EM)
    assert cenas.enfeites(C(t=55, desde=10, **ok), "respirando")["sentado"]
    assert not cenas.enfeites(C(t=30, desde=10, **ok), "respirando")["sentado"]      # cedo
    assert not cenas.enfeites(C(t=55, desde=10), "respirando")["sentado"]            # na barra ou espiando
    assert not cenas.enfeites(C("trabalhando", 55, 10, **ok), "digitando")["sentado"]
    assert not cenas.enfeites(C(t=55, desde=10, recursos={"movimento": False}, **ok), "respirando")["sentado"]


def test_sentado_e_o_recheio_do_ocioso():
    recheio = [C(t=t + 0.5, desde=t - 60, pode_sentar=True) for t in range(900, 1000)]
    nomes = [cenas.cena(c) for c in recheio]
    assert "sentado" in nomes
    assert "sentado" not in [cenas.cena(C(t=t + 0.5, desde=t - 60)) for t in range(900, 1000)]


def test_sentado_nao_passa_da_linha_do_chao():
    global _APP
    from PySide6.QtGui import QGuiApplication
    _APP = QGuiApplication.instance() or QGuiApplication([])
    pose = desenho.quadro(C(t=55, desde=10, pode_sentar=True))
    assert pose["sentado"] and pose["dy"] == 1 and pose["pernas"] == "sentado"
    caixa = desenho.caixa_pintada(pose, 100, 100, 6, 300, 300)
    assert caixa.bottom() <= 100 + (desenho.FOLGA + 9) * 6


def test_paraquedas_e_do_movimento():
    assert cenas.cena(C(t=1, paraquedas=True, saltando=True)) == "paraquedas"
    assert cenas.cena(C(t=1, paraquedas=True, saltando=True, recursos={"movimento": False})) == "saltando"


def test_paraquedas_segura_o_guarda_chuva_sem_chapeu_e_sem_pingos():
    pose = desenho.quadro(C(t=1, paraquedas=True, mes=12))
    assert pose["props"] == ["guarda_chuva", "cordas"] and pose["chapeu"] is None
    assert pose["braco_esq"] == "esq_cima" and pose["braco_dir"] == "dir_cima" and pose["pernas"] == "balanca"
    pintados = []
    desenho._guarda_chuva(lambda col, lin, cor: pintados.append((col, lin, cor.name())), 1.0, cordas=True)
    assert not any(cor == desenho.CHUVA.name() and col < 0 for col, _, cor in pintados)
    assert {(0, -2), (13, -2), (0, 0), (13, 0)} <= {(col, lin) for col, lin, _ in pintados}


def test_queda_vem_antes_de_tudo_menos_da_interacao():
    assert cenas.cena(C(t=1, caindo=True)) == "caindo"
    assert cenas.cena(C(t=1, caindo=True, paraquedas=True)) == "caindo"
    assert cenas.cena(C(t=1, caindo=True, interacao="arrastando")) == "arrastado"
    assert cenas.cena(C(t=1, caindo=True, recursos={"movimento": False})) != "caindo"
    pose = desenho.quadro(C(t=1, caindo=True))
    assert pose["olhos"] == "arregalado" and pose["pernas"] == "balanca"
    assert pose["braco_esq"] != desenho.quadro(C(t=1.125, caindo=True))["braco_esq"]


def pintar(x, y, px, pose, **opcoes):
    global _APP
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QGuiApplication, QImage, QPainter
    _APP = QGuiApplication.instance() or QGuiApplication([])
    img = QImage(320, 120, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    desenho.desenhar(p, x, y, px, pose, **opcoes)
    p.end()
    return img


def pintados(img, ate_x):
    return sum(1 for x in range(int(ate_x)) for y in range(img.height()) if img.pixelColor(x, y).alpha())


def test_mini_nao_desenha_clones():
    pose = desenho.quadro(C("trabalhando", 100, 99, ferramenta="Agent", ferramenta_ts=99))
    assert pose["cena"] == "clones"
    assert pintados(pintar(200, 10, 3, pose, com_clones=False), 197) == 0     # nada à esquerda da coluna -1
    assert pintados(pintar(200, 10, 3, pose), 197) > 0


def test_clones_sao_dois_claudinhos_de_verdade():
    pose = desenho.quadro(C("trabalhando", 100, 99, ferramenta="Agent", ferramenta_ts=99))
    img = pintar(200, 10, 6, pose)
    for x, y, w, h in desenho.caixas_dos_clones(200, 10, 6):
        corpo = img.pixelColor(int(x + 2.5 * 3), int(y + (desenho.FOLGA + 0.5) * 3))
        assert corpo == desenho.LARANJA                       # corpo inteiro, em pixels de grade do mini
        assert y + h == 10 + (desenho.FOLGA + desenho.LINHAS) * 6     # pés no mesmo chão


def test_clone_que_nao_cabe_na_janela_nao_e_pintado():
    pose = desenho.quadro(C("trabalhando", 100, 99, ferramenta="Agent", ferramenta_ts=99))
    (x1, *_), (x2, *_) = desenho.caixas_dos_clones(60, 10, 6)
    assert x1 >= 0 > x2
    img = pintar(60, 10, 6, pose)
    assert pintados(img, x1) == 0


def test_caixas_dos_clones_nao_se_sobrepoem_e_ficam_a_esquerda():
    caixas = desenho.caixas_dos_clones(328, 0, 6)
    (x1, _, w1, _), (x2, _, w2, _) = caixas
    assert x1 + w1 <= 328 - 4 and x2 + w2 + 12 <= x1 + 1e-9 and w1 == 14 * 3


def test_sessoes_dividem_a_fila_com_os_clones():
    sem = desenho.caixas_das_sessoes(328, 0, 6, 3, com_clones=False)
    assert [c[0] + c[2] for c in sem] == [328 - 66 - 4 - i * 54 for i in range(3)]
    com = desenho.caixas_das_sessoes(328, 0, 6, 3, com_clones=True)
    assert com[0][0] + com[0][2] + 12 <= desenho.caixas_dos_clones(328, 0, 6)[1][0] + 1e-9


def test_mini_onde_aceita_so_valores_conhecidos():
    import app
    assert app.mini_onde({"mini_onde": "sempre"}) == "sempre"
    assert app.mini_onde({"mini_onde": "xyz"}) == "padrao"
    assert app.PADRAO["mini_onde"] == "padrao"


def test_com_musica_danca_e_nao_dorme():
    tocando = dict(desde=0, musica=True)
    assert cenas.cena(C(t=601, **tocando)) == "musica"                        # 601 % 30 = 1
    assert cenas.cena(C(t=620, **tocando)) not in ("musica", "dormindo")
    assert cenas.cena(C(t=601, desde=0)) == "dormindo"
    assert cenas.cena(C(t=620, nao_perturbe=True, **tocando)) == "dormindo"
    assert cenas.cena(C(t=601, recursos={"pc": False}, **tocando)) == "dormindo"
    assert cenas.enfeites(C(musica=True), "x")["headset"]
    assert not cenas.enfeites(C(musica=True, nao_perturbe=True), "x")["headset"]
    assert not cenas.enfeites(C(t=55, desde=10, pode_sentar=True, musica=True), "musica")["sentado"]


def test_digitando_usa_os_proprios_bracos():
    for cena in ("digitando", "clones"):
        pose = desenho.quadro(C(cena_forcada=cena))
        assert not desenho.BRACOS[pose["braco_esq"]] and not desenho.BRACOS[pose["braco_dir"]]


def test_caixa_de_som_no_lugar_do_headset():
    caixa = dict(musica=True, musica_com="caixa")
    parado = desenho.quadro(C(cena_forcada="digitando", **caixa))
    assert parado["caixa"] and not parado["headset"]
    for cena in ("andando", "voando", "varrendo", "clones", "detetive"):
        assert not desenho.quadro(C(cena_forcada=cena, **caixa))["caixa"], cena
    na_barra = desenho.quadro(C(sem_espaco=True, **caixa))
    assert na_barra["headset"] and not na_barra["caixa"]
    assert not desenho.quadro(C(musica_com="caixa"))["caixa"]                 # sem música


def test_musica_alternando_sozinho():
    alterna = dict(musica=True, musica_com="alternar")
    assert cenas.enfeites(C(t=10, **alterna), "x")["headset"]                 # 1º bloco de 2 min
    assert cenas.enfeites(C(t=130, **alterna), "x")["caixa"]                  # 2º
    assert cenas.enfeites(C(t=250, **alterna), "x")["headset"]
    assert cenas.enfeites(C(t=130, musica=True, musica_com="xpto"), "x")["headset"]


def test_quem_segura_algo_nao_ganha_braco_extra():
    for cena in ("lapis", "planejando", "checklist", "agua"):
        pose = desenho.quadro(C(cena_forcada=cena))
        assert not desenho.BRACOS[pose["braco_esq"]], cena
        assert bool(desenho.BRACOS[pose["braco_dir"]]) == (cena == "agua"), cena
