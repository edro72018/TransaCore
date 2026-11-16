# Tareas: TransaCore - Normalización y métricas de transacciones

**Entrada**: Documentos de diseño de `specs/001-transaction-normalization/`

**Requisitos previos**: [plan.md](./plan.md), [spec.md](./spec.md),
[research.md](./research.md), [data-model.md](./data-model.md) y
[contracts/web-ui.md](./contracts/web-ui.md).

**Pruebas**: Se incluyen porque la especificación y la constitución requieren
pruebas automatizadas de las reglas de dominio, persistencia e interfaz. En cada
historia, escribir primero las pruebas y comprobar que fallan antes de
implementar el comportamiento.

**Organización**: Las tareas se agrupan por historia de usuario para entregar
incrementos verificables.

## Fase 1: Preparación

**Propósito**: Inicializar el paquete y las herramientas del proyecto.

- [X] T001 [P] Crear `pyproject.toml` con Python `>=3.11`, dependencias FastAPI, Uvicorn, Jinja2 y python-multipart, y dependencias de desarrollo pytest y HTTPX.
- [X] T002 [P] Crear `.gitignore` para excluir `.venv/`, cachés de Python y `instance/transacore.sqlite3` con sus archivos auxiliares.
- [X] T003 [P] Crear el paquete en `src/transacore/`, `src/transacore/web/`, `tests/unit/`, `tests/integration/`, `config/`, `data/samples/`, `docs/` e `instance/`, incluyendo los `__init__.py` y `instance/.gitkeep` necesarios.

---

## Fase 2: Fundamentos

**Propósito**: Preparar modelos, configuración, persistencia y aplicación base
que bloquean todas las historias.

- [X] T004 [P] Escribir primero en `tests/unit/test_config.py` pruebas para cargar una configuración válida desde JSON y reportar errores contextuales ante archivo ausente, JSON ilegible o reglas inconsistentes.
- [X] T005 [P] Escribir primero en `tests/integration/test_storage.py` pruebas para crear el esquema SQLite, preservar restricciones de integridad y revertir una transacción fallida sin dejar una ejecución parcial.
- [X] T006 [P] Definir en `src/transacore/models.py` los modelos tipados de ejecución, transacción normalizada, rechazo, métricas y filtros; respetar los campos y restricciones de [data-model.md](./data-model.md), incluidos estados canónicos, monto decimal exacto, moneda ISO admitida, fecha UTC, identificador opcional y posición única por ejecución.
- [X] T007 [P] Implementar en `src/transacore/config.py` la lectura y validación estricta de JSON, incluidos los mapeos por fuente, sin valores predeterminados silenciosos y con errores que identifiquen la regla inválida.
- [X] T008 Implementar en `src/transacore/storage.py` la inicialización de las tablas descritas en [data-model.md](./data-model.md), activar las claves foráneas y conservar literalmente estas restricciones: `total_count = valid_count + rejected_count`; `file_name`: “Nombre informativo del archivo recibido, no ruta del cliente.”; `total_count`: “Total de elementos de la lista de entrada.”; `valid_count`: “Número de transacciones normalizadas.”; `rejected_count`: “Número de registros rechazados.”; `record_index`: “Posición de origen, empezando en 1; único dentro de la ejecución.”; `source`: “Fuente identificada y configurada.”; `source_id`: “Identificador de origen cuando exista; no se usa para deduplicar.”; `amount`: “Monto interpretable con signo y sin pérdida de precisión.”; `currency`: “Código ISO 4217 admitido por configuración.”; `status`: “Estado del vocabulario canónico configurado.”; `occurred_at`: “ISO 8601 en UTC con offset explícito.”; `raw_json`: “Registro de origen para auditoría y comparación.” y “Contenido original del elemento sin normalización destructiva.”; `reasons_json`: “Al menos un código y mensaje comprensible por cada rechazo detectado.”; `status_metrics`: cantidad por estado canónico; `currency_metrics`: total decimal por código de moneda, sin mezclar monedas.
- [X] T009 [P] Crear en `src/transacore/web/app.py` la fábrica FastAPI, la configuración de Jinja2 y el montaje de archivos estáticos locales, manteniendo las reglas de dominio fuera de rutas y plantillas.
- [X] T010 Implementar en `src/transacore/main.py` el punto de entrada ejecutable y arrancar Uvicorn únicamente en `127.0.0.1`.

