import rotina


def test_pausa_depois_de_50_min_de_uso_continuo():
    uso = rotina.Uso()
    assert uso.passo(1000, 0) == ""
    assert uso.passo(1000 + 49 * 60, 10) == ""
    assert uso.passo(1000 + 50 * 60, 2) == "pausa"
    assert uso.passo(1000 + 51 * 60, 2) == ""               # só de novo depois de mais 50 min
    assert uso.passo(1000 + 100 * 60, 2) == "pausa"


def test_pausa_de_5_min_zera_e_volta_de_30_min_cumprimenta():
    uso = rotina.Uso()
    uso.passo(0, 0)
    uso.passo(40 * 60, 6 * 60)                                # 6 min parado: zerou
    assert uso.passo(80 * 60, 1) == ""                        # recomeçou a contar em 80 min
    assert uso.inicio == 80 * 60 - 1
    for minuto in (90, 100, 115):
        assert uso.passo(minuto * 60, (minuto - 85) * 60) == ""
    assert uso.passo(116 * 60, 3) == "voltou"                 # ficou 30 min longe
    assert uso.passo(117 * 60, 3) == ""


def test_saudacao():
    assert [rotina.saudacao(h) for h in (6, 13, 20, 2)] == ["bom dia", "boa tarde", "boa noite", "boa noite"]


def test_velocidade_ao_soltar():
    assert rotina.velocidade_ao_soltar([(0.0, 0, 0)]) is None
    assert rotina.velocidade_ao_soltar([(0.0, 0, 0), (0.1, 20, 0)]) is None       # 200 px/s: só solta
    vx, vy = rotina.velocidade_ao_soltar([(0.0, 0, 0), (0.1, 150, -50)])
    assert (round(vx), round(vy)) == (1500, -500)
    vx, _ = rotina.velocidade_ao_soltar([(0.0, 0, 0), (0.01, 1000, 0)])
    assert vx == rotina.VELOCIDADE_MAXIMA


def test_voo_quica_nas_paredes_e_pousa_no_chao():
    voo = rotina.Voo(x=500, y=100, vx=-3000, vy=-500)
    eventos = []
    for _ in range(2000):
        evento = rotina.passo_voo(voo, 0.016, 0, 1000, 0, 600)
        eventos.append(evento)
        assert 0 <= voo.x <= 1000 and 0 <= voo.y <= 600
        if evento == "pousou":
            break
    assert eventos[-1] == "pousou" and "quicou" in eventos
    assert voo.y == 600 and voo.vx == 0


def test_clima():
    assert rotina.clima_de({"current": {"weather_code": 61, "apparent_temperature": 30}}) == "chuva"
    assert rotina.clima_de({"current": {"weather_code": 2, "precipitation": 0.5}}) == "chuva"
    assert rotina.clima_de({"current": {"weather_code": 1, "apparent_temperature": 36.2}}) == "calor"
    assert rotina.clima_de({"current": {"weather_code": 1, "apparent_temperature": 28}}) is None
    assert rotina.clima_de(None) is None and rotina.clima_de({"erro": 1}) is None


def test_aniversario_e_olhar():
    assert rotina.eh_aniversario("07/03", 7, 3) and rotina.eh_aniversario("7/3", 7, 3)
    assert not rotina.eh_aniversario("", 7, 3) and not rotina.eh_aniversario("abc", 7, 3)
    assert rotina.olhar_para(500, 0) is None
    assert rotina.olhar_para(-100, -80) == (-1, -1)
    assert rotina.olhar_para(10, 100) == (0, 1)


def test_altura_do_rodape():
    assert rotina.altura_rodape("Code.exe", 1040, 1032) == 22
    assert rotina.altura_rodape("outro.exe", 1032, 1032) == 24
    assert rotina.altura_rodape("", 1032, 1032) == 0                    # área de trabalho
    assert rotina.altura_rodape("code.exe", 1200, 1032) == 0            # rodapé escondido embaixo da barra
    assert rotina.altura_rodape("code.exe", 1032, 1032, {"CODE.EXE": 30}) == 30
    assert rotina.altura_rodape("code.exe", 1032, 1032, {"code.exe": "x"}) == 22


def test_chao_por_modo():
    assert rotina.chao("rodape", 1080, 0, 1032, 22) == ("rodape", 1010)
    assert rotina.chao("dentro", 1080, 0, 1032, 22) == ("dentro", 1080)
    assert rotina.chao("dentro", 1080, 0, 1080, 22) == ("rodape", 1058)     # barra escondida
    assert rotina.chao("topo", 1080, 0, 1032, 22, 400) == ("topo", 400)
    assert rotina.chao("topo", 1080, 0, 1032, 22, 20) == ("rodape", 1010)   # sem espaço em cima
    assert rotina.chao("topo", 1080, 0, 1032, 22, None) == ("rodape", 1010)


def test_anda_em_passos_e_nao_passa_do_alvo():
    assert rotina.passo_andando(0, 100) == rotina.PASSO_A_PE
    assert rotina.passo_andando(0, -500) == -rotina.PASSO_CORRENDO
    x = 0
    for _ in range(50):
        x = rotina.passo_andando(x, 98)
    assert x == 98


def test_salto_comeca_e_termina_no_chao_e_passa_por_cima():
    assert rotina.salto(600, 560, 0) == 600
    assert rotina.salto(600, 560, 1) == 560
    assert rotina.salto(600, 560, 0.5) < 560
    assert rotina.salto(560, 600, 0.5) < 560               # descendo também dá o pulinho


