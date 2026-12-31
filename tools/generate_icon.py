"""Generate the Net Info application icon in PNG, ICO and ICNS formats.

The icon is a rounded indigo-to-teal gradient tile holding a white network
graph (nodes and links) and a magnifier badge.

Run from the repository root:

    python tools/generate_icon.py
"""

from __future__ import annotations

import io
import struct
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
PACKAGE = ROOT / "src" / "net_info"
PACKAGING_ICON = ROOT / "packaging" / "linux" / "net-info.png"

S = 2048
FINAL_SIZE = 1024
PACKAGE_SIZE = 256
PACKAGE_ABOUT_SIZE = 96

GRADIENT_START = (67, 56, 202)   # indigo-700
GRADIENT_END = (13, 148, 136)    # teal-600
INK = (23, 37, 84, 255)          # blue-950
AMBER = (251, 191, 36, 255)      # amber-400


def lerp(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    """Linearly interpolate between two RGB colors."""
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def diagonal_gradient(size: int) -> Image.Image:
    """Top-left to bottom-right color gradient."""
    small = 256
    gradient = Image.new("RGB", (small, small))
    pixels = gradient.load()
    for y in range(small):
        for x in range(small):
            pixels[x, y] = lerp(
                GRADIENT_START, GRADIENT_END, (x + y) / (2 * (small - 1))
            )
    return gradient.resize((size, size), Image.Resampling.BICUBIC)


def rounded_mask(width: int, height: int, radius: int) -> Image.Image:
    """Anti-aliased rounded-rectangle mask."""
    mask = Image.new("L", (width, height), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, width - 1, height - 1], radius=radius, fill=255
    )
    return mask


def draw_icon(size: int = S) -> Image.Image:
    """Render the icon at the given supersampled size."""
    background = diagonal_gradient(size).convert("RGBA")
    tile_radius = int(size * 0.22)
    tile_mask = rounded_mask(size, size, tile_radius)
    background.putalpha(tile_mask)

    highlight = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(highlight).ellipse(
        [int(-0.35 * size), int(-0.55 * size), int(0.95 * size), int(0.45 * size)],
        fill=(255, 255, 255, 46),
    )
    highlight = highlight.filter(ImageFilter.GaussianBlur(int(0.04 * size)))
    highlight.putalpha(ImageChops.multiply(highlight.getchannel("A"), tile_mask))
    background = Image.alpha_composite(background, highlight)

    # Network graph: nodes in relative coordinates of the tile.
    nodes = [
        (0.30, 0.30),
        (0.55, 0.22),
        (0.72, 0.42),
        (0.62, 0.66),
        (0.34, 0.64),
        (0.22, 0.47),
        (0.47, 0.45),
    ]
    links = [
        (0, 1),
        (1, 2),
        (2, 3),
        (3, 4),
        (4, 5),
        (5, 0),
        (0, 6),
        (1, 6),
        (2, 6),
        (3, 6),
        (4, 6),
        (5, 6),
    ]
    graph = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    graph_draw = ImageDraw.Draw(graph)
    points = [(int(x * size), int(y * size)) for x, y in nodes]
    line_width = max(4, int(0.016 * size))
    for first, second in links:
        graph_draw.line([points[first], points[second]], fill=(255, 255, 255, 220), width=line_width)
    node_radius = int(0.052 * size)
    inner_radius = int(0.024 * size)
    for index, (x, y) in enumerate(points):
        fill = AMBER if index == 6 else (255, 255, 255, 255)
        graph_draw.ellipse(
            [x - node_radius, y - node_radius, x + node_radius, y + node_radius],
            fill=fill,
        )
        inner_color = INK if index == 6 else (67, 56, 202, 255)
        graph_draw.ellipse(
            [x - inner_radius, y - inner_radius, x + inner_radius, y + inner_radius],
            fill=inner_color,
        )
    background = Image.alpha_composite(background, graph)

    # Magnifier badge in the lower-right corner.
    badge_radius = int(0.145 * size)
    badge_x = int(0.735 * size)
    badge_y = int(0.745 * size)
    ring_radius = badge_radius + max(4, int(0.020 * size))

    badge = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    badge_draw = ImageDraw.Draw(badge)
    badge_draw.ellipse(
        [
            badge_x - ring_radius,
            badge_y - ring_radius,
            badge_x + ring_radius,
            badge_y + ring_radius,
        ],
        fill=(255, 255, 255, 255),
    )
    badge_draw.ellipse(
        [
            badge_x - badge_radius,
            badge_y - badge_radius,
            badge_x + badge_radius,
            badge_y + badge_radius,
        ],
        fill=AMBER,
    )

    # Lens circle and handle drawn in dark ink.
    lens_radius = int(0.075 * size)
    lens_center = (badge_x - int(0.022 * size), badge_y - int(0.022 * size))
    stroke = max(4, int(0.026 * size))
    badge_draw.ellipse(
        [
            lens_center[0] - lens_radius,
            lens_center[1] - lens_radius,
            lens_center[0] + lens_radius,
            lens_center[1] + lens_radius,
        ],
        outline=INK,
        width=stroke,
    )
    handle_start = (
        lens_center[0] + int(lens_radius * 0.72),
        lens_center[1] + int(lens_radius * 0.72),
    )
    handle_end = (
        lens_center[0] + int(lens_radius * 1.75),
        lens_center[1] + int(lens_radius * 1.75),
    )
    badge_draw.line([handle_start, handle_end], fill=INK, width=stroke)
    badge_draw.ellipse(
        [
            handle_end[0] - stroke // 2,
            handle_end[1] - stroke // 2,
            handle_end[0] + stroke // 2,
            handle_end[1] + stroke // 2,
        ],
        fill=INK,
    )
    background = Image.alpha_composite(background, badge)

    return background.resize((FINAL_SIZE, FINAL_SIZE), Image.Resampling.LANCZOS)


