# Resumen del lote

- BL procesados: 20 (12 master y 8 house)
- Contenedores en los BL master: 18 (30 TEU)
- Peso bruto en los BL master: 316,014.87 kg
- BL sin observaciones: 12
- BL con advertencia: 1
- BL con error: 7

## Observaciones

| BL | Regla | Severidad | Detalle |
|---|---|---|---|
| AOC2611004 | INCOTERM_INVALIDO | error | 'CNF' no es un Incoterm 2020 |
| AOC2611008 | PESO_TOTAL | error | Declara 19,777.79 kg y los contenedores suman 18,527.79 kg (diferencia +1,250.00 kg) |
| PBL2611007 | SOBREPESO | error | PBLU7571112 (20GP) pesa 29,400.00 kg; límite 28,000 kg |
| SCS2611005 | FLETE_INCOTERM | advertencia | FOB suele ir con flete COLLECT, pero el BL dice PREPAID |
| SCS2611006 | DIGITO_CONTROL | error | SCSU4015722 no pasa la verificación |
| SCS2611009 | CAMPO_FALTANTE | error | No se encontró 'consignee' |
| CNP2611007 | HBL_SIN_MBL | error | No hay un MBL SCS2611099 en el lote |
| RLG2611008 | CONTENEDOR_NO_EN_MBL | error | PBLU1352539 no figura en el MBL PBL2611001 |
