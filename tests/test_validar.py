from src.validar import validar_incoterm, validar_lote, validar_peso_total


def test_detecta_los_ocho_errores_sembrados(bls):
    obs = validar_lote(list(bls.values()))
    encontrados = {(o["bl_numero"], o["regla"]) for o in obs}
    assert encontrados == {
        ("AOC2611004", "INCOTERM_INVALIDO"),
        ("AOC2611008", "PESO_TOTAL"),
        ("PBL2611007", "SOBREPESO"),
        ("SCS2611005", "FLETE_INCOTERM"),
        ("SCS2611006", "DIGITO_CONTROL"),
        ("SCS2611009", "CAMPO_FALTANTE"),
        ("CNP2611007", "HBL_SIN_MBL"),
        ("RLG2611008", "CONTENEDOR_NO_EN_MBL"),
    }


def _bl(**cambios):
    base = {"archivo": "x.pdf", "bl_numero": "X1", "tipo": "MASTER", "incoterm": "CIF",
            "flete": "PREPAID", "total_peso_kg": 100.0,
            "contenedores": [{"numero": "CSQU3054383", "tipo": "20GP", "peso_kg": 100.0}]}
    base.update(cambios)
    return base


def test_incoterm_y_flete():
    assert validar_incoterm(_bl()) == []
    assert validar_incoterm(_bl(incoterm=None)) == []
    assert validar_incoterm(_bl(incoterm="CNF"))[0]["regla"] == "INCOTERM_INVALIDO"
    assert validar_incoterm(_bl(incoterm="FOB"))[0]["severidad"] == "advertencia"


def test_peso_total_con_tolerancia():
    assert validar_peso_total(_bl(total_peso_kg=100.4)) == []
    assert validar_peso_total(_bl(total_peso_kg=101.0))[0]["regla"] == "PESO_TOTAL"
