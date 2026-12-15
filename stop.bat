@echo off
setlocal
cd /d "%~dp0" || exit /b 1
docker compose -f compose.yaml stop web || goto stop_error
echo Da dung web. Du lieu van nam trong volume site-data.
exit /b 0

:stop_error
echo Kiem tra Docker Desktop va chay docker compose -f compose.yaml ps
exit /b 1
