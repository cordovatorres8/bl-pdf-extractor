"""Genera Bills of Lading (BL) sintéticos en PDF para practicar la extracción.

Crea 12 BL master (emitidos por la naviera) y 8 BL house (emitidos por un agente
de carga). Todos los nombres son ficticios. A propósito, algunos documentos traen
errores típicos para que el validador tenga algo que encontrar.

Uso:
    python -m src.generar_bls
"""
import random
from dataclasses import dataclass, field
from datetime import date, timedelta

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from src.config import CARGA_MAXIMA_KG, CARPETA_BLS
from src.contenedor import completar

SEMILLA = 2026

NAVIERAS = {
    "PBL": ("PACIFIC BLUE LINE", "PBLU"),
    "AOC": ("ANDES OCEAN CARRIER", "AOCU"),
    "SCS": ("SOUTHERN CROSS SHIPPING", "SCSU"),
}
AGENTES = {
    "RLG": ("RUTA LOGISTICA S.A.C.", "AV. NESTOR GAMBETTA 1250, CALLAO, PERU"),
    "CNP": ("CARGO NORTE PERU S.A.C.", "AV. ELMER FAUCETT 3480, CALLAO, PERU"),
}
PUERTOS = {
    "CNSHA": "SHANGHAI", "CNNGB": "NINGBO", "KRPUS": "BUSAN", "ESVLC": "VALENCIA",
    "USHOU": "HOUSTON", "MXZLO": "MANZANILLO", "PECLL": "CALLAO",
    "NLRTM": "ROTTERDAM", "USLAX": "LOS ANGELES",
}
BUQUES = ["PACIFIC STAR", "ANDES SPIRIT", "SOUTHERN DAWN", "OCEAN CONDOR", "BLUE HORIZON"]
MESES = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]


@dataclass
class Parte:
    nombre: str
    direccion: str


@dataclass
class Contenedor:
    numero: str
    tipo: str
    precinto: str
    bultos: int
    peso_kg: float
    cbm: float


@dataclass
class BL:
    tipo: str  # MASTER o HOUSE
    numero: str
    emisor: str
    shipper: Parte | None
    consignee: Parte | None
    notify: Parte | None
    buque: str
    viaje: str
    pol: str
    pod: str
    fecha_embarque: date
    flete: str
    descripcion: str
    contenedores: list[Contenedor] = field(default_factory=list)
    incoterm: str | None = None
    mbl_referencia: str | None = None
    peso_total_declarado: float | None = None  # si es None, se usa la suma real


def fecha_bl(fecha: date) -> str:
    """Formato habitual en BL: 03-NOV-2026."""
    return f"{fecha.day:02d}-{MESES[fecha.month - 1]}-{fecha.year}"


def nuevo_contenedor(rng: random.Random, prefijo: str, tipo: str, peso_kg: float | None = None,
                     numero: str | None = None) -> Contenedor:
    if numero is None:
        numero = completar(f"{prefijo}{rng.randint(100000, 999999)}")
    if peso_kg is None:
        peso_kg = round(rng.uniform(0.35, 0.85) * CARGA_MAXIMA_KG[tipo], 2)
    capacidad_cbm = {"20GP": 33.0, "40GP": 67.0, "40HC": 76.0}[tipo]
    return Contenedor(
        numero=numero,
        tipo=tipo,
        precinto=f"SL{rng.randint(1000000, 9999999)}",
        bultos=rng.randint(20, 900),
        peso_kg=peso_kg,
        cbm=round(rng.uniform(0.6, 0.95) * capacidad_cbm, 2),
    )


