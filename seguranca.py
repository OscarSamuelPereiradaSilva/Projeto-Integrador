"""Senhas criptografadas e controle de acesso (Parte do Oscar)."""

import hashlib
import hmac
import os

# Guarda o usuário que fez login (None = visitante, sem permissão de edição).
SESSAO = {"usuario": None}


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
