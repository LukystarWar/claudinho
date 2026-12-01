"""Pixel art do mascote: um mapa de pixels pintado com QPainter, sem nenhuma imagem.

`quadro(ctx)` transforma a cena escolhida em cenas.py numa pose; `desenhar` só pinta a pose.
Coordenadas em "pixels de grade": o corpo ocupa colunas 2 a 11 e linhas 0 a 6; acessórios podem sair
para colunas negativas (à esquerda) ou linhas negativas (acima da cabeça).
"""

import math
import random

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter

import cenas

LARANJA = QColor("#D97757")
LARANJA_CLARO = QColor("#F0A283")
LARANJA_ESCURO = QColor("#B5603F")
ESCURO = QColor("#1F1E1D")
CINZA = QColor("#4A4945")
CINZA_CLARO = QColor("#8A8780")
BRANCO = QColor("#F5F4EF")
ALERTA = QColor("#E8553D")
ROSA = QColor("#E86A8F")
AZUL = QColor("#6FA8DC")
VERDE = QColor("#7FD18B")
AMARELO = QColor("#E8B86D")
MARROM = QColor("#8B5A2B")
VERMELHO = QColor("#C9372C")
TWEED = QColor("#A9875A")
TWEED_ESCURO = QColor("#6E5536")
MADEIRA = QColor("#5A3A1E")
VIDRO = QColor(200, 228, 250, 150)
TEXTO_NA_LUPA = QColor("#4A5A6E")
LATAO = QColor("#D4A84B")
BEGE = QColor("#F0D2A0")
PALHA = QColor("#E9C46A")
PALHA_ESCURA = QColor("#C9A04A")
AGUA = QColor(111, 168, 220, 200)
CHUVA = QColor(140, 190, 235, 220)
CORES_CODIGO = (VERDE, AMARELO, AZUL, BRANCO)

COLUNAS, LINHAS = 14, 9
FOLGA = 6                                        # linhas acima do corpo: pulo, chapéu, "!", "zZ"
PERNAS = (3, 5, 8, 10)
OLHOS = (4, 9)                                   # coluna de cada olho (1 x 2, a partir da linha 2)
BRACOS = {
    "esq_baixo": ((0, 3), (1, 3)),
    "esq_cima": ((1, 2), (0, 1)),
    "esq_relogio": ((1, 3), (0, 2)),             # o pulso sobe até a altura dos olhos
    "dir_baixo": ((12, 3), (13, 3)),
    "dir_cima": ((12, 2), (13, 1)),              # tchauzinho
    "dir_cachimbo": ((12, 5), (13, 5)),          # segura o fornilho do cachimbo por baixo
    "esq_nenhum": (),                            # o braço é pintado junto com o objeto (lupa, teclado)
    "dir_nenhum": (),
}
OCUPAM_A_ESQUERDA = {"globo", "vassoura", "carimbo", "foguete", "clones", "copo", "caneca", "leque",
                     "guarda_chuva"}              # acessórios no lugar da caixa de som
LINHAS_DE_CODIGO = (5, 3, 6, 2, 4, 6, 3, 5, 1, 4)


