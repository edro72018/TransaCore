# Guía de inicio y validación

Esta guía define cómo ejecutar y comprobar TransaCore una vez implementado.
Las rutas de comandos son relativas a la raíz del proyecto.

## Requisitos previos

- Python 3.11 o posterior.
- Navegador web moderno.
- Para la alternativa con uv:
  [uv instalado](https://docs.astral.sh/uv/getting-started/installation/) y
  comprobado según la guía de
  [primeros pasos](https://docs.astral.sh/uv/getting-started/first-steps/).

## Instalación y ejecución con pip

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m transacore.main
```

El servidor inicia en la terminal. Abre
<http://127.0.0.1:8000> en el navegador. En Windows, consulta en el README el
comando correspondiente para activar el entorno virtual.

## Alternativa con uv

Desde la raíz del proyecto, sincroniza el entorno con las dependencias de
desarrollo:

```bash
uv sync --extra dev
```

Inicia la aplicación sin activar manualmente el entorno:

```bash
uv run --extra dev python -m transacore.main
```

Abre <http://127.0.0.1:8000>. `uv run` también sincroniza el entorno antes de
ejecutar el comando; por ello, puedes omitir `uv sync` y ejecutar directamente
el comando anterior después de instalar uv.

## Validación automatizada

```bash
pytest
```

Con uv:

```bash
uv run --extra dev pytest
```

Resultado esperado: las pruebas unitarias e integración terminan sin fallos.
Las pruebas de persistencia usan una base temporal, no el historial real de
`instance/transacore.sqlite3`.

## Escenarios manuales de aceptación

1. Abrir `http://127.0.0.1:8000`, cargar
   `data/samples/transacciones_ejemplo.json` y comprobar que la aplicación
   presenta una ejecución con 10 elementos: 3 aceptados y 7 rechazados.
2. Comprobar el conteo `exitosa: 3` y los totales `EUR: -1234.50` y
   `USD: 2501.50`, sin combinar monedas.
3. Abrir las transacciones aceptadas y combinar filtros de estado, moneda,
   fuente y fechas; comprobar que cada resultado satisface todos los filtros.
4. Abrir los rechazos; comprobar que cada registro conserva su contenido de
   origen y todos sus motivos.
5. Cargar un JSON mal formado y uno con 1.001 elementos; cada carga debe mostrar
   un error claro y no crear una ejecución parcial.
6. Detener y reiniciar la aplicación; comprobar que el historial y el detalle
   de la ejecución permanecen disponibles.
7. Solicitar un rango de fechas cuyo inicio sea posterior al fin; comprobar
   que se muestra un error de validación, no una lista vacía engañosa.

Los detalles de campos, reglas de validez y persistencia están en
[data-model.md](./data-model.md); las rutas y sus respuestas están en
[contracts/web-ui.md](./contracts/web-ui.md).
