@echo off
setlocal
cd /d "%~dp0" || goto failed
if not exist "src\native.py" (
    echo Hay giai nen toan bo ZIP roi mo CHAY.bat trong thu muc da giai nen.
    goto failed
)
if not exist ".venv\Scripts\python.exe" goto install
if not exist ".venv\installed.txt" goto install
fc /b requirements-phase1.txt .venv\installed.txt >nul 2>&1
if not errorlevel 1 goto launch
:install
echo Dang cai dat. Can Internet cho lan chay dau.
call setup.bat native
if errorlevel 1 goto failed
copy /y requirements-phase1.txt .venv\installed.txt >nul
:launch
echo Giu cua so nay mo. Truy cap http://127.0.0.1:8765/ khi ung dung san sang.
echo Nhan Ctrl+C de dung.
set "OS_OPEN_BROWSER=1"
call start.bat native
if errorlevel 1 goto failed
exit /b 0
:failed
echo Khong khoi dong duoc. Hay chup cac dong loi phia tren de duoc ho tro.
if not defined CI pause
exit /b 1
