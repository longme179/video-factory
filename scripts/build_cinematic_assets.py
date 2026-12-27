#!/usr/bin/env python3
"""
Build & organize the reusable Cinematic 3D Starter Pack (`assets/cinematic_3d/`):
  1. Ensures CC0 Poly Haven HDRIs (3 skies), PBR textures (6 materials incl. rustic wood),
     OFL Storybook Serif fonts, and Earth-from-orbit maps are present.
  2. Generates 12 ultra-crisp supersampled (2048->512 RGBA) 2D Cartoon Face Decals
     for UV-swap acting (Kael, Boss Ironjaw, Minion, Townsfolk, Grumpy Penguin)
     + a contact preview (`faces/_face_atlas_preview.jpg`).
  3. Curates & indexes CC0 SFX from `town-story-engine` and 3D avatar/rig paths
     into `assets/cinematic_3d/MANIFEST.json`.
"""

from __future__ import annotations

import json
import math
import pathlib
import urllib.request
from PIL import Image, ImageDraw, ImageFilter

REPO = pathlib.Path(__file__).resolve().parent.parent
ROOT = REPO / "assets" / "cinematic_3d"
UA = {"User-Agent": "video-factory-asset-builder/1.0 (CC0 Poly Haven client)"}


def _fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def _download(url: str, dest: pathlib.Path) -> pathlib.Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 1000:
        return dest
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        dest.write_bytes(r.read())
    return dest


def ensure_rustic_wood(download_log: dict) -> None:
    """Download a weathered medieval wood plank PBR set for shields, scaffolds, and market stalls."""
    if "rustic_wood" in download_log.get("pbr", {}):
        return
    textures = _fetch_json("https://api.polyhaven.com/assets?t=textures")
    best = None
    for aid, meta in textures.items():
        name_l = (aid + " " + meta.get("name", "")).lower()
        tags = set(t.lower() for t in meta.get("tags", []) + meta.get("categories", []))
        if "plank" in name_l and any(k in name_l or k in tags for k in ("weathered", "old", "rough", "medieval", "rustic", "aged", "bark")):
            if "laminate" not in name_l:
                score = meta.get("download_count", 0)
                if not best or score > best[0]:
                    best = (score, aid, meta.get("name", aid))
    if not best:
        return
    _, aid, name = best
    files = _fetch_json(f"https://api.polyhaven.com/files/{aid}")
    mat_dir = ROOT / "pbr" / "rustic_wood"
    mat_dir.mkdir(parents=True, exist_ok=True)
    saved = {}
    for map_key in ("Diffuse", "nor_gl", "Rough", "Displacement", "AO"):
        if map_key in files and "1k" in files[map_key]:
            sub = files[map_key]["1k"]
            fmt = "jpg" if "jpg" in sub else next(iter(sub.keys()))
            dest = _download(sub[fmt]["url"], mat_dir / f"rustic_wood_{map_key.lower()}.{fmt}")
            saved[map_key.lower()] = str(dest.relative_to(ROOT))
    download_log.setdefault("pbr", {})["rustic_wood"] = {
        "id": aid,
        "name": name,
        "license": "CC0",
        "maps": saved,
    }
    print(f"Added rustic_wood -> {aid} ({name})")


# ---------------------------------------------------------------------------
# Supersampled 2D Cartoon Face Decal Generator (2048 -> 512 RGBA)
# Designed for Roblox-R15 / Mini-Pixar UV-swap facial acting
# ---------------------------------------------------------------------------
S = 2048
OUT = 512

INK = (26, 22, 30, 255)
WHITE = (252, 252, 255, 255)
CREAM = (248, 240, 225, 255)
BLUSH = (242, 138, 138, 130)
KAEL_IRIS = (74, 152, 228, 255)
KAEL_IRIS_DARK = (32, 74, 138, 255)
BROW_BROWN = (72, 46, 30, 255)
BROW_DARK = (34, 30, 42, 255)
MOUTH_RED = (142, 34, 48, 255)
TONGUE = (228, 102, 114, 255)
SWEAT_BLUE = (118, 206, 255, 235)
SWEAT_LIGHT = (220, 246, 255, 245)


def _new_canvas() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def _save_face(img: Image.Image, path: pathlib.Path) -> pathlib.Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    out = img.resize((OUT, OUT), Image.Resampling.LANCZOS)
    out.save(path, "PNG")
    return path


