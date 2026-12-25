# Cortes verticales 9:16 (TikTok, Shorts, Reels) desde el video ya armado.
# En proyecto.json: "vertical": [{"nombre": "Short_Creencia1", "desde": "frase inicial", "hasta": "frase donde termina",
#                                 "chico": "CREENCIA 1", "titulo": "¿Invertir es solo\\Npara ricos?"}]
#   python vertical.py "C:\ruta\video"
# 0.16.6: con "vertical_cierre" (o "cierre" en un corte) agrega solo la tarjeta final: ver cierre.py.
import sys
from estudio import Proyecto, FFMPEG, run, exigir_armado_al_dia, exigir_clips_al_dia, palabras, tramo_vertical, cues, ts, slug, entregar, parcial_de, apartar_anterior, es_resto
import cierre
import vivo
try:
    from estudio import SIN_METADATOS          # T1: las entregas salen sin GPS, celular ni fecha del original
except Exception:
    SIN_METADATOS = ["-map_metadata", "-1", "-map_chapters", "-1"]
try:
    from estudio import SIN_LISTAS             # 0.15: entregas sin listas de edición (edts/elst)
except Exception:
    SIN_LISTAS = ["-use_editlist", "0"]

pr = Proyecto()
F = pr["subtitulos"]["fuente"]
CAB = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,{F},66,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,8,70,70,1330,1
Style: Titulo,{F},92,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,8,60,60,330,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


class MapaVertical:
    """(0.15, opción B) Lo que no hay que tapar tal como queda en el Short 9:16: toma las caras, cabezas y texto del video
    armado (caras.Mapa) y los lleva al cuadro de 1080x1920 según el modo del corte: "marco" (video completo al centro),
    "recorte" (franja fija) o "seguir" (franja que sigue al sujeto; `puntos` = [(segundo desde el inicio, centro)])."""

    def __init__(self, video, modo, t0, cx=0.5, puntos=None, con_texto=True):
        import caras
        self.base = caras.Mapa(video, pr.ancho, pr.alto, con_texto)
        self.modo, self.t0, self.cx, self.puntos = modo, t0, cx, puntos or []

    def _centro(self, t):
        if self.modo != "seguir" or not self.puntos:
            return self.cx
        r, pts = t - self.t0, self.puntos
        if r <= pts[0][0]:
            return pts[0][1]
        for (ta, ca), (tb, cb) in zip(pts, pts[1:]):
            if r < tb:
                return ca + (cb - ca) * (r - ta) / max(tb - ta, 0.01)
        return pts[-1][1]

    def _llevar(self, r, t):
        x0, y0, x1, y1 = r
        if self.modo in ("recorte", "seguir"):
            s = 1920 / pr.alto
            ox = max(0, min(pr.ancho * s - 1080, pr.ancho * s * self._centro(t) - 540))
            x0, y0, x1, y1 = x0 * s - ox, y0 * s, x1 * s - ox, y1 * s
        else:
            s = 1080 / pr.ancho
            oy = (1920 - pr.alto * s) / 2
            x0, y0, x1, y1 = x0 * s, y0 * s + oy, x1 * s, y1 * s + oy
        x0, x1 = max(0, x0), min(1080, x1)
        return (x0, y0, x1, y1) if x1 - x0 > 4 and y1 - y0 > 4 else None      # lo que quedó fuera del recorte no cuenta

    def regiones(self, a, b, maximo=8):
        n = max(1, min(maximo, int(b - a) + 1))
        tiempos = [a + 0.25 + (b - a - 0.5) * i / max(1, n - 1) for i in range(n)] if b - a > 1 else [(a + b) / 2]
        out = []
        for t in tiempos:
            for r, p, tipo in self.base.en(t):
                c = self._llevar(r, t)
                if c:
                    out.append((c, p / len(tiempos), tipo))
        return out


