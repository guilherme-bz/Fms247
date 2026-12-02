@echo off
REM ============================================================================
REM  Fms247 - RECUPERACAO TOTAL do servico (v0.1.5)
REM ----------------------------------------------------------------------------
REM  Script idempotente - pode rodar quantas vezes quiser.
REM
REM  Trata todos os estados ruins que o servico pode entrar:
REM    - Marked for deletion (erro 1072): pede pra fechar services.msc, espera
REM    - Disabled (erro 1053/5): reabilita via sc config
REM    - Backoff/PAUSED do NSSM: remove + reinstala limpo
REM    - Libs faltando no venv: reinstala no venv
REM    - Venv ausente/corrompido: recria
REM
REM  No fim, o servico esta RUNNING ou o script te diz exatamente porque nao.
REM
REM  EXECUTAR COMO ADMINISTRADOR (clique direito > Executar como adm).
REM ============================================================================

setlocal EnableDelayedExpansion
set NOME=Fms247
set APP_DIR=%~dp0
set DATA_DIR=C:\ProgramData\Fms247
set PYTHON_SYS="C:\Program Files\Python314\python.exe"
set VENV_DIR=%APP_DIR%venv
set VENV_PY=%VENV_DIR%\Scripts\python.exe
set NSSM=%APP_DIR%assets\nssm.exe

echo.
echo ============================================================================
echo  Fms247 - Recuperacao total do servico
echo ============================================================================
echo.

REM --- pre-checks ---
if not exist %PYTHON_SYS% ( echo [ERRO] Python nao encontrado em %PYTHON_SYS% & pause & exit /b 1 )
if not exist "%NSSM%" ( echo [ERRO] nssm.exe nao encontrado em %NSSM% & pause & exit /b 1 )

REM --- 0) IMPORTANTE: pede pra fechar services.msc antes de mexer ---
echo [0/8] ANTES DE CONTINUAR: feche a janela de Servicos (services.msc),
echo       Visualizador de Eventos, Gerenciador de Tarefas e qualquer outra
echo       janela que possa estar com o servico Fms247 aberto.
echo.
echo       Isso evita o erro "marcado para exclusao" (erro 1072).
echo.
pause

REM --- 1) Para o servico atual (se existir) ---
echo [1/8] Parando servico atual (se existir)...
"%NSSM%" stop %NOME% >nul 2>&1
timeout /t 2 /nobreak >nul

REM --- 2) Remove e espera o SCM processar ---
echo [2/8] Removendo configuracao antiga...
"%NSSM%" remove %NOME% confirm >nul 2>&1

REM Espera ate 30s pro Windows SCM realmente apagar o servico
echo       Aguardando SCM limpar (max 30s)...
set WAIT=0
:wait_delete
set /a WAIT+=1
sc query %NOME% >nul 2>&1
if errorlevel 1 (
  echo       OK - servico removido limpo apos !WAIT!s
  goto delete_ok
)
if !WAIT! GEQ 30 (
  echo.
  echo [ATENCAO] Servico ainda esta "marcado para exclusao" apos 30s.
  echo           Isso acontece quando alguma janela esta com handle do servico.
  echo.
  echo           Faca:
  echo             1. Feche TUDO (services.msc, eventvwr, resmon, outros CMDs^)
  echo             2. Rode este script de novo
  echo             3. Se persistir, REINICIE o servidor local e rode de novo
  echo.
  pause
  exit /b 1
)
timeout /t 1 /nobreak >nul
goto wait_delete
:delete_ok
echo.

REM --- 3) Garante que a pasta de dados existe ---
echo [3/8] Criando pasta de dados (se nao existir)...
if not exist "%DATA_DIR%" mkdir "%DATA_DIR%"
if not exist "%DATA_DIR%\logs" mkdir "%DATA_DIR%\logs"
if not exist "%DATA_DIR%\agentes" mkdir "%DATA_DIR%\agentes"

