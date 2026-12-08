"""
CRUD - Site Cardápio IF Baiano (Projeto Integrador)
Campus Senhor do Bonfim

Programa de console que implementa as operações CRUD (Create, Read, Update,
Delete) do projeto, usando apenas a biblioteca padrão do Python e o banco
SQLite (arquivo cardapio_ifbaiano.db, criado automaticamente).

Entidades: usuario, produto, cardapio, item (cardápio x produto), aviso e
sugestao.

Regras de negócio aplicadas (conforme o documento de requisitos):
- Só usuário autorizado (com login) cadastra, edita ou exclui informações.
- A consulta do cardápio e o envio de sugestões não exigem cadastro.
- Cada refeição (café, almoço, jantar) tem no máximo um cardápio por data.
- As senhas são guardadas criptografadas (hash PBKDF2 com sal), nunca em texto.

Como executar:  python crud_cardapio_ifbaiano.py
"""

import getpass
import hashlib
import hmac
import os
import sqlite3
from datetime import date, datetime

ARQUIVO_BANCO = "cardapio_ifbaiano.db"
REFEICOES = ("cafe", "almoco", "jantar")
NOMES_REFEICAO = {"cafe": "Café da manhã", "almoco": "Almoço", "jantar": "Jantar"}

# Guarda o usuário que fez login (None = visitante, sem permissão de edição).
SESSAO = {"usuario": None}


# ----------------------------------------------------------------------------
# Banco de dados (DDL)
# ----------------------------------------------------------------------------
def conectar(caminho=ARQUIVO_BANCO):
    """Abre a conexão com o SQLite e ativa as chaves estrangeiras."""
    con = sqlite3.connect(caminho)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def criar_tabelas(con):
    """Cria as tabelas, caso ainda não existam."""
    con.executescript(
        """
        CREATE TABLE IF NOT EXISTS usuario (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            nome       TEXT NOT NULL,
            login      TEXT NOT NULL UNIQUE,
            senha_hash TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS produto (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS cardapio (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            data     TEXT NOT NULL,
            refeicao TEXT NOT NULL CHECK (refeicao IN ('cafe', 'almoco', 'jantar')),
            UNIQUE (data, refeicao)
        );

        CREATE TABLE IF NOT EXISTS item (
            cardapio_id INTEGER NOT NULL
                REFERENCES cardapio(id) ON DELETE CASCADE,
            produto_id  INTEGER NOT NULL
                REFERENCES produto(id) ON DELETE RESTRICT,
            PRIMARY KEY (cardapio_id, produto_id)
        );

        CREATE TABLE IF NOT EXISTS aviso (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo    TEXT NOT NULL,
            texto     TEXT NOT NULL,
            criado_em TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS sugestao (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            mensagem  TEXT NOT NULL,
            criado_em TEXT NOT NULL
        );
        """
    )
    con.commit()


# ----------------------------------------------------------------------------
# Funções auxiliares
# ----------------------------------------------------------------------------
def agora():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def data_para_iso(texto):
    """Converte DD/MM/AAAA para AAAA-MM-DD (formato guardado no banco)."""
    try:
        return datetime.strptime(texto.strip(), "%d/%m/%Y").date().isoformat()
    except ValueError:
        raise ValueError("Data inválida. Use o formato DD/MM/AAAA.")


def iso_para_data(iso):
    return datetime.strptime(iso, "%Y-%m-%d").strftime("%d/%m/%Y")


def validar_refeicao(refeicao):
    if refeicao not in REFEICOES:
        raise ValueError("Refeição inválida. Use: cafe, almoco ou jantar.")


def exigir_login():
    """Recusa a operação quando não há usuário autorizado logado (RF03)."""
    if SESSAO["usuario"] is None:
        raise PermissionError("Acesso negado: faça login para editar informações.")


