@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul <nul
title Minecraft View Farm
set "PY="
for %%V in (3.12 3.11 3.10) do if not defined PY py -%%V -c "pass" >nul 2>nul && set "PY=py -%%V"
if not defined PY python -c "import sys; sys.exit(not (3,10) <= sys.version_info[:2] <= (3,12))" >nul 2>nul && set "PY=python"
if not defined PY goto nopython
%PY% scripts\easy.py %*
goto end
:nopython
echo.
echo  Python 3.10 - 3.12 is needed.
echo.
choice /c YN /m "Install Python 3.12 now with winget"
if errorlevel 2 goto end
winget install -e --id Python.Python.3.12 --scope user
echo.
echo  Done. Close this window and double-click start.bat again.
:end
echo.
pause
