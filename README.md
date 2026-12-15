# GaitGuard

**Detectar con el celular cuando tu forma de caminar empeora poco a poco.**

Proyecto del curso **Programación Orientada a Objetos (BMA15), FIEE, Universidad Nacional de Ingeniería**. Escrito en Python orientado a objetos, con inteligencia artificial, multiprocesamiento y una página web que se usa desde el celular.

![Portada de la página: la línea base ancla alerta el día 31 y el detector tradicional nunca](docs/img/inicio.png)

---

## ¿Por qué existe?

La forma de caminar dice mucho de la salud. Pasos más cortos, más lentos o menos regulares suelen aparecer antes de una caída, durante una recuperación que va mal o al inicio de algunas enfermedades neurológicas. El problema es que ese cambio llega despacio y nadie lo nota: ni la familia, que convive con él, ni el médico, que ve a la persona una vez al año.

Ya hay apps que miden la marcha con el celular. Pero casi todas comparan contra "lo normal de los últimos días", y un sistema así **se va acostumbrando al deterioro** hasta considerarlo normal.

GaitGuard guarda dos referencias de cómo caminas:

- una **ancla**, que se congela al terminar la calibración y no olvida cómo caminabas al principio;
- una **rápida**, que se actualiza cada día con la última semana.

Si cambias de golpe, las dos lo notan. Si cambias poco a poco, la rápida se acostumbra y la ancla no. **Esa diferencia es la alerta.**

En la simulación por defecto, la ancla avisa el día 31 y un detector que solo se adapta **nunca** avisa.

## Qué hace

- 📱 **Desde el celular, sin instalar nada.** La página lee el acelerómetro del navegador y lo manda por WebSocket a Python.
- 👖 **Entiende el contexto.** Reconoce si llevas el celular en el bolsillo, en la mano o en el bolso, y si vas por terreno plano o por escaleras, para que cambiar de bolsillo no cuente como "caminar peor".
- 🔍 **Explica cada alerta.** Por ejemplo: *"impacto vertical ↓23 σ, brusquedad ↓20 σ, cadencia ↓12 σ"*.
- 🧠 **Cuatro modelos de IA intercambiables:** PCA (T² + SPE), Isolation Forest, un **autoencoder** (red neuronal) y un ensamble.
- ⚡ **Cola y multiprocesamiento.** Analiza a muchas personas en paralelo con los mismos resultados que en serie.
- 🗂️ **Historial** de sesiones en SQLite, con exportación a CSV.
- 🧩 **Se describe a sí mismo.** Una pestaña lee el código con `inspect` y muestra las clases, los patrones de diseño y los árboles de herencia.

| En vivo | Simulación | Celular |
|---|---|---|
| ![En vivo con medidor de desviación](docs/img/en-vivo.png) | ![Simulación con veredicto](docs/img/simulacion.png) | ![Celular](docs/img/celular.png) |

## Probarlo en 2 minutos (Windows)

```
git clone https://github.com/sebastiansb1232-boop/POO_PROJECT_A1.git
cd POO_PROJECT_A1
py -m pip install -e .[dev]
py scripts/serve.py
```

Abre `http://localhost:8000`. La pestaña **Inicio** cuenta el problema, el diferenciador y los objetivos con datos reales del motor. Luego entra a **En vivo** y pulsa **Modo simulado**. Cuando termine de calibrar, marca **Simular marcha deteriorada** y mira cómo sube la desviación.

En Linux o macOS, cambia `py` por `python3`.

### Con tu celular

El navegador solo entrega el acelerómetro en páginas **HTTPS**. Lo más simple es que la PC cree su propio certificado:

```
py scripts/serve.py --https
```

Con la PC y el celular en la misma red (o la PC conectada al hotspot del celular), abre en el celular la dirección `https://<ip>:8000` que muestra la terminal y acepta la advertencia del certificado. Pulsa **Usar sensores del celular** (en iPhone acepta el permiso) y camina normal unos 80 segundos. Después prueba a cojear o a cargar una mochila pesada.

