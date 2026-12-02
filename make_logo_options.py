"""Gera 4 variantes de logo pro Fms247 pra escolher.
Cada uma com icone diferente, mantendo cor e layout do texto.
"""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import math

W, H = 240, 64
BRAND = (45, 92, 74)        # verde Fms247
BRAND_LIGHT = (84, 160, 130)
WHITE = (255, 255, 255)

try:
    FONT = ImageFont.truetype("DejaVuSans-Bold.ttf", 28)
except Exception:
    FONT = ImageFont.load_default()


def _base_canvas():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    return img, d


def _draw_text(d):
    text_x = 70
    text_y = H // 2
    d.text((text_x, text_y), "Fms", font=FONT, fill=BRAND, anchor="lm")
    bbox = d.textbbox((text_x, text_y), "Fms", font=FONT, anchor="lm")
    d.text((bbox[2] + 2, text_y), "247", font=FONT, fill=BRAND_LIGHT, anchor="lm")


def opt_radar():
    """Radar/sonar: ondas concentricas + ponto no centro.
    Representa 'descobrir dispositivos na rede' (scan)."""
    img, d = _base_canvas()
    cx, cy = 32, 32
    # Circulo de fundo
    d.ellipse((4, 4, 60, 60), fill=BRAND)
    # Ondas concentricas (arcos brancos em 4 niveis)
    for i, r in enumerate([8, 15, 22]):
        d.arc((cx - r, cy - r, cx + r, cy + r), start=315, end=45,
              fill=WHITE, width=2 if i == 0 else 2)
    # Linha diagonal do radar (0h a 45 graus)
    end_x = cx + int(22 * math.cos(math.radians(-45)))
    end_y = cy + int(22 * math.sin(math.radians(-45)))
    d.line((cx, cy, end_x, end_y), fill=WHITE, width=2)
    # Ponto central
    d.ellipse((cx - 2, cy - 2, cx + 2, cy + 2), fill=WHITE)
    _draw_text(d)
    return img


def opt_grid():
    """Grid de dispositivos: 4 nos conectados.
    Representa 'rede de dispositivos'."""
    img, d = _base_canvas()
    d.ellipse((4, 4, 60, 60), fill=BRAND)
    cx, cy = 32, 32
    # 4 nós em cruz (cima, baixo, esq, dir)
    r = 15
    nodes = [
        (cx, cy - r),
        (cx + r, cy),
        (cx, cy + r),
        (cx - r, cy),
    ]
    # Linhas conectando todos ao centro
    for nx, ny in nodes:
        d.line((cx, cy, nx, ny), fill=WHITE, width=2)
    # Nó central maior
    d.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=WHITE)
    # Nós periféricos
    for nx, ny in nodes:
        d.ellipse((nx - 3, ny - 3, nx + 3, ny + 3), fill=WHITE)
    _draw_text(d)
    return img


def opt_monitor_pulse():
    """Monitor com pulso ECG dentro.
    Classico: tela + sinal vital de equipamentos."""
    img, d = _base_canvas()
    d.ellipse((4, 4, 60, 60), fill=BRAND)
    cx, cy = 32, 32
    # Tela (retângulo arredondado branco)
    d.rounded_rectangle((cx - 18, cy - 12, cx + 18, cy + 10), radius=2,
                        outline=WHITE, width=2)
    # Pulso dentro da tela
    pulse = [
        (cx - 14, cy),
        (cx -  8, cy),
        (cx -  4, cy - 6),
        (cx -  1, cy + 5),
        (cx +  2, cy - 8),
        (cx +  5, cy + 4),
        (cx +  9, cy),
        (cx + 14, cy),
    ]
    d.line(pulse, fill=WHITE, width=2, joint="curve")
    # Base do monitor
    d.line((cx - 8, cy + 14, cx + 8, cy + 14), fill=WHITE, width=2)
    d.line((cx, cy + 10, cx, cy + 14), fill=WHITE, width=2)
    _draw_text(d)
    return img


def opt_clock247():
    """Relogio + '24/7' - continuidade, sempre ativo."""
    img, d = _base_canvas()
    cx, cy = 32, 32
    # Círculo de fundo
    d.ellipse((4, 4, 60, 60), fill=BRAND)
    # Anel branco
    d.ellipse((10, 10, 54, 54), outline=WHITE, width=2)
    # Texto 24/7 dentro (fonte menor)
    try:
        small = ImageFont.truetype("DejaVuSans-Bold.ttf", 13)
    except Exception:
        small = FONT
    d.text((cx, cy - 5), "24", font=small, fill=WHITE, anchor="mm")
    # Barra separando
    d.line((cx - 7, cy + 3, cx + 7, cy + 3), fill=WHITE, width=1)
    d.text((cx, cy + 10), "7", font=small, fill=WHITE, anchor="mm")
    _draw_text(d)
    return img


# Gera 4 pngs individuais + 1 mosaico pra comparar
out_dir = Path(__file__).parent / "logo_previews"
out_dir.mkdir(exist_ok=True)

opts = {
    "radar":         opt_radar(),
    "grid":          opt_grid(),
    "monitor_pulse": opt_monitor_pulse(),
    "clock247":      opt_clock247(),
}

for name, img in opts.items():
    img.save(out_dir / f"logo_{name}.png")
    print(f"  logo_{name}.png salva")

# Mosaico 2x2 pra ver todas juntas
mosaic = Image.new("RGBA", (W * 2 + 20, H * 2 + 90), (248, 248, 248, 255))
md = ImageDraw.Draw(mosaic)
try:
    label_font = ImageFont.truetype("DejaVuSans-Bold.ttf", 11)
except Exception:
    label_font = FONT

positions = [
    ("radar",         "A) Radar / Scan",        0,      0),
    ("grid",          "B) Rede / Grid",         W + 20, 0),
    ("monitor_pulse", "C) Monitor + Pulso",     0,      H + 40),
    ("clock247",      "D) 24/7 Relogio",        W + 20, H + 40),
]
for name, label, x, y in positions:
    img = opts[name]
    md.text((x + W // 2, y + 10), label, font=label_font, fill=(60, 60, 60), anchor="mm")
    mosaic.paste(img, (x, y + 25), img)

mosaic.save(out_dir / "comparativo.png")
print(f"\nMosaico salvo: {out_dir}/comparativo.png")