def construir_bls() -> list[BL]:
    """Arma la lista de BL. Los errores sembrados están marcados con # ERROR."""
    rng = random.Random(SEMILLA)
    base = date(2026, 11, 2)

    def conts(prefijo: str, tipos: list[str]) -> list[Contenedor]:
        return [nuevo_contenedor(rng, prefijo, t) for t in tipos]

    def agente_origen(codigo: str, puerto: str) -> Parte:
        nombre = AGENTES[codigo][0].replace(" S.A.C.", "")
        return Parte(f"{nombre} {PUERTOS[puerto]} AGENT LTD.", f"PORT AREA, {PUERTOS[puerto]}")

    def agente_destino(codigo: str) -> Parte:
        return Parte(*AGENTES[codigo])

    bls: list[BL] = []

    def master(num, pol, pod, tipos, flete, desc, dias, shipper, consignee, notify=None, incoterm=None):
        prefijo_bl = num[:3]
        bl = BL(
            tipo="MASTER", numero=num, emisor=NAVIERAS[prefijo_bl][0],
            shipper=shipper, consignee=consignee, notify=notify or consignee,
            buque=rng.choice(BUQUES), viaje=f"26{rng.randint(10, 99)}{'E' if pod == 'PECLL' else 'W'}",
            pol=pol, pod=pod, fecha_embarque=base + timedelta(days=dias), flete=flete,
            descripcion=desc, contenedores=conts(NAVIERAS[prefijo_bl][1], tipos), incoterm=incoterm,
        )
        bls.append(bl)
        return bl

    def house(num, mbl: BL, contenedores, shipper, consignee, incoterm, flete, mbl_ref=None):
        bl = BL(
            tipo="HOUSE", numero=num, emisor=AGENTES[num[:3]][0],
            shipper=shipper, consignee=consignee, notify=consignee,
            buque=mbl.buque, viaje=mbl.viaje, pol=mbl.pol, pod=mbl.pod,
            fecha_embarque=mbl.fecha_embarque, flete=flete, descripcion=mbl.descripcion,
            contenedores=contenedores, incoterm=incoterm, mbl_referencia=mbl_ref or mbl.numero,
        )
        bls.append(bl)
        return bl

    lima = "LIMA, PERU"
    # --- Importaciones consolidadas por un agente (MBL + HBL) ---
    m1 = master("PBL2611001", "CNSHA", "PECLL", ["40HC", "40HC"], "PREPAID", "CERAMIC FLOOR TILES", 0,
                agente_origen("RLG", "CNSHA"), agente_destino("RLG"))
    m2 = master("PBL2611002", "CNNGB", "PECLL", ["40HC"], "PREPAID", "PLASTIC RESIN PELLETS", 1,
                agente_origen("RLG", "CNNGB"), agente_destino("RLG"))
    m3 = master("AOC2611003", "KRPUS", "PECLL", ["20GP", "20GP"], "COLLECT", "AUTO SPARE PARTS", 2,
                agente_origen("CNP", "KRPUS"), agente_destino("CNP"))
    m6 = master("SCS2611006", "MXZLO", "PECLL", ["40HC", "40HC", "40HC"], "PREPAID", "HOUSEHOLD APPLIANCES", 4,
                agente_origen("CNP", "MXZLO"), agente_destino("CNP"))
    m10 = master("PBL2611010", "CNSHA", "PECLL", ["40HC"], "COLLECT", "LED LIGHTING PRODUCTS", 6,
                 agente_origen("RLG", "CNSHA"), agente_destino("RLG"))
    m12 = master("SCS2611012", "KRPUS", "PECLL", ["20GP"], "PREPAID", "TEXTILE MACHINERY PARTS", 8,
                 agente_origen("RLG", "KRPUS"), agente_destino("RLG"))

    # ERROR: dígito de control inválido en el segundo contenedor del MBL SCS2611006.
    malo = m6.contenedores[1].numero
    m6.contenedores[1].numero = malo[:10] + str((int(malo[10]) + 1) % 10)

    # --- Envíos directos (solo MBL, sin agente de carga) ---
    master("AOC2611004", "ESVLC", "PECLL", ["20GP"], "PREPAID", "OLIVE OIL IN GLASS BOTTLES", 2,
           Parte("ACEITES MEDITERRANEO S.L.", "CALLE DEL PUERTO 14, VALENCIA, SPAIN"),
           Parte("DISTRIBUIDORA GOURMET LIMA S.A.C.", f"AV. JAVIER PRADO ESTE 4200, {lima}"),
           incoterm="CNF")  # ERROR: CNF no es un Incoterm 2020 (lo correcto es CFR).
    master("SCS2611005", "USHOU", "PECLL", ["40GP"], "PREPAID", "INDUSTRIAL VALVES", 3,
           Parte("GULF FLOW EQUIPMENT INC.", "2200 INDUSTRIAL BLVD, HOUSTON TX, USA"),
           Parte("MINERA ANDINA SERVICIOS S.A.C.", f"AV. REPUBLICA DE PANAMA 3055, {lima}"),
           incoterm="FOB")  # ERROR (advertencia): FOB con flete PREPAID.
    m7 = master("PBL2611007", "PECLL", "NLRTM", ["20GP", "20GP"], "COLLECT", "COPPER CATHODES", 5,
                Parte("METALES DEL PACIFICO S.A.C.", f"AV. ARGENTINA 2830, {lima}"),
                Parte("EUROMETAL TRADING B.V.", "HAVENSTRAAT 88, ROTTERDAM, NETHERLANDS"),
                incoterm="FCA")
    m7.contenedores[0].peso_kg = 29_400.00  # ERROR: supera la carga máxima de un 20GP.
    m8 = master("AOC2611008", "PECLL", "NLRTM", ["40HC"], "COLLECT", "GREEN COFFEE BEANS IN JUTE BAGS", 6,
                Parte("CAFE SELVA CENTRAL S.A.C.", "JR. LIMA 455, LA MERCED, JUNIN, PERU"),
                Parte("NORDIC ROASTERS A/S", "KAJGADEN 12, AARHUS, DENMARK"),
                incoterm="FOB")
    m8.peso_total_declarado = round(sum(c.peso_kg for c in m8.contenedores) + 1_250.0, 2)  # ERROR: total mal sumado.
    master("SCS2611009", "PECLL", "USLAX", ["40GP"], "PREPAID", "ORGANIC QUINOA GRAINS", 7,
           Parte("GRANOS ANDINOS EXPORT S.A.C.", "AV. EJERCITO 710, AREQUIPA, PERU"),
           None,  # ERROR: falta el consignatario.
           notify=Parte("WEST COAST NATURAL FOODS LLC", "1500 HARBOR AVE, LOS ANGELES CA, USA"),
           incoterm="CPT")
    master("AOC2611011", "CNNGB", "PECLL", ["40GP", "40GP"], "PREPAID", "STEEL HAND TOOLS", 7,
           Parte("NINGBO BRIGHT TOOLS CO., LTD.", "NO. 88 GANGWAN ROAD, NINGBO, CHINA"),
           Parte("FERRETERIA ANDINA S.A.C.", f"AV. COLONIAL 1820, {lima}"),
           incoterm="CIP")

    # --- BL house emitidos por los agentes ---
    house("RLG2611001", m1, [m1.contenedores[0]],
          Parte("SHANGHAI EASTERN CERAMICS CO., LTD.", "NO. 1200 PUDONG AVE, SHANGHAI, CHINA"),
          Parte("CERAMICOS DEL SUR S.A.C.", f"AV. LOS FRUTALES 640, {lima}"), "FOB", "COLLECT")
    house("RLG2611002", m2, list(m2.contenedores),
          Parte("NINGBO POLYMER INDUSTRY CO., LTD.", "NO. 35 BEILUN ROAD, NINGBO, CHINA"),
          Parte("PLASTICOS LIMA S.A.C.", f"AV. ARGENTINA 5120, {lima}"), "CIF", "PREPAID")
    house("CNP2611003", m3, list(m3.contenedores),
          Parte("BUSAN MOTOR PARTS CO., LTD.", "45 JUNGANG-DAERO, BUSAN, KOREA"),
          Parte("AUTOPARTES CALLAO E.I.R.L.", "AV. SAENZ PENA 900, CALLAO, PERU"), "CFR", "PREPAID")
    house("CNP2611006", m6, [m6.contenedores[0], m6.contenedores[2]],
          Parte("PACIFICO HOME APPLIANCES S.A. DE C.V.", "AV. TENIENTE AZUETA 300, MANZANILLO, MEXICO"),
          Parte("ELECTRO HOGAR PERU S.A.C.", f"AV. LA MARINA 2550, {lima}"), "DAP", "PREPAID")
    house("RLG2611010", m10, list(m10.contenedores),
          Parte("SHANGHAI BRIGHT LIGHTING CO., LTD.", "NO. 66 MINHANG ROAD, SHANGHAI, CHINA"),
          Parte("ILUMINACION MODERNA S.A.C.", f"AV. PETIT THOUARS 3300, {lima}"), "EXW", "COLLECT")
    house("RLG2611012", m12, list(m12.contenedores),
          Parte("KOREA TEXTILE MACHINE CO., LTD.", "12 SASANG-RO, BUSAN, KOREA"),
          Parte("TEXTILES SAN MARTIN S.A.C.", f"AV. AVIACION 1450, {lima}"), "DDP", "PREPAID")
    # ERROR: el HBL apunta a un MBL que no existe en el lote.
    house("CNP2611007", m3, list(m3.contenedores),
          Parte("BUSAN MOTOR PARTS CO., LTD.", "45 JUNGANG-DAERO, BUSAN, KOREA"),
          Parte("REPUESTOS DEL NORTE S.A.C.", "AV. AMERICA NORTE 1500, TRUJILLO, PERU"), "CFR", "PREPAID",
          mbl_ref="SCS2611099")
    # ERROR: el HBL declara un contenedor que no está en su MBL.
    intruso = nuevo_contenedor(rng, "PBLU", "40HC")
    house("RLG2611008", m1, [intruso],
          Parte("SHANGHAI EASTERN CERAMICS CO., LTD.", "NO. 1200 PUDONG AVE, SHANGHAI, CHINA"),
          Parte("ACABADOS PREMIUM S.A.C.", f"AV. BENAVIDES 5440, {lima}"), "FOB", "COLLECT")
    return bls


