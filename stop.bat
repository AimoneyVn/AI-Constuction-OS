@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if /i "%~1"=="native" goto native
docker compose -f compose.yaml stop web || goto stop_error
echo Da dung web. Du lieu van nam trong volume site-data.
exit /b 0

:stop_error
echo Kiem tra Docker Desktop va chay docker compose -f compose.yaml ps
exit /b 1

:native
if not exist ".venv\Scripts\python.exe" (
    echo Chay setup.bat native truoc.
    exit /b 1
)
".venv\Scripts\python.exe" -m src.native stop
exit /b %errorlevel%
