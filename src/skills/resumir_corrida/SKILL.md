---
name: resumir_corrida
description: Resume una corrida de normalización con conteos, tasa de rechazo y totales por moneda.
requires: run
---

# Skill: resumir_corrida

## Cuándo usarla

Para responder “¿cómo salió la última carga?” o “¿cuántos registros se
rechazaron?”.

## Entradas

- `run` (obligatoria): diccionario con `id`, `file_name`, `created_at`,
  `total_count`, `valid_count` y `rejected_count`.
- `metrics` (opcional): `status_counts` y `currency_totals`.

## Salida

Resumen en español y `data` con `run_id`, `total`, `valid`, `rejected` y
`rejection_rate`.
