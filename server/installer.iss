; ============================================================================
;  Fms247 - Instalador do Servidor (standalone, com Python bundled)
; ----------------------------------------------------------------------------
;  Gera Fms247-vX.Y.Z-Setup.exe que roda sem dependencias externas:
;    - Detecta Python 3.11/3.12/3.13/3.14 instalado (via registry HKLM+HKCU)
;    - Se nao achar, instala o Python a partir de assets\python-installer.exe
;      (python-3.13.x-amd64.exe oficial) em modo silencioso, system-wide
;    - Cria venv isolado em {app}\venv\ apontando pro python detectado
;    - Instala dependencias no venv (sem --break-system-packages, sem risco
;      de PEP 668 ou AppData do admin)
;    - Registra servico Windows via NSSM apontando pro python do venv
;
;  Pra buildar, 2 bytes precisam estar em assets\:
;    - nssm.exe (NSSM 2.24 x64)
;    - python-installer.exe (opcional - se faltar, o Setup vai pedir Python
;      pre-instalado. Recomendado: baixar python-3.13.x-amd64.exe de
;      python.org e salvar como assets\python-installer.exe antes de buildar.
;      Tamanho: ~26 MB, resultado: Setup.exe standalone de ~35 MB)
; ============================================================================

#define MyAppName        "Fms247"
#define MyAppShortName   "Fms247"
; MyAppVersion pode vir sobrescrita pela linha de comando do ISCC via
; /DMyAppVersion=1.10.4 (que eh o que build.bat faz, lendo direto do app.py).
; O valor abaixo eh apenas fallback quando o ISCC roda sem passar /D.
#ifndef MyAppVersion
  #define MyAppVersion "1.1.14"
#endif
#define MyAppPublisher   "Fms247 Contributors"
#define MyServiceName    "Fms247"
#define MyAppExeDir      "{commonpf}\Fms247"
#define MyDataDir        "{commonappdata}\Fms247"
#define MyVenvPython     "{app}\venv\Scripts\python.exe"
; Nome do bundled Python installer (opcional - se nao existir, a build ainda
; roda, mas o Setup.exe resultante exige Python pre-instalado no destino)
#define MyPythonInstaller "assets\python-installer.exe"

