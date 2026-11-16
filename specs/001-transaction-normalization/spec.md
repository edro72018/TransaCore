# Especificación de TransaCore: Normalización y métricas de transacciones

**Rama de funcionalidad**: `001-transaction-normalization`

**Fecha de creación**: 2026-11-15

**Estado**: Borrador

**Entrada**: Descripción de la persona usuaria: "Leer transacciones desde un archivo JSON, detectar su fuente, normalizar montos, monedas, estados y fechas; identificar transacciones inválidas o incompletas y generar métricas de procesamiento."

## Aclaraciones

### Sesión 2026-11-15

- Q: ¿Qué vocabulario cerrado de estados debería usar TransaCore para representar las transacciones normalizadas? → A: pendiente, exitosa, fallida, cancelada
- Q: ¿Durante cuánto tiempo deben seguir disponibles los datos de un procesamiento para consultarlos en la interfaz? → A: conservar los resultados localmente entre reinicios
- Q: ¿Los archivos de entrada de la primera versión contendrán solo datos de prueba o también transacciones reales con información sensible? → A: datos reales, sin identificadores personales ni datos de cuenta
- Q: ¿Cuántas transacciones debe poder procesar un archivo JSON en la primera versión de TransaCore? → A: hasta 1.000 transacciones por archivo
- Q: ¿Cómo debe poder eliminarse manualmente el historial de procesamientos guardado? → A: solo eliminando manualmente los datos locales de TransaCore; la interfaz no ofrecerá borrado selectivo ni una acción para borrar el historial

## Escenarios de usuario y pruebas *(obligatorio)*

### Historia de usuario 1 - Normalizar y validar transacciones (Prioridad: P1)

Como persona operadora, quiero procesar un archivo de transacciones de distintas
fuentes para trabajar con datos consistentes y saber qué registros no son
confiables.

**Motivo de esta prioridad**: Los registros normalizados y validados de forma
explícita son la base de las métricas y de la exploración de los datos.

**Prueba independiente**: Procesar un archivo de muestra con varios formatos
de origen y registros inválidos, y comparar los resultados aceptados y
rechazados con los resultados esperados.

**Escenarios de aceptación**:

1. **Dado** un archivo con registros de fuentes reconocidas, **cuando** lo
   proceso, **entonces** cada registro aceptado tiene los mismos campos
   documentados y su fuente identificada.
2. **Dado** montos con signos y separadores admitidos, monedas con alias
   configurados, estados mapeados y formatos de fecha admitidos, **cuando**
   proceso el archivo, **entonces** esos valores se convierten a la
   representación canónica configurada.
3. **Dado** un registro con fuente no reconocida, un valor obligatorio ausente,
   monto no interpretable, moneda no admitida, estado desconocido o fecha
   inválida, **cuando** proceso el archivo, **entonces** el registro aparece
   por separado con sus datos originales y un motivo por cada rechazo.
4. **Dado** un archivo con registros válidos e inválidos, **cuando** lo
   proceso, **entonces** los registros válidos siguen disponibles y un rechazo
   individual no impide procesar los demás.
5. **Dado** un archivo ilegible o una configuración de reglas inutilizable,
   **cuando** inicio el procesamiento, **entonces** recibo un error claro de
   ejecución y no se presenta como exitoso un resultado incompleto.
6. **Dado** un archivo con hasta 1.000 transacciones, **cuando** lo proceso,
   **entonces** todos sus registros quedan contabilizados. Si supera ese límite,
   **entonces** recibo un error claro antes de que se presente un resultado
   parcial como exitoso.
7. **Dado** un archivo que contiene registros duplicados, **cuando** lo
   proceso, **entonces** cada aparición se contabiliza de forma independiente y
   ninguna se elimina automáticamente.

---

### Historia de usuario 2 - Revisar las métricas del procesamiento (Prioridad: P2)

Como persona operadora, quiero consultar un resumen del procesamiento para
evaluar la calidad de los datos y entender las transacciones aceptadas por
estado y moneda.

**Motivo de esta prioridad**: Las métricas permiten entender la integridad y
los totales monetarios sin volver a contar los registros manualmente.

**Prueba independiente**: Procesar un archivo pequeño con cantidades conocidas
de registros aceptados y rechazados, y comparar cada conteo y total por moneda
con valores calculados de forma independiente.

**Escenarios de aceptación**:

1. **Dado** un procesamiento terminado, **cuando** consulto sus métricas,
   **entonces** el total procesado equivale a la suma de registros válidos e
   inválidos.
2. **Dado** registros válidos con distintos estados y monedas, **cuando**
   reviso las métricas, **entonces** veo el conteo por estado normalizado y los
   totales agrupados por moneda.
3. **Dado** registros inválidos o transacciones válidas en distintas monedas,
   **cuando** se calculan los totales, **entonces** se excluyen los montos
   rechazados y nunca se suman montos de monedas diferentes.
