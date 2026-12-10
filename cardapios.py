"""CRUD de cardápios: data + refeição + itens (Parte do David)."""

from datetime import date

import armazenamento
import produtos
import seguranca
from config import NOMES_REFEICAO, ORDEM_REFEICAO
from utilitarios import (
    data_para_iso,
    iso_para_data,
    ler_numero,
    validar_refeicao,
)

ENTIDADE = "cardapios"


def _ids_dos_itens(itens, lista_produtos):
    """Converte nomes em ids de produtos (cria os que não existem, só em memória)."""
    nomes = [i.strip() for i in itens if i and i.strip()]
    if not nomes:
        raise ValueError("Informe pelo menos um item para o cardápio.")
    ids = []
    for nome in nomes:
        pid = produtos.obter_ou_criar_produto(lista_produtos, nome)
        if pid not in ids:
            ids.append(pid)
    return ids


def _existe_duplicado(registros, data_iso, refeicao, ignorar_id=None):
    return any(
        c["data"] == data_iso and c["refeicao"] == refeicao and c["id"] != ignorar_id
        for c in registros
    )


def criar_cardapio(data_iso, refeicao, itens):
    """CREATE (RF01). Recusa duas refeições iguais na mesma data (RN)."""
    seguranca.exigir_login()
    validar_refeicao(refeicao)
    registros = armazenamento.carregar(ENTIDADE)
    if _existe_duplicado(registros, data_iso, refeicao):
        raise ValueError("Já existe cardápio para essa refeição nessa data.")
    lista_produtos = armazenamento.carregar(produtos.ENTIDADE)
    ids = _ids_dos_itens(itens, lista_produtos)
    novo = {
        "id": armazenamento.proximo_id(registros),
        "data": data_iso,
        "refeicao": refeicao,
        "produto_ids": ids,
    }
    registros.append(novo)
    armazenamento.salvar(produtos.ENTIDADE, lista_produtos)
    armazenamento.salvar(ENTIDADE, registros)
    return novo["id"]


def ler_cardapios(data_iso=None, refeicao=None):
    """READ (RF02/RF05). Público: não exige login."""
    if refeicao:
        validar_refeicao(refeicao)
    nomes = {p["id"]: p["nome"] for p in armazenamento.carregar(produtos.ENTIDADE)}
    resultado = []
    for c in armazenamento.carregar(ENTIDADE):
        if data_iso and c["data"] != data_iso:
            continue
        if refeicao and c["refeicao"] != refeicao:
            continue
        resultado.append(
            {
                "id": c["id"],
                "data": c["data"],
                "refeicao": c["refeicao"],
                "itens": sorted(
                    (nomes[i] for i in c["produto_ids"] if i in nomes), key=str.lower
                ),
            }
        )
    resultado.sort(key=lambda c: (c["data"], ORDEM_REFEICAO[c["refeicao"]]))
    return resultado


def cardapio_do_dia():
    """Cardápio da data atual (página inicial)."""
    return ler_cardapios(data_iso=date.today().isoformat())


def atualizar_cardapio(cardapio_id, itens=None, data_iso=None, refeicao=None):
    """UPDATE (RF04). Troca os itens e/ou a data e a refeição."""
    seguranca.exigir_login()
    registros = armazenamento.carregar(ENTIDADE)
    alvo = next((c for c in registros if c["id"] == cardapio_id), None)
    if alvo is None:
        raise LookupError("Cardápio não encontrado.")
    nova_data = data_iso or alvo["data"]
    nova_ref = refeicao or alvo["refeicao"]
    validar_refeicao(nova_ref)
    if _existe_duplicado(registros, nova_data, nova_ref, ignorar_id=cardapio_id):
        raise ValueError("Já existe cardápio para essa refeição nessa data.")
    lista_produtos = armazenamento.carregar(produtos.ENTIDADE)
    if itens is not None:
        alvo["produto_ids"] = _ids_dos_itens(itens, lista_produtos)
    alvo["data"] = nova_data
    alvo["refeicao"] = nova_ref
    armazenamento.salvar(produtos.ENTIDADE, lista_produtos)
    armazenamento.salvar(ENTIDADE, registros)


def excluir_cardapio(cardapio_id):
    """DELETE (RF04). Os itens ficam dentro do cardápio, então saem junto."""
    seguranca.exigir_login()
    registros = armazenamento.carregar(ENTIDADE)
    restantes = [c for c in registros if c["id"] != cardapio_id]
    if len(restantes) == len(registros):
        raise LookupError("Cardápio não encontrado.")
    armazenamento.salvar(ENTIDADE, restantes)


# --- Interface de console ---------------------------------------------------
def escolher_refeicao():
    print("Refeição: 1) Café da manhã  2) Almoço  3) Jantar")
    opcoes = {"1": "cafe", "2": "almoco", "3": "jantar"}
    escolha = input("Escolha: ").strip()
    if escolha not in opcoes:
        raise ValueError("Opção de refeição inválida.")
    return opcoes[escolha]


def ler_itens():
    bruto = input("Itens separados por vírgula (ex.: Arroz, Feijão, Frango): ")
    return [i.strip() for i in bruto.split(",")]


def mostrar_cardapios(lista):
    if not lista:
        print("Nenhum cardápio encontrado.")
        return
    for c in lista:
        print(
            f"[{c['id']}] {iso_para_data(c['data'])} - {NOMES_REFEICAO[c['refeicao']]}: "
            + ", ".join(c["itens"])
        )


def menu_cardapios():
    while True:
        print("\n--- Cardápios ---")
        print("1) Cadastrar  2) Listar  3) Editar  4) Excluir  0) Voltar")
        op = input("Opção: ").strip()
        try:
            if op == "1":
                data = data_para_iso(input("Data (DD/MM/AAAA): "))
                criar_cardapio(data, escolher_refeicao(), ler_itens())
                print("Cardápio cadastrado.")
            elif op == "2":
                mostrar_cardapios(ler_cardapios())
            elif op == "3":
                cid = ler_numero("ID do cardápio: ")
                novos = input("Novos itens (Enter para manter os atuais): ").strip()
                itens = [i.strip() for i in novos.split(",")] if novos else None
                nova_data = input("Nova data DD/MM/AAAA (Enter para manter): ").strip()
                atualizar_cardapio(
                    cid,
                    itens=itens,
                    data_iso=data_para_iso(nova_data) if nova_data else None,
                )
                print("Cardápio atualizado.")
            elif op == "4":
                excluir_cardapio(ler_numero("ID do cardápio: "))
                print("Cardápio excluído.")
            elif op == "0":
                return
            else:
                print("Opção inválida.")
        except (ValueError, LookupError, PermissionError) as erro:
            print("Erro:", erro)
