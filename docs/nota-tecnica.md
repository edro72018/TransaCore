# Nota técnica de TransaCore

TransaCore convierte datos heterogéneos a un esquema común con fuente, monto
decimal, moneda ISO 4217, estado normalizado y fecha en UTC. Se eligió
`Decimal` para no sumar montos mediante aritmética binaria aproximada. Los
alias, formatos, estados, separadores y convenciones de fecha viven en
`config/normalization.json`.

Los registros válidos se guardan separados de los rechazados. Cada rechazo
conserva el registro de origen y todos los motivos detectados; una falla de un
registro no detiene la importación. Los datos se guardan localmente y la
interfaz no ofrece borrado: el historial se elimina quitando el archivo local
de SQLite. Esta política evita perder datos de forma silenciosa y mantiene la
operación sencilla para una persona usuaria local.

La IA ayudó a estructurar el diseño y sugirió renderizado del lado del servidor,
uso de `Decimal` y transacciones SQLite atómicas; estas decisiones se aceptaron
por mantener una sola aplicación local, exactitud monetaria y persistencia sin
filas parciales. Se consideró una separación física de frontend y backend, pero
se descartó para esta versión: las páginas FastAPI con Bootstrap satisfacen la
exploración requerida sin añadir una segunda aplicación.
