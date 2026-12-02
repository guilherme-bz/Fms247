# Changelog pre-release (histórico interno "Formato FMS")

> **Nota**: este arquivo preserva o histórico de desenvolvimento quando o
> projeto se chamava "Formato FMS" e rodava internamente numa indústria.
> Referências a endereços IP (`192.168.2.*`), hostnames (`SRV02`, `NTB-*`)
> e caminhos (`C:\Program Files\FormatoFMS\`) são do ambiente original e
> foram mantidas aqui como contexto técnico — **não funcionam no projeto
> público Fms247 v1.0.0+**.
>
> Pro changelog "oficial" do projeto público, ver [CHANGELOG.md](../CHANGELOG.md).

---

# Changelog — Formato FMS

## v1.12.11 — 01/12/2026 (fim do pisca na página de detalhe do host)

### Corrigido — página do host "piscava" a cada 15s e voltava pro topo

**Sintoma:** rolando a página de detalhe do host, a cada 15s a tela
piscava, aparecia a seção da etiqueta por um instante e depois voltava
pro lugar onde você estava rolando.

**Causa:** auto-refresh de 15s que chamava `reload()` → carregava o
`/overview` novo → `renderPage()` reescrevia o `page-root` inteiro
(HTML completo da página), **perdendo a posição do scroll**. Mesmo
bug que foi corrigido na aba Hosts na v1.12.5, mas na página do host
não tinha sido tratado.

**Fix:**

1. **`reload({silent:true})`** nova opção que **preserva a posição
   do scroll** durante o re-render. Dupla chamada (imediata + via
   `requestAnimationFrame`) pra lidar com layout shift dos cards que
   carregam lazy (crash card, preview da etiqueta).
2. **Intervalo 15s → 60s** — era agressivo demais e gerava tráfego
   desnecessário (3 requests paralelos a cada 15s). Métricas do agente
   são de 1 em 1 min mesmo, não faz sentido pollar em 15s.
3. **Visibilitychange também silent** — quando você volta pra aba do
   browser, não faz mais scroll pro topo.

Primeira carga da página (`init()`) continua "não-silent" (começa no
topo, que é o esperado). Auto-refresh e volta-pra-aba usam silent.

### Deploy

```batch
server\aplicar_update.bat  (como admin)
```

Só muda `host_html.py`. Depois do restart + **Ctrl+F5** no browser,
abre qualquer página de host, rola pra baixo e espera. Vai continuar
rolado — refresh invisível a cada 60s sem piscar.

Confirme em `http://srv02:9100/api/health` → `"version":"1.12.11"`.

---

## v1.12.10 — 30/11/2026 (fix do bug de aspas que escondia NTB-008 e NTB-019 do card de atenção)

### Corrigido — hosts com CPU/RAM/disco altos não apareciam no card

**Sintoma:** card "Hosts com atenção" mostrava só os offline mesmo com
hosts como `NTB-008` (CPU 93% + RAM 92%) e `NTB-019` (Disco 93% + RAM
85%) sendo retornados pelo backend corretamente. Clique nos itens
também não funcionava.

**Causa (bug meu na v1.12.8):** nos novos `onclick` que adicionei pra
tornar os itens clicáveis, usei **aspas duplas** no atributo HTML E
também `JSON.stringify()` (que retorna string com aspas duplas
internas). O resultado quebrou o parser HTML:

```html
onclick="goHost(event, "/host/NTB-008")"
                     ^^^           ^^^  ← aspas fecham o atributo!
```

O browser via `onclick="goHost(event, "` (fechado aqui), e o resto
virava lixo. Pior: isso quebrava tão feio a estrutura do `<li>` que
ele nem aparecia no DOM — explicando por que os itens "desapareciam"
mesmo estando no JSON do servidor.

**Fix:** trocar pro padrão já usado nas linhas que funcionavam (aba
Hosts) — atributo HTML com aspas **simples** + JSON.stringify com
aspas duplas:

```html
onclick='goHost(event, "/host/NTB-008")'   ← aspas simples/duplas, limpo
```

Correção aplicada em 3 pontos:
- Card "Hosts com atenção" no Overview
- Card "Últimos eventos" no Overview
- Aba Agentes (clicar em linha)

### Validação

5 ocorrências de `onclick='goHost` (aspas simples - OK), 0 de
`onclick="goHost` (aspas duplas - BUG).

### Lição aprendida

Quando `.innerHTML =` vai receber HTML gerado em template string com
`${JSON.stringify(x)}`, **sempre** usar aspas simples no atributo HTML
(ou escapar manualmente as aspas da URL). Esse padrão já existia no
código antigo (aba Hosts) e devia ter sido seguido desde o começo.

### Deploy

```batch
server\aplicar_update.bat  (como admin)
```

Só muda `dashboard_html.py`. Depois do restart + **Ctrl+F5** no browser:

- Card de atenção vai mostrar NTB-008 (CPU 93% + RAM 92%) e NTB-019
  (Disco 93% + RAM 85%) **no topo** (ordenados por severidade)
- Todos os itens clicáveis — navegam pra página do host
- Idem pros eventos do card "Últimos eventos"

Confirme em `http://srv02:9100/api/health` → `"version":"1.12.10"`.

---

## v1.12.9 — 30/11/2026 (thresholds do card "atenção" alinhados com o gauge)

### Corrigido — host com gauge vermelho não entrava no card de atenção

**Sintoma:** página de detalhe mostrava gauge **vermelho** por RAM em 87%,
mas o host **não aparecia** no card "Hosts com atenção" da Overview.

**Causa:** inconsistência de thresholds entre as duas partes:

| Métrica | Gauge do host (vermelho) | Card de atenção (antes) |
|---------|--------------------------|-------------------------|
| CPU | ≥ 85% | > 85% ✓ |
| RAM | ≥ 85% | **> 90% ❌** |
| Disco | ≥ 85% | **> 90% ❌** |

Então um host com RAM em 87% ficava vermelho no gauge mas invisível no
card.

**Fix:** card de atenção agora usa **≥ 85% em todos** (CPU, RAM, Disco),
igual aos thresholds visuais do gauge. Gauge vermelho = aparece no card.

Também criadas constantes `CPU_THRESHOLD`, `MEM_THRESHOLD`, `DISK_THRESHOLD`
no código pra ficar fácil ajustar no futuro.

### Testes

```
HOST-CPU84 (cpu=84)       nao entra  OK
HOST-CPU85 (cpu=85)       entra      OK
HOST-RAM84 (mem=84)       nao entra  OK
HOST-RAM85 (mem=85)       entra      OK (antes nao entrava)
HOST-RAM87 (mem=87)       entra      OK (antes nao entrava)
HOST-DISK85 (disk=85)     entra      OK
HOST-OK (tudo baixo)      nao entra  OK
```

### Deploy

```batch
server\aplicar_update.bat  (como admin)
```

Só muda `app.py`. Depois do restart, qualquer host com gauge vermelho
(CPU/RAM/Disco ≥ 85%) aparece no card de atenção da Overview.

Confirme em `http://srv02:9100/api/health` → `"version":"1.12.9"`.

---

## v1.12.8 — 30/11/2026 (cards "Hosts com atenção" e "Últimos eventos" clicáveis)

### Mudado — cards do Overview agora levam pra página do host ao clicar

Antes: os cards **"Hosts com atenção"** e **"Últimos eventos"** da aba
Overview só mostravam os nomes dos hosts — pra abrir a página de detalhe
você tinha que ir na aba Hosts e procurar manualmente.

Agora:

- **Card "Hosts com atenção"**: cada linha é clicável → abre
  `/host/<hostname>` (página rica com gauges, charts, eventos, diagnóstico
  de crash, etc)
- **Card "Últimos eventos"**: idem. Clique numa linha → abre a página
  do host que gerou o evento. Útil pra investigar um evento rapidinho.

Feedback visual: cursor vira mãozinha + **hover levemente destacado**
(fundo mais claro no tema escuro, mais escuro no claro).

Mantém compatibilidade com **Ctrl+Click** / botão do meio pra abrir em
nova aba (padrão esperado pra qualquer link).

### Deploy

```batch
server\aplicar_update.bat  (como admin)
```

Só muda `dashboard_html.py`. Depois do restart: abre Overview, clica em
qualquer item do card "Hosts com atenção" ou "Últimos eventos" → cai na
página do host.

Confirme em `http://srv02:9100/api/health` → `"version":"1.12.8"`.

---

## v1.12.7 — 30/11/2026 (clique em agente abre a página completa do host)

### Mudado — aba Agentes: clicar numa linha navega pra página do host

Antes: clicar em um agente abria um **modal** com lista "chapada" de
`cpu_pct=14.3%`, `mem_pct=69.1%`, etc. Visual fraco, sem gauges,
sem charts, sem eventos.

Agora: clicar navega direto pra `/host/<hostname>` — a mesma página rica
que já existe pra hosts, com:

- Gauges visuais de CPU/RAM/Disco
- Charts de histórico 2h/24h/7d
- Top 10 processos em tempo real
- Info técnica completa (fabricante, OS, CPU model, MAC, IP, etc)
- Histórico de eventos (card da v1.11.0)
- Diagnóstico de travamento (card da v1.12.0)
- Preview da etiqueta
- Botão "Testar conexão agora"
- Navegação ← → por teclado

Suporta **Ctrl+Click** / botão do meio pra abrir em nova aba (via
função `goHost(event, url)` já existente).

### Removido — código morto do modal antigo

- Função JS `openAgentDetail` (50 linhas)
- Função JS `closeAgentDetail`
- HTML do backdrop/modal `agent-detail-backdrop`

Menos código pra manter, sem duplicação visual.

### Deploy

```batch
server\aplicar_update.bat  (como admin)
```

Só muda `dashboard_html.py`. Depois do restart: aba Agentes → clique
numa linha → abre a página rica do host.

Confirme em `http://srv02:9100/api/health` → `"version":"1.12.7"`.

---

## v1.12.6 — 30/11/2026 (card "Hosts com atenção" agora pega CPU/RAM/disco altos via agente)

### Corrigido — card só mostrava hosts offline, ignorava uso elevado

**Sintoma:** no card "Hosts com atenção" do Overview, só apareciam hosts
**offline**. Hosts com CPU/RAM/disco altos passavam despercebidos.

**Causa:** a query consultava **apenas** `check_results` (tabela do WMI
remoto do servidor). Como o ambiente não tem credencial WMI cadastrada,
essa tabela fica vazia e nenhuma CPU/RAM/disco era avaliada. Os agentes
reportam essas métricas em `agent_metrics` (tabela diferente) e essa
nunca era consultada pelo card.

**Fix:** card agora cruza DUAS fontes:

1. **`agent_metrics`** (dados do agente — último valor por host+métrica
   nos últimos 30 min, de agentes não revogados)
2. **`check_results`** (dados do WMI remoto — se houver credencial
   cadastrada)

Se o mesmo host reporta via ambos, agente ganha (dados mais recentes).

Thresholds continuam:
- CPU > 85%
- RAM > 90%
- Disco > 90%
- Status `offline` (últimos 7 dias)

### Também melhorado — ordenação por severidade + limite aumentado

- Hosts com **mais problemas aparecem primeiro** no card
- **Offline tem prioridade** entre hosts com mesmo número de problemas
- Limite subiu de 10 pra **20 hosts** (lista completa dos que precisam
  de olhada)

### Testes rodados

```
Attention (4 hosts):
  NTB-DEAD: ['offline']
  NTB-021:  ['CPU a 95%']
  SRV-DB:   ['RAM a 94%']
  SRV-WEB:  ['Disco C: 92%']
  (host 'NTB-100' com tudo OK ficou de fora corretamente)

Ordenacao por severidade: host com 3 metricas altas (CPU+RAM+Disco)
vem primeiro, offline em segundo, CPU-só-alto em terceiro.
```

### Deploy

```batch
server\aplicar_update.bat  (como admin)
```

Só muda `app.py`. Depois do restart, abre o Overview e o card de
atenção vai aparecer com todos os hosts problemáticos, não só os
offline.

Confirme em `http://srv02:9100/api/health` → `"version":"1.12.6"`.

---

## v1.12.5 — 30/11/2026 (fim do piscar na aba hosts + retry de 401 transitório)

### Corrigido — aba hosts "piscava e voltava pro topo" a cada 30s

**Causa:** tinha um `setInterval(loadView(active), 30000)` que recarregava
a view ativa a cada 30 segundos — na aba hosts isso reescrevia a tabela
inteira (thead + tbody) e o scroll voltava pro início. Numa lista de
100+ hosts isso era muito chato: você rolava pra ver o 80º e 30s depois
voltava pro 1º.

**Fix em 3 frentes:**

1. **Auto-refresh seletivo**: só nas views com dados que mudam sozinhos
   — Overview, Agentes, Descoberta. As views `hosts`, `credentials`,
   `labels`, `config` **não** recebem mais auto-refresh (o usuário dá
   F5 ou troca de aba pra atualizar).
2. **Intervalo aumentado pra 60s** (era 30s) — menos requests, menos
   tráfego.
3. **Preserva posição do scroll** durante o auto-refresh nas views que
   ainda têm (overview etc).

### Corrigido — "cai a sessão" após o refresh

Suspeita: algum request transitório estava retornando 401 (por timing/
lock/rede) e o `api()` imediatamente redirecionava pra login — mesmo
que o cookie ainda fosse válido.

**Fix:** o `api()` do dashboard e do host_html agora faz **1 retry
automático após 500ms** em caso de 401/403, e só redireciona se o
segundo tentativa também falhar. Loga no console do browser pra
diagnóstico (`401 em /api/X - tentando novamente em 500ms`).

Enquanto isso, o backend passou a logar **toda vez** que retorna 401:

```
WARNING 401: cookie fms_session='abc12345...' nao resolveu em sessao valida
INFO    401: request sem cookie fms_session
```

Isso vai ajudar a diagnosticar se ainda cair sessão — abra o log novo
e procure por `401:`. Se aparecer o primeiro (`cookie ... nao resolveu`),
a sessão foi apagada no servidor (idle > 30 dias, retention ou
intencional). Se o segundo (`sem cookie`), o browser não mandou o
cookie (algo apagando/invalidando no cliente).

### Deploy

```batch
server\aplicar_update.bat  (como admin)
```

Troca `app.py` + `dashboard_html.py` + `host_html.py`. Depois do
restart:

- Rolagem na aba hosts fica estável (sem piscar)
- Erros 401 transitórios tentam 2x antes de deslogar
- Qualquer deslogamento gera log claro pra diagnóstico

Confirme em `http://srv02:9100/api/health` → `"version":"1.12.5"`.

### Se ainda cair sessão

Me manda:

```cmd
powershell "Get-Content 'C:\ProgramData\FormatoFMS\logs\fms-*.log' -Tail 60 | Select-String -Pattern '401:|Sessao'"
```

Com essas linhas eu identifico se é problema do servidor (sessão
sendo apagada) ou do browser (cookie sendo perdido) e aí fecha de vez.

---

## v1.12.4 — 30/11/2026 (sessão não expira mais "toda hora" — cookie se renova)

### Corrigido — sessão expirando com frequência / precisava relogar

**Sintoma reportado:** "agora fica encerrando a sessão toda hora e tenho
que entrar com usuário e senha para acessar o monitoramento".

**Causa:** o cookie `fms_session` era setado com `max_age=43200` (12h)
**no login**. Esse prazo contava a partir do login — e **não se renovava
a cada uso**. Mesmo que o `last_activity` no servidor fosse atualizado a
cada request, o browser contava o cookie pelo max_age original e o
descartava depois de 12h.

Também o TTL de retention era 12h, apertando mais ainda.

Resultado: se você logasse pela manhã e deixasse o painel aberto, no
fim do dia o browser apagava o cookie e você precisava relogar. Deixar
várias abas abertas deixava pior.

**Fix em 3 frentes:**

1. **`SESSION_IDLE_HOURS = 30 * 24`** — sessão só expira após 30 dias
   SEM uso (antes: 12h). Se você usa o painel uma vez por semana, nunca
   mais precisa relogar.

2. **`SESSION_COOKIE_MAX_AGE = 30 dias`** — o Set-Cookie no login manda
   validade de 30 dias.

3. **Middleware novo que renova o cookie a cada request válido** — cada
   vez que o browser envia o cookie e o servidor o aceita, o servidor
   responde com Set-Cookie refrescando o max_age. Enquanto você usar o
   painel, o cookie fica permanentemente "fresh" — nunca expira por
   tempo decorrido.

### Também adicionado — logs melhores pra diagnóstico de sessão

- `INFO Login: admin (cookie max_age=2592000s = 30 dias)` no login
- `INFO Sessao nao encontrada (token invalido ou ja expurgado)` quando
  cookie aponta pra sessão que já foi deletada
- `INFO Sessao expirada por inatividade (Xh sem uso)` quando expira por
  idle
- `WARNING last_activity invalido na sessao: ...` se o banco tiver
  corrupção

Visível no `fms-*.log` normalmente.

### Também atualizado — `retention.py` casa com o novo TTL

O expurgo diário de sessões agora também usa 30 dias (antes 12h), pra
não apagar sessões ativas enquanto o idle time ainda não venceu.

### Testes

```
--- sessao recem-criada -> retorna user OK
--- sessao ativa, 2h atras -> renova last_activity OK
--- sessao idle de 31 dias -> expira (deletada do banco)
--- sessao idle de 29 dias -> AINDA VALIDA
--- SESSION_IDLE_HOURS: 720h = 30d
--- SESSION_COOKIE_MAX_AGE: 2592000s = 30d
```

### Deploy

```batch
server\aplicar_update.bat  (como admin)
```

Só muda `app.py` + `retention.py`. Depois do restart, faça login **uma
vez** — e dali em diante, enquanto você usar o painel ao menos uma vez
por mês, nunca mais vai precisar relogar.

**Importante:** sessões criadas ANTES deste patch vão continuar com
max_age=12h no cookie — depois que vencerem e você relogar uma vez, o
novo comportamento vale.

Confirme em `http://srv02:9100/api/health` → `"version":"1.12.4"`.

---

## v1.12.3 — 30/11/2026 (card de diagnóstico sempre aparece, mesmo sem crash)

### Mudado — card de diagnóstico sempre visível na página do host

Antes: o card só aparecia se `has_crash: true`. Se não detectasse gap,
ficava invisível — e ficava a dúvida se era "nenhum crash" ou "erro".

Agora **sempre aparece um card**. Dois estados visuais:

**Com crash** (card vermelho, borda esquerda crit):
```
⚠ Último travamento detectado
30/11 10:25 → 30/11 10:56 · downtime de 31min
CPU pico 98% / RAM pico 95% / Disco C: 87%
[top-10 procs + winlog events]
```

**Sem crash** (card verde, borda esquerda ok):
```
✓ Nenhum travamento detectado
nenhum gap > 5min detectado. Maior gap recente: 1min (threshold 5min).
20 pontos de métrica analisados nos últimos 30d · maior intervalo
entre checkins: 1min
```

### Melhorado — busca por gap mais paciente

Antes: limitava a 2000 pontos mais recentes (pouco mais de 1 dia de
agente reportando a cada 1 min). Agora busca em **janela de 30 dias**,
pegando crashes mesmo em hosts com histórico esparso.

### Mensagens úteis quando não há crash

Em vez de um simples `"has_crash": false`, o endpoint agora retorna:

- Com 0 pontos: `"sem metricas do agente nos ultimos 30 dias - o
  agente esta reportando?"`
- Com < 5 pontos: `"poucas metricas no historico - agente recem-
  instalado?"`
- Com pontos mas sem gap > 5min: `"nenhum gap > 5min detectado. Maior
  gap recente: Xmin. N pontos analisados."`

Isso ajuda a entender *por que* o card de crash não apareceu.

Novos campos na resposta:
- `points_analyzed`: quantos pontos de métrica no histórico
- `biggest_gap_sec`: maior intervalo entre checkins consecutivos

### Testes rodados

```
Cenario 1: sem crash (checkins de 1 em 1 min)
  has_crash: False
  reason: "nenhum gap > 5min detectado. Maior gap recente: 1min..."
  points_analyzed: 20, biggest_gap_sec: 60

Cenario 2: agente sem metricas
  has_crash: False
  reason: "sem metricas do agente nos ultimos 30 dias..."
  points: 0

Cenario 3: com crash de 15min
  has_crash: True
  OK
```

### Deploy

```batch
server\aplicar_update.bat  (como admin)
```

Só muda `app.py` + `host_html.py`. Agora o card de diagnóstico
**sempre aparece** na página do host.

Confirme em `http://srv02:9100/api/health` → `"version":"1.12.3"`.

---

## v1.12.2 — 30/11/2026 (fix "sqlite3.InterfaceError: bad parameter" em concorrência)

### Corrigido — HTTP 500 "sqlite3.InterfaceError: bad parameter or other API misuse"

**Sintoma:** card de diagnóstico de crash na página do host retornava
`Erro ao carregar diagnostico: HTTP 500`. Nos logs:

```
File "C:\Program Files\FormatoFMS\app.py", line 169, in user_from_session
    row = conn.execute(...)
sqlite3.InterfaceError: bad parameter or other API misuse
```

**Causa:** bug latente de thread-safety na conexão SQLite global.
`sqlite3.connect(..., check_same_thread=False)` permite uso cross-thread
mas **o usuário tem que serializar manualmente**. O FMS tinha um decorator
`db_lock` que criava um `threading.Lock()` **novo pra cada função
decorada** (bug) — então cada função tinha seu lock separado e não
serializava entre funções diferentes. Pior: 80% dos endpoints de leitura
(incluindo `user_from_session`) nem usavam `@db_lock`.

Até a v1.11.0 a página do host disparava só 1 request por carregamento
(`/overview`), então raramente pegava corrida. v1.11.0 adicionou
`/events`, v1.12.0 adicionou `/crash_analysis` — **3 requests em
paralelo** acabou expondo o problema.

**Fix:**

1. `_DB_LOCK = threading.RLock()` — **um só** lock process-wide
2. Nova classe `_ThreadSafeConn` — proxy da `sqlite3.Connection` que
   serializa **todo** `execute/executemany/commit/rollback/close/cursor`
   via `_DB_LOCK`
3. `conn = _ThreadSafeConn(conn)` logo após o `database.init()` — zero
   mudança nas rotas, todas usam `conn.execute(...)` normal e já ganham
   thread-safety
4. Decorator `db_lock` agora usa o mesmo lock compartilhado (serializa
   funções inteiras pra operações atômicas read-modify-write)

### Testes rodados

Stress test com 20 threads paralelas × 100 iterações cada = 2000 ciclos
paralelos mixando `SELECT agent_metrics`, `SELECT hosts`, chamadas a
`api_host_crash_analysis` e `api_host_events`:

```
20 threads x 100 iter = 2000 cycles em 5.08s
sqlite3.Error count: 0
=== THREAD-SAFETY 100% OK ===
```

### Impacto de performance

Zero preocupante. SQLite é inerentemente single-writer (engine serializa
internamente). O proxy só torna explícito o que o SQLite já fazia
implicitamente. Com 20 threads: 5s pra 2000 ciclos = ~400 ciclos/s em
puro overhead de lock. Produção não tem 20 threads simultâneas — tem
~3-5 (uvicorn workers + poller loops).

### Deploy

```batch
server\aplicar_update.bat  (como admin)
```

Só muda `app.py`. Depois do restart, o card de diagnóstico de crash
na página do host (bem como todos outros endpoints concorrentes) vai
funcionar 100%.

Confirme em `http://srv02:9100/api/health` → `"version":"1.12.2"`.

---

## v1.12.1 — 30/11/2026 (fix: aplicar_update agora atualiza o agent.py servido em /download/agente)

### Corrigido — ZIP do agente baixado do painel continuava trazendo agente VELHO

**Sintoma:** depois de aplicar v1.12.0 no servidor, baixar o ZIP novo do
painel e instalar no notebook, a versão do agente aparecia como 1.7.1
em vez de 1.8.0. A coleta do Windows Event Log não funcionava.

**Causa:** o servidor serve `/download/agente` empacotando o `agent.py`
que está em `C:\Program Files\FormatoFMS\agent_src\`. Esse arquivo foi
colocado lá pelo instalador original (`.exe` do Inno Setup), e o
`aplicar_update.bat` **nunca** atualizava ele. Então mesmo o painel
rodando v1.12.0, o ZIP servido tinha o `agent.py` antigo (versão do
instalador original, podia ser v1.6.0, 1.7.1 etc).

**Fix:** `aplicar_update.bat` agora tem novo passo `[2b/4]` que copia
`..\agent\agent.py` + `..\agent\requirements.txt` pra
`C:\Program Files\FormatoFMS\agent_src\` e mostra na tela a versão que
ficou ativa:

```
[2b/4] Atualizando fontes do agente em C:\Program Files\FormatoFMS\agent_src ...
    [OK] agente atualizado - versao 1.8.0 sera servida em /download/agente
```

### Fix manual imediato (se não quiser reaplicar v1.12.1)

No servidor, CMD como admin:

```cmd
copy /y "C:\temp\formato-fms-v1.12.0\agente\agent.py" "C:\Program Files\FormatoFMS\agent_src\"
copy /y "C:\temp\formato-fms-v1.12.0\agente\requirements.txt" "C:\Program Files\FormatoFMS\agent_src\"
```

(Ajuste `C:\temp\formato-fms-v1.12.0\` pro local onde você extraiu o ZIP
anterior.)

Depois **re-baixa** o ZIP do painel e reinstala o agente — dessa vez
vem a v1.8.0 correta.

### Pergunta pendente: nome do .exe 1.6.0

Você mencionou "no nome do exe 1.6.0". Isso é um fluxo diferente - só
acontece se você rodar `agent\build.bat` (que gera
`FormatoFMS-Agent-vX.Y.Z-Setup.exe` via Inno Setup + PyInstaller). O
`build.bat` do agente da v1.11.0+ **lê a versão do agent.py** automatico.

Se saiu 1.6.0 no nome, provavelmente você rodou o `build.bat` de uma
pasta **velha** (um ZIP antigo tipo v1.9.4 que ainda tinha o fallback
hardcoded 1.6.0). Pra gerar instalador .exe hoje, rode o `build.bat`
da pasta `agent\` do ZIP v1.12.1 (ou do v1.12.0 corrigido manualmente).

Mas pra atualização rotineira dos agentes, você **não precisa gerar o
.exe nenhum** — basta baixar o ZIP do painel (que usa `install.bat`),
depois do fix acima.

### Deploy da v1.12.1

```batch
server\aplicar_update.bat  (como admin)
```

Vai copiar o `app.py` novo + todos os arquivos do servidor + também
atualizar o `agent_src\agent.py` pra v1.8.0. Depois disso, baixar do
painel traz o agente correto.

Confirme em `http://srv02:9100/api/health` → `"version":"1.12.1"`.

---

## v1.12.0 — 30/11/2026 (diagnóstico de travamento do host — BSOD, Event Log do Windows, análise de crash)

### Adicionado — card "⚠ Último travamento detectado" na página do host

Quando o agente fica mais de 5 min sem reportar (sinal clássico de
travamento/BSOD), o servidor agora detecta o gap, analisa o estado da
máquina ANTES do gap e mostra tudo num card de destaque na página.

O card aparece **automaticamente** na página do host se houver crash
detectado. Mostra:

- **Quando**: `crash_at → recovered_at`, com duração do downtime
- **CPU pico (10 min antes)**: maior valor + média
- **RAM pico (10 min antes)**: maior valor + média
- **Disco %**: cada disco no momento do crash
- **Top-10 processos** no último snapshot ANTES do crash (fundamental
  pra identificar "quem consumiu tudo")
- **Windows Event Log**: eventos de crit/warn na janela do crash
  (-30min até +30min) — BSOD, Kernel-Power, BugCheck, etc

Thresholds visuais: CPU/RAM/disco ≥ 90% destaca em **vermelho**,
≥ 75% em **amarelo**.

### Adicionado — agente v1.8.0 coleta Event Log do Windows

Via PowerShell `Get-WinEvent`, roda a cada 5 min no ciclo de eventos
do agente. Filtra IDs importantes:

| ID | Log | Severidade | O que é |
|----|-----|-----------|---------|
| **41** | System | crit | Kernel-Power — sistema reiniciou sem desligar corretamente |
| **1001** | Application | crit | BugCheck — BSOD com código do erro |
| **6008** | System | crit | Shutdown anterior foi inesperado |
| **6005** / **6006** | System | info | Boot / shutdown limpo |
| **7000-7034** | System | warn | Serviço não iniciou / parou inesperado |
| **7 / 51** | System | crit | Erro de disco / paging |
| **129** | System | warn | Timeout de I/O em controladora |

Persistência via `C:\ProgramData\FormatoFMS\Agent\last_event.ts` evita
duplicar envios. Lotes de 50 eventos por POST pra não bater em limite
do servidor.

### Adicionado — preservação de 24h de `procs_snapshot`

Antes: cada snapshot novo APAGAVA o anterior (só o mais recente ficava).
Resultado: quando travava, perdia a informação de "o que estava rodando
naquele minuto".

Agora: mantém 24h de histórico de snapshots. Expurgo automático por
TTL de 24h a cada envio. Ocupa pouco espaço (~1440 registros/host/dia).

### Novo endpoint

`GET /api/host/{hostname}/crash_analysis`

Resposta sem crash recente:
```json
{"has_crash": false, "reason": "nenhum gap de checkin > 5min detectado"}
```

Resposta com crash:
```json
{
  "has_crash": true,
  "crash_at": "2026-11-30 14:20:00",
  "recovered_at": "2026-11-30 14:46:00",
  "gap_duration_sec": 1560,
  "metrics_before": {
    "cpu_pct": {"last": 98, "max": 98, "avg": 83, "n": 11},
    "mem_pct": {"last": 95, "max": 95, "avg": 85, "n": 11}
  },
  "disks_before": {"disk_c_pct": 87.0},
  "procs_snapshot_ts": "2026-11-30 14:19:00",
  "procs_snapshot": [{"name": "chrome.exe", "cpu": 85, "ram_mb": 2048, "pid": 1234}, ...],
  "winlog_events": [
    {"ts": "...", "severity": "crit", "source": "winlog_system_41",
     "message": "[EventID 41] Sistema reiniciado sem desligar corretamente"},
    ...
  ],
  "winlog_count": 2
}
```

### Testes rodados

```
--- crash_analysis detecta o gap ---
  crash_at: 2026-11-30 17:17:46 → recovered_at: 17:43:47
  gap: 1561s (26min)
  CPU pico 98%, RAM pico 95% nos 10min antes
  Disco C: em 87% no momento
  procs_snapshot capturado 1 min antes: chrome.exe 85.3% CPU, 2GB RAM
  Windows Event Log: 2 eventos crit na janela
    - Kernel-Power EventID 41
    - EventLog EventID 6008 (shutdown inesperado)

--- Teste 2: host sem crash recente ---  has_crash: False  OK
--- Teste 3: host sem agente ---  has_crash: False  OK
--- Teste 4: host inexistente -> 404  OK
```

### Como usar pra analisar o travamento de ontem

1. Deploy v1.12.0 (ver abaixo)
2. **Reinstale o agente v1.8.0** no NTB-021 (pra ter coleta do EventLog
   funcionando dali pra frente — eventos antigos do Windows continuam
   lá no host, próxima coleta pega os últimos 10 min)
3. Abre `http://srv02:9100/host/NTB-021`
4. Rola até o card vermelho "⚠ Último travamento detectado"

**Observação importante:** pro travamento de HOJE o NTB-021 ainda não
tinha o agente v1.8.0 rodando, então o `winlog_events` vai aparecer
vazio — nesse caso o diagnóstico fica com CPU/RAM/disco/procs da hora
do crash (o que já ajuda muito). Pra crashes FUTUROS depois de
reinstalar v1.8.0, o Event Log vai estar lá com o motivo exato (se foi
BSOD, qual driver, etc).

### Deploy

```batch
server\aplicar_update.bat  (como admin)
```

Pra o diagnóstico de crash funcionar completo, reinstale o agente
v1.8.0 nas máquinas:

1. Após o `aplicar_update.bat`, baixe o ZIP novo do painel
   (`http://srv02:9100/download/agente`)
2. Extrai e roda `install.bat` como admin em cada máquina
   (ou re-roda o instalador do serviço)
3. O agente v1.8.0 começa a enviar eventos do Windows a cada 5 min

Confirme em `http://srv02:9100/api/health` → `"version":"1.12.0"`.

---

## v1.11.0 — 30/11/2026 (histórico de eventos por host + fix da versão do instalador do agente)

### Corrigido — build do agente gerava `FormatoFMS-Agent-v1.6.0-Setup.exe` sempre

Mesmo bug do servidor que corrigi na v1.10.5/v1.10.6/v1.10.8: o
`installer.iss` do agente tinha `#define MyAppVersion "1.6.0"` hardcoded
e o `build.bat` do agente também referenciava `v1.6.0` no echo final.

**Fix (mesmo padrão aplicado ao build do servidor):**

- `agent/build.bat` agora **lê a versão direto do `agent.py`** (`VERSION
  = "x.y.z"`) e passa pro ISCC via `/DMyAppVersion=1.7.1`. Fonte única
  de verdade.
- `agent/installer.iss` usa `#ifndef MyAppVersion` com fallback
  `"1.7.1"` — se o build.bat não passar `/D`, ainda sai com valor
  sensato.
- `OutputBaseFilename=FormatoFMS-Agent-v{#MyAppVersion}-Setup` já estava
  certo — o `.exe` agora sai como `FormatoFMS-Agent-v1.7.1-Setup.exe`.

### Adicionado — card "Histórico de eventos" na página do host

### Adicionado — card "Histórico de eventos" na página do host

Antes os eventos (do `agent_events`) só apareciam na aba Overview, com os
20 últimos de **todos** os hosts juntos. Agora, abrindo qualquer host
(`/host/NTB-021`), na parte de baixo da página aparece um novo card
**"Histórico de eventos"** com todo o histórico daquele host específico.

Recursos:

- **Paginação**: carrega 100 eventos por vez, botão "Carregar mais 100"
  no fim pra ir puxando. Suporta até o histórico completo (~180 dias por
  padrão, pelo `retention_events_days`).
- **Contador no topo**: "N no total · últimos 30d: crit: X / warn: Y /
  info: Z" (colorido por severidade).
- **Filtro de severidade**: dropdown "Todas / Crit / Warn / Info / OK".
- **Visual consistente** com o card de eventos do Overview — mesmas
  cores por severidade, mesma estrutura de linha.
- **Botão de refresh** pra recarregar manualmente.
- **Histórico preservado após reinstalar o agente**: a query usa `host_id`
  e pega eventos de todos os agentes (ativos e revogados) do host, então
  reinstalação não zera o histórico visual.

### Novo endpoint

`GET /api/host/{hostname}/events?limit=100&offset=0&severity=crit`

- `limit`: 1–500 (default 100)
- `offset`: paginação
- `severity`: filtro opcional (`info`/`warn`/`crit`/`ok`)

Resposta:
```json
{
  "total": 1234,
  "severities": {"info": 1100, "warn": 100, "crit": 34},
  "events": [{"ts": "...", "severity": "warn", "source": "...", "message": "..."}, ...],
  "limit": 100, "offset": 0
}
```

Exclui automaticamente `source='procs_snapshot'` (lixo visual — é o
snapshot de processos renovado a cada 1 min).

### Testes rodados

```
--- Listagem simples ---
  total: 100 (exclui 50 procs_snapshot)
  severities: {'crit': 20, 'info': 50, 'warn': 30}
--- Paginacao limit=10 offset=0 ---  OK
--- Paginacao offset=50 ---  OK
--- Filtro severity=crit ---  retornou os 20 crit
--- Host inexistente ---  HTTP 404
--- Host sem agente ---  total 0, empty
--- Historico preservado apos reinstalacao ---
  antes: 100 eventos (agente velho revogado)
  depois: 105 (velho + 5 novos no agente novo)
```

### Retenção

Os eventos são mantidos por `retention_events_days` (default 180 dias,
configurável via `/api/config`). O loop de retention expurga eventos
mais antigos automaticamente — isso não mudou.

### Deploy

```batch
server\aplicar_update.bat  (como admin)
```

Troca `app.py` + `host_html.py`. Nenhuma migração de banco.

Abre qualquer host em `http://srv02:9100/host/NOME` e vê o card novo no
final da página.

Confirme em `http://srv02:9100/api/health` → `"version":"1.11.0"`.

---

## v1.10.8 — 27/11/2026 (fix do build.bat — "sintaxe do comando incorreta")

### Corrigido — build.bat falhava com "A sintaxe do comando está incorreta"

**Sintoma na v1.10.7:**
```
C:\...\servidor>build.bat
A sintaxe do comando esta incorreta.
```

**Causa:** eu tinha tentado parsear a versão com um `findstr /r /c:"^VERSION
*= *\""` dentro de um `for /f ('...')`. As aspas aninhadas + escape de `\"`
dentro das aspas do `for /f` quebravam o parsing no CMD antes mesmo de
chegar no findstr.

**Fix:** parsing mais simples via arquivo temporário:

```batch
findstr /b "VERSION" app.py > "%TEMP%\fms_ver.txt"
for /f "tokens=2 delims== " %%V in (%TEMP%\fms_ver.txt) do set VERSION=%%~V
del "%TEMP%\fms_ver.txt" >nul 2>&1
set VERSION=%VERSION:"=%
```

Sem aspas aninhadas, sem regex, sem escape hell. Testado parsing
simulado — produz `1.10.8` corretamente, `.exe` gerado com nome certo:

```
Versao detectada em app.py: 1.10.8
Nome do .exe: FormatoFMS-v1.10.8-Setup.exe ✓
```

### Mantido de todas as versões anteriores

Tudo funcional da v1.10.7 (CPU AMD via registro Windows), v1.10.6
(uptime UTC/local), v1.10.5 (build.bat lê versão do app.py), v1.10.4+
(uptime com gap), v1.10.3 (diagnóstico WMI), v1.10.2 (aba Etiquetas),
v1.10.1 (import defensivo), v1.10.0 (etiquetas QR).

### Como testar

No servidor, pasta `server\`:

```cmd
build.bat
```

Deve imprimir:

```
Versao detectada em app.py: 1.10.8
Compilando installer.iss com MyAppVersion=1.10.8 ...
OK - Instalador gerado em output\FormatoFMS-v1.10.8-Setup.exe
```

### Deploy do painel

Se só quer atualizar o painel em execução (sem gerar novo .exe):

```batch
server\aplicar_update.bat  (como admin)
```

Esse script sempre funcionou bem — não depende do build.bat.

Confirme em `http://srv02:9100/api/health` → `"version":"1.10.8"`.

---

## v1.10.7 — 27/11/2026 (fix CPU AMD + remoção do botão testar WMI)

### Corrigido — CPUs AMD apareciam como "não identificado" / "- · 4c/8t"

**Investigação:** o bug só acontecia em processadores AMD (NTB-002 AMD
vs NTB-021 Intel que funcionou perfeitamente). Em alguns Windows com AMD,
`Win32_Processor.Name` retorna **vazio** — não é bug do Windows, é
particularidade do driver/BIOS, bem documentado em várias máquinas AMD.

**Fix:** adiciona o **Registro do Windows** como fonte primária em dois
pontos:

**1. Agente (v1.7.1)** — hierarquia de leitura do nome da CPU:

```
  1) HKLM\HARDWARE\DESCRIPTION\System\CentralProcessor\0\ProcessorNameString
     ↳ Fonte canônica. Colocada pelo kernel no boot. Nunca falha em
       Intel/AMD/ARM. Não depende de WMI.
  2) wmic cpu Name       (fallback pro Win10, pode falhar em Win11 24H2+)
  3) PowerShell CIM      (fallback moderno)
```

Mesmo para `SystemManufacturer` / `SystemProductName` — tenta registro
(`HKLM\HARDWARE\DESCRIPTION\System\BIOS`) antes de WMI.

**2. Servidor WMI remoto (`wmi_probe.py`)** — se `Win32_Processor.Name`
voltar vazio, cai pro **StdRegProv** do WMI que lê o registro remoto na
máquina alvo. Mesma chave `HARDWARE\DESCRIPTION\System\CentralProcessor\0\
ProcessorNameString`. Funciona em qualquer host Windows com credencial
WMI válida e porta 135/DCOM aberta.

### Removido — botão "testar WMI" da página do host

Causava confusão e ocupava espaço. A detecção via registro + WMI remoto
resolve o problema sem precisar de ação manual.

Endpoint `POST /api/hosts/{id}/wmi_test` continua existindo no servidor
(pra quem quiser usar via curl pra diagnóstico), mas não tem botão na UI.

### Como aplicar

1. **Servidor**: `aplicar_update.bat` como admin (troca `wmi_probe.py`,
   `app.py`, `host_html.py`)
2. **Agente v1.7.1**: reinstalar nas máquinas AMD onde a CPU aparece como
   "não identificado" — baixe o ZIP novo do painel. **Agentes v1.6.0+
   em máquinas Intel não precisam atualizar** (já funcionam).

### Quando vai aparecer a CPU no NTB-002

Opções (em ordem de preferência):

- **A) Cadastre credencial WMI** na aba Credenciais e espere 5 min. O
  servidor vai pollar o host via WMI remoto e o fallback do registro
  pega o nome da CPU.