def quadro(ctx):
    """Pose do mascote para o contexto (cenas.Contexto)."""
    t = ctx.t
    nome = cenas.cena(ctx)
    pose = {"cena": nome, "t": t, "dy": 0.0, "olhos": "fechado" if ctx.piscando else "aberto",
            "olhar": (0, 0), "braco_esq": "esq_baixo", "braco_dir": "dir_baixo", "enfeite": None,
            "pe_batendo": False, "pernas": "normal", "direcao": 0, "rosto": "normal", "props": [], "glitch": None,
            "achatado": False, "inclinar": 0, "boca": False, "lupa": None, "tarefas": ctx.tarefas,
            "desde_cena": ctx.reacao_ts, **cenas.enfeites(ctx, nome)}
    alterna = lambda freq: int(t * freq) % 2 == 0
    pulo = lambda dt, altura: -abs(math.sin(dt * math.pi * 2.5)) * altura

    if nome == "respirando":
        pose["dy"] = -1 if t % 3.0 < 1.5 else 0
    elif nome == "olhar":
        pose["olhar"] = (-1, 0) if t % 3.0 < 1.5 else (1, 0)
    elif nome == "sentado":                      # olha um lado, o outro e a frente
        pose["olhar"] = ((-1, 0), (1, 0), (0, 0))[int(t / 2.5) % 3]
    elif nome == "relogio":
        pose.update(braco_esq="esq_relogio", olhar=(-1, -1), props=["relogio"])
        pose["pe_batendo"] = ctx.estado == "atencao" and alterna(6)
    elif nome == "dormindo":
        pose.update(olhos="fechado", enfeite="zz", dy=-1 if t % 4.0 < 2 else 0)
    elif nome == "espreguicar":
        pose.update(braco_esq="esq_cima", braco_dir="dir_cima", olhos="fechado", dy=-1)
    elif nome == "bocejar":
        pose.update(olhos="fechado", boca=True)
    elif nome == "cafe":
        pose.update(props=["caneca"], olhar=(-1, 0) if t % 3 < 1.2 else (0, 0))
    elif nome == "digitando":
        pose.update(props=["notebook"], olhar=(0, 1))
    elif nome in ("monitor", "terminal"):
        pose["rosto"] = nome
    elif nome == "pensando":
        pose.update(olhar=(1, -1), enfeite="?")
    elif nome == "detetive":
        linha, passo = leitura(t)
        pausa = linha is None
        mao = (-1.0, 3.5) if pausa else (-1.5 + 0.75 * passo, 1 + linha)
        pose.update(props=["cachimbo"], braco_esq="esq_nenhum", braco_dir="dir_cachimbo",
                    lupa=(mao, int(t / PASSO_LEITURA)),
                    olhar=(1, -1) if pausa else (-1, -1 if linha == 0 else 0))
    elif nome == "lapis":
        pose.update(props=["lapis"], olhar=(0, 1))
    elif nome == "globo":
        pose.update(props=["globo"], olhar=(-1, 0))
    elif nome == "antena":
        pose.update(props=["antena"], olhar=(0, -1))
    elif nome == "clones":
        pose.update(props=["clones", "notebook"], olhar=(-1, 1))
    elif nome == "malabarismo":
        pose.update(props=["malabares"], olhar=(0, -1),
                    braco_esq="esq_cima" if alterna(4) else "esq_baixo",
                    braco_dir="dir_baixo" if alterna(4) else "dir_cima")
    elif nome == "varrendo":
        pose.update(props=["vassoura"], olhar=(-1, 1), dy=-1 if alterna(3) else 0)
    elif nome == "pulando":
        pose.update(dy=pulo((t - ctx.desde) % 6.4, 4), enfeite="!",
                    braco_dir="dir_cima" if alterna(6) else "dir_baixo")
    elif nome == "desconjuntar":
        pose.update(glitch=int(t * 15), enfeite="!")
    elif nome == "acenando":
        pose["braco_dir"] = "dir_cima" if alterna(4) else "dir_baixo"
        if t - ctx.desde < 1.2:                  # pulinho de comemoração
            pose["dy"] = pulo(t - ctx.desde, 3)
    elif nome == "carinho":
        pose.update(olhos="feliz", enfeite="♥", dy=-1 if t % 1.6 < 0.8 else 0)
    elif nome == "arrastado":
        pose.update(olhos="arregalado", pernas="balanca")
    elif nome in ("quicando", "pousando"):
        dt = t - (ctx.pouso_ts if nome == "pousando" else ctx.interacao_desde)
        pose.update(achatado=dt < 0.15, dy=0 if dt < 0.15 else pulo(dt - 0.15, 2))
    elif nome == "impulso":
        pose.update(achatado=True, olhos="fechado")
    elif nome == "susto":
        dt = t - ctx.interacao_desde
        pose.update(olhos="arregalado", enfeite="!", dy=-3 * max(0.0, 1 - dt / 0.5))
    elif nome == "dancando":
        lado = alterna(3)
        pose.update(inclinar=1 if lado else -1, olhos="feliz", pernas="anda",
                    braco_esq="esq_cima" if lado else "esq_baixo",
                    braco_dir="dir_baixo" if lado else "dir_cima")
    elif nome == "andando":                      # inclina, olha para onde vai e dá o gingado
        pose.update(pernas="anda", dy=-0.5 if alterna(12) else 0, direcao=ctx.direcao,
                    inclinar=0.5 * ctx.direcao, olhar=(ctx.direcao, 0))
    elif nome == "freando":                      # corpo para trás, pé da frente travando
        pose.update(pernas="freia", direcao=ctx.direcao, inclinar=-0.75 * ctx.direcao, olhar=(ctx.direcao, 0),
                    olhos="arregalado" if t - ctx.freada_ts < 0.15 else "aberto")
    elif nome == "saltando":
        pose.update(pernas="balanca", braco_esq="esq_cima", braco_dir="dir_cima", olhar=(ctx.direcao, -1))
    elif nome == "paraquedas":                   # o guarda-chuva da chuva, segurado com os dois braços
        pose.update(props=["guarda_chuva", "cordas"], braco_esq="esq_cima", braco_dir="dir_cima",
                    pernas="balanca", inclinar=0.5 * math.sin(t * 2 * math.pi * 0.8), olhar=(0, 1))
    elif nome == "caindo":                       # sem chão: se debate no ar
        pose.update(olhos="arregalado", pernas="balanca", braco_esq="esq_cima" if alterna(8) else "esq_baixo",
                    braco_dir="dir_baixo" if alterna(8) else "dir_cima")
    elif nome == "voando":
        pose.update(olhos="arregalado", pernas="balanca", braco_esq="esq_cima", braco_dir="dir_cima")
    # reações ao resultado de uma ferramenta
    elif nome == "comemorando":
        pose.update(olhos="feliz", enfeite="✓", dy=pulo(t - ctx.reacao_ts, 3),
                    braco_esq="esq_cima" if alterna(5) else "esq_baixo",
                    braco_dir="dir_cima" if alterna(5) else "dir_baixo")
    elif nome == "triste":
        pose.update(olhos="x", props=["nuvem"])
    elif nome == "dodoi":
        tremendo = t - ctx.reacao_ts < 0.8
        pose.update(olhos="dor", props=["curativo"], inclinar=(0.25 if alterna(12) else -0.25) if tremendo else 0)
    elif nome == "carimbo":
        pose.update(props=["carimbo"], braco_esq="esq_nenhum", olhar=(-1, 1))
    elif nome == "foguete":
        pose.update(props=["foguete"], olhar=(-1, -1), olhos="arregalado" if t - ctx.reacao_ts < 0.6 else "aberto")
    elif nome == "planejando":
        pose.update(props=["prancheta", "mapa"], olhar=(0, 1))
    elif nome == "checklist":
        pose.update(props=["prancheta", "lista"], olhar=(0, 1))
    # rotina, clima
    elif nome == "agua":
        pose.update(props=["copo"], olhar=(-1, 0) if t % 3 < 1.5 else (0, 0))
    elif nome == "guarda_chuva":
        pose.update(props=["guarda_chuva"], olhar=(1, -1) if t % 4 < 2 else (-1, -1))
    elif nome == "musica":                       # dança mais calma que a do duplo clique
        lado = alterna(1.5)
        pose.update(inclinar=1 if lado else -1, pernas="anda", direcao=1 if lado else -1,
                    olhos="feliz" if t % 4 < 2 else "fechado", dy=-0.5 if alterna(3) else 0)
    elif nome == "leque":
        pose.update(props=["leque"], braco_esq="esq_cima" if alterna(5) else "esq_relogio",
                    olhos="fechado" if t % 3 < 1.8 else "aberto")
    if pose["sentado"]:                          # o corpo desce um quadradinho e os pés balançam na beirada
        pose.update(dy=1, pernas="sentado")
    if (ctx.olhar_mouse and nome in ("respirando", "olhar", "acenando", "carinho", "sentado")
            and pose["olhos"] == "aberto"):
        pose["olhar"] = ctx.olhar_mouse
    props = set(pose["props"])                   # quem segura algo na frente usa os próprios braços
    if props & {"notebook", "lapis", "prancheta", "mapa"}:
        pose.update(braco_esq="esq_nenhum", braco_dir="dir_nenhum")
    elif "copo" in props:
        pose.update(braco_esq="esq_nenhum")
    _vestir(pose, ctx)
    if pose["lupa"] or OCUPAM_A_ESQUERDA & set(pose["props"]):
        pose["caixa"] = False                    # o lugar dela está ocupado
    return pose


