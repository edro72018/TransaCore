# Archivos de entrada de ejemplo

Carga estos archivos desde la interfaz web. Los resultados siguientes usan
`config/normalization.json` sin modificaciones.

| Archivo | Registros | Válidos | Rechazados | Totales de registros válidos |
|---|---:|---:|---:|---|
| `transacciones_ejemplo.json` | 10 | 3 | 7 | USD 2501.50; EUR -1234.50 |
| `transacciones_validas.json` | 6 | 6 | 0 | USD 1200.00; EUR 1900.00 |
| `transacciones_errores_repetidos.json` | 7 | 2 | 5 | USD 75.00; EUR 125.00 |

## Lote válido

Combina las fuentes alpha y beta, alias de monedas, montos negativos y distintos
formatos de fechas. Estados esperados: `exitosa: 2`, `pendiente: 2`,
`cancelada: 1`, `fallida: 1`.

Un estado de negocio `fallida` no implica rechazo de validación: la transacción
puede tener un formato correcto aunque la operación haya fallado.

## Errores repetidos

Motivos esperados:

- `currency_invalid`: 3 registros con la moneda ficticia `XYZ`.
- `date_invalid`: 1 registro con una fecha imposible.
- `date_missing`: 1 registro sin fecha.

La causa dominante es `currency_invalid`: afecta al 60% de los cinco registros
rechazados. Fuentes afectadas: alpha (3) y beta (2). Estados de los registros
válidos: `exitosa: 1`, `pendiente: 1`.

Este ejemplo permite revisar las recomendaciones del auditor: una moneda
ficticia y una fecha imposible deben corregirse en los datos de entrada, no
aceptarse ampliando las reglas de configuración automáticamente.

## Consultar el resultado

Después de cargar cada archivo, desde la raíz de TransaCore:

```bash
uv run transacore-agent --agente analista
uv run transacore-agent --agente auditor --json
```

Sin `--run`, se consulta la última carga. Usa `--run ID` para elegir una anterior.
