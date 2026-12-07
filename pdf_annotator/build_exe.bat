@echo off
setlocal
cd /d "%~dp0"

echo ============================================
echo   LitePDF Windows EXE Builder (PyInstaller)
echo ============================================
echo.

set "PY_CMD="
where py >nul 2>&1
if not errorlevel 1 set "PY_CMD=py -3"
if defined PY_CMD goto :FOUND_PY
where python >nul 2>&1
if not errorlevel 1 set "PY_CMD=python"
if defined PY_CMD goto :FOUND_PY
if exist "%LocalAppData%\Programs\Python\Python313\python.exe" set "PY_CMD=%LocalAppData%\Programs\Python\Python313\python.exe"
if defined PY_CMD goto :FOUND_PY
if exist "%LocalAppData%\Programs\Python\Python312\python.exe" set "PY_CMD=%LocalAppData%\Programs\Python\Python312\python.exe"
if defined PY_CMD goto :FOUND_PY
if exist "%LocalAppData%\Programs\Python\Python311\python.exe" set "PY_CMD=%LocalAppData%\Programs\Python\Python311\python.exe"
if defined PY_CMD goto :FOUND_PY
if exist "%LocalAppData%\Programs\Python\Python310\python.exe" set "PY_CMD=%LocalAppData%\Programs\Python\Python310\python.exe"
if defined PY_CMD goto :FOUND_PY

echo [ERROR] Python 3.10+ not found.
echo Please run: winget install -e --id Python.Python.3.12
pause
exit /b 1

:FOUND_PY
echo [1/4] Using Python: %PY_CMD%
if not exist ".venv_build\Scripts\python.exe" %PY_CMD% -m venv .venv_build
if not exist ".venv_build\Scripts\python.exe" goto :FAIL
echo [2/4] Installing dependencies...
".venv_build\Scripts\python.exe" -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto :FAIL
echo [3/4] Building LitePDF.exe...
".venv_build\Scripts\pyinstaller.exe" --clean --noconfirm build_win.spec
if errorlevel 1 goto :FAIL
if not exist "dist\LitePDF.exe" goto :FAIL
echo [4/4] Done: %CD%\dist\LitePDF.exe
explorer /select,"%CD%\dist\LitePDF.exe"
pause
exit /b 0

:FAIL
echo [ERROR] Build failed. See message above.
pause
exit /b 1