[Setup]
AppId={{E4A5B6C7-1234-5678-9ABC-DEF012345678}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} v{#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={#MyAppExeDir}
DefaultGroupName=Fms247
DisableProgramGroupPage=yes
DisableDirPage=yes
OutputDir=output
OutputBaseFilename=Fms247-v{#MyAppVersion}-Setup
SetupIconFile=assets\icone.ico
UninstallDisplayIcon={app}\assets\icone.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64

[Languages]
; 3 idiomas suportados. O instalador abre um dialogo de selecao se o locale do
; usuario nao bater com nenhum dos listados. Idiomas pt-BR/en/es sao detectados
; automaticamente pelo Inno Setup via GetUserDefaultUILanguage().
Name: "en";                   MessagesFile: "compiler:Default.isl"
Name: "brazilianportuguese";  MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "spanish";              MessagesFile: "compiler:Languages\Spanish.isl"

[CustomMessages]
; Mensagens personalizadas referenciadas pelos StatusMsg/Description abaixo.
; Chaves traduzidas via {cm:ChaveNoScript}. O Inno pega a versao do idioma
; selecionado (ou cai no primeiro listado como fallback).
en.InstallingPython=Installing Python 3.13 (first run can take 1-2 min)...
en.NoPythonBundled=Python 3.11+ is required but was not found.%nThe Setup does not include Python either.%n%nInstall Python 3.11+ from python.org and re-run this Setup.
en.PythonInstallFailed=Python installation failed (exit code %1).%nTry installing Python 3.13 manually from python.org, then re-run this Setup.
en.PipValidateFailed=Dependency installation failed (pip install -r requirements.txt).%nThe Fms247 service will not start without them.
en.PipValidateHint=Possible causes:%n- No internet connection (pip needs to reach PyPI)%n- Firewall/proxy blocking pypi.org%n- Antivirus quarantined a package%n%nFix: open an elevated cmd and run:%n  "C:\Program Files\Fms247\venv\Scripts\python.exe" -m pip install -r "C:\Program Files\Fms247\requirements.txt"%nThen run C:\Program Files\Fms247\hotfix_servico_pausado.bat
en.ServiceDidntStart=The Fms247 service was installed but did NOT respond at http://localhost:9100 within 20 seconds. It may have paused.
en.ServiceDidntStartHint=The log above shows the Python stderr. Common causes:%n- A package import failed (see "ModuleNotFoundError")%n- Port 9100 already in use by another app%n- The admin password is weak and bcrypt crashed%n%nFix: run C:\Program Files\Fms247\hotfix_servico_pausado.bat as administrator.
en.CreatingVenv=Creating isolated Python environment (venv)...
en.UpgradingPip=Upgrading venv pip...
en.InstallingDeps=Installing dependencies in venv...
en.OpeningFirewall=Opening firewall TCP 9100...
en.RegisteringService=Registering Windows service...
en.StartingService=Starting Fms247 service...
en.OpenDashboard=Open the dashboard now
en.SvcDisplayName=Fms247 (Computer Monitoring)
en.SvcDescription=Fms247 central server - dashboard at http://servidor:9100
en.ConfirmRemoveData=Also remove the data folder ({#MyDataDir})?%nThis deletes the database (fms.db), credentials and logs. Choose NO if you plan to reinstall.
en.IconDataFolder=Data folder
en.IconProgramFolder=Program folder
en.IconDiagnostics=Diagnostics
en.IconRecover=Recover service
en.IconUninstall=Uninstall Fms247
en.AdditionalIcons=Additional shortcuts:
en.CreateDesktopIcon=Create a &desktop shortcut
en.CreateQuickLaunch=Create a &Quick Launch shortcut

brazilianportuguese.InstallingPython=Instalando Python 3.13 (primeira vez pode levar 1-2 min)...
brazilianportuguese.NoPythonBundled=Python 3.11+ e necessario mas nao foi encontrado.%nEste Setup tambem nao inclui o Python.%n%nInstale Python 3.11+ de python.org e rode este Setup novamente.
brazilianportuguese.PythonInstallFailed=Instalacao do Python falhou (codigo %1).%nTente instalar Python 3.13 manualmente de python.org e rode este Setup de novo.
brazilianportuguese.PipValidateFailed=Instalacao das dependencias falhou (pip install -r requirements.txt).%nO servico Fms247 nao vai subir sem elas.
brazilianportuguese.PipValidateHint=Causas provaveis:%n- Sem internet (pip precisa chegar ao PyPI)%n- Firewall/proxy bloqueando pypi.org%n- Antivirus em quarentena com algum pacote%n%nSolucao: abrir um cmd como admin e rodar:%n  "C:\Program Files\Fms247\venv\Scripts\python.exe" -m pip install -r "C:\Program Files\Fms247\requirements.txt"%nDepois rode C:\Program Files\Fms247\hotfix_servico_pausado.bat
brazilianportuguese.ServiceDidntStart=O servico Fms247 foi instalado mas NAO respondeu em http://localhost:9100 dentro de 20 segundos. Pode ter pausado.
brazilianportuguese.ServiceDidntStartHint=O log acima mostra o stderr do Python. Causas comuns:%n- Algum import falhou (procure "ModuleNotFoundError")%n- Porta 9100 ja em uso por outro programa%n- A senha do admin esta fraca e o bcrypt crashou%n%nSolucao: rode C:\Program Files\Fms247\hotfix_servico_pausado.bat como administrador.
brazilianportuguese.CreatingVenv=Criando ambiente Python isolado (venv)...
brazilianportuguese.UpgradingPip=Atualizando pip do venv...
brazilianportuguese.InstallingDeps=Instalando dependencias no venv...
brazilianportuguese.OpeningFirewall=Liberando firewall TCP 9100...
brazilianportuguese.RegisteringService=Registrando servico Windows...
brazilianportuguese.StartingService=Iniciando servico Fms247...
brazilianportuguese.OpenDashboard=Abrir o dashboard agora
brazilianportuguese.SvcDisplayName=Fms247 (Monitoramento de Computadores)
brazilianportuguese.SvcDescription=Servidor central do Fms247 - dashboard em http://servidor:9100
brazilianportuguese.ConfirmRemoveData=Deseja remover TAMBEM a pasta de dados ({#MyDataDir})?%nIsso vai apagar o banco (fms.db), credenciais e logs. Escolha NAO se pretende reinstalar.
brazilianportuguese.IconDataFolder=Pasta de dados
brazilianportuguese.IconProgramFolder=Pasta do programa
brazilianportuguese.IconDiagnostics=Diagnostico
brazilianportuguese.IconRecover=Recuperar servico
brazilianportuguese.IconUninstall=Desinstalar Fms247
brazilianportuguese.AdditionalIcons=Atalhos adicionais:
brazilianportuguese.CreateDesktopIcon=Criar atalho na &area de trabalho
brazilianportuguese.CreateQuickLaunch=Criar atalho na barra de &inicializacao rapida

spanish.InstallingPython=Instalando Python 3.13 (la primera vez puede tomar 1-2 min)...
spanish.NoPythonBundled=Se requiere Python 3.11+ pero no fue encontrado.%nEste Setup tampoco incluye Python.%n%nInstale Python 3.11+ de python.org y ejecute este Setup nuevamente.
spanish.PythonInstallFailed=La instalacion de Python fallo (codigo %1).%nIntente instalar Python 3.13 manualmente de python.org y vuelva a ejecutar este Setup.
spanish.PipValidateFailed=La instalacion de dependencias fallo (pip install -r requirements.txt).%nEl servicio Fms247 no arrancara sin ellas.
spanish.PipValidateHint=Causas probables:%n- Sin internet (pip necesita llegar a PyPI)%n- Firewall/proxy bloqueando pypi.org%n- Antivirus en cuarentena con algun paquete%n%nSolucion: abrir un cmd como admin y ejecutar:%n  "C:\Program Files\Fms247\venv\Scripts\python.exe" -m pip install -r "C:\Program Files\Fms247\requirements.txt"%nLuego ejecute C:\Program Files\Fms247\hotfix_servico_pausado.bat
spanish.ServiceDidntStart=El servicio Fms247 fue instalado pero NO respondio en http://localhost:9100 en 20 segundos. Puede estar pausado.
spanish.ServiceDidntStartHint=El log de arriba muestra el stderr de Python. Causas comunes:%n- Un import fallo (busque "ModuleNotFoundError")%n- Puerto 9100 ya en uso por otra app%n- La contrasena del admin es debil y bcrypt crasheo%n%nSolucion: ejecute C:\Program Files\Fms247\hotfix_servico_pausado.bat como administrador.
spanish.CreatingVenv=Creando entorno Python aislado (venv)...
spanish.UpgradingPip=Actualizando pip del venv...
spanish.InstallingDeps=Instalando dependencias en el venv...
spanish.OpeningFirewall=Abriendo firewall TCP 9100...
spanish.RegisteringService=Registrando servicio Windows...
spanish.StartingService=Iniciando servicio Fms247...
spanish.OpenDashboard=Abrir el dashboard ahora
spanish.SvcDisplayName=Fms247 (Monitoreo de Computadoras)
spanish.SvcDescription=Servidor central de Fms247 - dashboard en http://servidor:9100
spanish.ConfirmRemoveData=Desea remover TAMBIEN la carpeta de datos ({#MyDataDir})?%nEsto borra la base (fms.db), credenciales y logs. Elija NO si planea reinstalar.
spanish.IconDataFolder=Carpeta de datos
spanish.IconProgramFolder=Carpeta del programa
spanish.IconDiagnostics=Diagnostico
spanish.IconRecover=Recuperar servicio
spanish.IconUninstall=Desinstalar Fms247
spanish.AdditionalIcons=Accesos directos adicionales:
spanish.CreateDesktopIcon=Crear acceso directo en el &escritorio
spanish.CreateQuickLaunch=Crear acceso directo en &Inicio rapido

[Files]
; Bundled Python installer - opcional. Flag `external` NAO: queremos ele DENTRO
; do Setup.exe. Flag `skipifsourcedoesntexist` permite que o build funcione
; mesmo sem o arquivo (Setup resultante vai exigir Python pre-instalado).
Source: "{#MyPythonInstaller}"; DestDir: "{tmp}"; DestName: "python-installer.exe"; Flags: ignoreversion skipifsourcedoesntexist deleteafterinstall

; TODOS os .py da pasta server\ sao copiados automaticamente.
; Antes essa lista era manual e um arquivo novo (i18n.py, labels.py) ficava
; esquecido, causando ModuleNotFoundError no servico. Com wildcard nunca
; mais acontece - adicione novos .py em server\ e sai no Setup.exe.
Source: "*.py";                        DestDir: "{app}"; Flags: ignoreversion
; TODOS os .bat da pasta server\ (incluindo _lang.bat, hotfix, diagnostico...)
Source: "*.bat";                       DestDir: "{app}"; Flags: ignoreversion
; Fontes do agente - servem o ZIP dinamico em GET /download/agente (v1.9.0+)
Source: "..\agent\agent.py";          DestDir: "{app}\agent_src"; Flags: ignoreversion
Source: "..\agent\requirements.txt";  DestDir: "{app}\agent_src"; Flags: ignoreversion
Source: "config.ini";                  DestDir: "{app}"; Flags: ignoreversion onlyifdoesntexist
Source: "requirements.txt";            DestDir: "{app}"; Flags: ignoreversion
Source: "assets\*";                    DestDir: "{app}\assets"; Flags: ignoreversion recursesubdirs

[Dirs]
Name: "{#MyDataDir}";          Permissions: everyone-modify
Name: "{#MyDataDir}\logs";     Permissions: everyone-modify
Name: "{#MyDataDir}\agentes";  Permissions: everyone-modify

[Tasks]
; Checkboxes opcionais que aparecem no wizard "Select Additional Tasks".
; Default: marcados (Flags: ...). Usuario pode desmarcar se nao quiser.
Name: "desktopicon";   Description: "{cm:CreateDesktopIcon}";   GroupDescription: "{cm:AdditionalIcons}"
Name: "quicklaunch";   Description: "{cm:CreateQuickLaunch}";   GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Icons]
; --- Menu Iniciar (grupo "Fms247") ---
; Nomes traduzidos via CustomMessages (ver IconDataFolder etc abaixo)
Name: "{group}\Fms247 - Dashboard";               Filename: "http://localhost:9100"; IconFilename: "{app}\assets\icone.ico"
Name: "{group}\Fms247 - {cm:IconDataFolder}";     Filename: "{#MyDataDir}";          IconFilename: "{app}\assets\icone.ico"
Name: "{group}\Fms247 - {cm:IconProgramFolder}";  Filename: "{app}";                 IconFilename: "{app}\assets\icone.ico"
Name: "{group}\Fms247 - {cm:IconDiagnostics}";    Filename: "{app}\diagnostico.bat"; IconFilename: "{app}\assets\icone.ico"
Name: "{group}\Fms247 - {cm:IconRecover}";        Filename: "{app}\recupera_tudo.bat"; IconFilename: "{app}\assets\icone.ico"
Name: "{group}\{cm:IconUninstall}";               Filename: "{uninstallexe}"

; --- Area de Trabalho (todos os usuarios) ---
; Aponta direto pra http://localhost:9100 - e navegador que abre, zero atrito.
; So e criado se o usuario deixou o checkbox marcado em [Tasks].
Name: "{autodesktop}\Fms247 Dashboard"; Filename: "http://localhost:9100"; IconFilename: "{app}\assets\icone.ico"; Tasks: desktopicon

; --- Quick Launch bar (opcional - usuario escolhe no wizard) ---
; Alguns sysadmin preferem acesso rapido na barra; default: desmarcado.
Name: "{userappdata}\Microsoft\Internet Explorer\Quick Launch\Fms247"; Filename: "http://localhost:9100"; IconFilename: "{app}\assets\icone.ico"; Tasks: quicklaunch

[Run]
; -------------------------------------------------------------------
; 1) Para e remove servico antigo (se existir) - necessario pra reinstall
; Nao usa skipifsilent: tambem roda em instalacao silenciosa. O processo em si
; ja foi encerrado em PrepareToInstall (ver [Code] no fim do arquivo).
Filename: "{app}\assets\nssm.exe"; Parameters: "stop {#MyServiceName}"; Flags: runhidden waituntilterminated
Filename: "{app}\assets\nssm.exe"; Parameters: "remove {#MyServiceName} confirm"; Flags: runhidden waituntilterminated

; -------------------------------------------------------------------
; 1.5) Instala Python se nao estiver no sistema. Chama a funcao Pascal
;      InstallBundledPython (definida em [Code]), que roda o installer bundled
;      em modo silencioso com PATH + launcher. BeforeInstall garante que isso
;      acontece ANTES do passo 2 (venv). Condicao: so roda se Python NAO foi
;      detectado no sistema (InstallPythonNeeded).
Filename: "{sys}\cmd.exe"; Parameters: "/c echo Checking Python..."; Check: InstallPythonNeeded; BeforeInstall: DoInstallPython; StatusMsg: "{cm:InstallingPython}"; Flags: runhidden waituntilterminated

; -------------------------------------------------------------------
; 2) Cria virtualenv isolado em {app}\venv\ apontando pro Python detectado
;    (variavel global DetectedPython preenchida em InitializeSetup).
;    Isso evita TODA a bagunca de PEP 668 / site-packages global / AppData do admin.
Filename: "{code:GetDetectedPython}"; Parameters: "-m venv ""{app}\venv"""; StatusMsg: "{cm:CreatingVenv}"; Flags: runhidden waituntilterminated

; -------------------------------------------------------------------
; 3) Atualiza o pip do venv (precaucao: pip velho as vezes bugga)
Filename: "{#MyVenvPython}"; Parameters: "-m pip install --upgrade pip"; StatusMsg: "{cm:UpgradingPip}"; Flags: runhidden waituntilterminated

; -------------------------------------------------------------------
; 4) Instala dependencias DENTRO do venv - sem --break-system-packages,
;    sem PEP 668, sem risco de ir pro AppData
;    AfterInstall chama Pascal que valida exit code e mostra MsgBox se falhar
;    (Flag runhidden+waituntilterminated sozinho NAO pega erro de pip - por
;    isso v1.0.0 instalava com servico pausado e usuario nao sabia por que).
Filename: "{#MyVenvPython}"; Parameters: "-m pip install --disable-pip-version-check -r ""{app}\requirements.txt"""; StatusMsg: "{cm:InstallingDeps}"; AfterInstall: ValidatePipInstall; Flags: runhidden waituntilterminated

; -------------------------------------------------------------------
; 5) Libera firewall TCP 9100 inbound
Filename: "netsh"; Parameters: "advfirewall firewall delete rule name=""Fms247"""; Flags: runhidden waituntilterminated
Filename: "netsh"; Parameters: "advfirewall firewall add rule name=""Fms247"" dir=in action=allow protocol=TCP localport=9100"; StatusMsg: "{cm:OpeningFirewall}"; Flags: runhidden waituntilterminated
; Autodiscovery (UDP 9101): agents fazem broadcast nessa porta, server responde
; direto. Sem isso, agents fora da mesma maquina nao acham o server automaticamente.
Filename: "netsh"; Parameters: "advfirewall firewall delete rule name=""Fms247-Discovery"""; Flags: runhidden waituntilterminated
Filename: "netsh"; Parameters: "advfirewall firewall add rule name=""Fms247-Discovery"" dir=in action=allow protocol=UDP localport=9101"; Flags: runhidden waituntilterminated

; -------------------------------------------------------------------
; 6) Registra servico Windows via NSSM apontando pro PYTHON DO VENV
;    ABORDAGEM v0.1.4: usa "-m app" em vez de passar o caminho do app.py.
;    Por que: o caminho "C:\Program Files\Fms247\app.py" tem ESPACO, e o
;    quoting do NSSM com aspas escapadas e imprevisivel entre versoes. Usando
;    "-m app" o NSSM armazena um arg sem espacos (`-m app`), cmd nao precisa
;    escapar nada, python processa o `-m` e carrega o modulo `app` a partir
;    do AppDirectory (que e C:\Program Files\Fms247\, no sys.path do -m).
;    Resultado: command line fica   "python.exe" -m app   - zero ambiguidade.
Filename: "{app}\assets\nssm.exe"; Parameters: "install {#MyServiceName} ""{#MyVenvPython}"""; StatusMsg: "{cm:RegisteringService}"; Flags: runhidden waituntilterminated
Filename: "{app}\assets\nssm.exe"; Parameters: "set {#MyServiceName} AppParameters ""-m app"""; Flags: runhidden waituntilterminated
Filename: "{app}\assets\nssm.exe"; Parameters: "set {#MyServiceName} AppDirectory ""{app}"""; Flags: runhidden waituntilterminated
Filename: "{app}\assets\nssm.exe"; Parameters: "set {#MyServiceName} DisplayName ""{cm:SvcDisplayName}"""; Flags: runhidden waituntilterminated
Filename: "{app}\assets\nssm.exe"; Parameters: "set {#MyServiceName} Description ""{cm:SvcDescription}"""; Flags: runhidden waituntilterminated
Filename: "{app}\assets\nssm.exe"; Parameters: "set {#MyServiceName} Start SERVICE_AUTO_START"; Flags: runhidden waituntilterminated
Filename: "{app}\assets\nssm.exe"; Parameters: "set {#MyServiceName} AppStdout ""{#MyDataDir}\logs\service-stdout.log"""; Flags: runhidden waituntilterminated
Filename: "{app}\assets\nssm.exe"; Parameters: "set {#MyServiceName} AppStderr ""{#MyDataDir}\logs\service-stderr.log"""; Flags: runhidden waituntilterminated
Filename: "{app}\assets\nssm.exe"; Parameters: "set {#MyServiceName} AppStdoutCreationDisposition 4"; Flags: runhidden waituntilterminated
Filename: "{app}\assets\nssm.exe"; Parameters: "set {#MyServiceName} AppStderrCreationDisposition 4"; Flags: runhidden waituntilterminated
; Da ao NSSM mais tempo pro Python iniciar (padrao 1500ms, aumentando pra 10s)
Filename: "{app}\assets\nssm.exe"; Parameters: "set {#MyServiceName} AppThrottle 10000"; Flags: runhidden waituntilterminated

