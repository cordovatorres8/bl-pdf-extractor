"""Procesa todos los BL de la carpeta: extrae, valida y genera el reporte.

Salidas en reports/:
    reporte_bls.xlsx   hojas BLs, Contenedores, Observaciones y Reglas
    resumen.md         resumen en texto del lote
    img/*.png          gráficos y vista previa de dos BL

Uso:
    python -m src.procesar
"""
from pathlib import Path

import pandas as pd

from src.config import CARPETA_BLS, CARPETA_IMG, CARPETA_REPORTES
from src.extraer import extraer_carpeta
from src.graficos import grafico_estado_lote, grafico_teu_por_origen, vista_previa
from src.validar import REGLAS, validar_lote

COLUMNAS_BL = [
    "archivo", "tipo", "bl_numero", "mbl_referencia", "emisor", "shipper", "consignee", "notify",
    "buque", "viaje", "pol", "pol_nombre", "pod", "pod_nombre", "fecha_embarque", "incoterm",
    "flete", "descripcion", "n_contenedores", "total_bultos", "total_peso_kg", "total_cbm",
    "estado", "observaciones",
]


def armar_tablas(bls: list[dict], observaciones: list[dict]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    obs = pd.DataFrame(observaciones, columns=["bl_numero", "archivo", "regla", "severidad", "detalle"])

    def estado(archivo: str) -> str:
        severidades = set(obs.loc[obs["archivo"] == archivo, "severidad"])
        if "error" in severidades:
            return "Error"
        return "Advertencia" if "advertencia" in severidades else "OK"

    filas_bl, filas_cont = [], []
    for bl in bls:
        fila = {k: v for k, v in bl.items() if k != "contenedores"}
        fila["n_contenedores"] = len(bl["contenedores"])
        fila["estado"] = estado(bl["archivo"])
        fila["observaciones"] = int((obs["archivo"] == bl["archivo"]).sum())
        filas_bl.append(fila)
        for cont in bl["contenedores"]:
            filas_cont.append({"bl_numero": bl["bl_numero"], "tipo_bl": bl["tipo"],
                               "pol_nombre": bl["pol_nombre"], "pod_nombre": bl["pod_nombre"], **cont})
    tabla_bls = pd.DataFrame(filas_bl)[COLUMNAS_BL]
    tabla_cont = pd.DataFrame(filas_cont)
    return tabla_bls, tabla_cont, obs


def guardar_excel(ruta: Path, hojas: dict[str, pd.DataFrame]) -> None:
    with pd.ExcelWriter(ruta, engine="openpyxl") as escritor:
        for nombre, tabla in hojas.items():
            tabla.to_excel(escritor, sheet_name=nombre, index=False)
            hoja = escritor.sheets[nombre]
            hoja.freeze_panes = "A2"
            hoja.auto_filter.ref = hoja.dimensions
            for columna in hoja.columns:
                largo = max(len(str(celda.value or "")) for celda in columna)
                hoja.column_dimensions[columna[0].column_letter].width = min(largo + 2, 60)


def escribir_resumen(ruta: Path, tabla_bls: pd.DataFrame, tabla_cont: pd.DataFrame, obs: pd.DataFrame) -> None:
    masters = tabla_bls[tabla_bls["tipo"] == "MASTER"]
    cont_master = tabla_cont[tabla_cont["tipo_bl"] == "MASTER"]
    teu = cont_master["tipo"].map({"20GP": 1, "40GP": 2, "40HC": 2}).sum()
    conteo = tabla_bls["estado"].value_counts()
    lineas = [
        "# Resumen del lote",
        "",
        f"- BL procesados: {len(tabla_bls)} ({len(masters)} master y {len(tabla_bls) - len(masters)} house)",
        f"- Contenedores en los BL master: {len(cont_master)} ({teu:g} TEU)",
        f"- Peso bruto en los BL master: {cont_master['peso_kg'].sum():,.2f} kg",
        f"- BL sin observaciones: {conteo.get('OK', 0)}",
        f"- BL con advertencia: {conteo.get('Advertencia', 0)}",
        f"- BL con error: {conteo.get('Error', 0)}",
        "",
        "## Observaciones",
        "",
        "| BL | Regla | Severidad | Detalle |",
        "|---|---|---|---|",
    ]
    for _, fila in obs.iterrows():
        lineas.append(f"| {fila['bl_numero']} | {fila['regla']} | {fila['severidad']} | {fila['detalle']} |")
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main() -> None:
    pdfs = sorted(CARPETA_BLS.glob("*.pdf"))
    if not pdfs:
        raise SystemExit("No hay PDF en data/bls. Ejecuta primero: python -m src.generar_bls")
    CARPETA_IMG.mkdir(parents=True, exist_ok=True)

    bls = extraer_carpeta(CARPETA_BLS)
    observaciones = validar_lote(bls)
    tabla_bls, tabla_cont, obs = armar_tablas(bls, observaciones)
    reglas = pd.DataFrame([{"regla": k, "descripcion": v, "observaciones": int((obs["regla"] == k).sum())}
                           for k, v in REGLAS.items()])

    guardar_excel(CARPETA_REPORTES / "reporte_bls.xlsx",
                  {"BLs": tabla_bls, "Contenedores": tabla_cont, "Observaciones": obs, "Reglas": reglas})
    escribir_resumen(CARPETA_REPORTES / "resumen.md", tabla_bls, tabla_cont, obs)
    grafico_estado_lote(tabla_bls, CARPETA_IMG / "estado_lote.png")
    grafico_teu_por_origen(tabla_cont, CARPETA_IMG / "teu_por_origen.png")
    vista_previa(CARPETA_BLS / "MBL_PBL2611001.pdf", CARPETA_IMG / "ejemplo_mbl.png")
    vista_previa(CARPETA_BLS / "HBL_RLG2611001.pdf", CARPETA_IMG / "ejemplo_hbl.png")

    print(f"BL leídos: {len(bls)} | contenedores: {len(tabla_cont)} | observaciones: {len(obs)}")
    print(tabla_bls["estado"].value_counts().to_string())
    print("Reporte: reports/reporte_bls.xlsx | Resumen: reports/resumen.md | Gráficos: reports/img/")


if __name__ == "__main__":
    main()
