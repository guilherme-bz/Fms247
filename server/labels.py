"""Gerador de etiquetas com QR code pros dispositivos.

Produz HTML printavel - o admin usa Ctrl+P do navegador e sai um PDF com
qualidade nativa, sem precisar de reportlab/fpdf. Tambem gera SVG inline
pra mostrar preview da etiqueta dentro da pagina de detalhe do host.

Dependencia: 'qrcode' (Python). Se nao estiver instalada, a UI mostra uma
mensagem orientando 'pip install qrcode[pil]'.

Formatos:
  - compact_vertical : estilo "sticker" 25x40mm vertical, QR dominante +
                       nome do device em letras pequenas rotacionadas. E o
                       formato da etiqueta real colada nas maquinas.
  - zebra_62x29      : etiqueta termica Zebra 62x29mm horizontal
  - a4_single        : etiqueta grande centralizada em A4 (pra impressora comum)
  - a4_grid          : grid 3x8 = 24 etiquetas por A4 (pra deploy em massa)

Conteudo de cada etiqueta:
  - QR code apontando pra http://SERVER/host/HOSTNAME
  - Hostname em letra legivel
  - Rodape pequeno com classificacao
"""
from __future__ import annotations
import html
from datetime import datetime


# A biblioteca 'qrcode' e importada lazy pra permitir o modulo carregar mesmo
# se nao estiver instalada - assim o painel ainda sobe e avisa o admin.
_QR_AVAILABLE = None
_QR_IMPORT_ERR = None


def qr_available() -> bool:
    """Checa se a biblioteca qrcode esta instalada. Cacheia o resultado."""
    global _QR_AVAILABLE, _QR_IMPORT_ERR
    if _QR_AVAILABLE is not None:
        return _QR_AVAILABLE
    try:
        import qrcode  # noqa
        import qrcode.image.svg  # noqa
        _QR_AVAILABLE = True
    except ImportError as e:
        _QR_AVAILABLE = False
        _QR_IMPORT_ERR = str(e)
    return _QR_AVAILABLE


def qr_import_error() -> str:
    return _QR_IMPORT_ERR or "qrcode nao instalado"


