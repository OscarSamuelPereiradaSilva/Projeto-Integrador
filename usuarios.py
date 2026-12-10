"""CRUD de usuários autorizados e login (Parte do Oscar)."""

import getpass

import armazenamento
import seguranca
from utilitarios import limpar_texto

ENTIDADE = "usuarios"


def existe_usuario():
    return len(armazenamento.carregar(ENTIDADE)) > 0


def criar_usuario(nome, login, senha):
    """CREATE. O primeiro usuário pode ser criado sem login; os demais exigem."""
    if existe_usuario():
        seguranca.exigir_login()
    nome = limpar_texto(nome, "Nome", 2, 80)
    login = limpar_texto(login, "Login", 3, 30).lower()
    if len(senha) < 6:
        raise ValueError("A senha deve ter pelo menos 6 caracteres.")
    registros = armazenamento.carregar(ENTIDADE)
    if any(u["login"] == login for u in registros):
        raise ValueError("Já existe um usuário com esse login.")
    novo = {
        "id": armazenamento.proximo_id(registros),
        "nome": nome,
        "login": login,
        "senha_hash": seguranca.hash_senha(senha),
    }
    registros.append(novo)
    armazenamento.salvar(ENTIDADE, registros)
    return novo["id"]


def autenticar(login, senha):
    """Retorna o usuário se login e senha conferem; caso contrário, None."""
    login = (login or "").strip().lower()
    for u in armazenamento.carregar(ENTIDADE):
        if u["login"] == login and seguranca.verificar_senha(senha, u["senha_hash"]):
            return u
    return None


def listar_usuarios():
    """READ."""
    seguranca.exigir_login()
    registros = armazenamento.carregar(ENTIDADE)
    return sorted(
        ({"id": u["id"], "nome": u["nome"], "login": u["login"]} for u in registros),
        key=lambda u: u["nome"].lower(),
    )


def fazer_login():
    usuario = autenticar(input("Login: "), getpass.getpass("Senha: "))
    if usuario is None:
        print("Login ou senha incorretos.")
        return
    seguranca.SESSAO["usuario"] = usuario
    print(f"Bem-vindo(a), {usuario['nome']}!")


def fazer_logout():
    seguranca.SESSAO["usuario"] = None
    print("Sessão encerrada.")


def menu_usuarios():
    while True:
        print("\n--- Usuários autorizados ---")
        print("1) Cadastrar  2) Listar  0) Voltar")
        op = input("Opção: ").strip()
        try:
            if op == "1":
                criar_usuario(
                    input("Nome: "), input("Login: "), getpass.getpass("Senha: ")
                )
                print("Usuário cadastrado.")
            elif op == "2":
                for u in listar_usuarios():
                    print(f"[{u['id']}] {u['nome']} ({u['login']})")
            elif op == "0":
                return
            else:
                print("Opção inválida.")
        except (ValueError, LookupError, PermissionError) as erro:
            print("Erro:", erro)