**Punto de control**: Paquete instalable, configuración tipada, base SQLite y
fábrica web listos para las historias.

---

## Fase 3: Historia de usuario 1 - Normalizar y validar transacciones (Prioridad: P1) - MVP

**Objetivo**: Procesar registros de varias fuentes, normalizar los válidos y
conservar los rechazados con todos sus motivos, sin perder duplicados.

**Prueba independiente**: Cargar un archivo de muestra con fuentes y formatos
distintos; comprobar que cada elemento se contabiliza como válido o rechazado,
que los datos rechazados conservan su origen y motivos, y que un rechazo
individual no impide procesar el resto.

### Pruebas de la historia 1

- [X] T011 [P] [US1] Escribir primero en `tests/unit/test_normalization.py` pruebas para montos con signos y separadores configurados o ambiguos, alias de moneda, mapeo de estados, varios formatos de fecha configurados y fechas con/sin zona horaria.
- [X] T012 [P] [US1] Escribir primero en `tests/unit/test_validation.py` pruebas para elementos que no sean objetos, fuente desconocida, campos obligatorios ausentes y acumulación de motivos por monto, moneda, estado y fecha inválidos.
- [X] T013 [P] [US1] Escribir primero en `tests/integration/test_processing.py` pruebas de archivo JSON mal formado, raíz que no sea lista, elementos que no sean objetos, procesamiento completo de 1.000 elementos y error sin ejecución parcial con 1.001, conservación de duplicados, contabilización completa y reversión de transacción ante un fallo de persistencia.
- [X] T014 [P] [US1] Escribir primero en `tests/integration/test_web.py` pruebas de carga multipart exitosa con redirección HTTP 303 y de error explícito sin ejecución parcial ante archivo inválido o exceso del límite.

### Implementación de la historia 1

- [X] T015 [P] [US1] Crear `config/normalization.json` con fuentes reconocibles, campos de origen, separadores monetarios por fuente, alias de monedas ISO 4217, estados `pendiente`, `exitosa`, `fallida` y `cancelada`, formatos de fecha, zonas horarias y límite de 1.000 elementos.
- [X] T016 [P] [US1] Crear `data/samples/transacciones_ejemplo.json` con registros válidos de varias fuentes, formatos de fecha distintos, duplicados y casos de moneda desconocida, monto mal formado, estado no mapeado, fecha inválida, fuente desconocida y campos faltantes.
- [X] T017 [US1] Implementar en `src/transacore/normalization.py` la identificación de fuente y la conversión de monto, moneda, estado y fecha conforme a `config/normalization.json`; rechazar valores ambiguos sin corregirlos por suposición.
- [X] T018 [US1] Implementar en `src/transacore/validation.py` la validación de campos obligatorios y la recopilación de todos los motivos aplicables por registro, sin detener la validación de los registros siguientes.
- [X] T019 [P] [US1] Añadir a `src/transacore/storage.py` operaciones para guardar una ejecución y sus transacciones aceptadas o rechazadas en una única transacción SQLite, conservando JSON de origen, posición e identificador opcional.
- [X] T020 [US1] Implementar en `src/transacore/processing.py` la coordinación de carga y procesamiento: exigir raíz JSON de tipo lista, rechazar archivos con más de 1.000 elementos antes de persistir, procesar cada ocurrencia por separado y guardar todo el resultado de forma atómica, incluyendo el nombre informativo y la huella de configuración de la ejecución.
- [X] T021 [P] [US1] Incorporar Bootstrap 5 local en `src/transacore/web/static/css/bootstrap.min.css` y `src/transacore/web/static/js/bootstrap.bundle.min.js`, sin dependencias de CDN en tiempo de ejecución.
- [X] T022 [P] [US1] Crear `src/transacore/web/templates/base.html` y `src/transacore/web/templates/runs.html` con estructura Bootstrap local, formulario de carga y mensajes en español.
- [X] T023 [P] [US1] Crear `src/transacore/web/templates/run_detail.html` para mostrar el conteo total, aceptados y rechazados de una ejecución guardada.
- [X] T024 [US1] Añadir en `src/transacore/web/app.py` las rutas `GET /`, `POST /runs` y `GET /runs/{run_id}`; conectar la carga con `processing.py`, redirigir con HTTP 303 al completar y presentar errores de archivo/configuración en español sin respuestas de éxito engañosas.

