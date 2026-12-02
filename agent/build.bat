@echo off
REM ============================================================================
REM  Fms247 Agent - Build COMPLETO (exe + instalador) - i18n edition
REM ============================================================================
REM  Roda build_exe.bat para gerar dist\Fms247-Agent.exe (PyInstaller)
REM  depois chama Inno Setup pra empacotar em
REM  output\Fms247-Agent-vX.Y.Z-Setup.exe
REM
REM  Le a versao direto de VERSION = "x.y.z" no agent.py - fonte unica de verdade.
REM  Passa como /DMyAppVersion pro ISCC pra o nome do .exe bater.
REM
REM  Mensagens pt/en/es via _lang.bat (auto-detecta locale do Windows).
REM  Pra forcar outro:  set FMS_LANG=en & build.bat
REM ============================================================================

cd /d "%~dp0"

call "%~dp0_lang.bat"

set ISCC="C:\Program Files (x86)\Inno Setup 6\iscc.exe"

if not exist %ISCC% (
  echo %_M_ERR_INNO% %ISCC%
  pause
  exit /b 1
)

if not exist assets\nssm.exe (
  echo %_M_ERR_NSSM% assets\nssm.exe
  echo %_M_ERR_NSSM_DL%
  pause
  exit /b 1
)

REM --- Extrai a versao de agent.py ---
REM Usa arquivo temporario em vez de 'findstr | for' pra evitar escape de aspas
REM no comando (lesson learned do bug "A sintaxe do comando esta incorreta").
set VERSION=
findstr /b "VERSION" agent.py > "%TEMP%\fms_agent_ver.txt"
for /f "tokens=2 delims== " %%V in (%TEMP%\fms_agent_ver.txt) do set VERSION=%%~V
del "%TEMP%\fms_agent_ver.txt" >nul 2>&1
set VERSION=%VERSION:"=%

if "%VERSION%"=="" (
  echo %_M_ERR_VER_EMPTY% ^(agent.py^).
  echo        %_M_ERR_VER_HINT%
  pause
  exit /b 1
)

echo.
echo ============================================================================
echo  %_M_VER_DETECTED% %VERSION%  [lang=%FMS_LANG%]
echo ============================================================================
echo.

echo === Phase 1: build agent executable ===
call build_exe.bat
if errorlevel 1 ( pause & exit /b 1 )

if not exist dist\Fms247-Agent.exe (
  echo [ERROR] dist\Fms247-Agent.exe not generated
  pause
  exit /b 1
)

if not exist output mkdir output

echo.
echo === Phase 2: package via Inno Setup, MyAppVersion=%VERSION% ===
%ISCC% /DMyAppVersion=%VERSION% installer.iss
if errorlevel 1 ( pause & exit /b 1 )

echo.
echo ============================================================================
echo  %_M_OK_INSTALLER% output\Fms247-Agent-v%VERSION%-Setup.exe
echo.
echo  Copy the .exe to C:\ProgramData\Fms247\agentes\ so the local server
echo  serves it from  http://servidor:9100/download/agente
echo ============================================================================
pause
