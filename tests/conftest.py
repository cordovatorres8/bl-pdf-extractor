import pytest

from src.config import CARPETA_BLS
from src.extraer import extraer_carpeta
from src.generar_bls import main as generar


@pytest.fixture(scope="session")
def bls():
    if not list(CARPETA_BLS.glob("*.pdf")):
        generar()
    return {bl["bl_numero"]: bl for bl in extraer_carpeta(CARPETA_BLS)}
