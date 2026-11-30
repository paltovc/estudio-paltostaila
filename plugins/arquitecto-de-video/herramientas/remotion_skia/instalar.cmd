@echo off
rem Estudio Paltostaila - instalar remotion_skia (Remotion 4.0.542 + Skia, efectos pixel a pixel).
rem Receta guardada el 30-11-2026. Descarga ~1,3 GB de npm. Requiere Node.
chcp 65001>nul
cd /d "%~dp0"
echo == npm ci (versiones exactas de package-lock.json, incluye lo de desarrollo)
call npm ci --no-fund --include=dev
echo NPM %errorlevel%
call npm audit --omit=dev
echo == navegador de Remotion
call npx remotion browser ensure
call npx remotion versions
echo FIN_INSTALAR
