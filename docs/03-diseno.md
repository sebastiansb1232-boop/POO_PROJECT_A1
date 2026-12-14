# 3. Diseño de la solución

Este documento explica cómo está armado GaitGuard: primero la idea, luego los diagramas (casos de uso, componentes, actividad, secuencia y clases) y al final las decisiones de diseño que tomamos y por qué.

Todos los diagramas están en Mermaid, así que GitHub los dibuja al abrir este archivo. Los dos diagramas de clases **se generan desde el código** con `py scripts/uml.py`: si una clase cambia, el diagrama cambia con ella.

## 3.1 La idea en una imagen

```mermaid
flowchart LR
    A["Celular<br/>acelerómetro 50 Hz"] --> B["Filtro y ventanas<br/>de 4 s"]
    B --> C["Contexto<br/>bolsillo · mano · bolso<br/>plano · escaleras"]
    C --> D["10 características<br/>de la marcha"]
    D --> E["Línea base ANCLA<br/>(congelada)"]
    D --> F["Línea base RÁPIDA<br/>(últimos 7 días)"]
    E --> G{"Índice de deriva<br/>mediana 7 días"}
    F --> G
    G -->|"≥ 2"| H["ALERTA<br/>+ qué cambió"]
    G -->|"≥ 1"| I["VIGILANCIA"]
    G -->|"< 1"| J["Normal"]
```

La ancla y la rápida ven los mismos datos. Si la marcha cambia de golpe, las dos lo notan. Si cambia poco a poco, la rápida se acostumbra y la ancla no: esa diferencia es lo que buscamos.

## 3.2 Casos de uso

```mermaid
flowchart LR
    U(("Usuario<br/>con celular"))
    I(("Investigador /<br/>docente"))
    subgraph S["GaitGuard"]
        UC1(["Calibrar su marcha normal"])
        UC2(["Monitorear en vivo"])
        UC3(["Ver qué cambió"])
        UC4(["Guardar y revisar sesiones"])
        UC5(["Exportar CSV"])
        UC6(["Simular N días de deterioro"])
        UC7(["Comparar modelos de IA"])
        UC8(["Explorar la arquitectura POO"])
        UC9(["Evaluar con varias semillas"])
    end
    U --> UC1 --> UC2
    UC2 -.incluye.-> UC3
    U --> UC4
    UC4 -.extiende.-> UC5
    I --> UC6
    UC6 -.extiende.-> UC7
    I --> UC8
    I --> UC9
```

## 3.3 Componentes y despliegue

```mermaid
flowchart TB
    subgraph Celular["Celular (navegador)"]
        JS["Página web<br/>clases JS: SensorSource, LiveClient,<br/>LineChart, View"]
    end
    subgraph Servidor["PC con Python (FastAPI + Uvicorn)"]
        WS["/ws WebSocket<br/>LiveConnection"]
        API["/api REST<br/>simulate · sessions · architecture · models"]
        LIVE["live<br/>LiveSession · SessionTracker"]
        CORE["núcleo<br/>Pipeline · ContextBaseline · DriftAnalyzer"]
        MODELS["models<br/>PCA · IForest · Autoencoder · Ensemble"]
        SIM["SimulationService"]
        INS["ArchitectureInspector"]
        DB[("SQLite<br/>SqliteRepository")]
    end
    subgraph Lotes["Modo por lotes (scripts)"]
        ENG["StreamEngine<br/>cola acotada + procesos"]
        EVAL["Evaluator"]
    end
    JS <-->|"JSON por WebSocket (HTTPS)"| WS
    JS <-->|"fetch"| API
    WS --> LIVE --> CORE --> MODELS
    WS --> DB
    API --> SIM --> CORE
    API --> INS
    API --> DB
    ENG --> CORE
    EVAL --> ENG
```

## 3.4 Actividad: qué pasa con cada día de datos

