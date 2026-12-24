# Extractor de Bills of Lading en PDF

Proyecto en Python que **lee Bills of Lading (BL) en PDF, saca sus datos a Excel y revisa errores típicos** antes de que lleguen a la aduana o al cliente: un contenedor mal digitado, un Incoterm que no existe, un peso total que no cuadra o un HBL que apunta a un MBL equivocado.

Todo corre en tu computadora, sin internet ni claves de API. Los 20 BL de ejemplo son **sintéticos**: los genera un script, con empresas y números ficticios, y algunos traen errores a propósito para que el validador tenga algo que encontrar.

Está pensado para quien trabaja o estudia comercio exterior (agentes de carga, operadores, analistas de importación y exportación) y quiere automatizar una tarea que suele hacerse a mano, copiando del PDF al Excel.

## Objetivo

- Extraer texto de un PDF con `pdfplumber` y ubicar cada campo con expresiones regulares.
- Pasar de muchos documentos sueltos a una tabla ordenada en Excel.
- Escribir reglas de validación simples y entendibles, una por función.
- Repasar conceptos de comercio exterior: MBL, HBL, Incoterms 2020, flete *prepaid* y *collect*, TEU y el dígito de control de los contenedores.

## Lo básico de comercio exterior

| Término | Qué es |
|---|---|
| **BL o Bill of Lading** | Documento de transporte marítimo. Prueba que la naviera recibió la carga y dice quién la envía, quién la recibe y en qué contenedores va. |
| **MBL (Master BL)** | Lo emite la **naviera**. Cuando hay un agente de carga de por medio, el *shipper* y el *consignee* del MBL son los agentes en origen y destino. |
| **HBL (House BL)** | Lo emite el **agente de carga** a su cliente. Aquí aparecen el exportador y el importador reales, y se indica el número del MBL al que pertenece. |
| **Incoterm** | Regla de la Cámara de Comercio Internacional que dice qué costos y riesgos asume el vendedor y cuáles el comprador. La versión vigente es Incoterms 2020 (11 reglas). |
| **Flete PREPAID / COLLECT** | *Prepaid*: el flete se paga en origen. *Collect*: lo paga quien recibe en destino. |
| **TEU** | Unidad de capacidad: un contenedor de 20 pies es 1 TEU y uno de 40 pies es 2 TEU. |

A la izquierda, el MBL `PBL2611001` que emite la naviera al agente de carga; a la derecha, el HBL `RLG2611001` que el agente emite a su cliente por uno de esos contenedores:

<p align="center">
  <img src="reports/img/ejemplo_mbl.png" width="49%" alt="Ejemplo de MBL sintético">
  <img src="reports/img/ejemplo_hbl.png" width="49%" alt="Ejemplo de HBL sintético">
</p>

## Cómo funciona

```mermaid
flowchart LR
    A["generar_bls.py<br/>20 BL sintéticos"] --> B[("data/bls/*.pdf")]
    B --> C["extraer.py<br/>pdfplumber + regex"]
    C --> D["validar.py<br/>8 reglas"]
    D --> E["reporte_bls.xlsx"]
    D --> F["resumen.md"]
    D --> G["gráficos PNG"]
```

1. **Generar** (`src/generar_bls.py`): dibuja 12 MBL y 8 HBL con `reportlab`. La semilla es fija, así que siempre salen los mismos documentos.
2. **Extraer** (`src/extraer.py`): `pdfplumber` saca el texto línea por línea. Cada campo se busca por su etiqueta (`B/L No.:`, `Port of Loading:`, `Freight:` ...). Las cajas de *Shipper*, *Consignee* y *Notify Party* se leen tomando la línea que viene debajo del título, y las filas de contenedores se reconocen con una sola expresión regular.
3. **Validar** (`src/validar.py`): aplica las reglas de la tabla de abajo y anota cada hallazgo con su severidad.
4. **Reportar** (`src/procesar.py`): guarda el Excel, un resumen en Markdown y los gráficos.

### Las reglas