def _draw_thick_arc(d: ImageDraw.ImageDraw, pts: list[tuple[float, float]], width: int, color=INK) -> None:
    d.line(pts, fill=color, width=width, joint="curve")
    r = width // 2
    for px, py in (pts[0], pts[-1]):
        d.ellipse([px - r, py - r, px + r, py + r], fill=color)


def _draw_kael_eye(d: ImageDraw.ImageDraw, cx: int, cy: int, lid_ratio: float = 0.42, look_x: int = 0) -> None:
    """Half-lidded cool anime-Roblox eye with ice-blue iris & crisp double highlight."""
    ew, eh = 240, 230
    x0, y0, x1, y1 = cx - ew // 2, cy - eh // 2, cx + ew // 2, cy + eh // 2
    # Sclera oval
    d.ellipse([x0, y0, x1, y1], fill=WHITE, outline=INK, width=22)
    # Iris + pupil
    ir = 82
    ix, iy = cx + look_x, cy + 16
    d.ellipse([ix - ir, iy - ir, ix + ir, iy + ir], fill=KAEL_IRIS, outline=KAEL_IRIS_DARK, width=10)
    pr = 44
    d.ellipse([ix - pr, iy - pr, ix + pr, iy + pr], fill=INK)
    # Glossy catchlights
    d.ellipse([ix - 54, iy - 50, ix - 14, iy - 12], fill=WHITE)
    d.ellipse([ix + 18, iy + 18, ix + 40, iy + 40], fill=(215, 240, 255, 230))
    # Heavy cool upper eyelid mask (cuts across top of eye)
    lid_y = int(y0 + eh * lid_ratio)
    d.rectangle([x0 - 20, y0 - 20, x1 + 20, lid_y], fill=(0, 0, 0, 0))
    # Thick upper lash line
    _draw_thick_arc(
        d,
        [(x0 - 16, lid_y + 10), (cx, lid_y - 12), (x1 + 16, lid_y + 10)],
        width=36,
        color=INK,
    )


def _draw_sweatdrop(d: ImageDraw.ImageDraw, cx: int, cy: int, scale: float = 1.0) -> None:
    r = int(68 * scale)
    tip = (cx, cy - int(150 * scale))
    pts = [
        tip,
        (cx + int(r * 0.92), cy - int(10 * scale)),
        (cx + r, cy + int(45 * scale)),
        (cx, cy + int(95 * scale)),
        (cx - r, cy + int(45 * scale)),
        (cx - int(r * 0.92), cy - int(10 * scale)),
    ]
    d.polygon(pts, fill=SWEAT_BLUE, outline=INK)
    d.ellipse([cx - r, cy - int(25 * scale), cx + r, cy + int(95 * scale)], fill=SWEAT_BLUE, outline=INK, width=14)
    # Repaint inner fill cleanly so seam disappears
    d.polygon([tip, (cx + int(r * 0.8), cy + int(10 * scale)), (cx - int(r * 0.8), cy + int(10 * scale))], fill=SWEAT_BLUE)
    # Gloss shine
    d.ellipse([cx - int(36 * scale), cy + int(8 * scale), cx - int(8 * scale), cy + int(56 * scale)], fill=SWEAT_LIGHT)


def gen_kael_cool() -> Image.Image:
    img, d = _new_canvas()
    _draw_kael_eye(d, 690, 910, lid_ratio=0.45, look_x=10)
    _draw_kael_eye(d, 1358, 910, lid_ratio=0.45, look_x=10)
    # Calm slightly angled brows
    _draw_thick_arc(d, [(510, 740), (690, 725), (860, 755)], 42, BROW_BROWN)
    _draw_thick_arc(d, [(1188, 755), (1358, 725), (1538, 740)], 42, BROW_BROWN)
    # Subtle confident smirk
    _draw_thick_arc(d, [(860, 1390), (1040, 1415), (1215, 1345)], 34, INK)
    return img


def gen_kael_deadpan() -> Image.Image:
    img, d = _new_canvas()
    _draw_kael_eye(d, 690, 920, lid_ratio=0.52, look_x=0)
    _draw_kael_eye(d, 1358, 920, lid_ratio=0.52, look_x=0)
    # Perfectly flat unbothered brows
    _draw_thick_arc(d, [(520, 755), (855, 755)], 40, BROW_BROWN)
    _draw_thick_arc(d, [(1193, 755), (1528, 755)], 40, BROW_BROWN)
    # Flat horizontal deadpan mouth
    _draw_thick_arc(d, [(890, 1410), (1158, 1410)], 34, INK)
    return img


