@echo off
chcp 65001 >nul
title Anno 1800 Map Seed Explorer
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [FEL] Hittar inte .venv\Scripts\python.exe
    echo Kor: py -m venv .venv  och installera sedan beroendena i requirements.txt
    pause
    exit /b 1
)

echo Startar Anno 1800 Map Seed Explorer...
echo Webblasaren oppnas automatiskt. Lat detta fonster vara oppet medan du anvander appen.
echo.
".venv\Scripts\python.exe" run.py

if errorlevel 1 (
    echo.
    echo Servern avslutades med ett fel. Se felmeddelandet ovan.
    pause
)
