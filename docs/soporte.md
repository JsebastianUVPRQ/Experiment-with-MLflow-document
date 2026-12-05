# Modelo de medición y transporte de electrones

## Corriente del picoamperímetro

La corriente de referencia del cátodo se fija en `I_emision = 500 pA` para esta simulación didáctica. No se atribuye a un picoamperímetro comercial específico. La corriente media se estima mediante la fracción transmitida por el conjunto de trayectorias Monte Carlo:

`I_media = I_fondo + I_emision * P_trans`, con `I_fondo = 0.8 pA`.

La lectura bruta contiene ruido de disparo de conteo Poisson y ruido instrumental gaussiano:

`sigma_disparo = sqrt(e * I_media / t_int)`

`sigma_electrometro = 0.8 pA * escala_ruido / sqrt(t_int / 1 s)`

`sigma_instrumental = sqrt(sigma_disparo^2 + sigma_electrometro^2)`

La lectura se cuantiza a pasos de `0.1 pA`. Al calibrar, se promedian cinco lecturas con el acelerador en `0 V`; ese promedio se resta a las lecturas posteriores. El factor `0.8 pA/sqrt(Hz)` es un parámetro didáctico del modelo, no una ficha técnica de un instrumento particular. Al aumentar el tiempo de integración, los dos términos de ruido disminuyen aproximadamente como `1/sqrt(t_int)`.

La incertidumbre numérica de una probabilidad de transmisión calculada con `N` trayectorias es:

`sigma_MC = I_emision * sqrt(P_trans * (1 - P_trans) / N)`.

Se informa por separado de la incertidumbre instrumental porque describe el error de muestreo del algoritmo y no un ruido físico del picoamperímetro. El número de trayectorias crece con el tiempo de integración. Las lecturas repetidas en un mismo voltaje permiten estimar la desviación estándar experimental de la serie adquirida.

## Colisiones y trayectoria 3D

Para mercurio, el programa calcula la presión de vapor con la relación experimental publicada en el manual de laboratorio de Indiana University:

`log10(p[Torr]) = -3332.7/T + 10.5457 - 0.848 log10(T)`.

La densidad numérica es `n = p/(k_B T)`. El camino libre medio usa el modelo de esferas duras:

`lambda = 1 / (sqrt(2) * pi * n * r^2)`, con `r_Hg = 1.5e-10 m`.

Cada vuelo libre se sortea de una distribución exponencial `s = -lambda ln(U)`, con `U` uniforme en `(0,1)`. En el espacio acelerador de longitud de modelo `L = 0.010 m`, la energía antes de una colisión se calcula como:

`E(x) = E0 + (Va - Vcontacto) * x/L - Nexc * Eexc`.

Si `E(x) >= Eexc`, se sortea una colisión excitante mediante la probabilidad condicional suave `Pexc = 0.34 exp(-((E/Eexc - 1.22)/0.72)^2)`. Esta forma reproduce de manera didáctica que la probabilidad de excitación depende de la energía incidente; no pretende ser una sección eficaz experimental tabulada. Una excitación resta `Eexc` de la energía del electrón. Los electrones que llegan al extremo con energía residual menor al potencial de frenado no alcanzan el colector.

La trayectoria resaltada en 3D es el primer electrón de la misma población aleatoria que estima `P_trans`. Los puntos rosados señalan exactamente sus colisiones excitantes y el color final indica si alcanzaría el colector. Para el mercurio, el gas se considera en equilibrio con vapor saturado. Para neón se utiliza una aproximación de gas sellado ideal con densidad numérica constante al variar la temperatura.

## Reproducibilidad y límites

- La semilla controla la muestra Monte Carlo y el ruido de la lectura.
- La temperatura del mercurio modifica la presión, densidad y camino libre medio; por eso cambia la distribución espacial de eventos.
- La interacción de excitación es un único canal didáctico con `Eexc = 4.90 eV`; no se modelan estados excitados adicionales.
- Las colisiones elásticas cambian el lugar de los vuelos, pero no restan energía. No se modelan ionización, carga espacial, geometría exacta de rejillas ni campos no uniformes.
- La escena 3D es esquemática y no está a escala. El eje de transporte del motor mide 1 cm; la longitud gráfica se amplía para que los electrodos sean legibles.
- Por encima del umbral configurado de descarga, la corriente se satura artificialmente para representar un régimen donde la inferencia ya no es válida.
- La presión del neón, la corriente emitida, el ruido del electrómetro, el potencial de contacto y la función de excitación son parámetros de simulación; deben sustituirse por datos del equipo si se dispone de una ficha concreta.

## Fuentes

1. Indiana University, Department of Physics, [Laboratory #12: Franck-Hertz Experiment: Electron Spectroscopy](https://www.d.umn.edu/~jmaps/phys5061/labs/projects/fh/IU_fh.pdf), ecuación de presión de vapor del Hg, camino libre medio y operación del tubo.
2. S. D. Morrison y N. Lachenmyer, [A Study of Inelastic Electronic Collisions in Mercury Gas](https://metal.elte.hu/~groma/modern_fiz_labor/franck_hertz_doc/franck-hertz-MIT_paper.pdf), modelo de choques, dependencia de la trayectoria libre media con la temperatura y análisis de la corriente.
3. W. L. Borst, [Production of Metastable Mercury Atoms by Electron Impact](https://doi.org/10.1103/PhysRev.181.257), medición de secciones eficaces de excitación de Hg en función de la energía.
