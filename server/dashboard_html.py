"""
Fms247 - HTML/CSS/JS do dashboard.
Separado do app.py so pra nao poluir o codigo Python.
Placeholders __LOGO_B64__, __VERSION__, __USERNAME__, __ROLE__ sao
substituidos no momento da renderizacao.
"""

_CSS = r"""
html[data-theme="dark"] {
  --bg:#14181A; --panel:#1F2426; --panel-2:#2A3033; --border:#333B3F;
  --text:#E8E8E5; --text-dim:#9CA3A0; --text-mute:#6B7580;
  --brand:#2D5C4A; --brand-light:#4A8F73; --brand-glow:#6FCB9F;
  --ok:#4A8F73; --warn:#D97706; --crit:#B91C1C; --unknown:#6B7580;
  --chip-bg-ok:rgba(74,143,115,.15); --chip-bg-warn:rgba(217,119,6,.15);
  --chip-bg-crit:rgba(185,28,28,.15); --chip-bg-info:rgba(156,163,160,.15);
}
html[data-theme="light"] {
  --bg:#C1C1C1; --panel:#FFFFFF; --panel-2:#F5F5F2; --border:rgba(0,0,0,.08);
  --text:#1F2426; --text-dim:#5A6A6F; --text-mute:#7A8A8F;
  --brand:#2D5C4A; --brand-light:#4A8F73; --brand-glow:#1F4434;
  --ok:#2D5C4A; --warn:#D97706; --crit:#B91C1C; --unknown:#9CA3AF;
  --chip-bg-ok:#E1F5EE; --chip-bg-warn:#FDF3E1;
  --chip-bg-crit:#FDE6E6; --chip-bg-info:#F3F4F6;
}
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;font-size:13px;line-height:1.4;min-height:100%;transition:background .2s,color .2s}
code,.mono{font-family:"SF Mono",Consolas,"Roboto Mono",monospace;font-size:12px}
.topbar{display:flex;align-items:center;background:var(--panel);border-bottom:1px solid var(--border);padding:0 20px;height:64px;gap:20px}
html[data-theme="light"] .topbar{box-shadow:0 2px 8px rgba(0,0,0,.05)}
.brand{display:flex;align-items:center;gap:12px}
/* Logo redondo com fundo transparente - o emblema do Fms247 ja tem borda
   neon azul propria, nao precisa de box-shadow/border extra. */
.logo-img{width:44px;height:44px;border-radius:50%;overflow:hidden;flex-shrink:0;background:transparent}
.logo-img img{width:100%;height:100%;object-fit:contain;display:block}
.brand .title-block{line-height:1.25}
.brand .title{font-weight:800;font-size:15px;letter-spacing:1px;color:var(--text)}
html[data-theme="light"] .brand .title{color:#1F4434}
.brand .subtitle{color:var(--text-dim);font-size:10.5px;font-weight:600;letter-spacing:.5px;text-transform:uppercase}
.nav{display:flex;gap:2px;margin-left:14px}
.nav a{color:var(--text-dim);text-decoration:none;padding:8px 14px;border-radius:6px;font-size:13px;font-weight:600;cursor:pointer;transition:all .15s}
.nav a:hover{color:var(--text);background:var(--panel-2)}
.nav a.active{color:#fff;background:var(--brand)}
.topbar-right{margin-left:auto;display:flex;align-items:center;gap:12px}
.status-badge{display:flex;align-items:center;gap:8px;padding:7px 14px;background:var(--chip-bg-ok);border-radius:100px;border:1px solid var(--brand-light);font-size:11.5px;font-weight:700;color:var(--brand-glow);letter-spacing:.5px}
html[data-theme="light"] .status-badge{background:linear-gradient(180deg,#E1F5EE,#C3E8D9);color:#1F4434}
.status-badge .dot{width:9px;height:9px;border-radius:50%;background:var(--brand-light);position:relative}
.status-badge .dot::after{content:'';position:absolute;inset:-3px;border-radius:50%;border:2px solid var(--brand-light);opacity:.5;animation:pulse 2s infinite}
@keyframes pulse{0%{transform:scale(.7);opacity:.7}100%{transform:scale(1.6);opacity:0}}
.scan-btn{background:var(--brand);color:#fff;border:none;padding:8px 14px;border-radius:6px;font-size:12px;font-weight:600;cursor:pointer;display:flex;align-items:center;gap:6px}
.scan-btn:hover{background:var(--brand-light)}
.scan-btn:disabled{opacity:.6;cursor:not-allowed}
.theme-toggle{width:38px;height:38px;border-radius:50%;border:1px solid var(--border);background:var(--panel-2);cursor:pointer;display:flex;align-items:center;justify-content:center;font-size:16px;transition:transform .2s;padding:0;margin:0}
.theme-toggle:hover{transform:scale(1.1)}
.icon-dark-toggle{display:none}
html[data-theme="dark"] .icon-light-toggle{display:none}
html[data-theme="dark"] .icon-dark-toggle{display:inline}
.user-badge{color:var(--text-dim);font-size:12px;display:flex;align-items:center;gap:8px}
.user-badge .avatar{width:28px;height:28px;background:var(--panel-2);border:1px solid var(--border);border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:12px;font-weight:700;color:var(--text)}
.user-badge a{color:var(--text-dim);text-decoration:none;font-size:11px}
.user-badge a:hover{color:var(--text)}
.page{padding:20px 24px 60px;max-width:1600px;margin:0 auto}
.page-title{display:flex;align-items:baseline;justify-content:space-between;margin-bottom:18px}
.page-title h1{font-size:20px;font-weight:600;color:var(--text)}
.page-title .meta{color:var(--text-mute);font-size:12px}
.page-title .meta .dot{color:var(--ok)}
.kpi-row{display:grid;grid-template-columns:repeat(6,1fr);gap:12px;margin-bottom:20px}
.kpi{background:var(--panel);border:1px solid var(--border);border-radius:8px;padding:14px 16px;position:relative;overflow:hidden}
.kpi::before{content:'';position:absolute;left:0;top:0;bottom:0;width:3px;background:var(--brand)}
.kpi.warn::before{background:var(--warn)}
.kpi.crit::before{background:var(--crit)}
.kpi .label{color:var(--text-dim);font-size:11px;text-transform:uppercase;letter-spacing:.4px;font-weight:600;margin-bottom:6px}
.kpi .value{font-size:26px;font-weight:700;color:var(--text);line-height:1}
.kpi .value .unit{font-size:14px;font-weight:500;color:var(--text-dim);margin-left:4px}
.kpi .sub{color:var(--text-mute);font-size:11px;margin-top:6px}
.grid-2{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:16px}
.grid-srv{display:grid;grid-template-columns:1.2fr 1fr;gap:16px;margin-bottom:16px}
.card{background:var(--panel);border:1px solid var(--border);border-radius:8px;overflow:hidden}
.card-header{display:flex;align-items:center;justify-content:space-between;padding:14px 16px;border-bottom:1px solid var(--border);background:var(--panel-2)}
.card-header h3{font-size:13px;font-weight:600;color:var(--text);letter-spacing:.2px}
.card-header .hint{font-size:11px;color:var(--text-mute)}
.card-body{padding:14px 16px}
.card-body.no-pad{padding:0}
.srv-metrics{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;margin-bottom:14px}
.gauge{background:var(--panel-2);border:1px solid var(--border);border-radius:6px;padding:12px 14px}
.gauge .label{font-size:11px;color:var(--text-dim);text-transform:uppercase;letter-spacing:.3px;font-weight:600;margin-bottom:6px}
.gauge .big{font-size:22px;font-weight:700;color:var(--text);line-height:1;margin-bottom:4px}
.gauge .big .unit{font-size:13px;color:var(--text-dim);font-weight:500}
.gauge .sub{font-size:11px;color:var(--text-mute)}
.bar{height:6px;background:var(--border);border-radius:3px;margin-top:8px;overflow:hidden}
.bar .fill{height:100%;background:var(--ok);transition:width .3s}
.bar .fill.warn{background:var(--warn)}
.bar .fill.crit{background:var(--crit)}
.disks{display:grid;gap:10px}
.disk-row{display:grid;grid-template-columns:50px 1fr 100px;gap:12px;align-items:center;font-size:12px}
.disk-row .disk-name{font-family:"SF Mono",Consolas,monospace;font-size:12px;color:var(--text);font-weight:600}
.disk-row .disk-bar{height:8px;background:var(--border);border-radius:4px;overflow:hidden}
.disk-row .disk-bar .fill{height:100%;background:var(--ok)}
.disk-row .disk-bar .fill.warn{background:var(--warn)}
.disk-row .disk-bar .fill.crit{background:var(--crit)}
.disk-row .disk-text{font-family:"SF Mono",Consolas,monospace;font-size:11px;color:var(--text-dim);text-align:right}
.mini-chart{height:70px;position:relative}
.mini-chart svg{width:100%;height:100%}
.chart-axis{display:flex;justify-content:space-between;margin-top:4px;font-size:10.5px;color:var(--text-mute)}
.event-list{list-style:none}
.event-list li{display:grid;grid-template-columns:60px 70px 1fr auto;gap:12px;padding:9px 16px;border-bottom:1px solid var(--border);font-size:12px;align-items:center}
.event-list li:last-child{border-bottom:none}
.event-list .ev-time{color:var(--text-mute);font-family:"SF Mono",Consolas,monospace;font-size:11px}
.event-list .ev-sev{padding:2px 7px;border-radius:3px;font-size:10px;font-weight:700;text-transform:uppercase;text-align:center;letter-spacing:.3px}
.ev-sev.crit{background:var(--chip-bg-crit);color:var(--crit)}
.ev-sev.warn{background:var(--chip-bg-warn);color:var(--warn)}
.ev-sev.ok{background:var(--chip-bg-ok);color:var(--ok)}
.ev-sev.info{background:var(--chip-bg-info);color:var(--text-dim)}
.event-list .ev-msg{color:var(--text)}
.event-list .ev-msg b{color:var(--text);font-weight:600}
.event-list .ev-host{font-family:"SF Mono",Consolas,monospace;font-size:11px;color:var(--text-dim)}
.attn-list{list-style:none}
.attn-list li{display:grid;grid-template-columns:1fr auto auto;gap:12px;padding:10px 16px;border-bottom:1px solid var(--border);font-size:12px;align-items:center;transition:background .12s}
.attn-list li:last-child{border-bottom:none}
.attn-list li[onclick]:hover{background:rgba(255,255,255,.04)}
body.light-theme .attn-list li[onclick]:hover{background:rgba(0,0,0,.04)}
.event-list li[onclick]{cursor:pointer;transition:background .12s}
.event-list li[onclick]:hover{background:rgba(255,255,255,.04)}
body.light-theme .event-list li[onclick]:hover{background:rgba(0,0,0,.04)}
.attn-list .host{color:var(--text);font-weight:600}
.attn-list .host .sub{color:var(--text-mute);font-weight:400;font-family:"SF Mono",Consolas,monospace;font-size:11px;margin-left:8px}
.attn-list .reason{color:var(--warn);font-size:11.5px}
.attn-list .reason.crit{color:var(--crit)}
table.hosts{width:100%;border-collapse:collapse;font-size:12px}
table.hosts th{text-align:left;padding:10px 12px;background:var(--panel-2);color:var(--text-dim);font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.3px;border-bottom:1px solid var(--border)}
table.hosts th.sortable{cursor:pointer;user-select:none;transition:color .12s,background .12s}
table.hosts th.sortable:hover{color:var(--text);background:var(--border)}
table.hosts th.sortable .sort-ind{display:inline-block;margin-left:4px;opacity:.4;font-size:10px;width:10px;text-align:center}
table.hosts th.sortable.active{color:var(--text)}
table.hosts th.sortable.active .sort-ind{opacity:1;color:var(--brand-light)}
html[data-theme="light"] table.hosts th{background:var(--brand);color:#fff}
table.hosts td{padding:10px 12px;border-bottom:1px solid var(--border);color:var(--text)}
table.hosts tr:hover td{background:var(--panel-2)}
.row-edit-btn{background:transparent;border:1px solid transparent;color:var(--text-dim);padding:3px 7px;border-radius:5px;cursor:pointer;font-size:13px;line-height:1;transition:.12s;font-family:inherit}
.row-edit-btn:hover{background:var(--brand);color:#fff;border-color:var(--brand)}
.scan-new-link{color:var(--brand-light);cursor:pointer;font-weight:600;text-decoration:none;transition:.12s;display:inline-block}
.scan-new-link:hover{color:#fff;background:var(--brand);padding:2px 8px;margin:-2px -8px;border-radius:5px}
table.hosts tr:last-child td{border-bottom:none}
table.hosts .mono{color:var(--text-dim)}
.status-chip{display:inline-block;padding:2px 8px;border-radius:10px;font-size:10.5px;font-weight:700}
.status-chip.ok{background:var(--chip-bg-ok);color:var(--ok)}
.status-chip.crit{background:var(--chip-bg-crit);color:var(--crit)}
.status-chip.warn{background:var(--chip-bg-warn);color:var(--warn)}
.class-chip{display:inline-block;padding:2px 8px;border-radius:3px;font-size:10.5px;background:var(--panel-2);color:var(--text-dim);border:1px solid var(--border);white-space:nowrap}
.class-chip.srv{color:#4A8FBF;border-color:rgba(74,143,191,.35)}
.class-chip.wks{color:var(--text)}
.class-chip.prn{color:#D97706;border-color:rgba(217,119,6,.35)}
.class-chip.swt{color:#A78BFA;border-color:rgba(167,139,250,.35)}
.class-chip.rtr{color:#818CF8;border-color:rgba(129,140,248,.35)}
.class-chip.fwl{color:#F87171;border-color:rgba(248,113,113,.35)}
.class-chip.ap {color:#22D3EE;border-color:rgba(34,211,238,.35)}
.class-chip.nas{color:#38BDF8;border-color:rgba(56,189,248,.35)}
.class-chip.cam{color:#4ADE80;border-color:rgba(74,222,128,.35)}
.class-chip.voi{color:#2DD4BF;border-color:rgba(45,212,191,.35)}
.class-chip.sma{color:#F472B6;border-color:rgba(244,114,182,.35)}
.class-chip.iot{color:#A3A3A3;border-color:rgba(163,163,163,.35)}
.class-chip.dvr{color:#FACC15;border-color:rgba(250,204,21,.35)}
.class-chip.rpi{color:#F43F5E;border-color:rgba(244,63,94,.35)}
.class-chip.acc{color:#0EA5A4;border-color:rgba(14,165,164,.35)}
.agent-badge{font-size:10.5px;font-weight:600;color:var(--brand-glow)}
html[data-theme="light"] .agent-badge{color:var(--brand)}
.agent-badge.off{color:var(--text-mute)}
.statusbar{position:fixed;bottom:0;left:0;right:0;background:var(--panel);border-top:1px solid var(--border);padding:7px 20px;display:flex;gap:24px;font-size:11px;color:var(--text-mute);font-family:"SF Mono",Consolas,monospace;z-index:10}
.statusbar .seg{display:flex;align-items:center;gap:6px}
.statusbar .seg .dot{width:6px;height:6px;border-radius:50%;background:var(--ok)}
.statusbar .right{margin-left:auto}
.view{display:none}
.view.active{display:block}
.scan-box{background:var(--panel);border:1px solid var(--border);border-radius:8px;padding:20px;text-align:center;margin-bottom:16px}
.scan-box .big-btn{background:var(--brand);color:#fff;border:none;padding:12px 24px;border-radius:8px;font-size:14px;font-weight:600;cursor:pointer}
.scan-box .big-btn:hover{background:var(--brand-light)}
.scan-box .subnet-list{display:flex;justify-content:center;gap:12px;margin-top:12px;font-family:"SF Mono",Consolas,monospace;font-size:12px;color:var(--text-dim)}
.subnet-chip{background:var(--panel-2);padding:4px 10px;border-radius:4px;border:1px solid var(--border)}
.install-card{background:var(--chip-bg-ok);border:1px solid var(--brand-light);border-radius:8px;padding:16px 20px;display:flex;align-items:center;gap:20px;margin-bottom:16px}
.install-card .icon{font-size:32px}
.install-card .text h4{color:var(--text);margin-bottom:4px;font-size:14px}
.install-card .text p{color:var(--text-dim);font-size:12px;margin:0}
.install-card .copy-link{margin-left:auto;background:var(--panel);border:1px solid var(--border);padding:8px 12px;border-radius:6px;font-family:monospace;font-size:11px;color:var(--text);cursor:pointer}
/* Seletor de idioma no topbar */
.lang-select{background:rgba(255,255,255,.06);color:var(--text);border:1px solid var(--border);
  padding:6px 8px;border-radius:6px;font-size:12px;font-weight:600;cursor:pointer;font-family:inherit}
.lang-select:hover{background:rgba(255,255,255,.12)}
body.light-theme .lang-select{background:rgba(0,0,0,.04)}
body.light-theme .lang-select:hover{background:rgba(0,0,0,.08)}

.filter-row{display:flex;gap:10px;margin-bottom:14px;align-items:center;flex-wrap:wrap}

/* --- Aba Etiquetas --- */
.lbl-toolbar{display:flex;gap:24px;align-items:flex-start;flex-wrap:wrap}
.lbl-toolbar-left{display:flex;gap:20px;align-items:flex-start;flex:1;min-width:300px}
.lbl-toolbar-right{display:flex;flex-direction:column;gap:8px;min-width:240px}
.lbl-preview-box{display:flex;flex-direction:column;gap:6px;align-items:center}
.lbl-preview-caption{font-size:11px;color:var(--text-dim);text-transform:uppercase;letter-spacing:.5px}
.lbl-fmt-preview{min-height:40px;display:flex;align-items:center;justify-content:center;background:#fff;border-radius:4px;box-shadow:0 1px 4px rgba(0,0,0,.2)}
.lbl-btn{padding:10px 16px;border:0;border-radius:6px;cursor:pointer;font-size:13px;text-align:center;font-weight:500;transition:filter .15s}
.lbl-btn-primary{background:var(--brand);color:#fff}
.lbl-btn-primary:hover{filter:brightness(1.1)}
.lbl-btn-secondary{background:rgba(255,255,255,.08);color:var(--text);border:1px solid var(--border)}
.lbl-btn-secondary:hover{background:rgba(255,255,255,.14)}
body.light-theme .lbl-btn-secondary{background:rgba(0,0,0,.04);border:1px solid var(--border)}
body.light-theme .lbl-btn-secondary:hover{background:rgba(0,0,0,.08)}
.filter-row input,.filter-row select{background:var(--panel);border:1px solid var(--border);color:var(--text);padding:7px 12px;border-radius:6px;font-size:12px;font-family:inherit}
.filter-row input{min-width:200px}
.loading{padding:30px;text-align:center;color:var(--text-mute);font-size:12px}
.nav-arrow{width:36px;height:36px;border-radius:50%;background:var(--panel);border:1px solid var(--border);color:var(--text);cursor:pointer;font-size:22px;line-height:1;display:flex;align-items:center;justify-content:center;transition:all .15s;padding:0;flex-shrink:0;font-family:inherit}
.nav-arrow:hover{background:var(--brand);color:#fff;border-color:var(--brand);transform:scale(1.08)}
.nav-arrow:active{transform:scale(.95)}
.nav-arrow:disabled{opacity:.3;cursor:not-allowed;transform:none}
.empty{padding:30px;text-align:center;color:var(--text-mute);font-size:12px}
.auth-wrap{display:flex;align-items:center;justify-content:center;min-height:100vh;padding:20px}
.auth-card{background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:40px;width:100%;max-width:400px;box-shadow:0 20px 50px rgba(0,0,0,.3)}
.auth-card .logo-img{width:72px;height:72px;margin:0 auto 20px}
.auth-card h1{font-size:18px;text-align:center;margin-bottom:6px;color:var(--text)}
.auth-card .sub{text-align:center;color:var(--text-dim);font-size:12px;margin-bottom:24px}
.form-field{margin-bottom:14px}
.form-field label{display:block;font-size:11px;font-weight:600;color:var(--text-dim);text-transform:uppercase;letter-spacing:.3px;margin-bottom:6px}
.form-field input,.form-field select{width:100%;padding:10px 12px;background:var(--panel-2);border:1px solid var(--border);border-radius:6px;color:var(--text);font-size:13px;font-family:inherit}
.btn-primary{width:100%;background:var(--brand);color:#fff;border:none;padding:12px;border-radius:8px;font-size:14px;font-weight:600;cursor:pointer;margin-top:6px}
.btn-primary:hover{background:var(--brand-light)}
.form-error{background:var(--chip-bg-crit);color:var(--crit);padding:10px;border-radius:6px;font-size:12px;margin-top:10px;display:none}
.form-error.show{display:block}
@media(max-width:1200px){.kpi-row{grid-template-columns:repeat(3,1fr)}.grid-srv,.grid-2{grid-template-columns:1fr}}
@media(max-width:900px){.kpi-row{grid-template-columns:repeat(2,1fr)}.topbar{flex-wrap:wrap;height:auto;padding:12px 20px}.nav{order:3;width:100%;margin-left:0;overflow-x:auto}}
@media(max-width:600px){.page{padding:12px}.kpi-row{grid-template-columns:1fr}.srv-metrics{grid-template-columns:1fr}}
"""