| Regla | Severidad | Qué revisa |
|---|---|---|
| `CAMPO_FALTANTE` | error | Que estén BL, emisor, *shipper*, *consignee*, buque, viaje, puertos, fecha, flete, descripción, peso total y al menos un contenedor. En un HBL, también el número de MBL. |
| `DIGITO_CONTROL` | error | Que el número de contenedor pase la verificación de la norma ISO 6346. |
| `INCOTERM_INVALIDO` | error | Que el Incoterm exista en Incoterms 2020. Un caso común es escribir `CNF` en lugar de `CFR`. |
| `FLETE_INCOTERM` | advertencia | Regla práctica: con EXW, FCA, FAS y FOB el comprador contrata el flete (COLLECT); con los grupos C y D lo paga el vendedor (PREPAID). |
| `PESO_TOTAL` | error | Que el peso total declarado sea la suma de los contenedores, con una tolerancia de 0.5 kg. |
| `SOBREPESO` | error | Que ningún contenedor supere una carga máxima referencial: 28,000 kg para un 20GP y 26,500 kg para un 40GP o 40HC. |
| `HBL_SIN_MBL` | error | Que el MBL que menciona cada HBL esté en el lote. |
| `CONTENEDOR_NO_EN_MBL` | error | Que cada contenedor de un HBL figure en su MBL. |

### El dígito de control de un contenedor

Un número de contenedor como `CSQU3054383` tiene 4 letras, 6 dígitos de serie y, al final, un **dígito de control** que sirve para detectar errores de digitación. Se calcula así:

1. Cada letra se cambia por un número: A = 10, B = 12, C = 13, ... Z = 38 (se saltan 11, 22 y 33). Los dígitos se quedan igual.
2. Cada uno de los 10 primeros valores $v_i$ se multiplica por $2^i$, con $i$ desde 0.
3. Se suma todo, se toma el residuo de dividir entre 11 y luego el residuo de dividir entre 10:

$$
d = \left( \left( \sum_{i=0}^{9} v_i \cdot 2^{i} \right) \bmod 11 \right) \bmod 10
$$

Para `CSQU305438` la suma es 6185, el residuo entre 11 es 3 y el dígito de control es **3**, que coincide con el último carácter de `CSQU3054383`. El código está en `src/contenedor.py`.

## Estructura

```
bl-pdf-extractor/
├── data/bls/              # 20 BL sintéticos en PDF (12 MBL y 8 HBL)
├── reports/
│   ├── reporte_bls.xlsx   # hojas BLs, Contenedores, Observaciones y Reglas
│   ├── resumen.md         # resumen del lote
│   └── img/               # gráficos y vistas previas
├── src/
│   ├── config.py          # rutas, Incoterms, límites de peso
│   ├── contenedor.py      # dígito de control ISO 6346
│   ├── generar_bls.py     # crea los PDF de ejemplo
│   ├── extraer.py         # PDF -> diccionario
│   ├── validar.py         # reglas
│   ├── graficos.py        # gráficos y vista previa
│   └── procesar.py        # corre todo de punta a punta
├── tests/                 # pruebas con pytest
├── pytest.ini
└── requirements.txt
```

## Pasos para replicarlo

Necesitas Python 3.10 o superior.

1. Clona el repositorio y entra a la carpeta:

   ```bash
   git clone https://github.com/cordovatorres8/bl-pdf-extractor.git
   cd bl-pdf-extractor
   ```

