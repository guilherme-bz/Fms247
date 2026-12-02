@echo off
REM ============================================================================
REM  Fms247 Agent - build do executavel standalone via PyInstaller
REM ============================================================================
REM  Gera dist\Fms247-Agent.exe (one-file, ~15 MB) auto-contido com Python
REM  e todas as dependencias. Esse .exe e o que o instalador Inno Setup embala.
REM
REM  Detecta Python 3.11+ automaticamente (3.14 -> 3.13 -> 3.12 -> 3.11) via
REM  Program Files e py launcher. Se nao achar, instala o Python bundled
REM  em assets\python-installer.exe (o mesmo que o Setup.exe usa).
REM ============================================================================

setlocal EnableDelayedExpansion
cd /d "%~dp0"

call "%~dp0_lang.bat" 2>nul

set PY_INSTALLER=%~dp0assets\python-installer.exe

REM --- Detecta Python 3.11+ ---
set PY=
for %%V in (314 313 312 311) do (
  if not defined PY (
    if exist "C:\Program Files\Python%%V\python.exe" set PY="C:\Program Files\Python%%V\python.exe"
  )
)
if not defined PY (
  where py >nul 2>&1 && (
    for %%V in (3.14 3.13 3.12 3.11) do (
      if not defined PY (
        for /f "delims=" %%P in ('py -%%V -c "import sys;print(sys.executable)" 2^>nul') do set PY="%%P"
      )
    )
  )
)

REM Fallback: instala o bundled
if not defined PY (
  if exist "%PY_INSTALLER%" (
    echo [0/3] Python 3.11+ nao encontrado. Instalando Python 3.13 bundled...
    "%PY_INSTALLER%" /quiet InstallAllUsers=1 PrependPath=0 Include_launcher=1 Include_pip=1 Include_test=0 Shortcuts=0
    if errorlevel 1 ( echo [ERRO] instalacao do Python falhou & pause & exit /b 1 )
    for %%V in (313 314 312 311) do (
      if not defined PY (
        if exist "C:\Program Files\Python%%V\python.exe" set PY="C:\Program Files\Python%%V\python.exe"
      )
    )
  )
)

if not defined PY (
  echo [ERRO] Nenhum Python 3.11+ encontrado.
  echo        Instale Python 3.11+ de python.org, OU
  echo        coloque python-3.13.x-amd64.exe em %PY_INSTALLER%
  pause & exit /b 1
)

echo Using Python: %PY%
echo.

echo [1/3] Verificando/instalando dependencias (psutil, requests, pyinstaller)...
REM --break-system-packages: obrigatorio desde Python 3.13 (PEP 668)
REM --disable-pip-version-check: evita o "pip update available" ruidoso
REM --user NAO usar: PyInstaller precisa ser importavel pelo python em modo -m
%PY% -m pip install --break-system-packages --disable-pip-version-check --upgrade -r requirements.txt
if errorlevel 1 (
  echo       [AVISO] 1a tentativa falhou - tentando sem cache...
  %PY% -m pip install --break-system-packages --disable-pip-version-check --no-cache-dir --upgrade -r requirements.txt
  if errorlevel 1 ( echo FALHOU pip install & pause & exit /b 1 )
)

REM Valida que PyInstaller foi instalado
%PY% -c "import PyInstaller" 2>nul
if errorlevel 1 (
  echo [ERRO] PyInstaller nao importavel apos install.
  echo        Possiveis causas:
  echo          - Sem internet / proxy bloqueou PyPI
  echo          - Antivirus em quarentena
  echo        Tente manualmente:  %PY% -m pip install --break-system-packages pyinstaller
  pause & exit /b 1
)

echo.
echo [2/3] Limpando build anterior...
if exist dist rmdir /s /q dist
if exist build rmdir /s /q build
if exist __pycache__ rmdir /s /q __pycache__

echo.
echo [3/3] Gerando executavel (one-file)...
%PY% -m PyInstaller --onefile ^
  --name Fms247-Agent ^
  --icon assets\icone.ico ^
  --console ^
  --noconfirm ^
  agent.py
if errorlevel 1 ( echo FALHOU pyinstaller & pause & exit /b 1 )

if not exist dist\Fms247-Agent.exe (
  echo [ERRO] dist\Fms247-Agent.exe nao foi gerado
  pause & exit /b 1
)

echo.
echo ============================================================================
echo  OK - executavel gerado em:  dist\Fms247-Agent.exe
echo.
echo  Proximo passo: compilar o instalador com Inno Setup abrindo installer.iss
echo  (ou simplesmente rodar build.bat na pasta agent\)
echo ============================================================================
pause
