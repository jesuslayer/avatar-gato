@echo off
chcp 65001 >nul
title Crear Clips Reacciones
echo.
echo  Creando un clip transparente por cada sticker de PNG\Reacciones...
echo  (si tu linea de tiempo no es de 30 fps, edita este archivo y cambia --fps 30)
echo.
where python >nul 2>nul
if errorlevel 1 (
  py -3 "%~dp0sistema\clips_reacciones.py" --fps 30
) else (
  python "%~dp0sistema\clips_reacciones.py" --fps 30
)
echo.
pause
