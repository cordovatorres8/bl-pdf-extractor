"""Reglas de validación sobre los BL extraídos.

Cada regla devuelve observaciones con la forma:
    {"bl_numero", "archivo", "regla", "severidad", "detalle"}
La severidad es "error" (hay que corregir el documento) o "advertencia"
(conviene revisarlo con el cliente o la naviera).
"""
from src.config import CARGA_MAXIMA_KG, FLETE_ESPERADO, INCOTERMS_2020, TOLERANCIA_PESO_KG
from src.contenedor import es_valido

CAMPOS_OBLIGATORIOS = [
    "bl_numero", "emisor", "shipper", "consignee", "buque", "viaje",
    "pol", "pod", "fecha_embarque", "flete", "descripcion", "total_peso_kg",
]

REGLAS = {
    "CAMPO_FALTANTE": "Falta un campo obligatorio",
    "DIGITO_CONTROL": "Dígito de control del contenedor inválido (ISO 6346)",
    "INCOTERM_INVALIDO": "El Incoterm no existe en Incoterms 2020",
    "FLETE_INCOTERM": "Flete PREPAID/COLLECT no cuadra con el Incoterm",
    "PESO_TOTAL": "El peso total no es la suma de los contenedores",
    "SOBREPESO": "Contenedor por encima de la carga máxima referencial",
    "HBL_SIN_MBL": "El HBL apunta a un MBL que no está en el lote",
    "CONTENEDOR_NO_EN_MBL": "El HBL declara un contenedor que no está en su MBL",
}


def _obs(bl: dict, regla: str, severidad: str, detalle: str) -> dict:
    return {"bl_numero": bl.get("bl_numero"), "archivo": bl["archivo"],
            "regla": regla, "severidad": severidad, "detalle": detalle}


def validar_campos(bl: dict) -> list[dict]:
    obligatorios = CAMPOS_OBLIGATORIOS + (["mbl_referencia"] if bl["tipo"] == "HOUSE" else [])
    obs = [_obs(bl, "CAMPO_FALTANTE", "error", f"No se encontró '{campo}'")
           for campo in obligatorios if bl.get(campo) in (None, "")]
    if not bl["contenedores"]:
        obs.append(_obs(bl, "CAMPO_FALTANTE", "error", "No se encontró ningún contenedor"))
    return obs


def validar_contenedores(bl: dict) -> list[dict]:
    obs = []
    for cont in bl["contenedores"]:
        if not es_valido(cont["numero"]):
            obs.append(_obs(bl, "DIGITO_CONTROL", "error", f"{cont['numero']} no pasa la verificación"))
        limite = CARGA_MAXIMA_KG.get(cont["tipo"])
        if limite and cont["peso_kg"] > limite:
            obs.append(_obs(bl, "SOBREPESO", "error",
                            f"{cont['numero']} ({cont['tipo']}) pesa {cont['peso_kg']:,.2f} kg; límite {limite:,} kg"))
    return obs


def validar_incoterm(bl: dict) -> list[dict]:
    incoterm = bl.get("incoterm")
    if not incoterm:  # muchos BL master no indican Incoterm; no es obligatorio
        return []
    if incoterm not in INCOTERMS_2020:
        return [_obs(bl, "INCOTERM_INVALIDO", "error", f"'{incoterm}' no es un Incoterm 2020")]
    esperado = FLETE_ESPERADO[incoterm]
    if bl.get("flete") and bl["flete"] != esperado:
        return [_obs(bl, "FLETE_INCOTERM", "advertencia",
                     f"{incoterm} suele ir con flete {esperado}, pero el BL dice {bl['flete']}")]
    return []


def validar_peso_total(bl: dict) -> list[dict]:
    if bl.get("total_peso_kg") is None or not bl["contenedores"]:
        return []
    suma = round(sum(c["peso_kg"] for c in bl["contenedores"]), 2)
    diferencia = bl["total_peso_kg"] - suma
    if abs(diferencia) > TOLERANCIA_PESO_KG:
        return [_obs(bl, "PESO_TOTAL", "error",
                     f"Declara {bl['total_peso_kg']:,.2f} kg y los contenedores suman {suma:,.2f} kg "
                     f"(diferencia {diferencia:+,.2f} kg)")]
    return []


def validar_house_vs_master(bls: list[dict]) -> list[dict]:
    """Cruza cada HBL con su MBL dentro del mismo lote."""
    masters = {b["bl_numero"]: b for b in bls if b["tipo"] == "MASTER" and b.get("bl_numero")}
    obs = []
    for hbl in (b for b in bls if b["tipo"] == "HOUSE"):
        ref = hbl.get("mbl_referencia")
        if not ref:
            continue  # ya lo reporta validar_campos
        mbl = masters.get(ref)
        if mbl is None:
            obs.append(_obs(hbl, "HBL_SIN_MBL", "error", f"No hay un MBL {ref} en el lote"))
            continue
        en_mbl = {c["numero"] for c in mbl["contenedores"]}
        for cont in hbl["contenedores"]:
            if cont["numero"] not in en_mbl:
                obs.append(_obs(hbl, "CONTENEDOR_NO_EN_MBL", "error",
                                f"{cont['numero']} no figura en el MBL {ref}"))
    return obs


def validar_lote(bls: list[dict]) -> list[dict]:
    obs = []
    for bl in bls:
        obs += validar_campos(bl)
        obs += validar_contenedores(bl)
        obs += validar_incoterm(bl)
        obs += validar_peso_total(bl)
    obs += validar_house_vs_master(bls)
    return obs
