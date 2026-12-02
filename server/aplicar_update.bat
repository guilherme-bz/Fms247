@echo off
REM ============================================================================
REM  Fms247 - Aplicar atualizacao de versao (hot-swap) - i18n edition
REM
REM  Mensagens de STATUS ao usuario sao traduzidas via _lang.bat. Logs internos
REM  (ex: "[OK] app.py") ficam em ingles por serem identificadores tecnicos
REM  (nomes de arquivo, flags). Isso mantem o output legivel independente da
REM  lingua do operador e preserva compatibilidade com greps/scripts existentes.
REM ============================================================================
setlocal EnableDelayedExpansion
call "%~dp0_lang.bat"

set "DEST=C:\Program Files\Fms247"
set "SCRIPT_DIR=%~dp0"
set "NSSM=%DEST%\assets\nssm.exe"
set "VENV_PY=%DEST%\venv\Scripts\python.exe"

echo.
if /i "%FMS_LANG%"=="en" (
  echo === Fms247 - Auto hot-swap === [lang=%FMS_LANG%]
  echo Source:      %SCRIPT_DIR%
  echo Destination: %DEST%
) else if /i "%FMS_LANG%"=="es" (
  echo === Fms247 - Hot-swap automatico === [lang=%FMS_LANG%]
  echo Origen:  %SCRIPT_DIR%
  echo Destino: %DEST%
) else (
  echo === Fms247 - Hot-swap automatico === [lang=%FMS_LANG%]
  echo Origem:  %SCRIPT_DIR%
  echo Destino: %DEST%
)
echo.

REM --- Valida que a instalacao existe ---
if not exist "%DEST%\app.py" (
  echo ERROR: %DEST%\app.py not found. Is Fms247 installed here?
  pause & exit /b 1
)
if not exist "%NSSM%" (
  echo ERROR: %NSSM% not found.
  pause & exit /b 1
)
if not exist "%VENV_PY%" (
  echo WARNING: venv python not at %VENV_PY%
  echo          Service may not come up. Run hotfix_servico_pausado.bat after if needed.
  echo.
)

REM --- Para o servico ---
echo [1/4] Stopping service...
"%NSSM%" stop Fms247 >nul 2>&1
timeout /t 2 /nobreak >nul

REM --- Copia todos os arquivos .py + requirements.txt ---
echo [2/4] Copying files...
set COPIADOS=0
set FALTANDO=0
for %%F in (
  app.py
  i18n.py
  labels.py
  dashboard_html.py
  host_html.py
  mac_vendor.py
  database.py
  crypto.py
  scanner.py
  ldap_probe.py
  wmi_probe.py
  retention.py
  requirements.txt
) do (
  if exist "%SCRIPT_DIR%%%F" (
    copy /y "%SCRIPT_DIR%%%F" "%DEST%\" >nul
    if not errorlevel 1 (
      echo     [OK] %%F
      set /a COPIADOS+=1
    ) else (
      echo     [FAIL] %%F
      set /a FALTANDO+=1
    )
  ) else (
    echo     [SKIP] %%F not in source
  )
)
echo     Total: !COPIADOS! files updated, !FALTANDO! failures
if !FALTANDO! GTR 0 (
  echo ERROR: a copy failed - aborting to avoid breaking the service.
  pause & exit /b 1
)

REM Validacao final: todos os .py esperados existem no destino?
set MISSING=
for %%F in (app.py i18n.py labels.py dashboard_html.py host_html.py mac_vendor.py database.py) do (
  if not exist "%DEST%\%%F" set MISSING=!MISSING! %%F
)
if not "!MISSING!"=="" (
  echo ERROR: after copy these files are still missing in %DEST%:
  echo       !MISSING!
  pause & exit /b 1
)

REM --- Atualiza tambem os FONTES DO AGENTE em agent_src\ ---
set "AGENT_SRC_DIR=%SCRIPT_DIR%..\agent"
set "AGENT_DEST_DIR=%DEST%\agent_src"
if exist "%AGENT_SRC_DIR%\agent.py" (
  echo [2b/4] Updating agent sources in %AGENT_DEST_DIR% ...
  if not exist "%AGENT_DEST_DIR%" mkdir "%AGENT_DEST_DIR%"
  copy /y "%AGENT_SRC_DIR%\agent.py"         "%AGENT_DEST_DIR%\" >nul
  copy /y "%AGENT_SRC_DIR%\requirements.txt" "%AGENT_DEST_DIR%\" >nul
  findstr /b "VERSION" "%AGENT_DEST_DIR%\agent.py" > "%TEMP%\fms_agent_v.txt" 2>nul
  set AVER=
  for /f "tokens=2 delims== " %%V in (%TEMP%\fms_agent_v.txt) do set AVER=%%~V
  del "%TEMP%\fms_agent_v.txt" >nul 2>&1
  set AVER=!AVER:"=!
  echo     [OK] agent updated - version !AVER! will be served at /download/agente
) else (
  echo [2b/4] SKIP: %AGENT_SRC_DIR%\agent.py not found - agent not updated
)

REM --- Instala/atualiza deps do requirements.txt no venv ---
if exist "%VENV_PY%" (
  echo [3/4] Installing dependencies from requirements.txt in venv...
  "%VENV_PY%" -m pip install --quiet -r "%DEST%\requirements.txt"
  if errorlevel 1 (
    echo     [WARN] pip install failed. Service will still start but new libs may be missing.
  ) else (
    echo     [OK] deps updated
  )
) else (
  echo [3/4] SKIPPED - venv not found.
)

REM --- Inicia o servico ---
echo [4/4] Starting service...
"%NSSM%" start Fms247 >nul 2>&1
timeout /t 5 /nobreak >nul

REM --- Verifica status ---
echo.
sc query Fms247 | find "STATE"
echo.

REM --- Mostra versao ativa ---
echo Checking active version at http://localhost:9100/api/health ...
powershell -NoProfile -Command "try { (Invoke-RestMethod -Uri http://localhost:9100/api/health -TimeoutSec 5) | ConvertTo-Json } catch { Write-Host '[ERR] no response - check C:\ProgramData\Fms247\logs\' }"

echo.
echo ============================================================================
if /i "%FMS_LANG%"=="en" (
  echo  If RUNNING + version appeared above: success.
  echo  Open the dashboard at http://servidor:9100/
  echo.
  echo  If it failed:
  echo    - run hotfix_servico_pausado.bat as admin ^(recreates the venv^)
  echo    - or check C:\ProgramData\Fms247\logs\service-stderr.log
) else if /i "%FMS_LANG%"=="es" (
  echo  Si aparece RUNNING + version arriba: exito.
  echo  Abra el dashboard en http://servidor:9100/
  echo.
  echo  Si fallo:
  echo    - ejecute hotfix_servico_pausado.bat como admin ^(recrea el venv^)
  echo    - o vea C:\ProgramData\Fms247\logs\service-stderr.log
) else (
  echo  Se apareceu RUNNING + version na resposta: deu certo.
  echo  Abra o painel em http://servidor:9100/
  echo.
  echo  Se deu erro:
  echo    - rode hotfix_servico_pausado.bat como admin ^(recria o venv^)
  echo    - ou veja C:\ProgramData\Fms247\logs\service-stderr.log
)
echo ============================================================================
pause
