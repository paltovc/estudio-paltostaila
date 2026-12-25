# Evaluador de un video antes de terminarlo: mide lo que se puede medir, pone nota por ejes, clasifica y propone
# mejoras con su minuto. El agente "evaluador" completa lo que no se mide (claridad de la promesa, emoción, empaque).
# Ninguna nota garantiza que un video se viralice: mide qué tan preparado está frente a lo que suele funcionar.
#   python evaluar.py "<proyecto>" [--video "<final>.mp4"] [--tipo largo|short]
# Deja en <proyecto>\06_RECETA: evaluacion_<video>.md y .json (y la carpeta ritmo_<video> con el gráfico y las hojas).
import json, re, statistics, sys
from pathlib import Path
from estudio import Proyecto, FFMPEG, FFPROBE, run, palabras, buscar, norm, huella, slug, tramo_vertical
import ritmo

pr = Proyecto()
mmss = lambda t: f"{int(t // 60)}:{int(t % 60):02d}"
A = sys.argv[1:]
opt = lambda k, d=None: A[A.index(k) + 1] if k in A else d

RIESGOS = ["garantizado", "garantizada", "sin riesgo", "hazte rico", "hacerte rico", "dinero fácil", "100% seguro", "seguro que ganas",
           "nunca pierdes", "duplica tu dinero", "rentabilidad asegurada", "secreto que los bancos", "libertad financiera en"]
BUCLES = ["más adelante", "al final", "lo tercero", "lo más importante", "pero hay algo", "ahora vamos", "y aquí viene", "quédate",
          "te voy a mostrar", "primera pregunta", "segunda pregunta", "tercera pregunta"]
# 0.15: pesos por tipo de video ("tipo_video" en proyecto.json; sin él, narrado = los de siempre). Misma escala 0-10,
# mismos ejes, mismas clases y la huella del video igual: solo cambia cuánto pesa cada eje en la nota.
PESOS_POR_TIPO = {
    "narrado": {"gancho": 0.25, "ritmo": 0.15, "voz_y_audio": 0.10, "subtitulos_y_capa_viva": 0.10, "estructura": 0.15, "empaque": 0.15, "riesgos": 0.10},
    "animado": {"gancho": 0.25, "ritmo": 0.20, "voz_y_audio": 0.10, "subtitulos_y_capa_viva": 0.05, "estructura": 0.15, "empaque": 0.15, "riesgos": 0.10},
    "persona": {"gancho": 0.25, "ritmo": 0.10, "voz_y_audio": 0.20, "subtitulos_y_capa_viva": 0.10, "estructura": 0.15, "empaque": 0.10, "riesgos": 0.10},
    "musical": {"gancho": 0.20, "ritmo": 0.30, "voz_y_audio": 0.15, "subtitulos_y_capa_viva": 0.05, "estructura": 0.10, "empaque": 0.15, "riesgos": 0.05},
    "curso":   {"gancho": 0.15, "ritmo": 0.10, "voz_y_audio": 0.20, "subtitulos_y_capa_viva": 0.10, "estructura": 0.25, "empaque": 0.10, "riesgos": 0.10},
}
# Corrección M3 (juicio 0.15, decisión de Patricio): el tipo de video no puede bajar el peso de «riesgos de monetización»
# bajo el de siempre (narrado). Si un tipo lo trae más bajo, se sube al piso y el resto de los ejes se reparte el 90 %
# en la misma proporción. Sin "tipo_video" en proyecto.json no cambia nada.
PISO_RIESGOS = PESOS_POR_TIPO["narrado"]["riesgos"]


def pesos_de_tipo(tipo_cfg):
    """(tipo_video, pesos usados, declarado en proyecto.json, piso de riesgos aplicado, aviso o None)."""
    declarado = bool(tipo_cfg)
    tv, aviso = str(tipo_cfg or "narrado").lower(), None
    if tv not in PESOS_POR_TIPO:
        aviso = f"AVISO tipo_video «{tv}» desconocido: se usan los pesos de narrado"
        tv = "narrado"
    pesos = dict(PESOS_POR_TIPO[tv])
    piso = declarado and pesos["riesgos"] < PISO_RIESGOS
    if piso:
        otros = sum(v for k, v in pesos.items() if k != "riesgos")
        pesos = {k: (PISO_RIESGOS if k == "riesgos" else round(v * (1 - PISO_RIESGOS) / otros, 4)) for k, v in pesos.items()}
    return tv, pesos, declarado, piso, aviso