def gen_kael_inhale() -> Image.Image:
    """Mid-inhale before a world-shattering sneeze ('ah... ah...')."""
    img, d = _new_canvas()
    # Tightly squinting upward brows + pinched eyes
    _draw_thick_arc(d, [(540, 740), (700, 790), (850, 720)], 42, BROW_BROWN)
    _draw_thick_arc(d, [(1198, 720), (1348, 790), (1508, 740)], 42, BROW_BROWN)
    # Tight > < squinted eyes
    _draw_thick_arc(d, [(555, 865), (785, 935), (555, 1005)], 44, INK)
    _draw_thick_arc(d, [(1493, 865), (1263, 935), (1493, 1005)], 44, INK)
    # Subtle rosy nose twitch + pinched 'o' inhale mouth
    d.ellipse([960, 1080, 1088, 1170], fill=(242, 135, 135, 165))
    d.ellipse([924, 1315, 1124, 1500], fill=MOUTH_RED, outline=INK, width=28)
    d.ellipse([965, 1415, 1083, 1485], fill=TONGUE)
    # Tension quiver marks
    _draw_thick_arc(d, [(420, 880), (455, 935), (420, 990)], 20, INK)
    _draw_thick_arc(d, [(1628, 880), (1593, 935), (1628, 990)], 20, INK)
    return img


def gen_kael_sneeze() -> Image.Image:
    """Maximum anime sneeze burst face."""
    img, d = _new_canvas()
    # Fierce tightly clenched > < eyes
    _draw_thick_arc(d, [(515, 810), (815, 930), (515, 1050)], 54, INK)
    _draw_thick_arc(d, [(1533, 810), (1233, 930), (1533, 1050)], 54, INK)
    # Crinkled eyebrows slammed down
    _draw_thick_arc(d, [(520, 680), (840, 780)], 48, BROW_BROWN)
    _draw_thick_arc(d, [(1528, 680), (1208, 780)], 48, BROW_BROWN)
    # Giant blasting mouth with top teeth + tongue
    box = [670, 1170, 1378, 1640]
    d.rounded_rectangle(box, radius=180, fill=MOUTH_RED, outline=INK, width=32)
    d.rounded_rectangle([725, 1190, 1323, 1295], radius=45, fill=WHITE, outline=INK, width=16)
    d.ellipse([800, 1445, 1248, 1625], fill=TONGUE)
    d.rounded_rectangle(box, radius=180, outline=INK, width=32)
    # Cheek blush
    d.ellipse([430, 1070, 630, 1190], fill=BLUSH)
    d.ellipse([1418, 1070, 1618, 1190], fill=BLUSH)
    return img


def gen_boss_smug() -> Image.Image:
    """Oversized cartoon eyes + giant gap-toothed boastful grin (inspired by @idlemerchantrng)."""
    img, d = _new_canvas()
    # Huge white cartoon eyes touching near bridge
    for cx, px in ((760, 795), (1288, 1253)):
        d.ellipse([cx - 220, 650, cx + 220, 1110], fill=WHITE, outline=INK, width=28)
        d.ellipse([px - 68, 835, px + 68, 985], fill=INK)
        d.ellipse([px - 42, 855, px - 6, 895], fill=WHITE)
    # Thick goofy raised brows
    _draw_thick_arc(d, [(520, 585), (760, 505), (960, 590)], 56, BROW_DARK)
    _draw_thick_arc(d, [(1088, 590), (1288, 505), (1528, 585)], 56, BROW_DARK)
    # Giant wide toothy grin with comedic tooth divider lines
    mbox = [550, 1190, 1498, 1620]
    d.chord(mbox, start=0, end=180, fill=WHITE, outline=INK, width=30)
    d.line([(550, 1405), (1498, 1405)], fill=INK, width=30)
    # Tooth vertical seams + cute gap
    for tx in (760, 945, 1105, 1288):
        d.line([(tx, 1405), (tx, 1590)], fill=INK, width=18)
    d.rectangle([975, 1418, 1075, 1525], fill=MOUTH_RED)
    # Re-stroke outer chord cleanly
    d.arc(mbox, start=0, end=180, fill=INK, width=32)
    return img


