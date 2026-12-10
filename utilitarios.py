"""Funções auxiliares de validação e formatação (Parte do Oscar)."""

from datetime import datetime

from config import REFEICOES


def agora():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def data_para_iso(texto):
    """Converte DD/MM/AAAA para AAAA-MM-DD (formato guardado no arquivo)."""
    try:
        return datetime.strptime(texto.strip(), "%d/%m/%Y").date().isoformat()
    except ValueError:
        raise ValueError("Data inválida. Use o formato DD/MM/AAAA.")


def iso_para_data(iso):
    return datetime.strptime(iso, "%Y-%m-%d").strftime("%d/%m/%Y")


def validar_refeicao(refeicao):
    if refeicao not in REFEICOES:
        raise ValueError("Refeição inválida. Use: cafe, almoco ou jantar.")


def limpar_texto(texto, nome_campo, minimo=1, maximo=200):
    texto = (texto or "").strip()
    if len(texto) < minimo:
        raise ValueError(f"{nome_campo}: informe pelo menos {minimo} caractere(s).")
    if len(texto) > maximo:
        raise ValueError(f"{nome_campo}: máximo de {maximo} caracteres.")
    return texto


def ler_numero(texto):
    valor = input(texto).strip()
    if not valor.isdigit():
        raise ValueError("Digite um número válido.")
    return int(valor)
