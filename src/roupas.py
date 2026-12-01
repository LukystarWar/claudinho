"""Lê as roupas do armário (assets/roupas/<grupo>/<nome>.json). Sem Qt, para testar.

Cada peça é uma lista de retângulos [coluna, linha, largura, altura, "#RRGGBB"] na grade do personagem.
Só são lidos números e cores: um arquivo de roupa não executa nada. Arquivo com problema fica de fora.
"""

import json
import re

GRUPOS = {"genericas": "Roupas", "personagens": "Personagens"}
PECAS = ("tronco", "chapeu", "rosto", "olhos")          # listas de retângulos
CORES = ("manga", "calca", "sapato", "cor_olhos")       # uma cor só
COLUNAS, LINHAS = (-2, 16), (-6, 10)                    # onde dá para pintar em volta do corpo
MAX_RETANGULOS, MAX_BYTES = 200, 64 * 1024
COR = re.compile(r"#[0-9A-Fa-f]{6}")


def _cor(valor):
    if not isinstance(valor, str) or not COR.fullmatch(valor):
        raise ValueError(f"cor inválida: {valor!r}")
    return valor


def _retangulo(item):
    if not isinstance(item, list) or len(item) != 5:
        raise ValueError("retângulo precisa de 5 itens")
    col, lin, larg, alt = item[:4]
    if any(isinstance(n, bool) or not isinstance(n, (int, float)) for n in (col, lin, larg, alt)):
        raise ValueError("retângulo com texto no lugar de número")
    if not (larg > 0 and alt > 0 and COLUNAS[0] <= col and col + larg <= COLUNAS[1]
            and LINHAS[0] <= lin and lin + alt <= LINHAS[1]):
        raise ValueError(f"retângulo fora da grade: {item[:4]}")
    return col, lin, larg, alt, _cor(item[4])


def validar(dados):
    """Roupa limpa a partir do JSON lido; ValueError se algo não estiver no formato."""
    if not isinstance(dados, dict) or not isinstance(dados.get("nome"), str) or not dados["nome"].strip():
        raise ValueError("falta o nome")
    roupa = {"nome": dados["nome"].strip()[:40]}
    for chave in PECAS:
        lista = dados.get(chave, [])
        if not isinstance(lista, list):
            raise ValueError(f"{chave} precisa ser uma lista")
        roupa[chave] = tuple(_retangulo(item) for item in lista)
    if sum(len(roupa[c]) for c in PECAS) > MAX_RETANGULOS:
        raise ValueError("retângulos demais")
    for chave in CORES:
        roupa[chave] = _cor(dados[chave]) if chave in dados else None
    return roupa


def carregar(pasta):
    """{nome do arquivo: roupa, com o grupo}, na ordem do menu."""
    achadas = {}
    for grupo in GRUPOS:
        for arquivo in sorted((pasta / grupo).glob("*.json")):
            try:
                if arquivo.stat().st_size > MAX_BYTES:
                    continue
                roupa = validar(json.loads(arquivo.read_text(encoding="utf-8")))
            except (OSError, ValueError, RecursionError):
                continue
            achadas.setdefault(arquivo.stem, {**roupa, "grupo": grupo})
    return achadas
