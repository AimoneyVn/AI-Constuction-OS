@echo off
setlocal
cd /d "%~dp0" || exit /b 1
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
