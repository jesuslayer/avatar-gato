@echo off
chcp 65001 >nul
title Configurar OBS para el Avatar Gato
echo.
echo  Abre OBS antes de continuar.
echo.
where python >nul 2>nul
if errorlevel 1 (
  py -3 "%~dp0sistema\configurar_obs.py"
) else (
  python "%~dp0sistema\configurar_obs.py"
)
echo.
pause
