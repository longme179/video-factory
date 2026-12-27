"""
Original Pop-Mart Vinyl-Toy Chibi Faces, Glowing LED Server-Bot Visors,
and Cloud IT Academy UI Decals (`assets/cloud_academy/textures/`).
100% original aesthetic — zero Roblox resemblance.
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[5]
TEX_DIR = REPO_ROOT / "assets" / "cloud_academy" / "textures"

S = 1024
OUT = 512

INK = (34, 28, 46, 255)
WHITE = (255, 255, 255, 255)
BLUSH_PINK = (255, 148, 166, 155)
MINT_IRIS = (68, 198, 184, 255)
MINT_DARK = (26, 98, 108, 255)
GLITCH_MAG = (255, 58, 188, 255)
GLITCH_CYAN = (48, 242, 255, 255)
MOUTH_CORAL = (218, 72, 92, 255)
TONGUE_PINK = (255, 138, 154, 255)
SWEAT = (118, 214, 255, 240)

FONT_BOLD = [
    "/usr/share/fonts/julietaula-montserrat-fonts/Montserrat-Bold.otf",
    "/usr/share/fonts/rsms-inter-fonts/InterDisplay-ExtraBold.ttf",
    "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf",
]


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in FONT_BOLD:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _new() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def _save(im: Image.Image, name: str, size: tuple[int, int] = (OUT, OUT)) -> Path:
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    p = TEX_DIR / name
    im.resize(size, Image.Resampling.LANCZOS).save(p, "PNG")
    return p


def _arc(d: ImageDraw.ImageDraw, pts: list[tuple[float, float]], w: int, col=INK) -> None:
    d.line(pts, fill=col, width=w, joint="curve")
    r = w // 2
    for px, py in (pts[0], pts[-1]):
        d.ellipse([px - r, py - r, px + r, py + r], fill=col)


def _popmart_eye(
    d: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    rx: int = 92,
    ry: int = 112,
    iris_col=MINT_IRIS,
    iris_dark=MINT_DARK,
    pupil_scale: float = 1.0,
    glitch_ring: bool = False,
) -> None:
    """Signature big glossy Pop-Mart Vinyl-Toy eye with rich double catchlights."""
    # Deep glossy dark base oval
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=INK)
    # Soft colorful lower iris crescent
    irx, iry = int(rx * 0.78), int(ry * 0.74)
    d.ellipse([cx - irx, cy - int(ry * 0.35), cx + irx, cy + int(ry * 0.88)], fill=iris_col)
    if glitch_ring:
        d.ellipse([cx - irx, cy - irx, cx + irx, cy + irx], outline=GLITCH_CYAN, width=14)
        d.ellipse([cx - int(irx * 0.65), cy - int(irx * 0.65), cx + int(irx * 0.65), cy + int(irx * 0.65)], outline=GLITCH_MAG, width=10)
    # Center glossy pupil
    pr = int(rx * 0.48 * pupil_scale)
    d.ellipse([cx - pr, cy - pr, cx + pr, cy + pr], fill=(22, 16, 36, 255))
    # Big signature upper-left Pop-Mart specular catchlight + tiny lower-right sparkle
    d.ellipse([cx - int(rx * 0.62), cy - int(ry * 0.64), cx - int(rx * 0.08), cy - int(ry * 0.14)], fill=WHITE)
    d.ellipse([cx + int(rx * 0.18), cy + int(ry * 0.22), cx + int(rx * 0.44), cy + int(ry * 0.46)], fill=(255, 255, 255, 230))


def _blush(d: ImageDraw.ImageDraw, y: int = 625) -> None:
    d.ellipse([175, y - 34, 315, y + 34], fill=BLUSH_PINK)
    d.ellipse([709, y - 34, 849, y + 34], fill=BLUSH_PINK)


def gen_mochi_cute() -> Image.Image:
    im, d = _new()
    _popmart_eye(d, 345, 490)
    _popmart_eye(d, 679, 490)
    _arc(d, [(275, 338), (345, 318), (410, 336)], 18, (82, 58, 66, 255))
    _arc(d, [(614, 336), (679, 318), (749, 338)], 18, (82, 58, 66, 255))
    _blush(d, 635)
    # Cute tiny cat-like ':3' / gentle smile
    _arc(d, [(462, 655), (512, 690), (562, 655)], 18, INK)
    return im


def gen_mochi_slurp_glitch() -> Image.Image:
    """Wide-eyed shocked Pop-Mart face as Mochi slurps the glowing 4TB 3AM boba pearl!"""
    im, d = _new()
    _popmart_eye(d, 340, 485, rx=104, ry=120, iris_col=GLITCH_MAG, pupil_scale=0.58, glitch_ring=True)
    _popmart_eye(d, 684, 485, rx=104, ry=120, iris_col=GLITCH_CYAN, pupil_scale=0.58, glitch_ring=True)
    # High alarmed brows
    _arc(d, [(255, 315), (340, 275), (415, 310)], 18, (82, 58, 66, 255))
    _arc(d, [(609, 310), (684, 275), (769, 315)], 18, (82, 58, 66, 255))
    _blush(d, 645)
    # Tiny shocked 'o' mouth wrapped around boba straw
    d.ellipse([468, 648, 556, 738], fill=MOUTH_CORAL, outline=INK, width=16)
    return im


def gen_mochi_determined() -> Image.Image:
    """Heroic focused Pop-Mart face leaping toward Earth's giant red power plug!"""
    im, d = _new()
    _popmart_eye(d, 345, 500, rx=92, ry=100, pupil_scale=0.92)
    _popmart_eye(d, 679, 500, rx=92, ry=100, pupil_scale=0.92)
    # Determined angled brows
    _arc(d, [(255, 345), (425, 392)], 24, (74, 52, 62, 255))
    _arc(d, [(769, 345), (599, 392)], 24, (74, 52, 62, 255))
    _blush(d, 635)
    # Shouting resolute mouth
    d.rounded_rectangle([422, 635, 602, 745], radius=48, fill=MOUTH_CORAL, outline=INK, width=16)
    d.rectangle([446, 645, 578, 676], fill=WHITE)
    d.rounded_rectangle([422, 635, 602, 745], radius=48, outline=INK, width=16)
    return im


