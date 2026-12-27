from __future__ import annotations

"""Generate crisp retro green-backlit LCD PNG textures (11:59, 11 59 blink, 12:01) with pure NumPy + zlib."""

import struct
import zlib
from pathlib import Path
import numpy as np

# 5x7 crisp pixel-LCD bitmap glyphs (plus 7-segment style blocky numerals)
GLYPHS: dict[str, list[str]] = {
    "0": [
        "01110",
        "10001",
        "10011",
        "10101",
        "11001",
        "10001",
        "01110",
    ],
    "1": [
        "00100",
        "01100",
        "00100",
        "00100",
        "00100",
        "00100",
        "01110",
    ],
    "2": [
        "01110",
        "10001",
        "00001",
        "00110",
        "01000",
        "10000",
        "11111",
    ],
    "5": [
        "11111",
        "10000",
        "11110",
        "00001",
        "00001",
        "10001",
        "01110",
    ],
    "9": [
        "01110",
        "10001",
        "10001",
        "01111",
        "00001",
        "00010",
        "01100",
    ],
    ":": [
        "00000",
        "00100",
        "00100",
        "00000",
        "00100",
        "00100",
        "00000",
    ],
    " ": [
        "00000",
        "00000",
        "00000",
        "00000",
        "00000",
        "00000",
        "00000",
    ],
}


def _write_png_rgb(path: Path, img_u8: np.ndarray) -> None:
    h, w, _ = img_u8.shape
    raw = b"".join(b"\x00" + img_u8[y].tobytes() for y in range(h))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack("!IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def render_lcd_texture(text: str, out_path: Path, width: int = 512, height: int = 256) -> Path:
    """Create a realistic glowing phosphor-green (#7CFF9B) retro digital wristwatch LCD face."""
    # Backlit dark phosphor-emerald background with subtle vignette
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    nx = (xx / width - 0.5) * 2.0
    ny = (yy / height - 0.5) * 2.0
    vig = np.clip(1.0 - 0.36 * (nx * nx + ny * ny), 0.55, 1.0)

    # Base glowing green LCD backlight (#2D8A56 -> #7CFF9B center glow)
    bg_r = 24.0 * vig
    bg_g = 112.0 * vig
    bg_b = 64.0 * vig
    img = np.stack([bg_r, bg_g, bg_b], axis=-1)

    # Subtle LCD pixel matrix grid
    img[::4, :, :] *= 0.90
    img[:, ::4, :] *= 0.93

    # Dark crisp LCD border bezel inside screen
    img[:14, :, :] = [10, 26, 16]
    img[-14:, :, :] = [10, 26, 16]
    img[:, :14, :] = [10, 26, 16]
    img[:, -14:, :] = [10, 26, 16]

    # Render crisp dark-ink LCD digits (authentic backlit Casio look: bright phosphor green + razor-sharp dark numerals)
    # Wait: bright neon phosphor numerals on deep emerald screen ALSO reads ultra-clearly from distance in 3D!
    # Let's make dark deep-green LCD screen with ULTRA-CRISP glowing #7CFF9B numerals so it pops like neon green in fog!
    img = np.stack([12.0 * vig, 52.0 * vig, 30.0 * vig], axis=-1)
    img[::4, :, :] *= 0.88
    img[:, ::4, :] *= 0.92
    # Bright inner phosphor border hairline
    img[14:18, 14:-14, :] = [70, 195, 120]
    img[-18:-14, 14:-14, :] = [70, 195, 120]
    img[14:-14, 14:18, :] = [70, 195, 120]
    img[14:-14, -18:-14, :] = [70, 195, 120]

    cell = 15
    gap = 10
    total_w = len(text) * (5 * cell) + (len(text) - 1) * gap
    x0 = (width - total_w) // 2
    y0 = (height - 7 * cell) // 2

    mask = np.zeros((height, width), dtype=np.float32)
    for ci, ch in enumerate(text):
        bmp = GLYPHS.get(ch, GLYPHS[" "])
        cx = x0 + ci * (5 * cell + gap)
        for r_i, row in enumerate(bmp):
            for c_i, bit in enumerate(row):
                if bit == "1":
                    py0 = y0 + r_i * cell + 2
                    py1 = py0 + cell - 4
                    px0 = cx + c_i * cell + 2
                    px1 = px0 + cell - 4
                    mask[py0:py1, px0:px1] = 1.0

    # Soft phosphor bloom around active digits
    bloom = mask.copy()
    for _ in range(5):
        bloom = (
            np.roll(bloom, 1, 0) + np.roll(bloom, -1, 0) +
            np.roll(bloom, 1, 1) + np.roll(bloom, -1, 1) +
            bloom * 2.0
        ) / 6.0

    # Composite phosphor green (#7CFF9B) + hot pale core (#D6FFE0)
    img[:, :, 0] += bloom * 95.0 + mask * 115.0
    img[:, :, 1] += bloom * 185.0 + mask * 215.0
    img[:, :, 2] += bloom * 115.0 + mask * 145.0

    img_u8 = np.clip(img, 0, 255).astype(np.uint8)
    _write_png_rgb(out_path, img_u8)
    return out_path


def generate_ep01_lcd_textures(tex_dir: Path) -> dict[str, str]:
    tex_dir.mkdir(parents=True, exist_ok=True)
    p_1159 = render_lcd_texture("11:59", tex_dir / "lcd_1159_on.png")
    p_1159_off = render_lcd_texture("11 59", tex_dir / "lcd_1159_off.png")
    p_1201 = render_lcd_texture("12:01", tex_dir / "lcd_1201_on.png")
    return {
        "1159_on": str(p_1159),
        "1159_off": str(p_1159_off),
        "1201_on": str(p_1201),
    }