También funciona con un túnel: `cloudflared tunnel --url http://localhost:8000`.

Más detalles y solución de problemas: [manual de usuario](docs/06-manual-de-usuario.md).

## La POO es el centro del diseño

El curso es de programación orientada a objetos, así que no quisimos que la POO fuera un adorno:

- **86 clases** en 49 módulos: 7 abstractas, 28 dataclasses, 4 enumeraciones y una jerarquía propia de excepciones.
- **`AnomalyModel`** es una clase abstracta con *método plantilla*. Cada modelo implementa solo `_fit` y `_score`. Agregar el autoencoder fue escribir una clase y decorarla con `@MODELS.register("autoencoder")`, sin tocar nada más.
- **`Registry[T]`** es genérico. Lo usan los modelos, los pasos del pipeline, las fuentes de datos, los detectores de contexto y los repositorios.
- **`Repository[T]`** es abstracto, con versiones en memoria y en SQLite. La aplicación web recibe el repositorio por inyección de dependencias.
- **11 patrones de diseño:** Factory + Registry, Strategy, Template Method, Composite, Observer, Decorator, Adapter, Repository, Pipeline, Facade y productor–consumidor.
- También hay mixins, propiedades, métodos de clase, `__dunder__`, administradores de contexto, generadores y genéricos.
- **El JavaScript también usa clases:** `SensorSource` es abstracta, con `DeviceMotionSource` y `SimulatedSource`, y cada pestaña hereda de `View`.

Cada concepto, con el archivo exacto donde se ve, está en [`docs/OOP.md`](docs/OOP.md). Ese archivo lo genera el programa, y una prueba falla si alguna referencia deja de existir.

```mermaid
classDiagram
  direction LR
  class AnomalyModel {
    <<abstract>>
    +fit(X)
    +score(X)
    #_fit(X)*
    #_score(X)*
  }
  AnomalyModel <|-- PCAMonitorModel
  AnomalyModel <|-- IsolationForestModel
  AnomalyModel <|-- AutoencoderModel
  AnomalyModel <|-- EnsembleModel
  EnsembleModel o-- AnomalyModel : miembros
  Reference o-- AnomalyModel
  ContextBaseline *-- Reference : ancla + rápida
  GaitMonitor *-- ContextBaseline : una por contexto
  GaitMonitor *-- DriftAnalyzer
  GaitMonitor o-- Pipeline
  GaitMonitor o-- AlertBus
  AlertBus o-- Notifier
```

Los diagramas completos (casos de uso, componentes, actividad, secuencia y dos diagramas de clases generados desde el código) están en [`docs/03-diseno.md`](docs/03-diseno.md).

## Resultados

Evaluación con datos simulados: 20 personas por configuración durante 50 días. En 10 de ellas la marcha empieza a deteriorarse el día 20; las otras 10 están sanas.

| Configuración | Detección | Retraso | Falsa alerta | Vigilancias falsas por persona |
|---|---|---|---|---|
| PCA por contexto (por defecto) | 100 % | 12 días | 5 % | 4.60 |
| PCA sin contexto | 100 % | 20 días | 0 % | 0.00 |
| Isolation Forest | 100 % | 10 días | 5 % | 4.45 |
| Ensamble | 100 % | 10 días | 15 % | 5.50 |
| Autoencoder | 100 % | 12 días | 5 % | 2.25 |

Lo que sacamos en limpio:

- **Separar por contexto** avisa 8 días antes, pero es más ruidoso porque cada contexto ve menos datos.
- **El autoencoder** da la mitad de falsas vigilancias que PCA, pero tarda unas 5 veces más.
- **El ensamble** no mejoró a sus miembros.

No hay un ganador absoluto, y preferimos mostrarlo así.

**Pruebas:** 79 automáticas, 97 % de cobertura, corridas en Linux y Windows en cada push. Detalle en [`docs/05-pruebas.md`](docs/05-pruebas.md).