def _vestir(pose, ctx):
    """Decide quem fica na cabeça e no rosto: a roupa do armário ou os enfeites automáticos."""
    roupa = ctx.roupa
    chapeu = bool(roupa and roupa["chapeu"]) and "guarda_chuva" not in pose["props"]
    if chapeu and pose["chapeu"] and not ctx.chapeus_automaticos:
        pose["chapeu"] = None
    if roupa and (roupa["rosto"] or roupa["olhos"]):
        pose["oculos"] = False
    pose.update(roupa=roupa, chapeu_roupa=chapeu and not pose["chapeu"])


PASSO_LEITURA = 0.35                             # segundos por palavra
PASSOS_POR_LINHA, LINHAS_POR_PAGINA, PAUSA_NA_PAGINA = 4, 3, 1.4


def leitura(t):
    """Onde o detetive está lendo: (linha, passo) ou (None, None) na pausa de fim de página."""
    linha_dura = PASSOS_POR_LINHA * PASSO_LEITURA
    pagina = linha_dura * LINHAS_POR_PAGINA
    fase = t % (pagina + PAUSA_NA_PAGINA)
    if fase >= pagina:
        return None, None
    return int(fase // linha_dura), int((fase % linha_dura) // PASSO_LEITURA)


def tamanho(px):
    """Largura e altura da área do mascote em pixels de tela, com a folga de cima."""
    return COLUNAS * px, (LINHAS + FOLGA) * px


MINI_ESPACO = 12                                 # px entre um mini claudinho e o outro
CLONES = 2                                       # quantos aparecem na cena de subagente


def caixa_do_mini(x0, y0, px, direita):
    """(x, y, largura, altura) de um mini com a borda direita em `direita` e os pés no chão do grande."""
    mw, mh = tamanho(max(2, px // 2))
    return direita - mw, y0 + (FOLGA + LINHAS) * px - mh, mw, mh


def caixas_dos_clones(x0, y0, px):
    """Os clones da cena de subagente: as duas primeiras vagas da fila à esquerda do mascote."""
    passo = tamanho(max(2, px // 2))[0] + MINI_ESPACO
    return [caixa_do_mini(x0, y0, px, x0 - 4 - i * passo) for i in range(CLONES)]


def caixas_das_sessoes(x0, y0, px, n, com_clones):
    """Vagas dos minis das outras sessões: depois dos clones ou, sem eles, deixando espaço aos acessórios."""
    passo = tamanho(max(2, px // 2))[0] + MINI_ESPACO
    primeira = x0 - 4 - CLONES * passo if com_clones else x0 - 11 * px - 4
    return [caixa_do_mini(x0, y0, px, primeira - i * passo) for i in range(n)]


def caixa_pintada(pose, x0, y0, px, largura, altura):
    """Retângulo com tudo que `desenhar` pinta para a pose (corpo, acessórios e textos); vazio se nada.

    A análise de espaço vazio usa isto para não tratar a própria lupa ou vassoura como conteúdo da tela.
    """
    imagem = QImage(largura, altura, QImage.Format_ARGB32)
    imagem.fill(Qt.transparent)
    p = QPainter(imagem)
    desenhar(p, x0, y0, px, pose)
    p.end()
    bits, passo = bytes(imagem.constBits()), imagem.bytesPerLine()
    esq, topo, direita, base = largura, altura, 0, 0
    for y in range(altura):
        alfa = bits[y * passo + 3:(y + 1) * passo:4]                    # ARGB32: o alfa é o 4º byte
        resto = alfa.lstrip(b"\0")
        if resto:
            esq, direita = min(esq, largura - len(resto)), max(direita, len(alfa.rstrip(b"\0")))
            topo, base = min(topo, y), y + 1
    return QRectF(esq, topo, direita - esq, base - topo) if base else QRectF()


def _clones(p, x0, y0, px, t, roupa=None):
    """Cena de subagente: claudinhos iguais ao grande digitando à esquerda (os que cabem na janela)."""
    for i, (x, y, _w, _h) in enumerate(caixas_dos_clones(x0, y0, px)):
        if x < 0:
            continue
        ctx = cenas.Contexto("trabalhando", t + i * 0.37, t - 1, roupa=roupa,
                             recursos={"extras": False, "ferramentas": False})
        desenhar(p, x, y, max(2, px // 2), quadro(ctx), com_clones=False)


def desenhar(p, x0, y0, px, pose, com_clones=True):
    """Pinta o mascote com o canto superior esquerdo da área (com folga) em (x0, y0).

    Mini claudinho é pintado com com_clones=False: nunca há mini dentro de mini.
    """
    if com_clones and "clones" in pose["props"]:
        _clones(p, x0, y0, px, pose["t"], pose.get("roupa"))
    p.setRenderHint(p.RenderHint.Antialiasing, False)
    p.setPen(Qt.NoPen)
    t = pose["t"]
    chao = y0 + FOLGA * px                       # topo da linha 0 com o mascote parado
    topo = chao + pose["dy"] * px
    tremor = random.Random(pose["glitch"]) if pose["glitch"] is not None else None
    inclinar = pose["inclinar"]

    def pixel(col, lin, cor, base=None, dx_extra=0.0, larg=1, alt=1):
        dx = dy = 0.0
        if tremor and tremor.random() < 0.22:   # desconjuntar: pixels escapam do lugar
            dx, dy = tremor.choice((-0.5, 0.5, 0)), tremor.choice((-0.5, 0.5, 0))
        p.setBrush(cor)
        p.drawRect(QRectF(x0 + (col + dx + dx_extra) * px,
                          (topo if base is None else base) + (lin + dy) * px, larg * px, alt * px))

    corpo = lambda col, lin, cor: pixel(col, lin, cor, dx_extra=inclinar)
    roupa = pose.get("roupa")

    def peca(nome, esticar=False):
        for col, lin, larg, alt, cor in roupa[nome] if roupa else ():
            if esticar:                          # achatado: o tronco alarga junto com o corpo
                col, larg = 1 + (col - 2) * 1.2, larg * 1.2
            pixel(col, lin, QColor(cor), dx_extra=inclinar, larg=larg, alt=alt)

    def tinta(chave, padrao):
        return QColor(roupa[chave]) if roupa and roupa[chave] else padrao

    _props_atras(pixel, pose, t)
    linhas, colunas = (range(1, 7), range(1, 13)) if pose["achatado"] else (range(0, 7), range(2, 12))
    for lin in linhas:
        for col in colunas:
            corpo(col, lin, LARANJA)
    peca("tronco", esticar=pose["achatado"])
    _pernas(pixel, pose, t, chao, tinta("calca", LARANJA), tinta("sapato", LARANJA))
    manga = tinta("manga", LARANJA)
    for col, lin in BRACOS[pose["braco_esq"]] + BRACOS[pose["braco_dir"]]:
        corpo(col, lin, manga if col in (1, 12) else LARANJA)     # a mão continua laranja

    if pose["rosto"] == "monitor":
        _monitor(corpo, t)
    elif pose["rosto"] == "terminal":
        _terminal(corpo, t)
    else:
        if not pose["boca"]:
            peca("rosto")                        # máscara e visor ficam atrás dos olhos
        _rosto(corpo, pose, tinta("cor_olhos", ESCURO))
        if pose["olhos"] == "aberto" and not pose["boca"]:
            peca("olhos")
    com_chapeu = bool(pose["chapeu"] or pose.get("chapeu_roupa"))
    if pose["chapeu"]:
        _chapeu(corpo, pose["chapeu"])
    elif pose.get("chapeu_roupa"):
        peca("chapeu")
    if pose["fones"]:
        _fones(corpo, com_chapeu)
    elif pose["headset"]:
        _headset(pixel, inclinar)
        _notas(pixel, t, -1.5, 0.5)
    if pose["caixa"]:
        _caixa_de_som(pixel, chao, t)
    _props_frente(p, pixel, corpo, pose, t, x0, topo, px)
    if pose["suor"]:
        queda = (t % 1.5) / 1.5
        pixel(11 + inclinar, 0.5 + queda * 2, AZUL)
    _enfeite(p, x0, topo, px, pose)


# ---------------- partes do corpo ----------------

def linhas_da_perna(dy, levantado=0):
    """Linhas ocupadas por uma perna (contadas do chão parado), sempre ligadas ao corpo.

    Corpo até 1 quadradinho acima: a perna estica e o pé fica no chão. Mais alto que isso: o pé sai do
    chão junto. `levantado` é o pé erguido do passo (-1).
    """
    topo = 7 + min(0.0, dy)
    pe = max(topo, 8 + min(0.0, dy + 1) + levantado)
    linhas = [pe]
    while linhas[-1] - topo > 1:
        linhas.append(linhas[-1] - 1)
    if linhas[-1] > topo:
        linhas.append(topo)
    return linhas


def _pernas(pixel, pose, t, chao, calca=LARANJA, sapato=LARANJA):
    for i, col in enumerate(PERNAS):
        if pose["pernas"] == "sentado":          # só o pé (a linha 7 fica atrás do corpo), balançando
            dx = 0.5 if (int(t * 2.4) + i) % 2 == 0 else -0.5
            pixel(col + dx, 8, sapato, base=chao)
            continue
        dx = lin_extra = 0
        if pose["pernas"] == "balanca":
            dx = (0.5 if int(t * 7) % 2 == 0 else -0.5) * (1 if i % 2 else -1)
        elif pose["pernas"] == "anda" and (i % 2 == int(t * 6) % 2):
            lin_extra = -1
            dx = 0.5 * pose["direcao"]           # o pé levantado vai à frente
        elif pose["pernas"] == "freia" and col == (PERNAS[-1] if pose["direcao"] > 0 else PERNAS[0]):
            dx = 0.5 * pose["direcao"]
        elif pose["pe_batendo"] and col == 10:
            lin_extra = -1
        for i_lin, lin in enumerate(linhas_da_perna(pose["dy"], lin_extra)):
            pixel(col + dx, lin, calca if i_lin else sapato, base=chao)     # a primeira é o pé


def _rosto(corpo, pose, escuro=ESCURO):
    dx, dy = pose["olhar"]
    for col in OLHOS:
        if pose["olhos"] == "aberto":
            corpo(col + dx, 2 + dy, escuro)
            corpo(col + dx, 3 + dy, escuro)
        elif pose["olhos"] == "feliz":           # ^ ^
            corpo(col - 1, 3, escuro)
            corpo(col, 2, escuro)
            corpo(col + 1, 3, escuro)
        elif pose["olhos"] == "arregalado":
            for c, l in ((col, 2), (col + 1, 2), (col, 3), (col + 1, 3)):
                corpo(c - (1 if col == OLHOS[0] else 0), l, escuro)
            corpo(col - (1 if col == OLHOS[0] else 0), 2, BRANCO)
        elif pose["olhos"] == "x":               # x_x
            for c, l in ((col - 1, 1.5), (col + 1, 1.5), (col, 2.5), (col - 1, 3.5), (col + 1, 3.5)):
                corpo(c, l, escuro)
        elif pose["olhos"] == "dor":             # > <
            ponta = 1 if col == OLHOS[0] else -1
            for c, l in ((col - ponta, 2), (col, 2.5), (col - ponta, 3)):
                corpo(c, l, escuro)
        else:                                    # fechados: um tracinho
            corpo(col - 1, 3, escuro)
            corpo(col, 3, escuro)
        if pose["olheiras"]:
            corpo(col, 4, LARANJA_ESCURO)
    if pose["boca"]:
        for c, l in ((6, 4), (7, 4), (6, 5), (7, 5)):
            corpo(c, l, ESCURO)
    if pose["oculos"] and pose["olhos"] in ("aberto", "fechado"):
        for col in OLHOS:                        # óculos escuros de sexta à tarde
            for c in (col - 1, col, col + 1):
                corpo(c, 2, ESCURO)
                corpo(c, 3, ESCURO)
            corpo(col - 1, 2, CINZA)             # reflexo
        corpo(6, 2, ESCURO)
        corpo(7, 2, ESCURO)


def _notas(pixel, t, esq, base_lin, base=None):
    """Duas notas musicais subindo e sumindo."""
    for i, col in enumerate((esq, esq + 1)):
        sobe = ((t + i * 0.8) % 1.6) / 1.6
        cor = QColor(BRANCO if i else VERDE)
        cor.setAlpha(int(255 * (1 - sobe)))
        lin = base_lin - sobe * 3 - i
        for c, dl in ((col, 0), (col + 0.5, 0), (col + 0.5, -0.5), (col + 0.5, -1)):
            pixel(c, lin + dl, cor, base=base, larg=0.5, alt=0.5)


def _headset(pixel, inclinar):
    """Música no fone: arco por cima de tudo, conchas grandes e microfone."""
    def b(col, lin, larg, alt, cor):
        pixel(col, lin, cor, dx_extra=inclinar, larg=larg, alt=alt)

    b(2, -1.2, 10, 0.8, ESCURO)
    for col in (1.2, 11.8):
        b(col, -0.6, 1, 1.4, ESCURO)
    for col in (0.4, 11.6):
        b(col, 0.8, 2, 3.2, ESCURO)
        b(col + 0.5, 1.4, 1, 2, VERDE)
    b(1, 4, 0.5, 1.2, ESCURO)
    b(1, 4.8, 2.6, 0.5, ESCURO)
    b(3.2, 4.5, 1.2, 1, CINZA)


def _caixa_de_som(pixel, chao, t):
    """Música na caixa: no chão, à esquerda, sem pular nem inclinar junto."""
    for col, lin, larg, alt, cor in ((-8, 3, 5, 6, ESCURO), (-6.5, 3.5, 2, 1.5, CINZA_CLARO),
                                     (-7.5, 5.5, 4, 3, CINZA), (-6.5, 6, 2, 2, CINZA_CLARO),
                                     (-6, 6.5, 1, 1, ESCURO)):
        pixel(col, lin, cor, base=chao, larg=larg, alt=alt)
    _notas(pixel, t, -7, 2, base=chao)


def _fones(corpo, com_chapeu):
    """Não perturbe: fones de ouvido (só as conchas quando há chapéu)."""
    if not com_chapeu:
        for col in range(3, 11):
            corpo(col, -1, CINZA)
        corpo(2, 0, CINZA)
        corpo(11, 0, CINZA)
    for col in (1, 12):
        corpo(col, 1, ESCURO)
        corpo(col, 2, VERMELHO)
        corpo(col, 3, ESCURO)


def _tela(corpo):
    for lin in range(1, 6):
        for col in range(3, 11):
            corpo(col, lin, ESCURO)


def _monitor(corpo, t):
    """O rosto vira uma tela com código rolando e o cursor piscando."""
    _tela(corpo)
    rolagem = int(t * 4)
    for i, lin in enumerate(range(2, 5)):
        n = (i + rolagem) % len(LINHAS_DE_CODIGO)
        recuo = 1 if n % 3 == 1 else 0
        for k in range(min(LINHAS_DE_CODIGO[n], 7 - recuo)):
            corpo(4 + recuo + k, lin, CORES_CODIGO[n % len(CORES_CODIGO)])
    if int(t * 2) % 2 == 0:
        corpo(4, 5, LARANJA_CLARO)


def _terminal(corpo, t):
    """Rosto de terminal: o prompt >_ e uma linha de saída que aparece aos poucos."""
    _tela(corpo)
    for c, l in ((4, 2), (5, 3), (4, 4)):
        corpo(c, l, VERDE)
    if int(t * 2) % 2 == 0:
        corpo(6, 4, BRANCO)
        corpo(7, 4, BRANCO)
    for k in range(int(t * 3) % 5):
        corpo(6 + k, 2, CINZA_CLARO)


def _chapeu(corpo, tipo):
    if tipo == "cacador":
        _chapeu_cacador(corpo)
        return
    if tipo == "festa":                          # aniversário: cone listrado com pompom
        for lin, cols in ((-1, range(5, 9)), (-2, (5.5, 6.5, 7.5)), (-3, (6, 7)), (-4, (6.5,))):
            for col in cols:
                corpo(col, lin, ROSA if lin % 2 else AZUL)
        corpo(6.5, -5, AMARELO)
        return
    if tipo == "palha":                          # festa junina
        for col in range(0, 14):
            corpo(col, -1, PALHA if col % 2 else PALHA_ESCURA)
        for col in range(3, 11):
            corpo(col, -2, VERMELHO)
            corpo(col, -3, PALHA if col % 2 == 0 else PALHA_ESCURA)
        corpo(9, -3, MARROM)                     # remendo
        return
    cor, faixa = (VERMELHO, BRANCO) if tipo == "gorro" else (AZUL, AZUL)
    for col in range(2, 12):
        corpo(col, -1, faixa)
    for col in range(4, 11):
        corpo(col, -2, cor)
    for col in range(7, 11):
        corpo(col, -3, cor)
    corpo(11, -3, cor)
    corpo(12, -2, BRANCO)                        # pompom caído para o lado


def _chapeu_cacador(corpo):
    """Chapéu de caçador xadrez (aba na frente e atrás, orelheiras amarradas no topo)."""
    xadrez = lambda col, lin: TWEED if (int(col) + int(lin)) % 2 == 0 else TWEED_ESCURO
    for lin, cols in ((-1, range(2, 12)), (-2, range(3, 11)), (-3, range(4, 10))):
        for col in cols:
            corpo(col, lin, xadrez(col, lin))
    for col, lin in ((1, -1), (0, -0.5), (12, -1), (13, -0.5)):   # as duas abas, caídas nas pontas
        corpo(col, lin, TWEED_ESCURO)
    for col in (2, 11):                                            # orelheiras coladas nas laterais
        corpo(col, 0, TWEED_ESCURO)
    corpo(6, -4, MADEIRA)                                          # laço das orelheiras
    corpo(7, -4, MADEIRA)


def _lupa_leitura(pixel, corpo, pose, t):
    """Braço esquerdo erguido segurando a lupa, que varre a tela em linhas, como quem lê."""
    (hx, hy), palavra = pose["lupa"]
    _braco_esticado(corpo, pose, (hx, hy))
    pixel(hx - 0.75, hy - 0.75, MADEIRA)                           # cabo
    pixel(hx - 1.5, hy - 1.5, MADEIRA)
    cx, cy = hx - 3.5, hy - 3.5                                    # centro da lente
    for dx in range(-2, 3):
        for dy in range(-2, 3):
            borda = max(abs(dx), abs(dy)) == 2
            if borda and abs(dx) == abs(dy):
                continue                                           # cantos cortados: fica redonda
            if borda:
                pixel(cx + dx, cy + dy, LATAO)
                continue
            pixel(cx + dx, cy + dy, VIDRO)
    for i, dy in enumerate((-1, 1)):                               # texto ampliado passando pela lente
        for dx in (-1, 0, 1):
            if (palavra * 3 + dx + i * 2) % 4 == 0:
                pixel(cx + dx, cy + dy, TEXTO_NA_LUPA)
    pixel(cx - 1, cy - 1, BRANCO)                                  # brilho do vidro


def _nuvem(pixel, pose, t):
    """Teste falhou: nuvenzinha cinza chovendo em cima da cabeça."""
    base = -4 if pose["chapeu"] or pose.get("chapeu_roupa") else -2
    for col in range(4, 10):
        pixel(col, base - 1, CINZA_CLARO)
    for col in range(5, 9):
        pixel(col, base - 2, CINZA_CLARO)
    pixel(6, base - 2.5, CINZA_CLARO)
    for i, col in enumerate((4.5, 6.5, 8.5)):
        queda = ((t * 1.6 + i * 0.37) % 1.0)
        pixel(col, base + queda * 1.6, CHUVA)


def _carimbo(pixel, corpo, pose, t):
    """Commit: o braço esquerdo bate o carimbo num papel no chão."""
    fase = (t % 0.9) / 0.9
    altura = 0 if fase < 0.25 else 2 * min(1.0, (fase - 0.25) / 0.3)
    for col in range(-8, -1):
        pixel(col, 8, BRANCO)
    if t % 0.9 >= 0.22 or int(t / 0.9) > 0:      # depois da primeira batida fica a marca
        for col in (-6, -5, -4):
            pixel(col, 8, VERMELHO)
    topo = 4 - altura
    for col in (-6, -5, -4):
        pixel(col, topo + 3, VERMELHO)           # borracha
        pixel(col, topo + 2, MARROM)
    pixel(-5, topo + 1, MADEIRA)                 # cabo
    pixel(-5, topo, MADEIRA)
    pixel(-5.5, topo - 0.5, MADEIRA)
    pixel(-4.5, topo - 0.5, MADEIRA)
    _braco_esticado(corpo, pose, (-4.5, topo))   # do ombro até o cabo, sem buracos


def _foguete(pixel, dt):
    """Push: foguetinho sobe da esquerda, com fogo e rastro de fumaça."""
    if dt < 0:
        return
    tremor = 0.25 if dt < 0.6 and int(dt * 20) % 2 else 0
    y = 3 - max(0.0, dt - 0.6) ** 1.6 * 9
    x = -4 + tremor
    pixel(x + 0.5, y - 1, VERMELHO)              # bico
    for lin in (0, 1, 2):
        pixel(x, y + lin, BRANCO)
        pixel(x + 1, y + lin, BRANCO)
    pixel(x + 0.5, y + 0.5, AZUL)                # janelinha
    pixel(x - 1, y + 2, VERMELHO)                # aletas
    pixel(x + 2, y + 2, VERMELHO)
    pixel(x + 0.5, y + 3, AMARELO if int(dt * 10) % 2 else ALERTA)
    for k in range(1, 4):                        # fumaça
        cinza = QColor(200, 200, 200, max(0, 180 - k * 50))
        pixel(x + 0.5 + (k % 2) * 0.5 - 0.25, y + 3 + k, cinza)


def _prancheta(pixel, pose, t):
    """Prancheta na frente da barriga: mapa (modo plano) ou lista de tarefas sendo riscada."""
    for lin in range(4, 9):
        for col in range(3, 11):
            pixel(col, lin, MARROM)
    for lin in range(5, 9):
        for col in range(4, 10):
            pixel(col, lin, BRANCO)
    pixel(6, 4, CINZA_CLARO)                     # prendedor
    pixel(7, 4, CINZA_CLARO)
    if "mapa" in pose["props"]:
        rota = ((4, 8), (5, 7), (6, 7), (7, 6), (8, 6), (9, 5))
        feito = int(t * 3) % (len(rota) + 4)
        for col, lin in rota[:feito]:
            pixel(col, lin, AZUL)
        if feito >= len(rota):
            pixel(9, 5, ALERTA)                  # o X do destino
        else:
            pixel(rota[feito][0], rota[feito][1] - 0.5, AMARELO)   # ponta do lápis
        return
    feitas, total = pose["tarefas"] if pose["tarefas"] else (0, 0)
    itens = 4
    marcados = round(feitas / total * itens) if total else int(t * 1.2) % (itens + 1)
    for i, comprimento in enumerate((4, 3, 5, 2)[:itens]):
        lin = 5 + i
        pixel(4, lin, VERDE if i < marcados else CINZA_CLARO)
        for col in range(6, 6 + comprimento - 1):
            pixel(col, lin, QColor(150, 147, 140, 70 if i < marcados else 230))
    if marcados < itens and int(t * 3) % 2:
        pixel(4, 5 + marcados, AMARELO)          # o próximo da lista piscando


def _guarda_chuva(pixel, t, cordas=False):
    """Chuva em Rio Branco: guarda-chuva listrado em cima da cabeça e pingos em volta.

    Com `cordas` é o paraquedas: sem pingos e com uma cordinha em cada ponta, até as mãos.
    """
    for col in range(0, 14):
        pixel(col, -3, VERMELHO if (col // 2) % 2 else BRANCO)
    for col in range(1, 13):
        pixel(col, -4, VERMELHO if (col // 2) % 2 else BRANCO)
    for col in range(3, 11):
        pixel(col, -5, VERMELHO if (col // 2) % 2 else BRANCO)
    pixel(6.5, -6, CINZA)
    pixel(6.5, -2, MADEIRA)
    pixel(6.5, -1, MADEIRA)
    if cordas:
        for col in (0, 13):
            for lin in (-2, -1, 0):
                pixel(col, lin, CINZA_CLARO)
        return
    for i, col in enumerate((-3, -1.5, -5, -6.5)):
        queda = (t * 1.3 + i * 0.29) % 1.0
        pixel(col, -6 + queda * 14, CHUVA)


def _cachimbo(pixel, corpo, t):
    for col in (9, 10, 11):                                        # piteira saindo da boca
        corpo(col, 4, MADEIRA)
    for col, lin in ((12, 3), (13, 3), (12, 4), (13, 4)):          # fornilho, apoiado na mão
        pixel(col, lin, MARROM)
    brasa = ALERTA if int(t * 2) % 2 == 0 else AMARELO
    pixel(12.5, 2.6, brasa)
    for i in range(3):                                             # fumaça subindo e sumindo
        sobe = ((t + i * 0.8) % 2.4) / 2.4
        pixel(12.5 + 0.6 * math.sin(sobe * 6 + i), 2 - sobe * 4,
              QColor(220, 220, 220, int(190 * (1 - sobe))))


# ---------------- acessórios ----------------

def _props_atras(pixel, pose, t):
    if "globo" in pose["props"]:
        giro = int(t * 3) % 4
        anel = ((-3, 1), (-2, 1), (-4, 2), (-1, 2), (-4, 3), (-1, 3), (-3, 4), (-2, 4))
        for col, lin in anel:
            pixel(col, lin, AZUL)
        miolo = ((-3, 2), (-2, 2), (-2, 3), (-3, 3))
        for k, (col, lin) in enumerate(miolo):
            pixel(col, lin, VERDE if (k + giro) % 4 < 2 else AZUL)
        pixel(-3, 5, CINZA)
        pixel(-2, 5, CINZA)
        for col in range(-4, 0):
            pixel(col, 6, CINZA)
    if "vassoura" in pose["props"]:
        balanco = 1 if int(t * 3) % 2 == 0 else 0
        for i in range(4):
            pixel(-1 - i - balanco * i * 0.25, 3 + i, MARROM)
        for col in range(-7, -3):
            pixel(col - balanco, 7, AMARELO)
            pixel(col - balanco, 8, AMARELO)
        if balanco:
            pixel(-9, 7.5, CINZA_CLARO)          # poeirinha
            pixel(-10, 6.5, CINZA_CLARO)


def _props_frente(p, pixel, corpo, pose, t, x0, topo, px):
    props = pose["props"]
    if "relogio" in props:
        corpo(0, 1, BRANCO)
    if "notebook" in props:
        for lin in (5, 6):
            for col in range(3, 11):
                pixel(col, lin, CINZA)
        pixel(6, 5, CINZA_CLARO)
        pixel(7, 5, CINZA_CLARO)
        _maos_no_teclado(corpo, pose, t)
    if "lapis" in props:
        for lin in (5, 6):
            for col in range(3, 11):
                pixel(col, lin, BRANCO)
        rabisco = int(t * 6) % 12
        for k in range(min(rabisco, 6)):
            pixel(4 + k, 6, CINZA_CLARO)
        ponta = 4 + rabisco % 6
        pixel(ponta, 5, ESCURO)
        pixel(ponta + 1, 4, AMARELO)
        pixel(ponta + 2, 3, AMARELO)
        _maos_escrevendo(corpo, pose, ponta)
    if pose["lupa"]:
        _lupa_leitura(pixel, corpo, pose, t)
    if "cachimbo" in props:
        _cachimbo(pixel, corpo, t)
    if "nuvem" in props:
        _nuvem(pixel, pose, t)
    if "curativo" in props:
        for col in (7, 8, 9, 10):
            corpo(col, 0, BEGE)
        corpo(8, 0, BRANCO)
        corpo(9, 0, BRANCO)
    if "carimbo" in props:
        _carimbo(pixel, corpo, pose, t)
    if "foguete" in props:
        _foguete(pixel, t - pose["desde_cena"])
    if "prancheta" in props:
        _prancheta(pixel, pose, t)
        _maos_na_prancheta(corpo, pose)
    if "copo" in props:
        for col, lin in ((-3, 3), (-2, 3)):
            pixel(col, lin, VIDRO)
        for col, lin in ((-3, 4), (-2, 4), (-3, 5), (-2, 5)):
            pixel(col, lin, AGUA)
        _braco_esticado(corpo, pose, (-1, 4))    # o próprio braço esquerdo segurando
    if "guarda_chuva" in props:
        _guarda_chuva(pixel, t, cordas="cordas" in props)
    if "leque" in props:                         # calor: abana com a mão esquerda
        sobe = -1 if int(t * 5) % 2 == 0 else 0
        hy = 1 if pose["braco_esq"] == "esq_cima" else 2
        for k, col in enumerate((-4, -3, -2, -1)):
            pixel(col, hy - 2 + sobe + (0.5 if col in (-4, -1) else 0), VERMELHO if k % 2 else AMARELO)
        for k, col in enumerate((-3, -2)):
            pixel(col, hy - 1 + sobe + 0.25, AMARELO if k % 2 else VERMELHO)
        pixel(-1.5, hy - 0.5 + sobe * 0.5, MADEIRA)
    if "caneca" in props:
        for col, lin in ((-3, 3), (-2, 3), (-3, 4), (-2, 4)):
            pixel(col, lin, BRANCO)
        pixel(-1, 3.5, BRANCO)
        sobe = (t % 1.5) / 1.5
        pixel(-3, 2 - sobe * 2, QColor(200, 200, 200, int(200 * (1 - sobe))))
        pixel(-2, 1.5 - sobe * 2, QColor(200, 200, 200, int(160 * (1 - sobe))))
    if "antena" in props:
        corpo(6, -1, CINZA)
        corpo(6, -2, CINZA)
        corpo(6, -3, ALERTA)
        if int(t * 3) % 2 == 0:
            corpo(8, -3, AZUL)
            corpo(4, -3, AZUL)
        else:
            corpo(9, -4, AZUL)
            corpo(3, -4, AZUL)
    if "malabares" in props:
        for i in range(3):
            angulo = t * 4 + i * 2.09
            pixel(6.5 + 3.5 * math.cos(angulo), -2.5 + 1.8 * math.sin(angulo), CORES_CODIGO[i])


def _cor_da_manga(pose):
    roupa = pose.get("roupa")
    return QColor(roupa["manga"]) if roupa and roupa["manga"] else LARANJA


def _braco_esticado(corpo, pose, mao):
    """Braço contínuo do ombro esquerdo até a mão, com a manga até perto dela."""
    hx, hy = mao
    passos = max(2, math.ceil(math.hypot(hx - 1, hy - 3) / 0.5))
    manga = _cor_da_manga(pose)
    for k in range(passos + 1):
        col, lin = 1 + k / passos * (hx - 1), 3 + k / passos * (hy - 3)
        corpo(col, lin, manga if math.hypot(col - hx, lin - hy) >= 1 else LARANJA)


def _maos_na_prancheta(corpo, pose):
    """Os dois braços descem pelos lados e as mãos agarram as bordas."""
    manga = _cor_da_manga(pose)
    for lado, para_dentro in ((1, 1), (12, -1)):
        for col, lin in ((lado, 3), (lado + para_dentro, 4), (lado + para_dentro, 5)):
            corpo(col, lin, manga)
        corpo(lado + 2 * para_dentro, 6, LARANJA_CLARO)


def _maos_escrevendo(corpo, pose, ponta):
    """A esquerda segura o papel; a direita segura o lápis e acompanha a escrita."""
    manga = _cor_da_manga(pose)
    for col, lin in ((1, 3), (2, 4), (12, 3), *((c, 4) for c in range(ponta + 3, 12))):
        corpo(col, lin, manga)
    corpo(3, 5, LARANJA_CLARO)
    corpo(ponta + 2, 4, LARANJA_CLARO)             # ao lado do lápis, sem esconder


def _maos_no_teclado(corpo, pose, t):
    """Os dois braços saem dos lados e descem até o teclado: os de sempre, não um par a mais."""
    manga = _cor_da_manga(pose)
    vez = int(t * 8) % 2
    esq, dir_ = 3 + vez, 9 + vez                  # colunas das mãos
    for col, lin in ((1, 3), (12, 3), *((c, 4) for c in range(2, esq)), *((c, 4) for c in range(dir_ + 1, 12))):
        corpo(col, lin, manga)
    corpo(esq, 4, LARANJA_CLARO)
    corpo(dir_, 4, LARANJA_CLARO)


def _enfeite(p, x0, topo, px, pose):
    enfeite = pose["enfeite"]
    if not enfeite:
        return
    fonte = QFont("Segoe UI", max(6, int(px * (1.8 if enfeite == "zz" else 3.2))))
    fonte.setBold(True)
    p.setFont(fonte)
    base = topo - (3 * px if pose["chapeu"] or pose.get("chapeu_roupa") else 0)  # o chapéu empurra o enfeite para cima
    if enfeite == "zz":
        p.setPen(CINZA_CLARO)
        sobe = (pose["t"] % 2.0) * px
        p.drawText(QRectF(x0 + 9 * px, base - 4 * px - sobe, 6 * px, 4 * px), Qt.AlignLeft, "z")
        p.drawText(QRectF(x0 + 11 * px, base - 6 * px - sobe, 6 * px, 4 * px), Qt.AlignLeft, "Z")
    else:
        p.setPen({"!": ALERTA, "♥": ROSA, "✓": VERDE}.get(enfeite, LARANJA))
        p.drawText(QRectF(x0, base - 6 * px, COLUNAS * px, 5.5 * px), Qt.AlignCenter, enfeite)
    p.setPen(Qt.NoPen)