def qr_svg(text: str, box_size: int = 4, border: int = 1) -> str:
    """Gera QR code como string SVG. Levanta RuntimeError se qrcode nao
    estiver instalado (checar qr_available() antes).

    box_size: pixels por modulo. 4 e bom pra preview, 8 pra impressao grande.
    border: margens brancas em modulos (QR spec pede minimo 4, mas pra
            etiqueta compacta usamos 1 - o layout externo ja da respiro).
    """
    if not qr_available():
        raise RuntimeError(f"qrcode nao instalado: {qr_import_error()}")
    import qrcode
    import qrcode.image.svg
    factory = qrcode.image.svg.SvgPathImage
    qr = qrcode.QRCode(
        version=None,  # auto
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(text)
    qr.make(fit=True)
    img = qr.make_image(image_factory=factory)
    # svg_bytes = bytes do XML completo com <?xml... > + <svg>
    import io
    buf = io.BytesIO()
    img.save(buf)
    svg = buf.getvalue().decode("utf-8")
    # Remove XML declaration pra conseguir embutir inline em HTML
    if svg.startswith("<?xml"):
        svg = svg.split("?>", 1)[1].lstrip()
    return svg


def _qr_or_placeholder(text: str, box_size: int = 4) -> str:
    """SVG do QR. Se qrcode nao instalado, retorna placeholder visual."""
    if qr_available():
        try:
            return qr_svg(text, box_size=box_size)
        except Exception as e:
            return _placeholder_svg(f"QR error: {e}")
    return _placeholder_svg("pip install qrcode[pil]")


def _placeholder_svg(msg: str) -> str:
    """SVG de fallback quando nao da pra gerar QR."""
    msg_s = html.escape(msg)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"
        style="width:100%;height:100%;background:#eee">
      <rect x="2" y="2" width="96" height="96" fill="#fff" stroke="#999"
            stroke-dasharray="3,2"/>
      <text x="50" y="45" font-family="Arial" font-size="7" text-anchor="middle"
            fill="#999">QR indisponivel</text>
      <text x="50" y="58" font-family="monospace" font-size="5" text-anchor="middle"
            fill="#999">{msg_s}</text>
    </svg>'''


# ---------------------------------------------------------- Formatos

def _etiqueta_compact(host: dict, qr_url: str) -> str:
    """Fms247 compacto 25x40mm vertical - QR dominante + nome rotacionado
    na lateral esquerda. Esse e o visual da etiqueta real que o user ja
    cola nas maquinas (ex: NTB-021 com QR grande)."""
    qr = _qr_or_placeholder(qr_url, box_size=4)
    host_s = html.escape(host["hostname"])
    return f"""
      <div class="label label-compact">
        <div class="label-side">
          <div class="label-sidetext">{host_s}</div>
        </div>
        <div class="label-qr">{qr}</div>
      </div>
    """


def _etiqueta_horizontal(host: dict, qr_url: str) -> str:
    """Fms247 horizontal padrao - QR a esquerda, texto a direita.
    Usado por zebra_62x29, a4_single e a4_grid."""
    qr = _qr_or_placeholder(qr_url, box_size=4)
    host_s = html.escape(host["hostname"])
    ip_s = html.escape(host.get("ip") or "")
    class_s = html.escape(host.get("classification") or "")
    return f"""
      <div class="label label-horizontal">
        <div class="label-qr">{qr}</div>
        <div class="label-text">
          <div class="label-hostname">{host_s}</div>
          <div class="label-ip">{ip_s}</div>
          <div class="label-foot">
            <span class="label-class">{class_s}</span>
            <span class="label-brand">Fms247</span>
          </div>
        </div>
      </div>
    """


# ---------------------------------------------------------- Render completo

def render_compact(hosts: list[dict], server_url: str) -> str:
    """Varias etiquetas compactas 25x40mm, uma por pagina."""
    items = "".join(
        _etiqueta_compact(h, _qr_url(server_url, h))
        for h in hosts
    )
    return _wrap_html(
        title=f"Etiquetas compactas - {len(hosts)} dispositivo(s)",
        body=items,
        extra_css="""
          @page { size: 25mm 40mm; margin: 0; }
          body { margin: 0; padding: 0; font-family: Arial, sans-serif; }
          .label-compact {
            width: 25mm; height: 40mm;
            padding: 1mm; box-sizing: border-box;
            display: flex; gap: 1mm;
            page-break-after: always; page-break-inside: avoid;
            border: none;
          }
          .label-compact:last-child { page-break-after: auto; }
          .label-side {
            width: 4mm; display: flex; align-items: center; justify-content: center;
          }
          .label-sidetext {
            transform: rotate(-90deg);
            white-space: nowrap;
            font-size: 7pt; font-weight: 700;
            letter-spacing: 0.3mm;
          }
          .label-qr { flex: 1; display: flex; align-items: center; justify-content: center; }
          .label-qr svg { width: 100%; height: auto; max-height: 100%; }
        """,
    )


def render_zebra_62x29(hosts: list[dict], server_url: str) -> str:
    items = "".join(
        _etiqueta_horizontal(h, _qr_url(server_url, h))
        for h in hosts
    )
    return _wrap_html(
        title=f"Etiquetas Zebra 62x29mm - {len(hosts)} dispositivo(s)",
        body=items,
        extra_css="""
          @page { size: 62mm 29mm; margin: 0; }
          body { margin: 0; padding: 0; font-family: Arial, sans-serif; }
          .label-horizontal {
            width: 62mm; height: 29mm;
            padding: 2mm; box-sizing: border-box;
            display: flex; align-items: center; gap: 2mm;
            page-break-after: always; page-break-inside: avoid;
          }
          .label-horizontal:last-child { page-break-after: auto; }
          .label-qr { flex-shrink: 0; width: 25mm; height: 25mm; }
          .label-qr svg { width: 100%; height: 100%; }
          .label-text { flex: 1; min-width: 0; display: flex; flex-direction: column; justify-content: center; overflow: hidden; }
          .label-hostname { font-size: 10pt; font-weight: 700; line-height: 1.1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
          .label-ip { font-size: 7pt; color: #444; line-height: 1.1; }
          .label-foot { font-size: 5.5pt; color: #777; display: flex; justify-content: space-between; margin-top: 1mm; }
          .label-class { text-transform: uppercase; }
        """,
    )


def render_a4_single(hosts: list[dict], server_url: str) -> str:
    pieces = []
    for h in hosts:
        pieces.append(f'<div class="page">{_etiqueta_horizontal(h, _qr_url(server_url, h))}</div>')
    return _wrap_html(
        title=f"Etiquetas A4 avulso - {len(hosts)} dispositivo(s)",
        body="".join(pieces),
        extra_css="""
          @page { size: A4; margin: 15mm; }
          body { margin: 0; padding: 0; font-family: Arial, sans-serif; }
          .page {
            width: 180mm; min-height: 267mm;
            display: flex; align-items: center; justify-content: center;
            page-break-after: always;
          }
          .page:last-child { page-break-after: auto; }
          .label-horizontal {
            width: 100mm; height: 50mm;
            padding: 5mm; box-sizing: border-box;
            display: flex; align-items: center; gap: 5mm;
            border: 1px dashed #bbb;
          }
          .label-qr { flex-shrink: 0; width: 40mm; height: 40mm; }
          .label-qr svg { width: 100%; height: 100%; }
          .label-text { flex: 1; min-width: 0; }
          .label-hostname { font-size: 20pt; font-weight: 700; line-height: 1.1; }
          .label-ip { font-size: 12pt; color: #444; margin-top: 2mm; }
          .label-foot { font-size: 8pt; color: #777; display: flex; justify-content: space-between; margin-top: 4mm; }
          .label-class { text-transform: uppercase; }
          @media print { .label-horizontal { border: none; } }
        """,
    )


def render_a4_grid(hosts: list[dict], server_url: str) -> str:
    cells = [_etiqueta_horizontal(h, _qr_url(server_url, h)) for h in hosts]
    pages = []
    per_page = 24
    for p_idx in range(0, len(cells), per_page):
        chunk = cells[p_idx : p_idx + per_page]
        while len(chunk) < per_page:
            chunk.append('<div class="label-horizontal label-empty"></div>')
        pages.append(f'<div class="page">{"".join(chunk)}</div>')
    return _wrap_html(
        title=f"Etiquetas A4 grid - {len(hosts)} dispositivo(s)",
        body="".join(pages),
        extra_css="""
          @page { size: A4; margin: 10mm 5mm; }
          body { margin: 0; padding: 0; font-family: Arial, sans-serif; }
          .page {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            grid-auto-rows: 35mm;
            gap: 1mm;
            page-break-after: always;
          }
          .page:last-child { page-break-after: auto; }
          .label-horizontal {
            padding: 2mm; box-sizing: border-box;
            display: flex; align-items: center; gap: 2mm;
            border: 1px dashed #ddd; overflow: hidden;
          }
          .label-empty { border: 1px dashed #ccc; }
          .label-qr { flex-shrink: 0; width: 28mm; height: 28mm; }
          .label-qr svg { width: 100%; height: 100%; }
          .label-text { flex: 1; min-width: 0; overflow: hidden; }
          .label-hostname { font-size: 10pt; font-weight: 700; line-height: 1.1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
          .label-ip { font-size: 7pt; color: #444; line-height: 1.1; }
          .label-foot { font-size: 5.5pt; color: #777; display: flex; justify-content: space-between; margin-top: 1mm; }
          .label-class { text-transform: uppercase; }
          /* Bordas tracejadas PERMANECEM na impressao - sao guia de corte pro
             user recortar as etiquetas de uma folha A4 adesiva. */
        """,
    )


# ---------------------------------------------------------- Preview inline

def render_preview(host: dict, server_url: str) -> str:
    """HTML pequeno pra embutir inline na pagina de detalhe do host.
    Mostra a etiqueta compacta como vai ficar impressa, em tamanho real.
    """
    qr_url = _qr_url(server_url, host)
    et = _etiqueta_compact(host, qr_url)
    return f"""
      <style>
        .label-preview {{
          display: inline-block;
          background: #fff;
          box-shadow: 0 2px 8px rgba(0,0,0,.15);
          padding: 0;
          margin: 8px 0;
        }}
        .label-preview .label-compact {{
          width: 25mm; height: 40mm;
          padding: 1mm; box-sizing: border-box;
          display: flex; gap: 1mm;
          font-family: Arial, sans-serif;
        }}
        .label-preview .label-side {{
          width: 4mm; display: flex; align-items: center; justify-content: center;
        }}
        .label-preview .label-sidetext {{
          transform: rotate(-90deg);
          white-space: nowrap;
          font-size: 7pt; font-weight: 700;
          letter-spacing: 0.3mm;
        }}
        .label-preview .label-qr {{ flex: 1; display: flex; align-items: center; justify-content: center; }}
        .label-preview .label-qr svg {{ width: 100%; height: auto; max-height: 100%; }}
      </style>
      <div class="label-preview">{et}</div>
    """


# ---------------------------------------------------------- Helpers

def _qr_url(server_url: str, host: dict) -> str:
    """URL que o QR code vai carregar - pagina de detalhe do host no painel."""
    return f"{server_url.rstrip('/')}/host/{host['hostname']}"


def _wrap_html(title: str, body: str, extra_css: str) -> str:
    """HTML completo com barra de impressao fixa na tela (escondida na print)."""
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>{html.escape(title)}</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ background: #f5f5f5; }}
  .toolbar {{
    position: fixed; top: 10px; right: 10px; z-index: 1000;
    background: #fff; padding: 10px 14px; border-radius: 6px;
    box-shadow: 0 2px 8px rgba(0,0,0,.2);
    font-family: Arial, sans-serif; font-size: 13px;
  }}
  .toolbar button {{
    background: #0066cc; color: #fff; border: 0; padding: 6px 12px;
    border-radius: 4px; cursor: pointer; font-size: 13px; margin-left: 6px;
  }}
  .toolbar button:hover {{ background: #0052a3; }}
  @media print {{
    .toolbar {{ display: none; }}
    body {{ background: #fff; }}
  }}
  {extra_css}
</style>
</head>
<body>
<div class="toolbar">
  <strong>{html.escape(title)}</strong>
  <button onclick="window.print()">Imprimir</button>
  <button onclick="window.close()">Fechar</button>
</div>
{body}
</body>
</html>
"""


FORMATS = {
    "compact":     ("Compacta vertical 25x40mm (padrao - estilo sticker)", render_compact),
    "zebra_62x29": ("Zebra termica 62x29mm horizontal", render_zebra_62x29),
    "a4_single":   ("A4 - 1 etiqueta grande 100x50mm centralizada", render_a4_single),
    "a4_grid":     ("A4 grid 3x8 - 24 etiquetas por folha", render_a4_grid),
}
