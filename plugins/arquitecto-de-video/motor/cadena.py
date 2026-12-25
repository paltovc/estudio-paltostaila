# Un comando por etapa: corre los scripts del motor en orden, guarda TODO en un log y muestra solo un resumen corto.
# Sirve para gastar menos uso de Claude: Claude lee el resumen (10-20 líneas), no la salida completa.
#   python cadena.py "<proyecto>" revisar   evaluar → terminado → escuchar (sin transcribir) → ficha     (no toca videos;
#                                           escribe sus informes)
#   python cadena.py "<proyecto>" escuchar  escuchar completo (transcribe la mezcla: tarda)                  (solo lee)
#   python cadena.py "<proyecto>" final     sonidos → terminar → vertical → evaluar → terminado → escuchar → ficha    (arma la versión; si el armado falta o quedó viejo, corre antes armar.py)
#   python cadena.py "<proyecto>" shorts    vertical (con cierre si está configurado) → evaluar cada Short → terminado → ficha
#                                           (0.16.6: también en "final", cada Short queda con su nota: la piden las puertas)
# Código de salida (0.16.4): 0 todo bien · 1 falló un paso de armado (se detuvo ahí) · 2 se armó, pero una revisión dijo NO o falló.
# Deja trabajo\cadenas\<ID>_<etapa>_<fecha>.log (todo) y .md (el resumen). No pisa nada: cada corrida tiene su nombre.
import re, subprocess, sys
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ESTUDIO = AQUI.parent
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ETAPAS = {
    "revisar": [("evaluar", ["evaluar.py", "{P}", "--video", "{CS}"]), ("terminado", ["terminado.py", "{P}"]),
                ("escuchar", ["escuchar.py", "{P}", "--sin-transcribir"]), ("ficha", ["ficha.py", "{P}"])],
    "escuchar": [("escuchar", ["escuchar.py", "{P}"])],
    "final": [("sonidos", ["sonidos.py", "{P}"]), ("terminar", ["terminar.py", "{P}"]), ("vertical", ["vertical.py", "{P}"]),
              ("evaluar", ["evaluar.py", "{P}", "--video", "{CS}"]), ("terminado", ["terminado.py", "{P}"]),
              ("escuchar", ["escuchar.py", "{P}"]), ("ficha", ["ficha.py", "{P}"])],
    "shorts": [("vertical", ["vertical.py", "{P}"]), ("terminado", ["terminado.py", "{P}"]), ("ficha", ["ficha.py", "{P}"])],
}
# lo que se copia al resumen de cada paso: líneas que dicen el resultado, no el proceso
CLAVE = re.compile(r"^(LISTO|AVISO|ERROR|NO SE FIRMA|\*\*S[ÍI]|\*\*NO|PRUEBA|Nota|nota|Clase|clase|\*\*Se entiende|\| \d+ \|.*\| [✗?] \||"
                   r"\| \d+:\d\d|.*estado\"|.*cambió mientras)")
# los pasos de armado se detienen si fallan; los de revisión siguen (un NO de terminado es información, no un error)
ARMA = {"armar", "sonidos", "terminar", "vertical"}


