---
name: detectar_patrones
description: Agrupa los rechazos por motivo y por fuente para encontrar la causa dominante.
requires: rejections
---

# Skill: detectar_patrones

## Cuándo usarla

Cuando hay muchos rechazos y se necesita saber qué corregir primero.

## Entradas

- `rejections` (obligatoria): lista de rechazos con `reasons[].code` y
  `source`.

## Salida

Texto con la causa dominante, el desglose por motivo y por fuente. En `data`
devuelve `codes`, `sources`, `top_code` y `total_rejections`.
