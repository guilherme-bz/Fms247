; ============================================================================
;  Fms247 Agent - Instalador do Cliente
; ----------------------------------------------------------------------------
;  Gera Fms247-Agent-vX.Y.Z-Setup.exe que:
;    - copia Fms247-Agent.exe (gerado pelo PyInstaller) para
;      C:\Program Files\Fms247\Agent\
;    - cria pasta de dados C:\ProgramData\Fms247\Agent\ com config.ini
;    - registra servico Windows Fms247-Agent via NSSM (start automatico)
;    - inicia o servico
;
;  A URL do servidor fica em config.ini (gerado abaixo via [Code]) - por padrao
;  aponta pra http://servidor:9100. Se o cliente tiver que apontar pra outro IP,
;  edite config.ini depois de instalar e reinicie o servico.
;
;  Compilacao:
;    1) Rode build_exe.bat pra gerar dist\Fms247-Agent.exe
;    2) Abra este .iss no Inno Setup 6 (ou iscc.exe installer.iss)
; ============================================================================

#define MyAppName        "Fms247 Agent"
#define MyAppShortName   "Fms247-Agent"
; MyAppVersion pode vir sobrescrita pela linha de comando do ISCC via
; /DMyAppVersion=1.7.1 (build.bat passa automaticamente, lendo do agent.py).
; O valor abaixo eh apenas fallback quando o ISCC roda sem passar /D.
#ifndef MyAppVersion
  #define MyAppVersion "1.7.1"
#endif
#define MyAppPublisher   "Fms247 Contributors"
#define MyServiceName    "Fms247-Agent"
#define MyServerUrl      "http://servidor:9100"

