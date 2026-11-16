# Plan de implementación: TransaCore - Normalización y métricas de transacciones

**Rama**: `001-transaction-normalization` | **Fecha**: 2026-11-15 | **Especificación**: [spec.md](./spec.md)

**Entrada**: Requisitos de la funcionalidad en `specs/001-transaction-normalization/spec.md`

## Resumen

TransaCore aceptará archivos JSON con hasta 1.000 registros, reconocerá la
fuente de cada uno mediante configuración, normalizará y validará los datos, y
conservará tanto los resultados aceptados como los rechazados. Una aplicación
FastAPI renderizada en el servidor permitirá consultar historial, métricas,
transacciones filtradas y rechazos. Cada importación se persistirá como una
unidad atómica en SQLite para evitar historiales parciales ante errores de
almacenamiento.

## Contexto técnico

**Lenguaje/Versión**: Python 3.11 o posterior.

**Dependencias principales**: FastAPI, Uvicorn, Jinja2 y python-multipart.
SQLite, JSON, `Decimal`, `datetime` y `zoneinfo` provienen de la biblioteca
estándar de Python.

**Almacenamiento**: SQLite local en `instance/transacore.sqlite3`; no requiere
un servicio de base de datos. Los montos se almacenarán como texto decimal
canónico para evitar pérdida de precisión.

**Pruebas**: pytest; FastAPI TestClient y HTTPX para pruebas de rutas y flujos
web.

**Plataforma objetivo**: Aplicación local para navegador moderno, servida solo
en la interfaz de loopback. El entorno de desarrollo actual es Linux; no se
requieren rutas ni servicios específicos del sistema operativo.

**Tipo de proyecto**: Aplicación web local renderizada en el servidor, con
procesamiento de datos y persistencia locales.

**Objetivos de rendimiento**: Procesar completamente archivos de hasta 1.000
registros. No se ha especificado un objetivo de latencia.

**Restricciones**:

- La raíz del JSON debe ser una lista; cada elemento se contabiliza, incluidos
  los elementos que no sean objetos y deban rechazarse.
- Un archivo que supere 1.000 elementos o no sea JSON válido falla como
  procesamiento completo; no se guarda un resultado parcial exitoso.
- Un error de un registro no detiene los demás. Registros repetidos se
  contabilizan por posición, sin deduplicación.
- Las reglas variables por fuente y los vocabularios configurables residen en
  JSON. No se envían transacciones a servicios externos.
- Los resultados se conservan sin vencimiento automático. SQLite no cifra sus
  archivos por defecto; la protección del archivo local corresponde al sistema
  operativo y a la persona que lo ejecuta.
- Para eliminar el historial, la persona operadora borra manualmente el archivo
  local de SQLite. La interfaz no ofrece borrado selectivo ni una acción para
  borrar el historial.

**Alcance**: Una persona operadora local, múltiples ejecuciones persistentes y
hasta 1.000 registros por archivo. No incluye cuentas de usuario, operación
multiusuario, deduplicación, transmisión a servicios externos ni eliminación
selectiva desde la interfaz.

## Verificación de la constitución

| Requisito | Decisión de diseño | Resultado |
|---|---|---|
| Python, FastAPI, HTML y Bootstrap | Paquete Python modular, páginas Jinja2 con Bootstrap local | Cumple |
| Normalización, validación, métricas e interfaz separadas | Módulos de dominio independientes de rutas y plantillas | Cumple |
| Reglas configurables | Un archivo JSON con fuentes, campos, separadores, alias, estados, formatos y zonas horarias | Cumple |
| Rechazo sin pérdida y errores explícitos | Persistencia de cada rechazo con JSON de origen y todos sus motivos; errores de archivo/configuración visibles | Cumple |
| Historial, conteos y totales verificables | Ejecuciones y resúmenes persistidos en SQLite; sumas con `Decimal` por moneda | Cumple |
| Interfaz interactiva y pruebas | Filtros HTML por estado, moneda, fuente y fechas; pytest para dominio, persistencia y rutas | Cumple |
| SDD y documentación en español | Especificación, plan y diseño en español; README y nota técnica previstos | Cumple |

No se identifican incumplimientos de la constitución ni excepciones que
requieran justificación.

## Estructura del proyecto

### Documentación de esta funcionalidad

```text
specs/001-transaction-normalization/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── web-ui.md
```

### Código fuente previsto (raíz del proyecto)

```text
config/
└── normalization.json
data/
└── samples/
    └── transacciones_ejemplo.json
instance/
└── .gitkeep
src/
└── transacore/
    ├── __init__.py
    ├── main.py
    ├── config.py
    ├── models.py
    ├── normalization.py
    ├── validation.py
    ├── processing.py
    ├── metrics.py
    ├── storage.py
    └── web/
        ├── __init__.py
        ├── app.py
        ├── templates/
        │   ├── base.html
        │   ├── runs.html
        │   ├── run_detail.html
        │   ├── transactions.html
        │   └── rejections.html
        └── static/
            ├── css/
            │   └── bootstrap.min.css
            └── js/
                └── bootstrap.bundle.min.js
tests/
├── unit/
│   ├── test_config.py
│   ├── test_normalization.py
│   ├── test_validation.py
│   └── test_metrics.py
└── integration/
    ├── test_processing.py
    ├── test_storage.py
    └── test_web.py
docs/
└── nota-tecnica.md
README.md
pyproject.toml
.gitignore
```

**Decisión de estructura**: Un solo paquete `src/transacore` agrupa
normalización, validación, procesamiento, métricas, almacenamiento e interfaz
sin crear servicios desplegables separados. `processing.py` coordina el flujo
por archivo; las rutas coordinan casos de uso y presentación sin implementar
lógica de negocio. El diseño mantiene una instancia de SQLite y permite probar
cada módulo de dominio sin iniciar un servidor.