def gen_boss_furious() -> Image.Image:
    """Chief Patch floating in anti-gravity screaming 'WHO DRANK 3AM_THOUGHTS.BIN?!'"""
    im, d = _new()
    # Sharp expressive cartoon eyes + furious V brows
    for cx in (350, 674):
        d.ellipse([cx - 88, 420, cx + 88, 575], fill=WHITE, outline=INK, width=18)
        d.ellipse([cx - 26, 474, cx + 26, 526], fill=INK)
        d.ellipse([cx - 14, 480, cx - 2, 492], fill=WHITE)
    _arc(d, [(245, 348), (445, 428)], 32, (62, 66, 84, 255))
    _arc(d, [(779, 348), (579, 428)], 32, (62, 66, 84, 255))
    # Huge angry open mouth
    d.rounded_rectangle([350, 610, 674, 805], radius=75, fill=MOUTH_CORAL, outline=INK, width=20)
    d.rounded_rectangle([374, 622, 650, 676], radius=16, fill=WHITE, outline=INK, width=10)
    d.ellipse([415, 725, 609, 795], fill=TONGUE_PINK)
    d.rounded_rectangle([350, 610, 674, 805], radius=75, outline=INK, width=20)
    # Anime anger vein + sweatdrop
    _arc(d, [(795, 310), (835, 350), (875, 310)], 14, (240, 65, 85, 255))
    _arc(d, [(795, 390), (835, 350), (875, 390)], 14, (240, 65, 85, 255))
    return im


