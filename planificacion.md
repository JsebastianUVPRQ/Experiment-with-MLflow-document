# Plan de desarrollo - Simulador Franck-Hertz

## Estado de avance

- [x] Fase 0: alcance, variables, arquitectura inicial y estructura del repositorio.
- [x] Fase 1: primer motor físico con colisiones inelásticas, barrido reproducible y curva de corriente.
- [x] Fase 2: ruido de conteo, dispersión energética, baja densidad y saturación por descarga.
- [x] Fase 3: interfaz inicial, montaje visual, controles, cursores y exportación CSV.
- [ ] Fase 4: validación sistemática de parámetros y registro opcional en MLflow.
- [ ] Fase 5: documento final, revisión de fuentes, capturas y ensayo de sustentación.

La implementación inicial está en `app.py` y `src/`. Las casillas marcadas indican que existe una primera versión funcional; todavía requieren revisión científica, calibración de parámetros y refinamiento visual antes de la entrega final.

## 1. Propósito y criterio de éxito

Construir un simulador web interactivo del experimento de Franck-Hertz en un gas de mercurio o neón. El usuario deberá barrer el voltaje acelerador, ajustar el potencial de frenado y la temperatura del horno, observar la corriente colectora con ruido y **medir por sí mismo** la separación entre mínimos o máximos para inferir la energía de excitación atómica.

El producto estará listo cuando cumpla estos criterios:

- No muestre directamente la energía de excitación ni la constante final que el usuario debe deducir.
- Represente visualmente el tubo, los electrodos y el estado del montaje, con respuesta inmediata a los controles.
- Genere una curva de corriente físicamente coherente, con caídas periódicas asociadas a colisiones inelásticas.
- Incluya dificultades experimentales que modifiquen los datos de forma real: ruido térmico/estadístico, escasez de colisiones a baja temperatura y saturación por descarga a voltajes altos.
- Permita tomar, conservar y exportar mediciones para que el resultado se obtenga a partir de datos.
- Documente con precisión las ecuaciones, los supuestos y cómo cada dificultad se traduce al código.

## 2. Alcance científico del simulador

### 2.1 Fenómeno a reproducir

Electrones emitidos por un cátodo se aceleran dentro de un tubo con vapor atómico. Cuando su energía cinética alcanza una energía de excitación \(E_{exc}\), pueden sufrir una colisión inelástica, perder aproximadamente esa energía y dejar de llegar al colector si el potencial de frenado los detiene. Al aumentar el voltaje acelerador, el proceso se repite y produce mínimos y máximos aproximadamente periódicos en la corriente colectora.

### 2.2 Variables controladas por el usuario

| Control | Símbolo | Rango inicial sugerido | Efecto observable |
| --- | --- | --- | --- |
| Voltaje acelerador | \(V_a\) | 0 a 80 V | Desplaza el barrido de energía y revela la estructura periódica. |
| Voltaje de frenado | \(V_r\) | 0 a 10 V | Selecciona qué electrones tienen energía suficiente para alcanzar el colector. |
| Temperatura del horno | \(T\) | 80 a 220 °C para mercurio, ajustable según gas | Determina la presión/densidad del vapor y la probabilidad de colisión. |
| Tipo de gas | gas | Neón y/o mercurio | Cambia \(E_{exc}\), el potencial de contacto y parámetros de colisión. |
| Ganancia/escala del picoamperímetro | opcional | escala discreta | Afecta la legibilidad, no la física subyacente. |
| Tiempo de integración por punto | \(t_{int}\) | 0.1 a 5 s simulados | Reduce o aumenta la dispersión estadística. |

No se debe exponer al estudiante el valor exacto de \(E_{exc}\) durante la práctica. Ese valor quedará disponible para el docente o en una sección de verificación posterior a la medición.

### 2.3 Observables y herramientas de medición

- Picoamperímetro virtual: lectura instantánea de corriente con resolución finita.
- Gráfica \(I_c\) contra \(V_a\): puntos experimentales y curva conectada; sin marcar automáticamente mínimos ni su separación.
- Cursor doble o dos marcadores movibles: permite leer \(V_{a,1}\), \(V_{a,2}\) y calcular manualmente \(\Delta V\) a partir de la escala.
- Tabla de adquisición: conserva cada barrido con fecha/hora lógica, parámetros usados y puntos medidos.
- Exportación CSV: descarga los datos crudos de la sesión para un ajuste o gráfica externa.
- Indicadores cualitativos del estado del montaje: densidad de vapor insuficiente, régimen operativo, mala señal o posible descarga.

