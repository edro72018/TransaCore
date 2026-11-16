# Guía de inicio y validación

Esta guía define cómo ejecutar y comprobar TransaCore una vez implementado.
Las rutas de comandos son relativas a la raíz del proyecto.

## Requisitos previos

- Python 3.11 o posterior.
- Navegador web moderno.

## Instalación y ejecución

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m transacore.main
```

La aplicación debe indicar en español que está disponible en
`http://127.0.0.1:8000`. Los comandos para activar el entorno virtual en otros
sistemas se documentarán en el README.

## Validación automatizada

```bash
pytest
```

Resultado esperado: las pruebas unitarias e integración terminan sin fallos.
Las pruebas de persistencia usan una base temporal, no el historial real de
`instance/transacore.sqlite3`.

## Escenarios manuales de aceptación

1. Abrir `http://127.0.0.1:8000`, cargar
   `data/samples/transacciones_ejemplo.json` y comprobar que la aplicación
   presenta una ejecución.
2. Comparar el total recibido con la suma de aceptadas y rechazadas; revisar
   conteos por estado y totales separados por código de moneda.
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
