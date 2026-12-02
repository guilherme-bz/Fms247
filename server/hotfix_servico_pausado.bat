@echo off
REM ============================================================================
REM  Fms247 - HOTFIX do servico pausado (v1.1.0 - detecao dinamica)
REM ----------------------------------------------------------------------------
REM  Use esse script se o servico Fms247:
REM    - Aparece como "Em pausa" ou "Em pausa (Parando)" em services.msc
REM    - Nao responde em http://localhost:9100/
REM    - Cai com exit code 2 no Event Log (NSSM) ou mensagem "O servico nao
REM      retornou um erro"
REM
REM  Causa raiz historica: deps instaladas no site-packages global/AppData do
REM  admin, invisiveis pro SYSTEM. Fix: recria venv ISOLADO em
REM  C:\Program Files\Fms247\venv\, com Python detectado dinamicamente
REM  (3.14 -> 3.13 -> 3.12 -> 3.11), e instala deps la dentro.
REM
REM  O que esse script faz:
REM    1. Para e remove o servico atual
REM    2. Detecta Python 3.11+ instalado (registry + paths comuns + py launcher)
REM    3. Se nao achar, instala o bundled assets\python-installer.exe
REM    4. Apaga o venv antigo (se existir) - fica limpo
REM    5. Cria venv NOVO com o Python detectado
REM    6. Instala deps com fallback pra --break-system-packages se preciso
REM    7. Reconfigura NSSM pra apontar pro python do venv
REM    8. Reinicia o servico e espera subir
REM    9. Mostra os ultimos erros do service-stderr.log se nao subiu
REM
REM  Executar como administrador. Leva ~1-2 min (instalando Python pode levar 3).
REM ============================================================================

setlocal EnableDelayedExpansion
call "%~dp0_lang.bat" 2>nul

set NOME=Fms247
set APP_DIR=%~dp0
set DATA_DIR=C:\ProgramData\Fms247
set VENV_DIR=%APP_DIR%venv
set VENV_PY=%VENV_DIR%\Scripts\python.exe
set NSSM=%APP_DIR%assets\nssm.exe
set PY_INSTALLER=%APP_DIR%assets\python-installer.exe

echo.
echo ============================================================================
echo  Fms247 - Hotfix servico pausado
echo ============================================================================
echo.

if not exist "%NSSM%" (
  echo [ERRO] nssm.exe nao encontrado em %NSSM%
  pause & exit /b 1
)

REM --- [1/8] Para servico ---
echo [1/8] Parando servico atual (se estiver rodando)...
"%NSSM%" stop %NOME% >nul 2>&1
sc stop %NOME% >nul 2>&1
timeout /t 3 /nobreak >nul

REM --- [2/8] Detecta Python 3.11+ ---
echo [2/8] Procurando Python 3.11+ instalado...
set PYTHON_SYS=
for %%V in (314 313 312 311) do (
  if not defined PYTHON_SYS (
    if exist "C:\Program Files\Python%%V\python.exe" (
      set PYTHON_SYS="C:\Program Files\Python%%V\python.exe"
      echo       [OK] Achei em C:\Program Files\Python%%V\
    )
  )
)
REM Fallback via py launcher (pega HKCU tambem)
if not defined PYTHON_SYS (
  where py >nul 2>&1 && (
    for %%V in (3.14 3.13 3.12 3.11) do (
      if not defined PYTHON_SYS (
        for /f "delims=" %%P in ('py -%%V -c "import sys;print(sys.executable)" 2^>nul') do (
          set PYTHON_SYS="%%P"
          echo       [OK] Achei via py launcher: %%P
        )
      )
    )
  )
)

REM --- [3/8] Instala Python bundled se faltou ---
if not defined PYTHON_SYS (
  if exist "%PY_INSTALLER%" (
    echo [3/8] Python 3.11+ nao encontrado. Instalando o Python 3.13 bundled...
    echo       (pode levar 1-2 min, aguarde...)
    "%PY_INSTALLER%" /quiet InstallAllUsers=1 PrependPath=0 Include_launcher=1 Include_pip=1 Include_test=0 Shortcuts=0
    if errorlevel 1 ( echo [ERRO] instalacao do Python falhou ^(exit %errorlevel%^) & pause & exit /b 1 )
    REM Re-detecta
    for %%V in (313 314 312 311) do (
      if not defined PYTHON_SYS (
        if exist "C:\Program Files\Python%%V\python.exe" set PYTHON_SYS="C:\Program Files\Python%%V\python.exe"
      )
    )
    if defined PYTHON_SYS (
      echo       [OK] Python 3.13 instalado - usando !PYTHON_SYS!
    ) else (
      echo [ERRO] Python instalou mas nao achei depois. Reinicie e tente de novo.
      pause & exit /b 1
    )
  ) else (
    echo [ERRO] Python 3.11+ nao encontrado e nao ha installer bundled em
    echo        %PY_INSTALLER%
    echo        Opcoes:
    echo          1^) Instale Python 3.13 de python.org ^(marcar "Install for all users"^)
    echo          2^) Coloque python-3.13.x-amd64.exe em %PY_INSTALLER%
    pause & exit /b 1
  )
) else (
  echo [3/8] Pulando - Python ja instalado
)

