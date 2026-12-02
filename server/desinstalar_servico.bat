@echo off
REM ============================================================================
REM  Fms247 - Uninstall Windows service (i18n)
REM ============================================================================

setlocal
call "%~dp0_lang.bat"

set NOME=Fms247
set NSSM=%~dp0assets\nssm.exe

echo.
if /i "%FMS_LANG%"=="en" (
  echo Stopping and removing service %NOME% ...
) else if /i "%FMS_LANG%"=="es" (
  echo Deteniendo y removiendo servicio %NOME% ...
) else (
  echo Parando e removendo servico %NOME% ...
)
"%NSSM%" stop %NOME%
"%NSSM%" remove %NOME% confirm

if /i "%FMS_LANG%"=="en" (
  echo Removing firewall rule...
) else if /i "%FMS_LANG%"=="es" (
  echo Removiendo regla de firewall...
) else (
  echo Removendo regra de firewall...
)
netsh advfirewall firewall delete rule name="Fms247" >nul 2>&1
netsh advfirewall firewall delete rule name="Fms247-Discovery" >nul 2>&1

echo.
if /i "%FMS_LANG%"=="en" (
  echo OK - service removed. The folder C:\ProgramData\Fms247\ was preserved.
) else if /i "%FMS_LANG%"=="es" (
  echo OK - servicio removido. La carpeta C:\ProgramData\Fms247\ fue preservada.
) else (
  echo OK - servico removido. A pasta C:\ProgramData\Fms247\ foi preservada.
)
pause
