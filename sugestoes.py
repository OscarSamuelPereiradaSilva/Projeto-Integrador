"""Sugestões anônimas, sem dados pessoais por causa da LGPD (Parte do Gustavo)."""

import armazenamento
import seguranca
from utilitarios import agora, ler_numero, limpar_texto

ENTIDADE = "sugestoes"


def criar_sugestao(mensagem):
    """CREATE (RF07). Público: não exige login e não pede dados pessoais."""
    mensagem = limpar_texto(mensagem, "Mensagem", 5, 500)
    registros = armazenamento.carregar(ENTIDADE)
    nova = {
        "id": armazenamento.proximo_id(registros),
        "mensagem": mensagem,
        "criado_em": agora(),
    }
    registros.append(nova)
    armazenamento.salvar(ENTIDADE, registros)
    return nova["id"]


def listar_sugestoes():
    """READ (RF08). Só usuário autorizado."""
    seguranca.exigir_login()
    return sorted(armazenamento.carregar(ENTIDADE), key=lambda s: s["id"], reverse=True)


def excluir_sugestao(sugestao_id):
    """DELETE. Útil para remover spam ou mensagens já tratadas."""
    seguranca.exigir_login()
    registros = armazenamento.carregar(ENTIDADE)
    restantes = [s for s in registros if s["id"] != sugestao_id]
    if len(restantes) == len(registros):
        raise LookupError("Sugestão não encontrada.")
    armazenamento.salvar(ENTIDADE, restantes)


def menu_sugestoes():
    while True:
        print("\n--- Sugestões recebidas ---")
        print("1) Listar  2) Excluir  0) Voltar")
        op = input("Opção: ").strip()
        try:
            if op == "1":
                lista = listar_sugestoes()
                if not lista:
                    print("Nenhuma sugestão recebida.")
                for s in lista:
                    print(f"[{s['id']}] {s['criado_em']}: {s['mensagem']}")
            elif op == "2":
                excluir_sugestao(ler_numero("ID da sugestão: "))
                print("Sugestão excluída.")
            elif op == "0":
                return
            else:
                print("Opção inválida.")
        except (ValueError, LookupError, PermissionError) as erro:
            print("Erro:", erro)
