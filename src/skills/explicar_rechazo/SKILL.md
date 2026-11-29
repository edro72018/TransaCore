---
name: explicar_rechazo
description: Traduce los códigos de rechazo de una corrida a explicaciones y acciones concretas.
---

# Skill: explicar_rechazo

## Cuándo usarla

Cuando el usuario pregunta por qué se rechazaron registros o qué significa un
código como `currency_invalid`.

## Entradas

- `rejections` (opcional): lista de rechazos con `reasons[].code`.
- `code` (opcional): un código suelto.

Si no recibe ninguno de los dos, responde que no hay rechazos.

## Salida

Texto con el conteo por código, su explicación y la acción sugerida. Además
devuelve `data.codes` con `{count, explanation, action}` por código.

## Ejemplo

```python
from skills.explicar_rechazo.handler import handle

handle({"code": "currency_invalid"})
```