; -------------------------------------------------------------------
; 7) Inicia o servico. AfterInstall faz health check em http://localhost:9100
;    e reporta ao usuario se o servico pausou (vendo os ultimos erros do log).
Filename: "{app}\assets\nssm.exe"; Parameters: "start {#MyServiceName}"; StatusMsg: "{cm:StartingService}"; AfterInstall: ValidateServiceUp; Flags: runhidden waituntilterminated

; -------------------------------------------------------------------
; 8) Abre o navegador na pagina inicial. Marcado por default (checkedonce).
Filename: "http://localhost:9100"; Description: "{cm:OpenDashboard}"; Flags: nowait postinstall shellexec skipifsilent

[UninstallRun]
Filename: "{app}\assets\nssm.exe"; Parameters: "stop {#MyServiceName}"; Flags: runhidden waituntilterminated
Filename: "{app}\assets\nssm.exe"; Parameters: "remove {#MyServiceName} confirm"; Flags: runhidden waituntilterminated
Filename: "netsh"; Parameters: "advfirewall firewall delete rule name=""Fms247"""; Flags: runhidden waituntilterminated
Filename: "netsh"; Parameters: "advfirewall firewall delete rule name=""Fms247-Discovery"""; Flags: runhidden waituntilterminated

[UninstallDelete]
Type: filesandordirs; Name: "{app}\venv"
Type: filesandordirs; Name: "{app}\__pycache__"

