@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if /i "%~1"=="native" goto native
docker compose version >nul 2>&1 || goto docker_error
docker info >nul 2>&1 || goto docker_error
if not exist ".env" (
    powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; [IO.File]::Copy('.env.example','.env',$false)"
    if errorlevel 1 goto env_error
)
docker compose -f compose.yaml config -q || goto env_error
docker compose -f compose.yaml build web || goto build_error
echo Cai dat xong. Chay start.bat de khoi dong.
exit /b 0

:docker_error
echo Can Docker Desktop va Compose v2. Bat Linux containers va cho Docker san sang.
exit /b 1
:env_error
echo Kiem tra quyen ghi thu muc, .env.example va cu phap .env. Xem docs\WINDOWS.md.
exit /b 1
:build_error
echo Kiem tra ket noi Internet, dung luong Docker va loi build o tren. Chay lai setup.bat.
exit /b 1

:native
if exist ".venv\Scripts\python.exe" goto deps
py -3.12 -c "import sys" >nul 2>&1
if errorlevel 1 goto fallback
py -3.12 -m venv .venv || exit /b 1
goto deps
:fallback
python -c "import sys; sys.exit(0 if sys.version_info[:2]==(3,12) else 1)" || goto python_error
python -m venv .venv || exit /b 1
:deps
".venv\Scripts\python.exe" -c "import sys; sys.exit(0 if sys.version_info[:2]==(3,12) else 1)" || goto python_error
".venv\Scripts\python.exe" -m pip install -r requirements-phase1.txt || exit /b 1
echo Cai dat xong. Chay start.bat native.
exit /b 0
:python_error
echo Can Python 3.12. Tai Windows installer tai https://www.python.org/downloads/release/python-31210/
 echo Chon Add python.exe to PATH, sau do mo lai CHAY.bat.
exit /b 1