**Punto de control**: El flujo de carga web completa el procesamiento y la
persistencia; las pruebas de la historia 1 verifican separación, motivos,
duplicados y límites.

---

## Fase 4: Historia de usuario 2 - Revisar las métricas (Prioridad: P2)

**Objetivo**: Consultar conteos y totales monetarios exactos de una ejecución,
calculados solo a partir de transacciones válidas.

**Prueba independiente**: Para datos conocidos, comparar total, válidos,
rechazados, conteos por estado y sumas agrupadas por moneda; volver a abrir la
base para comprobar persistencia de las métricas.

### Pruebas de la historia 2

- [X] T025 [P] [US2] Escribir primero en `tests/unit/test_metrics.py` pruebas para la igualdad entre total, válidos y rechazados, conteos por estado y sumas `Decimal` por moneda que excluyan rechazos y no mezclen monedas.
- [X] T026 [P] [US2] Ampliar primero `tests/integration/test_storage.py` con pruebas que guarden métricas junto a una ejecución y las recuperen sin cambios al abrir de nuevo la base SQLite.

### Implementación de la historia 2

- [X] T027 [P] [US2] Implementar en `src/transacore/metrics.py` el cálculo puro de conteos y totales monetarios desde transacciones aceptadas, usando `Decimal` y agrupación obligatoria por código de moneda.
- [X] T028 [P] [US2] Añadir en `src/transacore/storage.py` la persistencia y consulta de `status_metrics` y `currency_metrics`, permitiendo guardar el resumen en la misma transacción de base de datos que la ejecución correspondiente.
- [X] T029 [US2] Actualizar `src/transacore/processing.py` para calcular y persistir las métricas junto con cada importación, y completar `GET /runs/{run_id}` en `src/transacore/web/app.py` y `src/transacore/web/templates/run_detail.html` para presentarlas en español.

**Punto de control**: Las métricas se verifican con resultados exactos y
permanecen disponibles tras reiniciar la aplicación.

---

## Fase 5: Historia de usuario 3 - Explorar aceptadas y rechazadas (Prioridad: P3)

**Objetivo**: Filtrar transacciones válidas y consultar datos originales y
motivos de rechazo desde la interfaz.

**Prueba independiente**: Combinar filtros de estado, moneda, fuente y fechas;
comprobar resultados vacíos, rango invertido y detalle de rechazos en español.

### Pruebas de la historia 3

- [X] T030 [P] [US3] Escribir primero en `tests/integration/test_web.py` pruebas para filtros combinados, resultados vacíos, rango de fechas invertido, registros rechazados con motivos, errores 404 y contenido de interfaz en español.
- [X] T031 [P] [US3] Ampliar primero `tests/unit/test_validation.py` con pruebas para fechas `AAAA-MM-DD`, extremos inclusivos en UTC y rechazo de un inicio posterior al fin.

### Implementación de la historia 3

- [X] T032 [P] [US3] Añadir a `src/transacore/validation.py` la validación de parámetros de fecha `desde` y `hasta`, interpretados como días UTC inclusivos, y producir un error claro cuando el inicio sea posterior al fin.
- [X] T033 [P] [US3] Añadir a `src/transacore/storage.py` consultas de transacciones por ejecución con filtros opcionales de estado, moneda, fuente y fechas; ordenar explícitamente los resultados y exponer los registros rechazados con su JSON original y motivos.
- [X] T034 [US3] Añadir en `src/transacore/web/app.py` las rutas `GET /runs/{run_id}/transactions` y `GET /runs/{run_id}/rejections`; combinar los filtros activos y renderizar errores de validación o 404 en español.
- [X] T035 [P] [US3] Crear `src/transacore/web/templates/transactions.html` y `src/transacore/web/templates/rejections.html` con filtros combinables, estado vacío explícito, datos originales y motivos de cada rechazo.

**Punto de control**: La interfaz permite encontrar registros con filtros
combinables e investigar los rechazos sin transmitir datos fuera del entorno
local.

---

## Fase 6: Pulido y validación final

**Propósito**: Documentar el uso y confirmar los criterios de aceptación
integrados.

