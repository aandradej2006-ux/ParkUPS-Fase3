@echo off
setlocal
cd /d "%~dp0"
python iniciar.py
if errorlevel 1 goto error
echo.
echo ParkUPS ya esta corriendo. Puedes cerrar esta ventana.
pause
exit /b 0
:error
echo.
echo El inicio o la comprobacion fallo. Revisa los mensajes de arriba.
pause
exit /b 1
