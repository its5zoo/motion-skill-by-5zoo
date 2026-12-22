@echo off
setlocal
cd /d "%~dp0"
where git >nul 2>&1 || goto tools
where gh >nul 2>&1 || goto tools
if exist ".git" (
  echo This folder already has a Git history. Review it and publish manually using the README.
  goto done
)
echo Creates a PRIVATE CutStudy repository on your current GitHub account.
echo Only project source files will be staged. Your videos, renders and profiles stay local.
gh auth status >nul 2>&1
if errorlevel 1 (
  gh auth login --hostname github.com --git-protocol https --web
  if errorlevel 1 goto fail
)
gh auth status
choice /m "Create the private repository on this account"
if errorlevel 2 goto done
git init -b main || goto fail
git add -- .gitignore .github/workflows/checks.yml README.md requirements.txt start-windows.bat enable-captions.bat publish-private.bat studio.py cutstudy/__init__.py cutstudy/__main__.py cutstudy/style.py cutstudy/media.py cutstudy/render.py cutstudy/plan.py cutstudy/captions.py web/app.js web/style.css web/index.html tests/test_cutstudy.py || goto fail
git -c user.name="CutStudy" -c user.email="cutstudy@localhost" commit -m "Build the local reference-based editing studio" || goto fail
gh repo create CutStudy --source=. --private --remote=origin --push || goto fail
echo Created CutStudy. No media files were added.
goto done
:tools
echo Install Git for Windows and GitHub CLI, reopen this folder and run this file again.
goto done
:fail
echo Publication stopped. Check the messages above and see the README before retrying.
:done
pause
