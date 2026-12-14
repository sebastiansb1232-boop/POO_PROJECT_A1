# 7. Exposición: pitch, presentación y demo

El sílabo evalúa la exposición con **presentación de 15 minutos (2 pts)**, **demostración de 15 minutos (4 pts)** y **publicación en GitHub (2 pts)**. La demo vale el doble que la presentación, así que la preparamos con más cuidado.

## 7.1 Pitch elevator (≈ 45 segundos)

Un *elevator pitch* es el resumen que darías si solo tuvieras el tiempo de un viaje en ascensor. Sirve para abrir la exposición:

> ¿Se dieron cuenta de cómo camina su abuelo hoy comparado con hace seis meses? Probablemente no, porque los cambios en la marcha son lentos y nadie los ve venir. Y caminar peor suele aparecer antes que una caída o que el diagnóstico de una enfermedad.
>
> **GaitGuard** usa solo el acelerómetro del celular para aprender cómo camina cada persona y avisar cuando esa forma de caminar se va alejando poco a poco. Las apps que existen comparan contra el día anterior y terminan acostumbrándose al deterioro. Nosotros guardamos además una referencia que **no se olvida**, y por eso vemos el cambio lento.
>
> Funciona desde el navegador del celular, sin instalar nada, explica qué cambió en cada alerta y está construido con más de 80 clases en Python orientado a objetos. Les vamos a mostrar cómo detecta un deterioro que un sistema adaptativo nunca ve.

Versión de 10 segundos: *"GaitGuard detecta con el celular cuando tu forma de caminar empeora poco a poco, justo el cambio que los sistemas que se adaptan terminan ignorando."*

## 7.2 Presentación (15 minutos)

| Min | Diapositiva | Qué decir | Quién |
|---|---|---|---|
| 0–1 | Portada + pitch | El pitch de arriba | Integrante 1 |
| 1–3 | El problema | Cambios lentos, nadie los ve; el ejemplo del abuelo | Integrante 1 |
| 3–4 | Proyectos similares | Apple, EncephaLog, GAD: qué hacen y qué no | Integrante 2 |
| 4–6 | La idea: doble línea base | Ancla vs. rápida; gráfico de la simulación | Integrante 2 |
| 6–7 | Contexto | Bolsillo, mano, bolso; plano, escaleras | Integrante 2 |
| 7–10 | Arquitectura POO | Diagrama de clases, `AnomalyModel` y sus 4 hijos, `Registry`, `Repository`, patrones | Integrante 3 |
| 10–11 | Concurrencia | Cola acotada + procesos; ×1.75 con resultados idénticos | Integrante 3 |
| 11–12 | IA | PCA, Isolation Forest, autoencoder, ensamble; explicación | Integrante 1 |
| 12–13 | Pruebas y resultados | 79 pruebas, 97 % cobertura, tabla de evaluación | Integrante 2 |
| 13–14 | Cronograma (WBS) | 8 entregables cumplidos | Integrante 3 |
| 14–15 | Limitaciones y siguiente paso | Datos simulados; validar con datos reales; app nativa | Integrante 1 |

## 7.3 Demostración (15 minutos)

Antes de empezar: servidor corriendo, túnel HTTPS abierto, URL en el celular, pestaña **Simulación** ya cargada en el proyector y celular cargado.

| Min | Qué mostrar | Qué decir |
|---|---|---|
| 0–3 | **Celular en vivo.** Un integrante calibra caminando por el aula (80 s) | "Está aprendiendo cómo camina él" |
| 3–5 | Camina normal y luego cojeando o con una mochila cargada | "Mira cómo sube z y cuáles medidas cambian" |
| 5–6 | **Detener y guardar** → pestaña **Historial** | "Queda guardado con un `Repository` sobre SQLite" |
| 6–9 | **Simulación** con valores por defecto | "La ancla alerta el día 31; el detector que se adapta nunca" |
| 9–10 | Cambiar a **autoencoder** y volver a simular | "Mismo contrato, otro modelo: polimorfismo" |
| 10–13 | **Arquitectura POO**: árbol de `AnomalyModel`, buscar "Polimorfismo", plugins | "Esto lo genera el programa leyendo su propio código" |
| 13–14 | Terminal: `py -m pytest` | "79 pruebas en verde" |
| 14–15 | GitHub: README, `docs/`, Actions en verde | "Todo está publicado" |

**Plan B** si falla el celular o la red: **Modo simulado** a 8× con "Simular marcha deteriorada". Muestra lo mismo en un minuto.

## 7.4 Preguntas que probablemente hará el jurado

| Pregunta | Respuesta corta |
|---|---|
| ¿Funciona con personas reales? | El método está probado con datos simulados y la página con el celular. Validarlo con pacientes es el siguiente paso (datasets públicos como SisFall o MobiAct). No es un diagnóstico médico. |
| ¿Por qué no una app? | El navegador ya da el acelerómetro, no hay que compilar nada y Python se queda en el servidor. El límite: con la pantalla apagada no hay datos. |
| ¿Dónde está la POO? | 85+ clases, 7 abstractas. `AnomalyModel` (plantilla) con 4 modelos que se usan igual; `Repository` con memoria y SQLite; Observer, Decorator, Adapter, Composite, Facade. La pestaña Arquitectura lo muestra. |
| ¿Por qué dos líneas base? | Una que se adapta absorbe el deterioro lento. La ancla no se mueve, así que el deterioro queda visible. En la simulación por defecto, la adaptativa nunca alerta. |
| ¿Qué es el índice de deriva? | La mediana de 7 días del puntaje contra la ancla, en unidades z robustas (mediana y MAD). ≥ 1 es vigilancia, ≥ 2 alerta. |
| ¿Por qué el autoencoder no es el modelo por defecto? | Lo medimos: detecta igual de rápido que PCA y da la mitad de vigilancias falsas, pero tarda unas 5 veces más porque se reentrena cada día. Para la página en vivo preferimos PCA; para análisis por lotes conviene el autoencoder. |
| ¿Cómo evitan carreras con multiprocesamiento? | Solo lo que no tiene estado (filtrar, extraer características) va a otros procesos. Lo que tiene estado (las líneas base) se procesa en orden. Una prueba compara el resultado paralelo con el serial. |
| ¿Qué pasa si alguien manda datos basura al servidor? | Cada lote se valida (tipos, tamaño, valores finitos, máximo 2000 muestras); la cola es acotada; la página no usa `innerHTML`. |
| ¿Por qué varias alertas el día 12? | Es un día anómalo aislado que pusimos a propósito: queda marcado como agudo, pero el índice de deriva lo filtra con la mediana. |

## 7.5 Checklist del día

- [ ] Laptop cargada, cargador y adaptador HDMI
- [ ] `py -m pip install -e .[dev]` hecho antes y `py -m pytest` en verde
- [ ] `cloudflared` instalado y probado con datos móviles (la red de la universidad puede bloquear el túnel)
- [ ] Celular con batería, brillo alto y bloqueo de pantalla desactivado
- [ ] Pestañas abiertas: página, GitHub del repositorio, Actions
- [ ] Plan B (modo simulado) ensayado
- [ ] Diapositivas exportadas en PDF por si falla la del proyector
