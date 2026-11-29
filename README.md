# TransaCore

TransaCore normaliza transacciones de varias fuentes, conserva por separado los
registros rechazados y permite revisar los resultados en una interfaz web local
en español.

## Requisitos

- Python 3.11 o posterior.
- Navegador web moderno.

## Instalación

Desde la raíz del proyecto:

```bash
python -m venv .venv
```

En Linux o macOS:

```bash
source .venv/bin/activate
```

En Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Instala TransaCore y las dependencias de desarrollo:

```bash
python -m pip install -e ".[dev]"
```

### Alternativa con uv

También puedes usar [uv](https://docs.astral.sh/uv/), el gestor de proyectos
Python de Astral. Instálalo siguiendo la
[guía oficial](https://docs.astral.sh/uv/getting-started/installation/) y
comprueba que está disponible con el comando `uv`, como explica la guía de
[primeros pasos](https://docs.astral.sh/uv/getting-started/first-steps/).
Desde la raíz del proyecto:

```bash
uv sync --extra dev
```

Este comando crea o actualiza el entorno `.venv` e instala TransaCore junto con
las dependencias de desarrollo. `uv` administra ese entorno; no hace falta
activarlo manualmente.

## Ejecución

Desde la raíz del proyecto, ejecuta:

```bash
python -m transacore.main
```

También está disponible el comando instalado:

```bash
transacore
```

Con `uv`, ejecuta el mismo punto de entrada así:

```bash
uv run --extra dev python -m transacore.main
```

O bien usa el comando instalado:

```bash
uv run --extra dev transacore
```

Abre <http://127.0.0.1:8000>. El servidor escucha solo en la interfaz local.
La aplicación sirve sus archivos Bootstrap desde el propio proyecto y no
requiere una conexión externa para la interfaz.

## Uso

1. En la página principal, carga un archivo JSON cuya raíz sea una lista de
   registros.
2. Cada archivo puede contener hasta 1.000 elementos. Si supera el límite o no
   es JSON válido, se informa el error y no se guarda una ejecución parcial.
3. La vista del procesamiento muestra conteos, métricas, transacciones válidas
   y registros rechazados con sus motivos.
4. El historial persiste localmente entre reinicios. No hay un botón de borrado:
   para eliminarlo, cierra la aplicación y borra `instance/transacore.sqlite3`
   (y los archivos SQLite auxiliares, si existen).

Para comprobar la muestra, carga
[data/samples/transacciones_ejemplo.json](data/samples/transacciones_ejemplo.json).
Debe mostrar 10 elementos: 3 aceptados y 7 rechazados, con conteo `exitosa: 3`
y totales separados `EUR: -1234.50` y `USD: 2501.50`. La
[guía de inicio y validación](specs/001-transaction-normalization/quickstart.md)
describe más escenarios de comprobación.

También puedes cargar `data/samples/transacciones_validas.json` (6 válidos,
sin rechazos) y `data/samples/transacciones_errores_repetidos.json` (2 válidos,
5 rechazados). Consulta los [resultados esperados de los archivos de entrada](data/samples/README.md).

La configuración de fuentes, campos, separadores monetarios, alias de moneda,
estados y fechas está en [config/normalization.json](config/normalization.json).
Con el proveedor `mock`, los datos se procesan localmente. Al configurar una API
LLM, se envían a ella la petición y la evidencia textual de las skills. No uses
esta instalación sin proteger el archivo local si el contenido requiere
confidencialidad adicional.

## Agentes personalizados

Después de cargar el archivo de ejemplo desde la web, ejecuta desde la raíz:

```bash
uv run python -m agent --agente analista
uv run python -m agent --agente auditor --texto "¿Qué debo corregir primero?"
uv run transacore-agent --run 1 --json
```

Sin `--run` se consulta la última corrida. `--db` permite seleccionar otra
base de datos. Consulta las opciones con `uv run python -m agent --help`.

En [config/agents.json](config/agents.json) puedes personalizar:

- `system_prompt`: instrucciones del agente.
- `tone`: estilo de respuesta solicitado al modelo.
- `skills`: capacidades habilitadas y orden de ejecución.
- `default_agent`: agente usado cuando se omite `--agente`.
- `llm`: proveedor y modelo.

El **analista** resume y explica rechazos; el **auditor** resume, detecta
patrones y sugiere ajustes. Las cuatro skills están en `src/skills/`, cada una
con `SKILL.md` y `handler.py`.

El proveedor predeterminado `mock` devuelve un informe determinista: no ejecuta
un modelo ni interpreta la petición libre o el tono. Para obtener respuestas
generadas por IA configura `openai-compatible` siguiendo la
[guía de arquitectura](docs/arquitectura.md#proveedores-llm).

### Añadir una skill en tres pasos

1. Crea `src/skills/mi_skill/` con `__init__.py` y `SKILL.md` que declare
   `name`, `description` y, opcionalmente, `requires`.
2. Implementa `handler.py` con `handle(context)` que devuelva `SkillResult`.
3. Añade `mi_skill` a la lista `skills` del agente en `config/agents.json`.

El descubrimiento es automático. Hay un ejemplo completo en la guía de arquitectura.

## Pruebas

```bash
pytest
```

Con `uv`:

```bash
uv run --extra dev pytest
```

Las pruebas usan bases temporales y no modifican el historial local.

## Documentación de diseño

- [Auditoría de refactorización](docs/auditoria-refactor.md)
- [Arquitectura de agentes y skills](docs/arquitectura.md)
- [Mi reflexión sobre el proyecto](docs/entrega-refactorizacion.md#mi-reflexión-sobre-el-proyecto): relato en primera persona de mi experiencia y comprobaciones, redactado con apoyo de IA.
- [Evidencia de refactorización](docs/entrega-refactorizacion.md)

- [Especificación](specs/001-transaction-normalization/spec.md)
- [Plan técnico](specs/001-transaction-normalization/plan.md)
- [Modelo de datos](specs/001-transaction-normalization/data-model.md)
- [Contrato web](specs/001-transaction-normalization/contracts/web-ui.md)
- [Guía de validación](specs/001-transaction-normalization/quickstart.md)
