# Imagen local (Z-Image-Turbo en OpenVINO)

Genera imágenes en este PC, sin internet ni créditos, con la tarjeta gráfica integrada (Intel Iris Xe) o el procesador. Instalado el 16-11-2026, antes de la «lista segura» del estudio; este LEEME se agregó el 21-11-2026.

## Usar
Desde esta carpeta, en PowerShell:

    venv\Scripts\python generar.py "<descripción en inglés>" --lado 512 --pasos 9 --semilla 7 --dispositivo GPU

- `--lado`: 512 para pruebas rápidas, 1024 para calidad (tarda bastante más).
- `--dispositivo`: `GPU` (gráfica integrada, usa precisión completa) o `CPU`.
- Cada imagen va a `salidas\prueba_<lado>_<n>.png` con un número nuevo: nunca pisa una anterior.
- Al final imprime una línea `RESULTADO` con el tiempo de carga, el de generación y la memoria usada.

## Detener
Ctrl + C en la ventana donde corre. No queda ningún servidor ni proceso abierto.

## Actualizar
No se actualiza solo. Las versiones están fijas en `requisitos_fijados.txt`. Para cambiar algo: propuesta, sí de Patricio y una carpeta nueva (`imagen_local_<fecha>`), sin tocar esta.

## Desinstalar
Mover la carpeta `imagen_local` a la Papelera, solo con un sí. Borrar también su fila en `licencias\registro.md` o marcarla como «retirado».

## Licencia y privacidad
- Modelo: Z-Image-Turbo de Tongyi-MAI, convertido por HelloSun (no oficial). La ficha de la conversión declara Apache-2.0. Antes de usar una imagen en un video publicado, falta leer la ficha original (ver `licencias\registro.md`).
- La telemetría de OpenVINO está apagada desde el 21-11-2026. Para comprobarlo: `venv\Scripts\opt_in_out.exe --opt_out` (no cambia nada si ya está apagada).

## Receta guardada (30-11-2026)
Se retiró del PC de Patricio el 30-11-2026 para liberar ~18 GB. En ese equipo (Intel Iris Xe) resultó demasiado lenta para el trabajo diario. En las pruebas del 16-11-2026, 512 px tardó 76 s más 2 min de carga con la gráfica, y 1024 px tardó 22 min con el procesador. A 1024 px con la gráfica falló, y usó entre 8 y 9 GB de memoria.

Esta carpeta guarda todo lo necesario para volver a instalarla: `generar.py`, `requisitos_fijados.txt` con las versiones exactas e `instalar.cmd`, que también descarga el modelo en la misma revisión. Lo pesado (el modelo y el `venv`) se vuelve a descargar al instalar.

- **Volver a instalar:** skill `instalar-estudio`, sección «Herramientas opcionales guardadas como receta». A mano: copiar esta carpeta a `%USERPROFILE%\EstudioPaltostaila\imagen_local\` y ejecutar `instalar.cmd` en una ventana visible. Prueba: `venv\Scripts\python generar.py "a red apple on a wooden table" --lado 512 --pasos 9 --semilla 7 --dispositivo CPU`.
- **Con NVIDIA:** funciona, pero no usa la tarjeta, porque OpenVINO está hecho para Intel. Para aprovechar la NVIDIA hay que adaptar la receta a la versión original del modelo. Eso es otra instalación y requiere propuesta y el sí de Patricio.
- **Licencia:** antes de usar una imagen en un video publicado, leer la ficha original de Tongyi-MAI/Z-Image-Turbo.