- **B) Reinstale o agente v1.7.1** no NTB-002. No próximo checkin de
  hwinfo (próximo enroll ou até 24h), vai enviar o cpu_model lido do
  registro local. Não depende de credencial no servidor.

Confirme em `http://srv02:9100/api/health` → `"version":"1.10.7"`.

---

## v1.10.6 — 27/11/2026 (uptime negativo — fix definitivo do mismatch UTC/local)

### Corrigido — uptime mostrando "-41min"

**Sintoma na v1.10.5:** card de UPTIME virou `-41min` (negativo).

**Causa:** `now_iso()` grava o `agent_metrics.ts` em **UTC** (`datetime.utcnow()`).
Meu fix da v1.10.4 usava `datetime.now()` (local) na subtração. Em servidor
com timezone diferente de UTC, a diferença entre o `gap_boot` (UTC) e o
`datetime.now()` (local) deu negativo.

**Fix:** todo cálculo de uptime **sempre em UTC** (consistente com o que
está no banco). Converte pra local **só na hora de formatar pro display**.
Também adicionei `max(0, …)` como última defesa contra clock skew — se
ainda assim der negativo por algum motivo (relógio do agente futuro, p.ex.),
mostra 0 em vez de valor absurdo + registra warning no log.

Algoritmo novo (resumido):

