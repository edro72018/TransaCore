---
name: sugerir_configuracion
description: Convierte los rechazos observados en cambios concretos sobre config/normalization.json.
requires: config, rejections
---

# Skill: sugerir_configuracion

## Cuándo usarla

Cuando ya se conocen los rechazos y se quiere saber qué regla cambiar para que
el próximo lote pase.

## Entradas

- `config` (obligatoria): contenido JSON de `config/normalization.json`.
- `rejections` (obligatoria): lista de rechazos de la corrida.

## Salida

Lista numerada de acciones con el código de rechazo, su frecuencia y las
fuentes afectadas. En `data.suggestions` devuelve la misma información
estructurada.
