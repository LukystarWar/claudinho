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
