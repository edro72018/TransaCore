# Constitución de Software TransaCore
## 1. Naturaleza del Proyecto

El proyecto construye un sistema Python para recibir transacciones JSON de
múltiples fuentes, transformarlas a un esquema común, validar y medir los
resultados, y ofrecer su exploración mediante una interfaz web interactiva.

La solución DEBE separar normalización, validación, métricas e interfaz en
módulos con responsabilidades claras. La interfaz DEBE permitir consultar
transacciones aceptadas, métricas y registros rechazados; una salida de
consola no satisface este requisito.

## 2. Tecnologías y Reglas de Implementación

- El procesamiento y la lógica de negocio DEBEN implementarse en Python.
- La interfaz DEBE usar FastAPI y HTML con Bootstrap, sin trasladar reglas de
  dominio a las rutas o plantillas.
- Los mapeos de estados, las monedas permitidas y los formatos de fecha DEBEN
  residir en un archivo de configuración JSON o YAML. No se duplicarán esos
  mapeos como constantes de negocio en el código.
- La entrada de prueba DEBE incluir tanto transacciones válidas como casos
  inconsistentes representativos.
- El proyecto DEBE proporcionar un punto de entrada ejecutable, instrucciones
  de instalación y ejecución, y pruebas automatizadas de las reglas principales.

## 3. Reglas de Dominio y Lógica de Negocio

- Cada registro DEBE identificar su fuente y normalizarse a un esquema común,
  explícito y documentado.
- La conversión de montos DEBE manejar números y cadenas con signos y
  separadores decimales o de miles según reglas definidas. Valores ambiguos o
  no interpretables DEBEN rechazarse, nunca corregirse silenciosamente.
- Las monedas DEBEN normalizarse a códigos ISO 4217 y validarse contra la lista
  configurada.
- Los estados DEBEN convertirse mediante el mapeo configurado a un vocabulario
  cerrado. Un estado sin correspondencia es inválido.
- Las fechas DEBEN admitir únicamente los formatos configurados y producir un
  formato canónico con zona horaria explícita o una convención documentada.
- Los registros incompletos o inválidos DEBEN conservarse en un conjunto separado
  con el motivo de rechazo. No se descartan ni se incorporan a los datos válidos.
- Las métricas DEBEN informar el total recibido, válidos e inválidos, conteos por
  estado y totales por moneda. Los agregados monetarios DEBEN calcularse solo con
  transacciones válidas para evitar mezclar datos no confiables.
- La interfaz DEBE permitir filtrar los registros válidos por estado, moneda,
  fuente y rango de fechas, y consultar los registros inválidos con su motivo.

## 4. Estructura y Estilo de Código

El código DEBE organizarse por responsabilidades, como mínimo en módulos de
normalización, validación, métricas e interfaz, además de un punto de entrada.
Los nombres DEBEN ser claros y consistentes; las funciones DEBEN ser acotadas y
fáciles de probar. La documentación y los comentarios DEBEN explicar las
decisiones de dominio y sus motivos cuando no sean evidentes, no limitarse a
repetir el código.

Las pruebas DEBEN cubrir reglas relevantes de conversión de montos, normalización
de monedas, estados y fechas, así como la separación y el motivo de rechazo de
registros inválidos.

## 5. Manejo de Errores y Validaciones

Los errores de lectura de configuración o entrada DEBEN comunicarse explícitamente
con contexto suficiente para corregirlos; no se permiten valores por defecto
silenciosos ni excepciones generales que oculten la causa.

La validación DEBE comprobar campos obligatorios, monto interpretable, moneda
soportada, fecha válida y estado reconocido. Cada registro rechazado DEBE
conservar su contenido de origen y uno o más motivos comprensibles. Un rechazo
de datos individuales DEBE permitir procesar los demás registros; un fallo que
impida continuar, como una configuración inválida, DEBE notificarse como error
de ejecución.

## 6. Comportamiento del Agente de IA (Reglas SDD)

- El trabajo DEBE seguir el Desarrollo Dirigido por Especificaciones (SDD):
  especificar el comportamiento
  antes de planificar e implementar, y mantener los artefactos de especificación,
  plan y tareas coherentes entre sí.
- Si un requisito admite interpretaciones que cambian el comportamiento, el
  agente DEBE solicitar aclaración o documentar explícitamente la decisión y su
  justificación antes de implementarla.
- El agente DEBE implementar únicamente el alcance aprobado, respetar la
  separación de responsabilidades y verificar los criterios de aceptación con
  pruebas pertinentes.
- La documentación técnica entregada DEBE declarar el uso de IA e indicar qué
  sugerencias se aceptaron, ajustaron o descartaron, junto con sus motivos. El
  agente DEBE evitar atribuir sugerencias no realizadas ni presentar supuestos
  como hechos.
- Las decisiones de normalización y rechazo DEBEN quedar explicadas en los
  artefactos de diseño y reflejadas en el comportamiento verificable del código.