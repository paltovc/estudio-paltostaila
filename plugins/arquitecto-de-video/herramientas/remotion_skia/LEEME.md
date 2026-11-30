# Remotion con Skia (efectos píxel a píxel)

Carpeta aparte de `EstudioPaltostaila\remotion` para que las dependencias de Skia no rompan el Remotion principal.

## Qué hay
- Remotion 4.0.542 (núcleo, CLI, renderer, bundler) y `@remotion/skia` 4.0.542.
- `@shopify/react-native-skia` 2.14.0 (MIT), que usa `canvaskit-wasm` 0.41.0 (BSD-3-Clause, el Skia de Google en WebAssembly).
- `react-native-web` 0.21.4 (MIT): reemplaza a React Native en el navegador (alias en `remotion.config.ts`).
- Pesa ~1,3 GB: el paquete de Skia trae binarios para Android, iOS, tvOS y macOS que aquí no se usan, pero vienen como dependencias obligatorias.

## Reglas (las mismas del Remotion principal)
- Versiones fijas; no pasar a Remotion 5.0 sin revisar la licencia. Licencias copiadas en `licencia\`.
- No pisa renders, sin metadatos, yuv420p bt709; todo render pasa por `estudio.py metadatos` y `formato`.
- Animar solo con `useCurrentFrame()`; los shaders reciben el tiempo como `t = frame / fps`.
- `src\index.ts` carga Skia (`LoadSkia`) antes de registrar las composiciones.
- `npx tsc --noEmit` muestra 4 errores dentro del código de Skia (pide tipos de React Native): son de la librería, no del estudio; el render funciona.
- El PC tiene `NODE_ENV=production`: para instalar herramientas de desarrollo usar `npm install --include=dev`.

## Uso
- Render: `npx remotion render src/index.ts PruebaSkia salida\<nombre_nuevo>.mp4` (con .cmd y log; ~35 s por 5 s de video).
- Prueba hecha el 09-11-2026: `salida\skia_1.mp4` y `skia_vertical_1.mp4`, limpias.

## Receta guardada (30-11-2026)
Se retiró del PC de Patricio el 30-11-2026 para liberar ~1,6 GB. Solo se usó en la prueba del 09-11-2026 y no llegó a ningún video. El motor ya hace los efectos de VHS, grano, brillo y looks, y `remotion\` cubre los gráficos animados.

Esta carpeta guarda `package.json` y `package-lock.json` con las versiones exactas, además del código de prueba, las licencias e `instalar.cmd`. Los paquetes de npm se vuelven a descargar al instalar.

- **Volver a instalar:** skill `instalar-estudio`, sección «Herramientas opcionales guardadas como receta». A mano: copiar esta carpeta a `%USERPROFILE%\EstudioPaltostaila\remotion_skia\` y ejecutar `instalar.cmd` en una ventana visible. Funciona en cualquier PC con Node, no depende de la tarjeta gráfica.
- **Prueba:** `npx remotion render src/index.ts PruebaSkia salida\prueba_1.mp4`.
