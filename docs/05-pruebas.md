# 5. Pruebas

Probamos GaitGuard en tres niveles: **pruebas automáticas** (pytest), **evaluación del método** (muchos sujetos simulados con varias semillas) y **pruebas de la página** en un navegador real. Todo se puede repetir con los comandos de cada sección.

## 5.1 Resumen

| Qué | Resultado |
|---|---|
| Pruebas automáticas | **79 de 79 pasan** (`py -m pytest`) |
| Cobertura de código | **97 %** de las líneas del paquete (`py -m pytest --cov=gaitguard`) |
| Integración continua | GitHub Actions corre las pruebas en Linux y Windows con Python 3.11 y 3.12 en cada push |
| Paralelo vs. serial | Resultados idénticos (lo verifica `test_parallel_engine_matches_serial_engine`) |
| Página web | Las 4 pestañas probadas en Chromium de escritorio y de celular (390 px), sin errores de consola |
| Celular real | Pendiente de hacer el día de la demo (ver 5.6) |

## 5.2 Qué cubre cada archivo de pruebas

| Archivo | Pruebas | Qué asegura |
|---|---|---|
| `test_registry.py` | 3 | Registrar, crear por nombre, rechazar duplicados y nombres desconocidos |
| `test_pipeline.py` | 4 | Las 10 características salen finitas; el detector de contexto acierta bolsillo, mano y bolso; el pipeline se arma desde una especificación |
| `test_models.py` | 11 | PCA, Isolation Forest, **autoencoder** y ensamble puntúan más alto lo anómalo; los cuatro cumplen el mismo contrato (polimorfismo); no se puede puntuar sin entrenar |
| `test_analyzer.py` | 4 | Un pico aislado es "agudo", no deriva; una subida sostenida llega a alerta y se mantiene |
| `test_monitor.py` | 6 | La deriva se detecta dentro del periodo de deterioro; **no hay vigilancias falsas antes de que empiece**; el detector solo-adaptativo no la ve; un caminante sano nunca dispara nada |
| `test_engine.py` | 4 | Paralelo = serial; cada sujeto se procesa en orden; los sujetos no se mezclan; un error no deja el programa colgado |
| `test_analysis.py` | 7 | Las métricas de evaluación (detección, retraso, falsas alarmas) se calculan bien; la explicación nombra la característica que se movió |
| `test_live.py` | 7 | La sesión en vivo calibra y luego puntúa; detecta una cojera; ignora cuando la persona está quieta; se recupera de cortes de datos; **rechaza lotes mal formados o demasiado grandes** |
| `test_oop_layer.py` | 16 | Dominio, mixins, alertas (Decorator y Adapter), **los dos repositorios cumplen el mismo contrato**, SQLite persiste entre conexiones, rastreador de sesión, simulación con caché, y que **cada referencia de la documentación de POO existe en el código** |
| `test_web.py` | 11 | Página y archivos estáticos; WebSocket completo; mensajes inválidos no tumban la conexión; API de simulación valida parámetros; terminar o desconectarse guarda la sesión en el historial |

## 5.3 Pruebas de robustez y seguridad

Como somos de ciberseguridad, nos importó que un cliente malicioso o un celular con fallas no pueda tumbar el servidor:

- **Entrada no confiable:** cada lote del celular se valida (`SensorBatch.from_message`): tipos, longitudes iguales, valores finitos y un **máximo de 2000 muestras por lote**. Un mensaje inválido devuelve un error y la conexión sigue viva.
- **Contrapresión:** la cola del WebSocket es acotada (64 mensajes). Si el análisis se atrasa, el servidor deja de leer y TCP frena al cliente; no se acumula memoria sin límite.
- **Sin inyección en la página:** el JavaScript nunca usa `innerHTML` con datos del servidor; todo texto entra por `textContent`.
- **SQL parametrizado:** `SqliteRepository` usa `?` en todas las consultas.
- **Parámetros de simulación acotados:** `SimulationRequest` rechaza días, semillas o deterioros fuera de rango (respuesta 422).
- **Privacidad:** la señal cruda del acelerómetro no se guarda; del historial solo queda el resumen de cada sesión.

