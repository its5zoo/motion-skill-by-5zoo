@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  where py >nul 2>&1
  if errorlevel 1 (
    python -m venv .venv
  ) else (
    py -3 -m venv .venv
  )
)
if not exist ".venv\Scripts\python.exe" goto fail
if not exist ".venv\cutstudy-ready" (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto fail
  echo ready > ".venv\cutstudy-ready"
)
".venv\Scripts\python.exe" studio.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo Could not start CutStudy. Use 64-bit Python 3.12 and check the messages above.
pause
exit /b 1
