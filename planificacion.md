# Desarrollo del simulador Franck-Hertz en 3D

## Objetivo

Crear un laboratorio web interactivo donde se observe en tres dimensiones el tubo de Franck-Hertz y se midan las caídas periódicas de corriente al variar el voltaje acelerador. La experiencia debe dejar que el usuario infiera la energía de excitación usando medidas de los datos, con ruido e imperfecciones visibles.

## Requisitos funcionales

- Montaje 3D orbitable y ampliable: tubo de vidrio en corte transparente, cátodo emisor, rejilla aceleradora, colector, vapor atómico y trayectorias electrónicas.
- La cámara 3D debe responder a la selección del gas, temperatura, potencial de frenado, voltaje instantáneo y fase de avance del haz.
- Gráfica de corriente colectora frente a voltaje acelerador, adquisición por puntos, barras de incertidumbre y lectura de valores por hover.
- Calibración de cero antes de adquirir, barrido automático pausable y modo de lectura manual punto a punto.
- Lecturas manuales con dos cursores/voltajes y diferencia calculada; no mostrar automáticamente la energía de excitación configurada.
- Cursores mediante selección de puntos ya medidos; solo aceptar la diferencia cuando ambos seleccionados sean mínimos locales.
- Tabla exportable CSV con datos medidos y estado instrumental.
- Corriente medida en pA con corriente de emisión de referencia, offset de cero y resolución declarados; ruido de disparo, ruido del electrómetro e incertidumbre numérica Monte Carlo separados.
- Botón para repetir el último voltaje y estimar la desviación estándar desde lecturas repetidas.
- Controles para gas, temperatura, voltaje de frenado, límite y paso del barrido, integración, número de muestras Monte Carlo por segundo, ruido y semilla reproducible.
- Estados observables: régimen nominal, densidad baja/alta, ruido excesivo y descarga/saturación.

## Requisitos físicos

1. Energía adquirida aproximada: `E = max(Va - Vcontacto + dispersión, 0)` en eV.
2. Umbral de excitación: mercurio 4.90 eV; neón 18.60 eV en el modelo didáctico. Documentar los valores y sus fuentes antes de la entrega final.
3. Para Hg, la presión de vapor usa `log10(p[Torr]) = -3332.7/T + 10.5457 - 0.848 log10(T)`; `n = p/(kBT)` y `lambda = 1/(sqrt(2) pi n r^2)`. El Ne se representa como gas sellado ideal a volumen fijo.
4. Las distancias de vuelo libre son exponenciales, `s = -lambda ln(U)`. En el campo uniforme, `E(x) = E0 + (Va - Vcontacto)x/L - Nexc Eexc`; al superar el primer umbral se sortea una excitación inelástica y se resta `Eexc`.
5. La probabilidad de transmisión estima la corriente media `I = Ifondo + Iemision Ptrans`, con `Iemision = 500 pA` didácticos. La lectura incluye ruido de disparo Poisson `sigma_shot = sqrt(e I/t)`, ruido del electrómetro `sigma_instr = 0.8 pA * escala / sqrt(t)` y cuantización de 0.1 pA. Se calibran cinco lecturas de cero.
6. La incertidumbre Monte Carlo `sigma_MC = Iemision sqrt(Ptrans(1-Ptrans)/N)` es incertidumbre numérica, separada de los ruidos físicos del instrumento. `N` crece con el tiempo de integración. Repeticiones en el mismo voltaje permiten estimar la desviación estándar de lecturas adquiridas.
7. La probabilidad de excitación condicional por colisión es una función suave didáctica del cociente `E/Eexc`; no representa una sección eficaz experimental tabulada. La corriente es de escala física (pA), aunque algunos parámetros instrumentales se eligen con fines pedagógicos.
8. Por encima del umbral de descarga la lectura entra en saturación y deja de ser válida para inferir la separación de niveles.

## Diseño tridimensional

- Eje X: dirección del haz; eje Y/Z: sección transversal del tubo.
- Envolvente cilíndrica de vidrio translúcido para mantener los electrodos visibles.
- Cátodo como placa emisora al extremo izquierdo; rejilla de alambres perpendicular al haz; colector al extremo derecho.
- Átomos como puntos distribuidos en el volumen gaseoso. La abundancia visual responde a la temperatura, sin presentarse como conteo cuantitativo de partículas reales.
- Haz como trayectoria Monte Carlo de un electrón real del mismo conjunto que determina la corriente. Los marcadores rosados coinciden con las colisiones excitantes de esa trayectoria.
- Orbitación, zoom y hover mediante la cámara Plotly. Mantener etiquetas y unidades visibles.
- Código 3D en funciones separadas del cálculo de la curva para facilitar evolución y rendimiento.

## Fases de trabajo

### Fase 0 - Alcance y base reproducible

- Confirmar mercurio como configuración inicial y dejar neón como alternativa.
- Mantener parámetros y unidades centralizados.
- Preparar dependencias y una instrucción de arranque local.

### Fase 1 - Motor físico

- Implementar dispersión de energía, oportunidades de colisión, pérdidas inelásticas y transmisión frente al potencial de frenado.
- Generar barridos deterministas con semilla y añadir ruido dependiente del tiempo de integración.
- Hacer que densidad baja borre los mínimos y que la descarga marque los datos afectados.

### Fase 2 - Montaje 3D

- Modelar cilindro de vidrio, electrodos, nube de átomos y múltiples trayectorias electrónicas.
- Sincronizar voltaje, temperatura, gas y fase del haz con la escena.
- Añadir leyenda, etiquetas, cámara inicial y orbitación/zoom.

### Fase 3 - Instrumentación y práctica

- Conectar controles, gráfica, incertidumbre, cursor de voltaje y tabla de adquisición.
- Guardar lecturas en el estado de sesión, bloquear barridos con parámetros mezclados y ocultar la curva ideal del modo estudiante.
- Implementar exportación CSV y restablecimiento/reproducibilidad.
- Guiar la secuencia de calibración, barrido, medición de intervalos y prueba de los límites.

### Fase 4 - Validación

- Confirmar que los mínimos nominales tengan separación próxima al voltaje equivalente a la energía de excitación.
- Separar ruido de disparo, ruido de instrumento e incertidumbre numérica Monte Carlo en la interfaz y en los datos exportados.
- Comparar régimen nominal con baja temperatura, alta temperatura, alto ruido y saturación.
- Revisar que el tiempo de integración cambie la dispersión, no el valor promedio.
- Revisar escala, legibilidad, cámara y rendimiento de la escena 3D.

### Fase 5 - Entregables

- Documento de soporte: contexto histórico, montaje, ecuaciones implementadas, perturbaciones, manual y límites de validez.
- Manual paso a paso para operar el modelo 3D y medir los mínimos.
- Guion de sustentación de 40 minutos con demostración en vivo y ruptura deliberada de supuestos.
- Revisión final contra los lineamientos y la rúbrica del curso.

## Criterios de aceptación

- El usuario puede orbitar y acercar la vista 3D y reconocer los cuatro elementos principales del tubo.
- Cambiar voltaje y temperatura altera las trayectorias/colisiones y la curva según el modelo.
- El barrido presenta oscilaciones periódicas en condiciones nominales y las pierde cuando hay pocas colisiones.
- Los datos tienen ruido reproducible y exportable.
- La inferencia de la energía se realiza a partir de intervalos medidos por el usuario.
- El simulador identifica saturación y no presenta esos puntos como mediciones válidas.
