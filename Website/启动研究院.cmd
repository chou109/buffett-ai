@echo off
pwsh.exe -NoProfile -File "%~dp0start.ps1"
if errorlevel 1 pause