```mermaid
flowchart TD
    A([Llegan las ventanas de un día y un contexto]) --> B{"¿Hay al menos 10<br/>ventanas?"}
    B -- no --> Z([Se ignora el día])
    B -- sí --> C{"¿Línea base<br/>calibrada?"}
    C -- no --> D["Acumular para calibrar"] --> E{"¿350 ventanas?"}
    E -- no --> F([Reporte: CALIBRANDO])
    E -- sí --> G["Entrenar ANCLA<br/>(70 % entrena, 30 % escala)"] --> F
    C -- sí --> H["z lenta = puntaje vs ancla<br/>z rápida = puntaje vs rápida"]
    H --> I["Reentrenar RÁPIDA con<br/>los últimos 7 días"]
    I --> J["Índice = mediana de z lenta<br/>en 7 días"]
    J --> K{"Índice"}
    K -- "≥ 2" --> L["ALERTA + causas"] --> M["AlertBus.publish()"]
    K -- "≥ 1" --> N["VIGILANCIA"] --> M
    K -- "< 1" --> O([NORMAL])
```

## 3.5 Secuencia: una sesión en vivo desde el celular

```mermaid
sequenceDiagram
    autonumber
    actor U as Usuario
    participant P as Página (LiveView)
    participant S as DeviceMotionSource
    participant W as LiveConnection (servidor)
    participant L as LiveSession
    participant T as SessionTracker
    participant R as Repository

    U->>P: Pulsa "Usar sensores"
    P->>S: start() (pide permiso en iPhone)
    P->>W: abre WebSocket /ws
    W-->>P: hello (umbrales, ventana)
    loop cada 250 ms
        S-->>P: muestras (t, x, y, z)
        P->>W: lote JSON
        W->>W: asyncio.Queue (cola acotada)
        W->>L: push(t, xyz) en un hilo
        L-->>W: LiveResult (calibrando / z / nivel / causas)
        W->>T: observe(resultado)
        T-->>W: eventos nuevos (p. ej. "cambio a alerta")
        W-->>P: resultado + eventos
        P->>P: dibuja gráfico, perfil y eventos
    end
    U->>P: "Detener y guardar"
    P->>W: mensaje "finish"
    W->>R: add(tracker.to_record())
    R-->>W: registro con id
    W-->>P: saved (id del registro)
```

## 3.6 Diagrama de clases: núcleo de análisis

Notación: `<|--` herencia, `*--` composición (la parte muere con el todo), `o--` agregación, `..>` dependencia. Un método con `*` es abstracto y uno con `$` es de clase o estático.

