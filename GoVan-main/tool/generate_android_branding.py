"""Crop the supplied GoVan artwork for all app and website icons. Requires Pillow."""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "android/app/src/main/res"
source = Image.open(ROOT / "assets/images/govan_logo.jpg").convert("RGBA")
if source.size != (498, 517):
    raise ValueError("Review the crop bounds for the replacement logo image.")

# The original mark sits above the GoVan lettering in the supplied image.
mark = source.crop((40, 0, 448, 408))
mask = Image.new("L", mark.size)
ImageDraw.Draw(mask).rounded_rectangle((0, 0, 407, 407), radius=80, fill=255)
mark.putalpha(mask)
mark.save(ROOT / "assets/images/govan_logo_mark.png")

for density, size in {"mdpi": 48, "hdpi": 72, "xhdpi": 96,
                      "xxhdpi": 144, "xxxhdpi": 192}.items():
    mark.resize((size, size), Image.Resampling.LANCZOS).save(
        RES / f"mipmap-{density}/ic_launcher.png")

foreground = Image.new("RGBA", (432, 432))
foreground.alpha_composite(mark.resize((288, 288), Image.Resampling.LANCZOS), (72, 72))
target = RES / "drawable-nodpi/govan_launcher_image.png"
target.parent.mkdir(parents=True, exist_ok=True)
foreground.save(target)

PROJECT = ROOT.parent
for relative in ("admin-web/public/logo.png", "govan-app/public/logo.png",
                 "GOVAN-WEBSITE/assets/govan_logo.png"):
    mark.save(PROJECT / relative)

public = PROJECT / "govan-app/public"
for size in (192, 512):
    mark.resize((size, size), Image.Resampling.LANCZOS).save(public / f"pwa-{size}.png")

# Extend the original image's edge pixels for the maskable icon background.
square = source.crop((40, 0, 448, 408)).convert("RGB")
size, margin = 512, 30
inner = square.resize((size - 2*margin, size - 2*margin), Image.Resampling.LANCZOS)
maskable = Image.new("RGB", (size, size))
maskable.paste(inner, (margin, margin))
maskable.paste(inner.crop((0, 0, 1, inner.height)).resize((margin, inner.height)), (0, margin))
maskable.paste(inner.crop((inner.width-1, 0, inner.width, inner.height)).resize((margin, inner.height)), (size-margin, margin))
maskable.paste(maskable.crop((0, margin, size, margin+1)).resize((size, margin)), (0, 0))
maskable.paste(maskable.crop((0, size-margin-1, size, size-margin)).resize((size, margin)), (0, size-margin))
maskable.save(public / "pwa-maskable-512.png")
