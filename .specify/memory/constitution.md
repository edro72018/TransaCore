<!--
Informe de impacto del cambio
Cambio de versión: andamiaje sin versión → 1.0.0
Principios modificados:
- Espacio vacío 1 → I. Responsabilidades modulares
- Espacio vacío 2 → II. Normalización basada en configuración
- Espacio vacío 3 → III. Validación sin pérdida y métricas
- Espacio vacío 4 → IV. Entregables interactivos y verificables
- Espacio vacío 5 → V. Cambios guiados por especificaciones y explicables
Secciones añadidas: Restricciones técnicas y de dominio; Flujo SDD y controles de calidad
Secciones eliminadas: Ninguna
Pendiente: Confirmar la fecha original de ratificación.
-->

# Constitución de Software: TransaCore

## Principios fundamentales

### I. Responsabilidades modulares
La solución DEBE separar normalización, validación, métricas e interfaz en
módulos con responsabilidades claras. La interfaz DEBE presentar los datos, pero
no implementar ni duplicar reglas de negocio. Esta separación permite probar y
mantener cada responsabilidad independientemente.

### II. Normalización basada en configuración
Los mapeos de estados, las monedas permitidas y los formatos de fecha DEBEN
residir en configuración JSON o YAML y no repetirse como reglas de negocio
codificadas directamente en el programa. Las reglas de transformación DEBEN ser
explícitas y reproducibles
para todas las fuentes admitidas.

### III. Validación sin pérdida y métricas
Cada registro inválido o incompleto DEBE conservarse, separado de los datos
válidos, junto con su contenido de origen y uno o más motivos de rechazo. Las
métricas DEBEN informar el total recibido, válidos e inválidos, conteos por estado
y totales por moneda; las sumas por moneda DEBEN usar solo registros válidos.

### IV. Entregables interactivos y verificables
El sistema DEBE ofrecer una interfaz web interactiva para explorar transacciones,
métricas y rechazos; imprimir resultados por consola no es suficiente. Las reglas
de normalización y validación DEBEN contar con pruebas automatizadas, incluyendo
casos válidos y datos inconsistentes representativos.

### V. Cambios guiados por especificaciones y explicables
El trabajo DEBE seguir el Desarrollo Dirigido por Especificaciones (SDD) y mantener alineados los
artefactos de especificación, plan y tareas. Las decisiones de dominio y las
sugerencias de IA aceptadas, ajustadas o descartadas DEBEN documentarse con sus
motivos en la documentación técnica correspondiente.

## Restricciones técnicas y de dominio

- El procesamiento y la lógica de negocio DEBEN implementarse en Python. La
  interfaz DEBE usar FastAPI, HTML y Bootstrap, con un punto de entrada
  ejecutable e instrucciones de instalación y ejecución.
- Cada transacción DEBE identificar su fuente y convertirse a un esquema
  normalizado común, explícito y documentado.
- Los montos DEBEN aceptar números y cadenas con signos y separadores decimales
  o de miles según reglas explícitas. Montos ambiguos o no interpretables DEBEN
  rechazarse, nunca corregirse mediante supuestos silenciosos.
- Las monedas DEBEN normalizarse a códigos ISO 4217 y validarse contra la lista
  configurada. Los estados DEBEN mapearse a un vocabulario cerrado configurado;
  los estados desconocidos DEBEN rechazarse.
- Las fechas DEBEN ajustarse a los formatos configurados y producir un formato
  canónico con zona horaria explícita o una convención de zona horaria
  documentada.
- La interfaz DEBE permitir filtrar los registros válidos por estado, moneda,
  fuente y rango de fechas, y consultar los registros inválidos y sus motivos.
- Los nombres y módulos DEBEN reflejar responsabilidades claras. Las pruebas
  DEBEN cubrir montos, monedas, estados, fechas y la conservación y explicación
  de registros rechazados.

## Flujo SDD y controles de calidad

La especificación DEBE preceder a la planificación y a la implementación. Ante
requisitos ambiguos que cambien el comportamiento, el agente DEBE solicitar
aclaración o documentar una decisión justificada antes de codificar. La
implementación DEBE limitarse al alcance aprobado y DEBE verificar sus criterios
de aceptación con pruebas pertinentes.

Los errores de lectura de configuración o de entrada DEBEN comunicarse con
contexto suficiente para corregirlos; no se permiten valores por defecto
silenciosos ni excepciones generales que oculten la causa. Un registro inválido
DEBE rechazarse sin detener el procesamiento de los demás registros. Una
configuración inválida u otro fallo que impida continuar DEBE notificarse como
error de ejecución.

## Gobernanza

Esta constitución define las reglas de trabajo del proyecto y DEBE prevalecer
cuando otras prácticas entren en conflicto con ella. Toda modificación a la
constitución DEBE documentar su impacto y ser revisada antes de integrarse.
Las versiones DEBEN seguir SemVer: una versión mayor indica cambios incompatibles
en las reglas; una versión menor, principios o requisitos nuevos o ampliados; y
una versión de corrección, aclaraciones sin cambio de significado. Las
especificaciones, planes, tareas y revisiones
DEBEN comprobar el cumplimiento de estos principios.

**Versión**: 1.0.0 | **Ratificación**: TODO(FECHA_RATIFICACION): fecha original desconocida | **Última modificación**: 2026-11-15