## 3. Modelo físico y matemático

### 3.1 Convenciones y parámetros

Definir una sola configuración de unidades antes de programar: voltios, electronvoltios, kelvin, pascales y amperios. Centralizar los parámetros en un archivo de configuración documentado.

Parámetros iniciales sugeridos:

- Mercurio: \(E_{exc} \approx 4.9\ \mathrm{eV}\).
- Neón: usar un valor coherente con la transición seleccionada y citar la fuente en el documento.
- Carga elemental: \(e\).
- Potencial de contacto efectivo: \(V_c\), calibrable y con incertidumbre.
- Longitud efectiva del tubo: \(L\).
- Sección eficaz inelástica efectiva: \(\sigma_{inel}(E)\).
- Corriente de emisión máxima: \(I_0\).

Los valores no deben presentarse como una reproducción metrológica exacta de un equipo comercial; se deben declarar como parámetros de un modelo didáctico calibrado para reproducir el régimen físico relevante.

### 3.2 Energía efectiva del electrón

Para cada punto de barrido, modelar la energía disponible mediante:

\[
E_e = e\,\max(0, V_a - V_c - V_r) + \varepsilon,
\]

donde \(\varepsilon\) representa la dispersión de energía inicial de los electrones. La distribución de \(\varepsilon\) puede aproximarse con una normal truncada o una distribución térmica simplificada. Documentar la elección y los parámetros usados.

### 3.3 Densidad de vapor y trayectoria libre media

Modelar la densidad atómica como:

