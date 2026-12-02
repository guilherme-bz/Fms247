@echo off
REM ============================================================================
REM  Fms247 - Instalacao manual do servico (venv edition, i18n)
REM ============================================================================
REM  Cria venv em %APP_DIR%venv\ e instala dependencias isoladas la.
REM  Aponta NSSM pra python do venv (nao pro Python global).
REM
REM  Mensagens pt/en/es via _lang.bat (detecta locale do Windows automaticamente).
REM  Pra forcar outro:  set FMS_LANG=en & instalar_servico.bat
REM
REM  Executar como administrador (clique direito > Executar como adm).
REM ============================================================================

setlocal EnableDelayedExpansion
call "%~dp0_lang.bat"

set NOME=Fms247
set APP_DIR=%~dp0
set DATA_DIR=C:\ProgramData\Fms247
set VENV_DIR=%APP_DIR%venv
set VENV_PY=%VENV_DIR%\Scripts\python.exe
set NSSM=%APP_DIR%assets\nssm.exe
set PY_INSTALLER=%APP_DIR%assets\python-installer.exe

echo.
echo ============================================================================
echo  Fms247 - Install [%FMS_LANG%]
echo ============================================================================
echo.

REM --- Detecta Python 3.11+ em ordem de preferencia (3.14 -> 3.11) ---
set PYTHON_SYS=
for %%V in (314 313 312 311) do (
  if not defined PYTHON_SYS (
    if exist "C:\Program Files\Python%%V\python.exe" set PYTHON_SYS="C:\Program Files\Python%%V\python.exe"
  )
)
REM Tenta tambem via py launcher (mais flexivel - pega qualquer Python 3.11+ com HKLM/HKCU)
if not defined PYTHON_SYS (
  where py >nul 2>&1 && (
    for /f "delims=" %%P in ('py -3.13 -c "import sys;print(sys.executable)" 2^>nul') do set PYTHON_SYS="%%P"
    if not defined PYTHON_SYS (
      for /f "delims=" %%P in ('py -3.12 -c "import sys;print(sys.executable)" 2^>nul') do set PYTHON_SYS="%%P"
    )
    if not defined PYTHON_SYS (
      for /f "delims=" %%P in ('py -3.11 -c "import sys;print(sys.executable)" 2^>nul') do set PYTHON_SYS="%%P"
    )
  )
)

REM Se nao achou, instala o bundled (se tiver)
if not defined PYTHON_SYS (
  if exist "%PY_INSTALLER%" (
    echo [0/7] Python 3.11+ nao encontrado. Instalando Python 3.13 bundled...
    "%PY_INSTALLER%" /quiet InstallAllUsers=1 PrependPath=0 Include_launcher=1 Include_pip=1 Include_test=0 Shortcuts=0
    if errorlevel 1 ( echo [ERRO] instalacao do Python falhou & pause & exit /b 1 )
    REM Re-detecta
    for %%V in (313 314 312 311) do (
      if not defined PYTHON_SYS (
        if exist "C:\Program Files\Python%%V\python.exe" set PYTHON_SYS="C:\Program Files\Python%%V\python.exe"
      )
    )
  )
)

if not defined PYTHON_SYS (
  echo %_M_ERR_PYTHON% "C:\Program Files\Python3*\python.exe"
  echo %_M_ERR_PYTHON_HINT%
  echo Alternativa: coloque python-3.13.x-amd64.exe em %PY_INSTALLER%
  echo              e rode este script de novo.
  pause & exit /b 1
)

echo Using Python: %PYTHON_SYS%

if not exist "%NSSM%" (
  echo %_M_ERR_NSSM% %NSSM%
  pause & exit /b 1
)

echo [1/7] %_M_STEP_STOP%
"%NSSM%" stop %NOME% >nul 2>&1
"%NSSM%" remove %NOME% confirm >nul 2>&1

echo [2/7] %_M_STEP_MKDATA% %DATA_DIR% ...
if not exist "%DATA_DIR%" mkdir "%DATA_DIR%"
if not exist "%DATA_DIR%\logs" mkdir "%DATA_DIR%\logs"
if not exist "%DATA_DIR%\agentes" mkdir "%DATA_DIR%\agentes"

echo [3/7] %_M_STEP_VENV% %VENV_DIR% ...
if exist "%VENV_DIR%" (
  echo %_M_STEP_VENV_EXISTS%
  rmdir /s /q "%VENV_DIR%"
)
%PYTHON_SYS% -m venv "%VENV_DIR%"
if errorlevel 1 ( echo %_M_ERR_VENV% & pause & exit /b 1 )

