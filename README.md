# Estudio Paltostaila

Herramientas para crear, revisar y publicar videos con Claude.

- **arquitecto-de-video**: el estudio que hace los videos (investigación, guion, imágenes, clips, voz, subtítulos, sala de edición, evaluador, juez y paquete para YouTube, TikTok e Instagram). Detalle en [plugins/arquitecto-de-video/README.md](plugins/arquitecto-de-video/README.md).
- **gerente-de-canales**: el que publica y sigue los canales (calendario, aprobación, subida a YouTube, TikTok e Instagram, métricas). Detalle en [plugins/gerente-de-canales/README.md](plugins/gerente-de-canales/README.md).

## Instalar en la app de Claude (escritorio)

1. Abre **Plugins** en la barra lateral. Hasta el 30-11-2026 se llamaba **Customize → Plugins**.
2. En **Personal plugins**, aprieta **+** → **Add marketplace** → **Add from a repository**.
3. Escribe `paltovc/estudio-paltostaila` y confirma.
4. Instala **arquitecto-de-video** y **gerente-de-canales**.
5. En una conversación con tu computador vinculado escribe: **instala el estudio**.

## Actualizar

Primero se actualiza el plugin y después el motor. Cómo se actualiza el plugin depende de cómo se instaló.

**Si lo instalaste desde este repositorio** (tienda `estudio-paltostaila`): abre **Plugins** en la barra lateral (antes se llamaba **Customize**) y, en la tienda `estudio-paltostaila`, aprieta **Update**.

**Si lo subiste como archivo** (la página del plugin dice «By you»):
1. En una conversación, pídele a Claude el plugin nuevo, por ejemplo: «mándame el plugin del arquitecto para instalarlo». Claude lo arma desde este repositorio y te lo deja en el chat como una tarjeta.
2. Aprieta el botón de la tarjeta para instalarlo. El menú ··· de la página del plugin no sirve para esto, porque no tiene opción para subir una versión nueva.

**En los dos casos:**
1. En una conversación con tu computador vinculado, escribe: **actualiza el motor**.
2. Para comprobar, mira **Version** en la página del plugin o pregunta: **¿qué versión del arquitecto y del gerente tengo?**

## Claude Code (terminal)

```
/plugin marketplace add paltovc/estudio-paltostaila
/plugin install arquitecto-de-video@estudio-paltostaila
/plugin install gerente-de-canales@estudio-paltostaila
```
Actualizar: `/plugin marketplace update estudio-paltostaila`.

Las claves (YouTube, Metricool) no vienen en este repositorio: cada persona guarda las suyas en `EstudioPaltostaila\claves\` de su propio computador.

Licencia MIT.