def gen_boss_laugh() -> Image.Image:
    """Boastful arched ^ ^ laughing eyes + huge open laughing mouth."""
    img, d = _new_canvas()
    # Happy ^ ^ arches
    _draw_thick_arc(d, [(565, 920), (760, 745), (955, 920)], 54, INK)
    _draw_thick_arc(d, [(1093, 920), (1288, 745), (1483, 920)], 54, INK)
    _draw_thick_arc(d, [(535, 650), (760, 575), (955, 650)], 52, BROW_DARK)
    _draw_thick_arc(d, [(1093, 650), (1288, 575), (1513, 650)], 52, BROW_DARK)
    # Giant roaring open mouth
    mbox = [540, 1080, 1508, 1680]
    d.chord(mbox, start=0, end=180, fill=MOUTH_RED, outline=INK, width=32)
    d.rectangle([600, 1380, 1448, 1480], fill=WHITE, outline=INK, width=20)
    d.ellipse([760, 1510, 1288, 1670], fill=TONGUE)
    d.line([(540, 1380), (1508, 1380)], fill=INK, width=32)
    d.arc(mbox, start=0, end=180, fill=INK, width=34)
    return img


def gen_boss_confused() -> Image.Image:
    """One brow high, one flat, blinking sideways in confusion."""
    img, d = _new_canvas()
    # Left eye wide, right eye squinting
    d.ellipse([545, 700, 965, 1120], fill=WHITE, outline=INK, width=28)
    d.ellipse([785, 865, 905, 995], fill=INK)
    d.ellipse([805, 880, 835, 910], fill=WHITE)
    d.ellipse([1095, 770, 1495, 1110], fill=WHITE, outline=INK, width=28)
    d.ellipse([1315, 885, 1425, 1000], fill=INK)
    d.ellipse([1330, 898, 1358, 926], fill=WHITE)
    # Asymmetric brows
    _draw_thick_arc(d, [(520, 580), (755, 515), (960, 610)], 52, BROW_DARK)
    _draw_thick_arc(d, [(1095, 725), (1300, 705), (1510, 740)], 52, BROW_DARK)
    # Crooked skeptical mouth
    _draw_thick_arc(d, [(820, 1435), (1050, 1390), (1250, 1465)], 36, INK)
    return img


def gen_boss_shock() -> Image.Image:
    """Massive O_O cartoon eyes with pinpoint pupils + jagged gritted-teeth horror mouth."""
    img, d = _new_canvas()
    for cx in (755, 1293):
        d.ellipse([cx - 245, 625, cx + 245, 1145], fill=WHITE, outline=INK, width=30)
        d.ellipse([cx - 42, 845, cx + 42, 929], fill=INK)
        d.ellipse([cx - 24, 858, cx - 4, 878], fill=WHITE)
    # High alarmed brows
    _draw_thick_arc(d, [(515, 565), (755, 470), (960, 565)], 50, BROW_DARK)
    _draw_thick_arc(d, [(1088, 565), (1293, 470), (1533, 565)], 50, BROW_DARK)
    # Wobbly rectangular grit-teeth horror mouth
    mbox = [675, 1265, 1373, 1565]
    d.rounded_rectangle(mbox, radius=75, fill=WHITE, outline=INK, width=30)
    d.line([(695, 1415), (1353, 1415)], fill=INK, width=20)
    for tx in (835, 975, 1115, 1245):
        d.line([(tx, 1280), (tx, 1550)], fill=INK, width=18)
    _draw_sweatdrop(d, 1640, 760, scale=1.0)
    return img


def gen_boss_scream() -> Image.Image:
    """Mid-flight 'NOT NOOOOW!!' screaming face."""
    img, d = _new_canvas()
    # Squeezed panic eyes
    _draw_thick_arc(d, [(545, 700), (860, 845), (545, 985)], 54, INK)
    _draw_thick_arc(d, [(1503, 700), (1188, 845), (1503, 985)], 54, INK)
    # Huge vertical screaming oval mouth
    mbox = [660, 1050, 1388, 1750]
    d.ellipse(mbox, fill=MOUTH_RED, outline=INK, width=34)
    d.chord([690, 1065, 1358, 1285], start=180, end=360, fill=WHITE, outline=INK, width=18)
    d.ellipse([800, 1520, 1248, 1735], fill=TONGUE)
    d.ellipse(mbox, outline=INK, width=34)
    _draw_sweatdrop(d, 415, 830, scale=0.9)
    _draw_sweatdrop(d, 1640, 810, scale=1.0)
    return img