def write_icns(image: Image.Image, path: Path) -> None:
    """Write an ICNS container with standard PNG-based chunk types."""
    chunks = []
    for size, chunk_type in (
        (16, b"icp4"),
        (32, b"icp5"),
        (64, b"icp6"),
        (128, b"ic07"),
        (256, b"ic08"),
        (512, b"ic09"),
        (1024, b"ic10"),
    ):
        buffer = io.BytesIO()
        image.resize((size, size), Image.Resampling.LANCZOS).save(
            buffer, format="PNG"
        )
        payload = buffer.getvalue()
        chunks.append(chunk_type + struct.pack(">I", len(payload) + 8) + payload)

    body = b"".join(chunks)
    path.write_bytes(b"icns" + struct.pack(">I", len(body) + 8) + body)


def main() -> None:
    """Generate every icon artifact."""
    ASSETS.mkdir(exist_ok=True)
    PACKAGE.mkdir(parents=True, exist_ok=True)
    PACKAGING_ICON.parent.mkdir(parents=True, exist_ok=True)

    icon = draw_icon()
    icon.save(ASSETS / "icon.png", optimize=True)
    icon.save(
        ASSETS / "icon.ico",
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    write_icns(icon, ASSETS / "icon.icns")
    small = icon.resize((PACKAGE_SIZE, PACKAGE_SIZE), Image.Resampling.LANCZOS)
    small.save(PACKAGE / "icon.png", optimize=True)
    small.save(PACKAGING_ICON, optimize=True)
    about = icon.resize((PACKAGE_ABOUT_SIZE, PACKAGE_ABOUT_SIZE), Image.Resampling.LANCZOS)
    about.save(PACKAGE / "about_icon.png", optimize=True)

    print(f"Wrote {ASSETS / 'icon.png'}")
    print(f"Wrote {ASSETS / 'icon.ico'}")
    print(f"Wrote {ASSETS / 'icon.icns'}")
    print(f"Wrote {PACKAGE / 'icon.png'}")
    print(f"Wrote {PACKAGE / 'about_icon.png'}")
    print(f"Wrote {PACKAGING_ICON}")


if __name__ == "__main__":
    main()
