@echo off
chcp 65001 >nul
title Ayudante del Gato
where python >nul 2>nul
if errorlevel 1 (
  py -3 "%~dp0sistema\ayudante.py"
) else (
  python "%~dp0sistema\ayudante.py"
)
echo.
pause