<!-- uml:clases-nucleo -->
```mermaid
classDiagram
  direction LR
  class Registry {
    +register(name)
    +create(name, params)
    +names()
    +items()
    +__contains__(name)
  }
  class Settings {
    <<dataclass>>
    +SignalConfig signal
    +BaselineConfig baseline
    +DriftConfig drift
    +LiveConfig live
    +without_context(n_contexts)
  }
  class Context {
    <<dataclass>>
    +Placement placement
    +Terrain terrain
    +__str__()
    +as_plain()
    +parse(text)$
  }
  class Severity {
    <<enumeration>>
    CALIBRATING
    NORMAL
    WATCH
    ALERT
  }
  class Recording {
    <<dataclass>>
    +ndarray signal
    +float fs
    +int day
    +str subject_id
    +Context? true_context
    +__len__()
    +duration_s
  }
  class DayReport {
    <<dataclass>>
    +int day
    +Context context
    +int n_windows
    +Severity severity
    +float? z_slow
    +float? z_fast
    +float? drift_index
    +float? fast_index
    +float trend
  }
  class DictSerializable {
    +to_dict()
  }
  class DataSource {
    <<abstract>>
    +recordings()*
    +__iter__()
  }
  class SyntheticGaitSource {
    +days()
    +recordings()
    +simulate(day, context, level)
  }
  class FleetSource {
    +recordings()
  }
  class PipelineStep {
    <<abstract>>
    +apply(data)*
    +__call__(data)
  }
  class WindowStep {
    <<abstract>>
    +transform(window)*
    +apply(windows)
  }
  class LowPassFilter {
    +apply(recording)
  }
  class Windower {
    +apply(recording)
  }
  class ContextAnnotator {
    +transform(window)
  }
  class FeatureExtractor {
    +transform(window)
  }
  class Pipeline {
    +__call__(data)
    +from_spec(spec)$
  }
  class AnomalyModel {
    <<abstract>>
    +fit(X)
    +score(X)
    #_validate(X)$
    #_fit(X)*
    #_score(X)*
  }
  class PCAMonitorModel {
  }
  class IsolationForestModel {
  }
  class AutoencoderModel {
    +loss_curve
  }
  class EnsembleModel {
  }
  class Reference {
    +is_fitted
    +fit(X)
    +zscores(X)
  }
  class ContextBaseline {
    +calibrated
    +observe(X)
  }
  class DriftAnalyzer {
    +update(scores)
  }
  class FeatureAttribution {
    +fit(X)
    +shifts(X)
    +explain(X)
    +top(shifts)
  }
  class GaitMonitor {
    +run(source)
    +process_day(recordings)
    +observe(features)
  }
  DictSerializable <|-- DayReport
  DataSource <|-- SyntheticGaitSource
  DataSource <|-- FleetSource
  PipelineStep <|-- WindowStep
  PipelineStep <|-- LowPassFilter
  PipelineStep <|-- Windower
  WindowStep <|-- ContextAnnotator
  WindowStep <|-- FeatureExtractor
  AnomalyModel <|-- PCAMonitorModel
  AnomalyModel <|-- IsolationForestModel
  AnomalyModel <|-- AutoencoderModel
  AnomalyModel <|-- EnsembleModel
  GaitMonitor *-- ContextBaseline : 1 por contexto
  GaitMonitor *-- DriftAnalyzer : 1 por contexto
  GaitMonitor o-- Pipeline
  GaitMonitor ..> DataSource : lee
  GaitMonitor ..> DayReport : produce
  GaitMonitor o-- Settings
  Pipeline o-- PipelineStep : pasos
  ContextBaseline *-- Reference : lenta + rápida
  ContextBaseline *-- FeatureAttribution
  Reference o-- AnomalyModel : modelo
  EnsembleModel o-- AnomalyModel : miembros
  Registry ..> AnomalyModel : crea
  DayReport -- Context
  DayReport -- Severity
  DataSource ..> Recording : produce
```
<!-- /uml -->

## 3.7 Diagrama de clases: plataforma (alertas, almacenamiento, tiempo real, web)

