# Documento de soporte - borrador

Este documento se completará durante las fases 4 y 5 del plan. La primera implementación ya deja separados el modelo físico, el ruido del instrumento, la calibración y la interfaz para que las ecuaciones documentadas coincidan con el código.

## 1. Contexto histórico

El experimento de Franck-Hertz puso a prueba la idea clásica de que un electrón puede transferir a un átomo cualquier cantidad continua de energía durante una colisión. La aparición de caídas periódicas en la corriente colectora mostró que los átomos absorben energía en cantidades discretas asociadas a estados excitados.

## 2. Modelo implementado

El motor asigna a cada electrón una energía inicial dispersa, calcula una media de colisiones según la densidad efectiva del gas y resta la energía de excitación por cada colisión inelástica. El potencial de frenado determina si la energía restante permite llegar al colector. La señal visible incluye fluctuaciones de conteo, piso térmico, resolución finita y saturación en el régimen de descarga.

## 3. Manual pendiente de completar

1. Seleccionar el gas.
2. Calibrar el cero.
3. Ajustar temperatura y potencial de frenado.
4. Ejecutar el barrido.
5. Medir varias separaciones entre extremos con los cursores.
6. Descargar los datos y estimar la incertidumbre.
7. Repetir en baja densidad y saturación para estudiar los límites.

## 4. Supuestos y límites

El modelo usa una presión efectiva parametrizada, una distribución simplificada de energía inicial y una sección eficaz efectiva. No pretende resolver la dinámica completa del plasma ni la geometría detallada de un tubo comercial. Los resultados son interpretables dentro del rango de voltajes, temperaturas y densidades definidos en `src/config.py`.