\[
n(T) = \frac{P_{vap}(T)}{k_B T},
\qquad
\lambda(E,T) = \frac{1}{n(T)\sigma_{inel}(E)}.

Para \(P_{vap}(T)\), usar una expresión empírica documentada para el gas elegido o una parametrización didáctica monotónica con rango de validez explícito. La probabilidad de al menos una colisión en una región efectiva \(L\) será:

\[
P_{col} = 1 - \exp\left(-\frac{L}{\lambda}\right).
\]

Así se logra que, a temperatura demasiado baja, existan pocas colisiones y desaparezca la estructura periódica.

### 3.4 Pérdida inelástica y corriente colectora

La simulación puede implementar una de estas dos estrategias; seleccionar una y conservar la otra como prueba de referencia:

1. **Monte Carlo por electrones:** para cada valor de \(V_a\), simular un número de electrones; decidir sus colisiones según \(P_{col}\), descontar \(E_{exc}\) en cada colisión inelástica posible y contar los que superan el potencial de frenado.
2. **Modelo analítico suavizado:** representar la probabilidad de transmisión como una suma periódica de pérdidas de energía suavizadas por una gaussiana, con amplitud dependiente de \(T\).

La opción recomendada es Monte Carlo, porque hace explícito el origen estadístico del ruido. La corriente se obtiene de:

\[
I_c = I_0\,P_{trans}(V_a,V_r,T) + I_{fondo}.
\]

Verificar que los mínimos aparezcan cerca de múltiplos de \(E_{exc}/e\), corridos por \(V_c\) y ensanchados por la distribución energética y el potencial de frenado.

### 3.5 Dificultades experimentales obligatorias

| Efecto | Implementación | Evidencia visible |
| --- | --- | --- |
| Ruido estadístico | Conteo Monte Carlo finito o ruido de Poisson/Gaussiano dependiente de \(t_{int}\) e intensidad. | Los puntos fluctúan; integrar más tiempo estabiliza la curva. |
| Ruido térmico y dispersión energética | Ensanchar la distribución inicial y/o la probabilidad de excitación con \(T\). | Mínimos menos profundos y menor resolución. |
| Temperatura baja | Reducir \(n(T)\) y \(P_{col}\). | Curva casi monótona sin picos claros. |
| Temperatura excesiva o condiciones no ideales | Aumentar colisiones múltiples, fondo y ensanchamiento. | Picos lavados; medición poco confiable. |
| Calibración imperfecta | Incluir \(V_c\) y un pequeño offset de voltaje; permitir una rutina de cero. | El eje de voltaje medido puede desplazarse. |
| Saturación/descarga a alto voltaje | Definir umbral operacional; comprimir la lectura, añadir corriente de fondo creciente y alerta. | El instrumento deja de ser apto para estimar \(E_{exc}\). |
| Resolución instrumental | Cuantizar la lectura de corriente y el voltaje. | Limita la precisión de \(\Delta V\). |

## 4. Diseño de la experiencia de usuario

### 4.1 Distribución de pantalla

Dividir la interfaz en cuatro zonas sincronizadas:

1. **Montaje experimental:** tubo, cátodo, rejillas, colector y nube de vapor; mostrar de forma animada la intensidad relativa del haz y las colisiones.
2. **Panel de controles:** voltajes, temperatura, gas, integración y botón de calibración/restablecimiento.
3. **Instrumentación:** picoamperímetro, gráfica interactiva y cursores de lectura.
4. **Bitácora de datos:** tabla de puntos o barridos, notas del usuario y exportación CSV.

Los controles deben tener unidades, rangos, valor inicial seguro y texto contextual breve. Usar color además de texto para los estados de advertencia, de modo que la interfaz no dependa exclusivamente del color.

### 4.2 Flujo didáctico de una práctica

1. Seleccionar el gas y encender el horno.
2. Esperar la estabilización virtual o alcanzar el intervalo de temperatura operativo.
3. Ejecutar la calibración de cero sin aceleración y verificar el fondo.
4. Fijar un potencial de frenado razonable.
5. Barrer \(V_a\) en incrementos pequeños, adquiriendo y guardando puntos.
6. Repetir el barrido con mayor tiempo de integración si el ruido impide identificar extremos.
7. Usar los cursores para estimar separaciones de mínimos o máximos consecutivos.
8. Calcular \(E_{exc} \approx e\,\Delta V\), comparar varios intervalos y reportar incertidumbre.
9. Llevar deliberadamente el sistema a baja temperatura y a alto voltaje para reconocer la ruptura del régimen de medida.

## 5. Arquitectura técnica recomendada

### 5.1 Stack

- **Python 3.11+** para el motor y validaciones numéricas.
- **Streamlit** para una interfaz web rápida y fácil de ejecutar localmente.
- **Plotly** para gráfica interactiva, cursores, zoom y exportación.
- **NumPy** para simulación Monte Carlo y generación reproducible de ruido.
- **Pandas** para bitácoras y CSV.
- **Pytest** para pruebas del modelo.
- **MLflow** opcional pero recomendable para registrar ejecuciones de calibración, conjuntos de parámetros, métricas y figuras de validación; no debe formar parte de la experiencia del estudiante.

Si el equipo prefiere JavaScript, mantener el mismo contrato entre interfaz y motor: una función pura que reciba parámetros y devuelva puntos de corriente, estado operativo y metadatos de reproducibilidad.

### 5.2 Estructura inicial del repositorio

```text
.
├── app.py                         # Entrada de la interfaz
├── src/
│   ├── config.py                  # Rangos, constantes y presets de gases
│   ├── physics.py                 # Energía, vapor, colisiones y transmisión
│   ├── simulator.py               # Barrido y Monte Carlo
│   ├── noise.py                   # Ruido y resolución instrumental
│   ├── calibration.py             # Offset, cero y criterios operativos
│   ├── validation.py              # Métricas y casos físicos esperados
│   └── data_models.py             # Estructuras de parámetros y resultados
├── tests/
│   ├── test_physics.py
│   ├── test_noise.py
│   ├── test_simulator.py
│   └── test_validation.py
├── docs/
│   ├── soporte.md                 # Documento entregable
│   ├── fuentes.md                 # Referencias verificables
│   └── guion_sustentacion.md
├── data/                          # Datos experimentales simulados de ejemplo
├── assets/                        # Diagramas e iconos propios/licenciados
├── requirements.txt
├── README.md
└── planificacion.md
```

### 5.3 Contrato del motor de simulación

Implementar una función principal sin dependencia de la interfaz:

```python
simulate_sweep(params, voltage_points, seed) -> SimulationResult
```

Debe devolver como mínimo:

- `voltage_v`, `collector_current_a` y `measured_current_a`.
- `ideal_current_a`, solo para pruebas internas y no visible en modo estudiante.
- estado operativo por punto: `normal`, `low_density`, `high_noise` o `saturation`.
- semilla aleatoria, parámetros efectivos y metadatos para reproducibilidad.

## 6. Plan de trabajo por fases

### Fase 0 - Decisiones y fuentes (día 1)

- Confirmar si el simulador usará mercurio, neón o ambos; se recomienda comenzar con mercurio por su referencia didáctica de \(4.9\ \mathrm{eV}\).
- Recopilar fuentes para energía de excitación, presión de vapor y descripción histórica.
- Definir qué aproximaciones son didácticas y cuáles provienen de datos publicados.
- Elegir stack y crear entorno reproducible.
- Crear tablero de tareas y asignar responsables para física, interfaz, validación, documentación y presentación.

**Entregable:** alcance congelado, bibliografía inicial y configuración base del proyecto.

### Fase 1 - Motor físico ideal (días 2 a 3)

- Implementar constantes y presets de gas.
- Implementar voltaje efectivo, densidad de vapor, trayectoria libre media y probabilidad de colisión.
- Construir la primera versión Monte Carlo o analítica de \(I_c(V_a)\).
- Generar curvas sin ruido y verificar visualmente periodicidad, posición de mínimos y efecto de \(V_r\).
- Escribir pruebas que fallen si una curva no presenta la estructura esperada en el régimen nominal.

**Criterio de salida:** curva ideal con mínimos repetidos y coherentes con \(E_{exc}\).

### Fase 2 - Imperfecciones y límites (días 4 a 5)

- Añadir ruido dependiente de intensidad e integración.
- Añadir dispersión energética, resolución y offset de calibración.
- Programar los regímenes de baja densidad, exceso de presión/temperatura y saturación por alto voltaje.
- Definir mensajes de diagnóstico que describan el estado sin revelar la respuesta física.
- Crear una matriz de pruebas para verificar que cada dificultad tenga una consecuencia medible.

**Criterio de salida:** cada imperfección modifica datos y no es solo decorativa.

### Fase 3 - Interfaz y herramientas de medición (días 6 a 8)

- Crear el diagrama dinámico del tubo y los controles con validación de rangos.
- Conectar la gráfica, el picoamperímetro y la tabla de adquisición con el motor.
- Implementar barrido automático y modo punto a punto.
- Añadir cursores, zoom y exportación CSV; comprobar que el valor de \(E_{exc}\) no aparece automáticamente.
- Implementar reinicio de práctica y una semilla opcional para reproducir demostraciones.

**Criterio de salida:** una persona externa puede ejecutar la práctica y obtener una estimación desde datos crudos.

### Fase 4 - Calibración, validación y rendimiento (días 9 a 10)

- Definir presets: régimen nominal, gas poco denso, señal ruidosa y saturación.
- Comparar los mínimos de la simulación ideal con el valor configurado de \(E_{exc}/e\).
- Medir estabilidad frente a distintas semillas y tiempos de integración.
- Verificar que la interfaz responda fluidamente con el número elegido de electrones/puntos.
- Registrar experimentos de calibración y resultados en MLflow si se integra esa herramienta.

**Criterio de salida:** informe de validación con gráficas, parámetros y límites conocidos.

### Fase 5 - Documento, ensayo y entrega (días 11 a 14)

- Redactar el documento de soporte con las cuatro secciones exigidas.
- Documentar exactamente las ecuaciones implementadas, no solo las ecuaciones de libro.
- Añadir manual de usuario probado por una persona no desarrolladora.
- Preparar la demostración de la ruptura de supuestos: baja temperatura y alto voltaje/saturación.
- Ensayar la sustentación completa, asignar partes a cada integrante y practicar preguntas técnicas.
- Hacer una prueba de instalación desde cero y una revisión final contra la rúbrica.

**Criterio de salida:** entrega reproducible, documento completo, demo estable y presentación ensayada.

## 7. Validación científica y de producto

### 7.1 Casos de aceptación físicos

| Caso | Configuración | Resultado esperado |
| --- | --- | --- |
| Régimen nominal | Temperatura media, \(V_r\) moderado, integración suficiente | Mínimos o máximos repetibles; separación cercana a \(E_{exc}/e\). |
| Temperatura baja | Densidad de vapor baja | Pocas colisiones; pérdida de la estructura periódica. |
| Tiempo de integración corto | Ruido alto | Mayor dispersión y dificultad de lectura. |
| Tiempo de integración largo | Ruido reducido | Medición más estable, sin cambiar el valor medio físico. |
| Frenado elevado | \(V_r\) alto | Menor corriente y selección energética más marcada. |
| Alto voltaje | Por encima del umbral | Aviso de saturación/descarga; datos no válidos para inferencia. |
| Cambio de gas | Preset alternativo | Separación característica y condiciones operativas diferentes. |

### 7.2 Control de calidad

- Pruebas unitarias de las funciones de física y ruido.
- Pruebas de integración del barrido completo con semilla fija.
- Revisión de unidades y signos en todas las ecuaciones.
- Prueba manual en navegador o equipo objetivo.
- Verificación de accesibilidad: contraste, etiquetas, navegación por teclado cuando sea viable y controles legibles.
- Revisión por pares: una persona compara el código con el documento y otra ejecuta el manual sin ayuda.

## 8. Documento de soporte propuesto

1. **Portada y resumen.** Objetivo del simulador y resultado de aprendizaje.
2. **Contexto histórico.** Franck y Hertz; conflicto con la transferencia continua de energía clásica; evidencia de niveles de excitación discretos.
3. **Montaje y variables.** Tubo, electrones, vapor, voltajes y colector; incluir diagrama propio.
4. **Modelo físico-matemático.** Todas las ecuaciones de las secciones 3.2 a 3.4 y definición de parámetros.
5. **Modelo de incertidumbre e imperfecciones.** Cada efecto, fórmula, parámetro y consecuencia visual.
6. **Manual de usuario.** La práctica de nueve pasos de la sección 4.2, con capturas etiquetadas.
7. **Ejemplo de medición.** Barrido, lectura de dos o más separaciones, promedio, incertidumbre y comparación con referencia.
8. **Supuestos y límites de validez.** Colisiones independientes, distribución energética simplificada, homogeneidad del campo, parametrización del vapor, ausencia de química de plasma completa y validez limitada antes de la descarga.
9. **Conclusiones y referencias.** Separar fuentes históricas, físicas y técnicas.

## 9. Sustentación oral de 40 minutos

| Bloque | Tiempo | Evidencia que debe mostrarse |
| --- | ---: | --- |
| Historia y problema clásico | 7 min | Por qué la energía continua clásica no explica los mínimos periódicos. |
| Modelo programado | 12 min | Ecuaciones, parámetros, implementación de colisiones, ruido y calibración. |
| Demostración en vivo | 14 min | Calibrar, barrer, medir \(\Delta V\), estimar \(E_{exc}\), mostrar baja temperatura y saturación. |
| Discusión, límites y preguntas | 7 min | Supuestos, incertidumbre, decisiones de diseño y defensa técnica. |

Cada integrante debe poder explicar tanto su parte como el flujo completo de datos: control de entrada -> modelo físico -> señal ruidosa -> medición -> inferencia.

## 10. Riesgos y mitigaciones

| Riesgo | Impacto | Mitigación |
| --- | --- | --- |
| Curva atractiva pero sin física trazable | Alto | Mantener el motor separado, probar ecuaciones y documentar parámetros. |
| Ruido puramente decorativo | Alto | Hacer que afecte datos, precisión y decisión experimental. |
| Resultado mostrado automáticamente | Alto | Mostrar solo observables primarios; usar cursores y tabla de medición. |
| Monte Carlo lento | Medio | Vectorizar con NumPy, limitar muestras adaptativamente y almacenar resultados de parámetros sin cambios. |
| Parámetros sin respaldo | Alto | Registrar fuentes, aproximaciones y rangos de validez desde el primer día. |
| Demo inestable | Alto | Preparar presets deterministas y una prueba de humo antes de presentar. |
| Documento desconectado del código | Alto | Incluir revisión cruzada de fórmulas, parámetros y nombres de controles. |

## 11. Lista final contra la rúbrica

- [ ] El fenómeno Franck-Hertz y las dificultades experimentales son físicamente defendibles.
- [ ] Los controles afectan el montaje y las mediciones de manera visible y coherente.
- [ ] El usuario mide la separación entre extremos; el simulador no entrega la energía final.
- [ ] La interfaz muestra un montaje dinámico, una gráfica clara y herramientas de lectura.
- [ ] Se pueden exportar datos crudos.
- [ ] El documento incluye historia, ecuaciones implementadas, manual y límites de validez.
- [ ] La demostración presenta calibración, adquisición, inferencia y ruptura del régimen.
- [ ] Todos los integrantes conocen la física, los parámetros y el código.
- [ ] La aplicación se instala y ejecuta con instrucciones reproducibles.
