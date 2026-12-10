"""CRUD de produtos, os alimentos dos cardápios (Parte do David)."""

import armazenamento
import seguranca
from utilitarios import ler_numero, limpar_texto

ENTIDADE = "produtos"


def _nome_igual(a, b):
    return a.casefold() == b.casefold()


def criar_produto(nome):
    """CREATE."""
    seguranca.exigir_login()
    nome = limpar_texto(nome, "Nome do produto", 2, 80)
    registros = armazenamento.carregar(ENTIDADE)
    if any(_nome_igual(p["nome"], nome) for p in registros):
        raise ValueError("Esse produto já está cadastrado.")
    novo = {"id": armazenamento.proximo_id(registros), "nome": nome}
    registros.append(novo)
    armazenamento.salvar(ENTIDADE, registros)
    return novo["id"]


def listar_produtos():
    """READ."""
    registros = armazenamento.carregar(ENTIDADE)
    return sorted(registros, key=lambda p: p["nome"].lower())


def atualizar_produto(produto_id, novo_nome):
    """UPDATE."""
    seguranca.exigir_login()
    novo_nome = limpar_texto(novo_nome, "Nome do produto", 2, 80)
    registros = armazenamento.carregar(ENTIDADE)
    alvo = next((p for p in registros if p["id"] == produto_id), None)
    if alvo is None:
        raise LookupError("Produto não encontrado.")
    if any(p["id"] != produto_id and _nome_igual(p["nome"], novo_nome) for p in registros):
        raise ValueError("Já existe outro produto com esse nome.")
    alvo["nome"] = novo_nome
    armazenamento.salvar(ENTIDADE, registros)


def excluir_produto(produto_id):
    """DELETE. Recusa se o produto ainda faz parte de algum cardápio."""
    seguranca.exigir_login()
    registros = armazenamento.carregar(ENTIDADE)
    if not any(p["id"] == produto_id for p in registros):
        raise LookupError("Produto não encontrado.")
    em_uso = any(
        produto_id in c["produto_ids"] for c in armazenamento.carregar("cardapios")
    )
    if em_uso:
        raise ValueError("Produto em uso em algum cardápio; remova-o de lá antes.")
    registros = [p for p in registros if p["id"] != produto_id]
    armazenamento.salvar(ENTIDADE, registros)


def obter_ou_criar_produto(registros, nome):
    """Devolve o id do produto com esse nome; cria na lista (em memória) se não existir.

    Quem chama é responsável por salvar a lista depois.
    """
    nome = limpar_texto(nome, "Item", 2, 80)
    for p in registros:
        if _nome_igual(p["nome"], nome):
            return p["id"]
    novo = {"id": armazenamento.proximo_id(registros), "nome": nome}
    registros.append(novo)
    return novo["id"]


def menu_produtos():
    while True:
        print("\n--- Produtos ---")
        print("1) Cadastrar  2) Listar  3) Renomear  4) Excluir  0) Voltar")
        op = input("Opção: ").strip()
        try:
            if op == "1":
                criar_produto(input("Nome: "))
                print("Produto cadastrado.")
            elif op == "2":
                for p in listar_produtos():
                    print(f"[{p['id']}] {p['nome']}")
            elif op == "3":
                atualizar_produto(ler_numero("ID do produto: "), input("Novo nome: "))
                print("Produto atualizado.")
            elif op == "4":
                excluir_produto(ler_numero("ID do produto: "))
                print("Produto excluído.")
            elif op == "0":
                return
            else:
                print("Opção inválida.")
        except (ValueError, LookupError, PermissionError) as erro:
            print("Erro:", erro)