def hash_senha(senha, sal=None):
    """Gera 'sal$hash' com PBKDF2-SHA256; a senha nunca é guardada em texto."""
    sal = sal or os.urandom(16)
    h = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), sal, 200_000)
    return sal.hex() + "$" + h.hex()


def verificar_senha(senha, guardado):
    sal_hex, hash_hex = guardado.split("$")
    novo = hash_senha(senha, bytes.fromhex(sal_hex)).split("$")[1]
    return hmac.compare_digest(novo, hash_hex)


def limpar_texto(texto, nome_campo, minimo=1, maximo=200):
    texto = (texto or "").strip()
    if len(texto) < minimo:
        raise ValueError(f"{nome_campo}: informe pelo menos {minimo} caractere(s).")
    if len(texto) > maximo:
        raise ValueError(f"{nome_campo}: máximo de {maximo} caracteres.")
    return texto


# ----------------------------------------------------------------------------
# USUÁRIO (login da área de edição)
# ----------------------------------------------------------------------------
def existe_usuario(con):
    return con.execute("SELECT COUNT(*) FROM usuario").fetchone()[0] > 0


def criar_usuario(con, nome, login, senha):
    """CREATE. O primeiro usuário pode ser criado sem login; os demais exigem."""
    if existe_usuario(con):
        exigir_login()
    nome = limpar_texto(nome, "Nome", 2, 80)
    login = limpar_texto(login, "Login", 3, 30).lower()
    if len(senha) < 6:
        raise ValueError("A senha deve ter pelo menos 6 caracteres.")
    try:
        cur = con.execute(
            "INSERT INTO usuario (nome, login, senha_hash) VALUES (?, ?, ?)",
            (nome, login, hash_senha(senha)),
        )
    except sqlite3.IntegrityError:
        raise ValueError("Já existe um usuário com esse login.")
    con.commit()
    return cur.lastrowid


def autenticar(con, login, senha):
    """Retorna o usuário se login e senha conferem; caso contrário, None."""
    linha = con.execute(
        "SELECT * FROM usuario WHERE login = ?", ((login or "").strip().lower(),)
    ).fetchone()
    if linha and verificar_senha(senha, linha["senha_hash"]):
        return linha
    return None


def listar_usuarios(con):
    """READ."""
    exigir_login()
    return con.execute("SELECT id, nome, login FROM usuario ORDER BY nome").fetchall()


# ----------------------------------------------------------------------------
# PRODUTO (alimentos que compõem os cardápios)
# ----------------------------------------------------------------------------
def criar_produto(con, nome):
    """CREATE."""
    exigir_login()
    nome = limpar_texto(nome, "Nome do produto", 2, 80)
    try:
        cur = con.execute("INSERT INTO produto (nome) VALUES (?)", (nome,))
    except sqlite3.IntegrityError:
        raise ValueError("Esse produto já está cadastrado.")
    con.commit()
    return cur.lastrowid


def listar_produtos(con):
    """READ."""
    return con.execute("SELECT id, nome FROM produto ORDER BY nome").fetchall()


def atualizar_produto(con, produto_id, novo_nome):
    """UPDATE."""
    exigir_login()
    novo_nome = limpar_texto(novo_nome, "Nome do produto", 2, 80)
    try:
        cur = con.execute(
            "UPDATE produto SET nome = ? WHERE id = ?", (novo_nome, produto_id)
        )
    except sqlite3.IntegrityError:
        raise ValueError("Já existe outro produto com esse nome.")
    if cur.rowcount == 0:
        raise LookupError("Produto não encontrado.")
    con.commit()


def excluir_produto(con, produto_id):
    """DELETE. Recusa se o produto ainda faz parte de algum cardápio."""
    exigir_login()
    try:
        cur = con.execute("DELETE FROM produto WHERE id = ?", (produto_id,))
    except sqlite3.IntegrityError:
        raise ValueError("Produto em uso em algum cardápio; remova-o de lá antes.")
    if cur.rowcount == 0:
        raise LookupError("Produto não encontrado.")
    con.commit()