MAIN_HTML = (r"""<!DOCTYPE html>
<html lang="pt-BR" data-theme="dark">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Fms247</title>
<link rel="icon" href="data:__LOGO_MIME__;base64,__LOGO_B64__">
<style>""" + _CSS + r"""</style>
</head>
<body>

<div class="topbar">
  <div class="brand">
    <div class="logo-img"><img src="data:__LOGO_MIME__;base64,__LOGO_B64__" alt="Fms247"></div>
    <div class="title-block">
      <div class="title">Fms247</div>
      <div class="subtitle" data-i18n="brand.subtitle">COMPUTER MONITORING &middot; local server</div>
    </div>
  </div>

  <div class="nav">
    <a class="tab active" data-view="overview" data-i18n="nav.overview">Overview</a>
    <a class="tab" data-view="hosts" data-i18n="nav.hosts">Hosts</a>
    <a class="tab" data-view="discovery" data-i18n="nav.discovery">Descoberta</a>
    <a class="tab" data-view="agents" data-i18n="nav.agents">Agentes</a>
    <a class="tab" data-view="credentials" data-i18n="nav.credentials">Credenciais</a>
    <a class="tab" data-view="labels" data-i18n="nav.labels">Etiquetas</a>
    <a class="tab" data-view="config" data-i18n="nav.config">Config</a>
  </div>

  <div class="topbar-right">
    <div class="status-badge"><div class="dot"></div><span data-i18n="topbar.status.online">FMS ONLINE</span></div>
    <button class="scan-btn" onclick="triggerScan()"><span>&#x27F3;</span> <span data-i18n="topbar.scan">Varrer</span></button>
    <button class="theme-toggle" onclick="toggleTheme()" aria-label="Tema">
      <span class="icon-light-toggle">&#127769;</span>
      <span class="icon-dark-toggle">&#9728;</span>
    </button>
    <!-- Seletor de idioma -->
    <select id="lang-select" class="lang-select" onchange="setLang(this.value)" title="Language / Idioma">
      <option value="pt">PT</option>
      <option value="en">EN</option>
      <option value="es">ES</option>
    </select>
    <div class="user-badge">
      <span>__USERNAME__</span>
      <div class="avatar" id="avatar"></div>
      <a href="#" onclick="logout();return false" data-i18n="topbar.logout">sair</a>
    </div>
  </div>
</div>

<div class="page">

  <!-- OVERVIEW -->
  <div class="view active" id="view-overview">
    <div class="page-title">
      <h1>Overview</h1>
      <div class="meta" id="overview-meta"><span class="dot">&bull;</span> <span data-i18n="common.loading">carregando...</span></div>
    </div>
    <div class="kpi-row" id="kpi-row"><div class="loading">Carregando metricas...</div></div>

    <!-- Section "Servidores": comeca escondida (display:none) e aparece quando
         loadServersOverview() detecta >=1 servidor classificado. Sem servidor,
         nao tem motivo pra ocupar espaco. -->
    <div id="servers-section" style="display:none">
      <div id="servers-tabbar" style="display:flex;align-items:center;gap:8px;margin-bottom:12px;flex-wrap:wrap">
        <button class="nav-arrow" onclick="prevServer()" title="Servidor anterior">&#8249;</button>
        <div id="servers-tabs" style="display:flex;gap:2px;background:var(--panel);border:1px solid var(--border);border-radius:8px;padding:4px;overflow-x:auto;max-width:100%">
          <div class="loading" style="padding:4px 12px;font-size:12px" data-i18n="common.loading">carregando...</div>
        </div>
        <button class="nav-arrow" onclick="nextServer()" title="Proximo servidor">&#8250;</button>
        <button id="rotate-btn" class="scan-btn" style="background:var(--panel-2);color:var(--text-dim);border:1px solid var(--border);margin-left:auto" onclick="toggleAutoRotate()" title="Alternar automaticamente a cada 15s">
          <span id="rotate-btn-label"></span>
        </button>
      </div>
      <div id="srv-carousel" style="overflow:hidden">
        <div class="grid-srv" id="srv-slide" style="transition:transform .25s ease-out, opacity .25s ease-out">
          <div class="card" id="srv-card">
            <div class="card-header">
              <h3 id="srv-card-title">&mdash;</h3>
              <span class="hint" data-i18n="servers.card.refresh_hint">atualizado a cada 60 s</span>
            </div>
            <div class="card-body" id="srv-body"><div class="loading" data-i18n="common.loading">carregando...</div></div>
          </div>
          <div class="card" id="srv-chart-card">
            <div class="card-header">
              <h3 id="srv-chart-title">&mdash;</h3>
              <span class="hint" data-i18n="servers.card.history_hint">historico das ultimas 2h</span>
            </div>
            <div class="card-body" id="srv-chart-body"><div class="loading" data-i18n="common.loading">carregando...</div></div>
          </div>
        </div>
      </div>
    </div>

    <!-- Attention + events -->
    <div class="grid-2">
      <div class="card">
        <div class="card-header"><h3 data-i18n="overview.attention.title">Hosts com atencao</h3></div>
        <div class="card-body no-pad"><ul class="attn-list" id="attn-list"><li><div class="loading">...</div></li></ul></div>
      </div>
      <div class="card">
        <div class="card-header"><h3 data-i18n="overview.events.title">Ultimos eventos</h3></div>
        <div class="card-body no-pad"><ul class="event-list" id="event-list"><li><div class="loading">...</div></li></ul></div>
      </div>
    </div>
  </div>

  <!-- HOST EDIT MODAL -->
  <div id="host-edit-backdrop" style="display:none;position:fixed;inset:0;background:rgba(0,0,0,.5);z-index:100" onclick="closeHostEdit(event)">
    <div onclick="event.stopPropagation()" style="position:absolute;top:10%;left:50%;transform:translateX(-50%);width:90%;max-width:520px;background:var(--panel);border:1px solid var(--border);border-radius:10px;box-shadow:0 20px 50px rgba(0,0,0,.4)">
      <div class="card-header" style="padding:16px 20px">
        <h3 id="host-edit-title" style="font-size:16px" data-i18n="hosts.edit.title">Editar host</h3>
        <a href="#" onclick="closeHostEdit();return false" style="color:var(--text-dim);text-decoration:none;font-size:18px">&times;</a>
      </div>
      <div class="card-body">
        <div class="form-field"><label data-i18n="hosts.edit.hostname">Hostname</label><input id="host-edit-hostname" disabled></div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px">
          <div class="form-field"><label data-i18n="hosts.edit.ip">IP</label><input id="host-edit-ip" disabled></div>
          <div class="form-field"><label data-i18n="hosts.edit.os">OS (do AD)</label><input id="host-edit-os" disabled></div>
        </div>
        <div class="form-field"><label data-i18n="hosts.edit.class">Classificacao</label>
          <select id="host-edit-class">
            <optgroup data-i18n-label="hosts.edit.group.computers" label="Computadores">
              <option value="server" data-i18n="class.server">Servidor</option>
              <option value="workstation" data-i18n="class.workstation">Estacao Windows</option>
              <option value="raspberry_pi" data-i18n="class.raspberry_pi">Raspberry Pi / SBC</option>
            </optgroup>
            <optgroup data-i18n-label="hosts.edit.group.network" label="Infraestrutura de rede">
              <option value="switch" data-i18n="class.switch">Switch</option>
              <option value="router" data-i18n="class.router">Roteador / Gateway</option>
              <option value="firewall" data-i18n="class.firewall">Firewall</option>
              <option value="access_point" data-i18n="class.access_point">Access Point</option>
              <option value="nas" data-i18n="class.nas">NAS / Storage</option>
            </optgroup>
            <optgroup data-i18n-label="hosts.edit.group.av_iot" label="Audio/Video/IoT">
              <option value="printer" data-i18n="class.printer">Impressora de rede</option>
              <option value="camera" data-i18n="class.camera">Camera IP</option>
              <option value="dvr" data-i18n="class.dvr">DVR / NVR</option>
              <option value="access_control" data-i18n="class.access_control">Controle de acesso</option>
              <option value="voip" data-i18n="class.voip">Telefone IP</option>
              <option value="smartphone" data-i18n="class.smartphone">Smartphone</option>
              <option value="iot" data-i18n="class.iot">IoT / Generico</option>
            </optgroup>
            <optgroup data-i18n-label="hosts.edit.group.other" label="Outros">
              <option value="unknown" data-i18n="class.unknown">Desconhecido</option>
            </optgroup>
          </select>
        </div>
        <div class="form-field"><label data-i18n="hosts.edit.notes">Notas (opcional)</label>
          <textarea id="host-edit-notes" rows="3" style="width:100%;padding:10px;background:var(--panel-2);border:1px solid var(--border);border-radius:6px;color:var(--text);font-size:13px;font-family:inherit;resize:vertical"></textarea>
        </div>
        <div style="display:flex;gap:10px;margin-top:14px">
          <button class="btn-primary" onclick="saveHostEdit()" data-i18n="common.save">Salvar</button>
          <button class="scan-btn" style="background:var(--panel-2);color:var(--text)" onclick="closeHostEdit()" data-i18n="action.cancel">Cancelar</button>
        </div>
        <div class="form-error" id="host-edit-err"></div>
      </div>
    </div>
  </div>

  <!-- MODAL: hosts novos de um scan -->
  <div id="scan-new-backdrop" style="display:none;position:fixed;inset:0;background:rgba(0,0,0,.5);z-index:100" onclick="closeScanNewHosts(event)">
    <div class="card" style="max-width:720px;margin:60px auto 40px;max-height:calc(100vh - 120px);overflow:auto;background:var(--panel)" onclick="event.stopPropagation()">
      <div class="card-header" style="display:flex;justify-content:space-between;align-items:center;padding:14px 18px;border-bottom:1px solid var(--border)">
        <h3 id="scan-new-title" style="font-size:16px" data-i18n="discovery.new_modal.title">Novos hosts descobertos</h3>
        <button onclick="closeScanNewHosts()" style="background:transparent;border:none;color:var(--text-dim);cursor:pointer;font-size:20px;line-height:1;padding:0 4px">&times;</button>
      </div>
      <div class="card-body no-pad">
        <div id="scan-new-meta" style="padding:12px 18px;color:var(--text-dim);font-size:12px;border-bottom:1px solid var(--border)"></div>
        <table class="hosts" id="scan-new-table">
          <thead><tr><th data-i18n="hosts.col.hostname">Hostname</th><th data-i18n="hosts.col.ip">IP</th><th data-i18n="hosts.col.class">Classificacao</th><th data-i18n="common.status_col">Status</th></tr></thead>
          <tbody id="scan-new-tbody"><tr><td colspan="4"><div class="loading" data-i18n="common.loading">Carregando...</div></td></tr></tbody>
        </table>
      </div>
    </div>
  </div>

  <!-- HOSTS -->
  <div class="view" id="view-hosts">
    <div class="page-title"><h1 data-i18n="hosts.title">Hosts descobertos</h1><div class="meta" id="hosts-meta"></div></div>
    <div class="filter-row">
      <input id="hosts-search" data-i18n-placeholder="common.search" placeholder="Buscar hostname ou IP..." oninput="renderHosts()">
      <select id="hosts-class" onchange="renderHosts()">
        <option value="" data-i18n="hosts.filter.class.all">Todas as classificacoes</option>
        <option value="__others__" data-i18n="hosts.filter.class.others">Outros dispositivos (nao srv/est/imp)</option>
        <optgroup data-i18n-label="hosts.class.group.computers" label="Computadores">
          <option value="server" data-i18n="class.server">Servidor</option>
          <option value="workstation" data-i18n="class.workstation">Estacao Windows</option>
          <option value="raspberry_pi" data-i18n="class.raspberry_pi">Raspberry Pi / SBC</option>
        </optgroup>
        <optgroup data-i18n-label="hosts.class.group.network" label="Rede">
          <option value="switch" data-i18n="class.switch">Switch</option>
          <option value="router" data-i18n="class.router">Roteador</option>
          <option value="firewall" data-i18n="class.firewall">Firewall</option>
          <option value="access_point" data-i18n="class.access_point">Access Point</option>
          <option value="nas" data-i18n="class.nas">NAS</option>
        </optgroup>
        <optgroup data-i18n-label="hosts.class.group.av_iot" label="Audio/Video/IoT">
          <option value="printer" data-i18n="class.printer">Impressora</option>
          <option value="camera" data-i18n="class.camera">Camera IP</option>
          <option value="dvr" data-i18n="class.dvr">DVR / NVR</option>
          <option value="access_control" data-i18n="class.access_control">Controle de acesso</option>
          <option value="voip" data-i18n="class.voip">Telefone IP</option>
          <option value="smartphone" data-i18n="class.smartphone">Smartphone</option>
          <option value="iot" data-i18n="class.iot">IoT</option>
        </optgroup>
        <option value="unknown" data-i18n="class.unknown">Desconhecido</option>
      </select>
      <select id="hosts-status" onchange="renderHosts()">
        <option value="" data-i18n="hosts.filter.status.all">Status: todos</option>
        <option value="online" data-i18n="status.online">Online</option>
        <option value="offline" data-i18n="status.offline">Offline</option>
      </select>
    </div>
    <div class="card"><div class="card-body no-pad">
      <table class="hosts">
        <thead id="hosts-thead"></thead>
        <tbody id="hosts-tbody"><tr><td colspan="10"><div class="loading" data-i18n="common.loading">Carregando...</div></td></tr></tbody>
      </table>
    </div></div>
  </div>

  <!-- DISCOVERY -->
  <div class="view" id="view-discovery">
    <div class="page-title"><h1 data-i18n="discovery.title">Descoberta de rede</h1><div class="meta" id="disc-meta"></div></div>
    <div class="scan-box">
      <button class="big-btn" onclick="triggerScan()" id="scan-main-btn"><span>&#x27F3;</span> <span data-i18n="discovery.scan_now">Executar varredura completa agora</span></button>
      <div class="subnet-list" id="disc-subnets"></div>
      <div id="disc-progress" style="margin-top:12px;color:var(--text-mute);font-size:12px"></div>
      <div style="margin-top:14px;padding-top:14px;border-top:1px dashed var(--border);display:flex;flex-direction:column;gap:8px">
        <div style="display:flex;gap:10px;flex-wrap:wrap">
          <button class="scan-btn" onclick="triggerBackfillMac()" id="backfill-btn" style="background:var(--panel-2);color:var(--text);border:1px solid var(--border);padding:8px 14px;border-radius:6px;cursor:pointer;font-size:12px;font-weight:500">
            <span>&#128269;</span> <span data-i18n="discovery.refresh_vendors">Atualizar fabricantes dos hosts</span>
          </button>
          <button class="scan-btn" onclick="refreshOui()" id="oui-refresh-btn" style="background:var(--panel-2);color:var(--text);border:1px solid var(--border);padding:8px 14px;border-radius:6px;cursor:pointer;font-size:12px;font-weight:500">
            <span>&#8681;</span> <span data-i18n="discovery.refresh_oui">Baixar base OUI do IEEE (~4 MB)</span>
          </button>
        </div>
        <div id="backfill-result" style="color:var(--text-mute);font-size:11px;min-height:14px"></div>
        <div id="oui-info" style="color:var(--text-mute);font-size:11px;min-height:14px"></div>
      </div>
    </div>
    <div class="grid-2">
      <div class="card"><div class="card-header"><h3 data-i18n="discovery.history.title">Historico de scans</h3></div>
        <div class="card-body no-pad">
          <table class="hosts"><thead><tr><th data-i18n="common.when">Quando</th><th data-i18n="discovery.history.col.duration">Duracao</th><th data-i18n="discovery.history.col.hosts">Hosts</th><th data-i18n="discovery.history.col.new">Novos</th></tr></thead>
          <tbody id="scan-history"><tr><td colspan="4"><div class="loading">...</div></td></tr></tbody></table>
        </div>
      </div>
      <div class="card"><div class="card-header"><h3 data-i18n="discovery.summary.title">Resumo por classificacao</h3></div>
        <div class="card-body" id="class-summary"><div class="loading">...</div></div>
      </div>
    </div>
  </div>

  <!-- AGENTS -->
  <div class="view" id="view-agents">
    <div class="page-title"><h1 data-i18n="agents.title">Agentes instalados</h1><div class="meta" id="agents-meta"></div></div>
    <div class="install-card">
      <div class="icon">&#128230;</div>
      <div class="text">
        <h4 data-i18n="agents.installer.title">Instalador do agente</h4>
        <p data-i18n="agents.installer.desc">Baixa um ZIP com agent.py + install.bat. Extraia e rode install.bat como administrador. Requer Python 3.11+ na maquina destino.</p>
      </div>
      <div style="margin-left:auto;display:flex;gap:8px;align-items:center;flex-wrap:wrap">
        <a href="/download/agente" id="dl-link" download style="background:var(--brand);color:#fff;border:none;padding:9px 16px;border-radius:7px;font-size:13px;font-weight:600;text-decoration:none;cursor:pointer;display:inline-flex;align-items:center;gap:6px">
          <span>&#11015;</span> <span data-i18n="agents.installer.download">Baixar ZIP</span>
        </a>
        <button class="copy-link" onclick="copyDownload()" data-i18n-title="common.copy_link" title="Copiar link" style="background:var(--panel);border:1px solid var(--border);padding:8px 12px;border-radius:6px;font-family:monospace;font-size:11px;color:var(--text);cursor:pointer" id="dl-url-btn">
          <span>&#128203;</span> <span data-i18n="common.copy_link">Copiar link</span>
        </button>
      </div>
    </div>
    <div class="card"><div class="card-body no-pad">
      <table class="hosts">
        <thead><tr>
          <th data-i18n="hosts.col.hostname">Hostname</th><th data-i18n="hosts.col.ip">IP</th><th data-i18n="common.version">Versao</th><th data-i18n="common.last_checkin">Ultimo checkin</th>
          <th data-i18n="common.cpu">CPU</th><th data-i18n="common.memory">Memoria</th><th data-i18n="common.disk_c">Disco C:</th><th data-i18n="common.uptime">Uptime</th><th data-i18n="common.status_col">Status</th><th data-i18n="common.actions">Acoes</th>
        </tr></thead>
        <tbody id="agents-tbody"><tr><td colspan="10"><div class="loading">...</div></td></tr></tbody>
      </table>
    </div></div>
  </div>

  <!-- (v1.12.7) Modal "agent-detail" removido: clicar em agente navega
       direto pra /host/<hostname>, que tem tudo e nao duplica codigo. -->

  <!-- CREDENTIALS -->
  <div class="view" id="view-credentials">
    <div class="page-title"><h1 data-i18n="creds.title">Credenciais (cofre DPAPI)</h1></div>
    <div class="card" style="margin-bottom:16px"><div class="card-header"><h3 data-i18n="creds.add.title">Adicionar/atualizar credencial</h3></div>
      <div class="card-body">
        <div style="display:grid;grid-template-columns:1fr 1fr 1fr 1fr auto;gap:10px;align-items:end">
          <div class="form-field" style="margin:0"><label data-i18n="common.name">Nome</label><input id="cred-name" data-i18n-placeholder="creds.placeholder.name" placeholder="ad_bind ou wmi_default"></div>
          <div class="form-field" style="margin:0"><label data-i18n="common.type">Tipo</label>
            <select id="cred-kind"><option value="windows" data-i18n="creds.col.type.windows">windows (WMI)</option><option value="ldap" data-i18n="creds.col.type.ldap">ldap (AD bind)</option></select>
          </div>
          <div class="form-field" style="margin:0"><label data-i18n="creds.col.user">Usuario</label><input id="cred-user" data-i18n-placeholder="creds.placeholder.user" placeholder="dominio\suporte"></div>
          <div class="form-field" style="margin:0"><label data-i18n="creds.col.password">Senha</label><input id="cred-pass" type="password"></div>
          <button class="scan-btn" onclick="saveCred()" data-i18n="common.save">Salvar</button>
        </div>
      </div>
    </div>
    <div class="card"><div class="card-body no-pad">
      <table class="hosts"><thead><tr><th data-i18n="common.name">Nome</th><th data-i18n="common.type">Tipo</th><th data-i18n="common.created">Criado</th><th data-i18n="common.actions">Acoes</th></tr></thead>
      <tbody id="cred-tbody"><tr><td colspan="4"><div class="loading">...</div></td></tr></tbody></table>
    </div></div>
  </div>

  <!-- ETIQUETAS -->
  <div class="view" id="view-labels">
    <div class="page-title"><h1 data-i18n="labels.title">Etiquetas</h1><div class="meta" id="labels-meta">0</div></div>

    <div class="card" style="margin-bottom:12px"><div class="card-body">
      <div class="lbl-toolbar">
        <div class="lbl-toolbar-left">
          <label style="font-size:13px;color:var(--text-dim);display:flex;flex-direction:column;gap:4px">
            <span data-i18n="labels.format.label">Formato</span>
            <select id="lbl-fmt" onchange="updateLabelPreview()" style="min-width:260px">
              <option value="compact" data-i18n="labels.format.compact">Compacta vertical 25x40mm (sticker)</option>
              <option value="a4_single" data-i18n="labels.format.a4_single">A4 - 1 etiqueta grande 100x50mm centralizada</option>
              <option value="a4_grid" selected data-i18n="labels.format.a4_grid">A4 grid 3x8 - 24 etiquetas por folha (recomendado p/ corte)</option>
              <option value="zebra_62x29" data-i18n="labels.format.zebra">Zebra termica 62x29mm horizontal</option>
            </select>
          </label>
          <div class="lbl-preview-box">
            <div class="lbl-preview-caption" data-i18n="labels.preview">Previa do formato</div>
            <div id="lbl-fmt-preview" class="lbl-fmt-preview" data-i18n="common.loading">Carregando...</div>
          </div>
        </div>
        <div class="lbl-toolbar-right">
          <!-- Textos destes 2 botoes sao reescritos em updateLabelCounts() porque
               embutem o numero (contagem total / selecionados). -->
          <button id="lbl-btn-all" class="lbl-btn lbl-btn-primary" onclick="labelsGenAll()"></button>
          <button id="lbl-btn-selected" class="lbl-btn lbl-btn-secondary" onclick="labelsGenSelected()"></button>
          <div style="font-size:11px;color:var(--text-dim);margin-top:4px" data-i18n="labels.hint.print">
            Abre pagina printavel - use Ctrl+P
          </div>
        </div>
      </div>
    </div></div>

    <div class="filter-row">
      <input id="lbl-search" data-i18n-placeholder="common.search" placeholder="Buscar hostname ou IP..." oninput="renderLabelsList()">
      <select id="lbl-class" onchange="renderLabelsList()">
        <option value="" data-i18n="hosts.filter.class.all">Todas as classificacoes</option>
        <option value="server" data-i18n="class.server">Servidor</option>
        <option value="workstation" data-i18n="class.workstation">Estacao Windows</option>
        <option value="raspberry_pi" data-i18n="class.raspberry_pi">Raspberry Pi / SBC</option>
        <option value="switch" data-i18n="class.switch">Switch</option>
        <option value="router" data-i18n="class.router">Roteador</option>
        <option value="firewall" data-i18n="class.firewall">Firewall</option>
        <option value="access_point" data-i18n="class.access_point">Access Point</option>
        <option value="nas" data-i18n="class.nas">NAS</option>
        <option value="printer" data-i18n="class.printer">Impressora</option>
        <option value="camera" data-i18n="class.camera">Camera IP</option>
        <option value="dvr" data-i18n="class.dvr">DVR / NVR</option>
        <option value="access_control" data-i18n="class.access_control">Controle de acesso</option>
        <option value="voip" data-i18n="class.voip">Telefone IP</option>
        <option value="smartphone" data-i18n="class.smartphone">Smartphone</option>
        <option value="iot" data-i18n="class.iot">IoT</option>
        <option value="unknown" data-i18n="class.unknown">Desconhecido</option>
      </select>
      <select id="lbl-status" onchange="renderLabelsList()">
        <option value="" data-i18n="hosts.filter.status.all">Status: todos</option>
        <option value="online" data-i18n="status.online">Online</option>
        <option value="offline" data-i18n="status.offline">Offline</option>
      </select>
      <button class="lbl-btn lbl-btn-secondary" onclick="labelsSelectVisible(true)" data-i18n="labels.btn.sel_visible">Marcar visiveis</button>
      <button class="lbl-btn lbl-btn-secondary" onclick="labelsSelectVisible(false)" data-i18n="labels.btn.desel_visible">Desmarcar visiveis</button>
    </div>

    <div class="card"><div class="card-body no-pad">
      <table class="hosts">
        <thead><tr>
          <th style="width:36px;text-align:center"><input type="checkbox" id="lbl-sel-all" onclick="toggleAllLabelsSelected(this.checked)" data-i18n-title="labels.col.select_all.tooltip" title="Marca/desmarca todos filtrados"></th>
          <th data-i18n="hosts.col.hostname">Hostname</th>
          <th data-i18n="hosts.col.ip">IP</th>
          <th data-i18n="hosts.col.class">Classificacao</th>
          <th data-i18n="common.status_col">Status</th>
        </tr></thead>
        <tbody id="labels-tbody"><tr><td colspan="5"><div class="loading" data-i18n="common.loading">Carregando...</div></td></tr></tbody>
      </table>
    </div></div>
  </div>

  <!-- CONFIG -->
  <div class="view" id="view-config">
    <div class="page-title"><h1 data-i18n="config.title">Configuracoes</h1></div>
    <div class="card"><div class="card-body" id="config-body"><div class="loading">...</div></div></div>
  </div>

</div>

<div class="statusbar">
  <div class="seg"><div class="dot"></div><span data-i18n="statusbar.online">FMS online</span></div>
  <div class="seg" id="sb-host">servidor:9100</div>
  <div class="seg" id="sb-db">fms.db</div>
  <div class="seg" id="sb-uptime">uptime --</div>
  <div class="seg right">Fms247 v__VERSION__</div>
</div>

<script>
// ---------------- Theme ----------------
const savedTheme = localStorage.getItem('fms-theme') || 'dark';
document.documentElement.setAttribute('data-theme', savedTheme);
function toggleTheme(){
  const cur = document.documentElement.getAttribute('data-theme');
  const nx = cur === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', nx);
  localStorage.setItem('fms-theme', nx);
}

// ---------------- View switching ----------------
document.querySelectorAll('.tab').forEach(t => t.addEventListener('click', () => {
  document.querySelectorAll('.tab').forEach(x=>x.classList.remove('active'));
  document.querySelectorAll('.view').forEach(x=>x.classList.remove('active'));
  t.classList.add('active');
  const v = t.dataset.view;
  document.getElementById('view-'+v).classList.add('active');
  loadView(v);
  window.scrollTo(0,0);
}));

// ---------------- Initial ----------------
// ================================================================
// i18n (idiomas) - injetado pelo backend via __LANG__ / __I18N_JSON__
// ================================================================
const LANG = "__LANG__";
const I18N = __I18N_JSON__;

// Traducao de uma chave. Fallback: a propria chave (fica visivel se
// esquecermos de cadastrar alguma).
function t(key, params){
  let s = I18N[key] || key;
  if(params){
    for(const k in params){
      s = s.replace('{'+k+'}', params[k]);
    }
  }
  return s;
}

// Troca idioma - TRIPLA REDUNDANCIA (v1.1.7+):
//   1. Query param ?lang=XX na URL do reload (o server le e renderiza certo
//      imediatamente, sem depender de cookie)
//   2. document.cookie (persiste entre navegacoes depois do reload)
//   3. localStorage (sobrevive mesmo se o cookie for limpo)
// E na proxima pagina o onload sincroniza os 3. Se 1 falhar, 2 pega; se
// 2 falhar, 3 ainda funciona via redirect com ?lang=.
function setLang(newLang){
  try { localStorage.setItem('fms_lang', newLang); } catch(e){}
  document.cookie = 'fms_lang=' + encodeURIComponent(newLang) +
                    '; max-age=31536000; path=/; samesite=lax';
  // Usa ?lang=XX na URL do reload: o backend tem prioridade pra isso e
  // tambem seta o cookie pela sua propria resposta - dupla garantia.
  const url = new URL(location.href);
  url.searchParams.set('lang', newLang);
  location.replace(url.toString());
}

// Sincronizacao inicial: ao carregar a pagina, se o localStorage tem
// um idioma salvo diferente do que o server renderizou, forca reload com
// ?lang=. Faz isso UMA vez so pra evitar loop.
(function syncLangOnLoad(){
  try {
    const saved = localStorage.getItem('fms_lang');
    if(!saved || saved === LANG) return;
    const url = new URL(location.href);
    if(url.searchParams.get('lang') === saved) return;  // ja estava tentando
    url.searchParams.set('lang', saved);
    location.replace(url.toString());
  } catch(e){}
})();

// Aplica traducoes nos elementos com data-i18n no HTML. Suporta 3 atributos:
//   data-i18n="chave"             -> textContent do elemento
//   data-i18n-placeholder="chave" -> attribute placeholder (input/select)
//   data-i18n-title="chave"       -> attribute title (tooltip)
// Rodada no DOMContentLoaded (estatica) e tambem invocavel manualmente
// apos qualquer renderizacao que injete novos [data-i18n*] no DOM.
function applyStaticI18n(root){
  const scope = root || document;
  scope.querySelectorAll('[data-i18n]').forEach(el => {
    const key = el.getAttribute('data-i18n');
    const txt = t(key);
    if(txt && txt !== key) el.textContent = txt;
  });
  scope.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
    const key = el.getAttribute('data-i18n-placeholder');
    const txt = t(key);
    if(txt && txt !== key) el.setAttribute('placeholder', txt);
  });
  scope.querySelectorAll('[data-i18n-title]').forEach(el => {
    const key = el.getAttribute('data-i18n-title');
    const txt = t(key);
    if(txt && txt !== key) el.setAttribute('title', txt);
  });
  // optgroup usa atributo "label", nao textContent
  scope.querySelectorAll('[data-i18n-label]').forEach(el => {
    const key = el.getAttribute('data-i18n-label');
    const txt = t(key);
    if(txt && txt !== key) el.setAttribute('label', txt);
  });
  // Seletor de idioma reflete o idioma atual
  const sel = document.getElementById('lang-select');
  if(sel) sel.value = LANG;
}
// Roda assim que o DOM for parseado (antes do onload dos cards dinamicos)
document.addEventListener('DOMContentLoaded', () => {
  applyStaticI18n();
  // O botao de rodizio tem span dinamico (nao data-i18n) - atualiza aqui
  // pra nao ficar vazio ate o primeiro clique.
  if(typeof updateRotateBtn === 'function'){ updateRotateBtn(); }
});

const USERNAME = "__USERNAME__";
const ROLE = "__ROLE__";
document.getElementById('avatar').textContent = (USERNAME[0] || '?').toUpperCase();
document.getElementById('sb-host').textContent = location.host;

// ---------------- API ----------------
async function api(path, opts){
  opts = opts || {};
  opts.credentials = 'same-origin';
  if (opts.body && typeof opts.body === 'object'){
    opts.headers = Object.assign({'Content-Type':'application/json'}, opts.headers||{});
    opts.body = JSON.stringify(opts.body);
  }
  let r = await fetch(path, opts);
  // 401 transitorio: tenta UMA vez de novo apos 500ms antes de mandar
  // o user pra tela de login. Evita que um unico request com falha
  // temporaria (lock de DB momentaneo, timeout de rede) force logout.
  if (r.status === 401){
    console.warn('401 em '+path+' - tentando novamente em 500ms');
    await new Promise(res => setTimeout(res, 500));
    r = await fetch(path, opts);
    if (r.status === 401){
      console.warn('Ainda 401 apos retry - redirecionando para login');
      location.href = '/login';
      return;
    }
    console.log('Retry 401 recuperou - continuando');
  }
  if (!r.ok){ throw new Error('API '+path+' => '+r.status); }
  return r.json();
}

async function logout(){ await api('/api/auth/logout', {method:'POST'}); location.href='/login'; }

async function triggerScan(){
  try { const r = await api('/api/discovery/scan', {method:'POST'}); if(r && r.message) alert(r.message); }
  catch(e){ alert(e.message); }
}

async function refreshOui(){
  const btn = document.getElementById('oui-refresh-btn');
  const out = document.getElementById('oui-info');
  if(btn){ btn.disabled = true; btn.innerHTML = '&#9203; ' + t('discovery.oui.downloading.btn'); }
  if(out){ out.textContent = t('discovery.oui.downloading.msg'); }
  try {
    const r = await api('/api/discovery/oui_refresh', {method:'POST'});
    if(out){
      if(r.ok){
        out.innerHTML = `<span style="color:var(--ok)">&#10003; ${t('discovery.oui.info.downloaded', {count: r.entries, ago: '(' + (r.bytes/1024/1024).toFixed(1) + ' MB)'})}</span>`;
      } else {
        out.innerHTML = `<span style="color:var(--err)">${t('common.error')}: ${escapeHtml(r.error)}</span>`;
      }
    }
  } catch(e){
    if(out){ out.innerHTML = `<span style="color:var(--err)">${t('common.error')}: ${escapeHtml(e.message)}</span>`; }
  } finally {
    if(btn){ btn.disabled = false; btn.innerHTML = '&#8681; ' + t('discovery.refresh_oui'); }
  }
}

async function showOuiInfo(){
  try {
    const info = await api('/api/discovery/oui_info');
    const el = document.getElementById('oui-info');
    if(!el) return;
    if(info.present){
      const age = Math.floor((info.age_sec||0)/3600);
      el.innerHTML = t('discovery.oui.info.downloaded',
        {count: '<b>'+info.entries+'</b>', ago: age+'h · ' + ((info.size_bytes||0)/1024/1024).toFixed(1)+' MB'});
    } else {
      el.innerHTML = `<span style="color:var(--warn)">${t('discovery.oui.not_downloaded')}</span>`;
    }
  } catch(e){}
}

async function triggerBackfillMac(){
  const btn = document.getElementById('backfill-btn');
  const out = document.getElementById('backfill-result');
  if(btn){ btn.disabled = true; btn.innerHTML = '&#9203; ' + t('discovery.mac.resolving'); }
  if(out){ out.textContent = t('discovery.mac.hint.wait'); }
  try {
    const r = await api('/api/discovery/backfill_mac', {method:'POST'});
    if(out){
      out.innerHTML = `<span style="color:var(--ok)">&#10003; ${r.resolved} / ${r.scanned}</span>` +
        (r.resolved > 0 ? t('discovery.mac.hint.recharge') : '');
    }
    // Recarrega resumo por classificacao (hosts unknown podem ter virado outra coisa)
    loadDiscovery();
  } catch(e){
    if(out){ out.innerHTML = `<span style="color:var(--err)">${t('common.error')}: ${escapeHtml(e.message)}</span>`; }
  } finally {
    if(btn){ btn.disabled = false; btn.innerHTML = '&#128269; ' + t('discovery.refresh_vendors'); }
  }
}

// ---------------- Views ----------------
async function loadView(v){
  if(v==='overview') return loadOverview();
  if(v==='hosts')    return loadHosts();
  if(v==='discovery')return loadDiscovery();
  if(v==='agents')   return loadAgents();
  if(v==='credentials') return loadCredentials();
  if(v==='labels')   return initLabelsTab();
  if(v==='config')   return loadConfig();
}

// ---------------- Overview ----------------
function navToTab(viewName){
  const tab = document.querySelector(`.tab[data-view="${viewName}"]`);
  if(tab) tab.click();
}
function navToHostsFiltered(cls, status){
  navToTab('hosts');
  setTimeout(() => {
    if(cls) document.getElementById('hosts-class').value = cls;
    if(status) document.getElementById('hosts-status').value = status;
    renderHosts();
  }, 50);
}

async function loadOverview(){
  try {
    const o = await api('/api/overview');
    document.getElementById('overview-meta').innerHTML =
      '<span class="dot">&bull;</span> ' + t('overview.meta', {
        total: o.hosts_total, online: o.hosts_online, agents: o.agents_active
      });
    const kpis = [
      {label:t('kpi.total'), value:o.hosts_total, sub:o.servers+' srv &middot; '+o.workstations+' ws &middot; '+(o.printers||0)+' pr &middot; '+(o.others||0)+' +', onclick:"navToTab('hosts')"},
      {label:t('kpi.online'), value:o.hosts_online+'/'+o.hosts_total, sub:o.hosts_offline+' '+t('status.offline'), onclick:"navToHostsFiltered('', 'online')"},
      {label:t('kpi.attention'), value:o.attention.length, sub:t('kpi.attention.sub'), cls:o.attention.length>0?'warn':'', onclick:"document.querySelector('.attn-list').scrollIntoView({behavior:'smooth',block:'center'})"},
      {label:t('kpi.agents_active'), value:o.agents_active, sub:'', onclick:"navToTab('agents')"},
      {label:t('kpi.servers'), value:o.servers, sub:'', onclick:"navToHostsFiltered('server','')"},
      {label:t('kpi.workstations'), value:o.workstations, sub:'', onclick:"navToHostsFiltered('workstation','')"},
      {label:t('kpi.printers'), value:o.printers||0, sub:'', onclick:"navToHostsFiltered('printer','')"},
      {label:t('kpi.others'), value:o.others||0, sub:'', onclick:"navToHostsFiltered('__others__','')"},
    ];
    document.getElementById('kpi-row').innerHTML = kpis.map(k =>
      `<div class="kpi ${k.cls||''}" style="cursor:pointer" onclick="${k.onclick}" title="${t('overview.kpi.click_tip')}"><div class="label">${k.label}</div><div class="value">${k.value}</div><div class="sub">${k.sub}</div></div>`
    ).join('');
    // Cada item do card de atenção leva pra página do host ao clicar.
    // goHost(event, url) suporta Ctrl+Click pra nova aba.
    // IMPORTANTE: atributo HTML com aspas SIMPLES + JSON.stringify com aspas
    // duplas. O contrario (atributo "..." + JSON.stringify "...") quebra o
    // parse HTML e os <li> nem sao renderizados. Bug v1.12.8-9, fix v1.12.10.
    const attn = o.attention.length ? o.attention.map(a => {
      const href = '/host/' + encodeURIComponent(a.hostname);
      return `<li style="cursor:pointer" onclick='goHost(event, ${JSON.stringify(href)})' title="${t('overview.row.click_tip', {host: escapeHtml(a.hostname)})}">
         <div class="host">${escapeHtml(a.hostname)} <span class="sub">${escapeHtml(a.ip||'')}</span></div>
         <span class="reason">${escapeHtml(a.reasons.join(' + '))}</span>
         <span class="status-chip warn">WARN</span></li>`;
    }).join('') : '<li><div class="empty">' + t('overview.attention.empty') + '</div></li>';
    document.getElementById('attn-list').innerHTML = attn;
    // Idem para "Ultimos eventos": clicar em evento abre a pagina do host
    const events = o.last_events.length ? o.last_events.map(e => {
      const href = '/host/' + encodeURIComponent(e.hostname);
      return `<li style="cursor:pointer" onclick='goHost(event, ${JSON.stringify(href)})' title="${t('overview.row.click_tip', {host: escapeHtml(e.hostname)})}">
         <span class="ev-time">${fmtTime(e.ts)}</span>
         <span class="ev-sev ${e.severity||'info'}">${(e.severity||'info').toUpperCase()}</span>
         <span class="ev-msg">${escapeHtml(e.message||'')}</span>
         <span class="ev-host">${escapeHtml(e.hostname)}</span></li>`;
    }).join('') : '<li><div class="empty">' + t('overview.events.empty') + '</div></li>';
    document.getElementById('event-list').innerHTML = events;
    // Carrega servidor local rich card em paralelo
    loadServersOverview();
  } catch(e){ console.error(e); }
}

// ---------------- servidor local rich card + mini-charts ----------------
function fmtGB(bytes){
  if(bytes === undefined || bytes === null) return '-';
  return (bytes/1024/1024/1024).toFixed(1) + ' GB';
}
function barFillCls(pct){
  if(pct >= 90) return 'crit';
  if(pct >= 80) return 'warn';
  return '';
}
function buildChartSVG(hist, color, title){
  if(!hist || !hist.length){
    return `<div style="height:70px;display:flex;align-items:center;justify-content:center;color:var(--text-mute);font-size:12px">Sem dados de ${title} ainda</div>`;
  }
  const W = 300, H = 70;
  const vals = hist.map(h => h.value);
  const max = 100;  // fixo 0-100% pra ambos
  const n = vals.length;
  const pts = vals.map((v,i) => {
    const x = (i/(n-1||1))*W;
    const y = H - (v/max)*H;
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  });
  const linePath = 'M' + pts.join(' L');
  const areaPath = `M0,${H} L${pts.join(' L')} L${W},${H} Z`;
  const peak = Math.max(...vals).toFixed(0);
  const first = hist[0].ts ? fmtTime(hist[0].ts) : '';
  const last = hist[hist.length-1].ts ? fmtTime(hist[hist.length-1].ts) : '';
  // tempos intermediarios aproximados
  const mid1 = hist[Math.floor(n*0.25)]?.ts ? fmtTime(hist[Math.floor(n*0.25)].ts) : '';
  const mid2 = hist[Math.floor(n*0.5)]?.ts ? fmtTime(hist[Math.floor(n*0.5)].ts) : '';
  const mid3 = hist[Math.floor(n*0.75)]?.ts ? fmtTime(hist[Math.floor(n*0.75)].ts) : '';
  const gid = 'grad-' + Math.random().toString(36).substr(2,6);
  return `
    <div class="mini-chart">
      <svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">
        <defs><linearGradient id="${gid}" x1="0" x2="0" y1="0" y2="1">
          <stop offset="0" stop-color="${color}" stop-opacity="0.5"/>
          <stop offset="1" stop-color="${color}" stop-opacity="0"/>
        </linearGradient></defs>
        <path d="${areaPath}" fill="url(#${gid})"/>
        <path d="${linePath}" fill="none" stroke="${color}" stroke-width="1.75"/>
      </svg>
    </div>
    <div class="chart-axis">
      <span>${first}</span><span>${mid1}</span><span>${mid2}</span><span>${mid3}</span><span>agora</span>
    </div>
    <div style="margin-top:4px;font-size:11px;color:var(--text-mute)">pico ${peak}%</div>
  `;
}

// ---------------- Servidores: tabs + rodizio automatico ----------------
let _serversCache = [];
let _currentServerIdx = 0;
let _rotateTimer = null;
let _rotateOn = true;  // comeca rodando
const ROTATE_INTERVAL_MS = 15000;

function renderServerTabs(){
  const container = document.getElementById('servers-tabs');
  if(!_serversCache.length){
    container.innerHTML = '<div class="empty" style="padding:4px 12px;font-size:12px">' + t('servers.empty') + '</div>';
    return;
  }
  const noAgentTip = t('servers.tooltip.no_agent');
  container.innerHTML = _serversCache.map((s, i) => {
    const active = i === _currentServerIdx;
    const dotColor = s.status === 'online' ? 'var(--ok)' : (s.status === 'offline' ? 'var(--crit)' : 'var(--text-mute)');
    const hasAgent = s.agent_present ? '' : ` <span style="color:var(--warn);font-size:10px;margin-left:4px" title="${noAgentTip}">!</span>`;
    return `<a onclick="selectServer(${i}, true)" style="padding:8px 14px;border-radius:6px;cursor:pointer;color:${active?'#fff':'var(--text-dim)'};background:${active?'var(--brand)':'transparent'};font-weight:600;font-size:12px;letter-spacing:.2px;white-space:nowrap;display:flex;align-items:center;gap:6px">
      <span style="width:7px;height:7px;border-radius:50%;background:${dotColor}"></span>${s.hostname}${hasAgent}
    </a>`;
  }).join('');
}

function pauseRotate(){
  if(_rotateOn){
    _rotateOn = false;
    if(_rotateTimer){ clearInterval(_rotateTimer); _rotateTimer = null; }
    updateRotateBtn();
  }
}

// Animacao de slide entre servidores. `direction`: 'next' (vem da direita, sai pra esquerda)
// ou 'prev' (vem da esquerda, sai pra direita). Sem animacao se slide/container nao existe.
let _animating = false;
async function _slideToServer(idx, direction){
  if(_animating || idx < 0 || idx >= _serversCache.length || idx === _currentServerIdx) {
    if(idx !== _currentServerIdx && !_animating){
      // caso de apenas 1 server, sem animacao
      _currentServerIdx = idx;
      renderServerTabs();
      renderSelectedServer();
    }
    return;
  }
  const slide = document.getElementById('srv-slide');
  if(!slide){
    _currentServerIdx = idx;
    renderServerTabs();
    renderSelectedServer();
    return;
  }
  _animating = true;
  const txOut = direction === 'next' ? '-40px' : '40px';
  const txIn  = direction === 'next' ? '40px'  : '-40px';
  slide.style.transition = 'transform .2s ease-out, opacity .2s ease-out';
  slide.style.transform = `translateX(${txOut})`;
  slide.style.opacity = '0';
  await new Promise(r => setTimeout(r, 200));
  _currentServerIdx = idx;
  renderServerTabs();
  renderSelectedServer();
  slide.style.transition = 'none';
  slide.style.transform = `translateX(${txIn})`;
  await new Promise(r => setTimeout(r, 20));
  slide.style.transition = 'transform .25s ease-out, opacity .25s ease-out';
  slide.style.transform = 'translateX(0)';
  slide.style.opacity = '1';
  setTimeout(() => { _animating = false; }, 250);
}

function selectServer(idx, userClicked){
  if(idx < 0 || idx >= _serversCache.length || idx === _currentServerIdx) return;
  if(userClicked) pauseRotate();
  const dir = idx > _currentServerIdx ? 'next' : 'prev';
  _slideToServer(idx, dir);
}

function prevServer(){
  if(_serversCache.length < 2) return;
  pauseRotate();
  const next = _currentServerIdx > 0 ? _currentServerIdx - 1 : _serversCache.length - 1;
  _slideToServer(next, 'prev');
}
function nextServer(){
  if(_serversCache.length < 2) return;
  pauseRotate();
  const next = (_currentServerIdx + 1) % _serversCache.length;
  _slideToServer(next, 'next');
}

function rotateNext(){
  if(_serversCache.length < 2) return;
  const next = (_currentServerIdx + 1) % _serversCache.length;
  _slideToServer(next, 'next');
}

function toggleAutoRotate(){
  _rotateOn = !_rotateOn;
  if(_rotateOn){
    if(_rotateTimer) clearInterval(_rotateTimer);
    _rotateTimer = setInterval(rotateNext, ROTATE_INTERVAL_MS);
  } else {
    if(_rotateTimer){ clearInterval(_rotateTimer); _rotateTimer = null; }
  }
  updateRotateBtn();
}

function updateRotateBtn(){
  const el = document.getElementById('rotate-btn-label');
  if(!el) return;
  if(_rotateOn){
    el.innerHTML = '&#9208; ' + t('servers.rotate.pause');
    el.parentElement.style.color = 'var(--brand-glow)';
    el.parentElement.title = t('servers.rotate.pause.title');
  } else {
    el.innerHTML = '&#9654; ' + t('servers.rotate.play');
    el.parentElement.style.color = 'var(--text-dim)';
    el.parentElement.title = t('servers.rotate.play.title');
  }
}

function renderSelectedServer(){
  const s = _serversCache[_currentServerIdx];
  if(!s) return;
  document.getElementById('srv-card-title').innerHTML = t('servers.card.title.live', {host: s.hostname});
  document.getElementById('srv-chart-title').innerHTML = t('servers.chart.title.2h', {host: s.hostname});
  const body = document.getElementById('srv-body');
  const chartBody = document.getElementById('srv-chart-body');

  if(!s.agent_present){
    body.innerHTML = `<div class="empty" style="padding:30px">
      <b>${t('servers.no_agent.title', {host: s.hostname})}</b><br>
      <span style="font-size:11px;color:var(--text-mute);display:block;margin-top:8px">${t('servers.no_agent.hint')}</span>
      <code style="display:inline-block;margin-top:6px;padding:6px 10px;background:var(--panel-2);border:1px solid var(--border);border-radius:4px;font-size:11px">${location.origin}/download/agente</code>
    </div>`;
    chartBody.innerHTML = `<div class="empty" style="padding:30px">${t('servers.no_agent.empty_chart')}</div>`;
    return;
  }
  const m = s.latest || {};
  const cpuPct = m.cpu_pct, memPct = m.mem_pct, uptime = m.uptime_sec;
  const memUsed = m.mem_used_bytes, memTotal = m.mem_total_bytes;
  const cpuLive = t('servers.gauge.cpu.live');
  const cpuNoData = t('servers.gauge.cpu.no_data');
  const localeTag = (LANG === 'pt' ? 'pt-BR' : (LANG === 'es' ? 'es-ES' : 'en-US'));
  let html = '<div class="srv-metrics">';
  html += `<div class="gauge"><div class="label">${t('servers.gauge.cpu')}</div>
    <div class="big">${cpuPct !== undefined ? Math.round(cpuPct)+'<span class="unit">%</span>' : '&mdash;'}</div>
    <div class="sub">${cpuPct !== undefined ? cpuLive : cpuNoData}</div>
    <div class="bar"><div class="fill ${barFillCls(cpuPct||0)}" style="width:${cpuPct||0}%"></div></div></div>`;
  html += `<div class="gauge"><div class="label">${t('servers.gauge.memory')}</div>
    <div class="big">${memPct !== undefined ? Math.round(memPct)+'<span class="unit">%</span>' : '&mdash;'}</div>
    <div class="sub">${memUsed ? (memUsed/1024/1024/1024).toFixed(1)+' / '+(memTotal/1024/1024/1024).toFixed(1)+' GB' : ''}</div>
    <div class="bar"><div class="fill ${barFillCls(memPct||0)}" style="width:${memPct||0}%"></div></div></div>`;
  html += `<div class="gauge"><div class="label">${t('servers.gauge.uptime')}</div>
    <div class="big">${uptime ? Math.floor(uptime/86400)+'<span class="unit">d</span>' : '&mdash;'}</div>
    <div class="sub">${uptime ? t('servers.gauge.uptime.since', {date: new Date(Date.now()-uptime*1000).toLocaleDateString(localeTag)}) : ''}</div>
    <div class="bar"><div class="fill" style="width:100%"></div></div></div>`;
  html += '</div>';
  if(s.volumes && s.volumes.length){
    html += `<div style="margin-top:6px;margin-bottom:8px;font-size:12px;font-weight:600;color:var(--text)">${t('servers.volumes')}</div>`;
    html += '<div class="disks">';
    s.volumes.forEach(v => {
      const pct = v.pct !== null && v.pct !== undefined ? v.pct : 0;
      const text = v.total_bytes
        ? `${Math.round(pct)}% &middot; ${fmtGB(v.total_bytes - v.free_bytes)} / ${fmtGB(v.total_bytes)}`
        : `${Math.round(pct)}%`;
      html += `<div class="disk-row">
        <span class="disk-name">${v.name}</span>
        <div class="disk-bar"><div class="fill ${barFillCls(pct)}" style="width:${pct}%"></div></div>
        <div class="disk-text">${text}</div></div>`;
    });
    html += '</div>';
  }
  body.innerHTML = html;
  const brandLight = getComputedStyle(document.documentElement).getPropertyValue('--brand-light').trim() || '#4A8F73';
  const brandAccent = '#6FAA8B';
  let cHtml = `<div style="font-size:12px;font-weight:600;margin-bottom:4px;color:var(--text)">${t('servers.gauge.cpu')}</div>`;
  cHtml += buildChartSVG(s.cpu_history, brandLight, 'CPU');
  cHtml += `<div style="font-size:12px;font-weight:600;margin:14px 0 4px;color:var(--text)">${t('servers.gauge.memory')}</div>`;
  cHtml += buildChartSVG(s.mem_history, brandAccent, 'memoria');
  chartBody.innerHTML = cHtml;
}

async function loadServersOverview(){
  try {
    const r = await api('/api/servers/overview');
    _serversCache = r.servers || [];
    if(_currentServerIdx >= _serversCache.length) _currentServerIdx = 0;
    // Mostra/esconde a section inteira (tabbar + 2 cards). Sem servidor
    // classificado, nao faz sentido ocupar espaco com 2 cards vazios.
    const section = document.getElementById('servers-section');
    if(section){
      section.style.display = _serversCache.length > 0 ? '' : 'none';
    }
    // Se nao tem servidor, para o rodizio automatico (se estava ligado) e sai
    if(_serversCache.length === 0){
      if(_rotateTimer){ clearInterval(_rotateTimer); _rotateTimer = null; }
      return;
    }
    renderServerTabs();
    renderSelectedServer();
    // liga rodizio se ainda nao iniciou e tem mais de 1 servidor
    if(_rotateOn && !_rotateTimer && _serversCache.length > 1){
      _rotateTimer = setInterval(rotateNext, ROTATE_INTERVAL_MS);
    }
    updateRotateBtn();
  } catch(e){ console.error(e); }
}

// ---------------- Hosts ----------------
// ---------------- Classification catalog (central) ----------------
// Mantem em sync com scanner.py CLASSIFICATION_HINTS / NETWORK_DEVICE_CLASSES.
// CLASSES: label vem do i18n (t('class.*')), chip/icon sao fixos.
// group so e' usado pra exibicao - pega do i18n tambem.
const CLASSES = {
  server:       {chip:'srv', icon:'&#128421;', i18n:'class.server'},
  workstation:  {chip:'wks', icon:'&#128187;', i18n:'class.workstation'},
  raspberry_pi: {chip:'rpi', icon:'&#127827;', i18n:'class.raspberry_pi'},
  switch:       {chip:'swt', icon:'&#128268;', i18n:'class.switch'},
  router:       {chip:'rtr', icon:'&#128225;', i18n:'class.router'},
  firewall:     {chip:'fwl', icon:'&#128737;', i18n:'class.firewall'},
  access_point: {chip:'ap',  icon:'&#128246;', i18n:'class.access_point'},
  nas:          {chip:'nas', icon:'&#128190;', i18n:'class.nas'},
  printer:      {chip:'prn', icon:'&#128424;', i18n:'class.printer'},
  camera:       {chip:'cam', icon:'&#128247;', i18n:'class.camera'},
  dvr:          {chip:'dvr', icon:'&#128252;', i18n:'class.dvr'},
  access_control:{chip:'acc', icon:'&#129706;', i18n:'class.access_control'},
  voip:         {chip:'voi', icon:'&#9742;',   i18n:'class.voip'},
  smartphone:   {chip:'sma', icon:'&#128241;', i18n:'class.smartphone'},
  iot:          {chip:'iot', icon:'&#128295;', i18n:'class.iot'},
  unknown:      {chip:'',    icon:'?',         i18n:'class.unknown'},
};
function classMeta(key){
  const base = CLASSES[key] || CLASSES.unknown;
  // label traduzido a cada chamada (barato - e' so lookup no dict)
  return Object.assign({label: t(base.i18n)}, base);
}

let _hostsCache = [];

// ---------------- Sort state ----------------
// Colunas da tabela de hosts, cada uma com uma funcao de extracao do valor
// pra ordenar. Ordem IGUAL ao HTML renderizado em renderHostsThead.
// Labels via i18n_key (lookup feito a cada render pra pegar idioma corrente)
const HOSTS_COLUMNS = [
  {key:'hostname',       i18n_key:'hosts.col.hostname', sortable:true,  get: h => (h.hostname||'').toLowerCase()},
  {key:'ip',             i18n_key:'hosts.col.ip',       sortable:true,  get: h => _ipSortKey(h.ip)},
  {key:'classification', i18n_key:'hosts.col.class',    sortable:true,  get: h => classMeta(h.classification).label.toLowerCase()},
  {key:'mac_vendor',     i18n_key:'hosts.col.vendor',   sortable:true,  get: h => (h.mac_vendor||'').toLowerCase()},
  {key:'os',             i18n_key:'hosts.col.os',       sortable:true,  get: h => (h.os||'').toLowerCase()},
  {key:'ou',             i18n_key:'hosts.col.ou',       sortable:true,  get: h => (h.ou||'').toLowerCase()},
  {key:'status',         i18n_key:'common.status_col',  sortable:true,  get: h => h.status||''},
  {key:'agente',         i18n_key:'hosts.col.agent',    sortable:true,  get: h => h.agent_version||'~'},  // ~ pra NULL ir no fim
  {key:'last_seen',      i18n_key:'common.last_seen',   sortable:true,  get: h => h.last_seen||''},
  {key:'actions',        i18n_key:null,                 sortable:false, get: h => '', width:40},
];
let _sortBy = 'hostname';
let _sortDir = 'asc';  // 'asc' | 'desc'

// Ordena IP transformando "192.168.2.9" em [192,168,2,9] pra sort numerico.
// Com string plain, 192.168.2.10 viria ANTES de 192.168.2.9 (bug classico).
function _ipSortKey(ip){
  if(!ip) return [999,999,999,999];
  const parts = ip.split('.').map(p => parseInt(p,10));
  if(parts.length !== 4 || parts.some(isNaN)) return [999,999,999,999];
  return parts;
}
function _compare(a, b){
  if(Array.isArray(a) && Array.isArray(b)){
    for(let i=0;i<Math.max(a.length,b.length);i++){
      const av = a[i]||0, bv = b[i]||0;
      if(av !== bv) return av < bv ? -1 : 1;
    }
    return 0;
  }
  if(a === b) return 0;
  return a < b ? -1 : 1;
}

function renderHostsThead(){
  const thead = document.getElementById('hosts-thead');
  if(!thead) return;
  thead.innerHTML = '<tr>' + HOSTS_COLUMNS.map(col => {
    const label = col.i18n_key ? t(col.i18n_key) : '';
    if(!col.sortable){
      return `<th${col.width?' style="width:'+col.width+'px"':''}>${label}</th>`;
    }
    const active = col.key === _sortBy;
    const ind = active ? (_sortDir === 'asc' ? '&#9650;' : '&#9660;') : '&#8597;';
    return `<th class="sortable${active?' active':''}" onclick="sortHostsBy('${col.key}')">${label}<span class="sort-ind">${ind}</span></th>`;
  }).join('') + '</tr>';
}

function sortHostsBy(key){
  const col = HOSTS_COLUMNS.find(c => c.key === key);
  if(!col || !col.sortable) return;
  if(_sortBy === key){
    _sortDir = (_sortDir === 'asc') ? 'desc' : 'asc';
  } else {
    _sortBy = key;
    _sortDir = 'asc';
  }
  renderHostsThead();
  renderHosts();
}

async function loadHosts(){
  try {
    _hostsCache = await api('/api/hosts');
    document.getElementById('hosts-meta').textContent = t('hosts.meta', {n: _hostsCache.length});
    renderHostsThead();
    renderHosts();
  } catch(e){ console.error(e); }
}
function renderHosts(){
  const q = (document.getElementById('hosts-search').value||'').toLowerCase();
  const fc = document.getElementById('hosts-class').value;
  const fs = document.getElementById('hosts-status').value;
  // Filtro especial "__others__" = qualquer classe que NAO esta nos KPIs
  // principais da overview (server, workstation, printer, unknown).
  // Alinhado com /api/overview.others no app.py.
  const MAIN_CLASSES = new Set(['server','workstation','printer','unknown']);
  let rows = _hostsCache.filter(h => {
    if(q && !(h.hostname||'').toLowerCase().includes(q) && !(h.ip||'').includes(q)) return false;
    if(fc === '__others__'){
      if(MAIN_CLASSES.has(h.classification||'unknown')) return false;
    } else if(fc && h.classification !== fc) return false;
    if(fs && h.status !== fs) return false;
    return true;
  });
  // Aplica sort
  const col = HOSTS_COLUMNS.find(c => c.key === _sortBy) || HOSTS_COLUMNS[0];
  rows.sort((a,b) => {
    const r = _compare(col.get(a), col.get(b));
    return _sortDir === 'asc' ? r : -r;
  });
  const tbody = document.getElementById('hosts-tbody');
  if(!rows.length){ tbody.innerHTML = '<tr><td colspan="10"><div class="empty">' + t('common.no_hosts') + '</div></td></tr>'; return; }
  // Guarda o filtro atual pra passar como contexto de navegacao (setas da pagina de detalhe)
  const filterCtx = new URLSearchParams();
  if(fc) filterCtx.set('class', fc);
  if(fs) filterCtx.set('status', fs);
  if(q)  filterCtx.set('q', q);
  const qs = filterCtx.toString() ? ('?' + filterCtx.toString()) : '';
  tbody.innerHTML = rows.map(h => {
    const meta = classMeta(h.classification);
    const cls = meta.chip;
    const classLabel = meta.label;
    const statusKey = h.status || 'unknown';
    const statusLabel = t('status.' + statusKey);
    const statusCls = h.status === 'online' ? 'ok' : (h.status === 'offline' ? 'crit' : 'warn');
    const overrideFlag = h.manual_override ? ` <span title="${t('hosts.override.tooltip')}" style="color:var(--brand-light);font-size:10px">&#9998;</span>` : '';
    const hostUrl = '/host/' + encodeURIComponent(h.hostname) + qs;
    // Coluna Agente: versao se instalado; "-" se nao
    const agenteCell = h.agent_version
      ? `<span class="status-chip ok" title="${t('hosts.agent.installed')}">v${escapeHtml(h.agent_version)}</span>`
      : `<span style="color:var(--text-dim)">-</span>`;
    // Coluna Fabricante: nome do MAC vendor + tooltip explicando
    const vendorCell = h.mac_vendor
      ? `<span title="${t('hosts.vendor.tooltip', {mac: escapeHtml(h.mac||'')})}">${escapeHtml(h.mac_vendor)}</span>`
      : `<span style="color:var(--text-dim)">-</span>`;
    return `<tr style="cursor:pointer" onclick='goHost(event, ${JSON.stringify(hostUrl)})' title="${t('hosts.row.open_tooltip')}">
      <td><b>${h.hostname}</b></td>
      <td class="mono">${h.ip||'-'}</td>
      <td><span class="class-chip ${cls}">${classLabel}</span>${overrideFlag}</td>
      <td>${vendorCell}</td>
      <td>${h.os||'-'}</td>
      <td class="mono">${h.ou||'-'}</td>
      <td><span class="status-chip ${statusCls}">${statusLabel}</span></td>
      <td>${agenteCell}</td>
      <td class="mono">${h.last_seen?fmtRel(h.last_seen):'-'}</td>
      <td style="text-align:center"><button class="row-edit-btn" onclick='event.stopPropagation(); openHostEdit(${h.id})' title="${t('hosts.row.edit_tooltip')}">&#9998;</button></td>
    </tr>`;
  }).join('');
}

// ================================================================
//                       Aba Etiquetas
// ================================================================
// Toda a feature de etiquetas vive aqui agora: lista propria de hosts
// com checkboxes, filtros, previa do formato escolhido e 2 botoes:
// "baixar de todos" e "baixar dos selecionados". Nao suja mais a aba Hosts.

function initLabelsTab(){
  // Carrega hosts no carregamento inicial da aba (uma vez)
  if(_hostsCache && _hostsCache.length){
    renderLabelsList();
  } else {
    loadHosts().then(renderLabelsList);
  }
  updateLabelPreview();
}

function renderLabelsList(){
  const q = (document.getElementById('lbl-search').value||'').toLowerCase();
  const fc = document.getElementById('lbl-class').value;
  const fs = document.getElementById('lbl-status').value;
  const rows = (_hostsCache||[]).filter(h => {
    if(q && !(h.hostname||'').toLowerCase().includes(q) && !(h.ip||'').includes(q)) return false;
    if(fc && h.classification !== fc) return false;
    if(fs && h.status !== fs) return false;
    return true;
  });
  rows.sort((a,b) => (a.hostname||'').localeCompare(b.hostname||''));
  const tbody = document.getElementById('labels-tbody');
  if(!tbody) return;
  if(!rows.length){
    tbody.innerHTML = '<tr><td colspan="5"><div class="empty">' + t('common.no_hosts') + '</div></td></tr>';
  } else {
    tbody.innerHTML = rows.map(h => {
      const meta = classMeta(h.classification);
      const cls = meta.chip;
      const classLabel = meta.label;
      const statusCls = h.status === 'online' ? 'ok' : (h.status === 'offline' ? 'crit' : 'warn');
      const selected = _selectedLabelIds.has(h.id);
      const statusLabel = h.status ? t('status.' + h.status) : '-';
      return `<tr>
        <td style="text-align:center"><input type="checkbox" ${selected?'checked':''} onclick="toggleLabelSelected(${h.id}, this.checked)"></td>
        <td><b>${h.hostname}</b></td>
        <td class="mono">${h.ip||'-'}</td>
        <td><span class="class-chip ${cls}">${classLabel}</span></td>
        <td><span class="status-chip ${statusCls}">${statusLabel}</span></td>
      </tr>`;
    }).join('');
  }
  updateLabelCounts();
}
function toggleLabelSelected(id, checked){
  if(checked) _selectedLabelIds.add(id);
  else _selectedLabelIds.delete(id);
  updateLabelCounts();
}
function toggleAllLabelsSelected(checked){
  // Marca/desmarca apenas os hosts VISIVEIS (depois dos filtros)
  const q = (document.getElementById('lbl-search').value||'').toLowerCase();
  const fc = document.getElementById('lbl-class').value;
  const fs = document.getElementById('lbl-status').value;
  (_hostsCache||[]).forEach(h => {
    if(q && !(h.hostname||'').toLowerCase().includes(q) && !(h.ip||'').includes(q)) return;
    if(fc && h.classification !== fc) return;
    if(fs && h.status !== fs) return;
    if(checked) _selectedLabelIds.add(h.id);
    else _selectedLabelIds.delete(h.id);
  });
  renderLabelsList();
}
function labelsSelectVisible(checked){
  // Igual ao toggleAll mas disparado por botao (mais explicito que o header)
  const chk = document.getElementById('lbl-sel-all');
  if(chk) chk.checked = checked;
  toggleAllLabelsSelected(checked);
}
function updateLabelCounts(){
  // Como os labels dos botoes embutem numeros via i18n ({n}), re-renderizamos
  // o textContent inteiro aqui (em vez de ter 2 spans com o numero).
  const btnAll  = document.getElementById('lbl-btn-all');
  const btnSel  = document.getElementById('lbl-btn-selected');
  const metaEl  = document.getElementById('labels-meta');
  const total = (_hostsCache||[]).length;
  const sel = _selectedLabelIds.size;
  if(btnAll) btnAll.textContent = t('labels.btn.all', {n: total});
  if(btnSel) btnSel.textContent = t('labels.btn.selected', {n: sel});
  if(metaEl) metaEl.textContent = t('labels.meta.selected', {n: sel, total: total});
}

function updateLabelPreview(){
  // Pre-visualizacao textual do formato escolhido (pequena, inline)
  const fmt = document.getElementById('lbl-fmt').value;
  const box = document.getElementById('lbl-fmt-preview');
  if(!box) return;
  const descs = {
    'compact':     '<div style="width:50px;height:80px;background:#fff;color:#111;display:flex;align-items:center;justify-content:center;font-size:9px;border:1px solid #ccc">25x40mm</div>',
    'a4_single':   '<div style="width:100px;height:140px;background:#fff;color:#111;display:flex;align-items:center;justify-content:center;font-size:10px;border:1px solid #ccc;position:relative"><div style="position:absolute;top:35%;left:15%;right:15%;height:30%;border:1px dashed #666;display:flex;align-items:center;justify-content:center;font-size:8px">1 etiqueta 100x50mm</div></div>',
    'a4_grid':     '<div style="width:100px;height:140px;background:#fff;color:#111;display:grid;grid-template-columns:repeat(3,1fr);grid-template-rows:repeat(8,1fr);gap:1px;padding:4px;border:1px solid #ccc;font-size:0">' + Array(24).fill('<div style="background:#eee;border:1px dashed #aaa"></div>').join('') + '</div>',
    'zebra_62x29': '<div style="width:140px;height:60px;background:#fff;color:#111;display:flex;align-items:center;justify-content:center;font-size:10px;border:1px solid #ccc">62x29mm</div>',
  };
  box.innerHTML = descs[fmt] || '';
}

async function labelsGenSelected(){
  const ids = Array.from(_selectedLabelIds);
  if(!ids.length){
    alert(t('labels.alert.no_selection'));
    return;
  }
  const fmt = document.getElementById('lbl-fmt').value;
  try {
    const resp = await fetch('/labels/batch', {
      method: 'POST',
      headers: {'Content-Type':'application/json'},
      body: JSON.stringify({host_ids: ids, fmt: fmt}),
      credentials: 'same-origin',
    });
    if(!resp.ok){
      const txt = await resp.text();
      alert('Erro: '+resp.status+' '+txt.slice(0,200));
      return;
    }
    const blobHtml = await resp.text();
    const w = window.open('', '_blank');
    w.document.open(); w.document.write(blobHtml); w.document.close();
  } catch(e){
    alert('Erro: '+e.message);
  }
}
function labelsGenAll(){
  const fmt = document.getElementById('lbl-fmt').value;
  const total = (_hostsCache||[]).length;
  if(!total){ alert(t('labels.alert.no_hosts')); return; }
  if(!confirm(t('labels.confirm.all', {n: total}))) return;
  window.open('/labels/all?fmt='+encodeURIComponent(fmt), '_blank');
}

// Set de hosts marcados pra batch de etiquetas (so vive enquanto a aba esta aberta)
const _selectedLabelIds = new Set();

// Navega pra pagina de detalhe do host. Suporta ctrl/cmd+click abrir em nova aba.
function goHost(event, url){
  if(event && (event.ctrlKey || event.metaKey || event.button === 1)){
    window.open(url, '_blank');
  } else {
    window.location.href = url;
  }
}

// ---------------- Host edit modal ----------------
let _editingHostId = null;
// ---------------- Modal: hosts novos de um scan ----------------
async function openScanNewHosts(scanId){
  const backdrop = document.getElementById('scan-new-backdrop');
  const tbody = document.getElementById('scan-new-tbody');
  const meta = document.getElementById('scan-new-meta');
  const title = document.getElementById('scan-new-title');
  tbody.innerHTML = '<tr><td colspan="4"><div class="loading">' + t('common.loading') + '</div></td></tr>';
  meta.textContent = '';
  title.textContent = t('discovery.new_modal.title');
  backdrop.style.display = 'block';
  try {
    const r = await api('/api/discovery/scans/' + scanId + '/new_hosts');
    const hosts = r.hosts || [];
    const scan = r.scan || {};
    title.textContent = t('discovery.new_modal.count', {n: hosts.length});
    meta.textContent = t('discovery.new_modal.started', {time: fmtTime(scan.started_at)});
    if(!hosts.length){
      tbody.innerHTML = '<tr><td colspan="4"><div class="empty">' + t('discovery.new_modal.empty') + '</div></td></tr>';
      return;
    }
    tbody.innerHTML = hosts.map(h => {
      const meta = classMeta(h.classification);
      const statusCls = h.status === 'online' ? 'ok' : (h.status === 'offline' ? 'crit' : 'warn');
      const statusLabel = t('status.' + (h.status||'unknown')) || escapeHtml(h.status||'unknown');
      const url = '/host/' + encodeURIComponent(h.hostname);
      return `<tr style="cursor:pointer" onclick='goHost(event, ${JSON.stringify(url)})' title="${t('hosts.row.open_tooltip')}">
        <td><b>${escapeHtml(h.hostname)}</b></td>
        <td class="mono">${escapeHtml(h.ip||'-')}</td>
        <td><span class="class-chip ${meta.chip}">${meta.label}</span></td>
        <td><span class="status-chip ${statusCls}">${statusLabel}</span></td>
      </tr>`;
    }).join('');
  } catch(e){
    tbody.innerHTML = `<tr><td colspan="4" class="empty" style="color:var(--err)">${t('common.error')}: ${escapeHtml(e.message)}</td></tr>`;
  }
}
function closeScanNewHosts(event){
  if(event && event.currentTarget !== event.target) return;
  document.getElementById('scan-new-backdrop').style.display = 'none';
}

function openHostEdit(hostId){
  _editingHostId = hostId;
  const h = _hostsCache.find(x => x.id === hostId);
  if(!h){ return; }
  document.getElementById('host-edit-title').textContent = t('hosts.edit.title') + ': ' + h.hostname;
  document.getElementById('host-edit-hostname').value = h.hostname;
  document.getElementById('host-edit-ip').value = h.ip || '';
  document.getElementById('host-edit-os').value = h.os || '';
  document.getElementById('host-edit-class').value = h.classification || 'unknown';
  document.getElementById('host-edit-notes').value = h.notes || '';
  document.getElementById('host-edit-err').classList.remove('show');
  document.getElementById('host-edit-backdrop').style.display = 'block';
}
function closeHostEdit(event){
  if(event && event.currentTarget !== event.target) return;
  document.getElementById('host-edit-backdrop').style.display = 'none';
  _editingHostId = null;
}
async function saveHostEdit(){
  if(!_editingHostId) return;
  const body = {
    classification: document.getElementById('host-edit-class').value,
    notes: document.getElementById('host-edit-notes').value,
  };
  const err = document.getElementById('host-edit-err');
  err.classList.remove('show');
  try {
    await api('/api/hosts/'+_editingHostId, {method:'PATCH', body});
    closeHostEdit();
    loadHosts();
  } catch(e){
    err.textContent = 'Erro: ' + e.message;
    err.classList.add('show');
  }
}

// ---------------- Discovery ----------------
async function loadDiscovery(){
  try {
    showOuiInfo();
    const st = await api('/api/discovery/status');
    const cfg = await api('/api/config').catch(()=>({}));
    const subnets = (cfg.subnets||'192.168.1.0/24').split(',').map(s=>s.trim()).filter(Boolean);
    document.getElementById('disc-subnets').innerHTML =
      subnets.map(s=>`<span class="subnet-chip">${s}</span>`).join('')
      + (cfg.ad_enabled==='1'?'<span class="subnet-chip">+ '+(cfg.ad_domain||'dominio.local')+' (AD)</span>':'');
    const lr = st.last_result;
    document.getElementById('disc-meta').textContent = t('discovery.last_scan', {
      dur: (lr.duration_sec||0), total: (lr.hosts_total||0), new: (lr.hosts_new||0)
    });
    document.getElementById('disc-progress').textContent = st.running
      ? t('discovery.in_progress', {cur: st.progress, total: st.total, msg: st.message||''})
      : '';
    document.getElementById('scan-main-btn').disabled = !!st.running;

    const hist = await api('/api/discovery/history');
    document.getElementById('scan-history').innerHTML = hist.length ? hist.map(h => {
      const novos = h.hosts_new || 0;
      // Numero "Novos" vira link clicavel quando > 0, abre modal com a lista
      const novosCell = novos > 0
        ? `<td><a class="scan-new-link" onclick="openScanNewHosts(${h.id})">${novos} &nearr;</a></td>`
        : `<td style="color:var(--text-dim)">0</td>`;
      return `<tr><td>${fmtTime(h.started_at)}</td><td class="mono">${(h.duration_sec||0).toFixed(1)}s</td><td>${h.hosts_total||'-'}</td>${novosCell}</tr>`;
    }).join('') : '<tr><td colspan="4"><div class="empty">' + t('discovery.history.empty') + '</div></td></tr>';

    const hosts = await api('/api/hosts');
    const buckets = {};
    hosts.forEach(h => { const k=h.classification||'unknown'; buckets[k]=(buckets[k]||0)+1; });
    // Ordena: as categorias existentes na ordem do catalogo CLASSES, mostrando
    // zero pros grupos principais mesmo que vazios (fica previsivel pro user).
    const order = Object.keys(CLASSES);
    const shown = order.filter(k => buckets[k] || k === 'server' || k === 'workstation' || k === 'printer' || k === 'unknown');
    document.getElementById('class-summary').innerHTML =
      `<div style="display:grid;grid-template-columns:1fr auto;gap:8px 16px;font-size:13px">` +
      shown.map(k => {
        const m = classMeta(k);
        return `<div><span class="class-chip ${m.chip}">${m.label}</span></div><div style="text-align:right"><b>${buckets[k]||0}</b></div>`;
      }).join('') +
      `</div>`;
  } catch(e){ console.error(e); }
}

// ---------------- Agents ----------------
function metricCell(value, cls){
  if(value === undefined || value === null) return '<td class="usage-cell">&mdash;</td>';
  const v = Math.round(value);
  const barCls = v >= 90 ? 'crit' : (v >= 80 ? 'warn' : '');
  return `<td class="usage-cell">${v}%<span class="mini-bar"><span class="fill ${barCls}" style="width:${v}%"></span></span></td>`;
}
function fmtUptime(sec){
  if(!sec) return '-';
  const d = Math.floor(sec/86400), h = Math.floor((sec%86400)/3600);
  if(d > 0) return d+'d '+h+'h';
  const m = Math.floor((sec%3600)/60);
  return h+'h '+m+'m';
}
function pickDiskC(metrics){
  // tenta disk_c_pct direto, senao qualquer disk_*_pct que tenha "c"
  if(metrics.disk_c_pct !== undefined) return metrics.disk_c_pct;
  const keys = Object.keys(metrics).filter(k => /^disk_c_?.*_pct$/.test(k) || k === 'disk_c_pct');
  if(keys.length) return metrics[keys[0]];
  // fallback: qualquer disk_*_pct
  const anyDisk = Object.keys(metrics).filter(k => /^disk_.*_pct$/.test(k));
  return anyDisk.length ? metrics[anyDisk[0]] : undefined;
}

async function loadAgents(){
  try {
    const list = await api('/api/agents');
    document.getElementById('agents-meta').textContent = t('agents.meta', {n: list.length});
    const tbody = document.getElementById('agents-tbody');
    if(!list.length){ tbody.innerHTML = '<tr><td colspan="10"><div class="empty">' + t('agents.empty') + '</div></td></tr>'; return; }
    const verKnown = t('agents.version.known.tooltip');
    const verUnknown = t('agents.version.unknown.tooltip');
    const revokeTip = t('agents.action.revoke.tooltip');
    const deleteTip = t('agents.action.delete.tooltip');
    const openTip = t('agents.row.open_tooltip');
    const revokeLabel = t('action.revoke');
    const deleteLabel = t('action.delete');
    const revokedLabel = t('status.revoked');
    const activeLabel = t('status.active');
    tbody.innerHTML = list.map(a => {
      const m = a.latest_metrics || {};
      const diskC = pickDiskC(m);
      const verCell = a.version
        ? `<span title="${verKnown}">v${escapeHtml(a.version)}</span>`
        : `<span style="color:var(--text-dim)" title="${verUnknown}">?</span>`;
      const acoesCell = a.revoked
        ? `<a href="#" onclick="deleteAgent(${a.id}, '${escapeHtml(a.hostname)}');return false" class="agent-badge" title="${deleteTip}">${deleteLabel}</a>`
        : `<a href="#" onclick="revokeAgent(${a.id});return false" class="agent-badge" title="${revokeTip}">${revokeLabel}</a>
           &middot;
           <a href="#" onclick="deleteAgent(${a.id}, '${escapeHtml(a.hostname)}');return false" class="agent-badge" title="${deleteTip}">${deleteLabel}</a>`;
      return `<tr style="cursor:pointer" onclick='goHost(event, ${JSON.stringify("/host/" + encodeURIComponent(a.hostname))})' title="${openTip}">
        <td><b>${a.hostname}</b></td>
        <td class="mono">${a.ip||'-'}</td>
        <td>${verCell}</td>
        <td class="mono">${fmtRel(a.last_checkin)}</td>
        ${metricCell(m.cpu_pct)}
        ${metricCell(m.mem_pct)}
        ${metricCell(diskC)}
        <td class="mono">${fmtUptime(m.uptime_sec)}</td>
        <td><span class="status-chip ${a.revoked?'crit':'ok'}">${a.revoked?revokedLabel:activeLabel}</span></td>
        <td onclick="event.stopPropagation()">${acoesCell}</td>
      </tr>`;
    }).join('');
  } catch(e){ console.error(e); }
}
async function revokeAgent(id){
  if(!confirm(t('agents.confirm.revoke'))) return;
  await api('/api/agents/'+id+'/revoke', {method:'POST'});
  loadAgents();
}
async function deleteAgent(id, hostname){
  if(!confirm(t('agents.confirm.delete', {host: hostname}))) return;
  try {
    await api('/api/agents/'+id, {method:'DELETE'});
    loadAgents();
  } catch(e){ alert(t('common.error') + ': ' + e.message); }
}


// (v1.12.7) Modal "openAgentDetail" removido. Clique em linha de agente
// agora navega direto pra /host/<hostname> - tela completa com gauges,
// charts, eventos, diagnostico de crash etc. Mais util que modal de
// lista de key-value e evita codigo duplicado.

function copyDownload(){
  const url = location.origin + '/download/agente';
  navigator.clipboard.writeText(url).then(()=>{
    const btn = document.getElementById('dl-url-btn');
    if(!btn) return;
    const orig = btn.innerHTML;
    btn.innerHTML = '&#10003; ' + t('common.copied');
    setTimeout(()=>{ btn.innerHTML = orig; }, 1200);
  }).catch(()=>{ alert('Link: ' + url); });
}

// ---------------- Credentials ----------------
async function loadCredentials(){
  try {
    const list = await api('/api/credentials');
    const tbody = document.getElementById('cred-tbody');
    const removeLabel = t('common.remove');
    tbody.innerHTML = list.length ? list.map(c =>
      `<tr><td><b>${c.name}</b></td><td>${c.kind}</td><td class="mono">${fmtTime(c.created_at)}</td>
        <td><a href="#" onclick="delCred(${c.id});return false" class="agent-badge">${removeLabel}</a></td></tr>`
    ).join('') : '<tr><td colspan="4"><div class="empty">' + t('creds.empty') + '</div></td></tr>';
  } catch(e){ console.error(e); }
}
async function saveCred(){
  const body = {
    name: document.getElementById('cred-name').value.trim(),
    kind: document.getElementById('cred-kind').value,
    username: document.getElementById('cred-user').value,
    password: document.getElementById('cred-pass').value,
  };
  if(!body.name || !body.username || !body.password){ alert(t('creds.validation.fill')); return; }
  try { await api('/api/credentials', {method:'POST', body});
    document.getElementById('cred-pass').value='';
    loadCredentials();
  } catch(e){ alert(e.message); }
}
async function delCred(id){
  if(!confirm(t('creds.confirm.delete'))) return;
  await api('/api/credentials/'+id, {method:'DELETE'});
  loadCredentials();
}

// ---------------- Config ----------------
async function loadConfig(){
  try {
    const cfg = await api('/api/config');
    const keys = Object.keys(cfg).sort();
    const body = document.getElementById('config-body');
    const saveLabel = t('common.save');
    body.innerHTML = keys.map(k =>
      `<div style="display:grid;grid-template-columns:200px 1fr auto;gap:12px;padding:10px 0;border-bottom:1px solid var(--border);align-items:center">
        <div class="mono" style="color:var(--text-dim)">${k}</div>
        <input value="${escapeHtml(cfg[k])}" id="cfg-${k}" style="background:var(--panel-2);border:1px solid var(--border);color:var(--text);padding:6px 10px;border-radius:4px;font-family:monospace;font-size:11px">
        <button class="scan-btn" onclick="setCfg('${k}')">${saveLabel}</button>
      </div>`).join('');
  } catch(e){ console.error(e); }
}
async function setCfg(k){
  const v = document.getElementById('cfg-'+k).value;
  await api('/api/config/'+k, {method:'PATCH', body:{value:v}});
}

// ---------------- Helpers ----------------
// Mapa idioma -> locale BCP-47 pro Intl.DateTimeFormat
const LANG_LOCALE = {pt: 'pt-BR', en: 'en-US', es: 'es-ES'};
function fmtTime(iso){
  if(!iso) return '-';
  try {
    const d = new Date(iso.endsWith('Z')||iso.includes('+')?iso:iso+'Z');
    return d.toLocaleTimeString(LANG_LOCALE[LANG]||'en-US',
      {hour:'2-digit',minute:'2-digit',second:'2-digit'});
  } catch(e){ return iso.slice(11,19); }
}
function fmtRel(iso){
  if(!iso) return '-';
  try {
    const d = new Date(iso.endsWith('Z')||iso.includes('+')?iso:iso+'Z');
    const s = Math.floor((Date.now()-d.getTime())/1000);
    if(s<60)    return t('common.ago.sec',  {n: s});
    if(s<3600)  return t('common.ago.min',  {n: Math.floor(s/60)});
    if(s<86400) return t('common.ago.hour', {n: Math.floor(s/3600)});
    return             t('common.ago.day',  {n: Math.floor(s/86400)});
  } catch(e){ return iso; }
}
function escapeHtml(s){ return (s||'').replace(/[&<>"]/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])); }

// ---------------- Startup ----------------
loadOverview();

// Auto-refresh a cada 60s - SO em views dinamicas que mudam valores sozinhas.
// Em views editaveis/lista (hosts, credentials, labels, config), auto-refresh
// e' irritante: perde posicao do scroll, interrompe o user. Nessas, o user
// recarrega manual (F5 ou clicando na aba).
const AUTO_REFRESH_VIEWS = new Set(['overview', 'agents', 'discovery']);
setInterval(() => {
  const active = document.querySelector('.view.active').id.replace('view-','');
  if (!AUTO_REFRESH_VIEWS.has(active)) return;
  // Preserva scroll antes de recarregar (caso a view inteira seja re-renderizada)
  const scrollY = window.scrollY;
  const result = loadView(active);
  if (result && typeof result.then === 'function') {
    result.finally(() => {
      // Restaura scroll apos o render assincrono
      window.scrollTo(0, scrollY);
    });
  }
}, 60000);
api('/api/health').then(h => {
  document.getElementById('sb-db').textContent = 'fms.db &middot; ' + Math.round(h.db_size_bytes/1024/1024)+' MB';
  const d = Math.floor(h.uptime_sec/86400), hh = Math.floor((h.uptime_sec%86400)/3600);
  document.getElementById('sb-uptime').textContent = 'uptime '+d+'d '+hh+'h';
});

</script>
</body>
</html>
""")