[Setup]
AppId={{F5B6C7D8-2345-6789-ABCD-EF0123456789}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} v{#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={commonpf}\Fms247\Agent
DefaultGroupName=Fms247
DisableProgramGroupPage=yes
DisableDirPage=yes
OutputDir=output
OutputBaseFilename=Fms247-Agent-v{#MyAppVersion}-Setup
SetupIconFile=assets\icone.ico
UninstallDisplayIcon={app}\assets\icone.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64

[Languages]
; 3 idiomas suportados (pt-BR, en, es). Inno Setup auto-seleciona o que bater
; com GetUserDefaultUILanguage(); se nao bater nenhum, abre dialogo de escolha.
Name: "en";                   MessagesFile: "compiler:Default.isl"
Name: "brazilianportuguese";  MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "spanish";              MessagesFile: "compiler:Languages\Spanish.isl"

[CustomMessages]
en.RegisteringService=Registering service...
en.StartingService=Starting Fms247-Agent service...
en.SvcDisplayName=Fms247 Agent
en.SvcDescription=Collects CPU/RAM/disk and sends to the local server (Fms247)
en.IconUninstall=Uninstall Fms247 Agent
en.ConfirmRemoveData=Also remove the data folder (C:\ProgramData\Fms247\Agent)?%nThis deletes the agent token and logs. Choose NO if you plan to reinstall.
en.IniHeader=; Fms247 Agent - local config. With autodiscovery enabled (v1.1.2+),
en.IniHint1=; the agent broadcasts on UDP 9101 to find the server automatically.
en.IniHint2=; "url" below is just a fallback; it gets rewritten on first discovery.

brazilianportuguese.RegisteringService=Registrando servico...
brazilianportuguese.StartingService=Iniciando servico Fms247-Agent...
brazilianportuguese.SvcDisplayName=Fms247 Agent
brazilianportuguese.SvcDescription=Coleta CPU/RAM/disco e envia pro servidor local (Fms247)
brazilianportuguese.IconUninstall=Desinstalar Fms247 Agent
brazilianportuguese.ConfirmRemoveData=Deseja remover TAMBEM a pasta de dados (C:\ProgramData\Fms247\Agent)?%nIsso apaga o token do agente e os logs. Escolha NAO se pretende reinstalar.
brazilianportuguese.IniHeader=; Fms247 Agent - config local. Com autodiscovery (v1.1.2+),
brazilianportuguese.IniHint1=; o agent faz broadcast UDP 9101 pra achar o servidor automaticamente.
brazilianportuguese.IniHint2=; "url" abaixo e so fallback; e reescrito na primeira descoberta.

spanish.RegisteringService=Registrando servicio...
spanish.StartingService=Iniciando servicio Fms247-Agent...
spanish.SvcDisplayName=Fms247 Agent
spanish.SvcDescription=Recolecta CPU/RAM/disco y envia al servidor local (Fms247)
spanish.IconUninstall=Desinstalar Fms247 Agent
spanish.ConfirmRemoveData=Desea remover TAMBIEN la carpeta de datos (C:\ProgramData\Fms247\Agent)?%nEsto borra el token del agente y los logs. Elija NO si planea reinstalar.
spanish.IniHeader=; Fms247 Agent - config local. Con autodiscovery (v1.1.2+),
spanish.IniHint1=; el agente hace broadcast UDP 9101 para hallar el server automaticamente.
spanish.IniHint2=; "url" abajo es solo fallback; se reescribe en el primer descubrimiento.

[Files]
Source: "dist\Fms247-Agent.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "assets\icone.ico";           DestDir: "{app}\assets"; Flags: ignoreversion
Source: "assets\nssm.exe";            DestDir: "{app}\assets"; Flags: ignoreversion

[Dirs]
Name: "{commonappdata}\Fms247\Agent";       Permissions: everyone-modify
Name: "{commonappdata}\Fms247\Agent\logs";  Permissions: everyone-modify

[Icons]
Name: "{group}\{cm:IconUninstall}"; Filename: "{uninstallexe}"

[Code]
// ============================================================================
// Parar o servico ANTES de copiar arquivos (resolve "arquivo em uso" quando e
// uma reinstalacao). Chamado pelo Inno automaticamente antes do [Files].
// ============================================================================
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ResultCode: Integer;
begin
  NeedsRestart := False;
  Result := '';
  Log('FMS: Parando servico Fms247-Agent (se estiver rodando)...');

  // 1) Para pelo gerenciador de servicos - aceita silenciosamente se nao existir
  Exec('sc.exe', 'stop {#MyServiceName}', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);

  // 2) Da um tempinho pro servico encerrar (ate ~5s)
  Sleep(2000);

  // 3) Mata o processo residual (as vezes o psutil.process_iter trava no handle
  //    e o servico fica em "stopping" pra sempre). /F = forca, /T = arvore.
  Exec('taskkill.exe', '/F /T /IM Fms247-Agent.exe', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);

  // 4) Pequeno delay pro Windows liberar o lock do .exe antes do [Files] copiar
  Sleep(1500);

  Log('FMS: Pronto pra copiar arquivos.');
end;

// Grava config.ini apontando pro servidor (editavel depois).
// Comentarios do arquivo ficam no idioma do instalador (via CustomMessages).
procedure WriteConfigIni;
var
  IniPath: String;
begin
  IniPath := ExpandConstant('{commonappdata}\Fms247\Agent\config.ini');
  if not FileExists(IniPath) then begin
    SaveStringToFile(IniPath,
      ExpandConstant('{cm:IniHeader}') + #13#10 +
      ExpandConstant('{cm:IniHint1}')  + #13#10 +
      ExpandConstant('{cm:IniHint2}')  + #13#10 +
      '' + #13#10 +
      '[server]' + #13#10 +
      'url = {#MyServerUrl}' + #13#10 +
      '' + #13#10 +
      '[agent]' + #13#10 +
      'interval_metrics_sec = 60' + #13#10 +
      'interval_events_sec = 300' + #13#10 +
      'interval_update_sec = 3600' + #13#10,
      False);
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then WriteConfigIni;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then begin
    // Mensagem traduzida (ingles/pt-BR/espanhol via CustomMessages do instalador)
    if MsgBox(ExpandConstant('{cm:ConfirmRemoveData}'), mbConfirmation, MB_YESNO) = IDYES then
    begin
      DelTree(ExpandConstant('{commonappdata}\Fms247\Agent'), True, True, True);
    end;
  end;
end;

[Run]
; 1) Garante que o servico esta removido antes de reinstalar (o processo ja foi
;    morto em PrepareToInstall; aqui so limpa o cadastro do servico).
;    Sem skipifsilent: tambem roda em instalacao silenciosa (/SILENT).
Filename: "{app}\assets\nssm.exe"; Parameters: "stop {#MyServiceName}"; Flags: runhidden waituntilterminated
Filename: "{app}\assets\nssm.exe"; Parameters: "remove {#MyServiceName} confirm"; Flags: runhidden waituntilterminated
Filename: "{app}\assets\nssm.exe"; Parameters: "install {#MyServiceName} ""{app}\Fms247-Agent.exe"""; StatusMsg: "{cm:RegisteringService}"; Flags: runhidden waituntilterminated
Filename: "{app}\assets\nssm.exe"; Parameters: "set {#MyServiceName} AppDirectory ""{app}"""; Flags: runhidden waituntilterminated
Filename: "{app}\assets\nssm.exe"; Parameters: "set {#MyServiceName} DisplayName ""{cm:SvcDisplayName}"""; Flags: runhidden waituntilterminated
Filename: "{app}\assets\nssm.exe"; Parameters: "set {#MyServiceName} Description ""{cm:SvcDescription}"""; Flags: runhidden waituntilterminated
Filename: "{app}\assets\nssm.exe"; Parameters: "set {#MyServiceName} Start SERVICE_AUTO_START"; Flags: runhidden waituntilterminated
Filename: "{app}\assets\nssm.exe"; Parameters: "set {#MyServiceName} AppStdout ""{commonappdata}\Fms247\Agent\logs\service.log"""; Flags: runhidden waituntilterminated
Filename: "{app}\assets\nssm.exe"; Parameters: "set {#MyServiceName} AppStderr ""{commonappdata}\Fms247\Agent\logs\service.log"""; Flags: runhidden waituntilterminated
Filename: "{app}\assets\nssm.exe"; Parameters: "start {#MyServiceName}"; StatusMsg: "{cm:StartingService}"; Flags: runhidden waituntilterminated

[UninstallRun]
Filename: "{app}\assets\nssm.exe"; Parameters: "stop {#MyServiceName}"; Flags: runhidden waituntilterminated
Filename: "sc.exe"; Parameters: "stop {#MyServiceName}"; Flags: runhidden waituntilterminated
Filename: "taskkill.exe"; Parameters: "/F /T /IM Fms247-Agent.exe"; Flags: runhidden waituntilterminated
Filename: "{app}\assets\nssm.exe"; Parameters: "remove {#MyServiceName} confirm"; Flags: runhidden waituntilterminated
