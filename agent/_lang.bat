@echo off
REM ============================================================================
REM  Fms247 - Detecao de idioma + catalogo de mensagens pros .bat
REM ----------------------------------------------------------------------------
REM  Chame no inicio de qualquer script:
REM      call "%~dp0_lang.bat"
REM  Isso detecta o locale do Windows (pt-BR, en-US, es-ES) e exporta FMS_LANG
REM  (pt|en|es), depois define todas as variaveis _M_* traduzidas.
REM
REM  Pra forcar um idioma, seta FMS_LANG antes:
REM      set FMS_LANG=en
REM      call _lang.bat
REM
REM  Detecao via LCID do locale do usuario, mapeado pra 3 idiomas suportados:
REM    0416 -> pt-BR     0409 -> en-US    040a/0c0a -> es-ES/MX
REM  Default (locale desconhecido): en.
REM ----------------------------------------------------------------------------
REM  Como adicionar nova mensagem:
REM    1. Escolha um nome: _M_SOMETHING
REM    2. Adicione nas 3 secoes :lang_pt / :lang_en / :lang_es
REM    3. Use no .bat via  %_M_SOMETHING%
REM ============================================================================

REM Se FMS_LANG ja veio setado por fora, respeita e pula deteccao
if not "%FMS_LANG%"=="" goto :set_messages

REM --- Deteccao via reg query (nao precisa de wmic, mais rapido) ---
REM HKCU\Control Panel\International\Locale e' um LCID de 8 digitos hex.
set _LCID=
for /f "tokens=3" %%L in ('reg query "HKCU\Control Panel\International" /v Locale 2^>nul ^| find "Locale"') do set _LCID=%%L

set FMS_LANG=en
if /i "%_LCID%"=="00000416" set FMS_LANG=pt
if /i "%_LCID%"=="00000409" set FMS_LANG=en
if /i "%_LCID%"=="0000040a" set FMS_LANG=es
if /i "%_LCID%"=="00000c0a" set FMS_LANG=es
if /i "%_LCID%"=="0000080a" set FMS_LANG=es
REM Variacoes pt-PT tambem viram pt
if /i "%_LCID%"=="00000816" set FMS_LANG=pt

set _LCID=

:set_messages
if /i "%FMS_LANG%"=="pt" goto :lang_pt
if /i "%FMS_LANG%"=="es" goto :lang_es
goto :lang_en

REM ============================================================================
:lang_pt
set _M_ERR_INNO=[ERRO] Inno Setup nao encontrado em
set _M_ERR_INNO_DL=Baixe de https://jrsoftware.org/isdl.php
set _M_ERR_NSSM=[ERRO] nssm.exe nao encontrado em
set _M_ERR_NSSM_DL=Baixe o nssm de https://nssm.cc/release/nssm-2.24.zip e coloque win64\nssm.exe em assets\nssm.exe
set _M_ERR_PYTHON=[ERRO] Python nao encontrado em
set _M_ERR_PYTHON_HINT=Instale o Python 3.14 em "C:\Program Files\Python314\" antes.
set _M_ERR_VER_EMPTY=[ERRO] Nao consegui extrair VERSION
set _M_ERR_VER_HINT=Confira que ha uma linha tipo: VERSION = "1.11.0"
set _M_ERR_VENV=[ERRO] falha ao criar venv
set _M_ERR_PIP=[ERRO] pip install falhou
set _M_VER_DETECTED=Versao detectada:
set _M_COMPILING=Compilando installer.iss com MyAppVersion=
set _M_OK_INSTALLER=OK - Instalador gerado em
set _M_STEP_STOP=Parando e removendo servico antigo (se existir)...
set _M_STEP_MKDATA=Criando pasta de dados em
set _M_STEP_VENV=Criando virtualenv em
set _M_STEP_VENV_EXISTS=        venv ja existe, removendo pra reinstalar limpo...
set _M_STEP_PIP_UP=Atualizando pip do venv...
set _M_STEP_PIP_INST=Instalando dependencias no venv...
set _M_STEP_FW=Liberando firewall TCP 9100 inbound...
set _M_STEP_SVC=Registrando e iniciando servico
set _M_STEP_WAIT=Aguardando 5s pra confirmar que subiu...
set _M_FINAL_OK=Se apareceu RUNNING acima, acesse:
set _M_FINAL_FAIL=Se continuar PAUSED ou STOPPED:
set _M_FINAL_DIAG=    1. Rode diagnostico.bat (vai capturar tudo em um arquivo)
set _M_FINAL_LOG_PREFIX=    2. Olhe:  type
goto :eof