echo [4/7] %_M_STEP_PIP_UP%
"%VENV_PY%" -m pip install --upgrade pip >nul

echo [5/7] %_M_STEP_PIP_INST%
"%VENV_PY%" -m pip install --disable-pip-version-check -r "%APP_DIR%requirements.txt"
if errorlevel 1 (
  echo       [AVISO] 1a tentativa falhou - tentando sem cache...
  "%VENV_PY%" -m pip install --no-cache-dir --disable-pip-version-check -r "%APP_DIR%requirements.txt"
  if errorlevel 1 ( echo %_M_ERR_PIP% & pause & exit /b 1 )
)

REM VALIDACAO: confirma que as 3 libs criticas foram realmente instaladas.
REM Se o pip install deu exit 0 mas as libs faltaram (acontece raramente),
REM precisamos pegar AQUI em vez de deixar o servico subir e pausar.
echo       Validando imports criticos ^(fastapi/uvicorn/bcrypt^)...
"%VENV_PY%" -c "import fastapi, uvicorn, bcrypt" 2>nul
if errorlevel 1 (
  echo       [ERRO] Alguma dependencia critica nao importou.
  echo              Rode  hotfix_servico_pausado.bat  como admin.
  "%VENV_PY%" -c "import fastapi, uvicorn, bcrypt"
  pause & exit /b 1
)
echo       [OK] fastapi/uvicorn/bcrypt importaveis.

echo [6/7] %_M_STEP_FW%
netsh advfirewall firewall delete rule name="Fms247" >nul 2>&1
netsh advfirewall firewall add rule name="Fms247" dir=in action=allow protocol=TCP localport=9100 >nul
REM Autodiscovery (UDP 9101) - agents na LAN encontram o server automaticamente
netsh advfirewall firewall delete rule name="Fms247-Discovery" >nul 2>&1
netsh advfirewall firewall add rule name="Fms247-Discovery" dir=in action=allow protocol=UDP localport=9101 >nul

echo [7/7] %_M_STEP_SVC% %NOME%...
REM Usa "-m app" em vez de passar o caminho do app.py: elimina problema de
REM espacos em "Program Files" no AppParameters. AppDirectory ja aponta pra
REM Fms247\, que o python -m adiciona ao sys.path.
"%NSSM%" install %NOME% "%VENV_PY%"
"%NSSM%" set %NOME% AppParameters "-m app"
"%NSSM%" set %NOME% AppDirectory "%APP_DIR%"
"%NSSM%" set %NOME% DisplayName "Fms247 (Computer Monitoring)"
"%NSSM%" set %NOME% Description "Fms247 central server - http://servidor:9100"
"%NSSM%" set %NOME% Start SERVICE_AUTO_START
"%NSSM%" set %NOME% AppStdout "%DATA_DIR%\logs\service-stdout.log"
"%NSSM%" set %NOME% AppStderr "%DATA_DIR%\logs\service-stderr.log"
"%NSSM%" set %NOME% AppStdoutCreationDisposition 4
"%NSSM%" set %NOME% AppStderrCreationDisposition 4
"%NSSM%" set %NOME% AppThrottle 10000
"%NSSM%" start %NOME%

echo.
echo %_M_STEP_WAIT%
REM Loop de ate 10 tentativas de 2s: health check em /api/health
set SVC_UP=0
for /l %%I in (1,1,10) do (
  if !SVC_UP! equ 0 (
    timeout /t 2 /nobreak >nul
    powershell -NoProfile -Command "try { $r = Invoke-WebRequest -Uri http://localhost:9100/api/health -TimeoutSec 2 -UseBasicParsing; if ($r.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }" >nul 2>&1
    if not errorlevel 1 set SVC_UP=1
  )
)
sc query %NOME% | find "STATE"
echo.

if !SVC_UP! equ 1 (
  echo ============================================================================
  echo  [OK] %_M_FINAL_OK%  http://localhost:9100/
  echo ============================================================================
) else (
  echo ============================================================================
  echo  [FALHA] Servico instalado mas NAO respondeu em http://localhost:9100
  echo.
  echo  Ultimas linhas do stderr ^(%DATA_DIR%\logs\service-stderr.log^):
  echo  ----------------------------------------------------------------------
  powershell -NoProfile -Command "Get-Content '%DATA_DIR%\logs\service-stderr.log' -Tail 25 -ErrorAction SilentlyContinue"
  echo  ----------------------------------------------------------------------
  echo.
  echo  %_M_FINAL_FAIL%
  echo %_M_FINAL_DIAG%
  echo %_M_FINAL_LOG_PREFIX% %DATA_DIR%\logs\service-stderr.log
  echo ============================================================================
)
pause
