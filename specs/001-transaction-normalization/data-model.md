# Modelo de datos de TransaCore

## Convenciones

- Los importes se parsean y agregan con `Decimal`; SQLite los conserva como
  texto decimal canónico, nunca como `float`.
- Las fechas se guardan en ISO 8601 con offset UTC explícito (`+00:00`). Las
  fechas de origen sin zona horaria se interpretan con la zona de la fuente
  configurada antes de convertirlas a UTC.
- El JSON de origen se conserva semánticamente como JSON, incluyendo para los
  rechazos, para que su estructura y valores puedan inspeccionarse.
- Una ejecución identifica cada ocurrencia por su posición en el archivo. No
  hay unicidad por identificador, monto, fecha o contenido; los duplicados se
  mantienen por separado.
- Los estados aceptados pertenecen al vocabulario configurado:
  `pendiente`, `exitosa`, `fallida` o `cancelada`.

## Entidades

### Definición de origen

Configuración, no fila de base de datos. Describe cómo reconocer y procesar una
fuente.

| Campo | Descripción |
|---|---|
| `name` | Nombre interno estable de la fuente. |
| `match` | Criterio de identificación, como el valor esperado de un campo. |
| `fields` | Mapeo de monto, moneda, estado, fecha e identificador opcional a las claves de entrada. |
| `amount` | Separadores decimal y de miles admitidos para esa fuente. |
| `status_map` | Alias de estado de origen a un estado canónico configurado. |
| `date_formats` | Formatos aceptados para esa fuente. |
| `timezone` | Zona IANA usada si la fecha de origen no incluye zona. |

La configuración global declara las monedas ISO 4217 admitidas y sus alias, el
vocabulario de estados, el límite de 1.000 registros y la zona canónica UTC.

### Ejecución de procesamiento (`processing_runs`)

Una importación aceptada por el sistema, incluso si todos sus registros quedan
rechazados por errores individuales.

| Campo | Tipo lógico | Regla |
|---|---|---|
| `id` | Entero | Clave primaria local. |
| `created_at` | Fecha-hora UTC | Momento en que se guardó la ejecución. |
| `file_name` | Texto | Nombre informativo del archivo recibido, no ruta del cliente. |
| `total_count` | Entero | Total de elementos de la lista de entrada. |
| `valid_count` | Entero | Número de transacciones normalizadas. |
| `rejected_count` | Entero | Número de registros rechazados. |
| `config_digest` | Texto | Huella de la configuración aplicada para trazabilidad. |

Invariante: `total_count = valid_count + rejected_count`. Una raíz JSON
ilegible, inválida o superior a 1.000 elementos no crea una ejecución.

### Transacción normalizada (`transactions`)

Solo contiene registros aceptados.

| Campo | Tipo lógico | Regla |
|---|---|---|
| `id` | Entero | Clave primaria local. |
| `run_id` | Entero | Referencia a `processing_runs`. |
| `record_index` | Entero | Posición de origen, empezando en 1; único dentro de la ejecución. |
| `source` | Texto | Fuente identificada y configurada. |
| `source_id` | Texto opcional | Identificador de origen cuando exista; no se usa para deduplicar. |
| `amount` | Decimal como texto | Monto interpretable con signo y sin pérdida de precisión. |
| `currency` | Texto | Código ISO 4217 admitido por configuración. |
| `status` | Texto | Estado del vocabulario canónico configurado. |
| `occurred_at` | Fecha-hora | ISO 8601 en UTC con offset explícito. |
| `raw_json` | JSON como texto | Registro de origen para auditoría y comparación. |

### Registro rechazado (`rejected_records`)

Conserva una entrada que no cumple todos los requisitos de aceptación.

| Campo | Tipo lógico | Regla |
|---|---|---|
| `id` | Entero | Clave primaria local. |
| `run_id` | Entero | Referencia a `processing_runs`. |
| `record_index` | Entero | Posición de origen, empezando en 1; único dentro de la ejecución. |
| `source` | Texto opcional | Fuente identificada, si fue posible. |
| `raw_json` | JSON como texto | Contenido original del elemento sin normalización destructiva. |
| `reasons_json` | Lista JSON de motivos | Al menos un código y mensaje comprensible por cada rechazo detectado. |

Un elemento que no sea un objeto JSON también se conserva y rechaza con un
motivo específico. Si faltan varios campos o varios valores son inválidos, se
acumulan todos los motivos aplicables en vez de detener la validación en el
primero.

### Métricas guardadas (`status_metrics`, `currency_metrics`)

Resumen inmutable de cada ejecución, derivado solo de sus transacciones
aceptadas.

- `status_metrics`: cantidad por estado canónico.
- `currency_metrics`: total decimal por código de moneda; no mezcla monedas.
- Los conteos de válidos y rechazados se conservan en `processing_runs`.

Las métricas se guardan en la misma transacción SQLite que las filas de la
ejecución. Si falla cualquier inserción, no queda un resumen de éxito parcial.

## Reglas de validez

Un registro solo se incorpora a `transactions` si se identificó su fuente y se
pudieron normalizar los campos obligatorios de monto, moneda, estado y fecha.
La fuente desconocida, campos ausentes, monto ambiguo/no interpretable, moneda
no soportada, estado sin mapeo, fecha inválida o zona horaria ausente sin
configuración producen uno o más motivos y una fila en `rejected_records`.

Los errores de formato JSON, configuración o límite de registros detienen la
ejecución completa antes de guardar resultados. Un error aislado de un elemento
no detiene el procesamiento de los demás.

## Filtros de consulta

Los filtros aplican solo a transacciones aceptadas dentro de una ejecución.
`desde` y `hasta` usan fechas `AAAA-MM-DD` sobre la fecha canónica UTC; ambos
extremos son inclusivos. Un inicio posterior al fin devuelve un error de
validación visible en español, no una lista vacía presentada como válida.
