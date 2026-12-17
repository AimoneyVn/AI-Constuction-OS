@echo off
cd /d "%~dp0" || exit /b 1
powershell.exe -NoProfile -STA -File ".\Excel.ps1"
if errorlevel 1 pause