<!-- uml:clases-plataforma -->
```mermaid
classDiagram
  direction LR
  class Alert {
    <<dataclass>>
    +int day
    +Context context
    +Severity severity
    +str message
    +str subject_id
    +__str__()
  }
  class Notifier {
    <<abstract>>
    +notify(alert)*
  }
  class ConsoleNotifier {
    +notify(alert)
  }
  class MemoryNotifier {
    +notify(alert)
    +__len__()
    +__iter__()
  }
  class CallbackNotifier {
    +notify(alert)
  }
  class MinSeverityNotifier {
    +notify(alert)
  }
  class AlertBus {
    +subscribe(notifier)
    +unsubscribe(notifier)
    +publish(alert)
    +__len__()
  }
  class Repository {
    <<abstract>>
    +add(item)*
    +get(item_id)*
    +list(limit)*
    +clear()*
    +__len__()*
    +__iter__()
  }
  class InMemoryRepository {
    +add(item)
    +get(item_id)
    +list(limit)
    +clear()
    +__len__()
  }
  class SqliteRepository {
    +add(item)
    +get(item_id)
    +list(limit)
    +clear()
    +__len__()
    +close()
    +__enter__()
    +__exit__(exc_info)
  }
  class SessionRecord {
    <<dataclass>>
    +str kind
    +str started_at
    +float duration_s
    +int windows
    +float peak_z
    +dict seconds_by_level
    +list events
    +list timeline
    +int? id
  }
  class LiveSession {
    +reset()
    +push(t, xyz)
  }
  class LiveResult {
    <<dataclass>>
    +LiveStatus status
    +str context
    +float? cadence_hz
    +float progress
    +float? z
    +float? z_smooth
    +str level
    +tuple drivers
    +tuple profile
  }
  class SessionTracker {
    +observe(result)
    +__len__()
    +__iter__()
    +duration_s
    +to_record()
  }
  class SessionEvent {
    <<dataclass>>
    +float at_s
    +str kind
    +str level
    +str text
  }
  class LiveConnection {
    +hello()
    +run()
  }
  class SimulationService {
  }
  class SimulationRequest {
    <<dataclass>>
    +int n_days
    +int drift_start
    +int drift_end
    +float max_deterioration
    +int? acute_day
    +int seed
    +float mix_variation
    +bool use_context
    +str model
  }
  class SimulationResult {
    <<dataclass>>
    +SimulationRequest request
    +dict thresholds
    +dict series
    +list alerts
    +int? first_alert_day
    +int? first_fast_alert_day
    +int false_watch_days
    +float elapsed_s
  }
  class ArchitectureInspector {
    +classes()
    +tree(root)
    +trees()
    +registries()$
    +stats()
    +report()
  }
  class StreamEngine {
    +run(source)
  }
  class FleetMonitor {
    +monitor_for(subject_id)
    +observe(features)
    +subjects
  }
  class GaitGuardError {
  }
  class StorageError {
  }
  class SimulationError {
  }
  Notifier <|-- ConsoleNotifier
  Notifier <|-- MemoryNotifier
  Notifier <|-- CallbackNotifier
  Notifier <|-- MinSeverityNotifier
  Repository <|-- InMemoryRepository
  Repository <|-- SqliteRepository
  GaitGuardError <|-- StorageError
  AlertBus o-- Notifier : suscriptores
  MinSeverityNotifier o-- Notifier : envuelve
  AlertBus ..> Alert : publica
  LiveConnection *-- LiveSession
  LiveConnection *-- SessionTracker
  LiveConnection o-- Repository : guarda en
  LiveSession ..> LiveResult : produce
  SessionTracker ..> SessionEvent : emite
  SessionTracker ..> SessionRecord : resume en
  Repository ..> SessionRecord : guarda
  SimulationService ..> SimulationRequest : recibe
  SimulationService ..> SimulationResult : devuelve
  StreamEngine o-- FleetMonitor
  SqliteRepository ..> StorageError : lanza
  SimulationRequest ..> SimulationError : lanza
```
<!-- /uml -->

## 3.8 Decisiones de diseño (y por qué)

| Decisión | Por qué | Alternativa descartada |
|---|---|---|
| Un `Registry[T]` genérico para modelos, pasos, fuentes, detectores y repositorios | Agregar un modelo es escribir una clase y decorarla con `@MODELS.register("nombre")`; nada más cambia. Así se agregó el autoencoder. | Un `if/elif` por cada modelo, que crece y se rompe. |
| `AnomalyModel` con *Template Method* (`fit` valida y llama a `_fit`) | La validación y el control de "¿está entrenado?" viven en un solo lugar. Las subclases solo implementan la matemática. | Repetir validaciones en cada modelo. |
| `Reference` reutilizada para la ancla y para la rápida | Es la misma lógica con distinta política de reentrenamiento. | Dos clases casi iguales. |
| Separar lo **sin estado** (`featurize_recordings`) de lo **con estado** (`GaitMonitor`) | Lo sin estado se puede mandar a otros procesos sin carreras; el resultado es idéntico al modo serial. | Paralelizar todo y lidiar con bloqueos. |
| `create_app(settings, repository, ...)` recibe sus dependencias | Las pruebas inyectan un repositorio en memoria; el servidor real, SQLite. | Crear la base de datos dentro de la app. |
| `Repository` abstracto con dos implementaciones | El historial no sabe si guarda en memoria o en disco. | SQL repartido por el código. |
| Excepciones propias con raíz `GaitGuardError` | Se distingue un error del dominio de un error de Python. | `raise Exception("...")`. |
| Web en vez de APK | El navegador ya expone el acelerómetro, no hay que compilar nada y Python se queda en el servidor. Requiere HTTPS. | App nativa: mucho más trabajo y fuera del curso. |
| `ArchitectureInspector` que lee el código | La documentación de POO no puede quedar desactualizada: si una referencia deja de existir, una prueba falla. | Documentación escrita a mano. |
