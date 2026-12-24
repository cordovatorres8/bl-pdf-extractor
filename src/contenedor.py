"""Dígito de control de contenedores según la norma ISO 6346.

Un número de contenedor tiene 4 letras (código de dueño + categoría, casi siempre
termina en U), 6 dígitos de serie y 1 dígito de control. Ejemplo: CSQU3054383.
"""
import re

PATRON_CONTENEDOR = re.compile(r"^[A-Z]{3}[UJZ]\d{7}$")


def _valores_letras() -> dict[str, int]:
    """A=10, B=12, ... saltando los múltiplos de 11 (11, 22, 33)."""
    valores, valor = {}, 10
    for letra in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        if valor % 11 == 0:
            valor += 1
        valores[letra] = valor
        valor += 1
    return valores


VALORES = _valores_letras()


def digito_control(primeros_10: str) -> int:
    """Calcula el dígito de control a partir de los 10 primeros caracteres."""
    if len(primeros_10) != 10:
        raise ValueError("Se esperan 10 caracteres, por ejemplo CSQU305438")
    total = 0
    for i, caracter in enumerate(primeros_10.upper()):
        valor = VALORES[caracter] if caracter.isalpha() else int(caracter)
        total += valor * 2**i
    return total % 11 % 10


def es_valido(numero: str) -> bool:
    """True si el formato es correcto y el último dígito coincide con el calculado."""
    numero = numero.strip().upper()
    if not PATRON_CONTENEDOR.match(numero):
        return False
    return digito_control(numero[:10]) == int(numero[10])


def completar(primeros_10: str) -> str:
    """Devuelve el número completo con su dígito de control."""
    return primeros_10.upper() + str(digito_control(primeros_10))