4. **Dado** un procesamiento terminado antes de reiniciar la aplicación,
   **cuando** consulto el historial después del reinicio, **entonces** sus
   registros, métricas y rechazos siguen disponibles.

---

### Historia de usuario 3 - Explorar registros aceptados y rechazados (Prioridad: P3)

Como persona operadora, quiero inspeccionar y filtrar los datos procesados para
encontrar transacciones de interés y entender por qué se rechazaron ciertos
registros.

**Motivo de esta prioridad**: La exploración directa ayuda a verificar los
resultados e investigar problemas de calidad de los datos.

**Prueba independiente**: Abrir un procesamiento terminado, filtrar las
transacciones aceptadas por estado, moneda, fuente y rango de fechas, e
inspeccionar un registro rechazado y su motivo.

**Escenarios de aceptación**:

1. **Dado** registros aceptados con distintos estados, monedas, fuentes y
   fechas, **cuando** aplico uno o más filtros, **entonces** solo aparecen los
   registros coincidentes.
2. **Dado** un procesamiento terminado con registros rechazados, **cuando**
   abro la vista de rechazos, **entonces** puedo consultar los datos originales
   y el motivo de cada registro.
3. **Dado** un procesamiento sin registros que coincidan con los filtros
   seleccionados, **cuando** consulto los resultados, **entonces** se indica
   claramente que no hay coincidencias y no se presenta como un error de
   procesamiento.
4. **Dado** un rango de fechas cuyo inicio es posterior a su fin, **cuando**
   aplico el filtro, **entonces** recibo un mensaje claro de validación en vez
   de resultados engañosos.
5. **Dado** que consulto la interfaz, **cuando** reviso los filtros, métricas o
   mensajes, **entonces** todo el contenido dirigido a personas usuarias está
   en español.

### Casos límite

- El archivo está vacío, mal formado o no contiene una lista de registros de
  transacciones.
- El archivo contiene más de 1.000 transacciones y excede el límite inicial.
- No se puede identificar la fuente de un registro o su estructura no coincide
  con la definición configurada para esa fuente.
- Los separadores de una cadena numérica son ambiguos para su fuente.
- No está configurado un alias de moneda, un estado o un formato de fecha.
- Una fecha no incluye zona horaria y la fuente no tiene una convención de zona
  horaria configurada.
- Un registro presenta varios errores de validación; se conservan todos los
  motivos de rechazo aplicables.
- Todos los registros de un procesamiento son inválidos o no hay registros.
- El inicio del rango de filtro es posterior a su fin.
- El archivo contiene varias apariciones del mismo registro; cada aparición se
  conserva y contabiliza por separado.

## Requisitos *(obligatorio)*

### Requisitos funcionales

- **FR-001**: El sistema DEBE aceptar un archivo JSON con registros de
  transacciones de varias fuentes.
- **FR-002**: El sistema DEBE identificar la fuente de cada registro mediante
  definiciones de origen y mapeos de campos configurados. Si no puede
  identificarla, DEBE rechazar el registro e indicar el motivo.
- **FR-003**: El sistema DEBE convertir los registros aceptados a una
  representación común y documentada que incluya fuente, monto, moneda ISO
  4217, estado normalizado y fecha de transacción.
- **FR-004**: El sistema DEBE interpretar valores numéricos con signo y cadenas
  con separadores decimales o de miles según reglas explícitas para cada fuente.
  DEBE rechazar los montos ambiguos o no interpretables, sin adivinarlos.
- **FR-005**: El sistema DEBE normalizar los alias de moneda configurados a
  códigos ISO 4217 y rechazar las monedas no admitidas.
- **FR-006**: El sistema DEBE mapear los estados de origen al vocabulario
  cerrado `pendiente`, `exitosa`, `fallida` o `cancelada`, y rechazar los
  estados sin correspondencia.
- **FR-007**: El sistema DEBE interpretar los formatos de fecha configurados y
  producir una representación canónica con zona horaria explícita. Si una fecha
  de origen no incluye zona horaria, DEBE aplicar la zona configurada para esa
  fuente; si no existe, DEBE rechazar el registro.
- **FR-008**: El sistema DEBE identificar los registros a los que les falten
  valores obligatorios y rechazarlos con motivos específicos.
- **FR-009**: El sistema DEBE separar los registros rechazados de los aceptados
  y conservar cada registro original junto con todos los motivos de rechazo
  detectados. NO DEBE descartar registros silenciosamente.
- **FR-010**: El sistema DEBE continuar procesando los demás registros cuando
  rechace uno individual. Si el archivo es ilegible o la configuración de reglas
  no se puede usar, DEBE informar un error de ejecución.
- **FR-011**: El sistema DEBE informar los conteos de registros procesados,
  aceptados y rechazados; el total procesado DEBE ser igual a la suma de los
  aceptados y rechazados.
- **FR-012**: El sistema DEBE informar los conteos por estado normalizado y los
  totales monetarios por moneda, calculados solo con registros aceptados. NO
  DEBE combinar montos de monedas diferentes.
