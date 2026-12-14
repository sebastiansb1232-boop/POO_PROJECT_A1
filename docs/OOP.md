# Mapa de POO de GaitGuard

_Generado con `py scripts/oop_map.py`: cada referencia se resolvió contra el código real._

**86 clases** en 49 módulos y 2,989 líneas: 7 abstractas, 28 dataclasses, 4 enums, 7 con mixin.

## Conceptos de POO y dónde verlos

### Abstracción
Clases base abstractas (ABC) que fijan el contrato sin dar detalles.

- `models.base.AnomalyModel` — `src/gaitguard/models/base.py`
- `processing.base.PipelineStep` — `src/gaitguard/processing/base.py`
- `storage.base.Repository` — `src/gaitguard/storage/base.py`
- `alerts.Notifier` — `src/gaitguard/alerts.py`

### Encapsulamiento
El estado interno es privado; solo se toca mediante métodos públicos.

- `drift.baseline.ContextBaseline` — `src/gaitguard/drift/baseline.py`
- `live.session.LiveSession.push` — `src/gaitguard/live/session.py`
- `drift.reference.Reference` — `src/gaitguard/drift/reference.py`

### Herencia
Las subclases reutilizan y especializan a su base.

- `processing.base.WindowStep` — `src/gaitguard/processing/base.py`
- `processing.steps.LowPassFilter` — `src/gaitguard/processing/steps.py`
- `exceptions.GaitGuardError` — `src/gaitguard/exceptions.py`

### Polimorfismo
El mismo mensaje (score, notify, add) se comporta distinto según el objeto.

- `models.pca.PCAMonitorModel` — `src/gaitguard/models/pca.py`
- `models.iforest.IsolationForestModel` — `src/gaitguard/models/iforest.py`
- `storage.memory.InMemoryRepository` — `src/gaitguard/storage/memory.py`
- `storage.sqlite.SqliteRepository` — `src/gaitguard/storage/sqlite.py`
- `models.autoencoder.AutoencoderModel` — `src/gaitguard/models/autoencoder.py`

### Composición
Los objetos grandes se arman con objetos pequeños en vez de heredar de todo.

- `monitor.GaitMonitor` — `src/gaitguard/monitor.py`
- `processing.pipeline.Pipeline` — `src/gaitguard/processing/pipeline.py`
- `models.ensemble.EnsembleModel` — `src/gaitguard/models/ensemble.py`

### Método plantilla
La base define el algoritmo y las subclases rellenan los pasos.

- `models.base.AnomalyModel.fit` — `src/gaitguard/models/base.py`
- `processing.base.WindowStep.apply` — `src/gaitguard/processing/base.py`

### Métodos especiales (dunder)
Operadores y protocolos de Python para tus propias clases.

- `data.synthetic.Factors.__mul__` — `src/gaitguard/data/synthetic.py`
- `domain.Recording.__len__` — `src/gaitguard/domain.py`
- `registry.Registry.__contains__` — `src/gaitguard/registry.py`
- `processing.base.PipelineStep.__call__` — `src/gaitguard/processing/base.py`
- `live.tracker.SessionTracker.__iter__` — `src/gaitguard/live/tracker.py`
- `alerts.Alert.__str__` — `src/gaitguard/alerts.py`

### Propiedades
Atributos calculados con @property.

- `domain.Severity.label` — `src/gaitguard/domain.py`
- `domain.Recording.duration_s` — `src/gaitguard/domain.py`
- `drift.baseline.ContextBaseline.calibrated` — `src/gaitguard/drift/baseline.py`

### Métodos de clase y estáticos
Constructores alternativos y utilidades sin estado.

- `domain.Context.parse` — `src/gaitguard/domain.py`
- `processing.pipeline.Pipeline.from_spec` — `src/gaitguard/processing/pipeline.py`
- `models.base.AnomalyModel._validate` — `src/gaitguard/models/base.py`

### Genéricos
Clases parametrizadas por tipo (Registry[T], Repository[T]).

- `registry.Registry` — `src/gaitguard/registry.py`
- `storage.base.Repository` — `src/gaitguard/storage/base.py`

### Mixins y herencia múltiple
Una capacidad reutilizable que se mezcla en varias clases.

- `mixins.DictSerializable` — `src/gaitguard/mixins.py`
- `domain.DayReport` — `src/gaitguard/domain.py`
- `alerts.Alert` — `src/gaitguard/alerts.py`

### Administradores de contexto
with ... as: abrir y cerrar recursos con seguridad.

- `engine.SerialExecutor.__enter__` — `src/gaitguard/engine.py`
- `storage.sqlite.SqliteRepository.__exit__` — `src/gaitguard/storage/sqlite.py`

### Iteradores y generadores
Los objetos se recorren con for, sin cargar todo en memoria.

- `data.base.DataSource.__iter__` — `src/gaitguard/data/base.py`
- `data.synthetic.SyntheticGaitSource.days` — `src/gaitguard/data/synthetic.py`

### Decoradores
Funciones que registran o envuelven clases y métodos.

- `registry.Registry.register` — `src/gaitguard/registry.py`
- `alerts.MinSeverityNotifier` — `src/gaitguard/alerts.py`

### Dataclasses y enumeraciones
Objetos de datos inmutables y valores con nombre.

- `domain.Context` — `src/gaitguard/domain.py`
- `config.Settings` — `src/gaitguard/config.py`
- `domain.Severity` — `src/gaitguard/domain.py`