- [X] T036 [P] Documentar en `README.md` la instalación, activación del entorno virtual, ejecución local, configuración JSON, ubicación del historial y ejecución de pruebas.
- [X] T037 [P] Crear `docs/nota-tecnica.md` de máximo una página con esquema, reglas, política de rechazo y uso de IA; declarar solo sugerencias realmente aceptadas, ajustadas o descartadas y justificar cada decisión.
- [X] T038 Validar en `specs/001-transaction-normalization/quickstart.md` los comandos y escenarios de carga válida, archivo mal formado, 1.001 elementos, filtros, persistencia tras reinicio y rango de fechas inválido; corregir cualquier desajuste entre guía e implementación.
- [X] T039 Ejecutar la suite `pytest` y comprobar que `tests/unit/` y `tests/integration/` pasan con almacenamiento temporal, sin escribir en `instance/transacore.sqlite3`.

---

## Dependencias y orden de ejecución

### Dependencias entre fases

- **Preparación (Fase 1)**: Sin dependencias; sus tareas pueden ejecutarse en paralelo.
- **Fundamentos (Fase 2)**: Depende de la preparación y bloquea todas las historias.
- **Historia 1 (Fase 3)**: Depende de los fundamentos; es el MVP recomendado.
- **Historia 2 (Fase 4)**: Depende de la Historia 1 porque calcula y presenta métricas sobre las transacciones persistidas.
- **Historia 3 (Fase 5)**: Depende de las Historias 1 y 2 porque explora ejecuciones guardadas y amplía la navegación del detalle.
- **Pulido (Fase 6)**: Depende de las historias que se vayan a entregar; la validación final requiere el flujo integrado.

### Dependencias dentro de las historias

- **US1**: Pruebas primero; configuración, normalización, validación y persistencia alimentan el coordinador de procesamiento; las rutas consumen el servicio y el almacenamiento.
- **US2**: Las pruebas preceden al cálculo y persistencia de métricas; la vista depende de ambas capas.
- **US3**: Las pruebas preceden a la validación de filtros y consultas; las rutas dependen de consultas y validación.

### Oportunidades de paralelismo

- **Preparación**: T001, T002 y T003 operan en archivos distintos.
- **Fundamentos**: T004-T005 pueden escribirse en paralelo; T006-T007 y T009 también son independientes; T008 espera a T006; T010 espera a T009.
- **US1**: T011-T014 son pruebas independientes; T015-T016 son archivos distintos; T019 y T021-T023 pueden avanzar en paralelo una vez definidos los contratos.
- **US2**: T025-T026 son pruebas independientes; T027 puede desarrollarse en paralelo con T028; T029 requiere que cálculo y almacenamiento estén listos.
- **US3**: T030-T031 son pruebas independientes; T032, T033 y T035 trabajan en archivos distintos; T034 integra sus resultados.
- **Pulido**: T036 y T037 son documentos independientes; T038-T039 se ejecutan después de integrar las historias.

## Ejemplos de ejecución en paralelo

### Historia de usuario 1

```text
Tarea: Escribir pruebas unitarias de normalización en tests/unit/test_normalization.py
Tarea: Escribir pruebas unitarias de validación en tests/unit/test_validation.py
Tarea: Crear la configuración de fuentes en config/normalization.json
Tarea: Crear los datos de muestra en data/samples/transacciones_ejemplo.json
```

### Historia de usuario 2

```text
Tarea: Escribir pruebas de métricas en tests/unit/test_metrics.py
Tarea: Escribir pruebas de persistencia de métricas en tests/integration/test_storage.py
Tarea: Implementar el cálculo de métricas en src/transacore/metrics.py
```

### Historia de usuario 3

```text
Tarea: Escribir pruebas de interfaz de filtros y rechazos en tests/integration/test_web.py
Tarea: Escribir pruebas del rango UTC en tests/unit/test_validation.py
Tarea: Crear las vistas de resultados en src/transacore/web/templates/transactions.html y src/transacore/web/templates/rejections.html
```

## Estrategia de implementación

### MVP primero

1. Completar preparación y fundamentos.
2. Completar la Historia 1: cargar, normalizar, validar y guardar cada registro
   o su rechazo mediante la interfaz web.
3. Ejecutar las pruebas unitarias y de integración de US1 y validar el conjunto
   de muestra.
4. Detenerse en el punto de control de US1 para demostrar el flujo base antes
   de añadir métricas y filtros.

### Entrega incremental

1. Preparación y fundamentos → estructura y persistencia listas.
2. US1 → procesamiento local y conservación sin pérdida (MVP).
3. US2 → métricas verificables por estado y moneda.
4. US3 → exploración filtrable y detalle de rechazos.
5. Pulido → README, nota técnica y validación completa del quickstart.