```python
# Sempre em UTC:
gap_boot_utc = parse(ts_do_banco)            # UTC
delta_sec    = utcnow() - gap_boot_utc        # UTC - UTC = sem drift

# Sanity: nunca negativo
if delta_sec < 0: ignora gap, cai no fallback do kernel

# Converte APENAS pro display:
offset      = datetime.now() - datetime.utcnow()
boot_local  = gap_boot_utc + offset
display     = boot_local.strftime("%d/%m %H:%M")
```

Funciona em servidor configurado em UTC, UTC-3 (BRT), ou qualquer outro
TZ — o cálculo é sempre em UTC e a conversão pro display é por offset do
sistema.

### Mantido da v1.10.5

- `build.bat` lê versão do `app.py` automaticamente

### Deploy

```batch
server\aplicar_update.bat  (como admin)
```

Só muda o `app.py`. O display vai voltar a mostrar algo sensato tipo
`"Desde 27/11 15:56"` em vez de `-41min`.

Confirme em `http://srv02:9100/api/health` → `"version":"1.10.6"`.

---

## v1.10.5 — 27/11/2026 (fix do versionamento do instalador .exe)

### Corrigido — build.bat gerava `FormatoFMS-v1.9.4-Setup.exe` sempre

**Sintoma:** compilando a v1.10.4 (ou qualquer v1.9.5+), o `.exe` gerado
pelo Inno Setup saía com `v1.9.4` no nome. Também o "AppVersion" nos
metadados do instalador ficava congelado.

**Causa:** o `installer.iss` tinha `#define MyAppVersion "1.9.4"` hardcoded
desde a v1.9.4. Minhas atualizações de versão (v1.9.5+) só mexiam no
`app.py` — nunca tocavam o installer.iss. O `OutputBaseFilename` usa
`v{#MyAppVersion}` no nome do arquivo, então saía tudo com 1.9.4.

**Fix:**

1. **`build.bat` agora extrai a versão direto do `app.py`** e passa pro
   ISCC via `/DMyAppVersion=1.10.5`. Fonte única de verdade — mudou o
   `VERSION` no `app.py`, o instalador segue junto.

2. **`installer.iss`** usa `#ifndef MyAppVersion` — se o `/D` não for
   passado, cai no fallback hardcoded (agora `1.10.5`), mas o normal é
   build.bat sempre passar.

3. Agora o arquivo sai como `output\FormatoFMS-v1.10.5-Setup.exe` e o
   metadado `AppVersion=1.10.5` dentro do instalador bate.

### Como testar

No servidor, abre o CMD na pasta `server\` e roda:

```cmd
build.bat
```

Deve imprimir no início:

```
============================================================================
 Versao detectada em app.py: 1.10.5
============================================================================
```

E no final:

```
 OK - Instalador gerado em output\FormatoFMS-v1.10.5-Setup.exe
```

### Mantido de todas as versões anteriores

Tudo funcional da v1.10.4 (uptime com detecção de gap), v1.10.3 (botão
testar WMI), v1.10.2 (aba Etiquetas), v1.10.1 (import defensivo),
v1.10.0 (etiquetas QR), v1.9.5 (CPU via WMI remoto).

### Deploy

```batch
server\aplicar_update.bat  (como admin)
```

Esse patch só afeta `build.bat` + `installer.iss` + `app.py` (bump do
VERSION). Nenhum .py de runtime mudou — o impacto é só pra quem **rebuilda
o instalador** (`build.bat`).

Se você só quer atualizar o painel existente, `aplicar_update.bat`
continua sendo o jeito. Se você for gerar um .exe pra distribuir pra novas
máquinas, use `build.bat` agora com o fix.

Confirme em `http://srv02:9100/api/health` → `"version":"1.10.5"`.

---

## v1.10.4 — 27/11/2026 (fix uptime bugado em Windows com Fast Startup)

### Corrigido — uptime acumulando mesmo após desligar o notebook

**Sintoma:** "1d 0h · Desde 26/11 17:56" mesmo depois de desligar o
notebook várias vezes. O uptime não zerava e o timestamp estava em UTC.

**Causas:**

1. **Windows 11 Fast Startup** (habilitado por padrão): ao "desligar", o
   Windows faz hibernate parcial do kernel. Ao religar, `psutil.boot_time()`
   retorna o MESMO timestamp do boot anterior — do ponto de vista do
   kernel, o uptime nunca zerou. Resultado: `uptime_sec` acumula por dias
   ou semanas.
2. **`datetime.utcnow()`** no servidor formatava o timestamp em UTC sem
   converter — pro Brasil aparecia 3h diferente.

**Fix:** servidor agora detecta **gap no checkin do agente** no histórico
de métricas:

- Se o agente ficou mais de 10 min sem reportar (notebook off/sleep), o
  "Desde X" vira o momento em que o agente voltou, não o boot do kernel.
- Resposta da API ganha 2 campos novos: `uptime_source` (`"kernel"` ou
  `"detected_gap"`) e `uptime_sec_effective` (segundos desde a volta,
  descontando o tempo offline).
- UI mostra "(desde volta)" em cinza quando o uptime foi corrigido por
  detecção de gap — tooltip explica que o kernel pode estar inflado pelo
  Fast Startup.
- Timestamp agora usa `datetime.now()` (local) em vez de `utcnow()`.

**Comportamento esperado:**

- Máquina ligada continuamente: mostra uptime do kernel normalmente
- Máquina com off/sleep > 10 min: mostra tempo desde a volta, com a
  nota "(desde volta)" em cinza ao lado

### Testes

```
Cenário 1: sem gap (Fast Startup acumulando uptime)
  uptime_sec_effective: 90000s = 25h (uptime do kernel normal)

Cenário 2: gap de 4h no checkin (notebook desligado 4h)
  gap_boot: 2026-11-27 15:40:54
  gap_boot ha 541s atras (~9min desde volta)
  uptime_sec_effective: 540s (9m - desde volta, nao 30h do kernel)
```

### Deploy

```batch
server\aplicar_update.bat  (como admin)
```

Troca `app.py` + `host_html.py`. O fix funciona **retroativamente**: o
servidor analisa o histórico de `agent_metrics` existente — não precisa
esperar nenhum ciclo novo.

Confirme em `http://srv02:9100/api/health` → `"version":"1.10.4"`.

---

## v1.10.3 — 27/11/2026 (diagnóstico de WMI remoto - CPU bugada)

### Adicionado — botão "testar WMI" na página do host

Quando o campo CPU aparece como "não identificado" (ou em qualquer momento
pra re-verificar), aparece um link **[testar WMI agora]** ao lado. Clique
→ o servidor tenta WMI remoto em tempo real e mostra:

- **Sucesso**: cpu_model, cores/threads, OS detectado → já atualiza o
  banco e recarrega a página em 2s
- **Sem credencial**: avisa que precisa cadastrar `wmi_default` na aba
  Credenciais
- **Access denied**: usuário sem permissão de admin no host
- **RPC unavailable**: firewall do host bloqueando porta 135/DCOM
- **Logon failure**: credencial inválida
- **Hostname não resolve**: problema de DNS

Cada erro vem com **dica contextual** do que fazer.

Endpoint novo: `POST /api/hosts/{id}/wmi_test`.

### Corrigido — logs do WMI loop agora visíveis

Os `log.debug` que ocultavam o motivo das falhas viraram `log.info` e
`log.warning` — aparecem no arquivo de log sem precisar mudar config.

Logs novos no `fms-*.log`:

```
WARNING wmi_loop: sem credencial 'wmi_default' nem 'ad_bind' cadastrada.
        Nenhum host sera pollado por WMI...  (aparece 1x quando falta)
INFO    wmi_loop: ciclo iniciado, 23 host(s) elegivel(is), intervalo=300s
INFO    WMI OK em NTB-002: cpu_model='Intel i5-8365U' cores=4 threads=8 ...
WARNING WMI falhou em NTB-005 (user=formato\suporte): The RPC server is unavailable
INFO    wmi_loop: ciclo terminou. 18 OK, 5 sem cpu_model.
```

### Deploy

1. Extrai o ZIP em `C:\temp\`
2. Executa `server\aplicar_update.bat` como admin

Troca 2 arquivos (`app.py` + `host_html.py`).

Depois:

1. Abra `http://srv02:9100/host/NTB-002` (ou qualquer host com CPU bugada)
2. Na linha **CPU**, clique **[testar WMI agora]**
3. Em ~5s vai aparecer o erro exato ou o modelo da CPU detectado

Se der erro, me manda o texto que apareceu que eu te dou o próximo passo.

Confirme em `http://srv02:9100/api/health` → `"version":"1.10.3"`.

---

## v1.10.2 — 27/11/2026 (aba dedicada "Etiquetas" com seleção visual + preview do formato)

### Adicionado — aba Etiquetas no menu principal

Nova aba no nav superior (entre Credenciais e Config). Toda a feature de
batch de etiquetas foi movida pra lá, saindo da aba Hosts. A aba Hosts
volta a ser uma lista limpa (sem checkboxes nem botões flutuantes de
etiqueta).

Dentro da nova aba:

- **Dropdown de formato** com as 4 opções (Compacta, A4 single, A4 grid,
  Zebra) + **preview em escala reduzida** do layout do formato escolhido
  ao lado do dropdown
- **2 botões de ação principais** bem visíveis:
  - "Baixar de todos os N hosts" (ação primária, verde) — usa o formato
    escolhido
  - "Baixar dos N selecionados" (ação secundária)
- **Lista de hosts** com checkboxes, filtros próprios (busca por texto,
  classificação, status) e contador de selecionados no topo
- **Botões "Marcar visíveis" / "Desmarcar visíveis"** nos filtros — útil
  pra marcar todas as estações rapidamente, por exemplo, depois filtrar
  por "workstation"

### Removido — botão "Zebra 62×29mm" da aba de host (herdado da v1.10.1)

Na aba de detalhe do host, continua só **Compacta 25×40mm** (padrão) e
**A4 (1 etiqueta grande)**. Pro Zebra use a aba Etiquetas dedicada.

### Removido — botões feios do topo da aba Hosts + checkboxes

Os botões "Etiquetas (selecionados)" / "Baixar todas as etiquetas (A4)"
que ficavam no header da aba Hosts foram removidos. A feature equivalente
está agora na aba Etiquetas, com visual consistente.

### Mantido da v1.10.1

- Import defensivo do `labels.py` (servidor sobe mesmo se o arquivo
  faltar; rotas retornam HTTP 503 com mensagem clara)
- `aplicar_update.bat` com validação (aborta antes de reiniciar se algo
  falhou na cópia)
- CSS dos botões `.lbl-btn` legíveis no tema escuro e claro

### Deploy

1. Extrai o ZIP em `C:\temp\`
2. Executa `server\aplicar_update.bat` como admin

Troca 2 arquivos (`dashboard_html.py` + `host_html.py`). Não precisa
reiniciar mais nada além do que o próprio script faz.

Confirme em `http://srv02:9100/api/health` → `"version":"1.10.2"`.

### Pendente

- CPU `- · 4c/8t` no NTB-002 — depende de ver logs do WMI do servidor pra
  saber se é credencial, firewall ou agente antigo. Me manda quando puder.
- Internacionalização (PT/EN/ES) — guardado pro fim, antes da release final.

---

## v1.10.1 — 27/11/2026 (robustez do deploy + ajustes de UI da etiqueta)

### Corrigido — servidor caía em pausa se faltasse labels.py