REM --- [4/8] Para servico de novo (pode ter voltado) + mata processos residuais ---
echo [4/8] Garantindo que nenhum processo trava o venv...
"%NSSM%" stop %NOME% >nul 2>&1
taskkill /F /FI "SERVICES eq %NOME%" >nul 2>&1
taskkill /F /IM nssm.exe /FI "SERVICES eq %NOME%" >nul 2>&1
timeout /t 2 /nobreak >nul

REM --- [5/8] Apaga venv antigo e cria novo ---
echo [5/8] Recriando venv limpo em %VENV_DIR% ...
if exist "%VENV_DIR%" (
  rmdir /s /q "%VENV_DIR%" >nul 2>&1
  if exist "%VENV_DIR%" (
    echo       [AVISO] Nao consegui apagar %VENV_DIR% completamente.
    echo               Verifique se algum processo ainda esta usando ele.
    REM Tenta renomear como fallback
    move "%VENV_DIR%" "%VENV_DIR%_old_%RANDOM%" >nul 2>&1
  )
)
%PYTHON_SYS% -m venv "%VENV_DIR%"
if errorlevel 1 (
  echo [ERRO] Falha ao criar venv. Tentando sem venv como ultimo recurso...
  goto :fallback_global
)

REM --- [6/8] Instala deps no venv ---
echo [6/8] Instalando dependencias no venv ^(pode levar 1-2 min^)...
"%VENV_PY%" -m pip install --upgrade pip --disable-pip-version-check >nul 2>&1
"%VENV_PY%" -m pip install --disable-pip-version-check -r "%APP_DIR%requirements.txt"
if errorlevel 1 (
  echo       [AVISO] pip install falhou no venv. Tentando sem cache...
  "%VENV_PY%" -m pip install --no-cache-dir --disable-pip-version-check -r "%APP_DIR%requirements.txt"
  if errorlevel 1 (
    echo       [ERRO] Nao consegui instalar deps no venv. Verifique:
    echo             - Conectividade com PyPI
    echo             - Firewall/proxy corporativo
    echo       Tentando fallback global ^(ultimo recurso^)...
    goto :fallback_global
  )
)

REM --- [7/8] Reconfigura NSSM pra apontar pro venv ---
echo [7/8] Reconfigurando servico com python do venv...
set TARGET_PY=%VENV_PY%
goto :configure_service

:fallback_global
echo.
echo ============================================================================
echo  AVISO: usando Python GLOBAL como fallback ^(nao-ideal^)
echo ============================================================================
echo Instalando deps no site-packages global com --break-system-packages...
%PYTHON_SYS% -m pip install --break-system-packages --disable-pip-version-check -r "%APP_DIR%requirements.txt"
if errorlevel 1 ( echo [ERRO] FATAL - pip global tambem falhou & pause & exit /b 1 )
set TARGET_PY=%PYTHON_SYS%

:configure_service
"%NSSM%" remove %NOME% confirm >nul 2>&1
timeout /t 1 /nobreak >nul
"%NSSM%" install %NOME% "%TARGET_PY%"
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

REM --- [8/8] Inicia + aguarda ---
echo [8/8] Iniciando servico %NOME%...
"%NSSM%" start %NOME%
echo       Aguardando 8s pra confirmar que subiu...
timeout /t 8 /nobreak >nul

echo.
sc query %NOME% | find "STATE"
echo.

REM --- Testa a porta 9100 ---
powershell -NoProfile -Command "try { $r = Invoke-WebRequest -Uri http://localhost:9100/api/health -TimeoutSec 5 -UseBasicParsing; Write-Host '[OK] Servidor respondeu:'; $r.Content } catch { Write-Host '[ERRO] Servidor nao respondeu em 9100 - veja o stderr log abaixo'; Get-Content '%DATA_DIR%\logs\service-stderr.log' -Tail 30 -ErrorAction SilentlyContinue }"

echo.
echo ============================================================================
echo  Se apareceu RUNNING + "Servidor respondeu" acima: deu certo.
echo  Abra o painel em http://localhost:9100/
echo.
echo  Se continuar com erro:
echo    - Veja o log completo:  type %DATA_DIR%\logs\service-stderr.log
echo    - Rode diagnostico.bat pra juntar informacoes
echo ============================================================================
pause
