@echo off
rem KI-Support fuer lcdlib starten (Doppelklick). Vorher Ollama installieren
rem und einmal "ollama pull gemma3:4b" ausfuehren (siehe support\README.md).
rem Benutzt das Python von Thonny, falls kein anderes Python installiert ist.
cd /d "%~dp0"

set "PY="
if exist "%LOCALAPPDATA%\Programs\Thonny\python.exe" set "PY=%LOCALAPPDATA%\Programs\Thonny\python.exe"
if not defined PY if exist "%ProgramFiles%\Thonny\python.exe" set "PY=%ProgramFiles%\Thonny\python.exe"
if not defined PY if exist "%ProgramFiles(x86)%\Thonny\python.exe" set "PY=%ProgramFiles(x86)%\Thonny\python.exe"
if not defined PY (
    py -3 --version >nul 2>nul && set "PY=py -3"
)
if not defined PY (
    python -c "import sys" >nul 2>nul && set "PY=python"
)
if not defined PY (
    echo Kein Python gefunden.
    echo Entweder Thonny installieren ^(thonny.org^) oder Python von python.org
    echo mit Haken bei "Add python.exe to PATH".
    echo Alternativ: Thonny oeffnen, unten rechts "Lokales Python 3" waehlen,
    echo support\server.py oeffnen und auf Start druecken.
    pause
    exit /b 1
)

rem Browser nach 3 Sekunden oeffnen (dann laeuft der Server schon)
start "" cmd /c "timeout /t 3 >nul & start http://localhost:8080"
if "%PY%"=="py -3" (py -3 server.py %*) else if "%PY%"=="python" (python server.py %*) else ("%PY%" server.py %*)
pause
