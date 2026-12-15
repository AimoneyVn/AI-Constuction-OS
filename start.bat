@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if /i "%~1"=="native" goto native
if not exist ".env" goto setup_error
docker compose -f compose.yaml up -d --no-build web || goto setup_error
powershell.exe -NoProfile -Command "for($i=0;$i -lt 30;$i++){try{$r=Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 -Uri 'http://127.0.0.1:8765/';if($r.StatusCode -eq 200){exit 0}}catch{if($_.Exception.Response.StatusCode -eq 401){exit 0}};Start-Sleep 1};exit 1"
if errorlevel 1 goto startup_error
echo Mo http://127.0.0.1:8765/ tren trinh duyet.
exit /b 0

:setup_error
echo Mo Docker Desktop, chay setup.bat va kiem tra cong 8765 chua bi chiem.
exit /b 1
:startup_error
echo Dich vu chua san sang. Kiem tra .env va chay docker compose -f compose.yaml logs --tail 50 web
exit /b 1

:native
if not exist ".venv\Scripts\python.exe" (
    echo Chay setup.bat native truoc.
    exit /b 1
)
".venv\Scripts\python.exe" -m src.native start
exit /b %errorlevel%