### Excepciones propias
Jerarquía de errores del dominio con una raíz común.

- `exceptions.GaitGuardError` — `src/gaitguard/exceptions.py`
- `exceptions.StorageError` — `src/gaitguard/exceptions.py`
- `exceptions.SimulationError` — `src/gaitguard/exceptions.py`

### Concurrencia con objetos
Productor-consumidor con cola acotada y procesos.

- `engine.StreamEngine` — `src/gaitguard/engine.py`
- `engine.SerialExecutor` — `src/gaitguard/engine.py`

### Inyección de dependencias
Las dependencias entran por el constructor; nada se crea a escondidas.

- `monitor.GaitMonitor` — `src/gaitguard/monitor.py`
- `web.app.create_app` — `src/gaitguard/web/app.py`

## Patrones de diseño

### Factory + Registry
Crear componentes por nombre; un plugin nuevo es solo decorar su clase.

- `registry.Registry` — `src/gaitguard/registry.py`
- `models.base.MODELS` — `src/gaitguard/models/base.py`
- `processing.base.STEPS` — `src/gaitguard/processing/base.py`

### Strategy
Algoritmos intercambiables detrás de una misma interfaz.

- `models.base.AnomalyModel` — `src/gaitguard/models/base.py`
- `context.detector.ContextDetector` — `src/gaitguard/context/detector.py`

### Template Method
El esqueleto del algoritmo en la base, los pasos en las subclases.

- `models.base.AnomalyModel` — `src/gaitguard/models/base.py`
- `processing.base.WindowStep` — `src/gaitguard/processing/base.py`

### Composite
Un objeto que contiene objetos del mismo tipo y se usa igual.

- `models.ensemble.EnsembleModel` — `src/gaitguard/models/ensemble.py`

### Observer
Quien publica no conoce a quien escucha.

- `alerts.AlertBus` — `src/gaitguard/alerts.py`
- `alerts.Notifier` — `src/gaitguard/alerts.py`
- `live.tracker.SessionTracker` — `src/gaitguard/live/tracker.py`

### Decorator
Envolver un objeto para añadirle comportamiento sin tocarlo.

- `alerts.MinSeverityNotifier` — `src/gaitguard/alerts.py`

### Adapter
Hacer que una función cumpla la interfaz que se espera.

- `alerts.CallbackNotifier` — `src/gaitguard/alerts.py`

### Repository
Esconder dónde y cómo se guardan los datos.

- `storage.base.Repository` — `src/gaitguard/storage/base.py`
- `storage.memory.InMemoryRepository` — `src/gaitguard/storage/memory.py`
- `storage.sqlite.SqliteRepository` — `src/gaitguard/storage/sqlite.py`

### Pipeline
Cadena de pasos donde la salida de uno es la entrada del siguiente.

- `processing.pipeline.Pipeline` — `src/gaitguard/processing/pipeline.py`

### Facade
Una entrada simple a un subsistema complejo.

- `simulation.SimulationService` — `src/gaitguard/simulation.py`

### Productor–Consumidor
Cola acotada con contrapresión entre hilos y procesos.

- `engine.StreamEngine` — `src/gaitguard/engine.py`

## Plugins registrados

- **modelo**: `autoencoder` → `AutoencoderModel`, `ensemble` → `EnsembleModel`, `iforest` → `IsolationForestModel`, `pca` → `PCAMonitorModel`
- **paso de procesamiento**: `context` → `ContextAnnotator`, `features` → `FeatureExtractor`, `lowpass` → `LowPassFilter`, `windower` → `Windower`
- **fuente de datos**: `fleet` → `FleetSource`, `synthetic` → `SyntheticGaitSource`
- **detector de contexto**: `heuristic` → `HeuristicContextDetector`, `single` → `SingleContextDetector`
- **repositorio**: `memory` → `InMemoryRepository`, `sqlite` → `SqliteRepository`

## Jerarquías de herencia

- `AnomalyModel` (abstract) — abstractos: _fit, _score
  - `AutoencoderModel` (class)
  - `EnsembleModel` (class)
  - `IsolationForestModel` (class)
  - `PCAMonitorModel` (class)

- `PipelineStep` (abstract) — abstractos: apply
  - `LowPassFilter` (class)
  - `WindowStep` (abstract) — abstractos: transform
    - `ContextAnnotator` (class)
    - `FeatureExtractor` (class)
  - `Windower` (class)

- `DataSource` (abstract) — abstractos: recordings
  - `FleetSource` (class)
  - `SyntheticGaitSource` (class)

- `ContextDetector` (abstract) — abstractos: detect
  - `HeuristicContextDetector` (class)
  - `SingleContextDetector` (class)

- `Notifier` (abstract) — abstractos: notify
  - `CallbackNotifier` (class)
  - `ConsoleNotifier` (class)
  - `MemoryNotifier` (class)
  - `MinSeverityNotifier` (class)

- `Repository` (abstract) — abstractos: __len__, add, clear, get, list
  - `InMemoryRepository` (class)
  - `SqliteRepository` (class)

- `GaitGuardError` (class)
  - `ConfigError` (class)
    - `SimulationError` (class)
  - `InsufficientDataError` (class)
  - `NotFittedError` (class)
  - `ProtocolError` (class)
  - `RegistryError` (class)
  - `StorageError` (class)