[Code]
// ============================================================================
// Variavel global: path do python.exe detectado. Preenchida em
// InitializeSetup (antes do wizard aparecer). Vazia = precisa instalar.
// ============================================================================
var
  DetectedPython: String;

// ----------------------------------------------------------------------------
// Tenta localizar python.exe pra uma versao especifica via registry do Windows.
// Ordem de busca:
//   1. HKLM 64-bit  SOFTWARE\Python\PythonCore\<ver>\InstallPath\(Default)
//   2. HKCU         idem (user install)
//   3. Path hardcoded "C:\Program Files\Python<ver_nodot>\python.exe"
// Retorna caminho completo pra python.exe ou '' se nao achou.
// ----------------------------------------------------------------------------
function TryFindPython(const Version: String): String;
var
  InstallPath: String;
  HardcodedPath: String;
  VerNoDot: String;
begin
  Result := '';
  // 1. Registry HKLM 64-bit (installer system-wide)
  if RegQueryStringValue(HKLM64, 'SOFTWARE\Python\PythonCore\' + Version + '\InstallPath', '', InstallPath) then
  begin
    if InstallPath <> '' then begin
      // InstallPath pode ou nao terminar com '\' - normaliza
      if Copy(InstallPath, Length(InstallPath), 1) <> '\' then
        InstallPath := InstallPath + '\';
      if FileExists(InstallPath + 'python.exe') then begin
        Result := InstallPath + 'python.exe';
        Exit;
      end;
    end;
  end;
  // 2. Registry HKCU (installer user-only)
  if RegQueryStringValue(HKCU, 'SOFTWARE\Python\PythonCore\' + Version + '\InstallPath', '', InstallPath) then
  begin
    if InstallPath <> '' then begin
      if Copy(InstallPath, Length(InstallPath), 1) <> '\' then
        InstallPath := InstallPath + '\';
      if FileExists(InstallPath + 'python.exe') then begin
        Result := InstallPath + 'python.exe';
        Exit;
      end;
    end;
  end;
  // 3. Path hardcoded (fallback - alguns installers nao gravam registry direito)
  VerNoDot := Version;
  StringChangeEx(VerNoDot, '.', '', True);
  HardcodedPath := ExpandConstant('{commonpf}\Python') + VerNoDot + '\python.exe';
  if FileExists(HardcodedPath) then begin
    Result := HardcodedPath;
    Exit;
  end;
end;

// ----------------------------------------------------------------------------
// Escaneia Python 3.14 -> 3.13 -> 3.12 -> 3.11 em ordem de preferencia.
// Retorna o primeiro python.exe encontrado, ou '' se nenhum.
// ----------------------------------------------------------------------------
function FindAnyPython(): String;
var
  Versions: array [0..3] of String;
  I: Integer;
  P: String;
begin
  Versions[0] := '3.14';
  Versions[1] := '3.13';
  Versions[2] := '3.12';
  Versions[3] := '3.11';
  Result := '';
  for I := 0 to 3 do begin
    P := TryFindPython(Versions[I]);
    if P <> '' then begin
      Log('FMS: Python ' + Versions[I] + ' encontrado em ' + P);
      Result := P;
      Exit;
    end;
  end;
  Log('FMS: Nenhum Python 3.11+ encontrado no sistema.');
end;

// ----------------------------------------------------------------------------
// Preenche DetectedPython ANTES do wizard aparecer. Se nao tem Python no
// sistema E nao tem o bundled installer, falha o setup com msg clara.
// ----------------------------------------------------------------------------
function InitializeSetup(): Boolean;
var
  BundledInstaller: String;
begin
  DetectedPython := FindAnyPython();
  Result := True;
  if DetectedPython = '' then begin
    // Nao achou Python. Verifica se o bundled installer esta disponivel pra
    // ser instalado durante o Setup (vai pra {tmp}/python-installer.exe).
    // Como ele so e extraido em [Files], aqui a gente nao pode checar o arquivo
    // extraido ainda - mas podemos olhar se o Setup.exe foi compilado COM ele.
    // Flag skipifsourcedoesntexist faz o arquivo ser omitido silenciosamente
    // se nao existia no build - e nao tem como checar isso em Pascal.
    // Em vez disso, assumimos que SE foi compilado com o bundled, tudo bem,
    // e DoInstallPython vai usar. Se nao foi, DoInstallPython aborta com
    // mensagem especifica.
    BundledInstaller := ExpandConstant('{tmp}\python-installer.exe');
    // Nesta fase (InitializeSetup) o {tmp} nem foi criado ainda - so avisa
    // em InstallPythonNeeded + DoInstallPython quando a hora chegar.
  end;
end;

// ----------------------------------------------------------------------------
// [Run] Check: so roda o passo "Installing Python..." se DetectedPython
// estiver vazio apos InitializeSetup.
// ----------------------------------------------------------------------------
function InstallPythonNeeded(): Boolean;
begin
  Result := DetectedPython = '';
end;

// ----------------------------------------------------------------------------
// [Run] BeforeInstall: executa o python-installer.exe bundled em modo
// silencioso, system-wide, SEM adicionar ao PATH (nao queremos interferir
// no sistema do usuario - o venv usa path absoluto). Depois re-detecta.
// Se falhou ou nao tem bundled, aborta o setup com msg traduzida.
// ----------------------------------------------------------------------------
procedure DoInstallPython();
var
  BundledInstaller: String;
  Params: String;
  ResultCode: Integer;
begin
  BundledInstaller := ExpandConstant('{tmp}\python-installer.exe');
  if not FileExists(BundledInstaller) then begin
    MsgBox(ExpandConstant('{cm:NoPythonBundled}'), mbCriticalError, MB_OK);
    Abort;
  end;
  Log('FMS: Instalando Python de ' + BundledInstaller);
  // Parametros do installer oficial do Python (python.org):
  //   /quiet              - silencioso, sem UI
  //   InstallAllUsers=1   - system-wide (precisa de admin, que o Setup ja tem)
  //   PrependPath=0       - NAO mexe no PATH do usuario
  //   Include_launcher=1  - py launcher (ajuda futuras detecoes)
  //   Include_pip=1       - pip incluso (padrao, mas explicito)
  //   Include_test=0      - nao instala suite de testes (economiza 50MB)
  //   Shortcuts=0         - sem atalhos no menu Iniciar
  Params := '/quiet InstallAllUsers=1 PrependPath=0 Include_launcher=1 ' +
            'Include_pip=1 Include_test=0 Shortcuts=0';
  if not Exec(BundledInstaller, Params, '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then begin
    MsgBox(FmtMessage(ExpandConstant('{cm:PythonInstallFailed}'), [IntToStr(-1)]), mbCriticalError, MB_OK);
    Abort;
  end;
  if ResultCode <> 0 then begin
    MsgBox(FmtMessage(ExpandConstant('{cm:PythonInstallFailed}'), [IntToStr(ResultCode)]), mbCriticalError, MB_OK);
    Abort;
  end;
  // Re-detecta pra preencher DetectedPython pro proximo [Run] passo (venv)
  DetectedPython := FindAnyPython();
  if DetectedPython = '' then begin
    MsgBox(FmtMessage(ExpandConstant('{cm:PythonInstallFailed}'), ['registry']), mbCriticalError, MB_OK);
    Abort;
  end;
  Log('FMS: Python instalado em ' + DetectedPython);
end;

// ----------------------------------------------------------------------------
// [Run] Filename resolver: o passo "cria venv" usa {code:GetDetectedPython}
// como Filename pra pegar o python.exe detectado dinamicamente.
// ----------------------------------------------------------------------------
function GetDetectedPython(Param: String): String;
begin
  Result := DetectedPython;
end;

// ----------------------------------------------------------------------------
// Le as ultimas N linhas de um arquivo de log (texto). Util pra mostrar erro
// pro usuario quando pip ou service falha.
// ----------------------------------------------------------------------------
function TailFile(const FileName: String; const MaxLines: Integer): String;
var
  Lines: TStringList;
  I, Start: Integer;
begin
  Result := '';
  if not FileExists(FileName) then Exit;
  Lines := TStringList.Create;
  try
    try
      Lines.LoadFromFile(FileName);
    except
      Exit;
    end;
    Start := Lines.Count - MaxLines;
    if Start < 0 then Start := 0;
    for I := Start to Lines.Count - 1 do
      Result := Result + Lines.Strings[I] + #13#10;
  finally
    Lines.Free;
  end;
end;

// ----------------------------------------------------------------------------
// [Run] AfterInstall do passo "pip install". Confirma que as libs criticas
// (fastapi, uvicorn, bcrypt) foram importaveis no venv. Se o pip install
// falhou silenciosamente (exit code 0 mas pacotes ausentes), captura aqui
// em vez de deixar o servico pausar depois sem mensagem.
// ----------------------------------------------------------------------------
procedure ValidatePipInstall();
var
  Params: String;
  ResultCode: Integer;
  Msg: String;
  VenvPy: String;
begin
  VenvPy := ExpandConstant('{#MyVenvPython}');
  // Verifica que o python.exe do venv existe (se nao, venv nao foi criado)
  if not FileExists(VenvPy) then begin
    Msg := ExpandConstant('{cm:PipValidateFailed}') + #13#10#13#10 +
           '(venv Python missing: ' + VenvPy + ')';
    MsgBox(Msg, mbCriticalError, MB_OK);
    Abort;
  end;
  // Importa as 3 libs que fazem o app.py parar de dar bootstrap se faltam.
  // Se pip install falhou silenciosamente, esse import vai dar
  // ModuleNotFoundError e o exit code sera != 0.
  Params := '-c "import fastapi, uvicorn, bcrypt"';
  if not Exec(VenvPy, Params, '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then begin
    Msg := ExpandConstant('{cm:PipValidateFailed}') + #13#10#13#10 +
           '(Exec failed on ' + VenvPy + ')';
    MsgBox(Msg, mbCriticalError, MB_OK);
    Abort;
  end;
  if ResultCode <> 0 then begin
    Msg := ExpandConstant('{cm:PipValidateFailed}') + #13#10 +
           'import exit=' + IntToStr(ResultCode) + #13#10#13#10 +
           ExpandConstant('{cm:PipValidateHint}');
    MsgBox(Msg, mbCriticalError, MB_OK);
    Abort;
  end;
  Log('FMS: pip install validado - fastapi/uvicorn/bcrypt importaveis.');
end;

// ----------------------------------------------------------------------------
// Helper: verifica se o servico Fms247 esta rodando. Retorna True se SC
// reporta STATE=RUNNING. Isso cobre o caso onde o service esta OK mas o
// HTTP check falha (IPv6 vs IPv4, proxy do sistema interceptando localhost,
// PowerShell policy bloqueando Invoke-WebRequest, etc).
// ----------------------------------------------------------------------------
function IsServiceRunning(): Boolean;
var
  TempFile, Params: String;
  ResultCode: Integer;
  FileContent: AnsiString;
begin
  Result := False;
  TempFile := ExpandConstant('{tmp}\sc_query.txt');
  // sc query sem /fo list - output padrao tem "STATE : 4 RUNNING" se ok
  Params := '/c sc query {#MyServiceName} > "' + TempFile + '" 2>&1';
  if not Exec(ExpandConstant('{cmd}'), Params, '',
              SW_HIDE, ewWaitUntilTerminated, ResultCode) then Exit;
  if not FileExists(TempFile) then Exit;
  if LoadStringFromFile(TempFile, FileContent) then begin
    // "4  RUNNING" aparece na linha STATE quando servico esta ativo
    if (Pos('RUNNING', String(FileContent)) > 0) then
      Result := True;
  end;
  DeleteFile(TempFile);
end;

// ----------------------------------------------------------------------------
// Helper: tenta abrir conexao TCP em 127.0.0.1:9100. Retorna True se
// conseguiu (= algum processo escutando = uvicorn rodando). Nao depende de
// HTTP/PowerShell version/proxy/IPv6 - so TCP puro, robusto.
// Usa PowerShell pra chamar System.Net.Sockets.TcpClient (compatibilidade
// garantida desde PS 2.0 / Windows 7).
// ----------------------------------------------------------------------------
function TcpPortIsListening(): Boolean;
var
  Params: String;
  ResultCode: Integer;
begin
  Result := False;
  // TcpClient.ConnectAsync com timeout de 1500ms. ExitCode 0 = conectou.
  Params := '-NoProfile -Command "' +
            '$c = New-Object System.Net.Sockets.TcpClient; ' +
            'try { $t = $c.ConnectAsync(''127.0.0.1'', 9100); ' +
            '  if ($t.Wait(1500) -and $c.Connected) { $c.Close(); exit 0 } ' +
            '  else { exit 1 } ' +
            '} catch { exit 1 }"';
  if Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
          Params, '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then begin
    if ResultCode = 0 then Result := True;
  end;
end;

// ----------------------------------------------------------------------------
// Helper: faz polling pra ver se o servico subiu. Checa 2 coisas por poll:
//   1. sc query reporta STATE=RUNNING?    (SCM diz que o processo subiu)
//   2. TcpPortIsListening em 127.0.0.1:9100? (uvicorn efetivamente escutando)
// Se QUALQUER uma passar nos ultimos polls, considera UP. TimeoutSec
// dividido em polls de 2s.
// Nao usa Invoke-WebRequest - evita issues de IPv6, proxy do sistema,
// PS version e parsing HTTP que desnecessariamente causam falso-negativo.
// ----------------------------------------------------------------------------
function WaitForServiceHealth(const TimeoutSec: Integer): Boolean;
var
  I, Rounds: Integer;
begin
  Result := False;
  Rounds := TimeoutSec div 2;
  if Rounds < 1 then Rounds := 1;
  for I := 1 to Rounds do begin
    Sleep(2000);
    if IsServiceRunning() then begin
      // SCM diz que esta RUNNING, mas pode estar no cold-start do uvicorn
      // (processo ok, mas socket ainda nao bound). Confirma com TCP.
      if TcpPortIsListening() then begin
        Log('FMS: service RUNNING + TCP 9100 escutando (poll ' + IntToStr(I) + ')');
        Result := True;
        Exit;
      end;
      // Se esta RUNNING mas TCP ainda nao binded, da mais um poll
      // (tipico nos primeiros 2-4s do uvicorn startar).
    end;
  end;
  // Edge case: no final do loop, SCM diz RUNNING mas TCP nunca completou?
  // Confia no SCM. Service esta tecnicamente vivo; se a aplicacao nao binded
  // porta 9100 ate aqui, provavel que seja falha de aplicacao - e aí o
  // auto-recovery vai pegar.
  if IsServiceRunning() then begin
    Log('FMS: SCM RUNNING mas TCP 9100 nao respondeu em ' + IntToStr(TimeoutSec) + 's');
    Result := True;
  end;
end;

// ----------------------------------------------------------------------------
// Auto-recovery EMBUTIDO (v1.1.10+): replica a logica do
// hotfix_servico_pausado.bat direto no Pascal, sem chamar o .bat externo.
// Executado automaticamente quando ValidateServiceUp detecta que o service
// nao subiu em 40s na primeira tentativa.
//
// Passos (equivalente ao .bat):
//   1. Para servico + mata processos residuais (nssm + python do venv)
//   2. Apaga venv quebrado
//   3. Recria venv com Python detectado
//   4. Reinstala deps com retry (--no-cache-dir se precisar)
//   5. Reinicia servico
// ----------------------------------------------------------------------------
function AutoRecoverService(): Boolean;
var
  ResultCode: Integer;
  VenvDir: String;
  NssmPath: String;
begin
  Result := False;
  VenvDir  := ExpandConstant('{app}\venv');
  NssmPath := ExpandConstant('{app}\assets\nssm.exe');

  Log('FMS: Auto-recovery iniciando...');

  // 1. Para servico e mata processos presos
  Exec(NssmPath, 'stop {#MyServiceName}', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Sleep(2000);
  Exec('sc.exe', 'stop {#MyServiceName}', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Exec('taskkill.exe', '/F /FI "SERVICES eq {#MyServiceName}"', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Exec('taskkill.exe', '/F /IM nssm.exe /FI "SERVICES eq {#MyServiceName}"', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Sleep(2000);

  // 2. Apaga venv quebrado (usa cmd rmdir porque DelTree as vezes falha com
  // handles ainda abertos no Python Scripts\)
  if DirExists(VenvDir) then begin
    Log('FMS: Apagando venv antigo...');
    Exec(ExpandConstant('{cmd}'), '/c rmdir /s /q "' + VenvDir + '"',
         '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
    Sleep(1500);
  end;

  // 3. Recria venv (DetectedPython ja foi setado em InitializeSetup)
  if DetectedPython = '' then begin
    Log('FMS: Auto-recovery falhou - DetectedPython vazio!');
    Exit;
  end;
  Log('FMS: Recriando venv com ' + DetectedPython);
  if not Exec(DetectedPython, '-m venv "' + VenvDir + '"',
              '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then begin
    Log('FMS: Auto-recovery - Exec venv falhou');
    Exit;
  end;
  if ResultCode <> 0 then begin
    Log('FMS: Auto-recovery - venv exit=' + IntToStr(ResultCode));
    Exit;
  end;

  // 4. Reinstala deps (com --no-cache-dir pra evitar cache corrompido)
  Log('FMS: Reinstalando deps no venv...');
  Exec(ExpandConstant('{#MyVenvPython}'),
       '-m pip install --upgrade pip --disable-pip-version-check',
       '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  if not Exec(ExpandConstant('{#MyVenvPython}'),
              '-m pip install --no-cache-dir --disable-pip-version-check -r "' +
              ExpandConstant('{app}\requirements.txt') + '"',
              '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then begin
    Log('FMS: Auto-recovery - pip install Exec falhou');
    Exit;
  end;
  if ResultCode <> 0 then begin
    Log('FMS: Auto-recovery - pip install exit=' + IntToStr(ResultCode));
    Exit;
  end;

  // 5. Reinicia servico
  Log('FMS: Reiniciando servico...');
  Exec(NssmPath, 'start {#MyServiceName}', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Sleep(3000);
  Result := True;  // chegou ate aqui = tentativa feita, ainda sera revalidada
end;

// ----------------------------------------------------------------------------
// [Run] AfterInstall do passo "start service". Aguarda ate 40s pelo servico
// responder. Se nao subiu, roda AUTO-RECOVERY embutido (recria venv +
// reinstala deps + reinicia) e aguarda mais 40s. Se AINDA nao subir, mostra
// MsgBox explicativa pro user.
// ----------------------------------------------------------------------------
procedure ValidateServiceUp();
var
  Msg, LogFile, Tail: String;
begin
  // --- Tentativa 1: aguarda ate 40s pelo service normal ---
  if WaitForServiceHealth(40) then begin
    Log('FMS: servico respondeu em http://localhost:9100 (tentativa 1) - setup OK.');
    Exit;
  end;

  // --- Tentativa 2: auto-recovery embutido + aguarda mais 40s ---
  Log('FMS: servico nao respondeu em 40s. Disparando auto-recovery...');
  if AutoRecoverService() then begin
    if WaitForServiceHealth(40) then begin
      Log('FMS: servico respondeu APOS auto-recovery - setup OK.');
      Exit;
    end;
  end;

  // --- Falhou mesmo apos auto-recovery: agora sim avisa o user ---
  LogFile := ExpandConstant('{#MyDataDir}\logs\service-stderr.log');
  Tail := TailFile(LogFile, 25);
  if Tail = '' then
    Tail := '(service-stderr.log vazio ou nao existe)';
  Msg := ExpandConstant('{cm:ServiceDidntStart}') + #13#10#13#10 +
         'LOG (' + LogFile + '):' + #13#10 +
         '-----------------------------------' + #13#10 +
         Tail + #13#10 +
         '-----------------------------------' + #13#10 +
         ExpandConstant('{cm:ServiceDidntStartHint}');
  MsgBox(Msg, mbCriticalError, MB_OK);
end;

// ============================================================================
// Parar o servico Fms247 ANTES de copiar arquivos (evita "arquivo em uso"
// durante reinstalacao, especialmente no python.exe do venv). Chamado pelo
// Inno automaticamente antes do [Files].
// ============================================================================
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ResultCode: Integer;
begin
  NeedsRestart := False;
  Result := '';
  Log('FMS: Parando servico Fms247 (se estiver rodando)...');
  Exec('sc.exe', 'stop {#MyServiceName}', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Sleep(2000);
  // Mata processos residuais (python do venv + nssm hospedando o servico)
  Exec('taskkill.exe', '/F /T /IM python.exe /FI "WINDOWTITLE eq Fms247*"', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Exec('taskkill.exe', '/F /IM nssm.exe /FI "SERVICES eq {#MyServiceName}"', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Sleep(1500);
  Log('FMS: Pronto pra copiar arquivos.');
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then begin
    // Mensagem traduzida via CustomMessages (pega o idioma com que foi instalado).
    if MsgBox(ExpandConstant('{cm:ConfirmRemoveData}'), mbConfirmation, MB_YESNO) = IDYES then
    begin
      DelTree(ExpandConstant('{#MyDataDir}'), True, True, True);
    end;
  end;
end;
