import pytest

from src.contenedor import completar, digito_control, es_valido


@pytest.mark.parametrize("numero", ["CSQU3054383", "MSKU9070323"])
def test_numeros_validos(numero):
    assert es_valido(numero)


@pytest.mark.parametrize("numero", ["CSQU3054384", "CSQU305438", "1234567890A", "CSQX3054383"])
def test_numeros_invalidos(numero):
    assert not es_valido(numero)


def test_completar_agrega_el_digito():
    assert digito_control("CSQU305438") == 3
    assert completar("csqu305438") == "CSQU3054383"
