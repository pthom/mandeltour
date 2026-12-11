"""Draws the app's icon: the Mandelbrot set in the tour's own colors, on a rounded square.

    uv run --with imgui-bundle --with numpy --with pillow python make_icon.py

Writes, in src/mandeltour/assets/:
- app_settings/icon.png: the window's icon (Windows, Linux), the square filling the picture;
- dock_icon.png: the Dock's icon (macOS), with the margin of Apple's grid, as the icons beside it.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).parent
SIZE = 1024  # pixels: hello_imgui asks for 256 at least, 512 or more is better
CENTER, WIDTH = (-0.75, 0.0), 2.9  # the part of the plane it shows: the whole set
MAX_ITER = 256
PALETTE = "Night and gold"  # the tour's first palette
CORNER = 0.22  # the corners' radius, as a share of the side: as macOS draws its icons
DOCK_SQUARE = 824  # macOS's Dock: the rounded square inside the 1024 px canvas (Apple's grid), the rest transparent

sys.path.insert(0, str(HERE / "src"))
from mandeltour.tour_module import load_tour  # noqa: E402

tour = load_tour()  # tour/mandeltour.py


def main() -> None:
    pixel_size = WIDTH / SIZE
    columns = CENTER[0] + (np.arange(SIZE) - SIZE / 2 + 0.5) * pixel_size
    rows = CENTER[1] - (np.arange(SIZE) - SIZE / 2 + 0.5) * pixel_size
    c = columns[np.newaxis, :] + 1j * rows[:, np.newaxis]
    z = np.zeros_like(c)
    count = np.full(c.shape, MAX_ITER, dtype=np.int32)
    size2 = np.zeros(c.shape, dtype=np.float32)
    active = np.ones(c.shape, dtype=bool)
    for n in range(MAX_ITER):
        z[active] = z[active] ** 2 + c[active]
        escaped = active & (np.abs(z) ** 2 > tour.ESCAPE2)
        count[escaped], size2[escaped] = n + 1, np.abs(z[escaped]) ** 2
        active &= ~escaped
    picture = Image.fromarray(tour.colors((count, size2), MAX_ITER, PALETTE), "RGB").convert("RGBA")
    assets = HERE / "src" / "mandeltour" / "assets"
    (assets / "app_settings").mkdir(parents=True, exist_ok=True)
    save(rounded(picture), assets / "app_settings" / "icon.png")
    dock_icon = Image.new("RGBA", picture.size, (0, 0, 0, 0))
    margin = (SIZE - DOCK_SQUARE) // 2
    dock_icon.paste(rounded(picture.resize((DOCK_SQUARE, DOCK_SQUARE), Image.Resampling.LANCZOS)), (margin, margin))
    save(dock_icon, assets / "dock_icon.png")


def rounded(picture: Image.Image) -> Image.Image:
    mask = Image.new("L", picture.size, 0)
    side = picture.size[0]
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, side - 1, side - 1), radius=int(CORNER * side), fill=255)
    picture = picture.copy()
    picture.putalpha(mask)
    return picture


def save(picture: Image.Image, path: Path) -> None:
    picture.save(path)
    print(f"Wrote {path}")


if __name__ == "__main__":
    main()