def gen_bot_screen(mode: str) -> Image.Image:
    """Glowing black-glass LED Visor texture for hovering Server-Bots (Astro-Bot meets CRT!)."""
    im = Image.new("RGBA", (S, S), (12, 14, 26, 255))
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)

    if mode == "happy":
        col = (64, 245, 224, 255)
        # Cute glowing ^ ^ LED arcs + smiling mouth
        _arc(gd, [(210, 490), (320, 365), (430, 490)], 44, col)
        _arc(gd, [(594, 490), (704, 365), (814, 490)], 44, col)
        _arc(gd, [(430, 620), (512, 695), (594, 620)], 36, col)
    elif mode == "404":
        col = (255, 62, 168, 255)
        # Glowing neon magenta X_X eyes + '404!' error readout
        for cx in (310, 714):
            _arc(gd, [(cx - 85, 290), (cx + 85, 450)], 42, col)
            _arc(gd, [(cx + 85, 290), (cx - 85, 450)], 42, col)
        f = _font(185)
        bb = gd.textbbox((0, 0), "404!", font=f)
        tw = bb[2] - bb[0]
        gd.text(((S - tw) // 2, 555), "404!", font=f, fill=col)
    else:  # panic O_O
        col = (255, 196, 54, 255)
        for cx in (325, 699):
            gd.ellipse([cx - 105, 305, cx + 105, 515], outline=col, width=38)
            gd.ellipse([cx - 28, 382, cx + 28, 438], fill=col)
        gd.rounded_rectangle([390, 610, 634, 720], radius=45, outline=col, width=32)

    blurred = glow.filter(ImageFilter.GaussianBlur(radius=22))
    im = Image.alpha_composite(im, blurred)
    im = Image.alpha_composite(im, glow)

    # Subtle horizontal CRT scanlines
    d = ImageDraw.Draw(im)
    for y in range(0, S, 16):
        d.line([(0, y), (S, y)], fill=(0, 0, 0, 45), width=4)
    return im


def gen_ui_sign(title: str, subtitle: str, accent: tuple[int, int, int], bg: tuple[int, int, int] = (18, 20, 38)) -> Image.Image:
    w, h = 1024, 512
    im = Image.new("RGBA", (w, h), (*bg, 245))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([18, 18, w - 18, h - 18], radius=38, outline=(*accent, 255), width=16)
    f1 = _font(148 if len(title) <= 8 else 86)
    f2 = _font(54)
    b1 = d.textbbox((0, 0), title, font=f1)
    d.text(((w - (b1[2] - b1[0])) // 2, 95), title, font=f1, fill=(*accent, 255))
    b2 = d.textbbox((0, 0), subtitle, font=f2)
    d.text(((w - (b2[2] - b2[0])) // 2, 325), subtitle, font=f2, fill=(240, 244, 255, 255))
    return im


def gen_boss_relief() -> Image.Image:
    """Chief Patch sighing in peaceful relief ('Phew. Nobody on Earth even noticed.')."""
    im, d = _new()
    # Closed happy/relieved downward-curved eyelids + relaxed brows
    _arc(d, [(268, 495), (350, 535), (432, 495)], 24, INK)
    _arc(d, [(592, 495), (674, 535), (756, 495)], 24, INK)
    _arc(d, [(275, 405), (350, 382), (425, 405)], 22, (62, 66, 84, 255))
    _arc(d, [(599, 405), (674, 382), (749, 405)], 22, (62, 66, 84, 255))
    _blush(d, 600)
    # Soft relieved smile
    _arc(d, [(428, 650), (512, 705), (596, 650)], 22, INK)
    return im


def build_all() -> dict[str, str]:
    out = {}
    out["mochi_cute"] = str(_save(gen_mochi_cute(), "mochi_cute.png"))
    out["mochi_slurp_glitch"] = str(_save(gen_mochi_slurp_glitch(), "mochi_slurp_glitch.png"))
    out["mochi_determined"] = str(_save(gen_mochi_determined(), "mochi_determined.png"))
    out["boss_furious"] = str(_save(gen_boss_furious(), "boss_furious.png"))
    out["boss_relief"] = str(_save(gen_boss_relief(), "boss_relief.png"))
    out["bot_happy"] = str(_save(gen_bot_screen("happy"), "bot_happy.png"))
    out["bot_404"] = str(_save(gen_bot_screen("404"), "bot_404.png"))
    out["bot_panic"] = str(_save(gen_bot_screen("panic"), "bot_panic.png"))
    out["ui_countdown"] = str(_save(gen_ui_sign("00:29.9", "REALITY REBOOT REQUIRED", (255, 72, 168)), "ui_countdown.png", (1024, 512)))
    out["ui_cd_21"] = str(_save(gen_ui_sign("00:21.4", "GRAVITY FAILING!!", (255, 72, 168)), "ui_cd_21.png", (1024, 512)))
    out["ui_cd_12"] = str(_save(gen_ui_sign("00:12.6", "PLANET CRASH IMMINENT", (255, 62, 110)), "ui_cd_12.png", (1024, 512)))
    out["ui_cd_04"] = str(_save(gen_ui_sign("00:04.2", "PULL THE PLUG!!", (255, 48, 68)), "ui_cd_04.png", (1024, 512)))
    out["ui_cd_00"] = str(_save(gen_ui_sign("00:00.8", "CRITICAL!!", (255, 32, 48)), "ui_cd_00.png", (1024, 512)))
    out["ui_reboot_ok"] = str(_save(gen_ui_sign("ONLINE", "EARTH v2.0 REBOOTED", (64, 245, 210), (14, 34, 40)), "ui_reboot_ok.png", (1024, 512)))
    out["ui_plug_warn"] = str(_save(gen_ui_sign("EARTH POWER", "DO NOT UNPLUG", (255, 208, 56), (48, 14, 20)), "ui_plug_warn.png", (1024, 512)))
    out["ui_server_3am"] = str(_save(gen_ui_sign("3AM_THOUGHTS", "4TB ARCHIVE // FRAGILE", (180, 118, 255)), "ui_server_3am.png", (1024, 512)))
    print(f"Generated {len(out)} Cloud IT Academy textures in {TEX_DIR}")
    return out


if __name__ == "__main__":
    build_all()