def seguir(video, t0, dur, ancho_fuente, puntos=None):
    """Reencuadre automático (como Auto Reframe de CapCut): dónde está el sujeto en cada segundo.
    Usa la cara si OpenCV está instalado; si no, lo que más se mueve y tiene más detalle. Devuelve la expresión de x
    para el crop de 1080 px sobre el video escalado a 1920 de alto, suavizada para que la cámara no salte."""
    import subprocess
    w, h = 480, 270
    r = subprocess.run([FFMPEG, "-v", "error", "-ss", f"{t0:.3f}", "-t", f"{dur:.3f}", "-i", str(video), "-vf",
                        f"fps=2,scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True)
    datos = r.stdout
    n = len(datos) // (w * h)
    try:
        import cv2, numpy as np
        caras = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        if caras.empty():
            raise RuntimeError("sin el archivo de caras")
    except Exception:
        cv2 = np = caras = None
    centros, previo = [], None
    for k in range(n):
        cuadro = datos[k * w * h:(k + 1) * w * h]
        cx = None
        if cv2 is not None:
            g = np.frombuffer(cuadro, dtype=np.uint8).reshape(h, w)
            enc = caras.detectMultiScale(g, 1.1, 5, minSize=(20, 20))
            if len(enc):
                x, y, fw, fh = max(enc, key=lambda e: e[2] * e[3])
                cx = (x + fw / 2) / w
        if cx is None:     # sin cara: columnas con más movimiento y detalle
            col = [0.0] * w
            for y in range(0, h, 3):
                fila = cuadro[y * w:(y + 1) * w]
                ant = previo[y * w:(y + 1) * w] if previo else None
                for x in range(1, w - 1, 2):
                    v = abs(fila[x + 1] - fila[x - 1]) + (abs(fila[x] - ant[x]) * 2 if ant else 0)
                    col[x] += v
            tot = sum(col)
            cx = sum(i * c for i, c in enumerate(col)) / tot / w if tot else 0.5
        centros.append(cx)
        previo = cuadro
    if not centros:
        return "(iw-1080)/2"
    # suavizar: mediana de 5 y luego promedio móvil de 5 (la "cámara" se desliza, no salta)
    med = [sorted(centros[max(0, i - 2):i + 3])[len(centros[max(0, i - 2):i + 3]) // 2] for i in range(len(centros))]
    suave = [sum(med[max(0, i - 2):i + 3]) / len(med[max(0, i - 2):i + 3]) for i in range(len(med))]
    pts, ultimo = [], None
    for i, c in enumerate(suave):            # puntos clave: cada 0,5 s, solo cuando cambia de verdad o cada 4 s
        t = i / 2
        if ultimo is None or abs(c - ultimo[1]) > 0.03 or t - ultimo[0] >= 4 or i == len(suave) - 1:
            pts.append((t, c)); ultimo = (t, c)
    if puntos is not None:               # 0.15: quien llama puede pedir los puntos (para saber dónde queda cada cara)
        puntos.extend(pts)
    X = lambda c: f"max(0,min(iw-1080,iw*{c:.4f}-540))"
    expr = X(pts[-1][1])
    for (ta, ca), (tb, cb) in reversed(list(zip(pts, pts[1:]))):
        expr = f"if(lt(t,{tb:.2f}),max(0,min(iw-1080,iw*({ca:.4f}+({cb - ca:.4f})*(t-{ta:.2f})/{max(tb - ta, 0.01):.2f})-540)),{expr})"
    print(f"  reencuadre: {len(pts)} puntos ({'caras' if cv2 is not None else 'movimiento'}), sujeto entre "
          f"{min(suave):.2f} y {max(suave):.2f} del ancho", flush=True)
    return expr


def corte(segs, pals, v):
    c_cierre = cierre.config_cierre(pr, v)      # si falta la voz del cierre se sabe antes de renderizar
    t0, t1 = tramo_vertical(pr, pals, v)
    dur = t1 - t0
    total = dur + (cierre.dura_tarjeta(pr, c_cierre) if c_cierre else 0)
    if total > 180:         # 0.16.6: contando la tarjeta final, y antes de renderizar
        sys.exit(f"{v['nombre']}: dura {total:.0f} s{' con el cierre' if c_cierre else ''}; un Short de YouTube puede durar como maximo 3 minutos")
    if not 15 <= dur <= 180:
        print(f"AVISO {v['nombre']}: dura {dur:.1f} s (lo ideal para vertical es 45-90 s)")
    viva = vivo.Vivo(pr, pals, 1080, 1920, vertical=True) if vivo.activo(pr) else None
    lineas = [vivo.insertar(CAB, viva.estilos()) if viva else CAB]
    if v.get("titulo"):
        lineas.append(f"Dialogue: 1,{ts(0)},{ts(dur)},Titulo,,0,0,0,,{{\\fs52\\c&H6AD15B&}}{v.get('chico', '')}\\N{{\\fs92\\c&HFFFFFF&}}{v['titulo']}\n")
    if viva and pr["subtitulos"].get("estilo") == "vivo":
        lineas += [l + "\n" for l in viva.subtitulos(t0, t1)]
    else:
        for a, b, txt in cues(segs, 60):
            if b > t0 and a < t1:
                lineas.append(f"Dialogue: 0,{ts(max(a - t0, 0))},{ts(min(b, t1) - t0)},Sub,,0,0,0,,{txt}\n")
    x_seguir = None
    if viva and v.get("elementos", True):
        # 0.15 (opción B): los elementos esquivan caras, cabezas y texto en el 9:16 y se ocultan si no hay lugar libre.
        # Se enciende con "vertical_esquivar_caras": true en proyecto.json o "esquivar_caras": true en el corte.
        sub = pr["subtitulos"]
        esquivar = v.get("esquivar_caras", pr.cfg.get("vertical_esquivar_caras", False)) and sub.get("evitar_caras", True)
        solo = pr.salida / "tmp" / "solo_video.mp4"
        if esquivar and pr.cfg.get("elementos") and solo.exists():
            puntos = []
            if v.get("modo") == "seguir":
                x_seguir = seguir(solo, t0, dur, None, puntos)
            viva.usar_mapa(solo, mapa=MapaVertical(solo, v.get("modo", "marco"), t0, float(v.get("centro_x", 0.5)), puntos,
                                                   sub.get("evitar_texto", True)))
            viva.ocultar_si_tapa = True
        lineas += [l + "\n" for l in viva.elementos(t0, t1)]
        if viva.mapa is not None:
            rep = [f"{a:7.1f} s  {str(tipo):14s} {p0} -> {p1}  (tapaba {c0}, ahora {c1})" for a, tipo, p0, p1, c0, c1 in viva.movidos]
            rep.insert(0, f"# {pr.base_nombre} · Short {v['nombre']} · segundo del video largo · tipo · de -> a · «oculto» = no había lugar libre de caras")
            (pr.tmp / f"capa_viva_lugares_{slug(v['nombre'])}.txt").write_text("\n".join(rep) + "\n", encoding="utf-8")
            print(f"  capa viva 9:16: {sum(1 for m in viva.movidos if 'ocult' in str(m[1]))} elementos ocultos y "
                  f"{sum(1 for m in viva.movidos if 'ocult' not in str(m[1]))} corridos para no tapar caras "
                  f"(tmp/capa_viva_lugares_{slug(v['nombre'])}.txt)", flush=True)
    ass = f"tmp/vertical_{v['nombre']}.ass"
    (pr.salida / ass).write_text("".join(lineas), encoding="utf-8-sig")
    if v.get("modo") == "seguir":    # pantalla completa y el recorte sigue al sujeto
        x = x_seguir or seguir(pr.salida / "tmp" / "solo_video.mp4", t0, dur, None)
        vf = (f"[0:v]scale=-2:1920,crop=1080:1920:x='{x}':y=0,"
              f"ass={ass},fade=t=in:d=0.3,fade=t=out:st={dur - 0.6:.3f}:d=0.6,scale=out_range=tv,format=yuv420p[v]")
    elif v.get("modo") == "recorte":   # pantalla completa: recorta del 16:9 una franja vertical (cuidado con personajes en los bordes)
        cx = float(v.get("centro_x", 0.5))
        vf = (f"[0:v]scale=-2:1920,crop=1080:1920:x='max(0,min(iw-1080,iw*{cx}-540))':y=0,"
              f"ass={ass},fade=t=in:d=0.3,fade=t=out:st={dur - 0.6:.3f}:d=0.6,scale=out_range=tv,format=yuv420p[v]")
    else:   # marco: el video completo al centro sobre una copia desenfocada (no corta nada)
        vf = ("[0:v]split[a][b];[a]scale=-2:1920,crop=1080:1920,boxblur=30:2,eq=brightness=-0.18[fondo];"
              "[b]scale=1080:-2[frente];[fondo][frente]overlay=0:(H-h)/2,"
              f"ass={ass},fade=t=in:d=0.3,fade=t=out:st={dur - 0.6:.3f}:d=0.6,scale=out_range=tv,format=yuv420p[v]")
    nombre = f"{pr.base_nombre}_{slug(v['nombre'])}_9x16.mp4"
    parcial = parcial_de(pr.salida / nombre).name      # el Short anterior no se pisa: queda como *_anterior-<fecha>
    run([FFMPEG, "-v", "error", "-y", "-ss", f"{t0:.3f}", "-t", f"{dur:.3f}", "-i", "tmp/solo_video.mp4",
         "-ss", f"{t0:.3f}", "-t", f"{dur:.3f}", "-i", "tmp/narracion.m4a", "-filter_complex", vf,
         "-map", "[v]", "-map", "1:a", "-af", f"afade=t=in:d=0.2,afade=t=out:st={dur - 0.6:.3f}:d=0.6",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-color_range", "tv", "-r", str(pr.fps),
         "-c:a", "aac", "-b:a", "192k", "-t", f"{dur:.3f}", "-shortest", *SIN_METADATOS, *SIN_LISTAS, "-movflags", "+faststart", parcial], cwd=pr.salida)
    entregar(pr.salida / parcial, pr.salida / nombre)
    for q in pr.salida.glob(f"{nombre[:-4]}_cierre*.mp4"):       # el cierre salía del Short anterior: no puede quedar con nombre vigente
        if not es_resto(q):
            print("el cierre anterior quedó como", apartar_anterior(q).name, flush=True)
    print(f"LISTO {pr.salida / nombre} ({dur:.1f} s)", flush=True)
    if c_cierre:
        cierre.poner(pr, pr.salida / nombre, c_cierre)


def main():
    if pr["vertical"]:
        exigir_clips_al_dia(pr)       # 0.16.5: ni con clips de Flow viejos
        exigir_armado_al_dia(pr)      # 0.16.4: un Short no sale de un armado viejo
    if not pr["vertical"]:
        print("no hay cortes verticales definidos en proyecto.json")
        return
    segs, pals = palabras(pr)
    for v in pr["vertical"]:
        corte(segs, pals, v)


if __name__ == "__main__":
    main()
