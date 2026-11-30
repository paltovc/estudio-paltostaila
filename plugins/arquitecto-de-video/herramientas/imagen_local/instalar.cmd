@echo off
rem Estudio Paltostaila - instalar imagen_local (Z-Image-Turbo INT4 en OpenVINO, hecho para Intel).
rem Receta guardada el 30-11-2026. Descarga ~18 GB (modelo ~16,8 GB + entorno ~1,3 GB). Requiere Python 3.12.
chcp 65001>nul
set PYTHONUTF8=1
cd /d "%~dp0"
if not exist venv py -3.12 -m venv venv
echo == paquetes (versiones fijas de requisitos_fijados.txt)
venv\Scripts\python -m pip install -q --upgrade pip
venv\Scripts\python -m pip install -q -r requisitos_fijados.txt
echo PIP %errorlevel%
echo == telemetria de OpenVINO apagada
venv\Scripts\opt_in_out.exe --opt_out
echo == modelo (misma revision que la instalacion del 16-11-2026)
venv\Scripts\python -c "from huggingface_hub import snapshot_download; p=snapshot_download('HelloSun/Z-Image-Turbo-OpenVINO-INT4', revision='3c02e19fcb5022cfb001c1282565749ce6a025e0', local_dir=r'modelos\z-image-turbo-int4', ignore_patterns=['*.py']); print('MODELO', p)"
echo DESCARGA %errorlevel%
echo FIN_INSTALAR