2. Crea un entorno virtual e instala las dependencias:

   ```bash
   python -m venv .venv
   source .venv/bin/activate        # En Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Genera los BL de ejemplo (ya vienen en `data/bls/`, este paso los vuelve a crear):

   ```bash
   python -m src.generar_bls
   ```

4. Procesa el lote:

   ```bash
   python -m src.procesar
   ```

   Verás algo así:

   ```
   BL leídos: 20 | contenedores: 29 | observaciones: 8
   estado
   OK             12
   Error           7
   Advertencia     1
   Reporte: reports/reporte_bls.xlsx | Resumen: reports/resumen.md | Gráficos: reports/img/
   ```

5. Corre las pruebas:

   ```bash
   pytest
   ```

### Usarlo con tus propios PDF

1. Copia tus BL en `data/bls/` (o cambia `CARPETA_BLS` en `src/config.py`).
2. Mira cómo sale el texto de uno de ellos y qué etiquetas usa:

   ```bash
   python -m src.extraer data/bls/MBL_PBL2611001.pdf
   ```

3. Ajusta las etiquetas en `CAMPOS_LINEA` y `PARTES` de `src/extraer.py`, y la expresión `PATRON_FILA_CONTENEDOR` si tu tabla tiene otras columnas.

Cada naviera usa su propio formato, así que lo normal es tener un juego de etiquetas por emisor. Si el PDF es una imagen escaneada, `pdfplumber` no encontrará texto: primero hay que pasarlo por OCR (por ejemplo, con Tesseract).

## Resultados

Del lote de 20 BL, 12 pasan todas las reglas, 1 tiene una advertencia y 7 tienen un error. El validador encuentra los 8 errores sembrados y ninguno más.

![Estado de los BL después de validar](reports/img/estado_lote.png)

| BL | Regla | Detalle |
|---|---|---|
| AOC2611004 | `INCOTERM_INVALIDO` | 'CNF' no es un Incoterm 2020 |
| AOC2611008 | `PESO_TOTAL` | Declara 19,777.79 kg y los contenedores suman 18,527.79 kg (diferencia +1,250.00 kg) |
| PBL2611007 | `SOBREPESO` | PBLU7571112 (20GP) pesa 29,400.00 kg; límite 28,000 kg |
| SCS2611005 | `FLETE_INCOTERM` | FOB suele ir con flete COLLECT, pero el BL dice PREPAID |
| SCS2611006 | `DIGITO_CONTROL` | SCSU4015722 no pasa la verificación |
| SCS2611009 | `CAMPO_FALTANTE` | No se encontró 'consignee' |
| CNP2611007 | `HBL_SIN_MBL` | No hay un MBL SCS2611099 en el lote |
| RLG2611008 | `CONTENEDOR_NO_EN_MBL` | PBLU1352539 no figura en el MBL PBL2611001 |

Los 12 MBL mueven 18 contenedores (30 TEU) y 316,014.87 kg de peso bruto. El gráfico cuenta solo los MBL, porque los contenedores de un HBL ya están dentro de su MBL y se contarían dos veces:

![Carga por puerto de embarque](reports/img/teu_por_origen.png)

El Excel `reports/reporte_bls.xlsx` tiene una fila por BL (con su estado y número de observaciones), una fila por contenedor, la lista de observaciones y el conteo por regla.

## Supuestos y límites

- Los BL son sintéticos y tienen un formato simple, con etiquetas en una sola línea. Un BL real tiene más cajas y textos legales, pero la técnica es la misma.
- No todos los BL indican el Incoterm. Por eso la regla solo se aplica cuando aparece, y en este lote solo lo traen los HBL y los MBL de envíos directos.
- Para carga en contenedores, la Cámara de Comercio Internacional recomienda FCA, CPT o CIP en lugar de FOB, CFR o CIF. En la práctica FOB y CIF se siguen usando mucho, por eso el validador los acepta.
- La relación entre Incoterm y flete es una regla práctica, no una obligación: un vendedor puede contratar el flete por cuenta del comprador. Por eso es una advertencia y no un error.
- Los límites de peso son referenciales. El límite real de cada contenedor está en su placa de seguridad (placa CSC) y en las condiciones de la naviera.
- El cruce HBL contra MBL solo funciona si los dos documentos están en el mismo lote.

## Ideas para seguir practicando

- Leer la tabla de contenedores con `page.extract_table()` en lugar de una expresión regular.
- Agregar una regla de fechas: que la fecha de embarque no sea futura ni anterior a la reserva (*booking*).
- Comparar el BL contra la factura comercial o la lista de empaque (bultos y peso).
- Validar los códigos de puerto contra la lista UN/LOCODE.
- Programar el proceso para que lea los BL que llegan por correo cada mañana.

## Licencia

MIT. Ver [LICENSE](LICENSE).
