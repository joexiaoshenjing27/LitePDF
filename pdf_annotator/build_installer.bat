@echo off
setlocal
cd /d "%~dp0"

echo ========================================================
echo   LitePDF Windows Installer Builder (EXE + Setup Wizard)
echo ========================================================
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
echo Please install Python 3.12 first: winget install -e --id Python.Python.3.12
pause
exit /b 1

:FOUND_PY
echo [1/5] Using Python: %PY_CMD%
if exist ".venv_build\Scripts\python.exe" goto :SKIP_VENV
echo       Creating virtual environment (.venv_build)...
%PY_CMD% -m venv .venv_build
if errorlevel 1 goto :FAIL_VENV
:SKIP_VENV

echo [2/5] Installing PySide6, PyMuPDF, and PyInstaller...
".venv_build\Scripts\python.exe" -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto :FAIL_PIP

echo [3/5] Building LitePDF.exe...
".venv_build\Scripts\pyinstaller.exe" --clean --noconfirm build_win.spec
if errorlevel 1 goto :FAIL_PYINSTALLER
if not exist "dist\LitePDF.exe" goto :FAIL_PYINSTALLER

echo [4/5] Locating Inno Setup (ISCC.exe)...
call :FIND_ISCC
if defined ISCC_CMD goto :FOUND_ISCC

echo       Inno Setup not found. Installing via winget...
winget install -e --id JRSoftware.InnoSetup --accept-source-agreements --accept-package-agreements
call :FIND_ISCC
if defined ISCC_CMD goto :FOUND_ISCC

echo.
echo [ERROR] Inno Setup (ISCC.exe) was not found automatically.
echo Note: LitePDF.exe IS ready in dist\LitePDF.exe.
echo To create the Setup Installer, install Inno Setup 6 from:
echo   https://jrsoftware.org/isdl.php
echo Then double-click build_installer.bat again.
pause
exit /b 1

:FOUND_ISCC
echo       Found ISCC: %ISCC_CMD%
echo [5/5] Compiling Windows Setup Installer...
if not exist "installer_output" mkdir "installer_output"
"%ISCC_CMD%" "installer\LitePDF_Setup.iss"
if errorlevel 1 goto :FAIL_ISCC
if not exist "installer_output\LitePDF_Setup_1.2.1.exe" goto :FAIL_ISCC

echo.
echo ========================================================
echo [SUCCESS] Installer created at:
echo   %CD%\installer_output\LitePDF_Setup_1.2.1.exe
echo ========================================================
explorer /select,"%CD%\installer_output\LitePDF_Setup_1.2.1.exe"
pause
exit /b 0

:FIND_ISCC
set "ISCC_CMD="
where iscc >nul 2>&1
if not errorlevel 1 set "ISCC_CMD=iscc"
if defined ISCC_CMD goto :EOF
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC_CMD=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if defined ISCC_CMD goto :EOF
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC_CMD=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if defined ISCC_CMD goto :EOF
if exist "%LocalAppData%\Programs\Inno Setup 6\ISCC.exe" set "ISCC_CMD=%LocalAppData%\Programs\Inno Setup 6\ISCC.exe"
goto :EOF

:FAIL_VENV
echo [ERROR] Failed to create Python virtual environment.
pause
exit /b 1

:FAIL_PIP
echo [ERROR] Dependency installation failed. Please check network connection.
pause
exit /b 1

:FAIL_PYINSTALLER
echo [ERROR] PyInstaller failed to build dist\LitePDF.exe.
pause
exit /b 1

:FAIL_ISCC
echo [ERROR] Inno Setup failed to compile installer_output\LitePDF_Setup_1.2.1.exe.
pause
exit /b 1
