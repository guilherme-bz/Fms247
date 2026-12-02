@echo off
REM ============================================================================
REM  Fms247 - Build do instalador do servidor (Inno Setup) - i18n edition
REM ============================================================================
REM  Le a versao direto de VERSION = "x.y.z" no app.py (fonte unica de verdade),
REM  passa como /DMyAppVersion pro ISCC. Gera output\Fms247-vX.Y.Z-Setup.exe
REM  com o nome e metadados corretos.
REM
REM  Mensagens exibidas pro usuario sao traduzidas (pt/en/es) via _lang.bat,
REM  que detecta o locale do Windows. Pra forcar outro idioma:
REM      set FMS_LANG=en & build.bat
REM ============================================================================

cd /d "%~dp0"

call "%~dp0_lang.bat"

set ISCC="C:\Program Files (x86)\Inno Setup 6\iscc.exe"

if not exist %ISCC% (
  echo %_M_ERR_INNO% %ISCC%
  echo %_M_ERR_INNO_DL%
  pause
  exit /b 1
)

if not exist assets\nssm.exe (
  echo %_M_ERR_NSSM% assets\nssm.exe
  echo %_M_ERR_NSSM_DL%
  pause
  exit /b 1
)

REM --- Extrai versao do app.py ---
REM Usa arquivo temporario em vez de 'findstr | for' pra evitar escape de aspas
REM no comando (que foi o motivo do "A sintaxe do comando esta incorreta" na v1.10.7).
set VERSION=
findstr /b "VERSION" app.py > "%TEMP%\fms_ver.txt"
for /f "tokens=2 delims== " %%V in (%TEMP%\fms_ver.txt) do set VERSION=%%~V
del "%TEMP%\fms_ver.txt" >nul 2>&1
REM Remove aspas remanescentes
set VERSION=%VERSION:"=%

if "%VERSION%"=="" (
  echo %_M_ERR_VER_EMPTY% ^(app.py^).
  echo        %_M_ERR_VER_HINT%
  pause
  exit /b 1
)

echo.
echo ============================================================================
echo  %_M_VER_DETECTED% %VERSION%  [lang=%FMS_LANG%]
echo ============================================================================
echo.

REM --- Sanity check: confere que todos os .py estao em installer.iss ou wildcard ---
REM Se algum arquivo .py novo nao foi adicionado ao [Files], o servico vai
REM dar ModuleNotFoundError no destino. Aviso aqui antes de buildar.
findstr /c:"Source: \"*.py\"" installer.iss >nul 2>&1
if errorlevel 1 (
  echo [AVISO] installer.iss nao usa wildcard "*.py" em [Files].
  echo         Conferindo lista manual contra arquivos reais...
  for %%F in (*.py) do (
    findstr /c:"Source: \"%%F\"" installer.iss >nul 2>&1
    if errorlevel 1 (
      echo [ERRO] %%F existe em server\ mas NAO esta em installer.iss [Files]
      echo        Adicione:  Source: "%%F"; DestDir: "{app}"; Flags: ignoreversion
      pause & exit /b 1
    )
  )
  echo        [OK] todos os .py estao listados.
) else (
  echo [OK] installer.iss usa wildcard - novos .py entram automaticamente.
)

if not exist output mkdir output

echo %_M_COMPILING%%VERSION% ...
%ISCC% /DMyAppVersion=%VERSION% installer.iss
if errorlevel 1 (
  pause
  exit /b 1
)

echo.
echo ============================================================================
echo  %_M_OK_INSTALLER% output\Fms247-v%VERSION%-Setup.exe
echo ============================================================================
pause
