# Fms247

**Sistema leve de monitoramento de redes Windows (24/7) em Python puro.**

> 🌐 **Leia em:** [English](README.md) · **Português** · _Español em breve_

Fms247 é um servidor FastAPI + agentes Windows que entrega o essencial do que
você encontra em Zabbix, PRTG ou Pandora FMS, só que configurado em minutos,
sem licença e sem Java. Projetado pra escritórios/fábricas com entre 10 e 300
hosts Windows, impressoras, switches, DVRs e IoT na mesma rede.

![license](https://img.shields.io/badge/license-Apache%202.0-blue)
![python](https://img.shields.io/badge/python-3.11%2B-blue)
![windows](https://img.shields.io/badge/platform-Windows-lightgrey)
[![latest](https://img.shields.io/github/v/release/guilherme-bz/Fms247?label=download)](https://github.com/guilherme-bz/Fms247/releases/latest)

> **Status**: v1.1.x — primeira série pública. Usado em produção desde 2026.
> Ver [CHANGELOG.md](CHANGELOG.md) pro histórico de desenvolvimento.

---

## ⬇️ Baixar e instalar (sem compilar nada)

Para quem só quer **usar** o Fms247, baixe os instaladores prontos da página
de releases — eles são standalone (incluem Python, nssm, tudo):

<p align="center">  <a href="https://github.com/guilherme-bz/Fms247/releases/latest/download/Fms247-Setup.exe">    <img src="https://img.shields.io/badge/⬇️%20Download%20Server-Latest-brightgreen?style=for-the-badge" alt="Download server installer" />  </a>  <a href="https://github.com/guilherme-bz/Fms247/releases/latest/download/Fms247-Agent-Setup.exe">    <img src="https://img.shields.io/badge/⬇️%20Download%20Agent-Latest-blue?style=for-the-badge" alt="Download agent installer" />  </a></p>Clicou e começou o download direto. Também disponível em [GitHub Releases](https://github.com/guilherme-bz/Fms247/releases/latest) pra ver histórico de versões e SHA256.

**No servidor** (1 máquina Windows que fica no ar 24/7):
1. Baixa `Fms247-vX.Y.Z-Setup.exe` (~35 MB)
2. Dá duplo clique → Avançar → Instalar → Abrir dashboard
3. Cria o admin na tela de setup → pronto, dashboard em `http://localhost:9100`

**Nas workstations/servidores monitorados** (máquinas a serem monitoradas):
1. Do dashboard, aba "Agentes" → "Baixar ZIP" (ou baixa `Fms247-Agent-vX.Y.Z-Setup.exe` da releases)
2. Roda como admin em cada máquina — o agent descobre o servidor sozinho (UDP broadcast)

Dispositivos sem agente (switches, impressoras, câmeras) são monitorados por
ping/WMI automaticamente após o primeiro scan.

### Verificar integridade (opcional)

Cada release traz os hashes SHA256 dos `.exe`. Compare com o seu download:

```powershell
Get-FileHash .\Fms247-v1.1.14-Setup.exe -Algorithm SHA256
```

---

## Features principais

**Descoberta**
- Varredura ARP + ping + DNS reverso da rede local
- Classificação automática em 15+ categorias (servidor, estação, impressora,
  switch, firewall, access point, câmera, DVR, VoIP, Raspberry Pi, IoT etc)
- Enriquecimento via OUI do IEEE (identifica fabricante pelo MAC)
- Consulta LDAP ao Active Directory pra puxar OU/computador

**Monitoramento**
- **Agentes nativos Windows** (Python 3.11+, serviço via NSSM) reportando a
  cada 1 min: CPU, RAM, disco, uptime, usuários logados, top 10 processos,
  **Windows Event Log** (BSOD, Kernel-Power, falhas de disco/driver)
- **WMI remoto** opcional pra máquinas sem agente (CPU/RAM/disco/OS)
- Ping contínuo pra classificar como online/offline
- Preserva histórico de 24h de snapshots de processos pra análise forense

**Dashboard**
- Overview com KPIs (hosts total, online, offline, agentes ativos)
- Hosts com atenção automático (CPU/RAM/disco ≥ 85% ou offline)
- Página de detalhe por host: gauges, charts 2h/24h/7d, top-10 procs,
  histórico de eventos, **diagnóstico de último travamento** (correlaciona
  gap de checkin + Event Log do Windows)
- Etiquetas com QR code (4 formatos incluindo A4 grid 3×8 com guias de corte)
- Modo escuro/claro
- Aba Agentes, Credenciais (DPAPI), Descoberta, Config
- **Dashboard trilíngue** (PT/EN/ES)

**Operação**
- Zero dependências pesadas: `fastapi`, `uvicorn`, `bcrypt`, `wmi`, `pywin32`,
  `ldap3`, `qrcode`. Banco SQLite.
- Hot-swap: um `aplicar_update.bat` atualiza sem downtime perceptível
- Retention automática (métricas 7d, eventos 180d — configurável)
- Sessão web de 30 dias, cookie se renova a cada request

---

## Screenshots

_(screenshots em `docs/screenshots/` — contribua uma do seu deploy!)_

---

## Como funciona (arquitetura)

```
  [ Agente Windows ]  ---POST---> [ Servidor Fms247 ]  <---HTTP---  [ Admin Browser ]
   (cada estação)                 (FastAPI + SQLite)                 (Dashboard)
       |                              |
       +- CPU, RAM, disco             +- Scan ARP/ICMP da rede
       +- uptime, procs               +- WMI remoto (se tiver cred)
       +- Event Log do Windows        +- LDAP ao AD (opcional)
       +- hwinfo (CPU model, etc)     +- Classificação heurística
       |                              +- Retention diário
       +- re-enroll automático
```

- Agente é um serviço Windows (`nssm.exe`) rodando `python agent.py` dentro
  de um venv
- Servidor é um serviço Windows também, atende em `http://<server>:9100`
- Comunicação HTTP, token por agente (gerado no enroll)
- Banco único em `C:\ProgramData\Fms247\fms.db`

---

## Instalação — opções

### 🙂 Jeito simples: baixar e instalar (acima)

Veja a seção **⬇️ Baixar e instalar** no topo deste README. Não precisa
nada extra.

### 🛠️ Jeito dev: compilar do código fonte

Só se você quer **modificar** o Fms247 ou auditar antes de rodar.
Requer Windows + Python 3.11+ + [Inno Setup 6](https://jrsoftware.org/isdl.php).

```cmd
git clone https://github.com/guilherme-bz/Fms247.git
cd Fms247\server
build.bat
```

Gera `output\Fms247-vX.Y.Z-Setup.exe` idêntico ao da release.
Detalhes em [BUILD.md](BUILD.md).

### Credencial WMI (opcional — pra hosts sem agente)

Depois de instalar, se quer monitorar hosts sem instalar agent neles
(switches, estações antigas), em **Credenciais → Nova credencial**:
- Nome: `wmi_default`
- Usuário: `.\administrator` (ou `DOMINIO\usuario`)
- Senha: a senha

Pra conta local no Windows habilite UAC Remote Restrictions na máquina
monitorada:
```cmd
reg add HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System /v LocalAccountTokenFilterPolicy /t REG_DWORD /d 1 /f
```

---

## Requisitos

| Componente | Versão mínima | Notas |
|---|---|---|
| Python | 3.11 | Testado em 3.11, 3.12, 3.13, 3.14 |
| Windows (servidor) | Server 2019 / Win10 20H2 | Serviço via NSSM |
| Windows (agentes) | 10 / Server 2016 | Precisa Python no PATH |
| Rede | LAN plana ou roteada | Agentes precisam alcançar `http://server:9100` |
| Portas | 9100/TCP (painel), 135/TCP (WMI opcional), 9101/UDP (discovery) | |

---

## Contribuindo

Contribuições são bem-vindas! Veja [CONTRIBUTING.md](CONTRIBUTING.md) pra:
- Como abrir issues (bug report / feature request)
- Como abrir pull requests
- Convenções de código e commit
- Setup do ambiente de desenvolvimento

Problemas de segurança: **não** abra issue — veja [SECURITY.md](SECURITY.md).

---

## 💛 Apoie o projeto

O Fms247 é mantido no tempo livre e usado em algumas indústrias em produção.
Se ele te poupou dinheiro em licenças de monitoramento ou economizou horas
do seu time de TI, considere apoiar:

- **[☕ Ko-fi](https://ko-fi.com/guilhermedj)** — one-time, aceita cartão
- **[☕ Buy Me a Coffee](https://buymeacoffee.com/guilhermedj)** — one-time ou mensal
- **PIX** (Brasil): escaneie o QR em [docs/DONATE.md](docs/DONATE.md)

Empresas que usam em produção: considere abrir uma issue com label
`enterprise-support` em [GitHub Issues](https://github.com/guilherme-bz/Fms247/issues)
pra suporte pago, features customizadas ou treinamento.

**Outras formas de ajudar sem custo:**
- ⭐ Dê uma estrela no repositório (ajuda muito o alcance)
- 📝 Traduza mensagens, abra PR com termos mais precisos no seu idioma
- 🐛 Abra issues detalhadas quando encontrar bugs
- 📣 Compartilhe com outros admins/times de infra

---

## Roadmap

Ideias no backlog (ordem indefinida):

- [x] Internacionalização (PT/EN/ES) do instalador + dashboard
- [ ] Notificações (email/webhook/Telegram) em alertas críticos
- [ ] Autenticação via LDAP (hoje só usuário local)
- [ ] API pública documentada (OpenAPI/Swagger)
- [ ] Docker image do servidor
- [ ] Linux agents (parcialmente possível — psutil funciona)
- [ ] Multi-tenant (hoje single-org)
- [ ] Plugins / webhooks de scan customizado
- [ ] Code-signing certificate (parar o SmartScreen)

Abra uma issue se quiser trabalhar em algo!

---

## Licença

[Apache 2.0](LICENSE) — use livremente em contextos comerciais ou pessoais,
só preserve os créditos.

---

## Créditos

Desenvolvido a partir de um deploy real numa indústria com ~120 hosts.
Agradecimentos à comunidade Python, FastAPI, NSSM, qrcode e SQLite —
projetos que tornam esse tipo de sistema viável em dias, não meses.
