@echo off
cd /d "%~dp0"
set PY=
python --version >nul 2>nul && set PY=python
if "%PY%"=="" py --version >nul 2>nul && set PY=py
if "%PY%"=="" goto nopy
%PY% tools\register_discord_commands.py
echo.
pause
exit /b
:nopy
echo Python is not installed.
pause
