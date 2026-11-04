import desenho


def test_cenas_de_cada_estado():
    assert [desenho.cena("trabalhando", t, 0) for t in (1, 7, 13)] == ["digitando", "monitor", "pensando"]
    assert [desenho.cena("atencao", t, 0) for t in (1, 3, 6)] == ["pulando", "relogio", "desconjuntar"]
    assert desenho.cena("pronto", 99, 0) == "acenando"
    assert desenho.cena("ocioso", 1000, 0) == "dormindo"
    assert desenho.cena("ocioso", 4, 0) == "respirando"
    assert desenho.cena("ocioso", 9 * 3 + 1, 0) in ("olhar", "relogio", "respirando")


def test_toda_pose_tem_os_mesmos_campos():
    campos = set(desenho.quadro("ocioso", 0, False, 0))
    for estado in ("ocioso", "trabalhando", "atencao", "pronto", "parado"):
        for t in range(0, 400, 7):
            assert set(desenho.quadro(estado, t + 0.3, t % 2 == 0, 0)) == campos
