@echo off
REM ============================================================================
REM  Fms247 - Diagnostico completo do servico (v0.1.3)
REM ----------------------------------------------------------------------------
REM  Captura tudo que importa em diagnostico.txt (abre no notepad no fim).
REM  Executar como administrador.
REM ============================================================================

setlocal
set NOME=Fms247
set APP_DIR=%~dp0
set DATA_DIR=C:\ProgramData\Fms247
set PYTHON_SYS="C:\Program Files\Python314\python.exe"
set VENV_PY=%APP_DIR%venv\Scripts\python.exe
set NSSM=%APP_DIR%assets\nssm.exe
set OUT=%APP_DIR%diagnostico.txt

echo Coletando informacoes... (leva ~15s)
echo.

REM --- cabecalho ---
echo ============================================================================ > "%OUT%"
echo  Fms247 - DIAGNOSTICO em %DATE% %TIME% >> "%OUT%"
echo ============================================================================ >> "%OUT%"
echo APP_DIR  = %APP_DIR% >> "%OUT%"
echo DATA_DIR = %DATA_DIR% >> "%OUT%"
echo. >> "%OUT%"

REM --- sistema ---
echo === SISTEMA === >> "%OUT%"
ver >> "%OUT%"
echo. >> "%OUT%"

REM --- python global ---
echo === PYTHON DO SISTEMA === >> "%OUT%"
if exist %PYTHON_SYS% (
  %PYTHON_SYS% --version >> "%OUT%" 2>&1
) else (
  echo [FALTA] %PYTHON_SYS% nao existe >> "%OUT%"
)
echo. >> "%OUT%"

REM --- venv ---
echo === VENV === >> "%OUT%"
if exist "%VENV_PY%" (
  echo venv existe em %APP_DIR%venv\ >> "%OUT%"
  "%VENV_PY%" --version >> "%OUT%" 2>&1
  echo. >> "%OUT%"
  echo --- Libs instaladas no venv --- >> "%OUT%"
  "%VENV_PY%" -m pip list >> "%OUT%" 2>&1
) else (
  echo [FALTA] venv nao existe em %APP_DIR%venv\ >> "%OUT%"
)
echo. >> "%OUT%"

REM --- status do servico ---
echo === STATUS DO SERVICO === >> "%OUT%"
sc query %NOME% >> "%OUT%" 2>&1
echo. >> "%OUT%"

REM --- config NSSM ---
echo === CONFIG DO NSSM === >> "%OUT%"
if exist "%NSSM%" (
  echo --- Application --- >> "%OUT%"
  "%NSSM%" get %NOME% Application >> "%OUT%" 2>&1
  echo --- AppParameters --- >> "%OUT%"
  "%NSSM%" get %NOME% AppParameters >> "%OUT%" 2>&1
  echo --- AppDirectory --- >> "%OUT%"
  "%NSSM%" get %NOME% AppDirectory >> "%OUT%" 2>&1
  echo --- ObjectName --- >> "%OUT%"
  "%NSSM%" get %NOME% ObjectName >> "%OUT%" 2>&1
  echo --- Start --- >> "%OUT%"
  "%NSSM%" get %NOME% Start >> "%OUT%" 2>&1
  echo --- AppStdout --- >> "%OUT%"
  "%NSSM%" get %NOME% AppStdout >> "%OUT%" 2>&1
  echo --- AppStderr --- >> "%OUT%"
  "%NSSM%" get %NOME% AppStderr >> "%OUT%" 2>&1
  echo --- AppThrottle --- >> "%OUT%"
  "%NSSM%" get %NOME% AppThrottle >> "%OUT%" 2>&1
) else (
  echo [FALTA] %NSSM% nao existe >> "%OUT%"
)
echo. >> "%OUT%"

REM --- logs do servico ---
echo === LOG stderr do servico - ultimas 100 linhas === >> "%OUT%"
if exist "%DATA_DIR%\logs\service-stderr.log" (
  powershell -NoProfile -Command "Get-Content -LiteralPath '%DATA_DIR%\logs\service-stderr.log' -Tail 100" >> "%OUT%" 2>&1
) else (
  echo [VAZIO] arquivo nao existe >> "%OUT%"
)
echo. >> "%OUT%"

echo === LOG stdout do servico - ultimas 50 linhas === >> "%OUT%"
if exist "%DATA_DIR%\logs\service-stdout.log" (
  powershell -NoProfile -Command "Get-Content -LiteralPath '%DATA_DIR%\logs\service-stdout.log' -Tail 50" >> "%OUT%" 2>&1
) else (
  echo [VAZIO] arquivo nao existe >> "%OUT%"
)
echo. >> "%OUT%"

echo === LOG do app - 50 ultimas linhas === >> "%OUT%"
powershell -NoProfile -Command "Get-ChildItem -LiteralPath '%DATA_DIR%\logs' -Filter 'fms-*.log' -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1 | ForEach-Object { Get-Content $_.FullName -Tail 50 }" >> "%OUT%" 2>&1
echo. >> "%OUT%"

REM --- event logs ---
echo === EVENT LOG - NSSM - 10 eventos === >> "%OUT%"
powershell -NoProfile -Command "Get-EventLog -LogName Application -Source 'nssm' -Newest 10 -ErrorAction SilentlyContinue | Format-List TimeGenerated,EntryType,Message" >> "%OUT%" 2>&1
echo. >> "%OUT%"

echo === EVENT LOG - Service Control Manager - eventos Fms247 === >> "%OUT%"
powershell -NoProfile -Command "Get-EventLog -LogName System -Source 'Service Control Manager' -Newest 30 -ErrorAction SilentlyContinue | Where-Object { $_.Message -like '*Fms247*' } | Format-List TimeGenerated,EntryType,Message" >> "%OUT%" 2>&1
echo. >> "%OUT%"

REM --- teste manual via wrapper separado (evita paren-in-string bugs) ---
echo === TESTE MANUAL - rodando python do venv por 8s === >> "%OUT%"
if exist "%VENV_PY%" (
  REM mata qualquer teste anterior pendente
  taskkill /f /im python.exe /fi "WINDOWTITLE eq fms_manual_test" >nul 2>&1
  REM roda python do venv com app.py em background, aguarda 8s, mata, pega stderr
  del "%TEMP%\fms_test_err.txt" 2>nul
  start "fms_manual_test" /min cmd /c ""%VENV_PY%" "%APP_DIR%app.py" 2> "%TEMP%\fms_test_err.txt""
  timeout /t 8 /nobreak >nul
  taskkill /f /im python.exe /fi "WINDOWTITLE eq fms_manual_test" >nul 2>&1
  timeout /t 1 /nobreak >nul
  if exist "%TEMP%\fms_test_err.txt" (
    echo --- stderr capturado do teste manual --- >> "%OUT%"
    type "%TEMP%\fms_test_err.txt" >> "%OUT%"
    del "%TEMP%\fms_test_err.txt" >nul 2>&1
  ) else (
    echo (sem stderr capturado - provavelmente processo subiu normal) >> "%OUT%"
  )
) else (
  echo [SKIP] venv nao existe - rode hotfix_servico_pausado.bat primeiro >> "%OUT%"
)
echo. >> "%OUT%"

echo ============================================================================ >> "%OUT%"
echo  FIM DO DIAGNOSTICO >> "%OUT%"
echo ============================================================================ >> "%OUT%"

echo.
echo ============================================================================
echo  OK - diagnostico salvo em:
echo    %OUT%
echo ============================================================================
echo.
notepad "%OUT%"