> ⚠️ Todo lo anterior es con **datos simulados**. Muestra que el método funciona en el simulador, no que detecte deterioro real en personas. GaitGuard es un proyecto académico y no reemplaza una evaluación médica.

## Cómo está organizado

```
src/gaitguard/
  domain.py, config.py      Clases del dominio (Context, Recording, DayReport…) y configuración
  registry.py, mixins.py    Registry genérico y DictSerializable
  data/                     Fuentes de datos: simulador de marcha y varias personas
  processing/               Pipeline: filtro, ventanas, contexto y 10 características
  models/                   PCA, Isolation Forest, autoencoder y ensamble
  drift/                    Referencia, doble línea base, análisis de deriva y explicación
  monitor.py, fleet.py      Monitor de una persona y de varias
  engine.py                 Cola acotada + procesos (productor–consumidor)
  live/                     Análisis en vivo y resumen de la sesión
  storage/                  Repository: memoria y SQLite
  simulation.py             Facade de la simulación (con caché)
  introspection.py          El proyecto se describe a sí mismo
  web/                      FastAPI: REST, WebSocket y la página (HTML, CSS y JS con clases)
scripts/                    serve, demo, benchmark, evaluate, uml, oop_map
tests/                      79 pruebas
docs/                       Toda la documentación del curso
```

## Documentación del curso

| # | Documento | Qué tiene |
|---|---|---|
| 1 | [Título y objetivos](docs/01-titulo-y-objetivos.md) | Problema, objetivo general, objetivos específicos y alcance |
| 2 | [Proyectos similares](docs/02-proyectos-similares.md) | Comparación con Apple, EncephaLog, GAD y otros, con referencias |
| 3 | [Diseño de la solución](docs/03-diseno.md) | Casos de uso, componentes, actividad, secuencia, clases y decisiones |
| 4 | [Cronograma y WBS](docs/04-cronograma-wbs.md) | Los 8 entregables, la WBS y los riesgos |
| 5 | [Pruebas](docs/05-pruebas.md) | Pruebas, cobertura, seguridad, evaluación y checklist del celular |
| 6 | [Manual de usuario](docs/06-manual-de-usuario.md) | Instalar, usar cada pestaña y resolver problemas |
| 7 | [Exposición](docs/07-exposicion.md) | Pitch, guion de 15 + 15 minutos y preguntas del jurado |
| 8 | [Avances](docs/08-avances.md) | Plantilla de participación, entregable actual y siguiente |
| — | [Mapa de POO](docs/OOP.md) | Cada concepto de POO y dónde está en el código |

## Comandos útiles

| Comando | Para qué |
|---|---|
| `py -m pytest` | Correr las 79 pruebas |
| `py -m pytest --cov=gaitguard` | Ver la cobertura |
| `py scripts/serve.py` | Levantar la página (historial en `gaitguard_sessions.db`) |
| `py scripts/demo.py` | Una persona, 60 días, en la consola |
| `py scripts/benchmark.py --subjects 8 --days 40 --workers 4` | Serie contra procesos |
| `py scripts/evaluate.py --seeds 5` | Evaluar todos los modelos (tarda varios minutos) |
| `py scripts/uml.py` | Regenerar los diagramas de clases desde el código |
| `py scripts/oop_map.py` | Regenerar `docs/OOP.md` |

## Qué sigue

- Probar con marcha real usando datasets públicos (SisFall, MobiAct) como una `DataSource` más.
- Combinar los puntajes de todos los contextos de una persona para tener la anticipación del contexto con menos ruido.
- App nativa para medir con la pantalla apagada.

## Equipo

Grupo A1, sección *(completar)*. Programación Orientada a Objetos (BMA15), FIEE-UNI. Docentes: Mg. Washington Ernesto Loayza Mejía y Mg. Yury Oscar Tello Canchapoma.

| Integrante | Rol |
|---|---|
| Sebastian *(apellidos)* | Código: núcleo, IA, concurrencia y web |
| Alexandra *(apellidos)* | Diagramas, documentación y presentación |
| *(completar)* | *(completar)* |

## Licencia

[MIT](LICENSE).
