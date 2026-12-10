"""CRUD de avisos: horários e comunicados do refeitório (Parte do Gustavo)."""

import armazenamento
import seguranca
from utilitarios import agora, ler_numero, limpar_texto

ENTIDADE = "avisos"


def criar_aviso(titulo, texto):
    """CREATE (RF06)."""
    seguranca.exigir_login()
    titulo = limpar_texto(titulo, "Título", 3, 80)
    texto = limpar_texto(texto, "Texto", 3, 500)
    registros = armazenamento.carregar(ENTIDADE)
    novo = {
        "id": armazenamento.proximo_id(registros),
        "titulo": titulo,
        "texto": texto,
        "criado_em": agora(),
    }
    registros.append(novo)
    armazenamento.salvar(ENTIDADE, registros)
    return novo["id"]


def listar_avisos():
    """READ. Público; os mais recentes aparecem primeiro."""
    return sorted(armazenamento.carregar(ENTIDADE), key=lambda a: a["id"], reverse=True)


def atualizar_aviso(aviso_id, titulo, texto):
    """UPDATE."""
    seguranca.exigir_login()
    titulo = limpar_texto(titulo, "Título", 3, 80)
    texto = limpar_texto(texto, "Texto", 3, 500)
    registros = armazenamento.carregar(ENTIDADE)
    alvo = next((a for a in registros if a["id"] == aviso_id), None)
    if alvo is None:
        raise LookupError("Aviso não encontrado.")
    alvo["titulo"] = titulo
    alvo["texto"] = texto
    armazenamento.salvar(ENTIDADE, registros)


def excluir_aviso(aviso_id):
    """DELETE."""
    seguranca.exigir_login()
    registros = armazenamento.carregar(ENTIDADE)
    restantes = [a for a in registros if a["id"] != aviso_id]
    if len(restantes) == len(registros):
        raise LookupError("Aviso não encontrado.")
    armazenamento.salvar(ENTIDADE, restantes)


def mostrar_avisos(avisos):
    if not avisos:
        print("Nenhum aviso publicado.")
    for a in avisos:
        print(f"[{a['id']}] {a['titulo']} ({a['criado_em']})\n    {a['texto']}")


def menu_avisos():
    while True:
        print("\n--- Avisos e horários ---")
        print("1) Publicar  2) Listar  3) Editar  4) Excluir  0) Voltar")
        op = input("Opção: ").strip()
        try:
            if op == "1":
                criar_aviso(input("Título: "), input("Texto: "))
                print("Aviso publicado.")
            elif op == "2":
                mostrar_avisos(listar_avisos())
            elif op == "3":
                atualizar_aviso(
                    ler_numero("ID do aviso: "), input("Novo título: "), input("Novo texto: ")
                )
                print("Aviso atualizado.")
            elif op == "4":
                excluir_aviso(ler_numero("ID do aviso: "))
                print("Aviso excluído.")
            elif op == "0":
                return
            else:
                print("Opção inválida.")
        except (ValueError, LookupError, PermissionError) as erro:
            print("Erro:", erro)