def _obter_ou_criar_produto(con, nome):
    nome = limpar_texto(nome, "Item", 2, 80)
    linha = con.execute(
        "SELECT id FROM produto WHERE nome = ? COLLATE NOCASE", (nome,)
    ).fetchone()
    if linha:
        return linha["id"]
    return con.execute("INSERT INTO produto (nome) VALUES (?)", (nome,)).lastrowid


# ----------------------------------------------------------------------------
# CARDÁPIO (data + refeição + itens)
# ----------------------------------------------------------------------------
def _gravar_itens(con, cardapio_id, itens):
    nomes = [i.strip() for i in itens if i and i.strip()]
    if not nomes:
        raise ValueError("Informe pelo menos um item para o cardápio.")
    con.execute("DELETE FROM item WHERE cardapio_id = ?", (cardapio_id,))
    for nome in nomes:
        produto_id = _obter_ou_criar_produto(con, nome)
        con.execute(
            "INSERT OR IGNORE INTO item (cardapio_id, produto_id) VALUES (?, ?)",
            (cardapio_id, produto_id),
        )


def criar_cardapio(con, data_iso, refeicao, itens):
    """CREATE (RF01). Recusa duas refeições iguais na mesma data (RN)."""
    exigir_login()
    validar_refeicao(refeicao)
    try:
        cur = con.execute(
            "INSERT INTO cardapio (data, refeicao) VALUES (?, ?)", (data_iso, refeicao)
        )
    except sqlite3.IntegrityError:
        con.rollback()
        raise ValueError("Já existe cardápio para essa refeição nessa data.")
    try:
        _gravar_itens(con, cur.lastrowid, itens)
    except ValueError:
        con.rollback()
        raise
    con.commit()
    return cur.lastrowid


def ler_cardapios(con, data_iso=None, refeicao=None):
    """READ (RF02/RF05). Público: não exige login."""
    sql = "SELECT id, data, refeicao FROM cardapio WHERE 1=1"
    params = []
    if data_iso:
        sql += " AND data = ?"
        params.append(data_iso)
    if refeicao:
        validar_refeicao(refeicao)
        sql += " AND refeicao = ?"
        params.append(refeicao)
    sql += " ORDER BY data, CASE refeicao WHEN 'cafe' THEN 1 WHEN 'almoco' THEN 2 ELSE 3 END"
    resultado = []
    for c in con.execute(sql, params).fetchall():
        itens = con.execute(
            "SELECT p.nome FROM item i JOIN produto p ON p.id = i.produto_id "
            "WHERE i.cardapio_id = ? ORDER BY p.nome",
            (c["id"],),
        ).fetchall()
        resultado.append(
            {
                "id": c["id"],
                "data": c["data"],
                "refeicao": c["refeicao"],
                "itens": [i["nome"] for i in itens],
            }
        )
    return resultado


def cardapio_do_dia(con):
    """Cardápio da data atual (página inicial)."""
    return ler_cardapios(con, data_iso=date.today().isoformat())


def atualizar_cardapio(con, cardapio_id, itens=None, data_iso=None, refeicao=None):
    """UPDATE (RF04). Troca os itens e/ou a data e a refeição."""
    exigir_login()
    atual = con.execute("SELECT * FROM cardapio WHERE id = ?", (cardapio_id,)).fetchone()
    if not atual:
        raise LookupError("Cardápio não encontrado.")
    nova_data = data_iso or atual["data"]
    nova_ref = refeicao or atual["refeicao"]
    validar_refeicao(nova_ref)
    try:
        con.execute(
            "UPDATE cardapio SET data = ?, refeicao = ? WHERE id = ?",
            (nova_data, nova_ref, cardapio_id),
        )
        if itens is not None:
            _gravar_itens(con, cardapio_id, itens)
    except sqlite3.IntegrityError:
        con.rollback()
        raise ValueError("Já existe cardápio para essa refeição nessa data.")
    except ValueError:
        con.rollback()
        raise
    con.commit()


