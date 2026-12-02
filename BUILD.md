# Build & Deploy — Fms247

Instruções detalhadas para gerar os instaladores e colocar em produção.

## Pré-requisitos

### Na máquina que vai **buildar** os instaladores

- Windows (qualquer versão 10/11/Server 2019+)
- Python 3.11 ou mais novo (pra rodar PyInstaller no build do agente)
- Inno Setup 6 (pra gerar o `.exe` — https://jrsoftware.org/isdl.php)
- Pacotes: `pip install -r agent/requirements.txt` (inclui `pyinstaller`)

### Nos destinos (servidor e workstations que vão rodar o Fms247)

- Windows 10/11/Server 2019+
- **NENHUM pré-requisito externo** — o Setup.exe inclui tudo:
  - `nssm.exe` 2.24 x64 (em `server/assets/nssm.exe` e `agent/assets/nssm.exe`)
  - **Python 3.13.1 Windows installer bundled** (em `server/assets/python-installer.exe`)
    - O instalador do Fms247 detecta Python 3.11+ no sistema primeiro
    - Se não achar, instala o Python bundled em modo silencioso (sem mexer no PATH)
    - Suporta Python 3.11, 3.12, 3.13, 3.14 — usa o que estiver disponível

### Arquivos opcionais em `server/assets/`

- `python-installer.exe` — Python 3.13.x Windows installer (~27 MB).
  - Baixar de: https://www.python.org/ftp/python/3.13.1/python-3.13.1-amd64.exe
  - Renomear para `python-installer.exe` e colocar em `server/assets/`
  - Se omitir, o Setup.exe fica ~5 MB mas exige Python 3.11+ pré-instalado
  - Se incluir, Setup.exe fica ~35 MB mas é totalmente standalone

## Passo 1 — Preparar o Python para o build

Qualquer Python 3.11+ na máquina de build serve (para rodar PyInstaller).
Não é necessário instalar em path específico — `py -3` ou `python` basta.

## Passo 2 — Buildar o servidor

Na pasta `server/`:

```batch
build.bat
```

Isso chama o Inno Setup e gera:

```
server/output/Fms247-v0.1.1-Setup.exe
```

## Passo 3 — Instalar o servidor no servidor local

Clique direito no `.exe` → **Executar como administrador**.

O instalador faz tudo sozinho:

1. Copia o código Python para `C:\Program Files\Fms247\`
2. Cria a pasta `C:\ProgramData\Fms247\` (banco + logs + pacotes do agente)
3. Instala as dependências Python (`pip install -r requirements.txt`)
4. Libera firewall TCP 9100 inbound
5. Registra o serviço Windows `Fms247` via NSSM
6. Inicia o serviço
7. Abre o navegador em `http://localhost:9100`

**Primeira tela** — assistente:

- Criar usuário admin inicial (ex: `admin` + senha ≥6 chars)

Depois de logar, ir em **Credenciais** e cadastrar:

| Nome | Tipo | Usuário | Senha |
|---|---|---|---|
| `ad_bind` | ldap | `formato\suporte` | (senha real) |
| `wmi_default` | windows | `formato\suporte` | (senha real) |

Em **Config**, conferir:

- `subnets` = `192.168.1.0/24` (ou outras, separadas por vírgula)
- `ad_enabled` = `1`
- `ad_domain` = `dominio.local`

Voltar na aba **Overview** e clicar **Varrer** no topo direito. Em ~1 min a tabela de hosts preenche.

## Passo 4 — Buildar o agente (opcional)

Na pasta `agent/`:

```batch
build.bat
```

Isso:

1. Roda `build_exe.bat` — PyInstaller empacota `agent.py` + Python + deps em `dist/Fms247-Agent.exe` (one-file, ~15 MB)
2. Roda o Inno Setup — gera `output/Fms247-Agent-v0.1.1-Setup.exe` (~17 MB)

## Passo 5 — Publicar o instalador do agente

Copie o instalador para o servidor local:

```powershell
# Do computador de build:
Copy-Item .\agente\output\Fms247-Agent-v0.1.1-Setup.exe `
          -Destination \\servidor\c$\ProgramData\Fms247\agentes\

# No servidor local, criar o latest.txt pra ele saber qual é a versão atual:
Set-Content -Path C:\ProgramData\Fms247\agentes\latest.txt -Value "0.1.1"
```

Agora o endpoint `http://servidor:9100/download/agente` redireciona pro `.exe` mais recente.

## Passo 6 — Distribuir o agente nas máquinas

Abrir o dashboard, aba **Agentes**, copiar o link do instalador e mandar pros usuários por chat/e-mail:

> Instala o monitoramento da TI:
> http://servidor:9100/download/agente
> Clique direito → Executar como administrador

Como todos os usuários são admin local, a instalação roda em segundos. O agente aparece na aba Agentes em ~60 s.

## Troubleshooting

### "O servidor não inicia no servidor local"

```powershell
# Ver o log do serviço
Get-Content C:\ProgramData\Fms247\logs\service-stderr.log -Tail 50

# Testar manualmente:
cd "C:\Program Files\Fms247"
& "C:\Program Files\Python314\python.exe" app.py
```

Erros comuns:
- **Serviço entra em "pausa" com exit code 2** (NSSM: `ran for less than 1500 ms`) →
  dependências foram parar no site-packages do usuário em vez do global, por causa
  do PEP 668. Rode o `hotfix_servico_pausado.bat` que está em
  `C:\Program Files\Fms247\`. A v0.1.1 já instala corretamente desde o início.
- `ModuleNotFoundError` → rodou `pip install` como admin? Repete com a flag:
  `& "C:\Program Files\Python314\python.exe" -m pip install --break-system-packages -r requirements.txt`
- Porta 9100 ocupada → mude em `config.ini` + regra de firewall + reinicie

### "Varredura não acha hosts"

- Firewall do Windows bloqueando ICMP de saída do servidor local → liberar
- Hosts de destino bloqueando ICMP de entrada → `netsh advfirewall firewall add rule name="ICMPv4" protocol=icmpv4:8,any dir=in action=allow` (via GPO)

### "AD não popula hosts"

- Credencial `ad_bind` não cadastrada ou errada
- `formato\suporte` sem permissão de leitura no AD (raro — usuários de domínio normalmente têm)
- Teste manual com `ldap3`:
  ```powershell
  & "C:\Program Files\Python314\python.exe" -c "from ldap3 import Server, Connection; c = Connection(Server('dominio.local'), user='suporte@dominio.local', password='SUA_SENHA', auto_bind=True); print('OK')"
  ```

### "WMI não coleta de nenhuma máquina"

- Credencial `wmi_default` errada ou firewall do cliente bloqueando DCOM (porta 135 + dinâmicas)
- No cliente, verificar: `netsh advfirewall firewall show rule name="Windows Management Instrumentation (DCOM-In)"`
- Se bloqueado, GPO: Computer Configuration → Policies → Windows Settings → Security Settings → Windows Defender Firewall → Rules → predefined "Windows Management Instrumentation" → Allow

### "Agente não aparece no dashboard após instalar"

```powershell
# No cliente:
Get-Content C:\ProgramData\Fms247\Agent\logs\agent-*.log -Tail 30
```

Causas comuns:
- URL do servidor local errada em `C:\ProgramData\Fms247\Agent\config.ini` → corrigir e `Restart-Service Fms247-Agent`
- Norton 360 bloqueando o `.exe` → adicionar exclusão em `C:\Program Files\Fms247\Agent\`
- Firewall do cliente bloqueando saída pra 9100 → liberar

## Atualizações

Para publicar uma nova versão:

1. Incrementar `VERSION` em `server/app.py`, `server/installer.iss` e `server/database.py` (se o schema mudou)
2. Rodar `server/build.bat`
3. No servidor local, rodar o novo Setup — ele para o serviço, atualiza os arquivos, reinicia
4. (Opcional) Para o agente: incrementar `VERSION` em `agent/agent.py` e `agent/installer.iss`, buildar, copiar pra `agentes/`, atualizar `latest.txt`
