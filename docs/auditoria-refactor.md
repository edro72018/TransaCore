# Auditoría previa a la refactorización

## Objetivo

Separar en TransaCore tres cosas que hoy viven mezcladas: **lógica de negocio**,
**configuración** y **comportamiento del agente**. Sobre esa base se añadirán
skills propias y agentes personalizados que asistan en la revisión de
transacciones y rechazos.

Restricción de partida: TransaCore no usa LLM en ejecución. La capa de agente se
incorporará en esta refactorización con un `LLMClient` intercambiable
(`MockLLM` determinista por defecto, sin servicios externos obligatorios).

## Mapa actual

| Módulo | Responsabilidad actual | Líneas |
|---|---|---|
| `src/transacore/config.py` | Leer JSON + validar estructura + validar semántica de fuentes/monedas | 194 |
| `src/transacore/models.py` | DTOs del dominio (bien delimitado) | 91 |
| `src/transacore/normalization.py` | Parseo de monto, moneda, estado y fecha | 112 |
| `src/transacore/validation.py` | Detectar fuente, orquestar 4 normalizadores y construir aceptado/rechazo | 146 |
| `src/transacore/processing.py` | Parsear archivo, aplicar límites, normalizar lote, calcular métricas y persistir | 76 |
| `src/transacore/metrics.py` | Agregados (ya es una responsabilidad única) | 13 |
| `src/transacore/storage.py` | Esquema SQLite, escritura atómica y consultas | 306 |
| `src/transacore/web/app.py` | Crear app + cargar config + iniciar storage + 5 rutas + manejo de errores | 168 |

## Acoplamientos detectados

1. **`processing.py:18-73` — caso de uso y persistencia en la misma función.**
   `process_json` decide política de tamaño, normaliza el lote, arma metadatos,
   calcula el digest de configuración, calcula métricas y guarda. No se puede
   reutilizar la normalización de un lote sin escribir en SQLite.

2. **`validation.py:55-146` — reglas, extracción y construcción del rechazo.**
   Una sola función conoce los nombres de los campos, el orden de validación,
   el formato de los códigos (`amount_missing`, `currency_invalid`…) y el texto
   en español de cada motivo. Añadir un campo obligatorio obliga a tocar varias
   zonas de la misma función.

3. **`web/app.py:19-168` — composición y controladores juntos.**
   `create_app` carga configuración, inicializa la base, monta estáticos y
   define las rutas. Los handlers repiten la carga de `run`, el armado de
   contexto de plantilla y la traducción de errores a HTTP.

4. **`config.py` — un único módulo para tres niveles.**
   Lectura de archivo, validación estructural y validación semántica (alias,
   zonas horarias, formatos de fecha) están en el mismo flujo. Es difícil
   reutilizar la validación desde una skill o desde tests aislados.

5. **Conocimiento implícito del dominio disperso.**
   Los códigos de rechazo viven en `validation.py`, su renderizado en las
   plantillas y su significado solo en la cabeza de quien escribió el código. No
   hay un catálogo único que una skill pueda consultar.

## Capacidades candidatas a skill

| Skill | Entrada | Salida | Por qué es una skill |
|---|---|---|---|
| `explicar_rechazo` | `RejectedRecord` | Explicación breve + acción sugerida | Convierte códigos técnicos en lenguaje útil; hoy no existe |
| `resumir_corrida` | `ProcessingRun` + `Metrics` | Resumen narrativo del lote | Reutilizable desde web, CLI y agente |
| `detectar_patrones` | Lista de rechazos | Conteo por código/campo y causa dominante | Analítica agregada independiente del almacenamiento |
| `sugerir_configuracion` | Patrones + `NormalizationConfig` | Cambios concretos en `normalization.json` | Cierra el ciclo diagnóstico → corrección |

Cada skill se distribuirá como carpeta con `SKILL.md` (contrato legible por el
agente) y `handler.py` (implementación Python). El registro las descubre por
metadatos, sin imports manuales.

## Agentes propuestos

- **`analista`**: skills `explicar_rechazo`, `resumir_corrida`. Tono cercano;
  responde “qué pasó y qué revisar”.
- **`auditor`**: skills `detectar_patrones`, `sugerir_configuracion`. Tono
  estricto; responde “qué patrón se repite y qué regla cambiar”.

Ambos se declaran en `config/agents.json` (skills habilitadas, prompt de
sistema y tono). El flujo ejecuta cada skill una vez, sin bucle de pasos.
Añadir un agente no requiere código.

## Arquitectura objetivo

Se mantiene el *layout* `src/` existente para no romper el empaquetado:

```
config/
  normalization.json          # reglas del dominio (existente)
  agents.json                 # comportamiento de agentes (nuevo)
src/agent/
  skill.py                    # protocolo + metadatos
  registry.py                 # registro en memoria
  loader.py                   # agents.json -> AgentCatalog
  llm.py                      # LLMClient + MockLLM + API compatible
  orchestrator.py             # agente + skills + LLM
  cli.py                      # python -m agent
src/skills/
  discovery.py                # descubre carpetas con SKILL.md
  _common.py                  # utilidades compartidas
  explicar_rechazo/{SKILL.md,handler.py}
  resumir_corrida/{SKILL.md,handler.py}
  detectar_patrones/{SKILL.md,handler.py}
  sugerir_configuracion/{SKILL.md,handler.py}
src/transacore/
  application/process_batch.py  # caso de uso sin SQLite
  processing.py                 # fachada compatible
  web/app.py                    # solo interfaz HTTP
docs/
  auditoria-refactor.md         # este documento
  arquitectura.md
```

## Criterios de aceptación

1. `pytest` sigue verde después de cada extracción.
2. `process_json` conserva su firma pública (compatibilidad con la web).
3. Una skill nueva se añade creando su carpeta y una línea en `agents.json`.
4. El `MockLLM` permite probar el orquestador sin red ni claves.
5. La web no importa nada de `skills/` directamente: solo el orquestador.