def excluir_cardapio(con, cardapio_id):
    """DELETE (RF04). Os itens do cardápio são removidos junto (CASCADE)."""
    exigir_login()
    cur = con.execute("DELETE FROM cardapio WHERE id = ?", (cardapio_id,))
    if cur.rowcount == 0:
        raise LookupError("Cardápio não encontrado.")
    con.commit()


# ----------------------------------------------------------------------------
# AVISO (horários e comunicados do refeitório)
# ----------------------------------------------------------------------------
def criar_aviso(con, titulo, texto):
    """CREATE (RF06)."""
    exigir_login()
    titulo = limpar_texto(titulo, "Título", 3, 80)
    texto = limpar_texto(texto, "Texto", 3, 500)
    cur = con.execute(
        "INSERT INTO aviso (titulo, texto, criado_em) VALUES (?, ?, ?)",
        (titulo, texto, agora()),
    )
    con.commit()
    return cur.lastrowid


def listar_avisos(con):
    """READ. Público; os mais recentes aparecem primeiro."""
    return con.execute(
        "SELECT id, titulo, texto, criado_em FROM aviso ORDER BY id DESC"
    ).fetchall()


def atualizar_aviso(con, aviso_id, titulo, texto):
    """UPDATE."""
    exigir_login()
    titulo = limpar_texto(titulo, "Título", 3, 80)
    texto = limpar_texto(texto, "Texto", 3, 500)
    cur = con.execute(
        "UPDATE aviso SET titulo = ?, texto = ? WHERE id = ?", (titulo, texto, aviso_id)
    )
    if cur.rowcount == 0:
        raise LookupError("Aviso não encontrado.")
    con.commit()


def excluir_aviso(con, aviso_id):
    """DELETE."""
    exigir_login()
    cur = con.execute("DELETE FROM aviso WHERE id = ?", (aviso_id,))
    if cur.rowcount == 0:
        raise LookupError("Aviso não encontrado.")
    con.commit()


# ----------------------------------------------------------------------------
# SUGESTÃO (sem cadastro e sem dados pessoais, por causa da LGPD)
# ----------------------------------------------------------------------------
def criar_sugestao(con, mensagem):
    """CREATE (RF07). Público: não exige login e não pede dados pessoais."""
    mensagem = limpar_texto(mensagem, "Mensagem", 5, 500)
    cur = con.execute(
        "INSERT INTO sugestao (mensagem, criado_em) VALUES (?, ?)", (mensagem, agora())
    )
    con.commit()
    return cur.lastrowid


def listar_sugestoes(con):
    """READ (RF08). Só usuário autorizado."""
    exigir_login()
    return con.execute(
        "SELECT id, mensagem, criado_em FROM sugestao ORDER BY id DESC"
    ).fetchall()


def excluir_sugestao(con, sugestao_id):
    """DELETE. Útil para remover spam ou mensagens já tratadas."""
    exigir_login()
    cur = con.execute("DELETE FROM sugestao WHERE id = ?", (sugestao_id,))
    if cur.rowcount == 0:
        raise LookupError("Sugestão não encontrada.")
    con.commit()


# ----------------------------------------------------------------------------
# Interface de console
# ----------------------------------------------------------------------------
def ler_numero(texto):
    valor = input(texto).strip()
    if not valor.isdigit():
        raise ValueError("Digite um número válido.")
    return int(valor)


def escolher_refeicao():
    print("Refeição: 1) Café da manhã  2) Almoço  3) Jantar")
    opcoes = {"1": "cafe", "2": "almoco", "3": "jantar"}
    escolha = input("Escolha: ").strip()
    if escolha not in opcoes:
        raise ValueError("Opção de refeição inválida.")
    return opcoes[escolha]


