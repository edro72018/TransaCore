# Contrato de la interfaz web

## Generalidades

- La interfaz y los mensajes para la persona operadora están en español.
- Las páginas son HTML renderizado en el servidor con FastAPI y plantillas
  Jinja2; Bootstrap se sirve desde archivos estáticos locales.
- La aplicación escucha solo en loopback por defecto. No hay endpoints que
  transmitan transacciones a servicios externos.
- Los errores de validación se muestran con mensajes claros; no se presentan
  resultados incompletos como procesamientos exitosos.
- Fechas de filtro: `AAAA-MM-DD`, interpretadas en UTC y con extremos
  inclusivos.

## Rutas

| Método y ruta | Entrada | Resultado |
|---|---|---|
| `GET /` | Ninguna | Historial de ejecuciones, ordenado de la más reciente a la más antigua, y formulario de carga. |
| `POST /runs` | `multipart/form-data`, campo `file` | Procesa un archivo JSON. Ante éxito redirige con HTTP 303 a `/runs/{id}`. Ante JSON inválido, configuración inválida o más de 1.000 registros muestra error y no guarda una ejecución parcial. |
| `GET /runs/{run_id}` | Identificador de ejecución | Métricas: total, aceptados, rechazados, conteos por estado y totales por moneda. |
| `GET /runs/{run_id}/transactions` | Opcionales: `estado`, `moneda`, `fuente`, `desde`, `hasta` | Tabla de aceptadas filtrada por todos los parámetros presentes. Si no hay coincidencias, presenta un estado vacío explícito. |
| `GET /runs/{run_id}/rejections` | Identificador de ejecución | Lista de registros rechazados, JSON de origen y cada motivo asociado. |

Un identificador de ejecución inexistente produce una página de error HTTP 404
en español. Parámetros de filtro inválidos, incluido un inicio posterior al
fin, producen una respuesta de validación visible; no se convierten
silenciosamente en filtros vacíos.

## Semántica de carga

- La raíz del archivo debe ser una lista JSON. Se procesa cada elemento de esa
  lista, incluyendo elementos que sean inválidos como registros.
- Se admiten hasta 1.000 elementos. Si hay más, la carga falla completa y no
  persiste una ejecución parcial.
- Un rechazo individual se conserva y no impide procesar los elementos
  restantes.
- Los duplicados se conservan como ocurrencias distintas, identificadas por
  posición.
- El éxito de la carga no implica que todos los registros sean aceptados; la
  vista de resumen informa ambos conteos.

## Requisitos de aceptación web

1. Cargar el archivo de muestra produce una ejecución consultable, con métricas
   coherentes con las transacciones válidas y rechazadas.
2. Los filtros se pueden combinar; cada fila mostrada satisface todos los
   filtros activos.
3. La vista de rechazos conserva el contenido y muestra motivos comprensibles.
4. Después de reiniciar la aplicación, la ruta de una ejecución guardada sigue
   presentando los mismos registros y métricas.
5. El HTML se sirve con recursos estáticos locales, sin llamadas a CDN.