LOGIN_HTML = (r"""<!DOCTYPE html>
<html lang="__LANG__" data-theme="dark">
<head>
<meta charset="UTF-8">
<title>Fms247 - Login</title>
<link rel="icon" href="data:__LOGO_MIME__;base64,__LOGO_B64__">
<style>""" + _CSS + r"""</style>
</head>
<body>
<div class="auth-wrap">
  <div class="auth-card">
    <div class="logo-img"><img src="data:__LOGO_MIME__;base64,__LOGO_B64__" alt="Fms247"></div>
    <h1>Fms247</h1>
    <div class="sub" data-i18n="login.title">Entrar</div>
    <form onsubmit="doLogin(event)">
      <div class="form-field"><label data-i18n="login.username">Usuario</label><input id="u" autofocus></div>
      <div class="form-field"><label data-i18n="login.password">Senha</label><input id="p" type="password"></div>
      <button class="btn-primary" type="submit" data-i18n="login.submit">Entrar</button>
      <div class="form-error" id="err"></div>
    </form>
    <!-- Seletor de idioma discreto no rodape -->
    <div style="text-align:center;color:var(--text-mute);font-size:11px;margin-top:20px">
      v__VERSION__
      &nbsp;&middot;&nbsp;
      <select onchange="setLangLogin(this.value)" style="background:transparent;color:var(--text-mute);border:0;font:inherit;cursor:pointer">
        <option value="pt">PT</option>
        <option value="en">EN</option>
        <option value="es">ES</option>
      </select>
    </div>
  </div>
</div>
<script>
const LANG = "__LANG__";
const I18N = __I18N_JSON__;
function t(k){ return I18N[k] || k; }
document.querySelectorAll('[data-i18n]').forEach(el => {
  const txt = t(el.getAttribute('data-i18n'));
  if(txt) el.textContent = txt;
});
document.querySelectorAll('select').forEach(s => { if(s.querySelector('option[value="'+LANG+'"]')) s.value = LANG; });
const savedTheme = localStorage.getItem('fms-theme') || 'dark';
document.documentElement.setAttribute('data-theme', savedTheme);
function setLangLogin(newLang){
  document.cookie = 'fms_lang=' + encodeURIComponent(newLang) + '; max-age=31536000; path=/; samesite=lax';
  location.reload();
}
async function doLogin(ev){
  ev.preventDefault();
  const u = document.getElementById('u').value.trim();
  const p = document.getElementById('p').value;
  const err = document.getElementById('err');
  err.classList.remove('show');
  try {
    const r = await fetch('/api/auth/login', {method:'POST', credentials:'same-origin',
      headers:{'Content-Type':'application/json'}, body:JSON.stringify({username:u, password:p})});
    if(!r.ok){ throw new Error(t('login.error')); }
    location.href = '/';
  } catch(e){ err.textContent = e.message; err.classList.add('show'); }
}
</script>
</body>
</html>
""")


