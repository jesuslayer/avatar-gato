@echo off
chcp 65001 >nul
title Animar Avatar Gato
if "%~1"=="" (
  echo.
  echo  Arrastra tu audio o video ^(mp4, mov, wav, mp3...^) ENCIMA de este archivo.
  echo  Se creara "tu archivo - gato.mov" con fondo transparente para DaVinci.
  echo.
  pause
  exit /b
)
where python >nul 2>nul
if errorlevel 1 (
  py -3 "%~dp0sistema\animar_gato.py" %*
) else (
  python "%~dp0sistema\animar_gato.py" %*
)
echo.
pause
