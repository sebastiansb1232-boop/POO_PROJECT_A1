# 4. Cronograma (8 entregables) y WBS

El sílabo pide un cronograma de 8 entregables, uno por semana: prototipos 0 a 4, prototipo final, pruebas y documentación. Abajo está la **WBS** (estructura de desglose del trabajo), que divide el proyecto en paquetes de trabajo, y luego el cronograma que dice qué paquete se entrega en qué semana y dónde se puede comprobar.

## 4.1 WBS (Work Breakdown Structure)

```mermaid
flowchart TD
    P["<b>GaitGuard</b><br/>Proyecto POO"]

    P --> G["<b>1. Gestión</b>"]
    G --> G1["1.1 Título y objetivos"]
    G --> G2["1.2 Cronograma y WBS"]
    G --> G3["1.3 Reparto de tareas<br/>y avances"]

    P --> R["<b>2. Investigación</b>"]
    R --> R1["2.1 Proyectos similares"]
    R --> R2["2.2 Diferenciador:<br/>doble línea base"]
    R --> R3["2.3 Requisitos del celular<br/>(HTTPS, permisos)"]

    P --> N["<b>3. Núcleo</b>"]
    N --> N1["3.1 Simulador de marcha"]
    N --> N2["3.2 Pipeline: filtro,<br/>ventanas, contexto"]
    N --> N3["3.3 10 características"]
    N --> N4["3.4 Doble línea base<br/>y análisis de deriva"]
    N --> N5["3.5 Alertas (Observer)"]

    P --> A["<b>4. Inteligencia artificial</b>"]
    A --> A1["4.1 PCA (T² + SPE)"]
    A --> A2["4.2 Isolation Forest"]
    A --> A3["4.3 Autoencoder<br/>(red neuronal)"]
    A --> A4["4.4 Ensamble"]
    A --> A5["4.5 Explicación<br/>de alertas"]

    P --> C["<b>5. Concurrencia</b>"]
    C --> C1["5.1 Cola acotada<br/>productor-consumidor"]
    C --> C2["5.2 Multiprocesamiento"]
    C --> C3["5.3 Evaluación<br/>multi-semilla"]

    P --> W["<b>6. Web y celular</b>"]
    W --> W1["6.1 WebSocket en vivo"]
    W --> W2["6.2 Simulación interactiva"]
    W --> W3["6.3 Pestaña Arquitectura POO"]
    W --> W4["6.4 Historial (SQLite)"]

    P --> Q["<b>7. Calidad</b>"]
    Q --> Q1["7.1 Pruebas unitarias<br/>e integración"]
    Q --> Q2["7.2 Cobertura e<br/>integración continua"]
    Q --> Q3["7.3 Prueba en<br/>celular real"]

    P --> D["<b>8. Documentación<br/>y exposición</b>"]
    D --> D1["8.1 Diseño y UML"]
    D --> D2["8.2 README y manual"]
    D --> D3["8.3 GitHub"]
    D --> D4["8.4 Pitch, diapositivas<br/>y demo"]
```

## 4.2 Cronograma de entregables

```mermaid
timeline
    title GaitGuard: 8 entregables
    Semana 1 : Prototipo 0 : Simulador de marcha : 10 características
    Semana 2 : Prototipo 1 : Doble línea base por contexto : PCA y alertas
    Semana 3 : Prototipo 2 : Isolation Forest y ensamble : Explicación de alertas
    Semana 4 : Prototipo 3 : Cola + multiprocesamiento : Evaluación multi-semilla
    Semana 5 : Prototipo 4 : Página web en vivo : Sensores del celular
    Semana 6 : Prototipo final : 4 pestañas, historial SQLite : Autoencoder, arquitectura POO
    Semana 7 : Pruebas : 79 pruebas, 97 % cobertura : CI en GitHub
    Semana 8 : Documentación : Diseño y UML : README, manual, exposición
```

| # | Semana | Entregable | Puntos (sílabo) | Paquetes WBS | Qué se puede ver | Estado |
|---|---|---|---|---|---|---|
| 1 | 1 | **Prototipo 0**: simulador y extracción de características | 6 | 2.1, 2.2, 3.1, 3.2, 3.3 | `data/synthetic.py`, `processing/`, `tests/test_pipeline.py` | Hecho |
| 2 | 2 | **Prototipo 1**: doble línea base, contexto, PCA y alertas | 6 | 3.4, 3.5, 4.1 | `drift/`, `monitor.py`, `py scripts/demo.py` | Hecho |
| 3 | 3 | **Prototipo 2**: más modelos y explicación | 2 | 4.2, 4.4, 4.5 | `models/iforest.py`, `models/ensemble.py`, `drift/attribution.py` | Hecho |
| 4 | 4 | **Prototipo 3**: concurrencia y evaluación | 2 | 5.1, 5.2, 5.3 | `engine.py`, `py scripts/benchmark.py`, `py scripts/evaluate.py` | Hecho |
| 5 | 5 | **Prototipo 4**: página en vivo con el celular | 2 | 2.3, 6.1 | `web/`, `live/`, `py scripts/serve.py` | Hecho |
| 6 | 6 | **Prototipo final**: 4 pestañas, historial, autoencoder | 2 | 4.3, 6.2, 6.3, 6.4 | Pestañas Simulación, Arquitectura e Historial | Hecho |
| 7 | 7 | **Pruebas** | 2 | 7.1, 7.2, 7.3 | [`05-pruebas.md`](05-pruebas.md), CI en GitHub Actions | Hecho (falta 7.3 en celular real) |
| 8 | 8 | **Documentación** | 2 | 8.1, 8.2, 8.3, 8.4 | Esta carpeta `docs/`, `README.md` | Hecho (8.4 se presenta el día de la exposición) |

## 4.3 Hitos y versiones

| Versión | Qué se agregó | Prototipos que cubre |
|---|---|---|
| v0.1 | Simulador, pipeline, contexto, doble línea base, PCA, alertas | 0 y 1 |
| v0.2 | Isolation Forest, ensamble, explicación, cola + procesos, evaluación, web en vivo | 2, 3 y 4 |
| v0.3 | Cuatro pestañas, historial SQLite, repositorios, mixins, introspección de la arquitectura | Final |
| v1.0 | Autoencoder, documentación completa, UML generado del código, CI, exposición | Pruebas y documentación |

## 4.4 Riesgos que encontramos y cómo los manejamos

| Riesgo | Qué pasó | Qué hicimos |
|---|---|---|
| Falsas alarmas por días raros | Un día aislado inflaba la tendencia y daba vigilancias falsas | Usar la mediana de 7 días y una pendiente robusta (Theil–Sen); la tendencia ya no decide la severidad |
| La línea base por contexto es más ruidosa | Cada contexto ve menos ventanas por día | Se reporta honestamente en la evaluación; queda como mejora combinar contextos |
| El navegador no entrega el sensor sin HTTPS | En HTTP el acelerómetro no llega | Túnel HTTPS (`cloudflared`) y modo simulado para demostrar sin celular |
| El navegador corta el sensor con la pantalla apagada | Limita el monitoreo continuo | Se pide mantener la pantalla encendida; una app nativa queda fuera del alcance |
| Multiprocesamiento distinto en Windows | Windows usa `spawn` | Se fuerza `spawn` en todos los sistemas para probar igual en Linux y Windows |
