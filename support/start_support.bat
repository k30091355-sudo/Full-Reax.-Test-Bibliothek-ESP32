@echo off
rem KI-Support fuer lcdlib starten (Doppelklick). Vorher Ollama installieren
rem und einmal "ollama pull gemma3:4b" ausfuehren (siehe support\README.md).
cd /d "%~dp0"
rem Browser nach 2 Sekunden oeffnen (dann laeuft der Server schon)
start "" cmd /c "timeout /t 2 >nul & start http://localhost:8080"
where python >nul 2>nul && (python server.py %*) || (py server.py %*)
pause
