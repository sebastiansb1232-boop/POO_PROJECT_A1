# 2. Proyectos similares

Antes de programar revisamos qué existe. La conclusión corta: **medir la marcha con un celular ya está resuelto** y hay varios estudios que lo validan. Lo que no encontramos es un sistema que se enfoque en el deterioro **lento**, que sea justo el que un detector adaptativo termina "aprendiendo" como normal.

## Comparación

| Proyecto | Qué hace | Sensor | Aprende de la persona | Detecta deriva lenta | Explica la alerta | Código abierto |
|---|---|---|---|---|---|---|
| Apple Walking Steadiness / Mobility Metrics | Velocidad, longitud de paso, doble apoyo y asimetría en la app Salud; clasifica la estabilidad | iPhone | Parcial | No es su objetivo | No | No |
| EncephaLog (Tchelet et al., 2019) | Prueba TUG instrumentada con 9 biomarcadores de marcha | Celular | No | No | Parcial | No |
| Apps de riesgo de caídas (Gait&Balance, Pocket Gait, otras) | Pruebas guiadas de equilibrio y marcha en una sesión | Celular | No | No | Parcial | No |
| GAD: Real-time Gait Anomaly Detection (NTNU, 2024) | Aprende la marcha del usuario en línea con LSTM y **se reentrena para adaptarse** | Sensores inerciales | Sí | **No: se adapta al cambio** | No | Parcial |
| Autoencoders para anomalías de marcha (p. ej. Zorriassatine et al., 2024) | Modelo de una clase: error de reconstrucción alto = marcha anómala | Térmico o inercial | Sí | No | No | No |
| Monitoreo de velocidad en casa (ORCATECH) | Mide la velocidad de marcha en casa durante meses; vio que baja antes de una caída | Sensores en el hogar | Sí | Sí, mirando tendencias | No | No |
| Proyectos POO 2025-1 y 2025-3 del curso | Seguridad, juegos, simuladores, IoT, gestión | Varios | — | — | — | Sí |
| **GaitGuard (este proyecto)** | Doble línea base (ancla + rápida) por contexto, con explicación y página web | Celular | **Sí** | **Sí** | **Sí** | **Sí** |

## Lo que tomamos de cada uno

- **De Apple y EncephaLog:** las medidas que importan clínicamente (cadencia, regularidad, asimetría, variabilidad). Nuestras 10 características siguen esa línea.
- **De GAD:** la idea de aprender la marcha de cada persona y no la de un promedio. Pero GAD se reentrena para adaptarse a cambios pequeños, que es exactamente lo que hace nuestra línea base *rápida*. Nuestro aporte es mantener **además** una línea base *ancla* que no se adapta, para que el deterioro lento no quede escondido.
- **De los autoencoders de una clase:** el autoencoder es uno de nuestros cuatro modelos y se usa igual que los demás gracias al polimorfismo.
- **De ORCATECH:** la evidencia de que la marcha cambia semanas antes de una caída. Es la motivación para buscar deriva lenta y no solo eventos bruscos.

## Diferenciadores de GaitGuard

1. **Doble línea base.** La rápida se adapta y la ancla no. Cuando divergen, hay deriva. En la simulación con valores por defecto, la ancla alerta el día 31 y el detector que solo se adapta **nunca** alerta.
2. **Línea base por contexto.** Cada combinación de dónde va el celular (bolsillo, mano, bolso) y terreno (plano, escaleras) tiene su propia referencia, para no confundir un cambio de bolsillo con un deterioro.
3. **Explicación.** Cada alerta dice qué medidas cambiaron y cuántas desviaciones estándar.
4. **Abierto, probado y con POO visible.** 79 pruebas, 97 % de cobertura y una pestaña que muestra la arquitectura leyendo el propio código.

## Referencias

1. Apple Inc. (2022). *Measuring Walking Quality Through iPhone Mobility Metrics*. https://www.apple.com/healthcare/docs/site/Measuring_Walking_Quality_Through_iPhone_Mobility_Metrics.pdf
2. Apple Developer (2021). *Meet Walking Steadiness for iPhone* (WWDC21). https://developer.apple.com/videos/play/wwdc2021/10287/
3. Tchelet, K., Stark-Inbar, A., & Yekutieli, Z. (2019). Pilot Study of the EncephaLog Smartphone Application for Gait Analysis. *Sensors, 19*(23), 5179. https://doi.org/10.3390/s19235179
4. Hsieh, K. L., et al. (2019). Smartphone technology can measure postural stability and discriminate fall risk in older adults. *Gait & Posture, 67*, 160–165. https://pubmed.ncbi.nlm.nih.gov/30340129/
5. Kiprijanovska, I., Gjoreski, H., & Gams, M. (2020). Detection of Gait Abnormalities for Fall Risk Assessment Using Wrist-Worn Inertial Sensors and Deep Learning. *Sensors, 20*(18), 5373. https://doi.org/10.3390/s20185373
6. GAD: A Real-time Gait Anomaly Detection System with Online Adaptive Learning (2024). IFIP SEC 2024. https://arxiv.org/abs/2405.09561
7. Zorriassatine, F., Naser, A., & Lotfi, A. (2024). Gait anomaly detection with low cost and low resolution infrared sensor arrays. *IEEE Sensors Journal*. https://irep.ntu.ac.uk/id/eprint/52227
8. Bonetto, R., et al. (2019). Seq2Seq RNN based Gait Anomaly Detection from Smartphone Acquired Multimodal Motion Data. https://arxiv.org/abs/1911.08608
9. Estudio ORCATECH / ISAAC sobre la velocidad de marcha en casa antes de una caída. https://pmc.ncbi.nlm.nih.gov/articles/PMC7164533
10. Exposición de Proyectos POO 2025-1 y 2025-3, curso BMA15, FIEE-UNI. https://uni-poo.us-mia-1.linodeobjects.com/list.html
