@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Start CutStudy with start-windows.bat once before adding captions.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m pip install "faster-whisper>=1.1,<2"
if errorlevel 1 (
  echo Caption setup failed. Check the message above.
) else (
  echo Restart CutStudy to use automatic captions. The speech model downloads on first use.
)
pause
