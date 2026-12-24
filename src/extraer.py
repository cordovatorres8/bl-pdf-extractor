"""Lee un BL en PDF y devuelve sus datos en un diccionario.

La idea es simple: pdfplumber saca el texto línea por línea y unas expresiones
regulares buscan cada campo por su etiqueta ("B/L No.:", "Port of Loading:", ...).
"""
import re
from datetime import date
from pathlib import Path

import pdfplumber

MESES = {m: i for i, m in enumerate(
    ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], start=1)}

# Campos de una sola línea: nombre del campo -> etiqueta en el PDF.
CAMPOS_LINEA = {
    "bl_numero": "B/L No.",
    "mbl_referencia": "Master B/L No.",
    "buque_viaje": "Vessel / Voyage",
    "pol": "Port of Loading",
    "pod": "Port of Discharge",
    "fecha_embarque": "Shipped on Board",
    "incoterm": "Incoterm",
    "flete": "Freight",
    "descripcion": "Description of Goods",
    "total_bultos": "Total Packages",
    "total_peso_kg": "Total Gross Weight (kg)",
    "total_cbm": "Total Measurement (CBM)",
}
# Cajas de varias líneas: etiqueta sola en una línea, luego nombre y dirección.
PARTES = {"shipper": "SHIPPER", "consignee": "CONSIGNEE", "notify": "NOTIFY PARTY"}
ETIQUETAS_CAJA = set(PARTES.values())

PATRON_FILA_CONTENEDOR = re.compile(
    r"^(?P<numero>[A-Z]{4}\d{7})\s+(?P<tipo>\d{2}[A-Z]{2})\s+(?P<precinto>\S+)\s+"
    r"(?P<bultos>[\d,]+)\s+(?P<peso_kg>[\d,]+\.\d+)\s+(?P<cbm>[\d,]+\.\d+)$"
)


def a_numero(texto: str | None) -> float | None:
    """'21,880.29' -> 21880.29"""
    if texto is None:
        return None
    return float(texto.replace(",", ""))


def a_fecha(texto: str | None) -> date | None:
    """'03-NOV-2026' -> date(2026, 11, 3)"""
    if not texto:
        return None
    dia, mes, anio = texto.split("-")
    return date(int(anio), MESES[mes.upper()], int(dia))


def leer_texto(ruta: Path) -> str:
    with pdfplumber.open(ruta) as pdf:
        return "\n".join(pagina.extract_text() or "" for pagina in pdf.pages)


def campo_linea(lineas: list[str], etiqueta: str) -> str | None:
    """Devuelve lo que viene después de 'etiqueta:' en la primera línea que la tenga."""
    patron = re.compile(rf"^{re.escape(etiqueta)}:\s*(.*)$")
    for linea in lineas:
        coincidencia = patron.match(linea)
        if coincidencia:
            return coincidencia.group(1).strip() or None
    return None


def campo_caja(lineas: list[str], etiqueta: str) -> tuple[str | None, str | None]:
    """Nombre y dirección de una caja como SHIPPER. Si la caja está vacía, (None, None)."""
    try:
        i = lineas.index(etiqueta)
    except ValueError:
        return None, None
    siguientes = lineas[i + 1:i + 3]
    if not siguientes or siguientes[0] in ETIQUETAS_CAJA or ":" in siguientes[0]:
        return None, None
    direccion = siguientes[1] if len(siguientes) > 1 and siguientes[1] not in ETIQUETAS_CAJA else None
    return siguientes[0], direccion


def extraer_bl(ruta: Path) -> dict:
    """Extrae los datos de un BL. Los campos que no aparecen quedan en None."""
    texto = leer_texto(ruta)
    lineas = [linea.strip() for linea in texto.splitlines() if linea.strip()]

    datos: dict = {"archivo": ruta.name}
    es_house = "HOUSE BILL OF LADING" in texto
    datos["tipo"] = "HOUSE" if es_house else "MASTER"
    titulo = "HOUSE BILL OF LADING" if es_house else "BILL OF LADING"
    datos["emisor"] = lineas[0].replace(titulo, "").strip() or None

    for campo, etiqueta in CAMPOS_LINEA.items():
        datos[campo] = campo_linea(lineas, etiqueta)

    for campo, etiqueta in PARTES.items():
        datos[campo], datos[f"{campo}_direccion"] = campo_caja(lineas, etiqueta)

    # "PACIFIC STAR / 2650E" -> buque y viaje
    buque_viaje = datos.pop("buque_viaje")
    if buque_viaje and "/" in buque_viaje:
        datos["buque"], datos["viaje"] = (p.strip() for p in buque_viaje.rsplit("/", 1))
    else:
        datos["buque"], datos["viaje"] = buque_viaje, None

    # "CNSHA SHANGHAI" -> código UN/LOCODE (5 letras) y nombre
    for puerto in ("pol", "pod"):
        valor = datos[puerto]
        datos[puerto] = valor.split()[0] if valor else None
        datos[f"{puerto}_nombre"] = valor.split(" ", 1)[1] if valor and " " in valor else None

    datos["fecha_embarque"] = a_fecha(datos["fecha_embarque"])
    bultos = a_numero(datos["total_bultos"])
    datos["total_bultos"] = int(bultos) if bultos is not None else None
    datos["total_peso_kg"] = a_numero(datos["total_peso_kg"])
    datos["total_cbm"] = a_numero(datos["total_cbm"])

    contenedores = []
    for linea in lineas:
        fila = PATRON_FILA_CONTENEDOR.match(linea)
        if fila:
            contenedores.append({
                "numero": fila["numero"],
                "tipo": fila["tipo"],
                "precinto": fila["precinto"],
                "bultos": int(a_numero(fila["bultos"])),
                "peso_kg": a_numero(fila["peso_kg"]),
                "cbm": a_numero(fila["cbm"]),
            })
    datos["contenedores"] = contenedores
    return datos


def extraer_carpeta(carpeta: Path) -> list[dict]:
    return [extraer_bl(ruta) for ruta in sorted(carpeta.glob("*.pdf"))]


if __name__ == "__main__":
    # Muestra el texto de un PDF y lo que se extrajo, para ajustar etiquetas.
    import sys
    from pprint import pprint

    if len(sys.argv) != 2:
        raise SystemExit("Uso: python -m src.extraer RUTA_DEL_PDF")
    ruta_pdf = Path(sys.argv[1])
    print(leer_texto(ruta_pdf))
    print("-" * 60)
    pprint(extraer_bl(ruta_pdf), sort_dicts=False)
