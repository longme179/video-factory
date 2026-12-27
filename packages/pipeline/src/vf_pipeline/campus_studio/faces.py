"""
Stylized Anime/Chibi (1:3.8 proportion) 2D Face Decal Suite for the 6-Character
HCMUE Campus Studio Ensemble (`assets/campus_studio/faces/`).
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parents[5]
FACES_DIR = REPO_ROOT / "assets" / "campus_studio" / "faces"

S = 1024
OUT = 512
INK = (30, 24, 42, 255)
WHITE = (255, 255, 255, 255)
BLUSH = (255, 138, 152, 140)
MOUTH = (206, 66, 86, 255)
TONGUE = (252, 136, 150, 255)


def _new() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def _save(im: Image.Image, name: str) -> Path:
    FACES_DIR.mkdir(parents=True, exist_ok=True)
    p = FACES_DIR / name
    im.resize((OUT, OUT), Image.Resampling.LANCZOS).save(p, "PNG")
    return p


def _arc(d: ImageDraw.ImageDraw, pts: list[tuple[float, float]], w: int, col=INK) -> None:
    d.line(pts, fill=col, width=w, joint="curve")
    r = w // 2
    for px, py in (pts[0], pts[-1]):
        d.ellipse([px - r, py - r, px + r, py + r], fill=col)


def _anime_eye(
    d: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    iris_main: tuple[int, int, int, int],
    iris_low: tuple[int, int, int, int],
    rx: int = 86,
    ry: int = 106,
    lid_cut: float = 0.0,
    look_x: int = 0,
    pupil_scale: float = 1.0,
) -> None:
    """Clean expressive anime-chibi eye with thick lash curve, two-tone iris & crisp catchlights."""
    # White sclera
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=WHITE)
    # Two-tone iris
    irx, iry = int(rx * 0.72), int(ry * 0.78)
    ix = cx + look_x
    d.ellipse([ix - irx, cy - iry + 8, ix + irx, cy + iry + 4], fill=iris_main)
    d.ellipse([ix - int(irx * 0.78), cy + 12, ix + int(irx * 0.78), cy + iry], fill=iris_low)
    # Pupil
    pr = int(irx * 0.48 * pupil_scale)
    d.ellipse([ix - pr, cy - pr + 8, ix + pr, cy + pr + 8], fill=INK)
    # Double glossy anime catchlights
    d.ellipse([ix - int(irx * 0.65), cy - int(iry * 0.56), ix - int(irx * 0.14), cy - int(iry * 0.10)], fill=WHITE)
    d.ellipse([ix + int(irx * 0.18), cy + int(iry * 0.25), ix + int(irx * 0.44), cy + int(iry * 0.50)], fill=(255, 255, 255, 235))
    # Optional cool upper-lid mask
    if lid_cut > 0.01:
        ly = int(cy - ry + (2 * ry) * lid_cut)
        d.rectangle([cx - rx - 15, cy - ry - 15, cx + rx + 15, ly], fill=(0, 0, 0, 0))
        _arc(d, [(cx - rx - 8, ly + 8), (cx, ly - 8), (cx + rx + 8, ly + 8)], 26, INK)
    else:
        # Expressive upper anime lash arc
        _arc(d, [(cx - rx - 10, cy - int(ry * 0.42)), (cx, cy - ry - 4), (cx + rx + 10, cy - int(ry * 0.42))], 26, INK)


def _blush(d: ImageDraw.ImageDraw, y: int = 620) -> None:
    d.ellipse([190, y - 28, 315, y + 28], fill=BLUSH)
    d.ellipse([709, y - 28, 834, y + 28], fill=BLUSH)


def gen_minh_happy() -> Image.Image:
    im, d = _new()
    _anime_eye(d, 345, 490, (42, 140, 152, 255), (102, 218, 210, 255))
    _anime_eye(d, 679, 490, (42, 140, 152, 255), (102, 218, 210, 255))
    _arc(d, [(265, 338), (345, 316), (420, 336)], 18, (64, 48, 42, 255))
    _arc(d, [(604, 336), (679, 316), (759, 338)], 18, (64, 48, 42, 255))
    _blush(d)
    _arc(d, [(442, 650), (512, 704), (582, 650)], 20, INK)
    return im


def gen_minh_shock() -> Image.Image:
    im, d = _new()
    _anime_eye(d, 342, 488, (54, 152, 168, 255), (124, 232, 224, 255), rx=96, ry=116, pupil_scale=0.52)
    _anime_eye(d, 682, 488, (54, 152, 168, 255), (124, 232, 224, 255), rx=96, ry=116, pupil_scale=0.52)
    _arc(d, [(255, 305), (342, 265), (420, 302)], 20, (64, 48, 42, 255))
    _arc(d, [(604, 302), (682, 265), (769, 305)], 20, (64, 48, 42, 255))
    d.rounded_rectangle([420, 622, 604, 780], radius=68, fill=MOUTH, outline=INK, width=18)
    d.ellipse([454, 710, 570, 772], fill=TONGUE)
    d.rounded_rectangle([420, 622, 604, 780], radius=68, outline=INK, width=18)
    return im


def gen_linh_cheerful() -> Image.Image:
    im, d = _new()
    _anime_eye(d, 345, 490, (196, 98, 42, 255), (255, 190, 96, 255), rx=92, ry=112)
    _anime_eye(d, 679, 490, (196, 98, 42, 255), (255, 190, 96, 255), rx=92, ry=112)
    _arc(d, [(265, 330), (345, 305), (420, 326)], 16, (94, 52, 34, 255))
    _arc(d, [(604, 326), (679, 305), (759, 330)], 16, (94, 52, 34, 255))
    _blush(d, 632)
    d.chord([418, 605, 606, 755], start=0, end=180, fill=MOUTH, outline=INK, width=18)
    d.ellipse([458, 695, 566, 750], fill=TONGUE)
    d.line([(418, 680), (606, 680)], fill=INK, width=18)
    d.arc([418, 605, 606, 755], start=0, end=180, fill=INK, width=18)
    return im


def gen_hung_strict() -> Image.Image:
    im, d = _new()
    _anime_eye(d, 340, 520, (52, 60, 82, 255), (104, 122, 158, 255), rx=86, ry=96, lid_cut=0.34)
    _anime_eye(d, 684, 520, (52, 60, 82, 255), (104, 122, 158, 255), rx=86, ry=96, lid_cut=0.34)
    _arc(d, [(248, 376), (432, 418)], 28, (68, 72, 86, 255))
    _arc(d, [(776, 376), (592, 418)], 28, (68, 72, 86, 255))
    # Expressive stern frown positioned cleanly lower on chin
    _arc(d, [(420, 742), (512, 706), (604, 742)], 24, INK)
    return im


def gen_khai_deadpan() -> Image.Image:
    im, d = _new()
    # Larger, more luminous cool blue eyes positioned lower on face so readable even at medium distance!
    _anime_eye(d, 336, 525, (64, 102, 212, 255), (138, 188, 255, 255), rx=102, ry=114, lid_cut=0.38, look_x=10)
    _anime_eye(d, 688, 525, (64, 102, 212, 255), (138, 188, 255, 255), rx=102, ry=114, lid_cut=0.38, look_x=10)
    _arc(d, [(244, 388), (424, 398)], 22, (36, 34, 48, 255))
    _arc(d, [(600, 398), (780, 388)], 22, (36, 34, 48, 255))
    _arc(d, [(430, 738), (528, 742), (608, 706)], 22, INK)
    return im


def gen_chu_nam_warm() -> Image.Image:
    im, d = _new()
    # Friendly crescent laughing eyes + cozy mustache!
    _arc(d, [(268, 490), (345, 428), (422, 490)], 26, INK)
    _arc(d, [(602, 490), (679, 428), (756, 490)], 26, INK)
    _arc(d, [(262, 355), (345, 335), (422, 355)], 22, (74, 58, 52, 255))
    _arc(d, [(602, 355), (679, 335), (762, 355)], 22, (74, 58, 52, 255))
    _blush(d, 575)
    # Cozy curved mustache
    _arc(d, [(380, 640), (455, 608), (512, 628), (569, 608), (644, 640)], 34, (74, 58, 52, 255))
    _arc(d, [(442, 695), (512, 742), (582, 695)], 20, INK)
    return im


def gen_cat_curious() -> Image.Image:
    im, d = _new()
    # Big glowing emerald-amber anime cat eyes + tiny ':3' cat mouth!
    _anime_eye(d, 325, 485, (198, 134, 24, 255), (255, 214, 72, 255), rx=108, ry=118)
    _anime_eye(d, 699, 485, (198, 134, 24, 255), (255, 214, 72, 255), rx=108, ry=118)
    # Cute pink triangle nose
    d.polygon([(484, 598), (540, 598), (512, 636)], fill=(255, 138, 152, 255), outline=INK)
    # ':3' cat mouth
    _arc(d, [(426, 668), (469, 704), (512, 654), (555, 704), (598, 668)], 20, INK)
    # Whiskers
    for dy in (-22, 16):
        _arc(d, [(135, 610 + dy), (255, 625 + dy // 2)], 12, INK)
        _arc(d, [(889, 610 + dy), (769, 625 + dy // 2)], 12, INK)
    return im


def gen_khai_smirk() -> Image.Image:
    im, d = _new()
    _anime_eye(d, 336, 515, (64, 102, 212, 255), (144, 198, 255, 255), rx=102, ry=112, lid_cut=0.34, look_x=18)
    _anime_eye(d, 688, 515, (64, 102, 212, 255), (144, 198, 255, 255), rx=102, ry=112, lid_cut=0.34, look_x=18)
    # Cocky angled villain brows
    _arc(d, [(240, 366), (428, 412)], 24, (36, 34, 48, 255))
    _arc(d, [(596, 404), (784, 344)], 24, (36, 34, 48, 255))
    # Sharp asymmetrical smirk
    _arc(d, [(426, 738), (532, 742), (624, 672)], 24, INK)
    return im


def gen_khai_shock() -> Image.Image:
    im, d = _new()
    _anime_eye(d, 338, 505, (64, 102, 212, 255), (144, 198, 255, 255), rx=106, ry=122, pupil_scale=0.45)
    _anime_eye(d, 686, 505, (64, 102, 212, 255), (144, 198, 255, 255), rx=106, ry=122, pupil_scale=0.45)
    _arc(d, [(244, 316), (340, 278), (428, 312)], 22, (36, 34, 48, 255))
    _arc(d, [(596, 312), (684, 278), (780, 316)], 22, (36, 34, 48, 255))
    d.rounded_rectangle([416, 636, 608, 796], radius=68, fill=MOUTH, outline=INK, width=20)
    d.ellipse([454, 722, 570, 786], fill=TONGUE)
    d.rounded_rectangle([416, 636, 608, 796], radius=68, outline=INK, width=20)
    return im


def gen_linh_shock() -> Image.Image:
    im, d = _new()
    _anime_eye(d, 345, 492, (196, 98, 42, 255), (255, 190, 96, 255), rx=102, ry=120, pupil_scale=0.50)
    _anime_eye(d, 679, 492, (196, 98, 42, 255), (255, 190, 96, 255), rx=102, ry=120, pupil_scale=0.50)
    _arc(d, [(255, 310), (345, 270), (424, 308)], 18, (94, 52, 34, 255))
    _arc(d, [(600, 308), (679, 270), (769, 310)], 18, (94, 52, 34, 255))
    d.ellipse([438, 634, 586, 774], fill=MOUTH, outline=INK, width=18)
    d.ellipse([468, 712, 556, 766], fill=TONGUE)
    d.ellipse([438, 634, 586, 774], outline=INK, width=18)
    return im


def gen_hung_proud() -> Image.Image:
    im, d = _new()
    # Warm proud crescent smile + satisfied brows!
    _arc(d, [(262, 512), (342, 450), (422, 512)], 26, INK)
    _arc(d, [(602, 512), (682, 450), (762, 512)], 26, INK)
    _arc(d, [(254, 372), (342, 348), (426, 372)], 24, (68, 72, 86, 255))
    _arc(d, [(598, 372), (682, 348), (770, 372)], 24, (68, 72, 86, 255))
    _blush(d, 608)
    _arc(d, [(426, 686), (512, 746), (598, 686)], 24, INK)
    return im


def gen_cat_smug() -> Image.Image:
    im, d = _new()
    # Half-lidded super smug golden cat eyes + huge ':3' grin!
    _anime_eye(d, 325, 495, (198, 134, 24, 255), (255, 214, 72, 255), rx=108, ry=116, lid_cut=0.38)
    _anime_eye(d, 699, 495, (198, 134, 24, 255), (255, 214, 72, 255), rx=108, ry=116, lid_cut=0.38)
    d.polygon([(484, 596), (540, 596), (512, 634)], fill=(255, 138, 152, 255), outline=INK)
    _arc(d, [(412, 660), (464, 718), (512, 654), (560, 718), (612, 660)], 24, INK)
    _blush(d, 622)
    for dy in (-22, 16):
        _arc(d, [(135, 610 + dy), (255, 625 + dy // 2)], 12, INK)
        _arc(d, [(889, 610 + dy), (769, 625 + dy // 2)], 12, INK)
    return im


def gen_cat_panic() -> Image.Image:
    im, d = _new()
    # Khai trapped in Bé Mướp's body — wide blue-tinted panic cat eyes + open shocked mouth!
    _anime_eye(d, 325, 485, (64, 102, 212, 255), (144, 198, 255, 255), rx=114, ry=126, pupil_scale=0.45)
    _anime_eye(d, 699, 485, (64, 102, 212, 255), (144, 198, 255, 255), rx=114, ry=126, pupil_scale=0.45)
    d.polygon([(484, 594), (540, 594), (512, 628)], fill=(255, 138, 152, 255), outline=INK)
    d.ellipse([438, 654, 586, 780], fill=MOUTH, outline=INK, width=18)
    d.ellipse([468, 722, 556, 772], fill=TONGUE)
    d.ellipse([438, 654, 586, 780], outline=INK, width=18)
    for dy in (-22, 16):
        _arc(d, [(135, 610 + dy), (255, 625 + dy // 2)], 12, INK)
        _arc(d, [(889, 610 + dy), (769, 625 + dy // 2)], 12, INK)
    return im


def build_all() -> dict[str, str]:
    gens = {
        "minh_happy.png": gen_minh_happy,
        "minh_shock.png": gen_minh_shock,
        "linh_cheerful.png": gen_linh_cheerful,
        "linh_shock.png": gen_linh_shock,
        "hung_strict.png": gen_hung_strict,
        "hung_proud.png": gen_hung_proud,
        "khai_deadpan.png": gen_khai_deadpan,
        "khai_smirk.png": gen_khai_smirk,
        "khai_shock.png": gen_khai_shock,
        "chu_nam_warm.png": gen_chu_nam_warm,
        "cat_curious.png": gen_cat_curious,
        "cat_smug.png": gen_cat_smug,
        "cat_panic.png": gen_cat_panic,
    }
    out = {}
    for fname, fn in gens.items():
        out[fname] = str(_save(fn(), fname))
    print(f"Generated {len(out)} Stylized Anime/Chibi face decals in {FACES_DIR}")
    return out


if __name__ == "__main__":
    build_all()
