"""Persistência em arquivos .json (Parte do Oscar).

Cada entidade (usuarios, produtos, cardapios, avisos, sugestoes) é guardada
em dados/<entidade>.json, como uma lista de dicionários.
"""

import json
import os

from config import PASTA_DADOS


def _caminho(entidade):
    return os.path.join(PASTA_DADOS, f"{entidade}.json")


def carregar(entidade):
    """Lê a lista de registros; devolve lista vazia se o arquivo não existe."""
    caminho = _caminho(entidade)
    if not os.path.exists(caminho):
        return []
    try:
        with open(caminho, "r", encoding="utf-8") as arq:
            return json.load(arq)
    except json.JSONDecodeError:
        raise ValueError(f"O arquivo {caminho} está corrompido.")


def salvar(entidade, registros):
    """Grava a lista de registros (escreve num temporário e depois troca)."""
    os.makedirs(PASTA_DADOS, exist_ok=True)
    caminho = _caminho(entidade)
    temporario = caminho + ".tmp"
    with open(temporario, "w", encoding="utf-8") as arq:
        json.dump(registros, arq, ensure_ascii=False, indent=2)
    os.replace(temporario, caminho)


def proximo_id(registros):
    """Próximo id inteiro disponível na lista."""
    return max((r["id"] for r in registros), default=0) + 1
