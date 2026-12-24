from datetime import date

from src.generar_bls import construir_bls


def test_se_leen_los_20_bl(bls):
    assert len(bls) == 20
    assert sum(b["tipo"] == "HOUSE" for b in bls.values()) == 8


def test_campos_de_un_house(bls):
    hbl = bls["RLG2611001"]
    assert hbl["tipo"] == "HOUSE"
    assert hbl["mbl_referencia"] == "PBL2611001"
    assert hbl["emisor"] == "RUTA LOGISTICA S.A.C."
    assert hbl["pol"] == "CNSHA" and hbl["pod"] == "PECLL"
    assert hbl["incoterm"] == "FOB" and hbl["flete"] == "COLLECT"
    assert hbl["fecha_embarque"] == date(2026, 11, 2)
    assert len(hbl["contenedores"]) == 1


def test_lo_extraido_coincide_con_lo_generado(bls):
    """Compara cada PDF leído contra los datos con los que se dibujó."""
    for original in construir_bls():
        leido = bls[original.numero]
        assert leido["buque"] == original.buque
        assert leido["viaje"] == original.viaje
        assert [c["numero"] for c in leido["contenedores"]] == [c.numero for c in original.contenedores]
        assert [c["peso_kg"] for c in leido["contenedores"]] == [c.peso_kg for c in original.contenedores]
        esperado = original.shipper.nombre if original.shipper else None
        assert leido["shipper"] == esperado


def test_caja_vacia_queda_en_none(bls):
    assert bls["SCS2611009"]["consignee"] is None
    assert bls["SCS2611009"]["notify"] == "WEST COAST NATURAL FOODS LLC"
