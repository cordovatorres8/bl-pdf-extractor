"""Gráficos del reporte y vista previa de un BL en PNG."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import pypdfium2 as pdfium  # noqa: E402
from PIL import ImageOps  # noqa: E402

TINTA = "#191919"
TINTA_SECUNDARIA = "#666666"
GRILLA = "#e7e7e7"
# Colores de estado: se usan siempre con su etiqueta, nunca solos.
ESTADO_COLOR = {"OK": "#0aac23", "Advertencia": "#fbb315", "Error": "#dc3c3d"}
# Colores por tipo de contenedor (orden fijo).
TIPO_COLOR = {"20GP": "#257de0", "40GP": "#f47230", "40HC": "#00b894"}
TEU_POR_TIPO = {"20GP": 1, "40GP": 2, "40HC": 2}


def _estilo(ax) -> None:
    for lado in ("top", "right", "left"):
        ax.spines[lado].set_visible(False)
    ax.spines["bottom"].set_color(GRILLA)
    ax.tick_params(colors=TINTA_SECUNDARIA, length=0)
    ax.xaxis.grid(True, color=GRILLA, linewidth=0.8)
    ax.set_axisbelow(True)


def grafico_estado_lote(bls: pd.DataFrame, ruta: Path) -> None:
    """Barras apiladas: cuántos BL master y house quedaron OK, con advertencia o con error."""
    tabla = (bls.groupby(["tipo", "estado"]).size().unstack(fill_value=0)
             .reindex(index=["MASTER", "HOUSE"], columns=list(ESTADO_COLOR), fill_value=0))
    fig, ax = plt.subplots(figsize=(8, 3.2), dpi=150)
    izquierda = pd.Series(0, index=tabla.index)
    for estado, color in ESTADO_COLOR.items():
        valores = tabla[estado]
        ax.barh(tabla.index, valores, left=izquierda, color=color, height=0.5,
                edgecolor="white", linewidth=2, label=estado)
        for fila, (valor, inicio) in enumerate(zip(valores, izquierda)):
            if valor:  # el nombre solo cabe en tramos anchos; la leyenda cubre el resto
                texto = f"{estado}\n{valor}" if valor >= 3 else f"{valor}"
                ax.text(inicio + valor / 2, fila, texto, ha="center", va="center",
                        fontsize=8, color=TINTA)
        izquierda += valores
    ax.invert_yaxis()
    ax.set_yticks(range(len(tabla.index)), ["BL master", "BL house"], color=TINTA)
    ax.set_xlabel("Cantidad de BL", color=TINTA_SECUNDARIA)
    ax.set_title("Estado de los BL después de validar", loc="left", color=TINTA, fontsize=12)
    _estilo(ax)
    ax.legend(ncols=3, frameon=False, loc="upper right", bbox_to_anchor=(1, 1.22), fontsize=8)
    fig.tight_layout()
    fig.savefig(ruta, facecolor="white")
    plt.close(fig)


def grafico_teu_por_origen(contenedores: pd.DataFrame, ruta: Path) -> None:
    """TEU por puerto de carga y tipo de contenedor (solo BL master, para no contar doble)."""
    datos = contenedores[contenedores["tipo_bl"] == "MASTER"].copy()
    datos["teu"] = datos["tipo"].map(TEU_POR_TIPO)
    tabla = (datos.groupby(["pol_nombre", "tipo"])["teu"].sum().unstack(fill_value=0)
             .reindex(columns=list(TIPO_COLOR), fill_value=0))
    tabla = tabla.loc[tabla.sum(axis=1).sort_values().index]
    fig, ax = plt.subplots(figsize=(8, 4), dpi=150)
    izquierda = pd.Series(0, index=tabla.index)
    for tipo, color in TIPO_COLOR.items():
        ax.barh(tabla.index, tabla[tipo], left=izquierda, color=color, height=0.6,
                edgecolor="white", linewidth=2, label=tipo)
        izquierda += tabla[tipo]
    for fila, total in enumerate(izquierda):
        ax.text(total + 0.1, fila, f"{total:g} TEU", va="center", fontsize=8, color=TINTA)
    ax.set_xlabel("TEU (un 20' = 1 TEU, un 40' = 2 TEU)", color=TINTA_SECUNDARIA)
    ax.set_title("Carga por puerto de embarque", loc="left", color=TINTA, fontsize=12)
    ax.tick_params(axis="y", labelcolor=TINTA)
    ax.set_xlim(0, izquierda.max() * 1.15)
    _estilo(ax)
    ax.legend(title="Tipo", frameon=False, fontsize=8, title_fontsize=8, loc="lower right")
    fig.tight_layout()
    fig.savefig(ruta, facecolor="white")
    plt.close(fig)


def vista_previa(pdf: Path, ruta: Path, escala: float = 1.6) -> None:
    """Convierte la primera página de un PDF en PNG (para mostrarla en el README)."""
    documento = pdfium.PdfDocument(str(pdf))
    try:
        imagen = documento[0].render(scale=escala).to_pil()
        # Recorta la parte blanca de abajo para que la imagen se lea mejor.
        caja = ImageOps.invert(imagen.convert("L")).getbbox()
        ancho, _ = imagen.size
        abajo = min(imagen.size[1], caja[3] + 40) if caja else imagen.size[1]
        imagen.crop((0, 0, ancho, abajo)).save(ruta)
    finally:
        documento.close()
