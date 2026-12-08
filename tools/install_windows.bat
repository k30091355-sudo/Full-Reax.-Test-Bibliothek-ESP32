@echo off
REM ---------------------------------------------------------------
REM  lcdlib auf den ESP32 kopieren (Windows-CMD)
REM
REM  Aufruf im Hauptordner des Repositorys:
REM     tools\install_windows.bat            (automatischer Port)
REM     tools\install_windows.bat COM3       (fester Port)
REM     tools\install_windows.bat COM3 mpy   (kompiliert, spart RAM)
REM  oder im Explorer per Doppelklick (Fenster bleibt am Ende offen)
REM ---------------------------------------------------------------
setlocal
set DOPPELKLICK=
echo %cmdcmdline% | find /i "/c" >nul && set DOPPELKLICK=1
cd /d "%~dp0\.."

set CONN=
if not "%~1"=="" set CONN=connect %~1

echo [1/3] mpremote installieren/aktualisieren ...
python -m pip install --quiet --upgrade mpremote || goto :fehler

set SRC=lcdlib
if /I "%~2"=="mpy" (
    echo [2/3] Bibliothek kompilieren ^(.mpy^) ...
    python -m pip install --quiet --upgrade mpy-cross || goto :fehler
    python tools\build_mpy.py || goto :fehler
    set SRC=build\lcdlib
) else (
    echo [2/3] Kompilieren uebersprungen ^(Option "mpy" fuer .mpy^)
)

echo [3/3] Kopiere %SRC% auf den ESP32 ...
python -m mpremote %CONN% cp -r %SRC% : || goto :fehler
python -m mpremote %CONN% exec "import lcdlib; print('lcdlib', lcdlib.__version__, 'installiert')" || goto :fehler

echo.
echo Fertig! Test:  python -m mpremote %CONN% run examples\einfach\01_hallo_welt.py
if defined DOPPELKLICK pause
exit /b 0

:fehler
echo.
echo FEHLER. Ist der ESP32 angeschlossen und der Port frei (Thonny schliessen)?
echo Ports anzeigen:  python -m mpremote connect list
if defined DOPPELKLICK pause
exit /b 1
