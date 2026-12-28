#!/usr/bin/env python3
"""
VF Studio V4.0 — Compact Seamless Stylized-Pixar PBR Texture Pack Generator
Generates 18 tileable 512x512 WebP PBR texture sets (`*_albedo.webp`, `*_normal.webp`, `*_rough.webp`)
into `assets/three_studio/textures_v4/` (total footprint ~4-7 MB, 100% deterministic & offline).

Key Calibration Rules:
  - Every `albedo` map is centered around luminance ~0.92-0.96 so multiplying by existing AgX-safe
    `std.color` preserves authentic HCMUE campus colors while adding rich tactile grain & micro-contrast!
  - Every `normal` map is computed via periodic Sobel gradient on a tileable heightfield (zero seams!).
  - Every `rough` map encodes realistic matte-vs-satin specular breakup (tile grout vs polished marble,
    woven fleece threads, woodgrain pores, chalk dust, fluffy fur).
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[5]
OUT_DIR = REPO_ROOT / "assets" / "three_studio" / "textures_v4"
SIZE = 512


# ---------------------------------------------------------------------------
# Periodic Tileable Signal Primitives (100% Seamless Wrap-Around!)
# ---------------------------------------------------------------------------
def _periodic_fbm(
    size: int,
    octaves: list[tuple[int, float]],
    seed: int = 0,
    aniso_xy: tuple[float, float] = (1.0, 1.0),
) -> np.ndarray:
    """Fast 100% tileable multi-octave periodic value noise via bilinear upsampling + FFT-free wrap."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    w_tot = 0.0
    for freq, amp in octaves:
        fx = max(2, int(round(freq * aniso_xy[0])))
        fy = max(2, int(round(freq * aniso_xy[1])))
        grid = rng.uniform(0.0, 1.0, size=(fy, fx)).astype(np.float32)
        # Periodic bilinear interpolation
        ys = np.linspace(0, fy, size, endpoint=False, dtype=np.float32)
        xs = np.linspace(0, fx, size, endpoint=False, dtype=np.float32)
        y0 = np.floor(ys).astype(np.int32) % fy
        x0 = np.floor(xs).astype(np.int32) % fx
        y1 = (y0 + 1) % fy
        x1 = (x0 + 1) % fx
        ty = ys - np.floor(ys)
        tx = xs - np.floor(xs)
        # Smoothstep interpolation for organic Pixar softness
        sy = ty * ty * (3.0 - 2.0 * ty)
        sx = tx * tx * (3.0 - 2.0 * tx)
        v00 = grid[np.ix_(y0, x0)]
        v01 = grid[np.ix_(y0, x1)]
        v10 = grid[np.ix_(y1, x0)]
        v11 = grid[np.ix_(y1, x1)]
        top = v00 * (1.0 - sx[None, :]) + v01 * sx[None, :]
        bot = v10 * (1.0 - sx[None, :]) + v11 * sx[None, :]
        layer = top * (1.0 - sy[:, None]) + bot * sy[:, None]
        acc += layer * amp
        w_tot += amp
    return (acc / max(1e-6, w_tot)).astype(np.float32)


def _periodic_voronoi_flecks(size: int, count: int, radius_px: float, seed: int = 0) -> np.ndarray:
    """Periodic mineral flecks / pebbles / fallen-leaf speckles (100% wrap-around)."""
    rng = np.random.default_rng(seed)
    img = np.zeros((size, size), dtype=np.float32)
    yy, xx = np.mgrid[0:size, 0:size]
    cx = rng.uniform(0, size, count)
    cy = rng.uniform(0, size, count)
    rr = rng.uniform(radius_px * 0.45, radius_px * 1.35, count)
    vv = rng.uniform(0.4, 1.0, count)
    for x, y, r, v in zip(cx, cy, rr, vv):
        # Wrap-around bounding box
        r_i = int(math.ceil(r)) + 1
        ix0, ix1 = int(x) - r_i, int(x) + r_i + 1
        iy0, iy1 = int(y) - r_i, int(y) + r_i + 1
        xs = np.arange(ix0, ix1)
        ys = np.arange(iy0, iy1)
        dx = xs[None, :] - x
        dy = ys[:, None] - y
        d2 = (dx * dx + dy * dy) / max(0.5, r * r)
        mask = np.clip(1.0 - d2, 0.0, 1.0)
        img[np.ix_(ys % size, xs % size)] = np.maximum(img[np.ix_(ys % size, xs % size)], mask * v)
    return img