REM ============================================================================
:lang_en
set _M_ERR_INNO=[ERROR] Inno Setup not found at
set _M_ERR_INNO_DL=Download it from https://jrsoftware.org/isdl.php
set _M_ERR_NSSM=[ERROR] nssm.exe not found at
set _M_ERR_NSSM_DL=Download nssm from https://nssm.cc/release/nssm-2.24.zip and place win64\nssm.exe in assets\nssm.exe
set _M_ERR_PYTHON=[ERROR] Python not found at
set _M_ERR_PYTHON_HINT=Install Python 3.14 at "C:\Program Files\Python314\" first.
set _M_ERR_VER_EMPTY=[ERROR] Could not extract VERSION
set _M_ERR_VER_HINT=Check that there is a line like: VERSION = "1.11.0"
set _M_ERR_VENV=[ERROR] venv creation failed
set _M_ERR_PIP=[ERROR] pip install failed
set _M_VER_DETECTED=Detected version:
set _M_COMPILING=Compiling installer.iss with MyAppVersion=
set _M_OK_INSTALLER=OK - Installer generated at
set _M_STEP_STOP=Stopping and removing existing service (if any)...
set _M_STEP_MKDATA=Creating data folder at
set _M_STEP_VENV=Creating virtualenv at
set _M_STEP_VENV_EXISTS=        venv already exists, removing for a clean reinstall...
set _M_STEP_PIP_UP=Upgrading venv pip...
set _M_STEP_PIP_INST=Installing dependencies in venv...
set _M_STEP_FW=Opening firewall TCP 9100 inbound...
set _M_STEP_SVC=Registering and starting service
set _M_STEP_WAIT=Waiting 5s to confirm the service came up...
set _M_FINAL_OK=If RUNNING appears above, open:
set _M_FINAL_FAIL=If it stays PAUSED or STOPPED:
set _M_FINAL_DIAG=    1. Run diagnostico.bat (captures everything to a file)
set _M_FINAL_LOG_PREFIX=    2. Check:  type
goto :eof

REM ============================================================================
:lang_es
set _M_ERR_INNO=[ERROR] Inno Setup no encontrado en
set _M_ERR_INNO_DL=Descargue de https://jrsoftware.org/isdl.php
set _M_ERR_NSSM=[ERROR] nssm.exe no encontrado en
set _M_ERR_NSSM_DL=Descargue nssm de https://nssm.cc/release/nssm-2.24.zip y ponga win64\nssm.exe en assets\nssm.exe
set _M_ERR_PYTHON=[ERROR] Python no encontrado en
set _M_ERR_PYTHON_HINT=Instale Python 3.14 en "C:\Program Files\Python314\" primero.
set _M_ERR_VER_EMPTY=[ERROR] No se pudo extraer VERSION
set _M_ERR_VER_HINT=Verifique que exista una linea tipo: VERSION = "1.11.0"
set _M_ERR_VENV=[ERROR] fallo al crear venv
set _M_ERR_PIP=[ERROR] pip install fallo
set _M_VER_DETECTED=Version detectada:
set _M_COMPILING=Compilando installer.iss con MyAppVersion=
set _M_OK_INSTALLER=OK - Instalador generado en
set _M_STEP_STOP=Deteniendo y removiendo servicio anterior (si existe)...
set _M_STEP_MKDATA=Creando carpeta de datos en
set _M_STEP_VENV=Creando virtualenv en
set _M_STEP_VENV_EXISTS=        venv ya existe, removiendo para reinstalar limpio...
set _M_STEP_PIP_UP=Actualizando pip del venv...
set _M_STEP_PIP_INST=Instalando dependencias en el venv...
set _M_STEP_FW=Abriendo firewall TCP 9100 entrada...
set _M_STEP_SVC=Registrando e iniciando servicio
set _M_STEP_WAIT=Esperando 5s para confirmar que levanto...
set _M_FINAL_OK=Si aparece RUNNING arriba, abra:
set _M_FINAL_FAIL=Si queda PAUSED o STOPPED:
set _M_FINAL_DIAG=    1. Ejecute diagnostico.bat (captura todo en un archivo)
set _M_FINAL_LOG_PREFIX=    2. Vea:  type
goto :eof
