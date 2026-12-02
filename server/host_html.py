"""
HTML da pagina de detalhe de um host (/host/<hostname>).
Mesma pegada visual do dashboard (verde Fms247, dark/light, logo).

Endpoints consumidos:
  - /api/host/<hostname>/overview        : dados consolidados (latest + volumes + historico)
  - /api/host/<hostname>/history?metric= : historico por metrica (periodo 2h/24h/7d)
  - /api/hosts/list?...                  : lista ordenada pra navegacao com setas
"""

HOST_HTML = r"""<!DOCTYPE html>
<html lang="pt-BR" data-theme="dark">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__HOSTNAME__ &middot; Fms247</title>
<link rel="icon" href="data:__LOGO_MIME__;base64,__LOGO_B64__">
<style>
  :root{
    --bg:#f3f5f7; --panel:#ffffff; --panel-2:#f8fafb; --border:#e2e6ec;
    --text:#1a2332; --text-dim:#6b7585; --text-dim2:#9aa3b2;
    --brand:#2D5C4A; --brand-2:#3d7360; --brand-light:#4a8e74;
    --ok:#16a34a; --warn:#eab308; --err:#dc2626;
    --chart-grid:#e9ecf1; --shadow:0 1px 2px rgba(16,24,40,.04),0 1px 3px rgba(16,24,40,.06);
  }
  html[data-theme="dark"]{
    --bg:#0e1319; --panel:#171e27; --panel-2:#131921; --border:#263040;
    --text:#e6e9ee; --text-dim:#8a94a3; --text-dim2:#5d6676;
    --brand:#2D5C4A; --brand-2:#3d7360; --brand-light:#4a8e74;
    --chart-grid:#222b38; --shadow:0 1px 2px rgba(0,0,0,.4),0 1px 4px rgba(0,0,0,.25);
  }
  *{box-sizing:border-box;margin:0;padding:0}
  body{background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;font-size:14px;min-height:100vh;transition:background .2s,color .2s}
  a{color:inherit}

  .topbar{background:var(--panel);border-bottom:1px solid var(--border);padding:10px 24px;display:flex;align-items:center;gap:14px;position:sticky;top:0;z-index:20}
  .logo{width:34px;height:34px;border-radius:50%;background:transparent;display:flex;align-items:center;justify-content:center;overflow:hidden}
  .logo img{width:100%;height:100%;object-fit:cover}
  .topbar-title{font-weight:700;letter-spacing:-.2px}
  .topbar-sub{color:var(--text-dim);font-size:12px;margin-left:4px}
  .spacer{flex:1}
  .icon-btn{background:var(--panel-2);border:1px solid var(--border);color:var(--text);padding:7px 12px;border-radius:7px;cursor:pointer;font-size:12px;font-weight:500;display:inline-flex;align-items:center;gap:6px;transition:.15s;font-family:inherit}
  .icon-btn:hover{border-color:var(--brand);color:var(--brand)}
  .user-chip{color:var(--text-dim);font-size:12px;display:flex;align-items:center;gap:6px}
  .user-chip b{color:var(--text);font-weight:600}

  .page{max-width:1480px;margin:0 auto;padding:20px 24px 40px}

  .crumb{color:var(--text-dim);font-size:12px;margin-bottom:10px;display:flex;align-items:center;gap:6px;flex-wrap:wrap}
  .crumb a{color:var(--text-dim);text-decoration:none;transition:.15s;cursor:pointer}
  .crumb a:hover{color:var(--brand-light)}
  .crumb-sep{opacity:.5}

  .host-header{display:flex;align-items:flex-start;gap:16px;margin-bottom:20px;flex-wrap:wrap}
  .back-btn{background:var(--panel);border:1px solid var(--border);color:var(--text);padding:9px 14px;border-radius:9px;cursor:pointer;font-size:13px;font-weight:500;display:inline-flex;align-items:center;gap:7px;text-decoration:none;transition:.15s;box-shadow:var(--shadow)}
  .back-btn:hover{background:var(--brand);color:#fff;border-color:var(--brand)}
  .host-title{flex:1;min-width:280px}
  .host-name{font-size:26px;font-weight:700;letter-spacing:-.4px;display:flex;align-items:center;gap:12px;flex-wrap:wrap}
  .host-meta{color:var(--text-dim);font-size:13px;margin-top:5px}
  .host-meta b{color:var(--text);font-weight:600}
  .status-badge{font-size:11px;font-weight:700;padding:5px 11px;border-radius:14px;display:inline-flex;align-items:center;gap:7px;text-transform:uppercase;letter-spacing:.5px}
  .status-badge.online{background:rgba(22,163,74,.14);color:var(--ok)}
  .status-badge.wmi{background:rgba(37,99,235,.14);color:#3b82f6}
  html[data-theme="dark"] .status-badge.wmi{color:#60a5fa}
  .status-badge.offline{background:rgba(107,117,133,.18);color:var(--text-dim)}
  .status-dot{width:7px;height:7px;border-radius:50%;background:currentColor}
  .status-badge.online .status-dot{animation:pulse 2.2s ease-in-out infinite}
  @keyframes pulse{0%,100%{opacity:1}50%{opacity:.35}}

  .host-nav{display:flex;align-items:center;gap:10px}
  .nav-arrow{width:38px;height:38px;border-radius:50%;background:var(--panel);border:1px solid var(--border);color:var(--text);cursor:pointer;font-size:22px;line-height:1;display:flex;align-items:center;justify-content:center;transition:all .15s;padding:0;box-shadow:var(--shadow);font-family:inherit}
  .nav-arrow:hover:not(:disabled){background:var(--brand);color:#fff;border-color:var(--brand);transform:scale(1.08)}
  .nav-arrow:disabled{opacity:.35;cursor:not-allowed}
  .nav-label{color:var(--text-dim);font-size:12px;min-width:140px;text-align:center}
  .nav-label b{color:var(--text);font-weight:600}

  .kpi-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:16px}
  .kpi-card{background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:18px;display:flex;flex-direction:column;align-items:center;gap:10px;box-shadow:var(--shadow);min-height:168px;justify-content:space-between}
  .kpi-card.wide{align-items:stretch}
  .kpi-label{font-size:10.5px;color:var(--text-dim);text-transform:uppercase;letter-spacing:.8px;font-weight:700}
  .kpi-value{font-size:30px;font-weight:700;letter-spacing:-.8px;font-variant-numeric:tabular-nums}
  .kpi-sub{font-size:12px;color:var(--text-dim);font-variant-numeric:tabular-nums;text-align:center}
  .gauge-wrap{display:flex;flex-direction:column;align-items:center;gap:2px}
  .gauge-svg{width:130px;height:74px}
  .disk-bar{width:100%;height:9px;background:var(--panel-2);border:1px solid var(--border);border-radius:5px;overflow:hidden;margin-top:6px}
  .disk-bar-fill{height:100%;background:linear-gradient(90deg,var(--brand),var(--brand-light));border-radius:4px;transition:width .3s}
  .disk-stats{display:flex;justify-content:space-between;width:100%;font-size:11px;color:var(--text-dim);margin-top:4px}
  .disk-huge-wrap{text-align:center;flex:1;display:flex;flex-direction:column;justify-content:center;gap:4px}

  .charts-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:16px}
  .chart-card{background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:18px;box-shadow:var(--shadow)}
  .chart-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;gap:10px;flex-wrap:wrap}
  .chart-title{font-weight:600;font-size:14px;display:flex;align-items:center;gap:8px}
  .chart-title .dot{width:10px;height:10px;border-radius:2px;background:var(--brand)}
  .chart-title.ram .dot{background:var(--brand-light)}
  .chart-range{display:flex;gap:2px;background:var(--panel-2);padding:3px;border-radius:7px;border:1px solid var(--border)}
  .range-btn{background:none;border:none;color:var(--text-dim);padding:4px 11px;border-radius:5px;cursor:pointer;font-size:11px;font-weight:600;transition:.15s;font-family:inherit}
  .range-btn.active{background:var(--brand);color:#fff}
  .range-btn:not(.active):hover{color:var(--text)}
  .chart-svg{width:100%;height:170px;display:block}

  .bottom-grid{display:grid;grid-template-columns:1.4fr 1fr;gap:14px}
  .table-card{background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:18px;box-shadow:var(--shadow)}
  /* Historico de eventos - mesmo visual do overview */
  .event-list{list-style:none;padding:0;margin:0}
  .event-list li{display:grid;grid-template-columns:120px 70px 90px 1fr;gap:12px;padding:9px 16px;border-bottom:1px solid var(--border);font-size:12px;align-items:center}
  .event-list li:last-child{border-bottom:none}
  .event-list .ev-time{color:var(--text-mute);font-family:"SF Mono",Consolas,monospace;font-size:11px}
  .event-list .ev-sev{padding:2px 7px;border-radius:3px;font-size:10px;font-weight:700;text-transform:uppercase;text-align:center;letter-spacing:.3px}
  .ev-sev.crit{background:var(--chip-bg-crit,rgba(220,38,38,.12));color:var(--crit,#dc2626)}
  .ev-sev.warn{background:var(--chip-bg-warn,rgba(234,179,8,.12));color:var(--warn,#eab308)}
  .ev-sev.ok{background:var(--chip-bg-ok,rgba(34,197,94,.12));color:var(--ok,#22c55e)}
  .ev-sev.info{background:var(--chip-bg-info,rgba(100,100,100,.12));color:var(--text-dim)}
  .event-list .ev-src{color:var(--text-dim);font-family:"SF Mono",Consolas,monospace;font-size:11px}
  .event-list .ev-msg{color:var(--text);word-break:break-word}
  .events-empty{padding:16px;color:var(--text-dim);font-size:12px;text-align:center}

  /* Card de diagnostico de travamento */
  .crash-card{background:var(--panel);border:1px solid var(--crit,#dc2626);border-left:4px solid var(--crit,#dc2626);border-radius:12px;padding:16px 18px;box-shadow:var(--shadow)}
  .crash-card-title{font-size:14px;font-weight:700;color:var(--crit,#dc2626);margin-bottom:10px;display:flex;align-items:center;gap:8px}
  .crash-when{font-size:12px;color:var(--text-dim);margin-bottom:12px}
  .crash-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin-bottom:14px}
  .crash-stat{background:rgba(255,255,255,.03);padding:10px 12px;border-radius:6px;border:1px solid var(--border)}
  .crash-stat-label{font-size:10px;color:var(--text-dim);text-transform:uppercase;letter-spacing:.3px}
  .crash-stat-value{font-size:16px;font-weight:600;margin-top:2px}
  .crash-stat-sub{font-size:10px;color:var(--text-dim);margin-top:2px}
  .crash-stat.hot .crash-stat-value{color:var(--warn,#eab308)}
  .crash-stat.critical .crash-stat-value{color:var(--crit,#dc2626)}
  .crash-section-title{font-size:12px;font-weight:600;color:var(--text-dim);text-transform:uppercase;letter-spacing:.3px;margin:12px 0 6px}
  .crash-procs{font-size:11px;font-family:"SF Mono",Consolas,monospace;background:rgba(0,0,0,.2);padding:8px;border-radius:4px;max-height:200px;overflow:auto}
  .crash-procs table{width:100%;border-collapse:collapse}
  .crash-procs th{text-align:left;font-weight:600;padding:2px 6px;border-bottom:1px solid var(--border);color:var(--text-dim)}
  .crash-procs td{padding:2px 6px;border-bottom:1px solid var(--border)}
  .crash-winlog{max-height:300px;overflow:auto}
  .crash-no{background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:12px 18px;color:var(--text-dim);font-size:12px}
  .no-crash-card{background:var(--panel);border:1px solid var(--border);border-left:4px solid var(--ok,#22c55e);border-radius:12px;padding:12px 18px}
  .no-crash-title{font-size:13px;font-weight:600;color:var(--ok,#22c55e)}
  .no-crash-sub{font-size:12px;color:var(--text-dim);margin-top:4px}

  .label-section{margin-top:18px;padding-top:14px;border-top:1px solid var(--border)}
  .label-section-title{font-size:13px;font-weight:600;margin-bottom:10px}
  .label-section-body{display:flex;gap:18px;align-items:flex-start;flex-wrap:wrap}
  .label-preview-slot{flex:0 0 auto}
  .label-actions{flex:1;display:flex;flex-direction:column;gap:6px;min-width:200px}
  .lbl-btn{padding:8px 14px;border:0;border-radius:6px;cursor:pointer;font-size:13px;text-align:left;font-weight:500}
  .lbl-btn-primary{background:var(--brand);color:#fff}
  .lbl-btn-primary:hover{filter:brightness(1.1)}
  .lbl-btn-secondary{background:rgba(255,255,255,.08);color:var(--text);border:1px solid var(--border)}
  .lbl-btn-secondary:hover{background:rgba(255,255,255,.14)}
  .table-title{font-weight:600;font-size:14px;margin-bottom:12px;display:flex;justify-content:space-between;align-items:center;gap:10px}
  .subtle{font-size:11px;color:var(--text-dim);font-weight:400}
  table{width:100%;border-collapse:collapse}
  th,td{text-align:left;padding:9px 10px;font-size:13px}
  th{color:var(--text-dim);font-weight:700;font-size:10.5px;text-transform:uppercase;letter-spacing:.5px;border-bottom:1px solid var(--border);padding-bottom:10px;padding-top:4px}
  tbody tr{border-bottom:1px solid var(--panel-2)}
  tbody tr:last-child{border-bottom:none}
  tbody tr:hover{background:var(--panel-2)}
  td.num{text-align:right;font-variant-numeric:tabular-nums}
  .proc-name{font-family:'SF Mono','Menlo','Consolas',monospace;font-size:12.5px}
  .proc-bar{display:inline-block;width:38px;height:4px;border-radius:2px;background:var(--panel-2);margin-right:7px;vertical-align:middle;overflow:hidden;position:relative}
  .proc-bar-fill{position:absolute;left:0;top:0;bottom:0;background:var(--brand)}
  .empty-state{text-align:center;color:var(--text-dim);padding:36px 14px;font-size:13px;line-height:1.6}
  .empty-state b{color:var(--text)}

  .info-grid{display:grid;grid-template-columns:auto 1fr;gap:9px 16px;font-size:13px}
  .info-label{color:var(--text-dim);font-weight:500}
  .info-value{font-variant-numeric:tabular-nums;word-break:break-word}

  .sess-badge{display:inline-flex;align-items:center;gap:6px;padding:3px 9px;border-radius:12px;background:var(--panel-2);border:1px solid var(--border);font-size:12px;color:var(--text);margin-left:8px}
  .sess-badge .user-ic{color:var(--brand-light);font-size:14px;line-height:1}
  .sess-badge b{font-weight:600}
  .sess-badge .term{color:var(--text-dim);font-size:11px}
  .sess-none{color:var(--text-dim);font-size:12px;font-style:italic;margin-left:8px}

  .sessions-card{background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:16px 18px;box-shadow:var(--shadow);margin-bottom:16px}
  .sessions-card-title{font-weight:600;font-size:13px;margin-bottom:10px;color:var(--text-dim);text-transform:uppercase;letter-spacing:.5px;display:flex;align-items:center;gap:10px}
  .sessions-list{display:flex;flex-wrap:wrap;gap:10px}
  .sess-item{background:var(--panel-2);border:1px solid var(--border);border-radius:10px;padding:10px 14px;display:flex;align-items:center;gap:12px;min-width:220px}
  .sess-ic{width:32px;height:32px;border-radius:50%;background:var(--brand-soft);color:var(--brand-light);display:flex;align-items:center;justify-content:center;font-size:16px;font-weight:700;flex-shrink:0}
  .sess-info{display:flex;flex-direction:column;line-height:1.3}
  .sess-name{font-weight:600;font-size:14px}
  .sess-meta{color:var(--text-dim);font-size:11px}

  .loading-page{display:flex;align-items:center;justify-content:center;min-height:300px;color:var(--text-dim)}

  @media (max-width:1100px){.kpi-grid{grid-template-columns:repeat(2,1fr)}.charts-grid,.bottom-grid{grid-template-columns:1fr}}
</style>
</head>
<body>
  <div class="topbar">
    <div class="logo"><img src="data:__LOGO_MIME__;base64,__LOGO_B64__" alt="Fms247"></div>
    <div>
      <span class="topbar-title">Fms247</span>
      <span class="topbar-sub" data-i18n="host.title_suffix">&middot; Detalhe do host</span>
    </div>
    <div class="spacer"></div>
    <span class="user-chip">&#128100; <b>__USERNAME__</b></span>
    <!-- Seletor de idioma: compartilha API /api/lang com o dashboard -->
    <select id="lang-select" class="lang-select" onchange="setLang(this.value)" title="Language / Idioma"
            style="background:rgba(255,255,255,.06);color:var(--text);border:1px solid var(--border);padding:5px 7px;border-radius:6px;font-size:11px;font-weight:600;cursor:pointer;font-family:inherit">
      <option value="pt">PT</option>
      <option value="en">EN</option>
      <option value="es">ES</option>
    </select>
    <button class="icon-btn" onclick="toggleTheme()" id="theme-btn">&#9790; <span data-i18n="host.theme.dark">Escuro</span></button>
    <span style="color:var(--text-dim);font-size:11px">v__VERSION__</span>
  </div>

  <div class="page" id="page-root">
    <div class="loading-page" data-i18n="host.loading">Carregando dados do host&hellip;</div>
  </div>

<script>
  const HOSTNAME = "__HOSTNAME__";
  // i18n - Fase 3: pagina de host totalmente traduzida
  const LANG = "__LANG__";
  const I18N = __I18N_JSON__;
  function t(k, params){
    let s = I18N[k] || k;
    if(params){ for(const kk in params){ s = s.replace('{'+kk+'}', params[kk]); } }
    return s;
  }
  // Troca idioma - mesma tripla redundancia do dashboard (v1.1.7+):
  // query param + cookie + localStorage.
  function setLang(newLang){
    try { localStorage.setItem('fms_lang', newLang); } catch(e){}
    document.cookie = 'fms_lang=' + encodeURIComponent(newLang) +
                      '; max-age=31536000; path=/; samesite=lax';
    const url = new URL(location.href);
    url.searchParams.set('lang', newLang);
    location.replace(url.toString());
  }
  // Sync inicial: se localStorage tem lang diferente do servidor, forca reload
  (function(){
    try {
      const saved = localStorage.getItem('fms_lang');
      if(!saved || saved === LANG) return;
      const url = new URL(location.href);
      if(url.searchParams.get('lang') === saved) return;
      url.searchParams.set('lang', saved);
      location.replace(url.toString());
    } catch(e){}
  })();
  // Aplica traducoes em [data-i18n], [data-i18n-title], [data-i18n-placeholder].
  // Pode ser chamado de novo apos renderizar porcoes dinamicas.
  function applyStaticI18n(root){
    const scope = root || document;
    scope.querySelectorAll('[data-i18n]').forEach(el => {
      const key = el.getAttribute('data-i18n');
      const txt = t(key);
      if(txt && txt !== key) el.textContent = txt;
    });
    scope.querySelectorAll('[data-i18n-title]').forEach(el => {
      const key = el.getAttribute('data-i18n-title');
      const txt = t(key);
      if(txt && txt !== key) el.setAttribute('title', txt);
    });
    const sel = document.getElementById('lang-select');
    if(sel) sel.value = LANG;
  }
  document.addEventListener('DOMContentLoaded', () => applyStaticI18n());
  // Filtros vindos da URL (contexto de navegacao com setas: grupo/classe/status)
  const URL_PARAMS = new URLSearchParams(window.location.search);
  const FILTER = {
    'class':  URL_PARAMS.get('class') || '',
    status:   URL_PARAMS.get('status') || '',
    q:        URL_PARAMS.get('q') || '',
  };
  const RANGE_DEFAULT = '2h';
  const RANGES = { '2h':{hours:2,x:['2h atras','1h30','1h','30min','agora']},
                   '24h':{hours:24,x:['24h atras','18h','12h','6h','agora']},
                   '7d':{hours:168,x:['7d atras','5d','3d','1d','agora']} };

  let STATE = { hostOverview:null, listCtx:null, currentIdx:-1 };
  let RANGE = { cpu:'2h', ram:'2h' };
  let AUTO_TIMER = null;

  // Theme
  function getTheme(){ return localStorage.getItem('fms-theme') || 'dark'; }
  function setTheme(theme){ document.documentElement.dataset.theme=theme; localStorage.setItem('fms-theme',theme); updateThemeBtn(); }
  function toggleTheme(){ setTheme(getTheme()==='dark'?'light':'dark'); }
  function updateThemeBtn(){
    const btn=document.getElementById('theme-btn');
    if(!btn) return;
    // Label indica o modo em que o botao VAI entrar quando clicado.
    btn.innerHTML = getTheme()==='dark'
      ? '&#9728; ' + t('host.theme.light')
      : '&#9790; ' + t('host.theme.dark');
  }

  async function api(url){
    let r = await fetch(url, {credentials:'include'});
    // 401 transitorio: retry 1x apos 500ms antes de redirecionar pra login
    if(r.status === 401 || r.status === 403){
      console.warn('auth '+r.status+' em '+url+' - retry em 500ms');
      await new Promise(res => setTimeout(res, 500));
      r = await fetch(url, {credentials:'include'});
      if(r.status === 401 || r.status === 403){
        console.warn('ainda auth error - redirecionando');
        window.location.href='/login';
        throw new Error('auth');
      }
    }
    if(!r.ok){ throw new Error('HTTP ' + r.status); }
    return r.json();
  }

  function esc(s){ return String(s==null?'':s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
  function pct(v){ return v==null ? '-' : (Math.round(v)+'%'); }
  function fmtBytes(b){
    if(b==null) return '-';
    const u=['B','KB','MB','GB','TB']; let i=0; let v=Number(b);
    while(v>=1024 && i<u.length-1){ v/=1024; i++; }
    return v.toFixed(v>=100?0:v>=10?1:2) + ' ' + u[i];
  }
  function fmtRelFromIso(iso){
    if(!iso) return '-';
    // Renomeei a local pra `ts` porque a global t() e' a funcao i18n
    const ts = new Date(iso.replace(' ','T') + (iso.endsWith('Z')?'':'Z')).getTime();
    const s = Math.max(0, Math.floor((Date.now()-ts)/1000));
    if(s<60) return t('host.rel.sec', {n:s});
    if(s<3600) return t('host.rel.min', {n:Math.floor(s/60)});
    if(s<86400){
      const h=Math.floor(s/3600), m=Math.floor((s%3600)/60);
      return m ? t('host.rel.hour_min', {h:h, m:m}) : t('host.rel.hour', {n:h});
    }
    return t('host.rel.day', {n:Math.floor(s/86400)});
  }
  function fmtUptime(sec){
    if(sec==null) return '-';
    sec=Math.floor(sec);
    const d=Math.floor(sec/86400), h=Math.floor((sec%86400)/3600), m=Math.floor((sec%3600)/60);
    if(d>0) return d+'d '+h+'h';
    if(h>0) return h+'h '+m+'min';
    return m+'min';
  }

  function gaugePath(id, pct){
    const el=document.getElementById(id);
    if(!el) return;
    const p=Math.max(0,Math.min(100,pct||0));
    const r=53,cx=65,cy=66;
    const end=Math.PI+(Math.PI*p/100);
    const x=cx+r*Math.cos(end), y=cy+r*Math.sin(end);
    // Gauge e semicircular (180 max): angulo varrido = PI*p/100, SEMPRE <=180.
    // O large-arc-flag do SVG se refere a arcos >180, NAO a p>50%. Fixar em 0.
    el.setAttribute('d',`M 12 66 A ${r} ${r} 0 0 1 ${x.toFixed(2)} ${y.toFixed(2)}`);
    const color=p<60?'var(--ok)':p<85?'var(--warn)':'var(--err)';
    el.setAttribute('stroke',color);
  }

  function renderChart(svgId, series, colorVar, xLabels, cutIdx){
    const svg=document.getElementById(svgId);
    if(!svg) return;
    const w=400,h=170,padT=10,padB=22,padL=28;
    const cs=getComputedStyle(document.documentElement);
    const color=cs.getPropertyValue(colorVar).trim() || '#2D5C4A';
    let html='';
    for(let i=0;i<=4;i++){
      const y=padT+(h-padT-padB)*i/4;
      const v=100-i*25;
      html+=`<line x1="${padL}" x2="${w}" y1="${y}" y2="${y}" stroke="${cs.getPropertyValue('--chart-grid').trim()}" stroke-width="1"/>`;
      html+=`<text x="${padL-4}" y="${y+3}" fill="${cs.getPropertyValue('--text-dim2').trim()}" font-size="9" text-anchor="end" font-family="inherit">${v}</text>`;
    }
    (xLabels||[]).forEach((lbl,i)=>{
      const x=padL+(w-padL)*i/(xLabels.length-1);
      html+=`<text x="${x}" y="${h-6}" fill="${cs.getPropertyValue('--text-dim2').trim()}" font-size="9" text-anchor="middle" font-family="inherit">${lbl}</text>`;
    });
    if(!series || !series.length){
      html+=`<text x="${(w+padL)/2}" y="${h/2}" fill="${cs.getPropertyValue('--text-dim').trim()}" font-size="12" text-anchor="middle" font-family="inherit">sem dados</text>`;
      svg.innerHTML=html; return;
    }
    const n=series.length;
    const pts=series.map((v,i)=>{
      const x=(padL+(w-padL)*i/Math.max(1,n-1)).toFixed(1);
      const y=(padT+(h-padT-padB)*(1-Math.max(0,Math.min(100,v))/100)).toFixed(1);
      return [parseFloat(x),parseFloat(y)];
    });
    const ptsStr=pts.map(p=>p.join(',')).join(' ');
    const areaPts=`${padL},${h-padB} ${ptsStr} ${w},${h-padB}`;
    html+=`<polygon points="${areaPts}" fill="${color}" fill-opacity="0.14"/>`;
    if(cutIdx!=null && cutIdx>=0 && cutIdx<pts.length-1){
      const solid=pts.slice(0,cutIdx+1).map(p=>p.join(',')).join(' ');
      const dashed=pts.slice(cutIdx).map(p=>p.join(',')).join(' ');
      html+=`<polyline points="${solid}" fill="none" stroke="${color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`;
      html+=`<polyline points="${dashed}" fill="none" stroke="${color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="4,4" opacity="0.4"/>`;
      const [cx,cy]=pts[cutIdx];
      html+=`<line x1="${cx}" y1="${padT}" x2="${cx}" y2="${h-padB}" stroke="${cs.getPropertyValue('--text-dim').trim()}" stroke-width="1" stroke-dasharray="2,3" opacity="0.6"/>`;
      html+=`<text x="${cx+4}" y="${padT+10}" fill="${cs.getPropertyValue('--text-dim').trim()}" font-size="9" font-family="inherit">Offline</text>`;
    }else{
      html+=`<polyline points="${ptsStr}" fill="none" stroke="${color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`;
      const [lx,ly]=pts[pts.length-1];
      html+=`<circle cx="${lx}" cy="${ly}" r="3.5" fill="${color}"/>`;
      html+=`<circle cx="${lx}" cy="${ly}" r="7" fill="${color}" fill-opacity="0.2"/>`;
    }
    svg.innerHTML=html;
  }

  function stateBadge(src, offlineSec){
    if(src === 'offline') return {cls:'offline', text: t('host.badge.offline_for', {dur: fmtUptime(offlineSec)})};
    if(src === 'wmi')     return {cls:'wmi',     text: t('host.badge.wmi')};
    if(src === 'agent')   return {cls:'online',  text: t('host.badge.agent')};
    return {cls:'offline', text: t('host.badge.unknown')};
  }

  // Dispositivos de rede (sem agente/WMI, so ping) usam layout simplificado.
  // Raspberry Pi tambem entra aqui por enquanto - agente FMS so e Windows,
  // entao Pi (Linux) so pode ser monitorado por ping.
  const NETWORK_DEVICE_CLASSES = new Set([
    'printer','switch','router','firewall','access_point',
    'nas','camera','dvr','access_control','voip','smartphone','raspberry_pi','iot'
  ]);
  // Metadata por classificacao: emoji fixo + label traduzida via i18n
  // (class.* vem do catalogo compartilhado com o dashboard).
  const CLASS_META = {
    server:       {icon:'&#128421;', i18n:'class.server'},
    workstation:  {icon:'&#128187;', i18n:'class.workstation'},
    raspberry_pi: {icon:'&#127827;', i18n:'class.raspberry_pi'},
    switch:       {icon:'&#128268;', i18n:'class.switch'},
    router:       {icon:'&#128225;', i18n:'class.router'},
    firewall:     {icon:'&#128737;', i18n:'class.firewall'},
    access_point: {icon:'&#128246;', i18n:'class.access_point'},
    nas:          {icon:'&#128190;', i18n:'class.nas'},
    printer:      {icon:'&#128424;', i18n:'class.printer'},
    camera:       {icon:'&#128247;', i18n:'class.camera'},
    dvr:          {icon:'&#128252;', i18n:'class.dvr'},
    access_control:{icon:'&#129706;', i18n:'class.access_control'},
    voip:         {icon:'&#9742;',    i18n:'class.voip'},
    smartphone:   {icon:'&#128241;', i18n:'class.smartphone'},
    iot:          {icon:'&#128295;', i18n:'class.iot'},
    unknown:      {icon:'?',         i18n:'class.unknown'},
  };
  function classMeta(k){
    const base = CLASS_META[k] || CLASS_META.unknown;
    return Object.assign({label: t(base.i18n)}, base);
  }

  function renderPage(){
    const d = STATE.hostOverview;
    if(!d){ return; }
    const info = d.info || {};
    // Dispositivos de rede (printer, switch, firewall, AP, NAS, camera, voip,
    // smartphone, iot, router) usam layout simplificado (sem gauges/charts/procs).
    if(NETWORK_DEVICE_CLASSES.has(info.classification)){
      renderNetworkDevicePage(d);
      return;
    }
    const latest = d.latest || {};
    const badge = stateBadge(d.source, d.offline_for_sec);
    const classLabel = info.classification==='server' ? t('class.server') : t('class.workstation');
    const sessBadge = renderSessionBadge(d);
    const metaLine = `<b>${esc(classLabel)}${info.ou?' &middot; '+esc(info.ou):''}</b>`
      + ` &middot; ${d.source==='offline'
          ? t('host.meta.last_contact', {ago: esc(info.last_seen||'-')})
          : t('host.meta.updated', {ago: fmtRelFromIso(d.updated_at)})}`
      + sessBadge;

    const cpuSub = (info.cpu_cores || info.cpu_threads)
      ? t('host.kpi.cpu.sub', {cores: info.cpu_cores||'?', threads: info.cpu_threads||'?'})
      : '-';
    const ramTotalGB = info.mem_total_bytes ? (info.mem_total_bytes/1073741824).toFixed(1) : null;
    const ramUsedGB  = (latest.mem_pct!=null && ramTotalGB) ? (ramTotalGB * latest.mem_pct/100).toFixed(1) : null;
    const ramSub = (ramUsedGB && ramTotalGB) ? `${ramUsedGB} / ${ramTotalGB} GB` : '-';

    // primeiro volume (C: tipicamente)
    const vol = (d.volumes && d.volumes[0]) || null;
    const diskPct = vol ? Math.round(vol.pct||0) : null;
    const diskUsed = vol ? (vol.total_bytes - vol.free_bytes) : null;
    const diskFree = vol ? vol.free_bytes : null;
    const diskLine = vol
      ? t('host.kpi.disk.used', {used: fmtBytes(diskUsed), total: fmtBytes(vol.total_bytes)})
      : t('host.kpi.disk.no_data');
    const diskFreeLine = vol ? t('host.kpi.disk.free', {free: fmtBytes(diskFree)}) : '-';

    // Prefere o uptime_sec_effective do servidor (que detecta gaps no checkin
    // do agente e corrige pra Windows Fast Startup). Fallback no cru.
    const uptimeSec = d.uptime_sec_effective!=null ? d.uptime_sec_effective
                    : (latest.uptime_sec!=null ? latest.uptime_sec : null);
    const uptimeStr = (d.source==='offline') ? '—' : fmtUptime(uptimeSec);
    const gapNote = d.uptime_source==='detected_gap'
      ? ` <span title="${t('host.kpi.uptime.gap.tooltip')}" style="color:var(--text-dim);font-size:10px">${t('host.kpi.uptime.gap')}</span>`
      : '';
    const uptimeSub = uptimeSec!=null
      ? t('host.kpi.uptime.since', {when: esc(d.uptime_since||'-')}) + gapNote
      : (d.source==='offline' ? t('host.kpi.uptime.offline') : '-');

    const navHtml = renderNavHtml();
    const procsCard = renderProcsCard(d);
    const sessionsCard = renderSessionsCard(d);
    const volumesExtra = renderExtraVolumes(d);
    const infoCard = renderInfoCard(d);

    const crumbGroup = info.classification==='server' ? t('host.crumb.servers') : t('host.crumb.workstations');
    const diskName = vol ? esc(vol.name) : 'C:';
    const html = `
      <div class="crumb">
        <a onclick="goBack()">${t('host.crumb.overview')}</a>
        <span class="crumb-sep">&rsaquo;</span>
        <a onclick="goBack()">${esc(crumbGroup)}${info.ou?' &middot; '+esc(info.ou):''}</a>
        <span class="crumb-sep">&rsaquo;</span>
        <span>${esc(HOSTNAME)}</span>
      </div>

      <div class="host-header">
        <a href="javascript:void(0)" class="back-btn" onclick="goBack()">&larr; ${t('host.back')}</a>
        <div class="host-title">
          <div class="host-name">
            <span>${esc(HOSTNAME)}</span>
            <span class="status-badge ${badge.cls}"><span class="status-dot"></span><span>${badge.text}</span></span>
          </div>
          <div class="host-meta">${metaLine}</div>
        </div>
        ${navHtml}
      </div>

      <div class="kpi-grid">
        <div class="kpi-card">
          <div class="kpi-label">${t('host.kpi.cpu')}</div>
          <div class="gauge-wrap">
            <svg class="gauge-svg" viewBox="0 0 130 74">
              <path d="M 12 66 A 53 53 0 0 1 118 66" fill="none" stroke="var(--panel-2)" stroke-width="11" stroke-linecap="round"/>
              <path id="cpu-arc" d="" fill="none" stroke="" stroke-width="11" stroke-linecap="round"/>
            </svg>
            <div class="kpi-value">${pct(latest.cpu_pct)}</div>
          </div>
          <div class="kpi-sub">${cpuSub}</div>
        </div>

        <div class="kpi-card">
          <div class="kpi-label">${t('host.kpi.memory')}</div>
          <div class="gauge-wrap">
            <svg class="gauge-svg" viewBox="0 0 130 74">
              <path d="M 12 66 A 53 53 0 0 1 118 66" fill="none" stroke="var(--panel-2)" stroke-width="11" stroke-linecap="round"/>
              <path id="ram-arc" d="" fill="none" stroke="" stroke-width="11" stroke-linecap="round"/>
            </svg>
            <div class="kpi-value">${pct(latest.mem_pct)}</div>
          </div>
          <div class="kpi-sub">${ramSub}</div>
        </div>

        <div class="kpi-card wide">
          <div class="kpi-label" style="text-align:center">${t('host.kpi.disk', {name: diskName})}</div>
          <div class="disk-huge-wrap">
            <div class="kpi-value">${diskPct!=null?diskPct+'%':'-'}</div>
            <div class="kpi-sub">${diskLine}</div>
          </div>
          <div style="width:100%">
            <div class="disk-bar"><div class="disk-bar-fill" style="width:${diskPct||0}%"></div></div>
            <div class="disk-stats"><span>${diskFreeLine}</span><span>${diskPct!=null?t('host.kpi.disk.pct_free',{pct:(100-diskPct)}):''}</span></div>
          </div>
        </div>

        <div class="kpi-card">
          <div class="kpi-label">${t('host.kpi.uptime')}</div>
          <div style="flex:1;display:flex;align-items:center"><div class="kpi-value">${uptimeStr}</div></div>
          <div class="kpi-sub">${uptimeSub}</div>
        </div>
      </div>

      ${sessionsCard}

      ${volumesExtra}

      <div class="charts-grid">
        <div class="chart-card">
          <div class="chart-header">
            <div class="chart-title"><span class="dot"></span>${t('host.kpi.cpu')}</div>
            <div class="chart-range" id="cpu-range">
              <button class="range-btn ${RANGE.cpu==='2h'?'active':''}" onclick="setRange('cpu','2h')">2h</button>
              <button class="range-btn ${RANGE.cpu==='24h'?'active':''}" onclick="setRange('cpu','24h')">24h</button>
              <button class="range-btn ${RANGE.cpu==='7d'?'active':''}" onclick="setRange('cpu','7d')">7d</button>
            </div>
          </div>
          <svg class="chart-svg" id="cpu-chart" viewBox="0 0 400 170" preserveAspectRatio="none"></svg>
        </div>
        <div class="chart-card">
          <div class="chart-header">
            <div class="chart-title ram"><span class="dot"></span>${t('host.kpi.memory')}</div>
            <div class="chart-range" id="ram-range">
              <button class="range-btn ${RANGE.ram==='2h'?'active':''}" onclick="setRange('ram','2h')">2h</button>
              <button class="range-btn ${RANGE.ram==='24h'?'active':''}" onclick="setRange('ram','24h')">24h</button>
              <button class="range-btn ${RANGE.ram==='7d'?'active':''}" onclick="setRange('ram','7d')">7d</button>
            </div>
          </div>
          <svg class="chart-svg" id="ram-chart" viewBox="0 0 400 170" preserveAspectRatio="none"></svg>
        </div>
      </div>

      <div class="bottom-grid">
        ${procsCard}
        ${infoCard}
      </div>

      <div id="crash-card-slot" style="margin-top:12px"></div>

      <div class="table-card" style="margin-top:12px">
        <div class="table-title" style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px">
          <div>${t('host.events.title')} <span class="subtle" id="events-meta" style="margin-left:8px;color:var(--text-dim);font-size:12px;font-weight:400"></span></div>
          <div style="display:flex;gap:6px;align-items:center;font-size:12px">
            <label style="color:var(--text-dim)">${t('host.events.sev_label')}</label>
            <select id="events-sev-filter" onchange="reloadHostEvents()" style="background:var(--panel);color:var(--text);border:1px solid var(--border);border-radius:4px;padding:3px 6px">
              <option value="">${t('host.events.sev.all')}</option>
              <option value="crit">${t('host.events.sev.crit')}</option>
              <option value="warn">${t('host.events.sev.warn')}</option>
              <option value="info">${t('host.events.sev.info')}</option>
              <option value="ok">${t('host.events.sev.ok')}</option>
            </select>
            <button class="icon-btn" onclick="reloadHostEvents()" title="${t('host.events.reload')}">&#x21bb;</button>
          </div>
        </div>
        <ul class="event-list" id="host-event-list" style="margin:0;padding:0;list-style:none">
          <li style="padding:12px 16px;color:var(--text-dim);font-size:12px">${t('common.loading')}</li>
        </ul>
        <div id="host-events-more" style="text-align:center;padding:10px;display:none">
          <button class="icon-btn" onclick="loadMoreHostEvents()" style="font-size:12px">${t('host.events.load_more')}</button>
        </div>
      </div>
    `;
    document.getElementById('page-root').innerHTML = html;

    // gauges
    gaugePath('cpu-arc', latest.cpu_pct);
    gaugePath('ram-arc', latest.mem_pct);

    // charts (rodar separado - busca historico)
    reloadChart('cpu');
    reloadChart('ram');

    // Eventos (lazy - roda sem bloquear o render inicial)
    reloadHostEvents();
    // Diagnostico de travamento (lazy)
    reloadCrashAnalysis();
  }

  function _loggedAgo(epochSec){
    if(!epochSec) return '';
    const s = Math.max(0, Math.floor(Date.now()/1000 - epochSec));
    if(s<60) return t('host.sess.logged.sec', {n:s});
    if(s<3600) return t('host.sess.logged.min', {n:Math.floor(s/60)});
    if(s<86400) return t('host.sess.logged.hour', {n:Math.floor(s/3600)});
    return t('host.sess.logged.day', {n:Math.floor(s/86400)});
  }
  function _loggedWhen(epochSec){
    if(!epochSec) return '';
    try{
      const dt = new Date(epochSec*1000);
      const dd = String(dt.getDate()).padStart(2,'0');
      const mm = String(dt.getMonth()+1).padStart(2,'0');
      const hh = String(dt.getHours()).padStart(2,'0');
      const mi = String(dt.getMinutes()).padStart(2,'0');
      return t('host.sess.since', {date: `${dd}/${mm} ${hh}:${mi}`});
    }catch(e){ return ''; }
  }
  function _termLabel(term){
    if(!term) return '';
    if(/^rdp/i.test(term)) return 'RDP';
    if(/console/i.test(term)) return 'console';
    return term;
  }

  function renderSessionBadge(d){
    // Compacto, aparece na linha de meta do header. Nao mostra nada se host
    // offline ou se o agente ainda nao enviou /session (v1.1 ou anterior).
    if(d.source === 'offline') return '';
    if(d.sessions == null) return ''; // agente antigo
    const s = d.sessions || [];
    if(s.length === 0){
      return `<span class="sess-none">${t('host.sess.none')}</span>`;
    }
    if(s.length === 1){
      const u = s[0];
      const term = _termLabel(u.terminal);
      const ago  = _loggedAgo(u.logged_at);
      return `<span class="sess-badge"><span class="user-ic">&#128100;</span><b>${esc(u.name)}</b>${term?' <span class="term">('+esc(term)+')</span>':''}${ago?' <span class="term">&middot; '+ago+'</span>':''}</span>`;
    }
    const names = s.map(u=>esc(u.name)).join(', ');
    return `<span class="sess-badge"><span class="user-ic">&#128100;</span><b>${t('host.sess.multi', {n: s.length})}</b> ${names}</span>`;
  }

  function renderSessionsCard(d){
    // Card so aparece quando tem >=2 sessoes (pra detalhe fica no info-grid)
    if(d.source === 'offline') return '';
    const s = d.sessions || [];
    if(s.length < 2) return '';
    const items = s.map(u => {
      const initial = esc((u.name||'?').substring(0,1).toUpperCase());
      const term = _termLabel(u.terminal);
      const when = _loggedWhen(u.logged_at);
      const ago  = _loggedAgo(u.logged_at);
      return `<div class="sess-item">
        <div class="sess-ic">${initial}</div>
        <div class="sess-info">
          <div class="sess-name">${esc(u.name)}</div>
          <div class="sess-meta">${term?esc(term)+' &middot; ':''}${ago}${when?' &middot; '+when:''}</div>
        </div>
      </div>`;
    }).join('');
    return `<div class="sessions-card">
      <div class="sessions-card-title">${t('host.sess.card.title')} <span class="subtle" style="text-transform:none;letter-spacing:0;font-weight:400">(${s.length})</span></div>
      <div class="sessions-list">${items}</div>
    </div>`;
  }

  function renderNetworkDevicePage(d){
    // Layout generico pra qualquer dispositivo de rede que nao seja server/
    // workstation. Sem gauges, charts, processos, sessoes - esses dispositivos
    // nao rodam agente nem respondem WMI. Mostramos: status (online/offline),
    // ping, fabricante/modelo (quando disponivel), IP/MAC, setor.
    //
    // d.source eh 'ping' (respondendo) ou 'offline'. Fonte: hosts.status,
    // atualizado por ping_loop (5min) e por /api/hosts/{id}/ping on-demand.
    const info = d.info || {};
    const meta = classMeta(info.classification);
    // Breadcrumb plural: busca em host.crumb.plural.<classe>; se nao achar, usa
    // o label singular da propria classe como fallback (ex: iot nao tem plural).
    const pluralKey = 'host.crumb.plural.' + info.classification;
    const pluralCandidate = t(pluralKey);
    const breadcrumbPlural = (pluralCandidate && pluralCandidate !== pluralKey)
      ? pluralCandidate : meta.label;

    const isOffline = d.source === 'offline';
    const navHtml = renderNavHtml();

    let statusLine, badgeCls;
    if(isOffline){
      badgeCls = 'offline';
      statusLine = d.offline_for_sec!=null
        ? t('host.badge.offline_for', {dur: fmtUptime(d.offline_for_sec)})
        : t('host.status.down');
    } else {
      badgeCls = 'online';
      statusLine = t('host.badge.ping_up');
    }
    const hostId = d.host_id || null;

    const lastSeen = info.last_seen ? fmtRelFromIso(info.last_seen) : '-';
    const firstSeen = info.first_seen || '-';
    // Prioridade: manufacturer (do agente WMI) > mac_vendor (do OUI, v1.8.0+) > heuristica no hostname
    const vendor = info.manufacturer || info.mac_vendor || _vendorFromHostname(HOSTNAME, info.classification) || '-';

    // Nota de monitoramento especifica por tipo
    const monitoringNote = _monitoringNote(info.classification);

    const statusHtml = isOffline
      ? `<span style="color:var(--err)">${t('host.status.down')}</span>`
      : `<span style="color:var(--ok)">${t('host.status.up')}</span>`;
    const ipLastSuffix = isOffline ? ` <span style="color:var(--text-dim)">${t('host.info.ip.last')}</span>` : '';
    const html = `
      <div class="crumb">
        <a onclick="goBack()">${t('host.crumb.overview')}</a>
        <span class="crumb-sep">&rsaquo;</span>
        <a onclick="goBack()">${esc(breadcrumbPlural)}${info.ou?' &middot; '+esc(info.ou):''}</a>
        <span class="crumb-sep">&rsaquo;</span>
        <span>${esc(HOSTNAME)}</span>
      </div>

      <div class="host-header">
        <a href="javascript:void(0)" class="back-btn" onclick="goBack()">&larr; ${t('host.back')}</a>
        <div class="host-title">
          <div class="host-name">
            <span>${esc(HOSTNAME)}</span>
            <span class="status-badge ${badgeCls}"><span class="status-dot"></span><span>${statusLine}</span></span>
          </div>
          <div class="host-meta"><b>${esc(meta.label)}${info.ou?' &middot; '+esc(info.ou):''}</b> &middot; ${t('host.net.last_contact')} ${lastSeen}</div>
        </div>
        ${navHtml}
      </div>

      <div style="background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:20px;box-shadow:var(--shadow);margin-bottom:16px">
        <div style="display:flex;align-items:center;gap:20px;flex-wrap:wrap">
          <div style="width:72px;height:72px;background:var(--brand-soft);border-radius:14px;display:flex;align-items:center;justify-content:center;font-size:36px;color:var(--brand-light);flex-shrink:0">${meta.icon}</div>
          <div style="flex:1;min-width:240px">
            <div style="font-size:20px;font-weight:700;letter-spacing:-.4px">${esc(vendor)}</div>
            <div style="color:var(--text-dim);font-size:13px;margin-top:4px">
              IP <b style="color:var(--text)">${esc(info.ip||'-')}</b>
              &middot; MAC <b style="color:var(--text)">${esc(info.mac||'-')}</b>
            </div>
          </div>
          <div style="text-align:right">
            <div style="font-size:10.5px;color:var(--text-dim);text-transform:uppercase;letter-spacing:.8px;font-weight:700;margin-bottom:4px">${t('host.net.status_label')}</div>
            <div id="ping-status-txt" style="font-size:18px;font-weight:700">${statusHtml}</div>
            <button class="icon-btn" style="margin-top:8px" onclick="pingNow(${hostId})" id="ping-btn">&#128269; ${t('host.ping.now')}</button>
            <div id="ping-result" style="font-size:11px;color:var(--text-dim);margin-top:4px;min-height:14px"></div>
          </div>
        </div>
      </div>

      <div style="background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:16px 20px;box-shadow:var(--shadow);margin-bottom:16px">
        <div style="font-weight:600;font-size:13px;color:var(--text-dim);text-transform:uppercase;letter-spacing:.5px;margin-bottom:12px">${t('host.net.info_section')}</div>
        <div class="info-grid">
          <div class="info-label">${t('host.net.hostname')}</div><div class="info-value">${esc(HOSTNAME)}${info.domain?'.'+esc(info.domain):''}</div>
          <div class="info-label">${t('host.net.type')}</div><div class="info-value">${esc(meta.label)}</div>
          <div class="info-label">${t('host.net.ip')}</div><div class="info-value">${esc(info.ip||'-')}${ipLastSuffix}</div>
          <div class="info-label">${t('host.net.mac')}</div><div class="info-value">${esc(info.mac||'-')}</div>
          <div class="info-label">${t('host.net.vendor')}</div><div class="info-value">${esc(vendor)}</div>
          <div class="info-label">${t('host.net.model')}</div><div class="info-value">${esc(info.model||'-')}</div>
          <div class="info-label">${t('host.net.sector')}</div><div class="info-value">${esc(info.ou||'-')}</div>
          <div class="info-label">${t('host.net.first_seen')}</div><div class="info-value">${esc(firstSeen)}</div>
          <div class="info-label">${t('host.net.last_contact')}</div><div class="info-value">${esc(info.last_seen||'-')} (${lastSeen})</div>
        </div>
      </div>

      ${monitoringNote}
    `;
    document.getElementById('page-root').innerHTML = html;
  }

  function _vendorFromHostname(name, kind){
    // Heuristica simples pra inferir fabricante do nome DNS, quando o OUI/MAC
    // nao da (SNMP fica pra uma proxima versao). Palavras conhecidas por tipo.
    const n = (name||'').toUpperCase();
    const vendorsByKind = {
      printer:      ['HP','LEXMARK','KYOCERA','XEROX','EPSON','BROTHER','CANON','RICOH','ZEBRA','SAMSUNG'],
      switch:       ['CISCO','JUNIPER','HP','DELL','TP-LINK','TPLINK','UBIQUITI','UNIFI','MIKROTIK','NETGEAR','ARUBA'],
      router:       ['MIKROTIK','CISCO','UBIQUITI','UNIFI','EDGEROUTER','TPLINK'],
      firewall:     ['FORTIGATE','SOPHOS','PFSENSE','WATCHGUARD','SONICWALL','PALOALTO'],
      access_point: ['UNIFI','UBIQUITI','MIKROTIK','ARUBA','CISCO','RUCKUS','TPLINK'],
      nas:          ['SYNOLOGY','QNAP','TRUENAS','FREENAS'],
      camera:       ['HIKVISION','DAHUA','INTELBRAS','VIVOTEK','AXIS'],
      dvr:          ['HIKVISION','DAHUA','INTELBRAS','VIVOTEK'],
      access_control:['INTELBRAS','HIKVISION','TOPDATA','HENRY','CONTROL-ID','CONTROLID','ZKTECO','DIMEP','MADIS','MINMOE'],
      voip:         ['YEALINK','GRANDSTREAM','CISCO','POLYCOM'],
      smartphone:   ['IPHONE','ANDROID','GALAXY','XIAOMI','MOTO'],
      raspberry_pi: ['RASPBERRY','RASPI','RPI'],
    };
    const list = vendorsByKind[kind] || [];
    for(const v of list){ if(n.indexOf(v) >= 0) return v; }
    return '';
  }

  function _monitoringNote(kind){
    const base = 'style="background:var(--panel-2);border:1px dashed var(--border);border-radius:10px;padding:16px;color:var(--text-dim);font-size:12px;line-height:1.5"';
    // Busca via i18n: host.monitoring.<kind>.title / .body
    // Com fallback para host.monitoring.default.*
    const titleKey = 'host.monitoring.' + kind + '.title';
    const bodyKey  = 'host.monitoring.' + kind + '.body';
    let title = t(titleKey);
    let body  = t(bodyKey);
    if(title === titleKey){ title = t('host.monitoring.default.title'); }
    if(body  === bodyKey ){ body  = t('host.monitoring.default.body');  }
    return `<div ${base}><b style="color:var(--text)">${title}</b><br>${body}</div>`;
  }

  function renderExtraVolumes(d){
    if(!d.volumes || d.volumes.length <= 1) return '';
    const extras = d.volumes.slice(1);
    const inner = extras.map(v => {
      const p = Math.round(v.pct||0);
      const used = v.total_bytes - v.free_bytes;
      return `<div style="background:var(--panel);border:1px solid var(--border);border-radius:10px;padding:14px;box-shadow:var(--shadow)">
        <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:6px">
          <div style="font-weight:600">${t('host.kpi.disk', {name: esc(v.name)})}</div>
          <div style="font-variant-numeric:tabular-nums;color:var(--text-dim);font-size:12px">${fmtBytes(used)} / ${fmtBytes(v.total_bytes)}</div>
        </div>
        <div class="disk-bar"><div class="disk-bar-fill" style="width:${p}%"></div></div>
        <div class="disk-stats"><span>${t('host.kpi.disk.free', {free: fmtBytes(v.free_bytes)})}</span><span>${p}%</span></div>
      </div>`;
    }).join('');
    return `<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px;margin-bottom:16px">${inner}</div>`;
  }

  function renderProcsCard(d){
    const procs = d.top_procs || [];
    let body = '';
    if(d.source==='agent' && procs.length){
      body = procs.map(p => {
        const cpu = Number(p.cpu||0);
        const ram = Number(p.ram_mb||0);
        return `<tr>
          <td class="proc-name">${esc(p.name)}</td>
          <td class="num"><span class="proc-bar"><span class="proc-bar-fill" style="width:${Math.min(100,cpu*7)}%"></span></span>${cpu.toFixed(1)}%</td>
          <td class="num">${ram} MB</td>
          <td class="num" style="color:var(--text-dim)">${p.pid||''}</td>
        </tr>`;
      }).join('');
    } else if(d.source==='wmi'){
      body = `<tr><td colspan="4" class="empty-state"><b>${t('host.procs.wmi.empty.title')}</b><br>${t('host.procs.wmi.empty.hint')}</td></tr>`;
    } else if(d.source==='offline'){
      body = `<tr><td colspan="4" class="empty-state"><b>${t('host.procs.offline.title')}</b><br>${t('host.procs.offline.hint')}</td></tr>`;
    } else {
      body = `<tr><td colspan="4" class="empty-state">${t('host.procs.pending')}</td></tr>`;
    }
    const subtle = d.source==='agent'
      ? t('host.procs.src.agent', {ago: fmtRelFromIso(d.updated_at)})
      : d.source==='wmi' ? t('host.procs.src.wmi')
      : '';
    return `<div class="table-card">
      <div class="table-title">${t('host.procs.title')} <span class="subtle">${subtle}</span></div>
      <div style="overflow-x:auto">
        <table>
          <thead><tr><th>${t('host.procs.col.name')}</th><th style="text-align:right">${t('host.procs.col.cpu')}</th><th style="text-align:right">${t('host.procs.col.ram')}</th><th style="text-align:right">${t('host.procs.col.pid')}</th></tr></thead>
          <tbody>${body}</tbody>
        </table>
      </div>
    </div>`;
  }

  function renderInfoCard(d){
    const i = d.info || {};
    const hostId = d.host_id || null;  // usado pelo botao "testar WMI"
    const agente = d.agent
      ? t('host.info.agent.active', {
          ver: esc(d.agent.version||'?'),
          ago: fmtRelFromIso(d.agent.last_checkin)
        })
      : t('host.info.agent.none') + (d.source==='wmi'?' &middot; ' + t('host.info.agent.wmi'):'');
    // Formata sessoes pra info-grid
    let sessVal;
    if(d.sessions == null){
      sessVal = `<span style="color:var(--text-dim)">${t('host.info.sessions.off')}</span>`;
    } else if(!d.sessions.length){
      sessVal = `<span style="color:var(--text-dim)">${t('host.info.sessions.none')}</span>`;
    } else {
      sessVal = d.sessions.map(u => {
        const term = _termLabel(u.terminal);
        const when = _loggedWhen(u.logged_at);
        return `<b>${esc(u.name)}</b>${term?' <span style="color:var(--text-dim)">('+esc(term)+')</span>':''}${when?' <span style="color:var(--text-dim)">'+when+'</span>':''}`;
      }).join('<br>');
    }
    const classLabel = (i.classification==='server' ? t('class.server') : t('class.workstation'))
                     + (i.ou?' &middot; '+i.ou:'');
    const rows = [
      [t('host.info.hostname'), esc(HOSTNAME) + (i.domain?'.'+esc(i.domain):'')],
      [t('host.info.ip'), esc(i.ip||'-') + (d.source==='offline'?' <span style="color:var(--text-dim)">'+t('host.info.ip.last')+'</span>':'')],
      [t('host.info.mac'), esc(i.mac||'-')],
      [t('host.info.system'), esc(i.os||'-')],
      [t('host.info.vendor'), esc(i.manufacturer || i.mac_vendor || '-') + (i.mac_vendor && !i.manufacturer ? ' <span style="color:var(--text-dim);font-size:11px">'+t('host.info.vendor.via_mac')+'</span>' : '')],
      [t('host.info.cpu'), (function(){
        const hasModel = !!(i.cpu_model && i.cpu_model.trim());
        const cores = i.cpu_cores||'?';
        const threads = i.cpu_threads||'?';
        return (hasModel ? esc(i.cpu_model) : '<span style="color:var(--text-dim)">'+t('host.info.cpu.unknown')+'</span>')
             + ((i.cpu_cores||i.cpu_threads) ? ' &middot; '+t('host.info.cpu.ct',{cores:cores,threads:threads}) : '');
      })()],
      [t('host.info.ram'), i.mem_total_bytes ? fmtBytes(i.mem_total_bytes) : '-'],
      [t('host.info.sessions'), sessVal],
      [t('host.info.agent'), agente],
      [t('host.info.class'), esc(classLabel)],
      [t('host.info.first_seen'), esc(i.first_seen||'-')],
    ];
    return `<div class="table-card">
      <div class="table-title">${t('host.info.title')}</div>
      <div class="info-grid">
        ${rows.map(([l,v])=>`<div class="info-label">${l}</div><div class="info-value">${v}</div>`).join('')}
      </div>
      <div class="label-section">
        <div class="label-section-title">${t('host.label.title')} <span style="font-weight:400;color:var(--text-dim);font-size:12px">${t('host.label.title.sub')}</span></div>
        <div class="label-section-body">
          <div id="label-preview-slot" class="label-preview-slot">
            <div style="color:var(--text-dim);font-size:12px">${t('host.label.preview')}</div>
          </div>
          <div class="label-actions">
            <button class="lbl-btn lbl-btn-primary" onclick="openLabelPage('compact')">${t('host.label.btn.compact')}</button>
            <button class="lbl-btn lbl-btn-secondary" onclick="openLabelPage('a4_single')">${t('host.label.btn.a4')}</button>
            <div style="font-size:11px;color:var(--text-dim);margin-top:4px">
              ${t('host.label.hint.print')}
            </div>
          </div>
        </div>
      </div>
    </div>`;
  }

  async function loadLabelPreview(){
    try {
      const r = await fetch('/api/host/'+encodeURIComponent(HOSTNAME)+'/label_preview');
      if(!r.ok) throw new Error('HTTP '+r.status);
      const html = await r.text();
      const slot = document.getElementById('label-preview-slot');
      if(slot) slot.innerHTML = html;
    } catch(e){
      const slot = document.getElementById('label-preview-slot');
      if(slot) slot.innerHTML = '<div style="color:#c00;font-size:12px">' + t('host.label.error', {err: e.message}) + '</div>';
    }
  }

  function openLabelPage(fmt){
    window.open('/host/'+encodeURIComponent(HOSTNAME)+'/label?fmt='+encodeURIComponent(fmt), '_blank');
  }

  // ---------------- Historico de eventos do host ----------------
  const EVENTS_PAGE_SIZE = 100;
  let _eventsLoaded = 0;     // quantos ja foram carregados (pra "carregar mais")
  let _eventsTotal  = 0;     // total disponivel (vem do server)

  async function reloadHostEvents(){
    _eventsLoaded = 0;
    const list = document.getElementById('host-event-list');
    const more = document.getElementById('host-events-more');
    const meta = document.getElementById('events-meta');
    if(list) list.innerHTML = '<li style="padding:12px 16px;color:var(--text-dim);font-size:12px">' + t('common.loading') + '</li>';
    if(more) more.style.display = 'none';
    try {
      const sev = document.getElementById('events-sev-filter').value;
      const params = new URLSearchParams();
      params.set('limit', EVENTS_PAGE_SIZE);
      params.set('offset', 0);
      if(sev) params.set('severity', sev);
      const r = await api('/api/host/'+encodeURIComponent(HOSTNAME)+'/events?'+params.toString());
      _eventsTotal = r.total || 0;
      // Meta: "N total  ·  ultimos 30d: crit: X / warn: Y / info: Z"
      const sevs = r.severities || {};
      const parts = [];
      if(sevs.crit) parts.push('<span style="color:var(--crit,#dc2626)">crit: '+sevs.crit+'</span>');
      if(sevs.warn) parts.push('<span style="color:var(--warn,#eab308)">warn: '+sevs.warn+'</span>');
      if(sevs.ok)   parts.push('<span style="color:var(--ok,#22c55e)">ok: '+sevs.ok+'</span>');
      if(sevs.info) parts.push('info: '+sevs.info);
      const sevStr = parts.length ? ' &middot; ' + t('host.events.meta.last30') + ' ' + parts.join(' / ') : '';
      if(meta) meta.innerHTML = t('host.events.meta', {n: _eventsTotal}) + sevStr;
      renderHostEvents(r.events || [], true);
    } catch(e){
      if(list) list.innerHTML = '<li style="padding:12px 16px;color:var(--err,#dc2626);font-size:12px">' + t('common.error') + ': '+esc(e.message)+'</li>';
      if(meta) meta.innerHTML = '';
    }
  }

  async function loadMoreHostEvents(){
    try {
      const sev = document.getElementById('events-sev-filter').value;
      const params = new URLSearchParams();
      params.set('limit', EVENTS_PAGE_SIZE);
      params.set('offset', _eventsLoaded);
      if(sev) params.set('severity', sev);
      const r = await api('/api/host/'+encodeURIComponent(HOSTNAME)+'/events?'+params.toString());
      renderHostEvents(r.events || [], false);
    } catch(e){
      alert(t('common.error') + ': ' + e.message);
    }
  }

  function renderHostEvents(events, replace){
    const list = document.getElementById('host-event-list');
    const more = document.getElementById('host-events-more');
    if(!list) return;
    if(replace && !events.length){
      list.innerHTML = '<li><div class="events-empty">' + t('host.events.empty') + '</div></li>';
      if(more) more.style.display = 'none';
      return;
    }
    const itemsHtml = events.map(ev => {
      const sev = (ev.severity || 'info').toLowerCase();
      const src = ev.source || '-';
      return '<li>'
        + '<span class="ev-time">'+fmtDateTime(ev.ts)+'</span>'
        + '<span class="ev-sev '+sev+'">'+sev.toUpperCase()+'</span>'
        + '<span class="ev-src" title="'+esc(src)+'">'+esc(src)+'</span>'
        + '<span class="ev-msg">'+esc(ev.message||'')+'</span>'
        + '</li>';
    }).join('');
    if(replace){
      list.innerHTML = itemsHtml;
    } else {
      list.insertAdjacentHTML('beforeend', itemsHtml);
    }
    _eventsLoaded += events.length;
    if(more) more.style.display = (_eventsLoaded < _eventsTotal) ? 'block' : 'none';
  }

  // ---------------- Diagnostico de travamento ----------------
  async function reloadCrashAnalysis(){
    const slot = document.getElementById('crash-card-slot');
    if(!slot) return;
    try {
      const r = await api('/api/host/'+encodeURIComponent(HOSTNAME)+'/crash_analysis');
      if(!r.has_crash){
        // Mostra card informativo em verde/neutro em vez de esconder
        slot.innerHTML = renderNoCrashCard(r);
        return;
      }
      slot.innerHTML = renderCrashCard(r);
    } catch(e){
      slot.innerHTML = '<div class="crash-no">' + t('host.crash.load_error', {err: esc(e.message)}) + '</div>';
    }
  }

  function renderNoCrashCard(r){
    // Backend pode mandar reason em qualquer idioma ou vazio: deixa como veio
    // (texto do servidor), mas o fallback usa i18n.
    const reason = r.reason || t('host.crash.none.title').replace(/^.\s*/,'');
    const points = r.points_analyzed;
    const biggestGap = r.biggest_gap_sec;
    let extra = '';
    if(points !== undefined){
      let line = t('host.crash.none.points', {n: points});
      if(biggestGap > 0){
        line += ' &middot; ' + t('host.crash.none.gap', {min: Math.round(biggestGap/60)});
      }
      extra = '<div style="font-size:11px;color:var(--text-dim);margin-top:6px">' + line + '</div>';
    }
    return '<div class="no-crash-card">'
         + '<div class="no-crash-title">' + t('host.crash.none.title') + '</div>'
         + '<div class="no-crash-sub">'+esc(reason)+'</div>'
         + extra
         + '</div>';
  }

  function renderCrashCard(c){
    const gapMin = Math.round(c.gap_duration_sec / 60);
    const gapStr = gapMin < 60 ? gapMin+'min' : Math.floor(gapMin/60)+'h '+(gapMin%60)+'min';
    const crashAt = fmtDateTime(c.crash_at);
    const recoveredAt = fmtDateTime(c.recovered_at);

    // Metricas antes
    const mb = c.metrics_before || {};
    const statCard = (label, summary, unit) => {
      if(!summary){
        return '<div class="crash-stat"><div class="crash-stat-label">'+label+'</div>'
             + '<div class="crash-stat-value" style="color:var(--text-dim)">-</div>'
             + '<div class="crash-stat-sub">' + t('host.crash.stat.nodata') + '</div></div>';
      }
      let klass = '';
      if(summary.max >= 90) klass = ' critical';
      else if(summary.max >= 75) klass = ' hot';
      return '<div class="crash-stat'+klass+'">'
           + '<div class="crash-stat-label">'+label+'</div>'
           + '<div class="crash-stat-value">'+summary.max+unit+'</div>'
           + '<div class="crash-stat-sub">' + t('host.crash.stat.avg', {avg: summary.avg, unit: unit, n: summary.n}) + '</div>'
           + '</div>';
    };
    let statsHtml = statCard(t('host.crash.stat.cpu'), mb.cpu_pct, '%')
                  + statCard(t('host.crash.stat.ram'), mb.mem_pct, '%');
    // Disco
    const disks = c.disks_before || {};
    const diskKeys = Object.keys(disks).sort();
    for(const k of diskKeys){
      const diskName = (k.match(/^disk_(.+?)_pct$/)||[])[1] || k;
      const val = disks[k];
      const asSum = {max: Math.round(val), avg: Math.round(val), n: 1};
      statsHtml += statCard(t('host.crash.stat.disk', {name: diskName.toUpperCase()}), asSum, '%');
    }

    // Processos antes
    let procsHtml = '';
    if(c.procs_snapshot && c.procs_snapshot.length){
      const rows = c.procs_snapshot.slice(0, 10).map(p =>
        '<tr>'
         + '<td>'+esc(p.name||'?')+'</td>'
         + '<td style="text-align:right">'+(p.cpu!=null?p.cpu.toFixed(1):'-')+'%</td>'
         + '<td style="text-align:right">'+(p.ram_mb!=null?Math.round(p.ram_mb):'-')+' MB</td>'
         + '<td style="text-align:right">'+(p.pid||'-')+'</td>'
         + '</tr>'
      ).join('');
      procsHtml = '<div class="crash-section-title">' + t('host.crash.procs.title') + ' '
                + '<span style="font-weight:400;text-transform:none;color:var(--text-dim)">('+fmtDateTime(c.procs_snapshot_ts)+')</span></div>'
                + '<div class="crash-procs"><table>'
                + '<thead><tr><th>'+t('host.procs.col.name')+'</th><th style="text-align:right">'+t('host.procs.col.cpu')+'</th><th style="text-align:right">'+t('host.procs.col.ram')+'</th><th style="text-align:right">'+t('host.procs.col.pid')+'</th></tr></thead>'
                + '<tbody>'+rows+'</tbody></table></div>';
    }

    // Winlog events
    let winlogHtml = '';
    if(c.winlog_events && c.winlog_events.length){
      const rows = c.winlog_events.map(ev => {
        const sev = (ev.severity||'info').toLowerCase();
        return '<li>'
             + '<span class="ev-time">'+fmtDateTime(ev.ts)+'</span>'
             + '<span class="ev-sev '+sev+'">'+sev.toUpperCase()+'</span>'
             + '<span class="ev-src" title="'+esc(ev.source||'')+'">'+esc((ev.source||'').replace('winlog_',''))+'</span>'
             + '<span class="ev-msg">'+esc(ev.message||'')+'</span>'
             + '</li>';
      }).join('');
      winlogHtml = '<div class="crash-section-title">' + t('host.crash.winlog.title') + ' '
                 + '<span style="font-weight:400;text-transform:none;color:var(--text-dim)">(' + t('host.crash.winlog.count', {n: c.winlog_count}) + ')</span></div>'
                 + '<ul class="event-list crash-winlog">'+rows+'</ul>';
    } else {
      winlogHtml = '<div class="crash-section-title">' + t('host.crash.winlog.empty.title') + '</div>'
                 + '<div style="font-size:12px;color:var(--text-dim);padding:6px 0">'
                 + t('host.crash.winlog.empty.body')
                 + '</div>';
    }

    return ''
      + '<div class="crash-card">'
      + '<div class="crash-card-title">' + t('host.crash.title') + '</div>'
      + '<div class="crash-when">' + t('host.crash.when', {from: '<b>'+crashAt+'</b>', to: '<b>'+recoveredAt+'</b>', dur: '<b>'+gapStr+'</b>'}) + '</div>'
      + '<div class="crash-grid">'+statsHtml+'</div>'
      + procsHtml
      + winlogHtml
      + '</div>';
  }

  function fmtDateTime(ts){
    if(!ts) return '-';
    // Converte UTC do banco pra local
    const d = new Date(ts.replace(' ','T') + (ts.endsWith('Z')?'':'Z'));
    if(isNaN(d.getTime())) return esc(ts);
    const pad = n => String(n).padStart(2,'0');
    return pad(d.getDate())+'/'+pad(d.getMonth()+1)+' '+pad(d.getHours())+':'+pad(d.getMinutes())+':'+pad(d.getSeconds());
  }


  function renderNavHtml(){
    const list = STATE.listCtx || {hosts:[], label:''};
    const total = list.hosts.length;
    const idx = STATE.currentIdx;
    const navLabel = total
      ? t('host.nav.label', {idx: `<b>${idx+1}</b>`, total: total}) + (list.label?' &middot; '+esc(list.label):'')
      : '';
    const prevDisabled = total<2 ? 'disabled' : '';
    const nextDisabled = total<2 ? 'disabled' : '';
    if(!total) return '<div class="host-nav"></div>';
    return `<div class="host-nav">
      <button class="nav-arrow" title="${t('host.nav.prev')}" onclick="navHost(-1)" ${prevDisabled}>&lsaquo;</button>
      <div class="nav-label">${navLabel}</div>
      <button class="nav-arrow" title="${t('host.nav.next')}" onclick="navHost(1)" ${nextDisabled}>&rsaquo;</button>
    </div>`;
  }

  async function reloadChart(which){
    const metric = which==='cpu' ? 'cpu_pct' : 'mem_pct';
    const range = RANGES[RANGE[which]] || RANGES['2h'];
    try{
      const hist = await api('/api/host/'+encodeURIComponent(HOSTNAME)+'/history?metric='+metric+'&hours='+range.hours);
      const series = (hist||[]).map(p => p.value);
      const colorVar = which==='cpu' ? '--brand' : '--brand-light';
      // cut: se offline, marca o ultimo ponto antes do silencio
      let cut = null;
      if(STATE.hostOverview && STATE.hostOverview.source==='offline' && series.length>1){
        cut = series.length-1;
      }
      renderChart(which+'-chart', series, colorVar, range.x, cut);
    }catch(e){
      renderChart(which+'-chart', [], which==='cpu'?'--brand':'--brand-light', range.x, null);
    }
  }

  function setRange(which, r){
    RANGE[which] = r;
    document.querySelectorAll('#'+which+'-range .range-btn').forEach((b,i)=>{
      b.classList.toggle('active', ['2h','24h','7d'][i]===r);
    });
    reloadChart(which);
  }

  async function loadNavigationContext(){
    try{
      const qs = new URLSearchParams();
      if(FILTER['class']) qs.set('class', FILTER['class']);
      if(FILTER.status)   qs.set('status', FILTER.status);
      if(FILTER.q)        qs.set('q', FILTER.q);
      const res = await api('/api/hosts/list?'+qs.toString());
      STATE.listCtx = res;
      STATE.currentIdx = (res.hosts||[]).indexOf(HOSTNAME);
    }catch(e){
      STATE.listCtx = {hosts:[], label:''};
      STATE.currentIdx = -1;
    }
  }

  function navHost(dir){
    const list = STATE.listCtx;
    if(!list || !list.hosts.length) return;
    let next = STATE.currentIdx + dir;
    if(next < 0) next = list.hosts.length - 1;
    if(next >= list.hosts.length) next = 0;
    const target = list.hosts[next];
    if(!target || target === HOSTNAME) return;
    const qs = window.location.search || '';
    window.location.href = '/host/' + encodeURIComponent(target) + qs;
  }

  function goBack(){
    // tenta voltar; se nao tiver historia, vai pra overview
    if(window.history.length > 1) window.history.back();
    else window.location.href = '/';
  }

  async function pingNow(hostId){
    if(!hostId) return;
    const btn = document.getElementById('ping-btn');
    const txt = document.getElementById('ping-result');
    if(btn){ btn.disabled = true; btn.innerHTML = '&#9203; ' + t('host.ping.testing'); }
    if(txt){ txt.textContent = ''; }
    try{
      const r = await fetch('/api/hosts/' + hostId + '/ping', {method:'POST', credentials:'include'});
      if(r.status === 401 || r.status === 403){ window.location.href='/login'; return; }
      const data = await r.json();
      const ok = data.responded;
      if(txt){
        txt.innerHTML = ok
          ? '<span style="color:var(--ok)">&#10003; ' + t('host.ping.ok', {ip: esc(data.ip)}) + '</span>'
          : '<span style="color:var(--err)">&#10007; ' + t('host.ping.fail', {ip: esc(data.ip)}) + '</span>';
      }
      const statusTxt = document.getElementById('ping-status-txt');
      if(statusTxt && ok){
        statusTxt.innerHTML = '<span style="color:var(--ok)">' + t('host.status.up') + '</span>';
      }
      // Recarrega overview depois de 1s pra pegar o status novo
      setTimeout(reload, 1200);
    }catch(e){
      if(txt){ txt.innerHTML = '<span style="color:var(--err)">' + t('common.error') + ': ' + esc(e.message) + '</span>'; }
    }finally{
      if(btn){ btn.disabled = false; btn.innerHTML = '&#128269; ' + t('host.ping.now'); }
    }
  }

  document.addEventListener('keydown', e => {
    if(e.target && (e.target.tagName==='INPUT'||e.target.tagName==='TEXTAREA'||e.target.tagName==='SELECT')) return;
    if(e.key === 'ArrowLeft')  { e.preventDefault(); navHost(-1); }
    if(e.key === 'ArrowRight') { e.preventDefault(); navHost(1); }
  });

  // reload(opts) - carrega /overview e re-renderiza a pagina.
  // opts.silent=true: preserva scroll position (usado pelo auto-refresh,
  // evita o "pisca e volta pro topo").
  async function reload(opts){
    opts = opts || {};
    const scrollY = opts.silent ? window.scrollY : 0;
    try{
      STATE.hostOverview = await api('/api/host/'+encodeURIComponent(HOSTNAME)+'/overview');
      renderPage();
      // Carrega preview da etiqueta depois do render (o slot ja existe no DOM)
      loadLabelPreview();
      if(opts.silent){
        // Restaura scroll apos re-render do page-root inteiro
        // Dupla chamada: uma imediata, outra apos frame pra lidar com
        // layout shift dos cards que carregam lazy (crash card, labels)
        window.scrollTo(0, scrollY);
        requestAnimationFrame(() => window.scrollTo(0, scrollY));
      }
    }catch(e){
      // host.reload.error contem "... · back" como texto. Pra manter o link clicavel,
      // substituimos o " voltar" final por um <a> apontando pra /.
      const msg = t('host.reload.error', {err: esc(e.message)});
      const linkLabel = t('host.back').toLowerCase();
      const withLink = msg.replace(new RegExp('\\s*·\\s*\\S+$'),
        ` &middot; <a href="/" style="color:var(--brand-light);cursor:pointer">${linkLabel}</a>`);
      document.getElementById('page-root').innerHTML =
        '<div class="loading-page">' + withLink + '</div>';
    }
  }

  function startAutoRefresh(){
    stopAutoRefresh();
    // 60s (era 15s - agressivo demais e piscava a cada refresh).
    // silent=true preserva scroll pra nao jogar o user de volta pro topo.
    AUTO_TIMER = setInterval(()=>{ if(!document.hidden) reload({silent:true}); }, 60000);
  }
  function stopAutoRefresh(){ if(AUTO_TIMER){ clearInterval(AUTO_TIMER); AUTO_TIMER=null; } }
  document.addEventListener('visibilitychange', ()=>{
    if(document.hidden){ stopAutoRefresh(); }
    else { reload({silent:true}); startAutoRefresh(); }
  });

  async function init(){
    setTheme(getTheme());
    updateThemeBtn();
    await loadNavigationContext();
    await reload();
    startAutoRefresh();
  }
  init();
</script>
</body>
</html>
"""
