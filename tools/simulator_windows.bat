@echo off
REM ---------------------------------------------------------------
REM  Eigenes Programm im Simulator starten (ohne ESP32)
REM
REM  So geht es: deine .py-Datei im Explorer mit der Maus auf diese
REM  Datei ziehen und loslassen.
REM  Oder in der Eingabeaufforderung:  tools\simulator_windows.bat main.py
REM
REM  Benutzt das Python von Thonny - ein extra Python ist nicht noetig.
REM ---------------------------------------------------------------
setlocal
if "%~1"=="" (
    echo Ziehe deine .py-Datei mit der Maus auf diese Datei.
    echo.
    pause
    exit /b
)
set DATEI=%~f1
cd /d "%~dp0\.."
set PY=
if exist "%LOCALAPPDATA%\Programs\Thonny\python.exe" set PY="%LOCALAPPDATA%\Programs\Thonny\python.exe"
if not defined PY if exist "%ProgramFiles%\Thonny\python.exe" set PY="%ProgramFiles%\Thonny\python.exe"
if not defined PY if exist "%ProgramFiles(x86)%\Thonny\python.exe" set PY="%ProgramFiles(x86)%\Thonny\python.exe"
if not defined PY (
    where py >nul 2>nul
    if not errorlevel 1 set PY=py
)
if not defined PY set PY=python

echo Starte Simulator mit: %DATEI%
echo Tasten: Pfeile oder w/a/s/d, Enter = OK, q = Ende
echo.
%PY% tools\simulator.py "%DATEI%"
if errorlevel 9009 (
    echo.
    echo Python wurde nicht gefunden. Ist Thonny installiert?
    echo Sonst Python von python.org installieren ^(Haken bei "Add python.exe to PATH"^).
)
echo.
pause