- **FR-013**: El sistema DEBE ofrecer una vista interactiva de las transacciones
  aceptadas, filtrable por estado, moneda, fuente y rango de fechas.
- **FR-014**: El sistema DEBE ofrecer vistas de las métricas del procesamiento
  y de los registros rechazados, con acceso a los datos originales y los
  motivos de rechazo de cada registro.
- **FR-015**: El sistema DEBE conservar localmente los registros, métricas y
  rechazos de los procesamientos terminados y permitir consultarlos después de
  cerrar o reiniciar la aplicación.
- **FR-016**: El sistema DEBE procesar los datos localmente y NO DEBE transmitir
  registros de transacciones a servicios externos.
- **FR-017**: La interfaz y todos los mensajes dirigidos a las personas usuarias
  DEBEN estar en español.
- **FR-018**: La primera versión DEBE procesar archivos con hasta 1.000
  transacciones y DEBE informar un error claro, sin presentar un resultado
  parcial, cuando el archivo exceda ese límite.
- **FR-019**: El sistema DEBE procesar y contabilizar cada registro duplicado
  de forma independiente; NO DEBE eliminar duplicados automáticamente.

### Entidades principales *(incluir si la funcionalidad involucra datos)*

- **Definición de origen**: Fuente de transacciones reconocida, sus
  características de identificación, mapeos de campos y convenciones de valores
  y fechas aplicables.
- **Transacción de entrada**: Registro original del archivo JSON, conservado
  con su estructura de origen para permitir su seguimiento.
- **Transacción normalizada**: Transacción aceptada representada con una fuente,
  monto, moneda ISO, estado normalizado y fecha con zona horaria.
- **Transacción rechazada**: Registro de entrada separado de los aceptados, con
  uno o más motivos de rechazo.
- **Resumen del procesamiento**: Conteos de un procesamiento y totales
  monetarios de los registros aceptados, agrupados por moneda.

## Criterios de éxito *(obligatorio)*

### Resultados medibles

- **SC-001**: En cada procesamiento terminado, el 100 % de los registros de
  entrada se contabiliza como aceptado o rechazado, y el total procesado
  equivale a la suma de ambos grupos.
- **SC-002**: El 100 % de los registros aceptados del conjunto de verificación
  tiene la fuente, el monto, la moneda, el estado y la fecha normalizados
  esperados.
- **SC-003**: El 100 % de los registros rechazados del conjunto de verificación
  conserva sus datos originales y al menos un motivo de rechazo específico.
- **SC-004**: Todos los conteos por estado y los totales por moneda mostrados
  coinciden con cálculos independientes sobre los registros aceptados; ningún
  total combina monedas diferentes.
- **SC-005**: En una prueba de uso con cinco personas operadoras representativas,
  al menos cuatro pueden encontrar una transacción aceptada mediante los filtros
  e identificar, sin ayuda, por qué se rechazó un registro.
- **SC-006**: Después de cerrar y reiniciar la aplicación, los registros,
  métricas y rechazos de cada procesamiento guardado siguen disponibles y
  coinciden con los resultados previos al reinicio en el almacenamiento local.
- **SC-007**: Durante el procesamiento y la exploración, ningún registro de
  transacción se transmite fuera del entorno local.
- **SC-008**: Los archivos de hasta 1.000 transacciones se procesan con todos
  sus registros contabilizados; los archivos mayores se rechazan con un error
  explícito antes de mostrar resultados parciales.

## Supuestos

- Cada procesamiento lee un archivo JSON cuyo valor raíz es una lista de
  registros de transacciones; se espera que cada elemento de la lista sea un
  objeto.
- La identificación de fuentes y los mapeos de campos específicos de cada
  fuente se definen antes del procesamiento. Los registros de fuentes
  desconocidas se conservan como rechazos.
- Los campos comunes obligatorios son fuente, monto, moneda, estado y fecha de
  transacción. Si está disponible, se conserva el identificador de origen; su
  ausencia no invalida por sí sola el registro.
- Se configuran alias de moneda, mapeos de origen al vocabulario canónico de
  estados, formatos de fecha y convenciones de zona horaria por fuente. Las
  fechas se convierten a UTC después de aplicar la zona configurada a las fechas
  sin zona horaria.
- Los conteos por estado y los totales por moneda incluyen solo registros
  aceptados. Los montos de registros rechazados se excluyen de los totales
  monetarios.
- La interfaz está destinada a una persona operadora local; esta funcionalidad
  no requiere cuentas de usuario ni control de acceso multiusuario.
- Los resultados guardados se conservan localmente sin vencimiento automático.
  Para eliminarlos, la persona operadora debe borrar manualmente los datos
  locales de TransaCore; la interfaz no ofrece borrado selectivo ni una acción
  para borrar el historial.
- Los registros repetidos se procesan por separado y no se deduplican
  automáticamente.
- Los archivos de la primera versión pueden contener transacciones reales, pero
  no incluyen identificadores personales ni datos de cuenta. El procesamiento
  se realiza localmente, sin enviar registros a servicios externos.