# ---------------------------------------------------------------------------
# Dibujo del PDF
# ---------------------------------------------------------------------------
ANCHO, ALTO = A4
MARGEN = 40


def _caja(c: canvas.Canvas, x: float, y_arriba: float, ancho: float, alto: float) -> None:
    c.setLineWidth(0.6)
    c.rect(x, y_arriba - alto, ancho, alto)


def _parte(c: canvas.Canvas, etiqueta: str, parte: Parte | None, y: float) -> float:
    """Dibuja una caja SHIPPER / CONSIGNEE / NOTIFY PARTY y devuelve la nueva y."""
    _caja(c, MARGEN, y, ANCHO - 2 * MARGEN, 46)
    c.setFont("Helvetica-Bold", 7)
    c.drawString(MARGEN + 6, y - 11, etiqueta)
    if parte is not None:
        c.setFont("Helvetica", 9)
        c.drawString(MARGEN + 6, y - 24, parte.nombre)
        c.drawString(MARGEN + 6, y - 36, parte.direccion)
    return y - 52


def dibujar_bl(bl: BL, ruta) -> None:
    c = canvas.Canvas(str(ruta), pagesize=A4, invariant=1)  # invariant: mismo PDF en cada corrida
    c.setTitle(f"BL {bl.numero}")
    y = ALTO - MARGEN

    # Encabezado
    c.setFont("Helvetica-Bold", 15)
    c.drawString(MARGEN, y - 10, bl.emisor)
    c.setFont("Helvetica-Bold", 11)
    titulo = "HOUSE BILL OF LADING" if bl.tipo == "HOUSE" else "BILL OF LADING"
    c.drawRightString(ANCHO - MARGEN, y - 10, titulo)
    y -= 30
    c.setFont("Helvetica", 9)
    c.drawString(MARGEN, y, f"B/L No.: {bl.numero}")
    if bl.mbl_referencia:
        y -= 13
        c.drawString(MARGEN, y, f"Master B/L No.: {bl.mbl_referencia}")
    y -= 12

    # Partes
    y = _parte(c, "SHIPPER", bl.shipper, y)
    y = _parte(c, "CONSIGNEE", bl.consignee, y)
    y = _parte(c, "NOTIFY PARTY", bl.notify, y)

    # Datos del viaje
    lineas = [
        f"Vessel / Voyage: {bl.buque} / {bl.viaje}",
        f"Port of Loading: {bl.pol} {PUERTOS[bl.pol]}",
        f"Port of Discharge: {bl.pod} {PUERTOS[bl.pod]}",
        f"Shipped on Board: {fecha_bl(bl.fecha_embarque)}",
    ]
    if bl.incoterm:
        lineas.append(f"Incoterm: {bl.incoterm}")
    lineas += [f"Freight: {bl.flete}", f"Description of Goods: {bl.descripcion}"]
    alto_caja = 14 * len(lineas) + 8
    _caja(c, MARGEN, y, ANCHO - 2 * MARGEN, alto_caja)
    c.setFont("Helvetica", 9)
    for i, linea in enumerate(lineas):
        c.drawString(MARGEN + 6, y - 14 - 14 * i, linea)
    y -= alto_caja + 14

    # Tabla de contenedores
    columnas = [("Container No.", MARGEN + 6), ("Type", 150), ("Seal No.", 200),
                ("Packages", 290), ("Gross Weight (kg)", 360), ("Measurement (CBM)", 465)]
    c.setFont("Helvetica-Bold", 8)
    for texto, x in columnas:
        c.drawString(x, y, texto)
    c.line(MARGEN, y - 4, ANCHO - MARGEN, y - 4)
    c.setFont("Helvetica", 9)
    for cont in bl.contenedores:
        y -= 15
        valores = [cont.numero, cont.tipo, cont.precinto, f"{cont.bultos:,}",
                   f"{cont.peso_kg:,.2f}", f"{cont.cbm:,.2f}"]
        for (_, x), valor in zip(columnas, valores):
            c.drawString(x, y, valor)
    c.line(MARGEN, y - 6, ANCHO - MARGEN, y - 6)

    peso_total = bl.peso_total_declarado
    if peso_total is None:
        peso_total = sum(x.peso_kg for x in bl.contenedores)
    y -= 22
    c.drawString(MARGEN + 6, y, f"Total Packages: {sum(x.bultos for x in bl.contenedores):,}")
    y -= 13
    c.drawString(MARGEN + 6, y, f"Total Gross Weight (kg): {peso_total:,.2f}")
    y -= 13
    c.drawString(MARGEN + 6, y, f"Total Measurement (CBM): {sum(x.cbm for x in bl.contenedores):,.2f}")

    # Pie
    lugar = PUERTOS[bl.pol]  # el MBL y el HBL se emiten en el puerto de embarque
    c.setFont("Helvetica", 8)
    c.drawString(MARGEN, y - 30, f"Place and Date of Issue: {lugar} {fecha_bl(bl.fecha_embarque)}")
    c.setFont("Helvetica-Oblique", 7)
    c.drawString(MARGEN, y - 48, "SPECIMEN - SYNTHETIC DATA FOR TRAINING PURPOSES ONLY. NOT A VALID TRANSPORT DOCUMENT.")
    c.showPage()
    c.save()


def main() -> None:
    CARPETA_BLS.mkdir(parents=True, exist_ok=True)
    for viejo in CARPETA_BLS.glob("*.pdf"):
        viejo.unlink()
    bls = construir_bls()
    for bl in bls:
        prefijo = "MBL" if bl.tipo == "MASTER" else "HBL"
        dibujar_bl(bl, CARPETA_BLS / f"{prefijo}_{bl.numero}.pdf")
    masters = sum(b.tipo == "MASTER" for b in bls)
    print(f"Se generaron {len(bls)} BL en {CARPETA_BLS.relative_to(CARPETA_BLS.parent.parent)}: "
          f"{masters} master y {len(bls) - masters} house.")


if __name__ == "__main__":
    main()
