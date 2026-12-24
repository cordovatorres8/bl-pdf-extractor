"""Rutas y parámetros del proyecto."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CARPETA_BLS = RAIZ / "data" / "bls"
CARPETA_REPORTES = RAIZ / "reports"
CARPETA_IMG = CARPETA_REPORTES / "img"

# Incoterms 2020 (Cámara de Comercio Internacional).
INCOTERMS_2020 = {"EXW", "FCA", "FAS", "FOB", "CFR", "CIF", "CPT", "CIP", "DAP", "DPU", "DDP"}

# Regla práctica: en los grupos E y F el comprador contrata el flete principal
# (el BL suele decir COLLECT); en los grupos C y D lo paga el vendedor (PREPAID).
FLETE_ESPERADO = {
    "EXW": "COLLECT", "FCA": "COLLECT", "FAS": "COLLECT", "FOB": "COLLECT",
    "CFR": "PREPAID", "CIF": "PREPAID", "CPT": "PREPAID", "CIP": "PREPAID",
    "DAP": "PREPAID", "DPU": "PREPAID", "DDP": "PREPAID",
}

# Carga máxima referencial por tipo de contenedor, en kg (varía por equipo y naviera).
CARGA_MAXIMA_KG = {"20GP": 28_000, "40GP": 26_500, "40HC": 26_500}

# Diferencia permitida entre el peso total declarado y la suma de contenedores.
TOLERANCIA_PESO_KG = 0.5
