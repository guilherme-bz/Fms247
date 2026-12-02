# Changelog — Fms247

All notable changes to this project are documented here.

Format based on [Keep a Changelog](https://keepachangelog.com/).
This project follows [Semantic Versioning](https://semver.org/).

> **Note on language:** Starting at v1.1.15 this changelog is written in
> English. Entries from v1.0.0 up to v1.1.14 are preserved in Portuguese
> below, under the "Historical entries" section, to keep the project's
> history intact.

## [1.1.15] - 2026-12-02

### Added — Stable downloads at `/releases/latest/download/`

The GitHub Actions workflow (`.github/workflows/release.yml`) now generates
extra copies of the installers with names **without the version number**,
alongside the traditional versioned ones:

- `Fms247-Setup.exe` (a copy of `Fms247-vX.Y.Z-Setup.exe`)
- `Fms247-Agent-Setup.exe` (a copy of `Fms247-Agent-vX.Y.Z-Setup.exe`)

This enables **permanent** download links that always point to the
latest release, with no need to update the README on every release:

```
https://github.com/guilherme-bz/Fms247/releases/latest/download/Fms247-Setup.exe
https://github.com/guilherme-bz/Fms247/releases/latest/download/Fms247-Agent-Setup.exe
```

The workflow also accepts the `release: published` and `workflow_dispatch`
events, so releases created through the GitHub web UI also trigger builds
(not only `git push --tags`).

### Changed — README with direct download buttons, translated to English

The README now uses **2 big badge buttons** that start the download
immediately on click, without going through the release page. Legacy
placeholders fixed (`SEU-USUARIO` → `guilherme-bz`). The main README is
now in English; a Portuguese version lives at `README.pt-BR.md`.
Other project documents (BUILD, CONTRIBUTING, SECURITY, NOTICE) are
translated to English too.

---

## [1.1.14] - 2026-12-02

### Added — optional shortcuts (Desktop + Quick Launch)

New `[Tasks]` section in `installer.iss`. During Setup, the
"Select Additional Tasks" page shows 2 checkboxes:

- **"Create a desktop shortcut"** (checked by default) —
  creates `Desktop\Fms247 Dashboard.lnk` pointing to http://localhost:9100,
  with the emblem icon. Shown to every user of the machine (shortcut
  under `{autodesktop}`, not `{userdesktop}`).

- **"Create a Quick Launch shortcut"** (unchecked by default) —
  creates it at `%APPDATA%\Microsoft\Internet Explorer\Quick Launch\`
  for users still using the Windows Quick Launch bar.

The Start Menu (group "Fms247") still has the 6 existing shortcuts
(Dashboard, Data folder, Program folder, Diagnostic, Recover service,
Uninstall) — these don't depend on a checkbox, they're always created.

3 new CustomMessages (`AdditionalIcons`, `CreateDesktopIcon`,
`CreateQuickLaunch`) in EN/PT/ES.

---

# Historical entries (Portuguese)

As entradas abaixo são do período em que o changelog era mantido apenas
em português. Mantidas verbatim para preservar o histórico do projeto.

## [1.1.13] - 2026-12-02

### Corrigido — Setup declarava "service didn't start" com service OK

Mesmo com auto-recovery da v1.1.11, o Setup continuava mostrando MsgBox
de erro ao final, apesar do service estar rodando perfeitamente. Causas
técnicas combinadas:

1. **IPv6 vs IPv4**: Windows 10/11 resolve `localhost` preferencialmente
   para `::1` (IPv6). O uvicorn liga em `0.0.0.0` (IPv4 only por default),
   então `Invoke-WebRequest http://localhost:9100` tentava `::1`, não
   respondia, timeout.

2. **Proxy do sistema**: `Invoke-WebRequest` por padrão respeita o proxy
   configurado no Windows. Com proxy corporativo mal configurado,
   requisições pra localhost passavam pelo proxy e falhavam.

3. **`-NoProxy`** e outros fixes do Invoke-WebRequest só existem no
   PowerShell 6+. Windows ships com PS 5.1 — parâmetro desconhecido
   derrubava o comando.

4. **HTTP parsing**: `Invoke-WebRequest` precisa parsear headers, body,
   detectar encoding. Overhead pequeno, mas mais pontos onde falhar.

### Novo approach: SCM + TCP puro

`WaitForServiceHealth` reescrito. Em cada poll (2s):

1. **`IsServiceRunning`**: executa `sc query Fms247`, confere se o output
   contém "RUNNING". Diz com certeza se o Service Control Manager
   considera o service como vivo.
2. **`TcpPortIsListening`**: abre conexão TCP em `127.0.0.1:9100` via
   `System.Net.Sockets.TcpClient.ConnectAsync` (compatível desde PS 2.0 /
   Windows 7). Se conecta, uvicorn está escutando.

Se **ambos** passam no mesmo poll → service UP, sai cedo, sem MsgBox.

Se ao final do timeout o SCM reporta RUNNING mas TCP não respondeu
(cold-start muito lento), confia no SCM e passa. Auto-recovery só é
disparado se nem SCM considera o service vivo.

Nenhum Invoke-WebRequest, zero HTTP parse, zero dependência de IPv6 ou
proxy — teste de rede puro.

---

## [1.1.12] - 2026-12-02

### Adicionado — logo oficial do Fms247

Nova identidade visual: emblema circular com globo + monitor + roteador,
gradiente azul neon sobre fundo escuro, com wordmark "Fms247" italic.
Entregue pelo criador do projeto em SVG vetorial + PNG 1254×1254.

**Arquivos gerados** (`make_logo.py` atualizado pra regerar):
- `server/assets/logo.svg` — fonte vetorial editável
- `server/assets/logo-source.png` — fonte raster original (1254x1254)
- `server/assets/logo.png` — 128x128 transparente (topbar dashboard)
- `server/assets/logo.jpg` — 128x128 fallback com fundo escuro
- `server/assets/icone.ico` — 7 resoluções (16/24/32/48/64/128/256)
- `agent/assets/icone.ico` + `logo.svg` — espelhado pro agent

**Aplicado em**:
- **Topbar do dashboard** (todas as páginas, incluindo setup/login)
- **Favicon** da aba do browser
- **Ícone do Setup.exe** (Inno Setup)
- **Ícone do Fms247-Agent.exe** (PyInstaller)

### Mudanças internas pra suportar PNG transparente

- `app.py` prioriza `logo.png` (transparente) sobre `logo.jpg`. Expõe
  novo `LOGO_MIME` que é injetado nos templates via `__LOGO_MIME__` ao
  invés de `image/jpeg` hardcoded.
- CSS `.logo-img` perdeu `background:#fff` e `box-shadow` — deixa o
  emblema (que já tem a borda neon própria) se misturar com o topbar
  escuro corretamente.
- Mesmo tratamento em `host_html.py` para a página de detalhe de host.
- `.gitignore` reescrito: não ignora mais `logo.*` e `icone.ico` —
  agora são assets oficiais do projeto, versionados. Também tira
  referências órfãs a `servidor/` e `agente/` (renomeados em v1.1.x).

---

## [1.1.11] - 2026-12-02

### Corrigido — auto-recovery embutido no Setup

Setup exibia MsgBox de erro ("service não respondeu em 20s") mesmo quando
o problema era transitório — o usuário precisava rodar
`hotfix_servico_pausado.bat` manualmente depois. Nada de remendos.

Agora o `installer.iss` tem **auto-recovery embutido em Pascal** que
replica a lógica do hotfix diretamente dentro do Setup:

**Novo fluxo do `ValidateServiceUp`:**
1. Aguarda **40s** pelo service responder em `/api/health` (antes eram 20s)
2. Se não respondeu, **dispara auto-recovery** automaticamente:
   - Para o service (NSSM + sc + taskkill nos processos presos)
   - Apaga o venv quebrado
   - Recria venv com o Python detectado
   - Reinstala deps com `--no-cache-dir` no venv
   - Reinicia o service
3. Aguarda mais **40s**
4. Se **ainda** falhou (muito raro), aí sim mostra MsgBox com tail do
   stderr pro usuário saber o motivo

Casos comuns onde isso resolve:
- Primeiro pip install demora mais que 20s na máquina (lento ou disco HDD)
- Pacote baixado com cache corrompido (comum em HTTPS intermitente)
- Venv criado com Python errado por ordem de detecção
- NSSM throttle muito curto na primeira tentativa

Nova função helper `WaitForServiceHealth(TimeoutSec)` reutilizável.
Nova função `AutoRecoverService()` em Pascal (equivalente ao .bat em
~50 linhas).

O `hotfix_servico_pausado.bat` continua no pacote como ferramenta
manual de recuperação pra cenários de falha fora do install (ex: o
venv quebrar depois por update de dependência mal sucedido).

---

## [1.1.10] - 2026-12-02

### Adicionado — release automática + modelo fonte+binários

Padrão de distribuição definido: **código fonte no repositório**
(auditável, forkable) + **instaladores .exe nas GitHub Releases**
(baixar e usar). É a convenção aceita de projetos open source maduros
(obs-studio, VSCode, Prettier).

- **`.github/workflows/release.yml`** — GitHub Action que roda ao
  pushar uma tag `v*`. Windows runner instala Python 3.13 + Inno Setup 6
  via Chocolatey, baixa `nssm.exe` e `python-installer.exe` se faltarem,
  gera placeholder de `icone.ico`, builda `Fms247-Setup.exe` e
  `Fms247-Agent-Setup.exe`, cria a Release com os 2 `.exe` anexados +
  CHANGELOG como descrição. 5 min por release, grátis em repo público.
- **`docs/RELEASE-GUIDE.md`** — procedimento passo-a-passo com as 2
  opções (automática via Actions ou manual via upload), boas práticas
  (nunca editar release publicada, tag = versão do server, agent pode
  ter versão própria), seção sobre code signing futuro, checklist
  pré-release.
- **`README.md`** reorganizado:
  - Seção "⬇️ Baixar e instalar" no topo, com botão direto pra
    `/releases/latest` e instruções em 3 linhas para usuários leigos
  - Badge "latest release" via shields.io
  - Seção "Instalação" renomeada pra "Instalação — opções" com dois
    caminhos: simples (Releases) vs dev (clonar e compilar)
  - Deixa claríssimo que o usuário final NÃO precisa clonar nada

### Por que não só publicar .exe

Varias razões: licença Apache 2.0 pressupõe código disponível; sem
código não dá pra ter contribuições, forks, auditoria de segurança;
admin sério não instala `.exe` desconhecido; GitHub Sponsors não rola
em projeto fechado. Modelo híbrido resolve tudo.

---

## [1.1.9] - 2026-12-01

### Adicionado — esquema de doação / sponsor

- **`.github/FUNDING.yml`** — ativa o botão "❤️ Sponsor" nativo do GitHub
  no topo do repositório. Pré-configurado pra GitHub Sponsors, Ko-fi,
  Buy Me a Coffee, mais 2 links customizados (PIX / PayPal). Comentários
  no YAML explicam cada campo; só preencher com seus handles reais.
- **`docs/DONATE.md`** — página dedicada que descreve cada forma de
  doação (GitHub Sponsors com matching 1:1 até $5k, Ko-fi, PIX, PayPal,
  crypto opcional), transparência do que é feito com o dinheiro, e lista
  de ways to help sem dinheiro (star, issues, traduções).
- **`docs/SETUP-DONATE.md`** — guia passo-a-passo para ativar cada
  plataforma, com estimativa de tempo (Ko-fi 5min, PIX 10min, GitHub
  Sponsors 30min + aprovação), fees, e boas práticas de comunicação.
- **`README.md`** — nova seção "💛 Apoie o projeto" após "Contribuindo",
  com 4 opções principais + 4 formas de ajudar sem custo.
- **`CONTRIBUTING.md`** — menção discreta ao apoio financeiro no topo.
- **`docs/assets/`** — pasta criada pra receber `pix-qr.png` quando
  você gerar o QR Code.

Nada no runtime do server/agent muda — só docs e GitHub meta.

---

## [1.1.8] - 2026-12-01

### Corrigido — cards vazios de servidor na overview

Sem nenhum host classificado como servidor, a overview mostrava 2 cards
grandes ocupando espaço — "Recursos em tempo real" e "Histórico 2h" —
ambos vazios com "—" de placeholder.

Agora a seção inteira (tabbar + 2 cards + rodízio) fica `display:none`
por default e aparece **só quando há ≥1 servidor** classificado.
Rodízio automático também é parado quando a lista fica vazia.

Assim que você classificar o primeiro host como "Servidor" na aba Hosts,
a seção reaparece automaticamente no próximo auto-refresh (ou F5).

---

## [1.1.7] - 2026-12-01

### Corrigido

**Seletor de idioma AINDA voltava pra PT** mesmo com fix v1.1.6 do cookie
direto. Agora usa tripla redundância:
1. **Query param `?lang=XX`** na URL do reload — o backend lê isso com
   prioridade máxima e renderiza o idioma certo imediatamente, não depende
   de cookie estar disponível na mesma request
2. **Cookie `fms_lang`** setado por JavaScript + pelo backend quando a
   query param chega (dupla gravação)
3. **localStorage** como fallback persistente — JS no load inicial compara
   com `LANG` injetado pelo server e força reload se diferente

Backend `_detect_req_lang()` agora prioriza `?lang=` sobre cookie sobre
`Accept-Language`. Novo helper `_lang_html_response()` seta o cookie
automaticamente quando a query param é usada.

**Strings do card Servidores** que ainda estavam em PT puro:
- `atualizado a cada 60 s` → `refreshed every 60 s` / `actualizado cada 60 s`
- `historico das ultimas 2h` → `history of the last 2h` / `historial de las ultimas 2h`
- `FMS online` (status bar) → `FMS en linea` em ES
- `pausar rodizio` (botão): era inicializado hardcoded em PT no HTML,
  agora começa vazio e é preenchido pelo `updateRotateBtn()` que roda no
  `DOMContentLoaded` — pega o idioma certo desde o primeiro load.

Totais: **419 chaves × 3 idiomas** = 1.257 strings.

---

## [1.1.6] - 2026-12-01

### Corrigido — seletor de idioma não persistia (voltava pra PT)

**Problema**: usuário clicava EN ou ES no dropdown do header, a página
recarregava, e o seletor voltava pra PT. Alguns textos ficavam em EN
(cache ou mistura visual), reforçando a confusão.

**Causa raiz**: o endpoint `/api/lang` usava a dependency `response: Response`
do FastAPI pra chamar `response.set_cookie(...)`. Em algumas configurações
de middleware (incluindo a nossa com `refresh_session_cookie` + `_set_req_lang`),
o `Set-Cookie` injetado nesse response-dependency **não chega ao browser**
porque o JSONResponse criado automaticamente do dict de retorno sobrescreve
os headers.

**Fix**:
- Frontend (dashboard + host + login + setup) seta o cookie `fms_lang`
  **direto via `document.cookie`** no browser, com `max-age=1ano`, `path=/`,
  `samesite=lax`. Não depende mais de nenhum roundtrip.
- Backend `/api/lang` reescrito pra retornar `JSONResponse` explícito com
  `set_cookie()` chamado nele diretamente (padrão correto pra clientes
  curl/scripts). Deixa de depender da dependency `Response`.

Com isso, trocar idioma funciona 100% sem depender de middleware, proxy
reverso ou configuração do browser.

Também adicionado fallback: se `document.cookie` for bloqueado (modo anônimo
restritivo, extensão de privacidade), o JS cai no `/api/lang` tradicional.

---

## [1.1.5] - 2026-12-01

### Corrigido

**Branding "FORMATO FMS" ao lado da logo** (dashboard topbar). Era a última
referência hardcoded ao nome do produto original — trocada por "Fms247" +
subtitle traduzida (`brand.subtitle`).

**Uptime mostrando dias errados logo após boot** (Fast Startup do Windows).
Causa raiz: `psutil.boot_time()` no Windows com Fast Startup habilitado NÃO
reseta no shutdown normal — aparenta ter uptime de dias mesmo após a máquina
ser desligada e ligada de novo. O agent só reportava o valor do kernel.

Correção em dois níveis:

- **Agent (`agent.py` v1.9.1)**: novo `_effective_uptime_sec()`. Grava
  `C:\ProgramData\Fms247\Agent\last_checkin.ts` a cada métrica. No próximo
  boot, se `psutil.boot_time()` indica boot ANTES do `last_checkin` do
  arquivo, Fast Startup detectado → retorna `(now - last_checkin)`.
  Resultado: uptime correto com precisão de 1 intervalo de checkin (60s).
  Transparente — primeiro checkin (sem marker) continua usando o kernel.

- **Server (`app.py` v1.1.5)**: nova heurística para agents recém-instalados.
  Se não há gap no histórico mas `uptime_sec > 1h`, compara `kernel_boot` com
  `enrolled_at` + `first_metric.ts` do agent. Se o kernel afirma boot ANTES
  do agent conhecer o host, usa o mais antigo dos dois como boot efetivo e
  marca `uptime_source: "detected_gap"`. Cobre o caso "máquina com Fast
  Startup ativo há meses, agent recém-instalado" que o workaround do agent
  sozinho não pegaria.

Ambos os níveis trabalham juntos: o agent corrige a partir do 2º checkin,
o server corrige a partir do 1º.

---

## [1.1.4] - 2026-12-01

### Corrigido — strings em PT que escaparam das Fases 1-4

Vários blocos visíveis do dashboard ainda estavam hardcoded em PT.
Agora **todos** passam por `t()`:

- **Card "Servidores" da overview** (card principal com gauges CPU/RAM/Uptime
  e gráfico 2h): título, labels dos gauges, sublabels, "sem dado" / "uso atual",
  "Volumes", "desde {date}", mensagem "sem agente instalado + código do download",
  gráficos "CPU" / "Memória" hardcoded.
- **Botões de discovery** (Atualizar fabricantes MAC, Baixar OUI IEEE): loading
  text, resultados, info texts, "Resolvendo MACs...", "Baixando ~4 MB...",
  "recarregue a lista de hosts pra ver os fabricantes".
- **Botão de auto-rotate** dos servers: "pausar rodizio" / "rodar auto" e
  títulos (tooltips) traduzidos.
- **Linha de meta da overview**: "{N} hosts descobertos · {M} online · {K} agentes ativos".
- **Modal "Editar host"**: título, labels dos campos, grupos de classificação,
  botões Salvar / Cancelar (todos usando chaves novas `hosts.edit.*`).
- **Modal "Novos hosts descobertos"**: título, cabeçalhos da tabela, loading.
- **Tooltips de clique** nos KPIs e linhas de cards: "Clique para abrir {host}".
- **Loading placeholders** iniciais dos cards do server overview.

Total agora: **415 chaves × 3 idiomas = 1245 strings**.

Runtime: `fmtRel()` já usava locale BCP-47, agora o card de servers também usa
pra `toLocaleDateString()` no gauge Uptime.

---

## [1.1.3] - 2026-12-01

### Adicionado — autodiscovery UDP (agent acha server sozinho)

**Problema**: agent vinha com `url = http://servidor:9100` hardcoded no
config.ini. Se o hostname "servidor" não existia na rede (quase sempre o
caso em deploy novo), o agent travava em `NameResolutionError` loop
infinito. O admin tinha que editar config.ini em cada máquina
manualmente — inviável em deploy massa.

**Solução** (transparente, zero config):

- **`server/discovery.py`**: thread background escuta UDP broadcast
  **porta 9101**. Recebe `b"FMS247?"` → responde ao remetente com
  `b"FMS247|http://<ip-local>:9100"`. IP detectado via UDP peek na
  rota default (não abre conexão real).

- **Agent (`agent.py`)**: nova função `discover_server()` manda broadcast
  em `255.255.255.255:9101` com timeout 2s. Nova `ensure_server_reachable()`
  é chamada:
  - No início do main_loop (primeira execução depois do install)
  - Antes de cada tentativa de enroll
  - Quando qualquer `requests.ConnectionError` acontece no checkin
  - Com rate-limit de 60s pra não virar broadcast storm

- **Persistência**: URL descoberta é gravada em `config.ini` automaticamente
  via `save_server_url()`. Próxima inicialização usa cache.

- **Firewall**: installer do server abre UDP 9101 inbound (`Fms247-Discovery`
  rule). Uninstall remove a regra.

**Limitações conhecidas**:
- Broadcast não atravessa router — só funciona dentro da mesma subnet.
  Para multi-site, admin ainda edita config.ini apontando pro IP/FQDN
  manual (mas o fluxo "funcionou primeira vez" é zero-config na LAN).
- Qualquer host na LAN pode anunciar "sou Fms247". Tolerável porque o
  enroll do agent é protegido por token — impostor só recebe métricas
  (sem comando injection). Em rede não confiável, bloqueie 9101 inbound.

**Agent bumped para v1.9.0** (adiciona `/api/discovery` capability).

---

## [1.1.2] - 2026-12-01

### Corrigido — arquivos ausentes no Setup.exe

**Problema**: na v1.1.1, o `installer.iss` listava os `.py` manualmente mas
tinha esquecido do `i18n.py` (novo na v1.1.0) e do `labels.py`. Também
esquecia `_lang.bat`. Serviço subia sem o `i18n.py` → `ModuleNotFoundError`
→ pausa. Como o `ValidateServiceUp` da v1.1.1 agora pega isso, o usuário
viu a mensagem exata em vez de descobrir no browser.

### Fix

- `[Files]` do `installer.iss` agora usa `*.py` e `*.bat` com wildcard em
  vez de lista manual. Qualquer arquivo adicionado à pasta `server/` entra
  no próximo build automaticamente.

---

## [1.1.1] - 2026-12-01

### Corrigido — instalação standalone + detecção de falhas

**Problema**: o Setup.exe v1.1.0 completava "com sucesso" mesmo quando o pip
install falhava silenciosamente ou quando o serviço pausava por dependências
ausentes. O usuário só via o problema depois, no browser que não abria.

**Instalador** (`server/installer.iss`)
- `ValidatePipInstall()`: após `pip install`, roda `python -c "import fastapi,
  uvicorn, bcrypt"` no venv e aborta o setup com MsgBox explicativa se qualquer
  import falhar. Causas prováveis (sem internet, proxy, antivírus) listadas na
  mensagem, junto com o comando pra consertar manualmente.
- `ValidateServiceUp()`: após `nssm start`, faz polling de 20s via
  `Invoke-WebRequest http://localhost:9100/api/health`. Se não responde, abre
  MsgBox com as **últimas 25 linhas do service-stderr.log** inline, mais hint
  pra rodar o hotfix.
- 4 novas CustomMessages (`PipValidateFailed`, `PipValidateHint`,
  `ServiceDidntStart`, `ServiceDidntStartHint`) em PT/EN/ES.

**Instalação manual** (`server/instalar_servico.bat`)
- Retry no `pip install` com `--no-cache-dir` se a primeira tentativa falhar.
- Validação de imports de `fastapi/uvicorn/bcrypt` após o pip.
- Health check no fim com polling de 20s — imprime stderr se falhar.

**Hotfix** (`server/hotfix_servico_pausado.bat`)
- Detecção dinâmica de Python 3.11+ (igual ao Setup.exe) — não exige mais
  `C:\Program Files\Python314\python.exe` hardcoded.
- Instala o Python bundled (`assets/python-installer.exe`) se nenhum encontrado.
- Fallback: se pip no venv falhar duas vezes, tenta
  `pip install --break-system-packages` no Python global.
- Mata processos usando `/FI "SERVICES eq Fms247"` em vez de `WINDOWTITLE`,
  mais preciso.
- Health check final via PowerShell + tail do stderr automático.

---

## [1.1.0] - 2026-12-01

### Adicionado — Internacionalização (PT / EN / ES)

Primeira versão multilíngue do Fms247. Dashboard, página de host,
mensagens de API, instalador Windows e scripts de setup detectam o
idioma e respondem automaticamente.

**Infraestrutura (`server/i18n.py`)**
- 376 chaves × 3 idiomas (PT-BR / EN-US / ES) = 1.128 strings
- Detecção por cookie `fms_lang` (persistente) ou `Accept-Language`
- Fallback silencioso: chave inexistente devolve a própria chave
- Interpolação `{placeholder}` com `**kwargs` no backend e `{k:v}` no JS

**Dashboard web**
- Seletor `🌐 PT | EN | ES` no header de todas as páginas
- Endpoint `POST /api/lang?lang=xx` salva cookie por 1 ano
- Templates aceitam `data-i18n`, `data-i18n-placeholder`, `data-i18n-title`,
  `data-i18n-label` (optgroup) — aplicados no `DOMContentLoaded`
- `CLASSES` e `HOSTS_COLUMNS` agora traduzem a label a cada render
- `fmtRel()` usa `common.ago.{sec,min,hour,day}`; `fmtTime()` usa locale
  BCP-47 correspondente

**Página de host** (incluindo detalhe de dispositivos de rede)
- Breadcrumb, KPIs (CPU/Memory/Disk/Uptime), sessões, Top 10 processos,
  info card, etiquetas, histórico de eventos, diagnóstico de crash
- 13 "monitoring notes" por tipo de dispositivo (impressora, switch,
  câmera, etc.) traduzidas
- Seletor de idioma compartilha o mesmo `/api/lang` do dashboard

**Mensagens de erro de API**
- `ContextVar` + middleware HTTP `_set_req_lang` detecta idioma por request
- Helper `api_err(code, key, **kwargs)` traduz `HTTPException` detail
- 26 chaves `api.err.*` cobrindo auth, lookup, validação e infra
- `reason` do crash analysis (`api.crash.reason.*`) também traduzido

**Instalador Windows** (`installer.iss`, `.bat`)
- Inno Setup lista `en`, `brazilianportuguese`, `spanish` em `[Languages]`
- Wizard auto-seleciona pelo `GetUserDefaultUILanguage()`
- 24 `{cm:...}` cobrem StatusMsg, service DisplayName/Description, nomes
  dos atalhos do menu Iniciar, MsgBox de delete no uninstall
- NSSM `DisplayName`/`Description` localizados
- `config.ini` do agente gerado com comentários no idioma do instalador
- Novo `_lang.bat` nos scripts `build.bat` / `instalar_servico.bat` /
  `desinstalar_servico.bat` / `aplicar_update.bat`: detecta LCID via
  `reg query`, mapeia 3 idiomas, exporta 26 variáveis `%_M_*%`
- Override: `set FMS_LANG=en & build.bat`

### Corrigido

- `loadservidor localOverview()` tinha espaço no identificador JS por
  substituição cega anterior. Dashboard não carregaria no browser
  (`SyntaxError`). Troquei por chamada direta a `loadServersOverview()`
  e removi a wrapper quebrada (afetava também v1.0.0 — corrigido lá também).

### Interno

- Renomeados parâmetros `t` → `theme`/`term` em `host_html.py` pra não
  sombrear a função `t()` do i18n em escopo local.
- Validadores em `/tmp/check_*.py` garantem paridade PT/EN/ES, cobertura
  de `data-i18n` e `t(...)`, sintaxe JS via `node --check`, renderização
  end-to-end dos 4 templates, cobertura de `{cm:...}` nos Inno Setup e
  `%_M_*%` nos .bat.

---

## [1.0.0] - 2026-12-01

### Primeira release pública

Antes de v1.0.0, o projeto evoluiu internamente durante ~6 meses sob o nome
"Formato FMS" numa indústria com ~120 hosts. Histórico de desenvolvimento
preservado em [`docs/CHANGELOG-pre-release.md`](docs/CHANGELOG-pre-release.md).

#### Features consolidadas nesta release

**Descoberta e classificação**
- Scan ARP + ICMP + DNS reverso da LAN
- 15+ categorias (servidor, estação, impressora, switch, router, firewall,
  access_point, nas, printer, camera, dvr, voip, smartphone, iot,
  access_control, raspberry_pi, unknown)
- Enriquecimento OUI do IEEE (~36 mil fabricantes) + cache local
- Consulta LDAP ao Active Directory pra puxar OU

**Agente Windows**
- Python 3.11+ rodando como serviço (NSSM)
- Reporta CPU/RAM/disco/uptime/usuários logados a cada 1 min
- Top 10 processos a cada 1 min (histórico preservado 24h)
- Hardware info (CPU model via registro, fabricante/modelo via WMI/PowerShell)
- **Windows Event Log** (Kernel-Power, BugCheck, falhas de disco/serviço)
- Instalador robusto (detecta Python em 3 níveis, trata alias da MS Store)
- Re-enroll automático em caso de token revogado
- Versão via User-Agent

**Servidor**
- FastAPI + SQLite + uvicorn
- WMI remoto opcional (pra hosts sem agente) com fallback via StdRegProv
- Ping loop (classifica online/offline)
- Retention automática (métricas 7d, eventos 180d, configurável)
- DPAPI vault pra credenciais
- Sessão de 30 dias com cookie se renovando a cada request
- Thread-safe (SQLite wrappado em lock RLock)

**Dashboard**
- 6 abas: Overview, Hosts, Descoberta, Agentes, Credenciais, Etiquetas,
  Config
- KPI cards + "Hosts com atenção" + "Últimos eventos"
- Todos os cards clicáveis (navegam pra página do host)
- Página de detalhe por host: gauges, charts 2h/24h/7d, top-10 procs,
  info técnica completa, histórico de eventos com filtros, diagnóstico
  de último travamento (correlaciona gap de checkin + Event Log)
- Preview da etiqueta inline + botões pra 4 formatos de impressão
- Dark/light mode

**Etiquetas**
- 4 formatos: compact 25×40mm, Zebra 62×29mm, A4 avulso 100×50mm, A4 grid
  3×8 (24 por folha com guias de corte)
- QR code via biblioteca `qrcode` → SVG inline no HTML
- Batch com seleção múltipla
- Botão "baixar todas em A4"

**Deploy**
- Instalador .exe via Inno Setup (`build.bat` lê versão do `app.py`)
- Hot-swap via `aplicar_update.bat` (preserva serviço, valida arquivos,
  reinstala deps no venv)
- `hotfix_servico_pausado.bat` pra recovery do serviço travado

### Removido nesta release

- Nome "Formato FMS" (renomeado pra Fms247 pro lançamento público)
- Referências a IPs específicos, hostnames reais, logos corporativos
- Branding "Formato Compensados Ltda." → "Fms247 Contributors"

### Conhecido / não feito ainda

- Internacionalização (só português por ora)
- Notificações (email/webhook/Telegram) em alertas
- API documentada via OpenAPI/Swagger
- Autenticação via LDAP (hoje só usuário local no banco)
- Docker image

Ver [README](README.md) → Roadmap.