**Causa raiz:** o `app.py` da v1.10.0 fazia `import labels as _labels` direto
no topo do módulo. Se por qualquer motivo o `labels.py` não estivesse em
`C:\Program Files\FormatoFMS\` (deploy parcial, arquivo esquecido no copy),
o Python crashava em loop e o NSSM jogava o serviço em "pausa". Foi exatamente
o que aconteceu num deploy em produção.

**Fix:**

- Import do `labels` agora é em try/except — se falhar, o painel **sobe
  mesmo assim**, loga um WARNING e as rotas de etiqueta retornam HTTP 503
  com mensagem clara ("labels.py nao disponivel") em vez de derrubar tudo.
- Helper `_require_labels()` aplicado em cada endpoint de etiqueta.
- Lição: nunca mais import "hard" no topo pra módulo novo de feature.

### Corrigido — aplicar_update.bat com validação

Agora o script:
- Conta quantos arquivos foram copiados com sucesso
- **Aborta antes de reiniciar o serviço** se algum copy falhou
- **Valida que os arquivos essenciais existem no destino** depois da cópia

Isso evita exatamente o cenário "serviço reiniciou mas faltou um arquivo".

### Corrigido — botões da etiqueta ilegíveis no tema escuro

Os botões "Compacta" / "A4 avulso" / "Zebra" usavam
`var(--panel-alt, #f5f5f5)` mas `--panel-alt` não existe no dashboard dark
→ caía no fallback branco quase invisível, parecendo desabilitado.

Agora usam classes dedicadas (`.lbl-btn`, `.lbl-btn-primary`, `.lbl-btn-secondary`)
com cores concretas via `rgba(255,255,255,.08)` que funcionam bem no dark
mode.

### Removido — botão "Zebra 62×29mm" da aba de host

Decisão de UX: apenas **Compacta 25×40mm** (padrão, estilo da etiqueta já
em uso) e **A4 (1 etiqueta grande)**. O formato Zebra continua disponível
via batch da aba Hosts pra quem tiver impressora térmica dedicada, só não
polui mais a aba de detalhe individual.

### Deploy

**Se o serviço estiver rodando v1.10.0 saudável:**

1. Extrai o ZIP em `C:\temp\`
2. Executa `server\aplicar_update.bat` como admin → faz tudo sozinho

**Se o serviço estiver em pausa/parado:**

Com a v1.10.1, o próprio `aplicar_update.bat` recupera — ele para o
serviço (mesmo parado dá OK), copia tudo, valida que não faltou nada, e
inicia. Se ainda assim não subir, veja o log de stderr - o import
defensivo garante que a mensagem de erro seja útil.

Confirme em `http://srv02:9100/api/health` → `"version":"1.10.1"`.

---

## v1.10.0 — 27/11/2026 (etiquetas com QR code pros dispositivos)

### Adicionado — etiquetas imprimíveis com QR code

**O pedido:** gerar etiqueta pra colar nos dispositivos com QR code apontando
pra página do device no painel + nome do device. Modelo de referência: uma
etiqueta real já colada nos notebooks com formato vertical compacto, QR
grande e nome rotacionado 90° na lateral.

**4 formatos disponíveis:**

| Formato | Tamanho | Uso |
|---|---|---|
| `compact` | 25×40mm vertical (sticker) | Padrão — estilo da etiqueta já em uso nos notebooks Samsung |
| `zebra_62x29` | 62×29mm horizontal | Impressora térmica Zebra dedicada |
| `a4_single` | 100×50mm em A4 | 1 etiqueta grande por folha A4, impressora comum |
| `a4_grid` | Grid 3×8 = 24/folha A4 | **Deploy em massa** — folha A4 adesiva, cortar e colar |

**Onde aparece:**

1. **Preview inline na aba de detalhe do host** (`/host/{hostname}`):
   - Mostra como vai ficar a etiqueta impressa, em tamanho real
   - Carrega automaticamente ao abrir a página (SVG inline, não depende de
     geração em runtime pelo navegador)
   - 3 botões ao lado: "Compacta 25×40mm", "Zebra 62×29mm", "A4 avulso" →
     abre página pra imprimir com Ctrl+P

2. **Aba Hosts — botões no topo direito:**
   - **"Etiquetas (selecionados)"**: imprime etiquetas dos hosts marcados
     nos checkboxes da lista (novo checkbox na primeira coluna + checkbox
     "marcar todos" no cabeçalho). Prompt escolhe o formato.
   - **"Baixar todas as etiquetas (A4)"**: gera folha A4 grid 3×8 com
     todos os hosts cadastrados, pronta pra imprimir em papel adesivo e
     cortar — guias de corte pontilhadas visíveis na impressão.

**Como o QR funciona:**

- Aponta pra `http://srv02:9100/host/{hostname}` (base URL vem do header
  `Host` da request — evita gerar QR com `localhost` quando o admin abre o
  painel por IP)
- Admin escaneia com celular → cai na página de detalhe do host no painel
  (pede login se não estiver autenticado)
- QR code gerado no servidor via biblioteca Python `qrcode` → SVG inline no
  HTML → vetor perfeito na impressão

**Dependência nova:** `qrcode[pil]>=7.4.2` em `requirements.txt`. Se a
biblioteca não estiver instalada quando atualizar, o painel sobe normal, as
etiquetas mostram placeholder "pip install qrcode[pil]" no lugar do QR, e
tudo o mais funciona. Pra ativar:

```batch
"C:\Program Files\FormatoFMS\venv\Scripts\python.exe" -m pip install qrcode[pil]
nssm restart FormatoFMS
```

**Endpoints novos:**

| Endpoint | Função |
|---|---|
| `GET /host/{hostname}/label?fmt=X` | Página printável de 1 etiqueta |
| `GET /api/host/{hostname}/label_preview` | SVG inline pro preview na aba do host |
| `GET /labels/all?fmt=a4_grid` | Baixa todas as etiquetas em A4 |
| `POST /labels/batch` | Etiquetas de uma seleção (JSON `{host_ids, fmt}`) |
| `GET /api/labels/formats` | Lista formatos + status da lib qrcode |

### Testes rodados

```
qr_available: False (teste roda sem qrcode instalado)
Placeholder renderiza quando qrcode nao instalado: OK
  [compact] HTML 3294 bytes: OK
  [zebra_62x29] HTML 3905 bytes: OK
  [a4_single] HTML 4004 bytes: OK
  [a4_grid] HTML 5250 bytes: OK
Preview inline: OK

--- /labels/all ---
  Retornou 7878 bytes com 5 hosts: OK
--- /labels/batch (host_ids=[1,3,5], fmt=compact) ---
  Retornou com 3 hosts selecionados (sem o 2 e o 4): OK
--- Validacoes ---
  Formato invalido -> 400: OK
  Host inexistente -> 404: OK
  Batch vazio -> 400: OK
  Batch ids nao-int -> 400: OK
```

### Deploy — use o `aplicar_update.bat` automatizado

A pasta real da instalação é `C:\Program Files\FormatoFMS\` (sem subpasta
`servidor`). Nas instruções anteriores eu colocava `\servidor\` no destino
do `copy` — o `copy` do Windows com destino inexistente **cria um arquivo**
com esse nome em vez de erro, o que fez o deploy silenciosamente falhar e
jogar o serviço em pausa. Agora tem um script que resolve tudo:

1. Extrai o ZIP em qualquer pasta (ex: `C:\temp\`)
2. Clica com botão direito em `server\aplicar_update.bat` → "Executar
   como administrador"

O script para o serviço, copia os arquivos pro **caminho certo**, roda
`pip install -r requirements.txt` no venv (instala `qrcode[pil]`), reinicia
o serviço e confirma a versão em `/api/health`.

Se o serviço estava preso em "pausa" por causa do deploy antigo, rode
`hotfix_servico_pausado.bat` como admin **antes** do `aplicar_update.bat`:
ele recria o venv do zero com tudo do `requirements.txt` instalado.

Confirme em `http://srv02:9100/api/health` → `"version":"1.10.0"`.

### Próximos passos pendentes (guardados pra release final)

- **Internacionalização (PT/EN/ES)** do instalador + dashboard + logs do
  agente — fica pra última fase, quando o resto estiver pronto.

---

## v1.9.5 — 27/11/2026 (CPU por marca/modelo via WMI remoto)

### Corrigido — CPU aparece como "- · 6c/8t" sem nome do modelo

**Sintoma reportado:** página de detalhe do host mostra
`CPU:     - · 6c/8t`, sem a marca e modelo (ex: "Intel Core i7-10700").

**Causa:** o agente coleta `cpu_model` via `wmic cpu Name` no Windows. Esse
comando foi **deprecated no Windows 11 22H2 e removido em versões recentes**
(23H2+, Windows Server 2025). Nessas máquinas o `wmic` falha silenciosamente
e o campo fica NULL. `psutil.cpu_count()` continua funcionando → aparece só
`6c/8t` sem nome.

**Fix em duas frentes:**

**1. WMI remoto do servidor coleta CPU identificado**

O servidor já faz polling WMI nos hosts classificados como server/estação.
Agora ele consulta `Win32_Processor` (que continua disponível via CIM):

```python
for cpu in c.Win32_Processor():
    cpu_names.append(cpu.Name)
    cpu_cores   += cpu.NumberOfCores
    cpu_threads += cpu.NumberOfLogicalProcessors
```

Isso popula `hosts.cpu_model`, `cpu_cores`, `cpu_threads` e
`mem_total_bytes` **independente da versão do agente** — inclusive em máquinas
com agente v1.2.0 ainda rodando. Normalização:

- 1 socket: `Intel(R) Core(TM) i5-10400 CPU @ 2.90GHz`
- Dual socket (mesmo modelo): `Intel(R) Xeon(R) Gold 6338 CPU @ 2.00GHz`
  com cores/threads **somados** (64 cores / 128 threads)
- Modelos diferentes: `CPU A + CPU B`
- Espaços duplos removidos: `Intel(R)  Core(TM)   i5` → `Intel(R) Core(TM) i5`

O `UPDATE hosts` usa `COALESCE(novo, antigo)` — se o WMI de uma coleta não
devolver o campo, **mantém** o valor atual em vez de apagar.

**2. Agente v1.7.0 com fallback PowerShell/CIM pro `wmic` removido**

```python
cpu_model = _wmic("cpu", "Name") or _ps_cim("Win32_Processor", "Name")
```

O fallback usa:
```powershell
(Get-CimInstance -ClassName Win32_Processor | Select -ExpandProperty Name) -join ' + '
```

Isso resolve máquinas sem WMI remoto ativo (por firewall, por exemplo) —
desde que o agente seja v1.7.0+.

### Propagação: quando a CPU vai aparecer

- **Máquinas com WMI remoto ativo** (credencial `wmi_default` ou `ad_bind`
  cadastrada + porta 135/DCOM aberta): próximo ciclo WMI, até 5 min
- **Máquinas sem WMI remoto mas com agente v1.7.0+**: próximo ciclo hwinfo
  do agente (1x por dia OU no próximo enroll)
- **Agentes v1.2.0 em máquinas sem WMI remoto**: continua sem nome até
  reinstalar pra v1.7.0+

Pra ver imediato, reinicie o servidor (dispara ciclo WMI em 1 min) ou
reinstale um agente (dispara enroll que envia hwinfo).

### Testes rodados

```
Antes do WMI:
  cpu_model=None, cores=6, threads=8   <- caso reportado pelo user

Depois do WMI:
  cpu_model = 'Intel(R) Xeon(R) Silver 4210R CPU @ 2.40GHz'
  cores     = 20
  threads   = 40
  mem_total = 68719476736 (64GB)

--- WMI sem dados: COALESCE preserva ---
  cpu_model mantido: 'Intel(R) Xeon(R) Silver 4210R CPU @ 2.40GHz' OK

--- Normalizacao ---
  [OK] 1 socket intel: Intel(R) Core(TM) i5-10400 CPU @ 2.90GHz 6/12
  [OK] dual xeon: Intel(R) Xeon(R) Gold 6338 CPU @ 2.00GHz 64/128
  [OK] AMD Ryzen: AMD Ryzen 5 5600G with Radeon Graphics 6/12
  [OK] dual mixed: CPU A + CPU B 8/16
  [OK] sem CPU: model=None cores=None threads=None
```

### Deploy

Hot-swap no servidor:

```batch
nssm stop FormatoFMS
copy /y app.py wmi_probe.py C:\Program Files\FormatoFMS\servidor\
nssm start FormatoFMS
```

Confirme em `http://srv02:9100/api/health` → `"version":"1.9.5"`.

A CPU começa a aparecer nos cards de hosts com WMI remoto ativo em até 5 min
(1 ciclo do poller). Nos outros, conforme o agente for atualizado pra v1.7.0+.

---

## v1.9.4 — 27/11/2026 (substitui "atualizar"/"desrevogar" por "excluir" — modelo limpo)

### Mudado — UI de ações do agente simplificada

**Feedback do usuário:** o fluxo "atualizar → desrevogar" ficou confuso.
O modelo mais profissional é apenas **excluir** o registro e deixar o agente
voltar pelo caminho natural: reinstalação na máquina (que faz enroll novo) ou
scan de rede (que já mantém o host no banco).

**Antes (v1.9.3) tinha:**
- `atualizar` → revoga + espera re-enroll (só funciona em v1.6.0+)
- `desrevogar` → recuperar quando "atualizar" prendeu agente antigo
- `revogar` → marca como inválido

**Agora (v1.9.4) tem:**
- `revogar` → marca token como inválido, deixa o registro como "revogado"
- `excluir` → remove o registro do agente. O host permanece no sistema.

**Removido:**
- Endpoint `POST /api/agents/{id}/force_reenroll`
- Endpoint `POST /api/agents/{id}/unrevoke`
- Botões "atualizar" e "desrevogar" da aba Agentes

**Adicionado:**
- Endpoint `DELETE /api/agents/{id}` — remove o registro, mantém o host
- Botão "excluir" visível tanto pra agente ativo quanto pra revogado

### Como fica o fluxo agora

**Pra um agente com versão desatualizada:**
- Agente v1.6.0+ → atualiza sozinho via User-Agent a cada checkin. Nada a
  fazer.
- Agente v1.5.0 ou mais antigo → reinstalar o agente na máquina (baixa ZIP
  do painel). Não precisa excluir antes — o enroll sobrescreve o registro.

**Pra um agente que deu problema (preso, revogado por engano):**
- Clique em **excluir** → registro some
- Reinstale o agente na máquina → faz enroll novo, aparece limpo
- Ou aguarde scan de rede → o host continua lá, só não tem agente

**Pra recuperar os agentes que ficaram "revogados" na v1.9.2/v1.9.3:**
1. Faça hot-swap pra v1.9.4
2. Aba Agentes → clique em **excluir** nas linhas revogadas
3. Reinstale o agente nas máquinas (ZIP do painel) — elas voltam limpas e
   com a versão atual

### Mantido da v1.9.3

- Instalador do agente robusto a alias da Microsoft Store (detecção em 3
  níveis + validação `python -m venv --help`)
- Enroll "desrevoga automaticamente" se um agente re-enrollar para o mesmo
  host — útil pra caso de reinstalação em cima de registro revogado.

### Mantido da v1.9.2

- Fallback SSL do download do OUI do IEEE em rede com TLS inspection

### Testes rodados

```
--- Cenario: agente v1.2.0 revogado (preso do v1.9.2) ---
  agents.id=1 revoked=1
  hosts count: 1
--- Admin clica "excluir" ---
  Response: {'ok': True}
  Depois: agents=0, hosts=1
  Host permanece: NTB-005 status=online

--- Cenario: agente reinstalado na mesma maquina depois de excluir ---
  Enroll result: ok=True, novo token=440efe4f-a54...
  Novo registro: id=2 version=1.6.0 revoked=0
  Hosts NTB-005 no banco: 1 (nao duplicou)

--- Cenario: excluir um agente ATIVO (nao revogado) ---
  Agente excluido direto, sem passar por revogar: OK

--- Cenario: delete em agente inexistente deve dar 404 ---
  HTTP 404: OK
```

### Deploy

Hot-swap no servidor:

```batch
nssm stop FormatoFMS
copy /y app.py dashboard_html.py C:\Program Files\FormatoFMS\servidor\
nssm start FormatoFMS
```

Confirme em `http://srv02:9100/api/health` → `"version":"1.9.4"`.

---

## v1.9.3 — 27/11/2026 (fix do alias Python da MS Store + botão "desrevogar" de recuperação)

### Corrigido — instalador do agente falha com "Python não foi encontrado"

**Sintoma reportado:**
```
Python encontrado: python
Criando ambiente virtual Python...
Python nÒo foi encontrado; executar sem argumentos para instalar
do Microsoft Store ou desabilitar este atalho em Configuraþ§es...
ERRO: falha ao criar venv. Verifique instalacao do Python.
```

**Causa:** Windows 10/11 vem com um "alias" em
`%LocalAppData%\Microsoft\WindowsApps\python.exe` que abre a Microsoft Store
se Python não estiver instalado. Esse alias responde a comandos simples
(`python -c "import sys; print(sys.version)"`) mas **falha em `python -m venv`**.
O instalador antigo caía nessa armadilha: achava que tinha Python, tentava
criar venv, explodia.

**Fix:** detecção em 3 níveis + validação final:

1. **`py` launcher primeiro** (sempre é um executável real, nunca alias)
2. **Caminhos conhecidos**: `C:\Program Files\Python{3.14,3.13,3.12,3.11}`,
   `C:\Python{...}`, `%LocalAppData%\Programs\Python\Python{...}`
3. **`where python`** no PATH, **descartando qualquer caminho que contenha
   `WindowsApps`** (é o alias)
4. **Validação final** com `python -m venv --help` — se falhar, descarta e
   trata como "não encontrado" (não cai mais na armadilha silenciosa)

Mensagem de erro agora é clara e dá o passo-a-passo pro admin:

```
ERRO: Python 3 nao encontrado nesta maquina.

Causa mais provavel: Windows 10/11 com "alias" da Microsoft Store
em vez de um Python real. O alias responde a comandos simples mas
falha em 'python -m venv'.

SOLUCAO:
  1) Baixe o instalador oficial em: https://www.python.org/downloads/windows/
     (recomendado: Python 3.11 ou superior)
  2) NA PRIMEIRA TELA do instalador, MARQUE:
       [X] Add python.exe to PATH
       [X] Install for all users  (opcional, exige UAC)
  3) Opcional: desabilite o alias da MS Store em
       Configuracoes - Aplicativos - Aliases de execucao do aplicativo
       Desative "python.exe" e "python3.exe"
  4) Abra um PROMPT NOVO (CMD) e rode este install.bat de novo.
```

### Adicionado — botão "desrevogar" na UI + aviso de compatibilidade

**Contexto:** na v1.9.2 adicionei o botão "atualizar" que revoga o token pra
forçar re-enroll. Isso funciona pra agentes v1.6.0+ (que sabem detectar 403
e re-enrollar). Mas pra agentes **mais antigos** (v1.5.0 e abaixo), não tem
handler de 403 e o agente fica preso em "revogado" sem conseguir voltar
sozinho.

Foi exatamente o que aconteceu com os agentes v1.2.0 do campo.

**Fix em duas frentes:**

1. **Novo botão "desrevogar"** em cada linha de agente revogado. Volta o
   `revoked=0` no banco — o token antigo volta a valer e o agente volta a
   reportar imediatamente, sem precisar reinstalar.

2. **Aviso explícito** no `confirm()` do "atualizar":

   > ATENCAO: Agentes v1.5.0 ou mais antigos NAO sabem re-enrollar sozinhos.
   > Eles ficam presos em "revogado" até você clicar em "desrevogar" ou
   > reinstalar o agente na máquina.

3. **Novo endpoint** `POST /api/agents/{id}/unrevoke` que faz
   `UPDATE agents SET revoked=0 WHERE id=?`.

### Como recuperar os agentes v1.2.0 que ficaram presos em "revogado"

1. Faça hot-swap pra v1.9.3 (3 arquivos)
2. Abra **Aba Agentes**
3. Nas linhas que mostram "revogado", clique em **desrevogar**
4. O agente v1.2.0 volta a reportar em até 1 min, com o token antigo
5. Pra atualizar a versão deles pra v1.6.0+, aí sim precisa reinstalar na
   máquina (baixando o novo ZIP do painel, que agora instala correto)

### Testes rodados

```
--- Caso: agente v1.2.0 preso em revogado ---
  Antes: id=1 token=TOK-STUCK v=1.2.0 revoked=1
--- Admin clica "desrevogar" ---
  Response: {'ok': True}
  Depois: token=TOK-STUCK v=1.2.0 revoked=0
  OK - token antigo volta a valer, agente v1.2.0 continua reportando
--- Agente v1.2.0 faz POST /metrics com token recuperado ---
  Metrics OK: {'ok': True}
=== Fix do desrevogar: OK ===

=== ALGORITMO DE DETECÇÃO DE PYTHON ===
Cenário: Só alias MS Store  → erro claro OK
Cenário: Python Program Files + alias  → pega py launcher, ignora alias  OK
Cenário: Python via AppData\Local\Programs → achou via caminho conhecido  OK
Cenário edge: venv --help falha → cai no erro claro  OK
```

### Deploy

Hot-swap no servidor:

```batch
nssm stop FormatoFMS
copy /y app.py dashboard_html.py C:\Program Files\FormatoFMS\servidor\
nssm start FormatoFMS
```

Depois, recupere os agentes:
1. **Aba Agentes → "desrevogar"** nas linhas que ficaram presas
2. Em até 1 min voltam a reportar (ainda mostrando versão antiga — isso só
   atualiza reinstalando com v1.6.0+)
3. Pra reinstalar, baixe o ZIP novo de `/download/agente` — o `install.bat`
   agora funciona em máquinas que só têm o alias da MS Store

---

## v1.9.2 — 27/11/2026 (fix SSL do OUI em rede corporativa + re-detecção de versão do agente)

### Corrigido — download do OUI do IEEE falha com SSL CERTIFICATE_VERIFY_FAILED

**Sintoma reportado:**
```
✓ 0 de 111 hosts enriquecidos
Erro: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed:
self-signed certificate in certificate chain (_ssl.c:1082)>
```

**Causa:** ambiente corporativo com proxy/firewall de inspeção TLS (muito comum
em empresas). O proxy intercepta HTTPS e re-assina com um CA próprio que o
Python não conhece. Resultado: urllib recusa a conexão.

**Fix:** fallback automático em duas tentativas:

1. **Primeira tentativa:** HTTPS com verificação SSL normal. Se funcionar, ótimo.
2. **Se der SSL error:** tenta de novo com `ssl.CERT_NONE`. Loga WARNING claro
   explicando que foi sem verificação e sugerindo o download manual se incomodar.
3. **Se mesmo assim falhar:** mantém cache antigo (se existir) ou lista
   hardcoded. Mensagem de erro no painel de admin aponta pra opção manual.

Log esperado agora em rede corporativa:
```
Baixando OUI do IEEE: https://standards-oui.ieee.org/oui/oui.csv
WARNING  SSL verify falhou (provavel proxy corporativo com TLS inspection).
         Tentando sem verificacao de certificado. Se isso incomoda, baixe
         manualmente oui.csv e copie para C:\ProgramData\FormatoFMS\oui_cache.csv.
WARNING  Download OUI IEEE OK via SSL sem verificacao (proxy corporativo).
INFO     OUI IEEE: 36847 entries carregadas
INFO     OUI IEEE baixado: 4812943 bytes
```

### Corrigido — versão dos agentes continua congelada em v0.1.6 / v1.2.0

**Contexto:** a detecção via User-Agent (v1.8.3) só funciona pra agentes
v1.6.0+. Mas os agentes rodando no campo são v1.2.0 — eles não enviam
User-Agent custom, só fizeram enroll original com `version=0.1.6` e aí ficou
congelado.

**Fix:** botão **"atualizar"** em cada linha da aba Agentes. Fluxo:

1. Admin clica "atualizar" → confirma
2. Servidor marca o token como revogado (`revoked=1`)
3. No próximo ciclo do agente (até 1 min), ele recebe HTTP 403
4. O agent.py detecta 403, apaga `token.dat`, chama `/api/agents/enroll`
5. O enroll envia a versão REAL que está rodando (`version=1.2.0`)
6. Servidor detecta agente existente **revogado**, **desrevoga**, gera token
   novo e atualiza `agents.version` com o valor correto
7. Agente volta a reportar normalmente — tudo sem reinstalar na máquina

**Mudanças:**

- **`server/app.py`**: novo endpoint `POST /api/agents/{id}/force_reenroll`
  que marca o token como revogado. Também modifiquei `/api/agents/enroll`
  pra "desrevogar" quando o mesmo host re-enrolla (reusa o record em vez de
  criar duplicata).
- **`server/dashboard_html.py`**:
  - Nova coluna de ações com link "atualizar" + "revogar"
  - Tooltip na coluna versão explicando o que ela significa
  - Confirmação explica que o agente CONTINUA funcionando

**Diferenças importantes:**

- `revogar` = mata o agente (só re-instalação resolve)
- `atualizar` = revoga temporariamente pra forçar re-identificação; o agente
  volta a funcionar sozinho em ~1 min

### Testes rodados

```
=== Fluxo re-enroll completo: SRV01 agora mostra v1.2.0 ===
--- Estado inicial ---
  agent_id=1 version=0.1.6 revoked=0

--- Passo 1: POST /api/agents/{id}/force_reenroll ---
  Response: True, msg=Agente marcado pra re-enroll. Em ate 1 minuto...
  Depois: version=0.1.6 revoked=1

--- Passo 2: Agente faz /metrics com token revogado -> 403 ---
  Agente recebeu HTTP 403 (esperado 403): OK

--- Passo 3: Agente apaga token.dat, chama /enroll version=1.2.0 ---
  Enroll result: ok=True, novo token=d0e17b85...
  Estado final: id=1 version=1.2.0 revoked=0
  Token mudou de TOK-SRV01 pra d0e17b85...

--- Teste do fallback SSL ---
  Tentativas: ['default', 'com contexto']
  Baixou 67 bytes
  Fallback SSL funciona: OK

=== TODOS OS TESTES PASSARAM ===
```

### Deploy

Hot-swap no servidor (sem downtime, não precisa mexer em agente nenhum):

```batch
nssm stop FormatoFMS
copy /y app.py mac_vendor.py dashboard_html.py C:\Program Files\FormatoFMS\servidor\
nssm start FormatoFMS
```

Depois:
1. **Painel → Aba Discovery → "Atualizar agora"** no card OUI IEEE — valida
   que o SSL fallback funcionou (deve mostrar `~36 mil fabricantes`)
2. **Painel → Aba Agentes → coluna Ações** — clique em "atualizar" nos
   agentes congelados em v0.1.6 / v1.2.0. Em até 1 minuto a versão correta
   aparece.

---

## v1.9.1 — 27/11/2026 (fix do link de download + remoção do reset de versões + OUI IEEE)

### Corrigido — link do download não baixava ao clicar

**Sintoma:** se copiasse o link e colasse no navegador, baixava.
Se clicasse no link direto, não acontecia nada.

**Causa:** o elemento era um `<code onclick="copyDownload()">` que só copiava
pra área de transferência. Não era um `<a href>` navegável.

**Fix:** card de download agora tem dois controles separados:

- **Botão verde "⬇ Baixar ZIP"** — `<a href="/download/agente" download>`.
  Clica e baixa direto.
- **Botão cinza "📋 Copiar link"** — copia a URL pra área de transferência
  pra enviar por e-mail/chat/WhatsApp.

### Removido — botão "Resetar versões"

**O problema:** o botão da v1.8.3 zerava `agents.version` de todos os agentes.
A ideia era que agentes v1.6.0+ reportassem a versão real via User-Agent no
próximo checkin. Mas agentes mais antigos (v1.5.0 e abaixo) **não enviam**
User-Agent custom e ficavam permanentemente como "?", perdendo a informação.

**Decisão:** remover o botão. A lógica do User-Agent continua ativa — todo
agente v1.6.0+ atualiza automaticamente no primeiro checkin após reinstalar.
Agentes antigos continuam mostrando a versão do enroll original até serem
reinstalados.

Pros agentes que **já** ficaram como "?" por causa do botão anterior: eles
voltam a mostrar versão correta nos próximos checkins conforme você for
reinstalando o agente v1.6.0+ naquelas máquinas.

Endpoint `POST /api/agents/reset_versions` ainda existe pra uso avançado
via curl, mas não é exposto na UI.

### Adicionado — base OUI do IEEE (50k fabricantes) com fallback hardcoded

**O problema:** a lista hardcoded de ~80 OUIs cobria os fabricantes comuns
em rede corporativa BR, mas deixava muitos como "desconhecido" na coluna
Fabricante.

**Fix:** servidor baixa automaticamente o `oui.csv` oficial do IEEE
(`https://standards-oui.ieee.org/oui/oui.csv`, ~4 MB, ~50 mil fabricantes)
no primeiro startup. Cacheia em `C:\ProgramData\FormatoFMS\oui_cache.csv`.
Renova a cada 7 dias se tiver internet; se não, mantém o cache antigo.

**Prioridade de lookup:**

1. **`OUI_DB` hardcoded** (~80 OUIs) — tem categoria sugerida pra
   classificação automática (ex: Hikvision → camera, RPi → raspberry_pi)
2. **Cache IEEE** (~50 mil OUIs) — tem só o nome do fabricante, sem
   categoria sugerida (fabricantes genéricos como Dell, Lenovo, HP enterprise
   podem ser servidor ou estação — não dá pra inferir)

### UI

Na aba Descoberta:

- Linha mostrando estado do cache OUI: `Base OUI do IEEE: 49832 fabricantes
  · cache tem 2h · 3.8 MB`
- Botão **⬇ Baixar base OUI do IEEE (~4 MB)** pra forçar re-download
  quando precisa

### Endpoints novos

```
GET  /api/discovery/oui_info      → {present:bool, entries:N, age_sec, size_bytes}
POST /api/discovery/oui_refresh   → força re-download (admin)
```

### Hot-swap

Troca 3 arquivos:

```cmd
"C:\Program Files\FormatoFMS\assets\nssm.exe" stop FormatoFMS
copy /y <origem>\app.py            .
copy /y <origem>\dashboard_html.py .
copy /y <origem>\mac_vendor.py     .
"C:\Program Files\FormatoFMS\assets\nssm.exe" start FormatoFMS
```

No primeiro start após o upgrade, o servidor dispara o download do oui.csv
em background (não bloqueia o start). Em ~30s a base IEEE fica carregada
em memória e pronta pra uso.

### Testes

```
Parser CSV IEEE: 4 entries carregados                           OK
Prioridade: OUI_DB hardcoded ganha sobre IEEE                    OK
Lookup só IEEE (Lenovo F0:4C:32) → vendor sem categoria          OK
OUI inexistente → None                                           OK
ieee_cache_info retorna metadata correta                         OK
```

---

## v1.9.0 — 27/11/2026 (distribuição do agente: ZIP dinâmico gerado pelo servidor)

### Nova abordagem — fim do fluxo "buildar + copiar manualmente"

**O problema que resolve:** nas versões anteriores, pra publicar um novo
agente você precisava:

1. Ter Python + PyInstaller + Inno Setup instalados numa máquina Windows dev
2. Rodar `build.bat` → gerava `FormatoFMS-Agent-v1.6.0-Setup.exe`
3. Copiar manualmente o `.exe` pra `C:\ProgramData\FormatoFMS\agentes\`
4. Esperar o endpoint conseguir servir — mas pela v1.8.3 o nome não batia
   (bug do `v` no prefixo), então dava 404 mesmo com tudo correto

Agora: **nada disso**. O servidor gera o ZIP na hora que o cliente pede.

### Como funciona agora

```
GET /download/agente
→ ZIP (130 KB) com:
    agent.py          (fonte do agente, direto do servidor)
    requirements.txt  (psutil + requests)
    nssm.exe          (do assets/ do servidor)
    install.bat       (gerado dinamicamente)
    uninstall.bat     (gerado dinamicamente)
    LEIAME.txt        (instruções pro usuário)
```

**Cliente:**
1. Baixa `FormatoFMS-Agent-v1.6.0.zip` pelo link
2. Extrai em qualquer pasta
3. Botão direito em `install.bat` → **"Executar como administrador"**
4. Em ~1 min, o serviço `FormatoFMS-Agent` tá rodando

**O que o install.bat faz:**
- Verifica Python 3.11+ (via `py -3` ou `python`). Se não tiver, abre link
  de download e sai.
- Para/remove serviço antigo se existir
- Copia agent.py + requirements.txt + nssm.exe pra `C:\ProgramData\FormatoFMS\Agent\`
- Cria `config.ini` apontando pro servidor que servíu o ZIP (URL detectada
  via `Host` header — funciona com qualquer DNS/IP, sem hardcode)
- Cria venv Python em `venv/`
- Instala psutil + requests
- Registra serviço Windows via NSSM
- Inicia

**Pré-requisito:** cliente precisa ter Python 3.11+ instalado. Isso é
documentado no LEIAME.txt dentro do ZIP e no card na aba Agentes. Pra
distribuir em escala, instalar Python via GPO uma única vez cobre toda a
rede.

### Vantagens

- Zero build manual pra manter — agente novo = trocar `agent.py` no
  servidor + reiniciar
- URL do servidor no config.ini vem do próprio request (sem hardcode
  `http://srv02:9100` — funciona se trocar hostname ou IP)
- Versão do ZIP é a versão do `agent.py` atual do servidor (não da
  `VERSION` do servidor, que é outro número)
- nssm.exe já embutido no pacote do servidor desde a v1.4.0, aproveitado
- Install.bat cuida de reinstalação (para + remove serviço antigo antes)

### Mudança no installer do servidor

Pra o endpoint achar os fontes do agente após instalação em produção, o
Inno Setup do SRV02 agora copia também:

```
Source: "..\agent\agent.py"         DestDir: "{app}\agent_src"
Source: "..\agent\requirements.txt" DestDir: "{app}\agent_src"
```

Fallback: se a pasta `agent_src` não existir (ex: dev mode rodando o
servidor direto do source), o endpoint procura em `../agent/`.

### Hot-swap (servidor, 2 arquivos)

```cmd
"C:\Program Files\FormatoFMS\assets\nssm.exe" stop FormatoFMS
copy /y <origem>\app.py            .
copy /y <origem>\dashboard_html.py .
"C:\Program Files\FormatoFMS\assets\nssm.exe" start FormatoFMS
```

**Também copie os fontes do agente pra `C:\Program Files\FormatoFMS\agent_src\`:**

```cmd
mkdir "C:\Program Files\FormatoFMS\agent_src"
copy /y <origem>\..\agent\agent.py          "C:\Program Files\FormatoFMS\agent_src\"
copy /y <origem>\..\agent\requirements.txt  "C:\Program Files\FormatoFMS\agent_src\"
```

Depois disso, `http://srv02:9100/download/agente` baixa o ZIP imediatamente.

### Como atualizar o agente no futuro

Basta substituir o `agent.py` em `C:\Program Files\FormatoFMS\agent_src\`
e reiniciar o serviço FormatoFMS. Próximos downloads trazem a versão nova.

Os agentes **já instalados** nas estações não são atualizados automaticamente
pelo servidor — o auto-update dos agentes é outra feature, prevista pra
versão futura. Enquanto isso, pra atualizar os agentes em máquina, baixa
de novo o ZIP e roda `install.bat` — o próprio script detecta e remove o
serviço antigo antes.

### Testes

```
_find_agent_source_py (dev layout, fallback)       → OK
_agent_version_from_source extrai VERSION correta  → 1.6.0 do agent.py
ZIP gerado: 6 arquivos, 130 KB                     → OK
SERVER_URL do install.bat vem do Host do request   → OK
install.bat tem fluxo Python→venv→NSSM→start       → OK
uninstall.bat para serviço + remove                → OK
LEIAME.txt tem URL do servidor                     → OK
Filename do download = FormatoFMS-Agent-vX.Y.Z.zip → OK
```

---

## v1.8.4 — 27/11/2026 (fix: link de download do agente retornava 404)

### Corrigido — link `/download/agente` não baixava nada

**Sintoma reportado:** o link do instalador na aba Agentes retornava 404
mesmo com o `.exe` publicado em `C:\ProgramData\FormatoFMS\agentes\`.

**Causa:** o endpoint procurava o arquivo em 3 nomes fixos:

```python
FormatoFMS-Agent-{VERSION}-Setup.exe   ← sem 'v' antes da versão
FormatoFMS-Agent-{VERSION}.exe
FormatoFMS-Agent-Setup.exe
```

Problemas:
1. **`VERSION` era a do servidor** (1.8.3) — mas o nome do arquivo do agente
   usa a versão **do agente** (1.6.0). Mismatch garantido.
2. **Nome gerado pelo build.bat tem `v`** no prefixo da versão
   (`FormatoFMS-Agent-v1.6.0-Setup.exe`), mas o endpoint procurava **sem**.

**Fix:** endpoint ficou tolerante. Agora faz `glob` na pasta procurando por
qualquer `.exe` que comece com `FormatoFMS-Agent` (case insensitive) e
escolhe o melhor candidato por duas regras:

1. Arquivos com **"Setup"** no nome ganham prioridade (é o instalador real,
   não um binário cru do PyInstaller)
2. Entre os de mesma categoria, o mais recente por `mtime`

Funciona pra qualquer esquema de nomeação:
- `FormatoFMS-Agent-v1.6.0-Setup.exe` (padrão Inno Setup do build.bat) ✓
- `FormatoFMS-Agent-1.6.0-Setup.exe` (sem o 'v') ✓
- `FormatoFMS-Agent-Setup.exe` (sem versão no nome) ✓
- `FormatoFMS-Agent.exe` (binário cru) ✓

A versão exibida em `/api/agents/{token}/version` passa a ser **extraída do
nome do arquivo** encontrado (via regex `v?X.Y.Z`), não da `VERSION` do
servidor. Fallback na `VERSION` do servidor só se nada bater.

### 404 melhorado

Quando nada é encontrado, a mensagem agora diz o caminho exato onde o
arquivo deveria estar e sugere o build.bat:

```
Nenhum instalador do agente encontrado em C:\ProgramData\FormatoFMS\agentes\.
Compile com agent/build.bat e copie o .exe (FormatoFMS-Agent-*.exe)
pra pasta.
```

### Hot-swap (1 arquivo)

```cmd
"C:\Program Files\FormatoFMS\assets\nssm.exe" stop FormatoFMS
copy /y <origem>\app.py .
"C:\Program Files\FormatoFMS\assets\nssm.exe" start FormatoFMS
```

Depois do restart, o link na aba Agentes deve funcionar — sem precisar
renomear o `.exe` nem mexer no `latest.txt`.

### Testes

```
Pasta com 2 instaladores (v1.6.0 mais recente)      → escolhe v1.6.0 Setup.exe  OK
Extrai versão "1.6.0" do nome via regex              → 1.6.0 (não 1.8.4)         OK
Pasta vazia                                           → HTTPException 404         OK
Arquivo random.exe na pasta                           → ignorado                  OK
Instalador sem "v" no nome                            → encontrado                OK
Setup.exe preferido sobre .exe cru mesmo + antigo    → Setup escolhido           OK
```

---

## v1.8.3 — 27/11/2026 (agente reinstalado reporta nova versão via User-Agent)

### Corrigido — agente reinstalado continuava reportando versão antiga

**Sintoma reportado:** usuário reinstalou vários agentes de v0.1.6 pra v1.2.0,
mas a tabela de agentes ainda mostrava v0.1.6. Só novas instalações
apareciam na v1.2.0.

**Causa:** o único momento em que a versão do agente chega ao servidor é
no `/api/agents/enroll` — chamado só quando `token.dat` não existe. Em
reinstalações, o uninstaller pergunta "deseja apagar os dados?" e a resposta
padrão é "Não" (pra não forçar re-enroll); então `token.dat` fica preservado,
o agente novo pula o `enroll()` e nunca informa que a versão mudou.
`agents.version` no banco permanece congelado.

**Fix em duas camadas:**

1. **Agente v1.6.0** passa a enviar o header
   `User-Agent: FormatoFMS-Agent/X.Y.Z` em **todos** os requests
   (metrics, events, hwinfo, procs, session, version). Zero mudança no body.
   Implementação limpa via `requests.Session()` com header global.

2. **Servidor** extrai o `User-Agent` em todos os endpoints `/api/agents/*`
   e, se detectar `FormatoFMS-Agent/X.Y.Z` diferente do que está em
   `agents.version`, atualiza. O match é por regex — User-Agent padrão de
   `requests` (`python-requests/2.x`) não bate e não dispara UPDATE.

### Comportamento depois do fix

- **Agente v1.6.0+ fresh install** → version correta no enroll + confirmada em todo checkin
- **Agente v1.6.0+ substituindo um antigo** → próximo checkin (até 1 min) atualiza automaticamente
- **Agente ≤v1.5.0 ainda rodando** → continua reportando a version velha
  (nunca enviou User-Agent custom). Só vai atualizar na reinstalação pra v1.6.0+.

### Adicionado — botão "Resetar versões" na aba Agentes

Caixa cinza acima da tabela com botão **⟲ Resetar versões**. Clica → confirma
→ marca `agents.version=NULL` em todos os agentes não revogados.

Fluxo típico de uso:
1. Você reinstalou vários agentes recentemente (ex: toda a rede atualizada
   pra v1.2.0, mas a UI ainda mostra v0.1.6)
2. Clica "Resetar versões" — todos viram `?` na tabela
3. Em até 1 min:
   - Agentes v1.6.0+ reportam a versão real via User-Agent → atualiza
   - Agentes ≤v1.5.0 continuam como `?` até serem reinstalados pra v1.6.0+

A distinção `v1.5.0 → ?` vs `v1.5.0 → v1.5.0 confirmado` é importante:
antes do reset, você não sabia se a versão exibida era mesmo o que rodava;
depois, ou é `v1.6.0+` (confirmado via User-Agent) ou `?` (antigo não dá
pra ter certeza).

Agentes revogados mantêm a versão antiga — não entram no reset.

Na coluna "Versao" da tabela, agentes com `version=NULL` aparecem como
`?` cinza com tooltip explicativo.

### Novo endpoint

```
POST /api/agents/reset_versions  (requires_admin)
→ {ok:true, affected:N}  # agentes não revogados
```

### Fluxo recomendado pra resolver seu caso agora

1. Aplique esse hot-swap (app.py + dashboard_html.py)
2. Rebuilda o agente: `cd agent\ && build.bat` → gera `FormatoFMS-Agent-v1.6.0-Setup.exe`
3. Distribui o novo instalador pras máquinas (ou copia pro link
   `http://srv02:9100/download/agente`)
4. Reinstala em cada máquina (mantém o token)
5. Em ~1 min por máquina, o User-Agent revela a versão correta no banco

Opcionalmente, **antes** do passo 5, clica **Resetar versões** pra
honestidade visual — aí os agentes atualizados viram `1.6.0`, os que você
esqueceu de atualizar ficam como `?` e você vê quem falta.

### Hot-swap

Troca 2 arquivos no servidor + rebuild do agente (opcional nesse momento):

```cmd
"C:\Program Files\FormatoFMS\assets\nssm.exe" stop FormatoFMS
copy /y <origem>\app.py            .
copy /y <origem>\dashboard_html.py .
"C:\Program Files\FormatoFMS\assets\nssm.exe" start FormatoFMS
```

### Testes

```
Agente v1.6.0 com User-Agent correto → agents.version 0.1.6 -> 1.6.0 (log)  OK
Mesmo checkin de novo sem mudanca → sem UPDATE, sem log                      OK
Agente antigo (python-requests/2.x UA) → nao altera version                  OK
Reset de 2 agentes ativos → affected=2, version=NULL                         OK
Reset NAO mexe em agentes revogados (TOK3 fica em 0.1.5)                     OK
Apos reset, v1.6.0 reporta → log "None -> 1.6.0"                             OK
```

---

## v1.8.2 — 27/11/2026 (coluna AGENTE agora preenchida + coluna FABRICANTE)

### Corrigido — coluna AGENTE da tabela "Hosts descobertos" sempre vazia

A coluna existia no cabeçalho mas o render devolvia `-` fixo em toda linha.
Agora mostra a **versão do agente instalado** (badge verde `v1.5.0`) quando
existe, ou `-` cinza quando não tem agente.

Agente revogado (`agents.revoked=1`) **não** aparece — o `LEFT JOIN` no
`/api/hosts` filtra `revoked=0`, consistente com o resto do sistema.

### Adicionado — coluna FABRICANTE na tabela de hosts

Nova coluna entre "Classificação" e "OS" mostrando o `mac_vendor` resolvido
via OUI (v1.8.0+). Hover no valor exibe o MAC completo como tooltip:
`"Resolvido via OUI do MAC: B8:27:EB:AA:BB:CC"`.

Ordenável clicando no cabeçalho (alfabético). Hosts sem vendor vão pro
final no sort ascendente.

### Backend

Endpoint `/api/hosts` foi simplificado com um `LEFT JOIN` em `agents`:

```sql
SELECT h.*, a.version AS agent_version, a.last_checkin AS agent_last_checkin
  FROM hosts h
  LEFT JOIN agents a ON a.host_id = h.id AND a.revoked = 0
 ORDER BY h.hostname
```

Isso evita precisar de uma segunda query ou cache do lado do cliente.

### Hot-swap

Troca 2 arquivos:

```cmd
"C:\Program Files\FormatoFMS\assets\nssm.exe" stop FormatoFMS
copy /y <origem>\app.py            .
copy /y <origem>\dashboard_html.py .
"C:\Program Files\FormatoFMS\assets\nssm.exe" start FormatoFMS
```

No navegador, **Ctrl+Shift+R** pra pegar o HTML novo.

### Testes

```
3 hosts simulados:
  NTB-COM-AGENT  (agente v1.5.0 ativo)      → agent_version='1.5.0'  OK
  NTB-SEM-AGENT  (nunca teve agente)        → agent_version=None     OK
  NTB-REVOGADO   (agente v1.4.0 revogado=1) → agent_version=None     OK (LEFT JOIN ignora)
mac_vendor preservado na nova query                                    OK
```

---

## v1.8.1 — 27/11/2026 (backfill de MAC vendor nos hosts já descobertos)

### Adicionado — enriquecimento retroativo

A v1.8.0 só preenchia `mac_vendor` em hosts descobertos **a partir** do
upgrade (próximo scan completo). Os 100+ hosts já cadastrados ficavam com
`NULL` eternamente.

Agora dois caminhos:

**1. Automático no `ping_loop`** (background, a cada 5 min)
Quando o loop pinga um host e ele responde, se `mac_vendor` for `NULL`,
resolve ARP + OUI na hora e preenche. Em alguns ciclos (até ~15 min pra
rede toda), os hosts online ficam enriquecidos sem clique.

**2. On-demand pelo botão** (instantâneo, uns 10-30s)
Novo botão na aba **Descoberta**, abaixo de "Executar varredura completa":

```
🔍 Atualizar fabricantes (MAC) dos hosts já descobertos
```

Dispara ping + ARP + OUI em paralelo (50 threads) contra TODOS os hosts
com `mac_vendor NULL`. Mostra `"42 de 110 hosts enriquecidos"` como
resultado. Quem respondeu ping e tinha OUI conhecido ganha vendor; os
demais ficam como estão.

### Reclassificação retroativa

Durante o backfill, se um host era `'unknown'` e o OUI indica categoria
específica (ex: Ubiquiti → access_point, Raspberry Pi → raspberry_pi),
**a classificação também é promovida** — contanto que:

- Não tenha `manual_override=1` (fixado pelo usuário)
- Fosse exatamente `unknown` (nunca desfaz `server`/`workstation`/outras)

Exemplo real esperado na sua base: os 44 "Desconhecido" do último print
provavelmente tem muito dispositivo Unifi/Hikvision/Dahua/Raspberry Pi
sem reverse DNS ou com nome genérico — esses viram sua categoria certa.

### Endpoint novo

```
POST /api/discovery/backfill_mac
→ {ok: true, scanned: 110, resolved: 42,
   message: "42 de 110 hosts enriquecidos com MAC vendor"}
```

Só processa hosts com `mac_vendor IS NULL` (idempotente — chamar de novo
não refaz quem já tem). Hosts sem IP ou em outra subnet (ARP não atravessa
roteador) são pulados silenciosamente.

### Hot-swap

Troca 2 arquivos:

```cmd
"C:\Program Files\FormatoFMS\assets\nssm.exe" stop FormatoFMS
copy /y <origem>\app.py            .
copy /y <origem>\dashboard_html.py .
"C:\Program Files\FormatoFMS\assets\nssm.exe" start FormatoFMS
```

Depois do restart, dois caminhos:

- **Esperar** — ping_loop faz backfill incremental automaticamente, ~5 min
  por ciclo. Todos os hosts online enriquecidos em ~15 min.
- **Clicar** — vai em Descoberta → "Atualizar fabricantes (MAC)" — fica
  pronto em 10-30 segundos.

Nos dois casos, os hosts reclassificados aparecem na lista com chip visual
novo e em `/api/overview` com breakdown atualizado.

### Testes

```
6 hosts legados (mac_vendor NULL):
  NTB-021 (vendor desconhecido)    → NULL, class=workstation (intacto)  OK
  NTB-022 (vendor desconhecido)    → NULL, class=workstation (intacto)  OK
  UNK-01  (Ubiquiti B827EB...)     → Ubiquiti, class=access_point       OK  (reclass.)
  UNK-02  (Raspberry Pi B827EB)    → RPi Foundation, class=raspberry_pi OK  (reclass.)
  SRV-DC  (VMware 005056)          → VMware, class=server (NAO mexeu)   OK  (protegido)
  BRW-01  (HP 001B78)              → HP, class=printer (intacto)        OK

Backfill idempotente: 2a chamada só olha os 2 NULL restantes            OK
```

---

## v1.8.0 — 27/11/2026 (scan consulta MAC vendor pra refinar classificação)

### Adicionado — resolução de fabricante via MAC address (OUI lookup)

**O que é:** os 3 primeiros bytes do MAC (OUI — Organizationally Unique
Identifier) identificam o fabricante do equipamento. A IEEE mantém a base
pública. Esse scan passa a consultar essa info e usar junto do nome DNS
pra classificar.

**Como funciona:**
1. Scanner pinga o IP
2. Depois do ping, consulta a tabela ARP do SRV02 (`arp -a <ip>`) pra pegar
   o MAC — funciona só pra hosts na **mesma subnet** (ARP não atravessa
   roteador)
3. Olha os 3 primeiros bytes numa tabela OUI embutida com ~80 fabricantes
4. Resultado alimenta a classificação

**Precedência da classificação** agora:
1. `manual_override` — fixado pelo usuário
2. Porta de impressora (9100/631/515) — sinal muito forte
3. Palavra-chave no hostname — mais específico que OUI
4. **OUI do MAC** — ex: `B8:27:EB:xx:xx:xx` → Raspberry Pi
5. Porta Windows → workstation

### Fabricantes cobertos (~80 OUIs)

- **Impressoras:** HP, Lexmark, Kyocera, Brother, Xerox, Epson, Canon, Ricoh, Zebra
- **Rede:** Cisco, Ubiquiti, Mikrotik, Aruba, TP-Link, D-Link, Netgear
- **Câmera/DVR:** Hikvision, Dahua, Intelbras, Vivotek, Axis
- **Firewall:** Fortinet, Sophos, WatchGuard, SonicWall
- **Smartphone:** Apple (iPhone/iPad), Samsung, Xiaomi, Motorola
- **VoIP:** Yealink, Grandstream, Polycom
- **SBC:** Raspberry Pi Foundation (4 OUIs principais)
- **Controle de acesso:** Topdata, Henry, Control iD, ZKTeco
- **NAS:** Synology, QNAP
- **Virtualização:** VMware, VirtualBox, Xen, QEMU/KVM → `server`

**Expansão futura**: quando precisar adicionar, é só editar o dict `OUI_DB`
em `server/mac_vendor.py`. Sem dependências externas, sem download.

### Exemplos práticos do refinamento

| Antes (v1.7.1)                      | Agora (v1.8.0)                   |
|-------------------------------------|----------------------------------|
| `192.168.2.44` sem nome DNS → unknown | OUI `B8:27:EB` → **raspberry_pi** |
| `192.168.2.75` sem nome → unknown     | OUI `00:1B:BB` → **camera** (Hikvision) |
| `192.168.2.80` sem nome → unknown     | OUI `F0:9F:C2` → **access_point** (Ubiquiti) |
| `VMHOST-01` → workstation             | OUI `00:50:56` → **server** (VMware) |
| `IMPRESSORA` sem porta aberta → unknown | OUI `00:1B:78` → **printer** (HP) |

Também reforça classificações já corretas — ex: um host chamado
`CAM-ENTRADA` com OUI Hikvision tem dois sinais convergindo em "camera",
dando mais confiança.

### Limitações

- **Só na mesma subnet do SRV02** — ARP não atravessa roteador. Se você
  tem VLANs isoladas (ex: estações em `.1.0/24`, câmeras em `.10.0/24`),
  o SRV02 em `.2.0/24` só vai pegar MAC das máquinas em `.2.0/24`. Hosts
  em outras subnets ficam sem MAC (mas continuam sendo classificados pelo
  nome como antes).
- **OUI não é 100% confiável** pra classificar — fabricantes como Cisco
  fazem switch, router, AP e telefone. Vendors assim ficam com
  `vendor_class=None` no catálogo: a UI mostra "Fabricante: Cisco" mas
  a classificação vem só do hostname/porta.
- **Base finita** — se o OUI não bate (raro em rede corporativa, mas
  acontece com equipamentos chineses white-label), fica como antes.

### UI

Na página de detalhe do host (qualquer tipo), o campo "Fabricante" agora
prioriza:

1. `manufacturer` (vindo do agente via WMI — mais confiável, inclui modelo)
2. `mac_vendor` (vindo do OUI — label "(via MAC)" ao lado)
3. Heurística de nome (fallback antigo)

### Schema v4

Nova coluna `hosts.mac_vendor TEXT`. Migração automática v3 → v4 preserva
tudo. Scans futuros preenchem; scans que rodaram antes da v1.8.0 ficam com
`NULL` até o próximo scan completo rodar.

### Hot-swap

Troca 4 arquivos + 1 novo (`mac_vendor.py`):

```cmd
"C:\Program Files\FormatoFMS\assets\nssm.exe" stop FormatoFMS
copy /y <origem>\app.py          .
copy /y <origem>\scanner.py      .
copy /y <origem>\database.py     .
copy /y <origem>\mac_vendor.py   .
copy /y <origem>\host_html.py    .
"C:\Program Files\FormatoFMS\assets\nssm.exe" start FormatoFMS
```

Dispare um **scan completo** depois (aba Descoberta → "Varredura completa").
Muitos `unknown` da sua base (44 no último print) devem reclassificar
automaticamente. Raspberry Pis com hostname default `raspberrypi` já foram
pegos pelo nome, mas RPis com outro nome agora virão pelo OUI.

### Testes

```
17 casos de OUI lookup (Apple/Hikvision/Dahua/HP/Fortinet/etc) → todos OK
12 casos de classify com vendor (hostname+vendor combinados)   → todos OK
Migração v3 → v4 preserva dados                                 → OK
Fluxo scan simulado: 6 IPs sem nome DNS, só MAC → classificados → OK
  192.168.2.10 (B8:27:EB) → raspberry_pi
  192.168.2.11 (00:1B:BB) → camera (Hikvision)
  192.168.2.12 (F0:9F:C2) → access_point (Ubiquiti)
  192.168.2.13 (00:1B:78) → printer (HP)
  192.168.2.14 (00:50:56) → server (VMware)
  192.168.2.15 (FF:FF:FF) → unknown (fallback)
/api/hosts inclui mac_vendor na resposta                        → OK
/api/host/<name>/overview.info.mac_vendor                       → OK
```

---

## v1.7.1 — 27/11/2026 (hotfix: clique em "Novos" retornava sempre 0)

### Corrigido — comparação de timestamp com formatos mistos

**Sintoma reportado (v1.7.0):** clicar no link "85 ↗" na coluna Novos do
histórico de scans abria o modal mostrando "0 novos descobertos", mesmo
sabendo que aquele scan descobriu 85 hosts.

**Causa:** mix de formatos ISO na comparação SQL. A query original:

```sql
WHERE first_seen >= ?
  AND first_seen <= datetime(?, '+2 seconds')
```

A segunda cláusula usava `datetime()` no segundo argumento, que **normaliza**
o `finished_at` pra `'YYYY-MM-DD HH:MM:SS'` (com espaço). Mas o
`first_seen` vinha do banco **sem normalizar** — com `T` e microssegundos
(`'2026-11-27T13:17:05.567890'`) porque o sistema sempre gravou com
`datetime.utcnow().isoformat()`.

Comparação lexicográfica de string:
```
'2026-11-27T13:17:05.567890' <= '2026-11-27 13:17:19'
→ False (T=ASCII 84 > espaço=ASCII 32)
```

Qualquer `first_seen` com T sempre era "maior" que o `finished_at`
normalizado → todo mundo filtrado fora → modal mostrava zero.

**Fix:** envolver `first_seen` em `datetime()` também:

```sql
WHERE datetime(first_seen) >= datetime(?)
  AND datetime(first_seen) <= datetime(?, '+2 seconds')
```

Agora os dois lados são normalizados antes de comparar, independente do
formato que foi gravado.

### Bônus — padronização do formato de `started_at` em scans futuros

Troquei `started.isoformat()` por `now_iso()` no INSERT de novos scans.
Não resolve esse bug específico (a query usa `datetime()` que ignora o
formato), mas padroniza a entrada do banco pra evitar classes inteiras de
bugs de comparação string futuros.

### Hot-swap

Troca 1 arquivo — `app.py`:

```cmd
"C:\Program Files\FormatoFMS\assets\nssm.exe" stop FormatoFMS
copy /y <origem>\app.py .
"C:\Program Files\FormatoFMS\assets\nssm.exe" start FormatoFMS
```

Nenhuma mudança no frontend. Pode reaproveitar o `dashboard_html.py` da
v1.7.0 — mas o do zip da v1.7.1 é idêntico, pode sobrescrever à vontade.

### Depois do upgrade

Clica no "85 ↗" do scan 10:17 → lista os 85 hosts descobertos. Funciona
retroativamente pros scans antigos também (que gravaram `started_at` no
formato antigo).

### Testes

```
Query ORIGINAL (bug reproduzido): retorna 0 hosts quando deveriam ser 5   OK
Query NOVA (com datetime() nos dois lados): retorna os 5 hosts corretos   OK
```

---

## v1.7.0 — 27/11/2026 (quais foram os novos descobertos num scan)

### Adicionado — número "Novos" no histórico de scans virou clicável

Na aba **Descoberta**, a tabela "Histórico de scans" tinha a coluna "NOVOS"
com um número tipo `8`, `15`, `85` — mas não dava pra saber **quais** eram.
Pra identificar precisava ir na aba Hosts, filtrar por "primeiro visto" e
tentar adivinhar quais tinham sido do último scan.

Agora o número virou link clicável quando `> 0`. Clicar abre um modal:

```
8 novos descobertos
Scan iniciado em 26/11 16:25:42

| Hostname          | IP            | Classificação | Status  |
|-------------------|---------------|---------------|---------|
| BRWCC5EF8E77E43   | 192.168.2.29  | Impressora    | online  |
| NTB-024           | 192.168.2.224 | Estação       | online  |
| CAM-ENTRADA-01    | 192.168.2.45  | Camera IP     | online  |
| REP-ADMIN         | 192.168.2.60  | Controle acesso | online |
| ...                                                           |
```

Cada linha é clicável — leva direto pra página de detalhe do host. O modal
fecha com Esc, com clique no fundo, ou no X do canto superior direito.

Zero continua sendo texto cinza simples (não vira link pra nada).

### Endpoint novo

```
GET /api/discovery/scans/{scan_id}/new_hosts
→ {
    "scan": {id, started_at, finished_at, hosts_new},
    "hosts": [{hostname, ip, classification, source, status, first_seen, ...}]
  }
```

A lógica usa `hosts.first_seen >= scan.started_at AND <= scan.finished_at + 2s`
(margem de 2s pra cobrir diferença de clock entre `INSERT` do host e `UPDATE`
final do scan).

### Hot-swap

Troca 2 arquivos — `app.py` (endpoint) e `dashboard_html.py` (link + modal):

```cmd
"C:\Program Files\FormatoFMS\assets\nssm.exe" stop FormatoFMS
copy /y <origem>\app.py            .
copy /y <origem>\dashboard_html.py .
"C:\Program Files\FormatoFMS\assets\nssm.exe" start FormatoFMS
```

No navegador, `Ctrl+Shift+R` pra pegar o HTML novo.

### Testes

```
Scan 1 (3 novos esperados) → retorna 3 hosts corretos            OK
Scan 2 (1 novo)            → retorna só o host novo              OK
Scan 3 (0 novos)           → retorna lista vazia                 OK
Scan inexistente           → HTTP 404                            OK
Metadata do scan vem no payload (hosts_new, started_at)          OK
```

### Caso de borda conhecido

Hosts descobertos pelo scan **antes** da v1.7.0 continuam acessíveis pelo
clique, porque a lógica usa `first_seen` que já era gravado desde a v1.0.0.
Então o histórico retroage — você pode clicar nos scans de 10:17, 10:18,
16:25 do seu print e ver o que apareceu em cada um.

Único caveat: se dois scans rodaram quase ao mesmo tempo e um host foi
descoberto bem no limite, pode aparecer no segundo em vez do primeiro (por
causa da margem de 2s). Raro na prática.

---

## v1.6.2 — 26/11/2026 (fix: KPI "Outros dispositivos" não filtrava)

### Corrigido — clique no card "Outros dispositivos" abria TUDO

**Sintoma reportado:** o card "Outros dispositivos" na Overview mostrava
`27 · switch, firewall, AP, camera...` corretamente, mas ao clicar levava
pra aba Hosts **sem filtrar nada** — a lista dos 110 hosts inteiros
aparecia, não só os 27 "outros".

**Causa:** o onclick desse card era `navToTab('hosts')` em vez de aplicar
um filtro, como fazem os outros KPIs clicáveis (Servidores → filtra por
`server`, Impressoras → filtra por `printer`, etc). O filtro de
classificação do dropdown só aceitava uma categoria por vez, então não dava
pra expressar "qualquer uma menos server/workstation/printer/unknown" sem
mudar algo.

**Fix:** adicionado um valor virtual `__others__` no `<select>` de
classificação (rotulado "Outros dispositivos (nao srv/est/imp)") que a UI
trata como "qualquer classe **não** em `{server, workstation, printer,
unknown}`". Isso bate 1:1 com a lógica de `others` em `/api/overview`.

O onclick do KPI "Outros dispositivos" passou a:
```javascript
onclick: "navToHostsFiltered('__others__','')"
```

Agora clicar leva pra aba Hosts com o dropdown já em "Outros dispositivos"
e a lista filtrada pros 27 que incluem switch, router, firewall,
access_point, nas, camera, dvr, access_control, voip, smartphone,
raspberry_pi e iot.

### Bônus — filtro acessível pelo dropdown

Além do clique no KPI, agora dá pra filtrar manualmente "só os outros"
pelo dropdown da aba Hosts — opção "Outros dispositivos (nao srv/est/imp)"
no topo da lista, logo depois de "Todas as classificações".

### Hot-swap

Troca só o `dashboard_html.py`:

```cmd
"C:\Program Files\FormatoFMS\assets\nssm.exe" stop FormatoFMS
copy /y <origem>\dashboard_html.py .
"C:\Program Files\FormatoFMS\assets\nssm.exe" start FormatoFMS
```

Nenhuma mudança no backend. Depois do upgrade, o cache do navegador pode
te segurar na versão antiga — `Ctrl+Shift+R` força reload do HTML.

### Testes

```
Simulação com 16 hosts: 4 principais + 12 outros
Filtro __others__ retorna exatamente os 12 outros (SW, FW, UNIFI, CAM,
NVR, SYNOLOGY, REP, YEALINK, iPhone, raspberrypi, iot-sensor, ROUTER)  OK
```

---

## v1.6.1 — 26/11/2026 (fix: host com agente sem IP aparecia como "-")

### Corrigido — agente enrola e checka mas hosts.ip fica NULL

**Sintoma reportado:** hosts com agente instalado (ex: NTB-024) apareciam
"online" com OS detectado (Windows 11) mas **sem IP na tabela** — coluna
IP mostrava "-". Mesmo com o agente mandando métricas a cada 60s, o campo
nunca era preenchido.

**Causa:** os endpoints `POST /api/agents/enroll` e `POST /api/agents/{token}/metrics`
nunca extraíam o IP de origem da conexão. O agente só envia `{hostname, mac,
domain, os, version}` no enroll — nenhum campo de IP. E o servidor nunca
olhava para `request.client.host`, que é o IP real da conexão TCP.

Resultado: `hosts.ip` só era preenchido quando o scan completo rodava
(03:00 diário) e conseguia bater o reverse DNS do IP com o hostname. Se o
reverse DNS falhasse ou retornasse nome diferente, o host ficava com IP
`NULL` eternamente.

Consequência colateral: o `ping_loop` (v1.4.0) filtra hosts sem IP
(`WHERE ip IS NOT NULL AND ip != ''`), então esses hosts também não
entravam no ciclo de ping. O status era mantido como "online" só pelo
checkin do agente, mas o IP continuava faltando.

**Fix:** os dois endpoints agora extraem `request.client.host` e usam:

- `POST /api/agents/enroll` — grava o IP junto com `hostname`, `mac`, `os`
  no primeiro enroll. Se o host já existia, atualiza o IP também.
- `POST /api/agents/{token}/metrics` — a cada checkin (60s), atualiza
  `hosts.ip` com o IP de origem. Isso também resolve DHCP troca:
  se o IP muda de .223 pra .224, o próximo checkin reflete.

Ambos usam `COALESCE(?, ip)` pra não apagar o IP caso `request.client`
venha `None` (defensivo pra caso raro de proxy reverso).

### Efeito depois do hot-swap

Todas as máquinas com agente v1.5.0+ (já instalado) vão preencher o IP
automaticamente no próximo checkin — em até **1 minuto** depois do restart
do serviço. O `ping_loop` passa a incluí-las também.

### Hot-swap

Troca 1 arquivo — só `app.py`:

```cmd
"C:\Program Files\FormatoFMS\assets\nssm.exe" stop FormatoFMS
copy /y <origem>\app.py .
"C:\Program Files\FormatoFMS\assets\nssm.exe" start FormatoFMS
```

Nenhuma mudança no agente. Nenhuma migração de schema.

### Testes

```
Host sem IP (NTB-024 do bug) → POST /metrics com client 192.168.2.224
  → hosts.ip vira 192.168.2.224                              OK
DHCP troca .223 → .224 → próximo checkin atualiza             OK
Enroll novo agente → IP gravado na hora via request.client    OK
request.client=None (proxy) → IP antigo preservado (COALESCE) OK
```

---

## v1.6.0 — 26/11/2026 (controle de acesso: REP, facial, biométrico, catraca)

### Adicionado — nova classificação `access_control`

Agora 16 categorias no total. A nova cobre dispositivos de **controle de
entrada/saída**:

- **Relógios de ponto (REP)** — Topdata Inner Rep, Henry Prisma/Primme,
  Dimep Micropoint, Madis MD-Rep, Intelbras REP
- **Leitores faciais** — Intelbras MF (SS 3540 MF), Hikvision K1T/K2G/MinMoe,
  Control iD iDFace/iDFlex, ZKTeco Face800
- **Biométricos / catracas** — Henry, ZKTeco, Control iD, portaria, catracas
  inteligentes

**Label pt-BR:** "Controle de acesso". **Chip:** teal (ciano-esverdeado).
**Ícone:** 🪪

### Detecção automática — precedência sobre `camera`

A categoria vem **antes** de `camera` na ordem de heurística. Isso resolve o
problema de modelos de acesso da Intelbras/Hikvision carregarem o nome do
fabricante e seriam classificados como câmera erradamente.

Hints por tipo de nome:

| Padrão no hostname | Resultado |
|---|---|
| `REP-ADMIN-01`, `rep_portaria` | access_control |
| `RELOGIO-PONTO-RH`, `PONTO-PROD-01` | access_control |
| `FACIAL-ENTRADA`, `BIOMETRICO-01` | access_control |
| `CATRACA-PORTARIA` | access_control |
| `INTELBRAS-SS-7540` (REP), `intelbras-mf-7540` (facial) | access_control |
| `HIKVISION-K1T341`, `MINMOE-ENTRADA`, `DS-K2600-RECEP` | access_control |
| `TOPDATA-INNER-REP`, `control-id-flex`, `idface-portaria` | access_control |
| `zkteco-face800`, `henry-prisma-mt`, `dimep-micropoint` | access_control |
| `madis-md-rep` | access_control |

**Edge cases preservados:**
- `HIKVISION-DS-2CD` (linha de câmera) continua `camera` ✓
- `INTELBRAS-VIP-3220` (câmera IP) continua `camera` ✓
- `HIKVISION-NVR` continua `dvr` ✓

### Página de detalhe

Layout simplificado padrão (status + ping + info + botão "Testar agora").
Nota de monitoramento explicando: ping só; marcações, eventos e enrollment
ficam no software do fabricante (Secullum, Henry Control, Intelbras Visor,
Hikvision iVMS, Control iD Secure, ZKTeco BioAccess).

Inferência automática de fabricante pelo hostname:
`INTELBRAS`, `HIKVISION`, `TOPDATA`, `HENRY`, `CONTROL-ID`, `ZKTECO`,
`DIMEP`, `MADIS`, `MINMOE`.

### Hot-swap

Troca 3 arquivos — `scanner.py`, `dashboard_html.py`, `host_html.py`:

```cmd
"C:\Program Files\FormatoFMS\assets\nssm.exe" stop FormatoFMS
copy /y <origem>\scanner.py        .
copy /y <origem>\dashboard_html.py .
copy /y <origem>\host_html.py      .
"C:\Program Files\FormatoFMS\assets\nssm.exe" start FormatoFMS
```

Depois rode um **scan completo** (aba Descoberta) pra reclassificar. REPs e
faciais que estavam como "Câmera", "Desconhecido" ou qualquer outra viram
"Controle de acesso" automaticamente (menos os com `manual_override=1`).

### Testes (26 casos)

```
20 nomes diferentes de REP/facial/biometrico → access_control  OK
HIKVISION-DS-2CD (câmera)            → camera           OK
INTELBRAS-VIP-3220 (câmera)          → camera           OK
HIKVISION-NVR (DVR)                  → dvr              OK
BRWAC50DED821C4, SW-, raspberrypi    → mantidos         OK
```

---

## v1.5.1 — 26/11/2026 (DVR + Raspberry Pi + ordenação clicável)

### Adicionado — 2 novas classificações

- **`dvr`** — DVR / NVR (gravadores de câmera). Detecção por nome:
  `dvr-`, `nvr-`, `dvr_`, `nvr_`, `gravador`, `hikvision-nvr`,
  `intelbras-dvr`, `dahua-nvr`. **Precede `camera`** na ordem de heurística —
  um host chamado `CAM-DVR-01` vira DVR, não câmera.
  Chip: amarelo. Ícone: 📼
- **`raspberry_pi`** — Raspberry Pi e outros SBCs. Detecção por nome:
  `raspberrypi` (hostname default do Raspberry Pi OS), `raspi`, `rpi-`,
  `rpi_`, `pi-`, `raspberry`. Chip: vermelho/rosa. Ícone: 🍓
  Como Raspberry Pi roda Linux, continua sendo monitorado só por ping
  (agente Windows do FMS não se aplica).

Agora o catálogo total é de **15 categorias**.

### Adicionado — ordenação clicável na tabela de Hosts

Cada cabeçalho da tabela virou um botão de ordenação:

- **Primeiro clique**: ordena ascendente (▲)
- **Segundo clique**: ordena descendente (▼)
- Colunas ordenáveis: Hostname, IP, Classificação, OS, OU, Status, Visto
- Indicador visual: setas pequenas (▼▲↕) ao lado do nome da coluna
- Padrão: Hostname ascendente

**Ordenação por IP é numérica, não alfabética.** Antes `192.168.2.10` viria
antes de `192.168.2.9` (bug clássico de sort string); agora ordena pelo
inteiro de cada octeto, então a sequência fica `1 → 9 → 10 → 172`.

Filtros (busca, classificação, status) continuam funcionando junto com o
sort — você pode filtrar por "só impressoras" e depois ordenar por IP, por
exemplo.

### Hot-swap

Troca 3 arquivos — `scanner.py`, `dashboard_html.py`, `host_html.py`:

```cmd
"C:\Program Files\FormatoFMS\assets\nssm.exe" stop FormatoFMS
copy /y <origem>\scanner.py        .
copy /y <origem>\dashboard_html.py .
copy /y <origem>\host_html.py      .
"C:\Program Files\FormatoFMS\assets\nssm.exe" start FormatoFMS
```

Depois dispare um **scan completo** (aba Descoberta) pra reclassificar hosts
já descobertos — DVRs e Raspberry Pis que estavam como "Desconhecido" ou
"Câmera" devem ir pros lugares certos (exceto `manual_override=1`).

Para testar a ordenação, vá em **Hosts** e clique em qualquer coluna do
cabeçalho (Hostname, IP, Classificação...).

### Testes rodados

```
DVR-RECEP-01           → dvr           OK
NVR-ESTOQUE            → dvr           OK
hikvision-nvr          → dvr           OK
CAM-DVR-01             → dvr           OK  (DVR ganha de camera na precedência)
CAM-ENTRADA            → camera        OK  (sem DVR hint)
raspberrypi            → raspberry_pi  OK  (hostname default do RPi OS)
rpi-signage            → raspberry_pi  OK
raspi-sensor-estufa    → raspberry_pi  OK
pi-display             → raspberry_pi  OK
printer-rpi-floor1     → printer       OK  (printer ganha de RPi na precedência)
Overview de DVR/RPi: source=ping (online) / source=offline (com offline_for_sec)
Sort IP numérico: [192.168.2.1, .9, .10, .172] (correto)
```

---

## v1.5.0 — 26/11/2026 (10 novas classificações: switch, firewall, AP, NAS, câmera, VoIP, smartphone…)

### Adicionado — catálogo expandido de classificações

Antes só tinha 4 categorias (`server`, `workstation`, `printer`, `unknown`).
Agora o FMS reconhece **13** categorias cobrindo o que costuma aparecer numa
rede corporativa:

**Computadores** (layout completo — gauges, charts, procs, sessões):
- `server` — Servidor
- `workstation` — Estação Windows

**Infraestrutura de rede** (layout simplificado — ping + info):
- `switch` — Switches gerenciáveis/não-gerenciáveis
- `router` — Roteadores / Gateways
- `firewall` — Fortigate, Sophos, pfSense, WatchGuard, SonicWall, PaloAlto
- `access_point` — APs WiFi (Unifi, Mikrotik, Aruba, Cisco, Ruckus)
- `nas` — Synology, QNAP, TrueNAS

**Periféricos / IoT** (layout simplificado):
- `printer` — Impressoras
- `camera` — Câmeras IP (Hikvision, Dahua, Intelbras, Vivotek, Axis)
- `voip` — Telefones IP (Yealink, Grandstream, Cisco SPA, Polycom)
- `smartphone` — iPhone, Android na rede WiFi corporativa
- `iot` — Fallback pra dispositivos genéricos de rede

**Outros:**
- `unknown` — Não identificado

### Detecção automática por nome DNS

Novo `scanner.classify_by_name()` reconhece padrões de hostname comuns pra
cada categoria. Por exemplo:

| Palavras-chave no nome | Classificação |
|---|---|
| `SW-`, `switch`, `catalyst`, `juniper-ex` | switch |
| `fortigate`, `sophos`, `pfsense`, `fw-` | firewall |
| `unifi`, `ap-`, `aruba-ap`, `ruckus` | access_point |
| `mikrotik-rb`, `router`, `gw-`, `gateway` | router |
| `syno`, `synology`, `qnap`, `nas-`, `truenas` | nas |
| `cam-`, `cctv`, `hikvision`, `dahua`, `intelbras` | camera |
| `yealink`, `grandstream`, `voip`, `ip-phone` | voip |
| `iphone`, `android`, `galaxy-`, `moto-g` | smartphone |
| `hp`, `lexmark`, `brw` (Brother), `xerox` … | printer |

**Precedência:** porta de impressora aberta > palavra-chave do hostname >
porta Windows → workstation. **Nunca desfaz** uma classificação `server` ou
`workstation` que já veio do AD por heurística de nome — e nunca mexe em
classificação com `manual_override=1`.

### UI — chips coloridos + agrupamentos nos selects

Cada categoria ganhou chip visual com cor distinta (roxo pra switch, vermelho
pra firewall, ciano pra AP, verde pra câmera, rosa pra smartphone etc). O
modal de edição e o filtro da lista agora usam `<optgroup>` pra agrupar as
13 categorias em 4 seções (Computadores / Rede / Periféricos / Outros).

### Página de detalhe genérica pra dispositivos de rede

A antiga `renderPrinterPage()` virou `renderNetworkDevicePage()`, reaproveitada
por todas as 10 categorias "não-computador". Mostra:

- Ícone grande específico da categoria (📞 pra voip, 📷 pra câmera, 🔌 pra
  switch, 🛡 pra firewall, 📶 pra AP, 💾 pra NAS, 📱 pra smartphone…)
- Breadcrumb plural correto ("Switches", "Firewalls", "Câmeras", etc)
- Status online/offline via ping (fonte: `hosts.status`)
- Botão **"🔍 Testar agora"** funciona pra todas
- Card de informações: hostname, tipo, IP, MAC, fabricante (inferido do nome
  por categoria), modelo, setor, primeiro visto, último contato
- **Nota de monitoramento específica** por tipo — explica o que é monitorado
  hoje (ping) e o que ficará pra próximas versões (SNMP, API vendor, etc)

### KPI novo na Overview

Adicionado "**Outros dispositivos**" ao lado de Servidores/Estações/Impressoras,
mostrando o total de switch+router+firewall+AP+NAS+camera+voip+smartphone+iot.
Clique abre a lista de hosts.

### Resumo por classificação expandido

Na aba "Descoberta", o painel "Resumo por classificação" agora mostra a lista
dinâmica de todas as categorias presentes (não só as 4 antigas).

### Hot-swap

Troca 3 arquivos — `app.py`, `host_html.py`, `dashboard_html.py`,
`scanner.py`:

```cmd
"C:\Program Files\FormatoFMS\assets\nssm.exe" stop FormatoFMS
copy /y <origem>\app.py            .
copy /y <origem>\host_html.py      .
copy /y <origem>\dashboard_html.py .
copy /y <origem>\scanner.py        .
"C:\Program Files\FormatoFMS\assets\nssm.exe" start FormatoFMS
```

Depois, rode um **scan completo** (aba Descoberta) pra reclassificar os
hosts já descobertos. Impressoras continuam printer, mas todas aquelas que
estavam como "Desconhecido" vão ser reavaliadas e muitas viram switch,
firewall, AP, camera, etc.

Hosts com `manual_override=1` ficam como estão.

### Fica pra próximas versões

- **SNMP** pra métricas específicas de switch (portas/VLAN), firewall
  (conexões), AP (clientes conectados), NAS (uso de disco)
- **OUI do MAC** pra detectar fabricante quando o nome DNS não ajuda
- **API dos vendors** (Unifi Controller, Fortigate, Synology DSM) pra
  métricas detalhadas

---

## v1.4.1 — 26/11/2026 (hotfix do status visual da impressora)

### Corrigido — impressora continuava "Fora do ar" na UI mesmo após "Testar agora" dizer "Respondendo"

**Sintoma reportado:** clica no botão "🔍 Testar agora" numa impressora
offline, aparece "✓ Respondeu em 192.168.2.XX" (verde) no cartão, mas o
badge grande do status no header continua mostrando "Fora do ar".

**Causa:** o endpoint `/api/host/{hostname}/overview` determinava o campo
`source` da resposta JSON com base em métricas vindas do agente ou WMI:

```
agent  → tem agente E enviou metrica CPU/RAM
wmi    → tem qualquer latest de WMI
offline → senao
```

Impressora não tem agente, não responde WMI, então **sempre caía em
`offline`**, independente de `hosts.status` estar `online` no banco. O JS da
página de impressora usava `d.source === 'offline'` pra decidir o badge, e
por isso continuava "Fora do ar" mesmo com o ping funcionando.

**Fix:** adicionado caminho especial no endpoint pra `classification='printer'`:

```python
if host['classification'] == 'printer':
    if host['status'] == 'online':
        source = 'ping'      # impressora respondendo ping
    else:
        source = 'offline'   # offline_for_sec calculado de last_seen
elif agent_id and latest_cpu:
    source = 'agent'
elif latest:
    source = 'wmi'
...
```

Agora pra impressora, o `source` vem **direto de `hosts.status`** — que é
atualizado pelo `ping_loop` (a cada 5 min) e pelo botão "Testar agora" (on-
demand). O ciclo fecha: botão pinga → atualiza `hosts.status='online'` →
`reload()` busca overview → `source='ping'` → UI mostra "Online · responde
ping" em verde.

Também ajustado o texto "Offline" no badge quando `offline_for_sec` for `None`
(acontece se a impressora nunca foi vista): mostra só "Offline" em vez de
"Offline há 0s".

### Hot-swap

Só 2 arquivos — `app.py` (lógica do source) e `host_html.py` (limpeza do
check redundante):

```cmd
"C:\Program Files\FormatoFMS\assets\nssm.exe" stop FormatoFMS
copy /y <origem>\app.py       .
copy /y <origem>\host_html.py .
"C:\Program Files\FormatoFMS\assets\nssm.exe" start FormatoFMS
```

### Agente

Sem mudanças — é bug fix só do servidor. Não precisa rebuild do agente.

---

## v1.4.0 — 26/11/2026 (ping periódico + fix da lista + nssm incluso)

### Adicionado — `nssm.exe` vem no pacote

O `nssm.exe` x64 oficial agora vem incluso em `server/assets/` e
`agent/assets/` (331 KB cada). Antes era preciso baixar manualmente de
https://nssm.cc e copiar nas duas pastas antes de buildar. Fica como uma
etapa a menos no setup de build pros futuros instaladores.



### Corrigido — lista de "Hosts descobertos" não rolava (só mostrava os primeiros)

**Sintoma:** aba "Hosts" dizia "101 hosts" no topo mas só mostrava ~14 na
tela — o scroll não funcionava, não dava pra ver os outros 87.

**Causa:** no CSS do dashboard, `html,body { height: 100% }` prende o `body`
ao tamanho do viewport. Qualquer conteúdo que estourasse ficava escondido
atrás porque o `body` não crescia. Esse bug sempre existiu, mas só ficou
visível agora que a rede tem 100+ hosts cadastrados.

**Fix:** trocado pra `min-height: 100%`. Agora o `body` cresce conforme o
conteúdo e o scroll funciona normalmente.

Com 101 hosts e linhas de ~41px cada, a tabela tem ~4100px de altura — a
diferença é de "só os 15 primeiros cabem no viewport" pra "todos os 101
acessíveis via scroll".

### Corrigido — hosts sem agente ficavam "offline" mesmo pingando

**Sintoma reportado:** impressoras aparecendo como "Fora do ar há 5h 29min"
na página de detalhe, mas pingavam normalmente e continuavam acessíveis.

**Causa:** `hosts.status` só era atualizado por dois caminhos:
1. **Scan completo** — que roda só uma vez por dia (03:00)
2. **Checkin do agente** — que só existe pra hosts com agente instalado

Entre scans, o status ficava congelado. Como impressoras não têm agente, a
única chance de reavaliar seria o scan de 24h depois. Se por acaso a
impressora teve um blip de rede justo na hora do scan (DNS lento, 1 pacote
perdido), ela ficava marcada como offline por 24h mesmo pingando o tempo todo.

**Fix:** novo `ping_loop()` em background que roda a cada **5 minutos** (ajustável
via config `ping_interval_sec`):

- Lista todos os hosts cadastrados com IP conhecido
- Pinga em paralelo (ThreadPoolExecutor, 50 workers — varredura dura segundos)
- **Respondeu:** `status='online'`, `last_seen=agora`
- **Não respondeu:** incrementa contador em memória. Marca offline só após
  **2 falhas consecutivas** (grace period evita blip de 1 pacote perdido)
- **Hosts com agente ativo recente** (checkin < 3 min) ganham passe mesmo
  sem responder ping — muitos Windows têm ICMP bloqueado pelo firewall mas
  o agente HTTP funciona normalmente

Impacto: propagação de mudança de status cai de **até 24h → no máximo 10 min**
(2 x 5 min = tempo máximo pra confirmar offline).

### Adicionado — botão "Testar conexão agora"

Novo endpoint `POST /api/hosts/{id}/ping` que faz ping sob demanda e retorna
o resultado imediatamente. Útil quando você quer validar na hora sem esperar
o loop.

Na página de detalhe do host (sobretudo impressoras), apareceu um botão
**"🔍 Testar agora"** no card de status. Clicou → testa → atualiza o status
na tela em ~2 segundos. Resultado inline:
- ✓ **Respondeu em 192.168.2.25** (verde)
- ✗ **Não respondeu em 192.168.2.25** (vermelho)

Ping manual sempre atualiza `status='online'` se respondeu, mas **nunca** marca
offline por 1 ping só (mantém o grace do loop). Pra evitar falso alarme ao
clicar e um pacote se perder.

### Config

O intervalo do ping loop usa a config `ping_interval_sec` que já existia (e
tinha padrão 300s = 5 min). Agora essa config efetivamente afeta algo. Pra
mudar:

```sql
UPDATE config SET value='120' WHERE key='ping_interval_sec';  -- 2 min
```

Precisa reiniciar o serviço pra pegar o valor novo.

### Hot-swap

Troca 2 arquivos — `app.py` (ping loop + endpoint) e `host_html.py` (botão):

```cmd
"C:\Program Files\FormatoFMS\assets\nssm.exe" stop FormatoFMS
copy /y <origem>\app.py       .
copy /y <origem>\host_html.py .
"C:\Program Files\FormatoFMS\assets\nssm.exe" start FormatoFMS
```

Nos primeiros 5 min após o restart, o ping_loop reavalia tudo. A impressora
`BRWAC50DED821C4` do print deve virar online no primeiro ciclo.

---

## v1.3.0 — 26/11/2026 (impressoras + fix do instalador em reinstalação)

### Corrigido — instalador do agente travando em reinstalação

**Sintoma:** ao rodar `FormatoFMS-Agent-Setup.exe` numa máquina onde o agente
já estava instalado, o Inno Setup pedia reboot ("arquivo em uso") ou falhava
porque o `FormatoFMS-Agent.exe` estava com lock pelo serviço rodando.

**Causa:** o `nssm stop` estava no `[Run]`, que só executa **depois** do
`[Files]`. Quando o Inno chegava pra copiar o novo `.exe`, o antigo ainda
estava rodando. Além disso, esse stop tinha `skipifsilent`, então em
instalações silenciosas (ex: script administrativo) nem era chamado.

**Fix:** adicionada função `PrepareToInstall()` em `[Code]` que roda **antes**
do `[Files]`:

1. `sc stop FormatoFMS-Agent` (encerra pelo gerenciador de serviços)
2. Aguarda 2s pro serviço descer
3. `taskkill /F /T /IM FormatoFMS-Agent.exe` (mata processo residual)
4. Aguarda mais 1,5s pro Windows liberar o lock do `.exe`

Também removido `skipifsilent` do stop/remove do serviço em `[Run]` — agora
funciona em instalação silenciosa (`/SILENT`, útil pra deploy via GPO, SCCM
ou scripts). O `[UninstallRun]` também ganhou `sc stop` + `taskkill` pra
garantir desinstalação limpa.

O mesmo fix foi aplicado ao `installer.iss` do **servidor** (que tinha o
mesmo problema no `python.exe` do venv quando o serviço `FormatoFMS` estava
rodando).

### Adicionado — classificação `printer` (impressora de rede)

**Scanner** passa a detectar impressoras automaticamente. Heurísticas:

- **Portas abertas**: `9100` (RAW/JetDirect, padrão HP/Kyocera/Xerox/Lexmark),
  `631` (IPP, usada por Brother/Epson), `515` (LPD legado)
- **Hostname**: palavras-chave no reverse DNS (`print`, `hp`, `lexmark`,
  `kyocera`, `xerox`, `epson`, `brother`, `zebra`, `canon`, `ricoh`,
  `impressora`)

**Prioridade quando ambíguo:** `printer` > `workstation` > `unknown`. Uma
impressora que também responde na 445 (quando tem SMB de scan-to-folder)
ainda é classificada como `printer`.

**Respeita `manual_override`**: se você já classificou um host como `server`
ou `workstation`, o scanner nunca vai sobrescrever pra `printer` sozinho.

### UI — tudo adaptado pra impressoras

- **Novo filtro** "Impressora de rede" no modal de edição e no filtro da
  lista de hosts
- **Novo chip visual** laranja: `Impressora` (antes todas caíam como
  "Estação Windows" ou "Desconhecido")
- **Novo KPI** "Impressoras" na Overview (cinza, mostra total; clica → filtra)
- **Resumo por classificação** na página de Descoberta agora inclui a linha
  de impressoras
- **Página de detalhe especial** quando `classification='printer'`:
  - Sem gauges de CPU/RAM/uptime
  - Sem mini-charts
  - Sem processos top-10
  - Sem sessões ativas
  - **Mostra**: status online/offline, ping, fabricante (auto-detectado do
    nome via HP/Lexmark/..., ou "-"), IP, MAC, setor, primeiro visto, último
    contato
  - Aviso explicando que monitoramento de toner/páginas via SNMP fica pra
    próxima versão

### Monitoramento — comportamento específico

- **WMI loop** continua rodando só pra `classification IN ('server',
  'workstation')` — impressoras ficam fora naturalmente (impressora não
  responde WMI)
- **Ping periódico** (feito pelo scan completo) continua pegando impressoras
  pra marcar online/offline
- **Agente** não se aplica (impressora não roda Python/Windows)
- **SNMP** fica como roadmap pra futura versão

### Rollout

**Servidor** (hot-swap):

```cmd
"C:\Program Files\FormatoFMS\assets\nssm.exe" stop FormatoFMS
copy /y <origem>\app.py          .
copy /y <origem>\host_html.py    .
copy /y <origem>\dashboard_html.py .
copy /y <origem>\scanner.py      .
"C:\Program Files\FormatoFMS\assets\nssm.exe" start FormatoFMS
```

Dispare um novo scan pelo botão "Varredura completa" pra reclassificar os
hosts já descobertos. Impressoras que estavam como "Estação" e **não** tiveram
override manual vão virar "Impressora" automaticamente.

**Agente** (opcional, só se quiser revalidar o instalador novo):

```cmd
cd agent\
build.bat
REM Gera output\FormatoFMS-Agent-v1.3.0-Setup.exe
```

Teste a reinstalação numa máquina que já tem agente v1.2.0 rodando — não
deve mais pedir reboot nem falhar por arquivo em uso.

### Hosts que viraram impressora e você não queria

Se o scanner classificou errado (ex: um PC chamado "PRINT-SERVER" foi parar
em `printer`), basta clicar na linha → modal de edição → trocar pra
"Servidor" ou "Estação Windows" → salvar. O `manual_override` fica setado e
o scanner nunca mais mexe nessa classificação automaticamente.

---

## v1.2.0 — 26/11/2026 (sessões ativas: quem está logado no host)

### Adicionado

- **Usuário(s) logado(s)** aparece no cabeçalho da página de detalhe do host:
  - 1 usuário: `👤 jonatas (console) · logado há 3h 42min`
  - 2+ usuários: `👤 2 sessões: jonatas, admin` + **card dedicado** abaixo dos
    KPIs listando cada sessão com avatar circular, terminal e horário de login
  - Nenhum logado (tela bloqueada, servidor sem console): `(nenhum usuário logado)`
  - Agente antigo (que não envia `/session`): a linha fica oculta no header e
    aparece como "agente não envia" no painel de informações técnicas

- **Nova linha "Sessões:"** no painel "Informações técnicas" com a lista
  completa: nome, terminal (`console` / `RDP` / outro), e `desde 26/11 11:40`

### Como funciona

- O agente chama `psutil.users()` a cada ciclo de métricas (1 min) e envia
  a lista pro servidor via novo endpoint `POST /api/agents/{token}/session`
- O servidor grava em `hosts.logged_users` (JSON) + `hosts.logged_users_at`
- Filtros aplicados pelo agente: contas de serviço do Windows são ignoradas
  (SYSTEM, LOCAL SERVICE, NETWORK SERVICE, DWM-N, UMFD-N, Font Driver Host)
- Suporta sessões simultâneas: RDP enquanto alguém usa o console = 2 linhas
- Envio a cada 1 min = quando alguém loga/desloga, aparece em até 1 min

### Endpoint novo

```
POST /api/agents/{token}/session
Body: {users: [{name, terminal, logged_at}]}
      (lista vazia = ninguém logado agora)
```

### Schema (migração automática v2 → v3)

Duas novas colunas em `hosts`:
- `logged_users TEXT` — JSON com lista de sessões ativas
- `logged_users_at TIMESTAMP` — última atualização

Aplicado via `ALTER TABLE` em bancos existentes — nenhum dado perdido.

### Distinção importante

- `sessions: null` no retorno de `/api/host/<name>/overview` = agente antigo
  ainda não migrado pra v1.2.0 (nunca chamou `/session`)
- `sessions: []` = agente v1.2.0+ reportou que **ninguém está logado agora**

A UI diferencia os dois casos — muito útil durante o rollout gradual do agente.

### Hot-swap do servidor

Mesma estratégia das versões anteriores — basta parar o serviço, trocar
`app.py`, `host_html.py` e `database.py`, e iniciar de novo. A migração v2→v3
roda automática no startup.

Após o servidor estar na v1.2.0, hosts com agente ≤v1.1.0 vão continuar
funcionando, só não vão mostrar sessões (a linha some do header e aparece
"agente não envia" no painel técnico).

### Rebuild do agente

Pra ver as sessões em uma máquina específica, precisa compilar e redistribuir
o agente v1.2.0 pra ela (mesmo processo da v1.1.0). Uma vez atualizado, em
~1 min aparece quem está logado.

### Privacidade

O dado é "quem usa qual PC da empresa agora" — informação administrativa que
fica só no dashboard de TI/suporte. Não é coletado histórico de uso ou
atividade dentro das sessões. Se houver política interna que impeça, basta
não atualizar o agente nessas máquinas (a feature é opt-in por host via
rollout).

---

## v1.1.0 — 26/11/2026 (bug fix do gauge + hwinfo + processos)

### Corrigido — bug do gauge SVG na página de detalhe

O gauge de CPU/Memória da página `/host/<nome>` renderizava torto quando o
valor passava de 50% (via `host_html.py:gaugePath()`). Aparecia como "dois
pedaços amarelos nos cantos" em vez do arco contínuo preenchido.

**Causa:** eu tava setando o `large-arc-flag` do SVG como `p>50?1:0`. Isso
está errado — o `large-arc-flag` se refere a arcos maiores que **180°**, não
a percentuais acima de 50%. Como o gauge é um semicírculo (vai de 0° a 180°
conforme p vai de 0 a 100), o flag deve ser **sempre 0**. Com `large=1`,
pra p>50 o SVG desenhava o arco pelo caminho longo (oposto, fora da viewBox),
causando o visual quebrado.

**Fix:** `large` fixado em 0 (1 linha de código em `host_html.py`).

### Corrigido — leitura de processos no `/api/host/{hostname}/overview`

O SQL buscava em `agent_events.kind = 'procs_snapshot'`, mas essa coluna
não existe no schema atual — deveria ser `source`. Também removi a
função defensiva `_has_agent_events_kind()` que nunca precisou existir.

Agora: `SELECT message FROM agent_events WHERE source = 'procs_snapshot'`.

### Corrigido — `Memoria total:` aparecia `-` mesmo com agente rodando

O agente já envia `mem_total_bytes` como métrica desde a v0.1.6, só que o
endpoint overview lia só a coluna de `hosts.mem_total_bytes` (sempre `NULL`
em bancos existentes). Adicionado fallback: se o campo de `hosts` for `NULL`,
pega o último valor de `agent_metrics`. Funciona na hora, sem precisar que
o agente reenvie nada.

### Adicionado — coleta de hardware pelo agente

Novo endpoint no servidor:

```
POST /api/agents/{token}/hwinfo
```

Body JSON: `{manufacturer, model, cpu_model, cpu_cores, cpu_threads, mem_total_bytes}`.

Agente envia:
- **Logo após o enroll** (primeira execução depois de instalar)
- **1x por dia** (em pleno funcionamento, pra captar troca de pente de RAM,
  swap de CPU etc)

Coleta no Windows usa `wmic computersystem` (manufacturer, model) + `wmic cpu`
(CPU name) + `psutil` (cores/threads/memória). Em Linux (dev) usa
`platform.processor()` + `psutil`.

### Adicionado — snapshot de processos top-10 pelo agente

Novo endpoint no servidor:

```
POST /api/agents/{token}/procs
```

Body: `{procs: [{name, cpu, ram_mb, pid}, ...]}`. Guardado em `agent_events`
com `source='procs_snapshot'`; o servidor substitui o snapshot anterior pra
não acumular (uma linha por agente).

Agente coleta a cada **5 minutos** com `psutil.process_iter`, normalizado por
núcleo de CPU (um processo a 200% num octocore vira ~25%, pra bater com o
que o Task Manager mostra).

### Hot-swap do servidor (1 min)

Só precisa trocar 2 arquivos — `app.py` e `host_html.py` — e reiniciar:

```cmd
"C:\Program Files\FormatoFMS\assets\nssm.exe" stop FormatoFMS
copy /y <origem>\app.py       .
copy /y <origem>\host_html.py .
"C:\Program Files\FormatoFMS\assets\nssm.exe" start FormatoFMS
```

Após isso, o **gauge já fica correto** e o **fallback de `mem_total`** já
funciona (a NTB-002 deve mostrar "8.0 GB" na memória total).

Pra ver **processos** e **CPU/fabricante/modelo**, precisa também atualizar
o agente (ver abaixo).

### Build + redistribuição do agente (10-20 min)

O agente é .exe compilado via PyInstaller. Pra tirar os `-` da seção
"Informações técnicas" e aparecer o top-10 de processos:

```cmd
REM Em algum PC Windows com Python 3.14 + Inno Setup
cd agent\
build.bat
REM Gera output\FormatoFMS-Agent-v1.1.0-Setup.exe
```

Depois:

1. Copie `output\FormatoFMS-Agent-v1.1.0-Setup.exe` para
   `C:\ProgramData\FormatoFMS\agentes\` no SRV02 (ele é servido em
   `http://srv02:9100/download/agente`)
2. Em cada máquina com agente antigo: baixar o novo .exe, rodar como admin
   (o Inno Setup desinstala a versão anterior automaticamente antes de
   reinstalar)
3. Em ~1 min o agente envia o hwinfo e aparece preenchido na página de detalhe
4. Em até 5 min envia o primeiro snapshot de processos

Enquanto o agente antigo continua rodando, a página de detalhe mostra:
- Gauge CPU/RAM corretos ✓
- Memória total correta ✓ (via fallback)
- Mas **manufacturer / cpu_model / cpu_cores / cpu_threads** continuam `-`
- E **processos** continuam vazios

É um upgrade progressivo — cada máquina com agente novo vai preenchendo.

---

## v1.0.0 — 26/11/2026 (marco: primeira versão estável)

**Promoção de versão, sem mudança funcional em relação à v0.1.11.**

O FMS está em produção no SRV02 há dias, com base sólida: descoberta de rede,
coleta WMI agentless, agente opcional, dashboard com overview, cards de servidor
navegáveis, página de detalhe por host, modo claro/escuro, tudo no padrão
visual Formato. Isso é o MVP completo — não faz mais sentido manter `MAJOR=0`.

### Por que 1.0.0 agora

- Base estável: API JSON, schema SQLite com migrações, serviço rodando sob NSSM
- Sem usuários externos consumindo API — o custo de "quebrar contrato" é zero,
  o valor de assumir o marco é alto (pára de parecer "ainda em dev")
- Padroniza o versionamento daqui pra frente:
  - **1.0.x** → bug fix (ex: 1.0.1 pra qualquer correção na página de detalhe)
  - **1.1.0** → feature (ex: agente coletando hardware info + processos top-10)
  - **1.2.0** → outra feature (ex: comparar 2 hosts, timeline de eventos)
  - **2.0.0** → só se precisar quebrar compatibilidade (schema que não migra,
    endpoint que some)

### Débito reconhecido

As versões 0.1.6 a 0.1.11 adicionaram features e deveriam ter sido bumps de
MINOR (0.2.0, 0.3.0, ..., 0.7.0) pelo SemVer rigoroso, mas fiquei empurrando
tudo como PATCH por conveniência de sequenciar com o chat. Fica a lição.

### Como aplicar

Como o código é idêntico à v0.1.11, o hot-swap já aplicado continua valendo.
Se ainda não aplicou a v0.1.11, use o pacote da v1.0.0 (hot-swap descrito
abaixo no bloco da v0.1.11, renomeando mentalmente os nomes dos arquivos —
são os mesmos).

Confirme a versão abrindo `http://srv02:9100/api/health` — deve mostrar
`"version":"1.0.0"`.

---

## v0.1.11 — 26/11/2026 (página de detalhe do host)

### Adicionado

- **Página de detalhe do host** em `/host/{hostname}` — URL compartilhável
  (ex: `http://srv02:9100/host/CT-RECEP-01`). Clicar em qualquer linha da
  tabela de hosts abre essa página.
- **Layout completo** reaproveitando a estética dos cards de servidor:
  - 4 KPIs no topo: CPU (gauge), RAM (gauge), Disco C: (barra + GB livres),
    Uptime
  - Volumes extras (D:, E:...) aparecem em grid separado quando existem
  - Mini-charts CPU e RAM com botões de período `2h · 24h · 7d`
  - Processos Top-10 (quando o agente envia snapshot) com mini-barra de CPU
  - Painel de informações técnicas: hostname FQDN, IP, MAC, SO, fabricante,
    modelo de CPU, núcleos/threads, memória total, status do agente,
    classificação, primeiro visto
- **Três estados visuais do host:**
  - **Online · agente** (verde): mini-charts densos, processos listados
  - **Online · só WMI** (azul): mini-charts esparsos, aviso na área de
    processos sugerindo instalar o agente
  - **Offline há X** (cinza): snapshot dos últimos valores conhecidos,
    mini-chart com linha sólida até o momento da desconexão e tracejado depois,
    com marcador vertical "Offline"
- **Navegação entre hosts** com setas `‹` / `›` no cabeçalho + teclado `←` `→`:
  - Respeita o filtro ativo na overview (classe/status/busca) — se você entrou
    a partir de "só estações", as setas só percorrem estações
  - Loop infinito (chega no último → volta pro primeiro)
  - URL carrega o contexto: `/host/CT-RECEP-01?class=workstation&status=online`
- **Auto-refresh de 15s** na página, pausando quando a aba perde foco
- **Breadcrumb** no topo: `Overview › Estações · Administração › CT-RECEP-01`
- **Tema claro/escuro** sincronizado com o resto do dashboard (preferência
  salva em localStorage)

### Mudado

- **Tabela de hosts na overview** ganhou coluna de ação à direita com ícone de
  lápis (`✎`) pra abrir o modal de edição de classificação. O clique na linha
  passou a abrir a página de detalhe (antes abria o modal).
- **Ctrl+clique / Cmd+clique** em uma linha abre a página de detalhe em nova aba.

### Endpoints novos

```
GET /host/{hostname}                                → HTML da página
GET /api/host/{hostname}/overview                   → latest + volumes + info
GET /api/host/{hostname}/history?metric=cpu_pct&hours=24
GET /api/hosts/list?class=workstation&status=online&q=  → pra setas
```

### Schema (migração automática v1 → v2)

Novas colunas em `hosts`: `manufacturer`, `model`, `cpu_model`, `cpu_cores`,
`cpu_threads`, `mem_total_bytes`. Adicionadas via `ALTER TABLE` em bancos
existentes — nenhum dado é perdido, campos ficam `NULL` até o agente coletar.

### Hot-swap

Essa release só adiciona código novo (`host_html.py`) e edita 3 arquivos
(`app.py`, `dashboard_html.py`, `database.py`). Pra atualizar sem reinstalar:

```
1. Pare o serviço: nssm stop FormatoFMS
2. Copie os 4 arquivos pra C:\Program Files\FormatoFMS\
3. Inicie o serviço: nssm start FormatoFMS
   (a migração do schema roda automaticamente no startup)
```

### Fica pra depois

- Coleta de hardware pelo agente (manufacturer, cpu_model etc) — hoje os
  campos ficam `-` na UI porque o agente ainda não envia
- Snapshot de processos pelo agente (agente_events com kind='procs_snapshot')
  — o endpoint já lê, só falta o agente escrever
- Comparar 2 hosts lado a lado
- Timeline de eventos (boots, alerts, instalações)

---

## v0.1.10 — 26/11/2026 (carrossel com setas)

### Adicionado

- **Setas de navegação** à esquerda e direita dos cards de servidor (ícones `‹` e `›`),
  sempre visíveis. Clique na seta:
  - Pausa o rodízio automático (mesma lógica das abas)
  - Anima o slide horizontal: card atual sai de lado, o próximo entra do outro lado
    (transição de 0.25s)
  - Vai pro próximo/anterior servidor em loop (quando chega no último e clica
    `›`, volta pro primeiro)
- **Abas** continuam funcionando — você pode pular direto pra um servidor específico
  sem passar pelos do meio (útil quando tem 5+ servidores)
- **Rodízio automático** agora também usa a animação de slide ao trocar

### Comportamento

```
[ ‹ ] [SRV02] [SRV-DC01] [SRV-FILES]  [ › ]              [⏸ pausar rodizio]
└──────── cards do servidor selecionado deslizam ────────┘
```

- Rodízio automático ligado por padrão → slide pra direita a cada 15s
- Clique em `›` → slide pra direita manual + pausa rodízio
- Clique em `‹` → slide pra esquerda + pausa rodízio
- Clique numa aba → slide pra direção correta (pra frente se tab mais à direita,
  pra trás se mais à esquerda) + pausa rodízio
- Clique no botão ▶ "rodar auto" → retoma rodízio

### Detalhes técnicos

- Setas ficam escondidas se tiver só 1 servidor classificado (não tem pra onde ir)
- Animação é bloqueada enquanto outra está rodando (`_animating` flag) — evita
  frames duplicados se o usuário cliccar várias vezes seguidas
- Transição usa `transform: translateX` + `opacity` (GPU-aceleradas)

---

## v0.1.9 — 26/11/2026

Abas de servidores + rodízio automático 15s.

## v0.1.8 — 26/11/2026

Overview rica, KPIs clicáveis, edit/reclassify.

## v0.1.7 — 26/11/2026

Aba Agentes com CPU/RAM/Disco + detalhe.

## v0.1.6 — 26/11/2026

`pyinstaller>=6.15.0`.

## v0.1.5 — 26/11/2026

`pywin32>=311` + `recupera_tudo.bat`.

## v0.1.4 — 26/11/2026

NSSM `AppParameters "-m app"`.

## v0.1.3 — 26/11/2026

Tentativa aspas escapadas. Diagnostico corrigido.

## v0.1.2 — 26/11/2026

Virtualenv isolado.

## v0.1.1 — 26/11/2026

`--break-system-packages`.

## v0.1.0 — 25/11/2026

Release inicial.