SETUP_HTML = (r"""<!DOCTYPE html>
<html lang="__LANG__" data-theme="dark">
<head>
<meta charset="UTF-8">
<title>Fms247 - Setup</title>
<link rel="icon" href="data:__LOGO_MIME__;base64,__LOGO_B64__">
<style>""" + _CSS + r"""</style>
</head>
<body>
<div class="auth-wrap">
  <div class="auth-card">
    <div class="logo-img"><img src="data:__LOGO_MIME__;base64,__LOGO_B64__" alt="Fms247"></div>
    <h1>Fms247</h1>
    <div class="sub" id="setup-sub">First setup — create the initial admin</div>
    <form onsubmit="doSetup(event)">
      <div class="form-field"><label id="l-user">Admin user</label><input id="u" autofocus placeholder="admin"></div>
      <div class="form-field"><label id="l-pwd">Password (min 6 chars)</label><input id="p" type="password"></div>
      <div class="form-field"><label id="l-pwd2">Confirm password</label><input id="p2" type="password"></div>
      <button class="btn-primary" type="submit" id="btn-submit">Create and sign in</button>
      <div class="form-error" id="err"></div>
    </form>
    <div style="text-align:center;color:var(--text-mute);font-size:11px;margin-top:20px">
      v__VERSION__
      &nbsp;&middot;&nbsp;
      <select onchange="setLangSetup(this.value)" style="background:transparent;color:var(--text-mute);border:0;font:inherit;cursor:pointer">
        <option value="pt">PT</option>
        <option value="en">EN</option>
        <option value="es">ES</option>
      </select>
    </div>
  </div>
</div>
<script>
const LANG = "__LANG__";
const I18N = __I18N_JSON__;
// Textos especificos do setup (inline, pra nao poluir o i18n principal)
const SETUP_TXT = {
  pt: {sub:'Primeira configuracao - criar admin', user:'Usuario administrador', pwd:'Senha (min 6)', pwd2:'Confirmar senha', btn:'Criar e entrar', mismatch:'as senhas nao coincidem', short:'senha precisa de no minimo 6 caracteres'},
  en: {sub:'First setup - create the initial admin', user:'Admin user', pwd:'Password (min 6)', pwd2:'Confirm password', btn:'Create and sign in', mismatch:"passwords don't match", short:'password must be at least 6 characters'},
  es: {sub:'Configuracion inicial - crear admin', user:'Usuario administrador', pwd:'Contrasena (min 6)', pwd2:'Confirmar contrasena', btn:'Crear e ingresar', mismatch:'las contrasenas no coinciden', short:'minimo 6 caracteres'}
};
const T = SETUP_TXT[LANG] || SETUP_TXT.en;
document.getElementById('setup-sub').textContent = T.sub;
document.getElementById('l-user').textContent = T.user;
document.getElementById('l-pwd').textContent = T.pwd;
document.getElementById('l-pwd2').textContent = T.pwd2;
document.getElementById('btn-submit').textContent = T.btn;
document.querySelectorAll('select').forEach(s => { if(s.querySelector('option[value="'+LANG+'"]')) s.value = LANG; });
function setLangSetup(newLang){
  document.cookie = 'fms_lang=' + encodeURIComponent(newLang) + '; max-age=31536000; path=/; samesite=lax';
  location.reload();
}
async function doSetup(ev){
  ev.preventDefault();
  const u = document.getElementById('u').value.trim();
  const p = document.getElementById('p').value;
  const p2 = document.getElementById('p2').value;
  const err = document.getElementById('err');
  err.classList.remove('show');
  if(p !== p2){ err.textContent = T.mismatch; err.classList.add('show'); return; }
  if(p.length < 6){ err.textContent = T.short; err.classList.add('show'); return; }
  try {
    let r = await fetch('/api/auth/setup', {method:'POST', credentials:'same-origin',
      headers:{'Content-Type':'application/json'}, body:JSON.stringify({username:u, password:p})});
    if(!r.ok){ throw new Error(await r.text()); }
    r = await fetch('/api/auth/login', {method:'POST', credentials:'same-origin',
      headers:{'Content-Type':'application/json'}, body:JSON.stringify({username:u, password:p})});
    location.href = '/';
  } catch(e){ err.textContent = e.message || 'erro'; err.classList.add('show'); }
}
</script>
</body>
</html>
""")
