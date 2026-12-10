"""
CRUD - Site Cardápio IF Baiano (Projeto Integrador) - Campus Senhor do Bonfim

Programa de console (apenas biblioteca padrão do Python). Os dados ficam em
arquivos .json na pasta dados/, criada automaticamente.

Como executar:  python main.py

Parte do Gustavo: menu principal e ligação entre os módulos.
"""

import getpass

import avisos
import cardapios
import produtos
import seguranca
import sugestoes
import usuarios
from utilitarios import data_para_iso


def primeiro_acesso():
    """Se ainda não há usuários, cria o primeiro (administrador)."""
    if usuarios.existe_usuario():
        return
    print("Primeiro acesso: cadastre o usuário autorizado inicial.")
    while True:
        try:
            usuarios.criar_usuario(
                input("Nome: "), input("Login: "), getpass.getpass("Senha: ")
            )
            print("Usuário criado. Faça login para continuar.")
            return
        except ValueError as erro:
            print("Erro:", erro)


def consultar_cardapios():
    try:
        data = input("Data DD/MM/AAAA (Enter para todas): ").strip()
        lista = cardapios.ler_cardapios(data_iso=data_para_iso(data) if data else None)
        cardapios.mostrar_cardapios(lista)
    except ValueError as erro:
        print("Erro:", erro)


def enviar_sugestao():
    try:
        sugestoes.criar_sugestao(input("Sua sugestão (anônima): "))
        print("Sugestão enviada. Obrigado!")
    except ValueError as erro:
        print("Erro:", erro)


def menu_visitante():
    print("\n=== Cardápio IF Baiano ===")
    print("1) Cardápio de hoje  2) Consultar por data  3) Avisos")
    print("4) Enviar sugestão  5) Entrar (login)  0) Sair")
    op = input("Opção: ").strip()
    if op == "1":
        cardapios.mostrar_cardapios(cardapios.cardapio_do_dia())
    elif op == "2":
        consultar_cardapios()
    elif op == "3":
        avisos.mostrar_avisos(avisos.listar_avisos())
    elif op == "4":
        enviar_sugestao()
    elif op == "5":
        usuarios.fazer_login()
    elif op == "0":
        return False
    else:
        print("Opção inválida.")
    return True


def menu_logado():
    nome = seguranca.SESSAO["usuario"]["nome"]
    print(f"\n=== Área de edição ({nome}) ===")
    print("1) Cardápios  2) Produtos  3) Avisos  4) Sugestões")
    print("5) Usuários  6) Sair da conta  0) Encerrar programa")
    op = input("Opção: ").strip()
    if op == "1":
        cardapios.menu_cardapios()
    elif op == "2":
        produtos.menu_produtos()
    elif op == "3":
        avisos.menu_avisos()
    elif op == "4":
        sugestoes.menu_sugestoes()
    elif op == "5":
        usuarios.menu_usuarios()
    elif op == "6":
        usuarios.fazer_logout()
    elif op == "0":
        return False
    else:
        print("Opção inválida.")
    return True


def main():
    primeiro_acesso()
    continuar = True
    while continuar:
        if seguranca.SESSAO["usuario"] is None:
            continuar = menu_visitante()
        else:
            continuar = menu_logado()
    print("Até logo!")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nEncerrado.")