CIERRE = ["comenta", "comentarios", "suscríbete", "suscribete", "próximo video", "siguiente video", "sígueme", "guarda este"]


def elegir_video():
    if opt("--video"):
        return Path(opt("--video"))
    for patron in ("*_con-subtitulos.mp4", "*_youtube.mp4", "*_9x16.mp4", "*_vertical.mp4", "*.mp4"):
        c = sorted((f for f in pr.salida.glob(patron) if ".parcial" not in f.name and "prueba" not in f.name),
                   key=lambda f: -f.stat().st_mtime)
        if c:
            return c[0]
    sys.exit("No hay un video en 07_RENDER: indicar --video")


def corte_de(video):
    """(0.16.6) El corte de "vertical" del que salió un Short del proyecto, por su nombre de archivo; None si no es de aquí."""
    for v in pr.cfg.get("vertical") or []:
        if isinstance(v, dict) and v.get("nombre") and re.fullmatch(
                re.escape(f"{pr.base_nombre}_{slug(v['nombre'])}_9x16") + r"(_cierre)?(_v\d+)?", video.stem, re.I):
            return v
    return None


def recortar(segs, pals, t0, t1):
    """Frases y palabras de un tramo, con los tiempos desde el inicio del Short."""
    mover = lambda w: dict(w, start=round(w["start"] - t0, 3), end=round(w["end"] - t0, 3))
    dentro = lambda w: "start" in w and t0 - 0.05 <= w["start"] < t1
    out = []
    for s in segs:
        ws = [mover(w) for w in s.get("words", []) if dentro(w)]
        if ws:
            out.append(dict(s, start=ws[0]["start"], end=ws[-1]["end"], words=ws, text=" ".join(w["word"] for w in ws)))
    return out, [mover(w) for w in pals if dentro(w)]


def dims(v):
    w, h = run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", v]).strip().split(",")[:2]
    return int(w), int(h)


def volumen(v):
    s = run([FFMPEG, "-hide_banner", "-i", v, "-af", "ebur128=peak=true", "-f", "null", "-"])
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", s)
    p = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", s)
    return (float(i[-1]) if i else None), (float(p[-1]) if p else None)


def nota(valor, ideal_min, ideal_max, malo_min, malo_max):
    """10 dentro del rango ideal, bajando hasta 2 en los bordes malos."""
    if valor is None:
        return None
    if ideal_min <= valor <= ideal_max:
        return 10.0
    if valor < ideal_min:
        return max(2.0, 10 - 8 * (ideal_min - valor) / max(ideal_min - malo_min, 1e-6))
    return max(2.0, 10 - 8 * (valor - ideal_max) / max(malo_max - ideal_max, 1e-6))


def momentos_short(pals, frases, elementos, dur_total, largo=(30, 58)):
    """Ventanas de 30-58 s que empiezan en una frase y tienen más densidad de palabras clave, números, preguntas y elementos."""
    claves = {norm(x)[0] for x in pr["subtitulos"].get("palabras_clave", []) if norm(x)}
    cand = []
    for f in frases:
        a = f["start"]
        fin = next((g["end"] for g in frases if g["end"] - a >= largo[0] and g["end"] - a <= largo[1]), None)
        if fin is None or fin > dur_total:
            continue
        ws = [w for w in pals if a <= w.get("start", -1) < fin]
        puntos = sum(1 for w in ws if (norm(w["word"]) or [""])[0] in claves or re.search(r"\d", w["word"]))
        puntos += 2 * sum(1 for g in frases if a <= g["start"] < fin and g["text"].strip().endswith("?"))
        puntos += 1.5 * sum(1 for e in elementos if a <= e.get("a", -1) < fin)
        arranque = 3 if f["text"].strip().endswith("?") or re.search(r"\d", f["text"]) else 0
        cand.append((puntos / ((fin - a) / 60) + arranque, a, fin, f["text"].strip()))
    cand.sort(reverse=True)
    elegidos = []
    for c in cand:
        if all(abs(c[1] - e[1]) > 40 for e in elegidos):
            elegidos.append(c)
        if len(elegidos) == 3:
            break
    return [{"desde_s": round(a, 2), "hasta_s": round(b, 2), "dura_s": round(b - a, 1), "empieza": t[:90], "densidad": round(p, 1)}
            for p, a, b, t in elegidos]


