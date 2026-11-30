# Imagen local con Z-Image-Turbo (OpenVINO INT4), aparte del motor. Mide tiempo y memoria; nunca pisa una imagen.
#   venv\Scripts\python generar.py "<texto>" [--lado 512] [--pasos 9] [--semilla 7] [--dispositivo CPU|GPU]
# Modelo: HelloSun/Z-Image-Turbo-OpenVINO-INT4 (conversión de Tongyi-MAI/Z-Image-Turbo, Apache-2.0; no oficial).
import sys, time, threading
from pathlib import Path
import psutil

AQUI = Path(__file__).resolve().parent
A = sys.argv[1:]


def opt(k, d):
    return A[A.index(k) + 1] if k in A else d


texto = A[0] if A and not A[0].startswith("--") else ("a friendly cartoon stick figure with a round white head and a blue hoodie, "
                                                       "sitting at a desk, flat 2D illustration, dark blue background")
lado, pasos, semilla, disp = int(opt("--lado", 512)), int(opt("--pasos", 9)), int(opt("--semilla", 7)), opt("--dispositivo", "CPU")
proc = psutil.Process()
pico = {"rss": 0}
corre = True


def vigilar():
    while corre:
        pico["rss"] = max(pico["rss"], proc.memory_info().rss)
        time.sleep(0.5)


threading.Thread(target=vigilar, daemon=True).start()
t0 = time.time()
from optimum.intel import OVDiffusionPipeline
import torch
# en la gráfica integrada, f16 da ruido: se pide precisión completa (--precision f16 para comparar)
ov = {"INFERENCE_PRECISION_HINT": opt("--precision", "f32")} if disp == "GPU" else {}
pipe = OVDiffusionPipeline.from_pretrained(str(AQUI / "modelos" / "z-image-turbo-int4"), device=disp, compile=True, ov_config=ov)
t1 = time.time()
print(f"cargado en {t1 - t0:.0f} s en {disp}; memoria {pico['rss'] / 2**30:.1f} GB", flush=True)
img = pipe(prompt=texto, height=lado, width=lado, num_inference_steps=pasos, guidance_scale=0.0,
           generator=torch.Generator("cpu").manual_seed(semilla)).images[0]
t2 = time.time()
corre = False
sal = AQUI / "salidas"
sal.mkdir(exist_ok=True)
n = 1
while (sal / f"prueba_{lado}_{n}.png").exists():
    n += 1
destino = sal / f"prueba_{lado}_{n}.png"
img.save(destino)
print(f"RESULTADO {lado}x{lado}, {pasos} pasos, {disp}: generada en {t2 - t1:.0f} s (carga {t1 - t0:.0f} s); "
      f"memoria máxima del proceso {pico['rss'] / 2**30:.1f} GB -> {destino}", flush=True)