def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[1] not in ETAPAS:
        sys.exit("uso: python cadena.py \"<proyecto>\" " + "|".join(ETAPAS))
    pdir = Path(a[0]).resolve()
    if not (pdir / "proyecto.json").exists():
        sys.exit(f"No encuentro proyecto.json en {pdir}")
    sys.path.insert(0, str(AQUI))
    sys.argv = [sys.argv[0], str(pdir)]
    from estudio import Proyecto, armado_viejo, clips_pendientes, manifiesto
    pr = Proyecto(pdir)
    cs = pr.salida / f"{pr.base_nombre}_con-subtitulos.mp4"
    ya = [q.name for q in (cs, pr.salida / f"{pr.base_nombre}_youtube.mp4") if q.exists()]
    if a[1] == "final" and ya:          # se mira antes de rearmar: una versión terminada no se toca
        sys.exit(f"Ya existe {', '.join(ya)}: sube \"version\" en proyecto.json para una versión nueva")
    dest = ESTUDIO / "trabajo" / "cadenas"
    dest.mkdir(parents=True, exist_ok=True)
    marca = datetime.now().strftime("%Y%m%d-%H%M%S")
    log = dest / f"{pr.base_nombre}_{a[1]}_{marca}.log"
    res = [f"# {pr.base_nombre} · {a[1]} · {datetime.now():%Y-%m-%d %H:%M}", ""]
    pasos = list(ETAPAS[a[1]])
    if a[1] in ("final", "shorts"):       # 0.16.6: se evalúa el archivo que se sube (el que tiene cierre, si hay)
        from estudio import slug
        from cierre import config_cierre
        i = [n for n, _ in pasos].index("vertical") + 1
        for v in reversed([v for v in (pr.cfg.get("vertical") or []) if isinstance(v, dict) and v.get("nombre")]):
            s = pr.salida / f"{pr.base_nombre}_{slug(v['nombre'])}_9x16{'_cierre' if config_cierre(pr, v) else ''}.mp4"
            pasos.insert(i, (f"evaluar {slug(v['nombre'])}", ["evaluar.py", "{P}", "--video", str(s), "--tipo", "short"]))
    # 0.16.1: en un proyecto nuevo todavia no existe la imagen armada; antes "final" fallaba al instante
    solo = pr.tmp / "solo_video.mp4"
    if a[1] == "final" and not solo.exists():
        pasos.insert(0, ("armar", ["armar.py", "{P}"]))
        res.append("- no habia imagen armada (solo_video.mp4): se corre armar.py antes de terminar")
    elif a[1] == "final":
        # 0.16.4: se compara por huella (receta, imágenes y parte visual de proyecto.json) y por los clips, no por fecha
        viejo = armado_viejo(pr)
        # un armado de grabado.py no se rehace con armar.py (lo pisaría): armado_viejo lo da por bueno
        motivo = ("no guardó huellas (motor anterior)" if viejo is None else
                  "; ".join(viejo + [f"clip de la escena {n}: {e}" for n, _, e in ([] if (manifiesto(pr) or {}).get("origen") == "grabado.py" else clips_pendientes(pr)[1])]))
        if motivo:
            pasos.insert(0, ("armar", ["armar.py", "{P}"]))
            res.append(f"- la imagen armada no está al día ({motivo[:300]}): se vuelve a correr armar.py")
    # 0.16.1: WhisperX necesita nltk; en este PC solo funciona con la copia del estudio
    entorno = {**__import__("os").environ, "PYTHONUTF8": "1"}
    if "NLTK_DATA" not in entorno and (ESTUDIO / "nltk_data").exists():
        entorno["NLTK_DATA"] = str(ESTUDIO / "nltk_data")
    codigo = 0
    with open(log, "w", encoding="utf-8") as L:
        for nombre, args in pasos:
            args = [x.replace("{P}", str(pdir)).replace("{CS}", str(cs)) for x in args]
            ini = datetime.now()
            L.write(f"\n===== {nombre}: {' '.join(args)}\n"); L.flush()
            r = subprocess.run([sys.executable, *args], cwd=AQUI, capture_output=True, text=True, encoding="utf-8",
                               errors="replace", env=entorno)
            salida = (r.stdout or "") + (r.stderr or "")
            L.write(salida); L.flush()
            seg = (datetime.now() - ini).seconds
            todas = [l.strip() for l in salida.splitlines() if CLAVE.match(l.strip())]
            critico = re.compile(r"^(\*\*Se entiende|\*\*Aviso|NO SE FIRMA|\*\*NO|ERROR|.*no comprobado)")
            fijas = [l for l in todas if critico.match(l)]
            claves = fijas + [l for l in todas if l not in fijas][-(max(3, 10 - len(fijas))):]
            if r.returncode:
                claves += [l.strip() for l in (r.stderr or salida).splitlines() if l.strip()][-2:]
            res.append(f"**{nombre}** · {'ok' if r.returncode == 0 else 'código ' + str(r.returncode)} · {seg} s")
            res += [f"- {c[:220]}" for c in claves]
            if r.returncode:
                codigo = 1 if nombre in ARMA else 2
            if r.returncode and nombre in ARMA:
                res.append(f"- se detuvo aquí: {nombre} falló (detalle en el log)")
                break
    res += ["", {0: "RESULTADO: todo bien", 1: "RESULTADO: FALLÓ, no hay versión terminada",
                 2: "RESULTADO: se armó, pero hay revisiones con NO o con error"}[codigo], f"log completo: {log}"]
    md = log.with_suffix(".md")
    md.write_text("\n".join(res) + "\n", encoding="utf-8")
    print("\n".join(res), flush=True)
    sys.exit(codigo)


if __name__ == "__main__":
    main()
