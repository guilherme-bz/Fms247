#!/usr/bin/env python3
"""
Regera os assets de logo do Fms247 a partir das fontes em assets/logo.svg
e/ou assets/logo-source.png.

Uso:
    python make_logo.py

Gera:
    server/assets/logo.png   (128x128, transparente, pro topbar)
    server/assets/logo.jpg   (128x128, fundo escuro, legacy fallback)
    server/assets/icone.ico  (7 resolucoes: 16, 24, 32, 48, 64, 128, 256)
    agent/assets/icone.ico   (copia)
    agent/assets/logo.svg    (copia da fonte vetorial)

Se voce atualizar a logo (ex: nova cor, novo design), substitua o
assets/logo-source.png (de alta resolucao, >=1024x1024, com fundo
transparente ou preto) e rode este script de novo.
"""
import sys
import shutil
from pathlib import Path

try:
    from PIL import Image, ImageDraw
except ImportError:
    print("ERRO: Pillow nao instalado. Rode: pip install Pillow")
    sys.exit(1)

ROOT = Path(__file__).parent
SRC_PNG = ROOT / "server" / "assets" / "logo-source.png"
SRC_SVG = ROOT / "server" / "assets" / "logo.svg"

if not SRC_PNG.exists():
    # fallback: usa o logo.png atual (menor qualidade)
    SRC_PNG = ROOT / "server" / "assets" / "logo.png"

if not SRC_PNG.exists():
    print(f"ERRO: Nenhum logo fonte achado em {ROOT}/server/assets/")
    print("Esperado: logo-source.png (preferido) ou logo.png")
    sys.exit(1)

print(f"Fonte: {SRC_PNG} ({SRC_PNG.stat().st_size} bytes)")
img = Image.open(SRC_PNG).convert("RGBA")
W, H = img.size
print(f"Resolucao: {W}x{H}")

# Detecta o raio real do circulo (se a imagem tem fundo preto quadrado,
# extrai so o disco pra ficar transparente nas bordas)
cx, cy = W // 2, H // 2
row = [img.getpixel((x, cy)) for x in range(W)]
left_edge = right_edge = -1
for x in range(W):
    r, g, b, a = row[x]
    if r + g + b > 60:
        left_edge = x
        break
for x in range(W - 1, -1, -1):
    r, g, b, a = row[x]
    if r + g + b > 60:
        right_edge = x
        break

if left_edge >= 0 and right_edge > left_edge:
    radius = (right_edge - left_edge) // 2
    print(f"Raio do circulo detectado: {radius}px (em {W}x{H})")
    # Cria mascara circular e extrai o disco
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).ellipse(
        (cx - radius, cy - radius, cx + radius, cy + radius), fill=255
    )
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    # Crop na bounding box do circulo
    out = out.crop((cx - radius, cy - radius, cx + radius + 1, cy + radius + 1))
    print(f"Cropped circular: {out.size}")
else:
    print("Nao detectou circulo - usando imagem inteira")
    out = img

# --- 1. ICO (7 resolucoes pro Windows usar o melhor conforme o contexto)
out_256 = out.resize((256, 256), Image.LANCZOS)
out_256.save(
    ROOT / "server" / "assets" / "icone.ico",
    format="ICO",
    sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
)
shutil.copy(
    ROOT / "server" / "assets" / "icone.ico",
    ROOT / "agent" / "assets" / "icone.ico",
)
print(f'icone.ico: {(ROOT / "server" / "assets" / "icone.ico").stat().st_size} bytes')

# --- 2. PNG 128x128 transparente pro topbar
logo128 = out.resize((128, 128), Image.LANCZOS)
logo128.save(ROOT / "server" / "assets" / "logo.png", format="PNG", optimize=True)
print(f'logo.png: {(ROOT / "server" / "assets" / "logo.png").stat().st_size} bytes')

# --- 3. JPG com fundo escuro (legacy fallback - versoes antigas)
bg = Image.new("RGB", (128, 128), (10, 16, 28))  # var(--panel)
bg.paste(logo128, mask=logo128.split()[3])
bg.save(ROOT / "server" / "assets" / "logo.jpg", format="JPEG", quality=92, optimize=True)
print(f'logo.jpg: {(ROOT / "server" / "assets" / "logo.jpg").stat().st_size} bytes')

# --- 4. Copia SVG pro agent pra ambos terem fonte vetorial
if SRC_SVG.exists():
    shutil.copy(SRC_SVG, ROOT / "agent" / "assets" / "logo.svg")
    print(f"logo.svg: copiado pro agent/")

print("\nOK. Rebuilde os installers:")
print("  cd server && build.bat")
print("  cd agent && build.bat")