def gen_minion_nervous() -> Image.Image:
    """Wide worried eyes looking sideways + tiny 'o' mouth + sweatdrop ('Uh... boss?')."""
    img, d = _new_canvas()
    for cx in (755, 1293):
        d.ellipse([cx - 210, 710, cx + 210, 1140], fill=WHITE, outline=INK, width=26)
        d.ellipse([cx + 15, 855, cx + 125, 965], fill=INK)
        d.ellipse([cx + 32, 870, cx + 62, 900], fill=WHITE)
    # Worried upturned inner brows
    _draw_thick_arc(d, [(545, 675), (755, 645), (945, 575)], 44, BROW_DARK)
    _draw_thick_arc(d, [(1103, 575), (1293, 645), (1503, 675)], 44, BROW_DARK)
    # Tiny nervous 'o' mouth
    d.ellipse([935, 1330, 1113, 1515], fill=MOUTH_RED, outline=INK, width=28)
    _draw_sweatdrop(d, 1610, 740, scale=1.05)
    return img


def gen_town_happy() -> Image.Image:
    """Warm friendly townsfolk/baker face with glossy dot eyes & rosy cheeks."""
    img, d = _new_canvas()
    for cx in (740, 1308):
        d.ellipse([cx - 90, 800, cx + 90, 1020], fill=INK)
        d.ellipse([cx - 50, 830, cx - 5, 885], fill=WHITE)
        d.ellipse([cx + 12, 930, cx + 38, 958], fill=WHITE)
    # Friendly gentle brows
    _draw_thick_arc(d, [(600, 715), (740, 675), (875, 715)], 34, BROW_BROWN)
    _draw_thick_arc(d, [(1173, 715), (1308, 675), (1448, 715)], 34, BROW_BROWN)
    # Rosy cheeks
    d.ellipse([480, 1065, 680, 1185], fill=BLUSH)
    d.ellipse([1368, 1065, 1568, 1185], fill=BLUSH)
    # Happy open U smile
    _draw_thick_arc(d, [(820, 1280), (1024, 1445), (1228, 1280)], 38, INK)
    return img


def gen_penguin_grumpy() -> Image.Image:
    """Deadpan grumpy penguin bystander eyes (beak is 3D geometry)."""
    img, d = _new_canvas()
    for cx in (720, 1328):
        d.ellipse([cx - 175, 760, cx + 175, 1110], fill=WHITE, outline=INK, width=26)
        d.ellipse([cx - 65, 895, cx + 65, 1025], fill=INK)
        d.ellipse([cx - 38, 912, cx - 8, 942], fill=WHITE)
        # Heavy flat grumpy lid
        d.rectangle([cx - 190, 740, cx + 190, 915], fill=(0, 0, 0, 0))
        _draw_thick_arc(d, [(cx - 185, 905), (cx + 185, 925)], 42, INK)
    return img


FACE_GENERATORS = {
    "kael_cool": gen_kael_cool,
    "kael_deadpan": gen_kael_deadpan,
    "kael_inhale": gen_kael_inhale,
    "kael_sneeze": gen_kael_sneeze,
    "boss_smug": gen_boss_smug,
    "boss_laugh": gen_boss_laugh,
    "boss_confused": gen_boss_confused,
    "boss_shock": gen_boss_shock,
    "boss_scream": gen_boss_scream,
    "minion_nervous": gen_minion_nervous,
    "town_happy": gen_town_happy,
    "penguin_grumpy": gen_penguin_grumpy,
}


def build_faces() -> dict:
    faces_dir = ROOT / "faces"
    faces_dir.mkdir(parents=True, exist_ok=True)
    saved = {}
    tiles = []
    for name, fn in FACE_GENERATORS.items():
        img = fn()
        p = _save_face(img, faces_dir / f"{name}.png")
        saved[name] = str(p.relative_to(ROOT))
        # Compose onto warm skin card for preview atlas
        bg = Image.new("RGBA", (OUT, OUT), (242, 206, 174, 255) if not name.startswith("penguin") else (225, 232, 240, 255))
        card = Image.alpha_composite(bg, Image.open(p).convert("RGBA"))
        cd = ImageDraw.Draw(card)
        cd.rectangle([0, OUT - 46, OUT, OUT], fill=(18, 18, 24, 210))
        cd.text((16, OUT - 36), name, fill=(255, 245, 220, 255))
        tiles.append(card.convert("RGB"))

    # 4x3 atlas preview
    cols, rows = 4, 3
    atlas = Image.new("RGB", (cols * OUT, rows * OUT), (24, 24, 30))
    for idx, tile in enumerate(tiles):
        r, c = divmod(idx, cols)
        atlas.paste(tile, (c * OUT, r * OUT))
    atlas.save(faces_dir / "_face_atlas_preview.jpg", "JPEG", quality=92)
    print(f"Generated {len(saved)} faces + _face_atlas_preview.jpg")
    return saved


