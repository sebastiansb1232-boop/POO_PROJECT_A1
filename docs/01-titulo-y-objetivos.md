# 1. Título y objetivos

## Título

**GaitGuard: detección temprana del deterioro lento de la marcha con el acelerómetro del celular, usando una doble línea base por contexto**

Nombre corto: **GaitGuard**.

## El problema, contado simple

Caminamos todos los días y casi nunca pensamos en *cómo* caminamos. Sin embargo, la forma de caminar cambia antes que muchas otras cosas: cuando una persona mayor empieza a perder fuerza o equilibrio, cuando alguien se recupera mal de una lesión o cuando aparece una enfermedad neurológica, los pasos se vuelven más cortos, más lentos y menos regulares.

El problema es que ese cambio es **lento**. Un día no se nota nada y tres semanas después la persona camina distinto. Nadie lo ve venir: ni la familia, que convive con el cambio, ni el médico, que la ve una vez al año.

Hoy existen apps que miden la marcha, pero casi todas comparan contra "lo normal de ayer" o contra un promedio de la población. Las primeras se acostumbran al deterioro poco a poco y terminan considerándolo normal; las segundas no saben cómo camina *esa* persona en particular.

## Objetivo general

Construir, con programación orientada a objetos en Python, un sistema que detecte cambios **graduales** en la forma de caminar de una persona usando solo el acelerómetro de su celular, que explique qué cambió y que se pueda probar en vivo desde el navegador del teléfono.

## Objetivos específicos

1. **Extraer la marcha de la señal.** Convertir la aceleración cruda del celular (x, y, z a 50 Hz) en 10 medidas con sentido físico: cadencia, impacto vertical, regularidad del paso y de la zancada, asimetría, variabilidad, entre otras.
2. **Comparar contra la propia persona, no contra un promedio.** Mantener dos líneas base: una *ancla* que se congela al terminar la calibración y una *rápida* que se reentrena cada día. La distancia entre ambas es el índice de deriva.
3. **Separar por contexto.** Detectar automáticamente si el celular va en el bolsillo, en la mano o en el bolso, y si la persona camina en plano o en escaleras, para no confundir "cambié de bolsillo" con "camino peor".
4. **Explicar cada alerta.** Indicar qué medidas se movieron y cuánto (en desviaciones estándar), en lugar de mostrar solo un número.
5. **Comparar varios modelos de inteligencia artificial** bajo la misma interfaz: PCA (T² + SPE), Isolation Forest, un autoencoder (red neuronal) y un ensamble.
6. **Procesar en paralelo.** Usar colas y multiprocesamiento para analizar a muchas personas sin que los resultados cambien respecto al modo secuencial.
7. **Probarlo en un celular real** mediante una página web (sin instalar ninguna app) que recibe el sensor por WebSocket.
8. **Que la POO sea el eje del diseño y no un adorno:** clases abstractas, herencia, polimorfismo, composición, patrones de diseño y una pestaña donde el propio programa muestra su arquitectura.

## Alcance

| Incluye | No incluye |
|---|---|
| Simulador de marcha con deterioro configurable | Diagnóstico médico de ninguna enfermedad |
| Análisis por lotes de varios días y varias personas | App nativa para Android o iOS |
| Página web en vivo con el sensor del celular | Monitoreo con la pantalla apagada |
| Historial de sesiones (SQLite) | Validación clínica con pacientes |
| Evaluación con métricas de detección y falsas alarmas | Datos personales de terceros |

> GaitGuard es una herramienta de apoyo y de investigación. No reemplaza una evaluación profesional.

## A quién le sirve

- **Familias con adultos mayores** que quieren saber a tiempo si algo está cambiando.
- **Fisioterapeutas** que necesitan seguir la evolución de un paciente entre sesiones.
- **Investigadores** que quieren probar detectores de deriva sobre un simulador controlado antes de usar datos reales.