def mostrar_cardapios(lista):
    if not lista:
        print("Nenhum cardápio encontrado.")
        return
    for c in lista:
        print(
            f"[{c['id']}] {iso_para_data(c['data'])} - {NOMES_REFEICAO[c['refeicao']]}: "
            + ", ".join(c["itens"])
        )


def mostrar_avisos(avisos):
    if not avisos:
        print("Nenhum aviso publicado.")
    for a in avisos:
        print(f"[{a['id']}] {a['titulo']} ({a['criado_em']})\n    {a['texto']}")


def ler_itens():
    bruto = input("Itens separados por vírgula (ex.: Arroz, Feijão, Frango): ")
    return [i.strip() for i in bruto.split(",")]


def menu_cardapios(con):
    while True:
        print("\n--- Cardápios ---")
        print("1) Cadastrar  2) Listar  3) Editar  4) Excluir  0) Voltar")
        op = input("Opção: ").strip()
        try:
            if op == "1":
                data = data_para_iso(input("Data (DD/MM/AAAA): "))
                criar_cardapio(con, data, escolher_refeicao(), ler_itens())
                print("Cardápio cadastrado.")
            elif op == "2":
                mostrar_cardapios(ler_cardapios(con))
            elif op == "3":
                cid = ler_numero("ID do cardápio: ")
                novos = input("Novos itens (Enter para manter os atuais): ").strip()
                itens = [i.strip() for i in novos.split(",")] if novos else None
                nova_data = input("Nova data DD/MM/AAAA (Enter para manter): ").strip()
                atualizar_cardapio(
                    con, cid, itens=itens,
                    data_iso=data_para_iso(nova_data) if nova_data else None,
                )
                print("Cardápio atualizado.")
            elif op == "4":
                excluir_cardapio(con, ler_numero("ID do cardápio: "))
                print("Cardápio excluído.")
            elif op == "0":
                return
            else:
                print("Opção inválida.")
        except (ValueError, LookupError, PermissionError) as erro:
            print("Erro:", erro)


def menu_avisos(con):
    while True:
        print("\n--- Avisos e horários ---")
        print("1) Publicar  2) Listar  3) Editar  4) Excluir  0) Voltar")
        op = input("Opção: ").strip()
        try:
            if op == "1":
                criar_aviso(con, input("Título: "), input("Texto: "))
                print("Aviso publicado.")
            elif op == "2":
                mostrar_avisos(listar_avisos(con))
            elif op == "3":
                atualizar_aviso(
                    con, ler_numero("ID do aviso: "), input("Novo título: "), input("Novo texto: ")
                )
                print("Aviso atualizado.")
            elif op == "4":
                excluir_aviso(con, ler_numero("ID do aviso: "))
                print("Aviso excluído.")
            elif op == "0":
                return
            else:
                print("Opção inválida.")
        except (ValueError, LookupError, PermissionError) as erro:
            print("Erro:", erro)


def menu_produtos(con):
    while True:
        print("\n--- Produtos ---")
        print("1) Cadastrar  2) Listar  3) Renomear  4) Excluir  0) Voltar")
        op = input("Opção: ").strip()
        try:
            if op == "1":
                criar_produto(con, input("Nome: "))
                print("Produto cadastrado.")
            elif op == "2":
                for p in listar_produtos(con):
                    print(f"[{p['id']}] {p['nome']}")
            elif op == "3":
                atualizar_produto(con, ler_numero("ID do produto: "), input("Novo nome: "))
                print("Produto atualizado.")
            elif op == "4":
                excluir_produto(con, ler_numero("ID do produto: "))
                print("Produto excluído.")
            elif op == "0":
                return
            else:
                print("Opção inválida.")
        except (ValueError, LookupError, PermissionError) as erro:
            print("Erro:", erro)