REM --- 4) Cria/recria o venv ---
echo [4/8] Criando virtualenv (limpa qualquer venv antigo)...
if exist "%VENV_DIR%" rmdir /s /q "%VENV_DIR%"
%PYTHON_SYS% -m venv "%VENV_DIR%"
if errorlevel 1 ( echo [ERRO] falha ao criar venv & pause & exit /b 1 )

REM --- 5) Instala dependencias no venv, verifica sucesso ---
echo [5/8] Atualizando pip e instalando dependencias no venv (1-2 min)...
"%VENV_PY%" -m pip install --upgrade pip >nul
"%VENV_PY%" -m pip install -r "%APP_DIR%requirements.txt"
if errorlevel 1 (
  echo.
  echo [ERRO] pip install falhou. Olhe as mensagens acima.
  echo        Causas comuns:
  echo          - Sem acesso a internet
  echo          - pywin32 incompativel com Python 3.15+ (ajuste requirements.txt^)
  echo.
  pause & exit /b 1
)

REM Sanity check: tenta importar os principais modulos
echo       Testando imports...
"%VENV_PY%" -c "import fastapi, uvicorn, bcrypt, ldap3; print('imports OK')"
if errorlevel 1 ( echo [ERRO] venv ainda nao enxerga as libs & pause & exit /b 1 )

REM --- 6) Libera firewall ---
echo [6/8] Liberando firewall TCP 9100 inbound...
netsh advfirewall firewall delete rule name="Fms247" >nul 2>&1
netsh advfirewall firewall add rule name="Fms247" dir=in action=allow protocol=TCP localport=9100 >nul

REM --- 7) Instala e configura o servico ---
echo [7/8] Registrando servico Windows %NOME%...
"%NSSM%" install %NOME% "%VENV_PY%"
if errorlevel 1 ( echo [ERRO] nssm install falhou & pause & exit /b 1 )
"%NSSM%" set %NOME% AppParameters "-m app"
"%NSSM%" set %NOME% AppDirectory "%APP_DIR%"
"%NSSM%" set %NOME% DisplayName "Fms247 (Monitoramento de Computadores)"
"%NSSM%" set %NOME% Description "Servidor central do Fms247 - http://servidor:9100"
"%NSSM%" set %NOME% Start SERVICE_AUTO_START
"%NSSM%" set %NOME% AppStdout "%DATA_DIR%\logs\service-stdout.log"
"%NSSM%" set %NOME% AppStderr "%DATA_DIR%\logs\service-stderr.log"
"%NSSM%" set %NOME% AppStdoutCreationDisposition 4
"%NSSM%" set %NOME% AppStderrCreationDisposition 4
"%NSSM%" set %NOME% AppThrottle 15000

REM Garante que nao esta disabled (cinto e suspensorio)
sc config %NOME% start= auto >nul

REM --- 8) Inicia e verifica ---
echo [8/8] Iniciando servico...
"%NSSM%" start %NOME%

echo       Aguardando subir (max 20s)...
set WAIT=0
:wait_running
set /a WAIT+=1
for /f "tokens=3" %%s in ('sc query %NOME% ^| find "STATE"') do set STATE=%%s
if "!STATE!"=="RUNNING" goto running_ok
if !WAIT! GEQ 20 goto not_running
timeout /t 1 /nobreak >nul
goto wait_running

:running_ok
echo.
echo ============================================================================
echo  OK - servico Fms247 esta RUNNING apos !WAIT!s.
echo.
echo  Abra:  http://localhost:9100/
echo ============================================================================
pause
exit /b 0

:not_running
echo.
echo ============================================================================
echo  [FALHA] Servico ainda nao esta RUNNING apos 20s - estado atual: !STATE!
echo.
echo  Olhe o erro real:
echo    type "%DATA_DIR%\logs\service-stderr.log"
echo.
echo  Ou rode diagnostico.bat pra capturar tudo em um arquivo.
echo ============================================================================
pause
exit /b 1
