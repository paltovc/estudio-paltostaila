# Cierre de un Short: tarjeta final con la voz del canal que invita al video completo (0.16.6; antes era un script suelto).
# En proyecto.json, para todos los cortes ("vertical_cierre") o dentro de un corte de "vertical" ("cierre"; false = sin cierre):
#   "vertical_cierre": {"voz": "02_VOZ_CIERRE/cierre.wav", "chico": "VIDEO COMPLETO", "grande": "Los 5 pasos\\Nen el canal"}
# La voz va en una carpeta propia: en 02_VOZ se mezclaria con la narracion del video largo.
# vertical.py lo agrega solo: deja <short>_9x16.mp4 (sin cierre) y <short>_9x16_cierre.mp4, que es el que se sube.
from estudio import FFMPEG, SIN_LISTAS, SIN_METADATOS, duracion_medio, entregar, parcial_de, run, slug, ts


def config_cierre(pr, v):
    """Configuración del cierre de un corte, o None. Se detiene antes de renderizar si falta algo."""
    c = v.get("cierre", pr.cfg.get("vertical_cierre"))
    if not c:
        return None
    if not isinstance(c, dict) or not c.get("voz") or not c.get("grande"):
        raise SystemExit(f"{v.get('nombre')}: el cierre necesita \"voz\" (audio) y \"grande\" (texto de la tarjeta)")
    if not pr.ruta(c["voz"]).is_file():
        raise SystemExit(f"{v.get('nombre')}: no encuentro la voz del cierre {pr.ruta(c['voz'])}")
    return c


def dura_tarjeta(pr, c):
    return round(duracion_medio(pr.ruta(c["voz"])) + 0.95, 2)


def poner(pr, short, c):
    """Devuelve la ruta del Short con cierre. No toca el Short base; un cierre anterior queda como *_anterior-<fecha>."""
    voz, final = pr.ruta(c["voz"]), short.with_name(short.stem + "_cierre.mp4")
    d, t = duracion_medio(short), dura_tarjeta(pr, c)
    base = f"cierre_{slug(short.stem, 120)}"        # va dentro de un filtro de ffmpeg: sin comas, comillas ni corchetes
    ass, fondo = pr.tmp / f"{base}.ass", pr.tmp / f"{base}.png"
    ass.write_text(f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cierre,{pr["subtitulos"]["fuente"]},96,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,-1,0,0,0,100,100,0,0,1,6,2,5,70,70,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 1,{ts(0.15)},{ts(t)},Cierre,,0,0,0,,{{\\fad(200,0)\\fs60\\c&H6BB640&}}{c.get("chico", "VIDEO COMPLETO")}\\N{{\\fs104\\c&HFFFFFF&}}{c["grande"]}
""", encoding="utf-8-sig")
    run([FFMPEG, "-v", "error", "-y", "-ss", f"{max(d - 0.9, 0):.2f}", "-i", short, "-frames:v", "1", *SIN_METADATOS, fondo])
    filtro = (f"[1:v]scale=1080:1920,boxblur=24:2,eq=brightness=-0.32,fps={pr.fps},format=yuv420p,ass=tmp/{ass.name},"
              f"fade=t=in:d=0.25,fade=t=out:st={t - 0.35:.2f}:d=0.35,scale=out_range=tv,format=yuv420p,setsar=1[tv];"
              f"[0:v]setsar=1,fps={pr.fps},format=yuv420p[bv];"
              "[0:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[ba];"
              "[2:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,loudnorm=I=-14:TP=-1.5:LRA=7,aresample=48000,"
              f"adelay=250|250,apad,atrim=0:{t},afade=t=out:st={t - 0.3:.2f}:d=0.3[ta];"
              "[bv][ba][tv][ta]concat=n=2:v=1:a=1[v][a]")
    parcial = parcial_de(final)
    run([FFMPEG, "-v", "error", "-y", "-i", short, "-loop", "1", "-t", f"{t}", "-i", fondo, "-i", voz, "-filter_complex", filtro,
         "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-color_range", "tv",
         "-r", str(pr.fps), "-c:a", "aac", "-b:a", "192k", *SIN_METADATOS, *SIN_LISTAS, "-movflags", "+faststart", parcial], cwd=pr.salida)
    entregar(parcial, final)
    print(f"LISTO {final} ({d:.1f} s + cierre {t:.1f} s)", flush=True)
    return final