## 5.4 Evaluación del método (datos simulados)

`py scripts/evaluate.py --seeds 5` simula 20 personas por configuración durante 50 días: 10 cuya marcha empieza a deteriorarse el día 20 y 10 sanas.

| Configuración | Detección | Retraso (días) | Falsa alerta | Vigilancias falsas por persona |
|---|---|---|---|---|
| PCA, una línea base por contexto (por defecto) | 100 % | 12 | 5 % | 4.60 |
| PCA, sin separar por contexto | 100 % | 20 | 0 % | 0.00 |
| Isolation Forest | 100 % | 10 | 5 % | 4.45 |
| Ensamble PCA + Isolation Forest | 100 % | 10 | 15 % | 5.50 |
| **Autoencoder (red neuronal)** | 100 % | 12 | 5 % | **2.25** |

Tiempo total de la evaluación: 721 s en 2 núcleos.

Cómo leer la tabla:

- **Detección:** porcentaje de personas con deterioro en las que hubo alerta.
- **Retraso:** días desde que empieza el deterioro hasta la primera alerta (mediana).
- **Falsa alerta:** porcentaje de personas sanas que recibieron alguna alerta.
- **Vigilancias falsas:** días en "vigilancia" antes del deterioro, por persona.

Lo que aprendimos, sin adornos:

- Todos los modelos detectan el 100 % de los deterioros simulados. La diferencia está en **cuándo** y en **cuántas falsas alarmas** dan.
- Separar por contexto detecta antes, pero cada contexto ve menos datos por día y es más ruidoso. No hay un ganador absoluto: es un compromiso entre sensibilidad y especificidad.
- El autoencoder detecta con el mismo retraso que PCA y da **la mitad de vigilancias falsas** (2.25 contra 4.60 por persona). A cambio es unas 5 veces más lento, porque la línea base rápida se reentrena cada día. Por eso PCA queda por defecto para la página y el autoencoder es la mejor opción cuando el tiempo no importa.
- El ensamble no mejora a sus miembros: suma las falsas alarmas de ambos.
- El detector que solo se adapta (línea base rápida) **no detecta** la deriva lenta en la simulación por defecto. Es la prueba de que la línea base ancla hace falta.

## 5.5 Rendimiento

`py scripts/benchmark.py --subjects 6 --days 40 --workers 2` en una máquina de 2 núcleos: 13.7 s en serie contra 7.8 s con 2 procesos (**×1.75**), con resultados idénticos. En una PC con más núcleos la mejora crece.

## 5.6 Prueba en celular real (lista de verificación para la demo)

| Paso | Esperado | ✔ |
|---|---|---|
| Abrir la URL `https://` del túnel en el celular | Carga la página y dice "conectado" al iniciar | ☐ |
| Pulsar "Usar sensores del celular" (en iPhone, aceptar el permiso) | Empieza la calibración | ☐ |
| Caminar ~80 s con el celular en el bolsillo | Barra de calibración al 100 %, evento "referencia lista" | ☐ |
| Seguir caminando normal 1 minuto | Estado "Marcha normal", z cerca de 0 | ☐ |
| Caminar cojeando o con una mochila pesada | z sube; "Vigilancia" o "Alerta"; aparecen las causas | ☐ |
| Pulsar "Detener y guardar" | Aparece en la pestaña Historial | ☐ |
| Exportar CSV | Se descarga el archivo | ☐ |

## 5.7 Cómo repetir todo

```
py -m pip install -e .[dev]
py -m pytest                               # 79 pruebas
py -m pytest --cov=gaitguard               # cobertura
py scripts/evaluate.py --seeds 5           # evaluación (varios minutos)
py scripts/benchmark.py --subjects 6 --days 40 --workers 4
```