def catalog_existing_assets() -> dict:
    tse_root = REPO / "tools" / "roblox_native" / "town-story-engine" / "assets"
    sfx_dir = tse_root / "sfx"
    sfx_files = sorted(p.name for p in sfx_dir.glob("*.wav")) if sfx_dir.exists() else []
    sfx_buckets = {
        "ambience": [f for f in sfx_files if f.startswith("amb_")],
        "footsteps": [f for f in sfx_files if "footstep" in f or "step" in f or "walk" in f],
        "impacts": [f for f in sfx_files if any(k in f for k in ("hit", "impact", "bodyfall", "slam", "crash", "thud", "punch", "explosion", "boom"))],
        "whooshes": [f for f in sfx_files if any(k in f for k in ("whoosh", "woosh", "wind", "zip", "swoosh"))],
        "comedy_ui": [f for f in sfx_files if any(k in f for k in ("pop", "ding", "bell", "boing", "chime", "bird", "laugh", "gasp"))],
        "all_count": len(sfx_files),
        "base_dir": str(sfx_dir.relative_to(REPO)) if sfx_dir.exists() else "",
    }
    avatars_dir = tse_root / "avatars_classic"
    avatars = sorted(d.name for d in avatars_dir.iterdir() if d.is_dir()) if avatars_dir.exists() else []
    models_dir = tse_root / "models"
    models = sorted(d.name for d in models_dir.iterdir() if d.is_dir()) if models_dir.exists() else []
    return {
        "sfx": sfx_buckets,
        "roblox_avatars": {"count": len(avatars), "names": avatars, "base_dir": str(avatars_dir.relative_to(REPO)) if avatars_dir.exists() else ""},
        "roblox_3d_props": {"count": len(models), "base_dir": str(models_dir.relative_to(REPO)) if models_dir.exists() else ""},
        "rbx_templates_blend": "tools/roblox_blender/RBX_Toolbox/RBX_Templates.blend",
        "voices": {
            "InThisTown_Viral": "assets/voices/in_this_town_viral/InThisTown_Viral.voice",
            "InThisTown_Hype": "assets/voices/in_this_town_hype/InThisTown_Hype.voice",
            "InThisTown_Punchline": "assets/voices/in_this_town_punchline/InThisTown_Punchline.voice",
        },
    }


def main() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    log_path = ROOT / "_download_log.json"
    download_log = json.loads(log_path.read_text()) if log_path.exists() else {}
    ensure_rustic_wood(download_log)
    log_path.write_text(json.dumps(download_log, indent=2))

    faces = build_faces()
    local_catalog = catalog_existing_assets()

    manifest = {
        "version": "2.0-cinematic-starter-pack",
        "render_standard": {
            "engine": "Blender 5.2 EEVEE Next",
            "resolution": "1080x1920",
            "fps": 24,
            "dof": True,
            "caption_style": "Storybook Serif (warm-white + thick black outline)",
            "loop_standard": "Frame-0 / Frame-End seamless sentence + pose match-cut",
        },
        "hdri": download_log.get("hdri", {}),
        "pbr": download_log.get("pbr", {}),
        "fonts": download_log.get("fonts", {}),
        "earth": download_log.get("earth", {}),
        "faces_2d": faces,
        "local_libraries": local_catalog,
    }
    (ROOT / "MANIFEST.json").write_text(json.dumps(manifest, indent=2))
    print(f"\nSaved {ROOT / 'MANIFEST.json'}")
    print(f"SFX indexed: {local_catalog['sfx']['all_count']} files | Avatars: {local_catalog['roblox_avatars']['count']} | 3D Props: {local_catalog['roblox_3d_props']['count']}")


if __name__ == "__main__":
    main()
