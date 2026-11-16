# Investigación y decisiones técnicas

## Aplicación web local

**Decisión**: FastAPI con páginas HTML renderizadas en el servidor mediante
Jinja2. La carga de archivos usa formularios multipart; Bootstrap 5 se sirve
desde archivos estáticos locales. Las operaciones de consulta usan parámetros
GET y el envío de una carga exitosa redirige a la página de la ejecución.

**Motivo**: Esta opción satisface la interfaz obligatoria con una sola
aplicación Python y sin trasladar reglas de dominio al navegador. Los recursos
locales evitan que la interfaz dependa de un CDN o transmita datos a un tercero.
Los manejadores que lean archivos o accedan a SQLite serán síncronos para no
bloquear un bucle asíncrono con operaciones de entrada/salida síncronas.

**Alternativas consideradas**: Una API JSON con frontend separado añade un
segundo proyecto y complejidad que no requiere el alcance local. Bootstrap
desde CDN simplifica la instalación, pero introduce una dependencia de red en
tiempo de ejecución.

**Fuentes**:

- [FastAPI: plantillas](https://fastapi.tiangolo.com/advanced/templates/)
- [FastAPI: archivos estáticos](https://fastapi.tiangolo.com/tutorial/static-files/)
- [FastAPI: carga de archivos](https://fastapi.tiangolo.com/tutorial/request-files/)
- [FastAPI: formularios](https://fastapi.tiangolo.com/tutorial/request-forms/)
- [FastAPI: pruebas](https://fastapi.tiangolo.com/tutorial/testing/)
- [Bootstrap: descarga](https://getbootstrap.com/docs/5.3/getting-started/download/)

## Reglas y configuración

**Decisión**: Un archivo `config/normalization.json` describe las fuentes,
criterios para reconocerlas, nombres de campos, reglas de separadores decimales
y de miles, alias de moneda, mapas de estado, formatos de fecha y zonas
horarias. El vocabulario canónico de estados y el límite de registros también
se declaran allí. La carga valida la estructura y falla con un mensaje
contextual si la configuración es ilegible o inconsistente.

**Motivo**: La constitución requiere que las reglas que varían por fuente sean
explícitas y no se dupliquen como constantes de negocio. La configuración única
facilita revisar los mapeos sin alterar los módulos de procesamiento.

**Alternativas consideradas**: Incluir reglas en código impide que la
configuración sea la fuente de verdad; un servicio remoto de configuración
contradice el procesamiento local y no es necesario para una persona operadora.

## Aritmética monetaria

**Decisión**: Parsear números a `Decimal`, validar texto decimal canónico y
persistir el monto normalizado como texto decimal. Agregar con `Decimal`,
agrupando siempre por código de moneda.

**Motivo**: La documentación de Python indica que `Decimal` representa
exactamente decimales como 0,1 y es preferible en aplicaciones contables donde
importan invariantes exactas. SQLite no tiene un tipo decimal nativo que
garantice esa semántica. Los valores ambiguos según los separadores configurados
se rechazan en vez de adivinar.

**Alternativas consideradas**: `float`/SQLite `REAL` pueden introducir
imprecisión binaria. Guardar centavos como enteros requeriría fijar escalas por
moneda, una decisión de dominio que no forma parte de la especificación actual.

**Fuentes**:

- [Python: módulo `decimal`](https://docs.python.org/3/library/decimal.html)
- [SQLite: tipos de datos](https://www.sqlite.org/datatype3.html)

## Persistencia y atomicidad

**Decisión**: Usar el módulo `sqlite3` de la biblioteca estándar y guardar cada
ejecución completa en una transacción de base de datos. Preparar y validar el
archivo antes de persistir; confirmar la ejecución y sus filas juntas o
revertirlas juntas ante un error de escritura. Cada fila conserva su posición
de origen para que duplicados sigan siendo ocurrencias distintas. Toda consulta
que dependa del orden lo especifica explícitamente.

**Motivo**: SQLite ofrece persistencia local sin un servicio adicional. Una
transacción explícita evita que un fallo al guardar deje una ejecución parcial
presentada como completa. La identidad por posición evita deduplicar por
coincidencias de monto o fecha.

**Alternativas consideradas**: Archivos JSON separados no ofrecen una
transacción sencilla entre ejecución, transacciones y rechazos. Un servidor
PostgreSQL agrega instalación y administración innecesarias. No se usará
`REAL` para montos ni `INSERT OR REPLACE` para registros de origen.

**Límites y privacidad**: El historial no vence y no hay eliminación selectiva
en la interfaz. SQLite estándar no cifra el archivo; no debe asumirse cifrado
en reposo. El acceso al archivo depende de los permisos del sistema operativo.
La aplicación no incluye identificadores personales ni datos de cuenta en el
alcance y no transmitirá transacciones fuera de la máquina local.

**Fuentes**:

- [Python: módulo `sqlite3`](https://docs.python.org/3/library/sqlite3.html)
- [SQLite: transacciones](https://www.sqlite.org/lang_transaction.html)
- [SQLite: restricciones de unicidad](https://www.sqlite.org/lang_createtable.html#unique_constraints)
- [SQLite: resolución de conflictos](https://www.sqlite.org/lang_conflict.html)
- [SQLite: ordenación de resultados](https://www.sqlite.org/lang_select.html#orderby)

## Pruebas y validación de interfaz

**Decisión**: pytest cubrirá reglas unitarias y persistencia; FastAPI TestClient
con HTTPX cubrirá rutas, filtros y carga de formularios. Las pruebas usarán una
base SQLite temporal para no modificar el historial local.

**Motivo**: La documentación de FastAPI presenta TestClient para verificar
aplicaciones sin levantar un servidor. Las pruebas pequeñas permiten validar el
contrato web y el dominio separadamente.

**Alternativas consideradas**: Pruebas manuales únicamente no verifican de
manera reproducible los requisitos medibles de conteo, filtrado y conservación.

**Fuentes**:

- [FastAPI: pruebas](https://fastapi.tiangolo.com/tutorial/testing/)
- [HTTPX: compatibilidad](https://www.python-httpx.org/compatibility/)
- [pytest: documentación](https://docs.pytest.org/en/stable/)
