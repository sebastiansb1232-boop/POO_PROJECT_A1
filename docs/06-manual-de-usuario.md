# 6. Manual de usuario

## 6.1 Instalar (Windows)

Necesitas Python 3.11 o más nuevo.

```
git clone https://github.com/sebastiansb1232-boop/POO_PROJECT_A1.git
cd POO_PROJECT_A1
py -m pip install -e .[dev]
py -m pytest            # opcional: comprueba que todo funciona (79 pruebas)
```

En Linux o macOS es lo mismo, cambiando `py` por `python3`.

## 6.2 Abrir la página en la PC

```
py scripts/serve.py
```

Abre `http://localhost:8000`. Las sesiones se guardan en `gaitguard_sessions.db`. Para no guardar nada: `py scripts/serve.py --db memory`.

## 6.3 Usarla desde el celular

El navegador del celular solo entrega el acelerómetro en una página **HTTPS**. Hay dos caminos.

### Opción A (recomendada): HTTPS propio en tu red

No depende de ningún DNS. La PC y el celular tienen que estar en la misma red (el mismo Wi-Fi, o la PC conectada al hotspot del celular).

```
py -m pip install -e .[web]
py scripts/serve.py --https
```

La terminal muestra la dirección para el celular, por ejemplo `https://10.129.45.50:8000`. Ábrela en el celular. La primera vez aparece una advertencia de seguridad, porque el certificado lo creó tu PC:

- **Chrome:** «Configuración avanzada» › «Acceder a … (sitio no seguro)».
- **Safari:** «Mostrar detalles» › «visitar este sitio web».

Si el celular no carga la página, Windows está bloqueando la conexión: en «Firewall de Windows Defender › Permitir una aplicación», marca **Python** en redes privadas **y** públicas (una red de hotspot suele quedar como pública).

### Opción B: túnel de Cloudflare

```
py scripts/serve.py                                  # terminal 1
cloudflared tunnel --url http://localhost:8000       # terminal 2
```

`cloudflared` imprime una dirección `https://algo.trycloudflare.com`. Espera un minuto antes de abrirla: si la abres al instante, el DNS de tu red puede guardar en caché que «no existe» (`DNS_PROBE_FINISHED_NXDOMAIN`) durante varios minutos. Si pasa, usa la opción A o cambia el DNS a `1.1.1.1`.

En iPhone, al pulsar el botón aparece un permiso de «movimiento y orientación»: hay que aceptarlo.

## 6.4 Las cinco pestañas

### Inicio
La portada del proyecto, pensada para la exposición: el problema, el diferenciador (con un gráfico calculado en vivo por el motor), la comparación con un sistema tradicional, cómo funciona, a quién ayuda, los 8 objetivos con un enlace a la pestaña donde se comprueba cada uno y las cifras de POO.

### En vivo
1. Pulsa **Usar sensores del celular** (o **Modo simulado** si estás en la PC).
2. Camina con normalidad unos 80 segundos. La barra muestra cuánto falta para terminar la calibración.
3. Cuando termina, el estado pasa a **Marcha normal** y aparecen:
   - **Medidor**: un semicírculo verde, ámbar y rojo con la aguja en la desviación actual.
   - **Desviación z**: qué tan distinta es tu marcha de tu referencia. Las líneas punteadas son los umbrales de vigilancia y de alerta.
   - **Qué cambió más**: las tres medidas que más se movieron.
   - **Perfil de la marcha**: las 10 medidas como barras; las rojas se movieron más de 3 σ.
   - **Eventos y resumen**: cuándo cambió de nivel, el pico y el porcentaje de tiempo en cada nivel.
4. Para probar, camina cojeando o con una mochila pesada (o marca **Simular marcha deteriorada**).
5. **Detener y guardar** termina la sesión y la manda al Historial. **Exportar CSV** descarga todos los datos.

Consejos: mantén la pantalla encendida (el navegador deja de mandar datos si se apaga) y no cambies de pestaña.

### Simulación
Ajusta los días, cuándo empieza el deterioro, cuánto empeora, la variabilidad de los contextos, el modelo de IA y la semilla. Pulsa **Simular**. Verás:
- Un **veredicto** arriba: cuántos días después de empezar el deterioro avisó GaitGuard y si el detector tradicional lo vio.
- Cuándo alerta la línea base ancla y cuándo (o si) alerta el detector que solo se adapta.
- El gráfico de ambos índices por día (pasa el mouse para ver los valores).
- La tabla de alertas con sus causas.

### Arquitectura POO
La genera el propio programa leyendo su código: cifras, los 18 conceptos de POO con el archivo donde se ven, los 11 patrones de diseño, los plugins registrados y los árboles de herencia. El buscador filtra los conceptos.

### Historial
Lista las sesiones guardadas con su duración, pico, tiempo en cada nivel, gráfico y eventos. Cada una se puede exportar a CSV.

## 6.5 Scripts de consola

| Comando | Qué hace |
|---|---|
| `py scripts/demo.py` | Una persona, 60 días, con y sin contexto; imprime alertas |
| `py scripts/benchmark.py --subjects 8 --days 40 --workers 4` | Compara serie vs. procesos |
| `py scripts/evaluate.py --seeds 5` | Evalúa todos los modelos con 20 personas cada uno |
| `py scripts/uml.py` | Regenera los diagramas de clases desde el código |
| `py scripts/oop_map.py` | Regenera `docs/OOP.md` |

## 6.6 Problemas comunes

| Síntoma | Causa | Solución |
|---|---|---|
| "Los sensores del navegador requieren HTTPS" | La página se abrió con `http://` | Usa el túnel `https://` |
| "Permiso de movimiento denegado" (iPhone) | Se rechazó el permiso | Ajustes › Safari › Movimiento y orientación, y recargar |
| Se queda en "Sin caminar" | El celular está quieto o en una mesa | Camina; la página ignora los momentos sin movimiento |
| La calibración vuelve a empezar | Cambiaste de bolsillo a mano (otro contexto) | Es normal: cada contexto tiene su propia referencia |
| `ModuleNotFoundError: fastapi` | Falta instalar los extras | `py -m pip install -e .[web]` |
| `DNS_PROBE_FINISHED_NXDOMAIN` con el túnel | El DNS de la red guardó que la dirección no existe | Usa `py scripts/serve.py --https` (opción A) |
| El celular no abre `https://<ip>:8000` | Firewall de Windows o redes distintas | Permite Python en el firewall y usa la misma red |