def _foto(largura, altura, ocupados=()):
    """Foto lisa com blocos listrados (parecem texto) em `ocupados` [(x, y, w, h)]."""
    dados = bytearray([30]) * (largura * altura)
    for x, y, w, h in ocupados:
        for j in range(y, y + h):
            for i in range(x, x + w, 2):
                dados[j * largura + i] = 220
    return bytes(dados)


def test_procura_o_vazio_mais_perto_de_casa():
    tabela = rotina.tabela_de_detalhe(_foto(200, 60, [(100, 0, 100, 60)]), 200, 60, 200)
    assert rotina.avaliar(tabela, 120, 10, 30, 30)[0] > rotina.LIVRE_ATE
    x, subida = rotina.procurar_vazio(tabela, 30, 30, [0, 10], casa_x=150)
    assert subida == 0 and x + 30 <= 100 and x >= 60
    cheia = rotina.tabela_de_detalhe(_foto(200, 60, [(0, 0, 200, 60)]), 200, 60, 200)
    assert rotina.procurar_vazio(cheia, 30, 30, [0], casa_x=0) is None


def test_sobe_quando_so_ha_vazio_em_cima():
    tabela = rotina.tabela_de_detalhe(_foto(100, 60, [(0, 45, 100, 15)]), 100, 60, 100)
    assert rotina.procurar_vazio(tabela, 30, 30, [0, 10, 20], casa_x=50)[1] == 20


def test_proprios_pixels_nao_contam_e_nao_viram_destino():
    eu = (20, 20, 40, 40)
    tabela = rotina.tabela_de_detalhe(_foto(100, 60, [eu]), 100, 60, 100, ignorar=[eu])
    detalhe, visto = rotina.avaliar(tabela, 15, 15, 50, 45)
    assert detalhe == 0 and visto < rotina.VISTO_MINIMO
    x, _ = rotina.procurar_vazio(tabela, 30, 30, [0], casa_x=25)
    assert rotina.avaliar(tabela, x, 30, 30, 30)[1] >= rotina.VISTO_MINIMO


def test_vigia_so_muda_depois_de_duas_leituras():
    v = rotina.Vigia()
    assert v.passo(False, (1, 0)) == ""
    assert v.passo(True, (1, 0)) == ""                     # liberou: zera
    assert [v.passo(False, (1, 0)) for _ in range(2)] == ["", "ir"]
    assert [v.passo(False, None) for _ in range(2)] == ["", "barra"]
    assert v.passo(True, None) == "" and v.na_barra
    assert [v.passo(True, (1, 0)) for _ in range(2)] == ["", "ir"] and not v.na_barra


def test_lugar_aceito_de_longe_continua_valendo_na_chegada():
    largura, altura = 60, 60
    cinza = bytearray(largura * altura)
    for y in range(20, 26):                                   # pontinha de texto na beirada do lugar
        cinza[y * largura + 1] = 255
    longe = rotina.tabela_de_detalhe(bytes(cinza), largura, altura, largura)
    assert rotina.avaliar(longe, 0, 0, 60, 60)[0] <= rotina.LIVRE_ATE
    chegou = rotina.tabela_de_detalhe(bytes(cinza), largura, altura, largura, [(5, 0, 55, 60)])
    assert rotina.avaliar(chegou, 0, 0, 60, 60)[0] > rotina.LIVRE_ATE      # a medida antiga recusava
    assert rotina.ainda_livre(chegou, 0, 0, 60, 60)


def test_conteudo_de_verdade_no_lugar_ainda_expulsa():
    cinza = bytes((x * 97) % 256 for x in range(60)) * 60
    tabela = rotina.tabela_de_detalhe(cinza, 60, 60, 60, [(30, 0, 30, 60)])
    assert not rotina.ainda_livre(tabela, 0, 0, 60, 60)


def test_corre_ate_o_fim_e_freia_sem_passar():
    x, embalo, passos = 0, "", []
    while True:
        novo, embalo = rotina.passo_corrida(x, 500, embalo)
        passos.append((novo - x, embalo))
        x = novo
        if embalo == "":
            break
    assert x == 500
    assert passos[0] == (rotina.PASSO_CORRENDO, "corre")
    freada = [p for p, e in passos if e == "freia"]
    assert freada and freada == sorted(freada, reverse=True) and len(freada) <= 12
    assert all(e != "anda" for _, e in passos)


def test_andando_nao_freia_e_pressa_corre():
    assert rotina.passo_corrida(0, 100, "") == (rotina.PASSO_A_PE, "anda")
    assert rotina.passo_corrida(0, 100, "", a_pe=4, correndo=12, pressa=True) == (12, "corre")
    assert rotina.passo_corrida(0, -500, "") == (-rotina.PASSO_CORRENDO, "corre")
    assert rotina.passo_corrida(98, 98, "corre") == (98, "")


def test_descida_de_paraquedas():
    assert rotina.descida_paraquedas(100, 700, 0) == 100
    assert rotina.descida_paraquedas(100, 700, 1) == 700
    ys = [rotina.descida_paraquedas(100, 700, k / 50) for k in range(51)]
    assert ys == sorted(ys)
    meio = [b - a for a, b in zip(ys[20:], ys[21:])]
    assert max(meio) - min(meio) < 1e-6                          # constante depois da aceleração
    assert rotina.duracao_paraquedas(100) == 1.0 and rotina.duracao_paraquedas(2000) == 3.0


def test_perdeu_o_chao():
    assert rotina.perdeu_o_chao("topo", "rodape", 400, 700)
    assert not rotina.perdeu_o_chao("topo", "topo", 400, 700)           # trocou de janela
    assert not rotina.perdeu_o_chao("rodape", "rodape", 400, 700)
    assert not rotina.perdeu_o_chao("topo", "rodape", 696, 700)         # descida de 4 px