def _height_to_normal(height: np.ndarray, strength: float = 2.4) -> np.ndarray:
    """Compute seamless tangent-space normal map (RGB uint8) using periodic Sobel filter."""
    h = height.astype(np.float32)
    # Periodic roll neighbors
    tl = np.roll(np.roll(h, 1, axis=0), 1, axis=1)
    tc = np.roll(h, 1, axis=0)
    tr = np.roll(np.roll(h, 1, axis=0), -1, axis=1)
    ml = np.roll(h, 1, axis=1)
    mr = np.roll(h, -1, axis=1)
    bl = np.roll(np.roll(h, -1, axis=0), 1, axis=1)
    bc = np.roll(h, -1, axis=0)
    br = np.roll(np.roll(h, -1, axis=0), -1, axis=1)

    gx = (tr + 2.0 * mr + br) - (tl + 2.0 * ml + bl)
    gy = (bl + 2.0 * bc + br) - (tl + 2.0 * tc + tr)

    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(h)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nx *= inv_len
    ny *= inv_len
    nz *= inv_len

    rgb = np.stack([(nx * 0.5 + 0.5), (ny * 0.5 + 0.5), (nz * 0.5 + 0.5)], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def _gray_to_rgb(v: np.ndarray, tint: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> np.ndarray:
    c = np.clip(v, 0.0, 1.0)
    rgb = np.stack([c * tint[0], c * tint[1], c * tint[2]], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def _uv_grid(size: int) -> tuple[np.ndarray, np.ndarray]:
    lin = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)
    u, v = np.meshgrid(lin, lin)
    return u, v


# ---------------------------------------------------------------------------
# 18 Stylized Pixar / Tactile Toy-Cinema PBR Material Synthesizers
# Returns: (albedo_rgb_u8, height_f32, rough_f32, normal_strength)
# ---------------------------------------------------------------------------
def gen_plaster_stucco(s: int):
    broad = _periodic_fbm(s, [(4, 0.5), (8, 0.3), (16, 0.2)], seed=101)
    grain = _periodic_fbm(s, [(32, 0.45), (64, 0.35), (128, 0.20)], seed=102)
    h = broad * 0.55 + grain * 0.45
    albedo = 0.90 + (h - 0.5) * 0.14
    rough = np.clip(0.74 + (grain - 0.5) * 0.16, 0.58, 0.94)
    return _gray_to_rgb(albedo, (1.0, 0.995, 0.985)), h, rough, 2.2


def gen_terrazzo_sanhb(s: int):
    # Iconic HCMUE Sảnh B 60x60cm polished marble/terrazzo floor tiles with crisp grout seams + flecks
    u, v = _uv_grid(s)
    tiles = 4.0
    tu = (u * tiles) % 1.0
    tv = (v * tiles) % 1.0
    gw = 0.022
    seam_u = np.minimum(tu, 1.0 - tu)
    seam_v = np.minimum(tv, 1.0 - tv)
    grout = np.clip(1.0 - np.minimum(seam_u, seam_v) / gw, 0.0, 1.0)
    grout = grout * grout

    # Subtle per-tile tonal variation so tiled grid reads immediately at medium distance!
    iu = np.floor(u * tiles).astype(np.int32)
    iv = np.floor(v * tiles).astype(np.int32)
    rng = np.random.default_rng(201)
    tile_var = rng.uniform(-0.035, 0.035, size=(int(tiles), int(tiles))).astype(np.float32)[iv, iu]

    marble = _periodic_fbm(s, [(6, 0.45), (14, 0.35), (32, 0.20)], seed=202)
    fleck_dark = _periodic_voronoi_flecks(s, 360, 2.6, seed=203)
    fleck_warm = _periodic_voronoi_flecks(s, 220, 3.2, seed=204)

    h = 0.72 + marble * 0.16 - grout * 0.65 - fleck_dark * 0.04
    base = 0.93 + tile_var + (marble - 0.5) * 0.08 - fleck_dark * 0.11 + fleck_warm * 0.04 - grout * 0.24
    r = np.clip(base + fleck_warm * 0.03, 0.0, 1.0)
    g = np.clip(base + fleck_warm * 0.015, 0.0, 1.0)
    b = np.clip(base - fleck_warm * 0.01, 0.0, 1.0)
    albedo = np.clip(np.stack([r, g, b], axis=-1) * 255.0, 0, 255).astype(np.uint8)
    rough = np.clip(0.32 + (marble - 0.5) * 0.12 + grout * 0.55 + fleck_dark * 0.08, 0.22, 0.94)
    return albedo, h, rough, 3.4


def gen_asphalt_saigon(s: int):
    broad = _periodic_fbm(s, [(4, 0.45), (10, 0.35), (24, 0.20)], seed=301)
    grit = _periodic_fbm(s, [(48, 0.45), (96, 0.35), (192, 0.20)], seed=302)
    pebbles = _periodic_voronoi_flecks(s, 900, 1.9, seed=303)
    h = broad * 0.35 + grit * 0.40 + pebbles * 0.25
    albedo = 0.88 + (broad - 0.5) * 0.16 + (grit - 0.5) * 0.12 + pebbles * 0.08
    rough = np.clip(0.76 + (broad - 0.5) * 0.22 - pebbles * 0.10, 0.48, 0.96)
    return _gray_to_rgb(albedo, (0.99, 0.995, 1.0)), h, rough, 3.2


def gen_terracotta_tile(s: int):
    # Running-bond architectural brick/terracotta steps with tactile clay surface
    u, v = _uv_grid(s)
    rows, cols = 8.0, 4.0
    row_i = np.floor(v * rows).astype(np.int32)
    u_off = (u * cols + (row_i % 2) * 0.5) % 1.0
    v_off = (v * rows) % 1.0
    mortar = np.clip(1.0 - np.minimum(np.minimum(u_off, 1.0 - u_off) / 0.032, np.minimum(v_off, 1.0 - v_off) / 0.065), 0.0, 1.0)
    clay = _periodic_fbm(s, [(8, 0.45), (24, 0.35), (64, 0.20)], seed=401)
    rng = np.random.default_rng(402)
    col_i = np.floor((u * cols + (row_i % 2) * 0.5) % cols).astype(np.int32)
    bvar = rng.uniform(-0.055, 0.055, size=(int(rows), int(cols))).astype(np.float32)[row_i % int(rows), col_i]
    h = 0.75 + clay * 0.20 - mortar * 0.65
    albedo = 0.92 + bvar + (clay - 0.5) * 0.12 - mortar * 0.18
    rough = np.clip(0.68 + (clay - 0.5) * 0.16 + mortar * 0.24, 0.52, 0.96)
    return _gray_to_rgb(albedo, (1.0, 0.985, 0.97)), h, rough, 3.2


def gen_acrylic_court(s: int):
    # Sân M outdoor blue basketball court matte fine-sand acrylic coating
    broad = _periodic_fbm(s, [(6, 0.5), (16, 0.5)], seed=501)
    sand = _periodic_fbm(s, [(64, 0.45), (128, 0.35), (256, 0.20)], seed=502)
    h = broad * 0.35 + sand * 0.65
    albedo = 0.93 + (broad - 0.5) * 0.09 + (sand - 0.5) * 0.08
    rough = np.clip(0.66 + (broad - 0.5) * 0.18, 0.48, 0.88)
    return _gray_to_rgb(albedo), h, rough, 2.0


def gen_concrete_roof(s: int):
    u, v = _uv_grid(s)
    panels = np.clip(1.0 - np.minimum(np.minimum((u * 2) % 1.0, 1.0 - (u * 2) % 1.0), np.minimum((v * 2) % 1.0, 1.0 - (v * 2) % 1.0)) / 0.018, 0.0, 1.0)
    n = _periodic_fbm(s, [(6, 0.4), (16, 0.3), (48, 0.2), (128, 0.1)], seed=601)
    h = n * 0.8 - panels * 0.35 + 0.2
    albedo = 0.90 + (n - 0.5) * 0.16 - panels * 0.14
    rough = np.clip(0.80 + (n - 0.5) * 0.16, 0.62, 0.96)
    return _gray_to_rgb(albedo), h, rough, 2.6


def gen_baobab_bark(s: int):
    # Fibrous vertical ridges for HCMUE's iconic 1993 Baobab trunk
    u, v = _uv_grid(s)
    warp = _periodic_fbm(s, [(6, 0.6), (14, 0.4)], seed=701)
    ridges = 0.5 + 0.5 * np.sin((u * 14.0 + warp * 1.45) * 2.0 * math.pi)
    fibers = _periodic_fbm(s, [(24, 0.5), (64, 0.5)], seed=702, aniso_xy=(2.5, 0.35))
    h = ridges * 0.55 + fibers * 0.45
    albedo = 0.86 + (h - 0.5) * 0.26
    rough = np.clip(0.84 + (1.0 - ridges) * 0.12, 0.68, 0.98)
    return _gray_to_rgb(albedo, (1.0, 0.97, 0.93)), h, rough, 4.2


def gen_foliage_leaf(s: int):
    # Stylized overlapping sunlit leaf clusters (Pixar painterly foliage canopy)
    leaves1 = _periodic_voronoi_flecks(s, 420, 14.0, seed=801)
    leaves2 = _periodic_voronoi_flecks(s, 650, 8.5, seed=802)
    mottle = _periodic_fbm(s, [(8, 0.5), (24, 0.5)], seed=803)
    h = leaves1 * 0.50 + leaves2 * 0.35 + mottle * 0.15
    albedo = 0.86 + (h - 0.5) * 0.24
    rough = np.clip(0.68 - leaves1 * 0.16 + mottle * 0.10, 0.46, 0.86)
    return _gray_to_rgb(albedo, (0.98, 1.0, 0.94)), h, rough, 3.0


def gen_wood_desk(s: int):
    # Warm honey-oak lecture desk & bench woodgrain planks
    u, v = _uv_grid(s)
    planks = 4.0
    pv = (v * planks) % 1.0
    seam = np.clip(1.0 - np.minimum(pv, 1.0 - pv) / 0.018, 0.0, 1.0)
    warp = _periodic_fbm(s, [(4, 0.6), (12, 0.4)], seed=901, aniso_xy=(0.4, 2.0))
    rings = 0.5 + 0.5 * np.sin((v * 18.0 + warp * 2.4) * 2.0 * math.pi)
    fine = _periodic_fbm(s, [(16, 0.4), (64, 0.6)], seed=902, aniso_xy=(0.3, 3.0))
    h = 0.65 + rings * 0.18 + fine * 0.17 - seam * 0.55
    albedo = 0.91 + (rings - 0.5) * 0.15 + (fine - 0.5) * 0.08 - seam * 0.22
    rough = np.clip(0.42 + (1.0 - rings) * 0.16 + seam * 0.35, 0.28, 0.86)
    return _gray_to_rgb(albedo, (1.0, 0.98, 0.94)), h, rough, 2.4


def gen_chalkboard_slate(s: int):
    # Dusty dark-green chalkboard with subtle chalk wipe streaks
    smudge = _periodic_fbm(s, [(4, 0.45), (10, 0.35), (24, 0.20)], seed=1001, aniso_xy=(0.6, 1.5))
    grain = _periodic_fbm(s, [(48, 0.5), (128, 0.5)], seed=1002)
    h = smudge * 0.4 + grain * 0.6
    albedo = 0.88 + (smudge - 0.45) * 0.22 + (grain - 0.5) * 0.06
    rough = np.clip(0.76 + (smudge - 0.5) * 0.18, 0.60, 0.94)
    return _gray_to_rgb(albedo), h, rough, 1.6


def gen_carpet_aisle(s: int):
    u, v = _uv_grid(s)
    rib = 0.5 + 0.5 * np.sin(u * 64.0 * 2.0 * math.pi)
    tuft = _periodic_fbm(s, [(48, 0.5), (128, 0.5)], seed=1101)
    h = rib * 0.45 + tuft * 0.55
    albedo = 0.90 + (h - 0.5) * 0.18
    rough = np.clip(0.88 + (tuft - 0.5) * 0.10, 0.78, 0.98)
    return _gray_to_rgb(albedo), h, rough, 2.8


def gen_fabric_fleece(s: int):
    # Soft brushed cotton hoodie weave (Stylized Pixar tactile fleece!)
    u, v = _uv_grid(s)
    warp_t = 0.5 + 0.5 * np.sin(u * 48.0 * 2.0 * math.pi)
    weft_t = 0.5 + 0.5 * np.sin(v * 48.0 * 2.0 * math.pi)
    weave = warp_t * 0.5 + weft_t * 0.5
    fuzz = _periodic_fbm(s, [(16, 0.35), (48, 0.35), (128, 0.30)], seed=1201)
    h = weave * 0.42 + fuzz * 0.58
    albedo = 0.94 + (h - 0.5) * 0.12
    rough = np.clip(0.84 + (fuzz - 0.5) * 0.14, 0.70, 0.96)
    return _gray_to_rgb(albedo), h, rough, 2.4


def gen_fabric_wool_knit(s: int):
    # Chunky cozy ribbed wool knit for Leo's knit beanie & varsity wool torso!
    u, v = _uv_grid(s)
    ribs = 0.5 + 0.5 * np.sin(u * 20.0 * 2.0 * math.pi)
    chevron = 0.5 + 0.5 * np.sin((v * 32.0 + np.abs(((u * 20.0) % 1.0) - 0.5) * 1.4) * 2.0 * math.pi)
    fuzz = _periodic_fbm(s, [(32, 0.5), (96, 0.5)], seed=1301)
    h = ribs * 0.52 + chevron * 0.33 + fuzz * 0.15
    albedo = 0.92 + (h - 0.5) * 0.18
    rough = np.clip(0.88 + (1.0 - ribs) * 0.08, 0.76, 0.98)
    return _gray_to_rgb(albedo), h, rough, 3.8


def gen_fabric_denim(s: int):
    # Diagonal cotton denim twill weave for pants/skirts
    u, v = _uv_grid(s)
    twill = 0.5 + 0.5 * np.sin((u * 56.0 + v * 56.0) * 2.0 * math.pi)
    cross = 0.5 + 0.5 * np.sin((u * 56.0 - v * 28.0) * 2.0 * math.pi)
    slub = _periodic_fbm(s, [(16, 0.4), (64, 0.6)], seed=1401, aniso_xy=(0.5, 2.0))
    h = twill * 0.50 + cross * 0.22 + slub * 0.28
    albedo = 0.92 + (twill - 0.5) * 0.11 + (slub - 0.5) * 0.09
    rough = np.clip(0.80 + (slub - 0.5) * 0.14, 0.66, 0.94)
    return _gray_to_rgb(albedo), h, rough, 2.6


def gen_leather_sneaker(s: int):
    # Fine tumbled leather / vulcanized rubber sneaker & backpack texture
    peb = _periodic_voronoi_flecks(s, 1100, 3.4, seed=1501)
    micro = _periodic_fbm(s, [(32, 0.5), (96, 0.5)], seed=1502)
    h = peb * 0.58 + micro * 0.42
    albedo = 0.94 + (h - 0.5) * 0.09
    rough = np.clip(0.46 + (1.0 - peb) * 0.22, 0.32, 0.72)
    return _gray_to_rgb(albedo), h, rough, 2.4


def gen_stylized_hair(s: int):
    # Soft directional combed Pixar hair strand normal
    u, v = _uv_grid(s)
    warp = _periodic_fbm(s, [(6, 0.6), (16, 0.4)], seed=1601)
    strands = 0.5 + 0.5 * np.sin((u * 38.0 + warp * 1.1) * 2.0 * math.pi)
    fine = _periodic_fbm(s, [(32, 0.5), (96, 0.5)], seed=1602, aniso_xy=(3.0, 0.35))
    h = strands * 0.62 + fine * 0.38
    albedo = 0.94 + (strands - 0.5) * 0.10
    rough = np.clip(0.44 + (1.0 - strands) * 0.18, 0.30, 0.68)
    return _gray_to_rgb(albedo), h, rough, 2.5


def gen_vinyl_skin(s: int):
    # Ultra-fine warm matte vinyl/peach skin micro-roughness (kills hard plastic specular!)
    fine = _periodic_fbm(s, [(32, 0.45), (96, 0.35), (192, 0.20)], seed=1701)
    h = fine
    albedo = 0.97 + (fine - 0.5) * 0.035
    rough = np.clip(0.56 + (fine - 0.5) * 0.10, 0.48, 0.68)
    return _gray_to_rgb(albedo, (1.0, 0.992, 0.985)), h, rough, 0.7


def gen_cat_fur(s: int):
    # Soft directional brushed stylized cat fur for Milo!
    u, v = _uv_grid(s)
    warp = _periodic_fbm(s, [(8, 0.5), (20, 0.5)], seed=1801)
    tufts = 0.5 + 0.5 * np.sin((u * 44.0 + warp * 1.8) * 2.0 * math.pi)
    fine = _periodic_fbm(s, [(28, 0.45), (84, 0.55)], seed=1802, aniso_xy=(2.8, 0.32))
    h = tufts * 0.55 + fine * 0.45
    albedo = 0.93 + (h - 0.5) * 0.15
    rough = np.clip(0.76 + (1.0 - tufts) * 0.16, 0.60, 0.94)
    return _gray_to_rgb(albedo, (1.0, 0.99, 0.97)), h, rough, 3.0


GENERATORS: dict[str, Callable[[int], tuple[np.ndarray, np.ndarray, np.ndarray, float]]] = {
    "plaster_stucco": gen_plaster_stucco,
    "terrazzo_sanhb": gen_terrazzo_sanhb,
    "asphalt_saigon": gen_asphalt_saigon,
    "terracotta_tile": gen_terracotta_tile,
    "acrylic_court": gen_acrylic_court,
    "concrete_roof": gen_concrete_roof,
    "baobab_bark": gen_baobab_bark,
    "foliage_leaf": gen_foliage_leaf,
    "wood_desk": gen_wood_desk,
    "chalkboard_slate": gen_chalkboard_slate,
    "carpet_aisle": gen_carpet_aisle,
    "fabric_fleece": gen_fabric_fleece,
    "fabric_wool_knit": gen_fabric_wool_knit,
    "fabric_denim": gen_fabric_denim,
    "leather_sneaker": gen_leather_sneaker,
    "stylized_hair": gen_stylized_hair,
    "vinyl_skin": gen_vinyl_skin,
    "cat_fur": gen_cat_fur,
}


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, dict[str, str]] = {}
    total_bytes = 0

    for name, fn in GENERATORS.items():
        albedo_u8, height_f32, rough_f32, n_str = fn(SIZE)
        normal_u8 = _height_to_normal(height_f32, strength=n_str)
        rough_u8 = np.clip(rough_f32 * 255.0, 0, 255).astype(np.uint8)

        p_alb = OUT_DIR / f"{name}_albedo.webp"
        p_nrm = OUT_DIR / f"{name}_normal.webp"
        p_rgh = OUT_DIR / f"{name}_rough.webp"

        Image.fromarray(albedo_u8, mode="RGB").save(p_alb, format="WEBP", quality=88, method=4)
        Image.fromarray(normal_u8, mode="RGB").save(p_nrm, format="WEBP", quality=92, method=4)
        Image.fromarray(rough_u8, mode="L").save(p_rgh, format="WEBP", quality=86, method=4)

        sz = p_alb.stat().st_size + p_nrm.stat().st_size + p_rgh.stat().st_size
        total_bytes += sz
        manifest[name] = {
            "albedo": p_alb.name,
            "normal": p_nrm.name,
            "rough": p_rgh.name,
        }
        print(f"  [PBR V4] {name:18s} -> {sz / 1024:6.1f} KB (albedo + normal + rough)")

    man_path = OUT_DIR / "manifest.json"
    man_path.write_text(json.dumps({"version": "4.0", "size": SIZE, "sets": manifest}, indent=2), encoding="utf-8")
    print(f"[PBR V4 DONE] {len(manifest)} seamless sets ({len(manifest) * 3} WebPs) | Total: {total_bytes / (1024 * 1024):.2f} MB -> {OUT_DIR}")


if __name__ == "__main__":
    main()