def menu_sugestoes(con):
    while True:
        print("\n--- Sugestões recebidas ---")
        print("1) Listar  2) Excluir  0) Voltar")
        op = input("Opção: ").strip()
        try:
            if op == "1":
                for s in listar_sugestoes(con):
                    print(f"[{s['id']}] {s['criado_em']}: {s['mensagem']}")
            elif op == "2":
                excluir_sugestao(con, ler_numero("ID da sugestão: "))
                print("Sugestão excluída.")
            elif op == "0":
                return
            else:
                print("Opção inválida.")
        except (ValueError, LookupError, PermissionError) as erro:
            print("Erro:", erro)


def menu_usuarios(con):
    while True:
        print("\n--- Usuários autorizados ---")
        print("1) Cadastrar  2) Listar  0) Voltar")
        op = input("Opção: ").strip()
        try:
            if op == "1":
                criar_usuario(
                    con, input("Nome: "), input("Login: "), getpass.getpass("Senha: ")
                )
                print("Usuário cadastrado.")
            elif op == "2":
                for u in listar_usuarios(con):
                    print(f"[{u['id']}] {u['nome']} ({u['login']})")
            elif op == "0":
                return
            else:
                print("Opção inválida.")
        except (ValueError, LookupError, PermissionError) as erro:
            print("Erro:", erro)


def menu_edicao(con):
    """Área de edição: só chega aqui quem fez login."""
    while True:
        print(f"\n=== Área de edição (usuário: {SESSAO['usuario']['nome']}) ===")
        print("1) Cardápios  2) Avisos e horários  3) Produtos")
        print("4) Sugestões recebidas  5) Usuários  0) Sair da área de edição")
        op = input("Opção: ").strip()
        if op == "1":
            menu_cardapios(con)
        elif op == "2":
            menu_avisos(con)
        elif op == "3":
            menu_produtos(con)
        elif op == "4":
            menu_sugestoes(con)
        elif op == "5":
            menu_usuarios(con)
        elif op == "0":
            SESSAO["usuario"] = None
            return
        else:
            print("Opção inválida.")


def primeiro_acesso(con):
    """Se não houver nenhum usuário, cria o primeiro administrador."""
    if existe_usuario(con):
        return
    print("Primeiro acesso: cadastre o usuário autorizado inicial.")
    while True:
        try:
            criar_usuario(
                con, input("Nome: "), input("Login: "), getpass.getpass("Senha (mín. 6): ")
            )
            print("Usuário criado.")
            return
        except ValueError as erro:
            print("Erro:", erro)


def menu_publico(con):
    """Tela inicial: qualquer pessoa pode consultar e enviar sugestões."""
    while True:
        print("\n=== Site Cardápio IF Baiano - Campus Senhor do Bonfim ===")
        print("1) Cardápio de hoje")
        print("2) Consultar cardápio por data")
        print("3) Avisos e horários")
        print("4) Enviar sugestão ou correção")
        print("5) Entrar na área de edição (login)")
        print("0) Sair")
        op = input("Opção: ").strip()
        try:
            if op == "1":
                mostrar_cardapios(cardapio_do_dia(con))
            elif op == "2":
                data = data_para_iso(input("Data (DD/MM/AAAA): "))
                mostrar_cardapios(ler_cardapios(con, data_iso=data))
            elif op == "3":
                mostrar_avisos(listar_avisos(con))
            elif op == "4":
                criar_sugestao(con, input("Sua mensagem (sem dados pessoais): "))
                print("Sugestão enviada. Obrigado!")
            elif op == "5":
                usuario = autenticar(con, input("Login: "), getpass.getpass("Senha: "))
                if usuario:
                    SESSAO["usuario"] = usuario
                    menu_edicao(con)
                else:
                    print("Login ou senha incorretos.")
            elif op == "0":
                print("Até logo!")
                return
            else:
                print("Opção inválida.")
        except (ValueError, LookupError, PermissionError) as erro:
            print("Erro:", erro)


def main():
    con = conectar()
    criar_tabelas(con)
    primeiro_acesso(con)
    menu_publico(con)
    con.close()


if __name__ == "__main__":
    main()