def main():
    video = elegir_video()
    sello = huella(video)      # antes de medir: si el archivo cambia durante la evaluación, la nota no se firma
    w, h = dims(video)
    tipo = opt("--tipo") or ("short" if h > w else "largo")
    segs, pals = palabras(pr)
    pals = [p for p in pals if "start" in p]
    corte, pals_todas, t0 = (corte_de(video) if tipo == "short" else None), pals, 0.0
    if corte:           # 0.16.6: antes se medía el Short con la voz del video largo entero (gancho, ritmo de habla y cierre ajenos)
        t0, t1 = tramo_vertical(pr, pals, corte)
        from estudio import duracion_medio
        sobra, con_cierre = duracion_medio(video) - (t1 - t0), bool(re.search(r"_cierre(_v\d+)?$", video.stem, re.I))
        if con_cierre:         # con la tarjeta configurada se sabe cuánto dura; un cierre hecho a mano solo se acota
            import cierre as _ci
            try:
                c = _ci.config_cierre(pr, corte)
            except SystemExit:
                c = None
            calza = abs(sobra - _ci.dura_tarjeta(pr, c)) <= 1 if c else 0.5 < sobra < 12
        else:
            calza = abs(sobra) <= 1
        if not calza:
            sys.exit(f"{video.name}: no dura lo que dice su corte de \"vertical\" ({t1 - t0:.1f} s): cambió el tramo o el Short se editó "
                     "aparte. Volver a armarlo con vertical.py antes de evaluar")
        segs, pals = recortar(segs, pals, t0, t1)
    elif tipo == "short":
        from estudio import duracion_medio
        try:
            voz = pr.duracion()
        except (Exception, SystemExit):
            voz = None
        if voz and voz > duracion_medio(video) + 10:
            sys.exit(f"{video.name}: no sé qué tramo del video largo es (no calza con ningún corte de \"vertical\" de proyecto.json) "
                     "y la voz del proyecto es más larga que el Short: la nota saldría con la voz de otro tramo")
    frases = [s for s in segs if s.get("text")]
    r, vol, carpeta_ritmo = ritmo.analizar(video, pr.dir / "06_RECETA" / f"ritmo_{video.stem}")
    ritmo.grafico([(r, vol)], carpeta_ritmo / "ritmo.png")
    ritmo.informe(r, carpeta_ritmo)
    dur = r["duracion_s"]
    lufs, pico = volumen(video)
    import vivo
    v = vivo.Vivo(pr, pals_todas, w, h, vertical=h > w) if pals_todas else None
    elementos = [e for e in (v.linea_de_tiempo() if v else []) if "a" in e]
    if corte:
        elementos = [] if not corte.get("elementos", True) else [dict(e, a=e["a"] - t0) for e in elementos if t0 <= e["a"] < t1]
    texto = " ".join(p["word"] for p in pals).lower()
    mejoras, ejes = [], {}

    # 1. GANCHO
    primera = pals[0]["start"] if pals else None
    pal_5s = sum(1 for p in pals if p["start"] < 5)
    frase1 = frases[0]["text"].strip() if frases else ""
    claves = [norm(x)[0] for x in pr["subtitulos"].get("palabras_clave", []) if norm(x)]
    t_clave = next((p["start"] for p in pals if (norm(p["word"]) or [""])[0] in claves or re.search(r"\d", p["word"])), None)
    g = []
    g.append(10 if primera is not None and primera <= 0.6 else 5 if primera is not None and primera <= 1.5 else 2)
    if primera is not None and primera > 0.6:
        mejoras.append((0, "gancho", f"La voz empieza en el segundo {primera:.1f}: que la primera palabra suene antes de 0,5 s."))
    g.append(nota(pal_5s, 10, 16, 3, 24))
    cortes3 = r["cortes_primeros_3s"] + sum(1 for m in r["momentos_suaves"] if m <= 3)
    obj3 = (2, 4) if tipo == "short" else (1, 3)
    g.append(nota(cortes3 + sum(1 for e in elementos if e["a"] <= 3), obj3[0], 6, 0, 10))
    if cortes3 + sum(1 for e in elementos if e["a"] <= 3) < obj3[0]:
        mejoras.append((0, "gancho", "En los primeros 3 s no cambia nada en pantalla: agregar un corte, un acercamiento o un elemento de la capa viva en la palabra clave del gancho."))
    largo_f1 = len(frase1.split())
    g.append(10 if 4 <= largo_f1 <= 14 else 6 if largo_f1 <= 20 else 3)
    if largo_f1 > 14:
        mejoras.append((0, "gancho", f"La primera frase tiene {largo_f1} palabras: partirla; el gancho se entiende mejor en menos de 12."))
    abre = bool(re.search(r"\?|\d|\btú\b|\btu\b|\bte\b|nunca|error|nadie|todos|antes de", frase1.lower()))
    g.append(9 if abre else 5)
    if not abre:
        mejoras.append((0, "gancho", "La primera frase no abre una pregunta, una cifra ni le habla directo a la persona: probar un gancho a la contra o con una pregunta."))
    if t_clave is None or t_clave > 8:
        mejoras.append((0, "gancho", "La primera palabra clave o cifra llega tarde: adelantarla a los primeros 5 s y destacarla en la capa viva."))
    ejes["gancho"] = round(statistics.mean(x for x in g if x is not None), 1)

    # 2. RITMO VISUAL
    cpm = r["cortes_por_minuto"] + r["cambios_suaves_por_minuto"] + (len(elementos) / (dur / 60) if dur else 0)
    rango = (20, 45, 8, 70) if tipo == "short" else (6, 16, 2, 30)
    quietos = [(a, l) for a, l in r["tramos_quietos_mas_de_6s"] if not any(a <= e["a"] <= a + l for e in elementos)]
    ejes["ritmo"] = round(statistics.mean([nota(cpm, *rango), max(2, 10 - 1.5 * len(quietos))]), 1)
    for a, l in quietos[:6]:
        mejoras.append((a, "ritmo", f"{l:.0f} s sin cortes ni elementos desde {mmss(a)} (un zoom lento solo no alcanza): partir la escena, cambiar de plano o poner un elemento en la palabra clave."))

    # 3. VOZ Y AUDIO
    habla = sum(p["end"] - p["start"] for p in pals) or 1
    hablado = (t1 - t0) if corte else dur            # la tarjeta de cierre no está en la transcripción
    ppm = len(pals) / (hablado / 60) if hablado else 0
    pausas_largas = [(a["end"], b["start"] - a["end"]) for a, b in zip(pals, pals[1:]) if b["start"] - a["end"] > 1.2]
    vz = [nota(ppm, 130, 175, 90, 220) if tipo == "largo" else nota(ppm, 150, 200, 100, 240),
          nota(lufs, -15, -13, -22, -9), max(2, 10 - len(pausas_largas))]
    if pico is not None and pico > -0.5:
        vz.append(5); mejoras.append((0, "audio", f"Pico de {pico} dBFS: puede saturar; bajar el limitador a -1 dB."))
    if lufs is not None and not -15 <= lufs <= -13:
        mejoras.append((0, "audio", f"Volumen integrado {lufs} LUFS: llevarlo a -14 (terminar.py lo hace)."))
    for a, l in pausas_largas[:4]:
        mejoras.append((a, "audio", f"Silencio de {l:.1f} s en {mmss(a)}: recortarlo (recortar_pausas.py) o cubrirlo con música o un efecto."))
    ejes["voz_y_audio"] = round(statistics.mean(x for x in vz if x is not None), 1)

    # 4. SUBTÍTULOS Y CAPA VIVA
    viva = pr["subtitulos"].get("estilo") == "vivo"
    epm = len(elementos) / (dur / 60) if dur else 0
    cv = [10 if viva else 6, nota(epm, 1.5, 5, 0, 12) if tipo == "largo" else nota(epm, 6, 20, 1, 40),
          10 if pr["subtitulos"].get("palabras_clave") else 6]
    if not viva:
        mejoras.append((0, "capa viva", "Subtítulos clásicos: probar el estilo dinámico del canal (subtitulos.estilo = vivo)."))
    if epm < (1.5 if tipo == "largo" else 6):
        mejoras.append((0, "capa viva", f"{len(elementos)} elementos animados ({epm:.1f} por minuto): agregar íconos, cifras o tarjetas en las palabras que nombran algo visual."))
    ejes["subtitulos_y_capa_viva"] = round(statistics.mean(cv), 1)

    # 5. ESTRUCTURA Y RETENCIÓN
    bucles = sum(texto.count(b) for b in BUCLES)
    final = " ".join(p["word"] for p in pals if p["start"] > dur * 0.85).lower()
    cierre = any(c in final for c in CIERRE) or bool(corte and re.search(r"_cierre(_v\d+)?$", video.stem, re.I))
    caps = len(pr["capitulos"])
    es = [nota(dur / 60, 6, 15, 2, 30) if tipo == "largo" else nota(dur, 20, 60, 8, 180),
          nota(bucles / max(dur / 60, 1), 0.4, 2, 0, 5), 10 if cierre else 4]
    if tipo == "largo":
        es.append(10 if caps >= 3 else 5)
        if caps < 3:
            mejoras.append((0, "estructura", f"{caps} capítulos: con 3 o más YouTube muestra los capítulos y ayuda a la retención."))
    if not cierre:
        mejoras.append((dur * 0.9, "estructura", "No hay un cierre con acción (comentar, suscribirse, próximo video) en el último 15 %."))
    if bucles == 0:
        mejoras.append((dur * 0.3, "estructura", "No hay anuncios de lo que viene (\"más adelante\", \"lo tercero es lo más importante\"): sumar uno o dos para sostener la atención."))
    ejes["estructura"] = round(statistics.mean(x for x in es if x is not None), 1)

    # 6. EMPAQUE (título y miniatura)
    pub = [d for d in pr.dir.glob("08_PUBLICAR*") if d.is_dir()] + [pr.dir / "08_PUBLICAR"]
    minis = [f for d in pub if d.exists() for f in list(d.glob("*miniatura*.jpg")) + list(d.glob("*miniatura*.png"))]
    titulo = pr.cfg.get("titulo") or next((re.sub(r"^[#*\-\s]*(T[ií]tulo[^:]*:)?\s*", "", l).strip() for d in pub if d.exists()
                                           for f in d.glob("*.md") for l in f.read_text(encoding="utf-8", errors="ignore").splitlines()
                                           if re.match(r"^[#*\-\s]*T[ií]tulo", l)), None)
    if corte:                 # un Short lleva su propio título y no necesita miniatura
        titulo = corte.get("titulo_publicacion") or re.sub(r"\s*\\N\s*", " ", corte.get("titulo") or "").strip() or None
        minis = []
    em = []
    if titulo:
        n = len(titulo)
        em.append(nota(n, 35, 60, 15, 90))
        if n > 60:
            mejoras.append((0, "empaque", f"El título tiene {n} caracteres: en el celular se corta pasado ~60."))
    else:
        em.append(None); mejoras.append((0, "empaque", "No encontré el título elegido: anotarlo en proyecto.json (\"titulo\") o en el paquete de publicación."))
    if minis:
        try:
            import receta_miniatura as rm
            m = rm.medir(minis[0])
            em.append(nota(m["contraste"], 0.4, 0.8, 0.15, 1.2))
            if m["contraste"] < 0.4:
                mejoras.append((0, "empaque", f"La miniatura {minis[0].name} tiene poco contraste ({m['contraste']}): oscurecer el fondo o aclarar el sujeto."))
        except Exception:
            pass
    elif not corte:
        em.append(None); mejoras.append((0, "empaque", "No hay miniatura en 08_PUBLICAR: armarla con diseno.py y el kit del canal."))
    em = [x for x in em if x is not None]
    ejes["empaque"] = round(statistics.mean(em), 1) if em else None

    # 7. RIESGOS (monetización y confianza)
    hallados = [rz for rz in RIESGOS if rz in texto]
    ejes["riesgos"] = 10.0 if not hallados else max(2.0, 10 - 3 * len(hallados))
    for rz in hallados:
        try:
            t = buscar(pals, rz)
        except ValueError:
            t = 0
        mejoras.append((t, "riesgos", f"Frase riesgosa «{rz}»: promete o asegura resultados; reescribir con lenguaje responsable (y revisar monetizacion.md)."))

    tipo_video, pesos, tipo_declarado, piso_aplicado, aviso_tipo = pesos_de_tipo(pr.cfg.get("tipo_video"))
    if aviso_tipo:
        print(aviso_tipo, flush=True)
    validos = {k: v for k, v in ejes.items() if v is not None}
    total = round(sum(validos[k] * pesos[k] for k in validos) / sum(pesos[k] for k in validos), 1)
    clase = "A" if total >= 8 else "B" if total >= 6 else "C"
    if (ejes.get("empaque") is None or not titulo or (not minis and not corte)) and clase == "A":
        clase = "B"          # sin título o sin miniatura elegidos no está listo para publicar
    decision = {"A": "listo: publicar (después del control de calidad)", "B": "publicar después de los arreglos rápidos de abajo",
                "C": "mejorar antes de publicar: rehacer las partes marcadas"}[clase]
    shorts = momentos_short(pals, frases, elementos, dur) if tipo == "largo" else []
    if huella(video) != sello:
        sys.exit(f"{video.name} cambió mientras se evaluaba: esperar a que termine el render y evaluar otra vez")
    res = {"video": str(video), "sha256": sello, "bytes": video.stat().st_size, "tipo": tipo, "tipo_video": tipo_video,
           "duracion_s": dur, "nota_medida": total, "clase_medida": clase, "decision": decision,
           "ejes": ejes, "pesos": pesos,
           "medidas": {"primera_palabra_s": primera, "palabras_primeros_5s": pal_5s, "primera_frase": frase1,
                       "cambios_por_minuto_con_elementos": round(cpm, 1), "tramos_quietos": quietos, "palabras_por_minuto": round(ppm),
                       "volumen_lufs": lufs, "pico_dbfs": pico, "pausas_largas": len(pausas_largas), "elementos": len(elementos),
                       "capitulos": caps, "bucles_abiertos": bucles, "cierre_con_accion": cierre, "titulo": titulo,
                       "miniaturas": [m.name for m in minis], "frases_riesgosas": hallados},
           "momentos_para_shorts": shorts,
           "mejoras": [{"minuto": mmss(t), "segundo": round(t, 1), "eje": e, "que_hacer": q} for t, e, q in sorted(mejoras, key=lambda x: x[0])]}
    if corte:
        res["tramo"] = {"corte": corte["nombre"], "desde_s": round(t0, 2), "hasta_s": round(t1, 2)}
    if tipo_declarado:       # M3: queda escrito con qué tipo y qué pesos se evaluó (sin tipo_video, el .json no cambia)
        res.update(tipo_video_declarado=str(pr.cfg.get("tipo_video")), piso_riesgos=PISO_RIESGOS, piso_riesgos_aplicado=piso_aplicado)
    out = pr.dir / "06_RECETA" / f"evaluacion_{video.stem}"
    out.with_suffix(".json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    nombres_eje = {"gancho": "Gancho", "ritmo": "Ritmo visual", "voz_y_audio": "Voz y audio",
                   "subtitulos_y_capa_viva": "Subtítulos y capa viva", "estructura": "Estructura y retención",
                   "empaque": "Título y miniatura", "riesgos": "Riesgos de monetización"}
    etiqueta = {k: f"{n} ({round(pesos[k] * 100)} %)" for k, n in nombres_eje.items()}
    md = [f"# Evaluación de {video.name}", "",
          f"**Nota medida: {total}/10 · Clase {clase}** — {decision}.",
          f"Tipo: {tipo} · video {tipo_video} (pesos de ese tipo), {mmss(dur)}. Esta nota mide qué tan preparado está el video frente a lo que suele funcionar; "
          "no garantiza vistas. El agente evaluador la ajusta mirando el video.", "",
          "| eje | nota |", "|---|---|"] + [f"| {etiqueta[k]} | {v if v is not None else 'sin datos'} |" for k, v in ejes.items()]
    if tipo_declarado:
        md += ["", f"Pesos usados (tipo_video «{tipo_video}» de proyecto.json): "
               + ", ".join(f"{k} {round(v * 100, 1)} %" for k, v in pesos.items())
               + f". Piso del eje riesgos: {round(PISO_RIESGOS * 100)} %"
               + (f" (aplicado: el tipo lo traía en {round(PESOS_POR_TIPO[tipo_video]['riesgos'] * 100)} %)." if piso_aplicado else ".")]
    md += ["", "## Mejoras, en orden de aparición"] + [f"- **{m['minuto']}** [{m['eje']}] {m['que_hacer']}" for m in res["mejoras"]]
    if shorts:
        md += ["", "## Mejores momentos para Shorts (para `vertical` en proyecto.json)"] + \
              [f"- {mmss(s['desde_s'])}–{mmss(s['hasta_s'])} ({s['dura_s']} s): «{s['empieza']}»" for s in shorts]
    md += ["", f"Ritmo medido: `{carpeta_ritmo.name}\\ritmo.md`, gráfico `ritmo.png` y hojas de cortes."]
    out.with_suffix(".md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[:14 + len(ejes)]), flush=True)
    print("LISTO", out.with_suffix(".md"), flush=True)


if __name__ == "__main__":
    main()
