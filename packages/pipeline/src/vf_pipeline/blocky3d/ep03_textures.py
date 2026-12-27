from __future__ import annotations

"""
Generate ultra-crisp RGBA textures for "IN THIS TOWN" Episode 03: "100 WORDS A DAY".
  - Glowing Floating Word Counters (100, 400 gold, 12, 18, 10, 3/2/1 amber, 2/1/0 flashing red)
  - Mia's Handwritten Cardboard Signs (Hello Ice Cream + Town Pawn Shop Receipt exposing Mr. Vance!)
  - Town Vault Engraved Brass Sign + $100 Vault Cash Bill + Retro Watch LCD (11:59)
  - Expressive 2D Roblox Face Decals (deadpan, sealed_lips, smug_grin, mia_smile, vance_smug/yell/shock/statue, sheriff_stern, statue_panic)
"""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .lcd_textures import render_lcd_texture

FONT_CANDIDATES = [
    "/usr/share/fonts/julietaula-montserrat-fonts/Montserrat-Bold.otf",
    "/usr/share/fonts/rsms-inter-fonts/InterDisplay-ExtraBold.ttf",
    "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/liberation-sans-fonts/LiberationSans-Bold.ttf",
]


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in FONT_CANDIDATES:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def render_word_counter(
    text: str,
    out_path: Path,
    style: str = "neon",
    width: int = 640,
    height: int = 300,
) -> Path:
    """
    Render crisp floating glowing holographic word counter pill (zero dither when used with BLENDED).
    Styles: 'neon' (#39FF14), 'gold' (#FFD700 for Vance's 400), 'cyan' (citizens), 'amber' (Narrator 3/2/1), 'red' (2/1/0 danger!).
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)

    pad_x, pad_y = 46, 38
    box = [pad_x, pad_y, width - pad_x, height - pad_y]
    radius = (height - 2 * pad_y) // 2

    palettes = {
        "neon":  ((57, 255, 20, 255),  (57, 255, 20, 215),  (8, 28, 12, 232),   (208, 255, 194, 255), 12),
        "gold":  ((255, 215, 0, 255),  (255, 196, 0, 225),  (36, 26, 6, 236),   (255, 246, 175, 255), 14),
        "cyan":  ((64, 225, 255, 255), (48, 200, 255, 190), (8, 24, 34, 226),   (210, 248, 255, 255), 10),
        "amber": ((255, 176, 32, 255), (255, 148, 0, 215),  (36, 22, 6, 232),   (255, 236, 180, 255), 12),
        "red":   ((255, 42, 54, 255),  (255, 24, 42, 235),  (42, 8, 12, 238),   (255, 215, 218, 255), 14),
    }
    border_col, glow_col, bg_col, text_col, stroke_w = palettes.get(style, palettes["neon"])

    gd.rounded_rectangle(box, radius=radius, outline=glow_col, width=stroke_w + 14)
    glow = glow.filter(ImageFilter.GaussianBlur(radius=18))
    img = Image.alpha_composite(img, glow)

    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box, radius=radius, fill=bg_col, outline=border_col, width=stroke_w)
    inner = [pad_x + 14, pad_y + 12, width - pad_x - 14, height - pad_y - 12]
    d.rounded_rectangle(inner, radius=max(10, radius - 12), outline=(border_col[0], border_col[1], border_col[2], 95), width=3)

    avail_w = (width - 2 * pad_x) - 64
    avail_h = (height - 2 * pad_y) - 42
    fs = 164
    font = _load_font(fs)
    while fs > 42:
        font = _load_font(fs)
        bb = d.textbbox((0, 0), text, font=font)
        if (bb[2] - bb[0]) <= avail_w and (bb[3] - bb[1]) <= avail_h:
            break
        fs -= 6

    bb = d.textbbox((0, 0), text, font=font)
    tx = (width - (bb[2] - bb[0])) // 2 - bb[0]
    ty = (height - (bb[3] - bb[1])) // 2 - bb[1]

    tg = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    ImageDraw.Draw(tg).text((tx, ty), text, font=font, fill=glow_col, stroke_width=6, stroke_fill=glow_col)
    tg = tg.filter(ImageFilter.GaussianBlur(radius=9))
    img = Image.alpha_composite(img, tg)
    ImageDraw.Draw(img).text((tx, ty), text, font=font, fill=text_col, stroke_width=3, stroke_fill=border_col)

    img.save(str(out_path))
    return out_path


def render_cardboard_sign(mode: str, out_path: Path, width: int = 960, height: int = 640) -> Path:
    """Render Mia's crisp handwritten cardboard signs (high-contrast & phone-readable!)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # Warm corrugated cardboard base (#C89C68) with subtle horizontal grain
    img = Image.new("RGBA", (width, height), (202, 158, 106, 255))
    d = ImageDraw.Draw(img)
    for y in range(0, height, 10):
        d.line([(0, y), (width, y)], fill=(188, 144, 94, 255), width=2)
    d.rectangle([10, 10, width - 10, height - 10], outline=(138, 100, 58, 255), width=10)

    if mode == "hello":
        f1 = _load_font(84)
        f2 = _load_font(74)
        lines = [("HI! CAN I GET", f1, 130), ("1 ICE CREAM", f2, 265), ("PLEASE? :)", f2, 395)]
        for txt, fn, yy in lines:
            bb = d.textbbox((0, 0), txt, font=fn)
            xx = (width - (bb[2] - bb[0])) // 2 - bb[0]
            d.text((xx, yy), txt, font=fn, fill=(24, 22, 20, 255))
    else:
        # Printed crisp white Town Pawn Shop Receipt taped onto cardboard!
        d.rectangle([74, 42, width - 74, height - 42], fill=(248, 246, 238, 255), outline=(65, 62, 58, 255), width=5)
        # Yellow masking tape corners
        d.rectangle([48, 26, 170, 74], fill=(238, 214, 136, 235))
        d.rectangle([width - 170, 26, width - 48, 74], fill=(238, 214, 136, 235))

        f_hdr = _load_font(62)
        f_sub = _load_font(44)
        f_key = _load_font(52)
        f_red = _load_font(56)

        def center_txt(txt: str, fn, yy: int, col):
            bb = d.textbbox((0, 0), txt, font=fn)
            xx = (width - (bb[2] - bb[0])) // 2 - bb[0]
            d.text((xx, yy), txt, font=fn, fill=col)

        center_txt("TOWN PAWN SHOP", f_hdr, 74, (20, 22, 28, 255))
        d.line([(110, 152), (width - 110, 152)], fill=(40, 42, 48, 255), width=4)
        center_txt("RECEIPT #0419 — 10:50 PM", f_sub, 174, (85, 88, 96, 255))
        center_txt("SOLD: 400-WORD BOOSTER", f_key, 250, (22, 26, 34, 255))
        center_txt("PAID: FAKE PASSPORT", f_red, 336, (214, 34, 42, 255))
        d.line([(110, 424), (width - 110, 424)], fill=(40, 42, 48, 255), width=4)
        center_txt("SIGNED: MR. VANCE", f_key, 456, (18, 22, 30, 255))
        # Red box stamp
        d.rounded_rectangle([width - 335, 520, width - 98, 582], radius=8, outline=(218, 32, 42, 255), width=6)
        d.text((width - 315, 530), "VERIFIED", font=_load_font(38), fill=(218, 32, 42, 255))

    img.save(str(out_path))
    return out_path


def render_vault_sign(out_path: Path, width: int = 1024, height: int = 256) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", (width, height), (34, 42, 54, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([12, 12, width - 12, height - 12], outline=(228, 184, 72, 255), width=12)
    fn = _load_font(112)
    txt = "TOWN VAULT"
    bb = d.textbbox((0, 0), txt, font=fn)
    d.text(((width - (bb[2] - bb[0])) // 2 - bb[0], (height - (bb[3] - bb[1])) // 2 - bb[1]), txt, font=fn, fill=(246, 210, 102, 255))
    img.save(str(out_path))
    return out_path


def render_hundred_bill(out_path: Path, width: int = 512, height: int = 256) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", (width, height), (78, 152, 82, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([14, 14, width - 14, height - 14], fill=(138, 198, 132, 255), outline=(38, 90, 42, 255), width=10)
    d.ellipse([width // 2 - 86, height // 2 - 74, width // 2 + 86, height // 2 + 74], fill=(74, 144, 76, 255), outline=(34, 80, 36, 255), width=8)
    f_big = _load_font(78)
    bb = d.textbbox((0, 0), "$100", font=f_big)
    d.text(((width - (bb[2] - bb[0])) // 2 - bb[0], (height - (bb[3] - bb[1])) // 2 - bb[1]), "$100", font=f_big, fill=(238, 255, 228, 255))
    img.save(str(out_path))
    return out_path


def render_ep03_face(expression: str, out_path: Path, size: int = 512) -> Path:
    """Crisp expressive 2D Roblox face decals for all Episode 03 characters & concrete statues."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ink = (18, 20, 26, 255)
    stone_ink = (72, 76, 82, 255)
    white = (248, 250, 255, 255)
    mouth_red = (188, 48, 56, 255)

    if expression == "deadpan":
        d.ellipse([150, 178, 198, 236], fill=ink)
        d.ellipse([314, 178, 362, 236], fill=ink)
        d.ellipse([162, 190, 176, 206], fill=white)
        d.ellipse([326, 190, 340, 206], fill=white)
        d.rounded_rectangle([136, 142, 214, 160], radius=6, fill=ink)
        d.rounded_rectangle([298, 142, 376, 160], radius=6, fill=ink)
        d.rounded_rectangle([206, 326, 306, 344], radius=7, fill=ink)

    elif expression == "sealed_lips":
        # Calm Narrator with tightly zipped/pressed lips at 3 words left!
        d.ellipse([150, 182, 198, 234], fill=ink)
        d.ellipse([314, 182, 362, 234], fill=ink)
        d.ellipse([162, 192, 176, 206], fill=white)
        d.ellipse([326, 192, 340, 206], fill=white)
        d.line([(134, 152), (214, 158)], fill=ink, width=16)
        d.line([(298, 158), (378, 152)], fill=ink, width=16)
        d.line([(186, 330), (326, 330)], fill=ink, width=16)
        for vx in (212, 240, 272, 300):
            d.line([(vx, 312), (vx, 348)], fill=ink, width=8)

    elif expression == "smug_grin":
        d.ellipse([150, 184, 200, 232], fill=ink)
        d.ellipse([312, 184, 362, 232], fill=ink)
        d.ellipse([162, 194, 178, 208], fill=white)
        d.ellipse([324, 194, 340, 208], fill=white)
        d.line([(136, 158), (212, 162)], fill=ink, width=16)
        d.line([(298, 152), (376, 126)], fill=ink, width=16)
        d.chord([192, 286, 342, 358], start=10, end=158, fill=white, outline=ink, width=10)

    elif expression == "mia_smile":
        # Cute clever little sister Mia: bright oval eyes + tiny lashes + sweet confident smile!
        d.ellipse([148, 176, 202, 242], fill=ink)
        d.ellipse([310, 176, 364, 242], fill=ink)
        d.ellipse([160, 188, 180, 210], fill=white)
        d.ellipse([322, 188, 342, 210], fill=white)
        # Cute eyelashes
        d.line([(146, 188), (126, 176)], fill=ink, width=10)
        d.line([(366, 188), (386, 176)], fill=ink, width=10)
        d.arc([136, 134, 212, 170], start=200, end=340, fill=ink, width=12)
        d.arc([300, 134, 376, 170], start=200, end=340, fill=ink, width=12)
        d.arc([188, 272, 324, 354], start=15, end=165, fill=ink, width=14)

    elif expression == "vance_smug":
        d.ellipse([142, 176, 204, 234], fill=white, outline=ink, width=7)
        d.ellipse([308, 176, 370, 234], fill=white, outline=ink, width=7)
        d.ellipse([160, 194, 192, 224], fill=ink)
        d.ellipse([326, 194, 358, 224], fill=ink)
        d.line([(134, 140), (208, 118)], fill=ink, width=18)
        d.line([(304, 148), (378, 154)], fill=ink, width=18)
        d.arc([196, 294, 336, 364], start=12, end=158, fill=ink, width=15)

    elif expression == "vance_yell":
        # Furious accusing Vance: sharp angry V-brows + huge shouting mouth!
        d.ellipse([136, 178, 206, 238], fill=white, outline=ink, width=8)
        d.ellipse([306, 178, 376, 238], fill=white, outline=ink, width=8)
        d.ellipse([162, 196, 190, 224], fill=ink)
        d.ellipse([322, 196, 350, 224], fill=ink)
        d.line([(126, 134), (218, 178)], fill=ink, width=20)
        d.line([(386, 134), (294, 178)], fill=ink, width=20)
        d.rounded_rectangle([176, 286, 336, 398], radius=24, fill=(44, 16, 20, 255), outline=ink, width=12)
        d.rectangle([188, 298, 324, 324], fill=white, outline=ink, width=5)
        d.chord([206, 354, 306, 394], start=180, end=360, fill=mouth_red)

    elif expression == "vance_shock":
        # Jaw-dropped terrified Vance seeing flashing red 2!
        d.ellipse([118, 150, 224, 256], fill=white, outline=ink, width=10)
        d.ellipse([288, 150, 394, 256], fill=white, outline=ink, width=10)
        d.ellipse([160, 192, 184, 216], fill=ink)
        d.ellipse([328, 192, 352, 216], fill=ink)
        d.arc([118, 92, 226, 148], start=195, end=345, fill=ink, width=16)
        d.arc([286, 92, 394, 148], start=195, end=345, fill=ink, width=16)
        d.ellipse([194, 294, 318, 418], fill=(42, 16, 20, 255), outline=ink, width=12)
        d.chord([214, 368, 298, 412], start=180, end=360, fill=mouth_red)

    elif expression in ("vance_statue", "statue_panic"):
        # Monochrome carved stone-gray frozen panicked expression!
        d.ellipse([122, 154, 222, 254], fill=(208, 212, 216, 255), outline=stone_ink, width=10)
        d.ellipse([290, 154, 390, 254], fill=(208, 212, 216, 255), outline=stone_ink, width=10)
        d.ellipse([162, 194, 186, 218], fill=stone_ink)
        d.ellipse([326, 194, 350, 218], fill=stone_ink)
        d.arc([120, 96, 226, 152], start=195, end=345, fill=stone_ink, width=16)
        d.arc([286, 96, 392, 152], start=195, end=345, fill=stone_ink, width=16)
        d.ellipse([194, 296, 318, 412], fill=(116, 120, 126, 255), outline=stone_ink, width=12)

    elif expression == "sheriff_stern":
        d.ellipse([148, 182, 198, 232], fill=ink)
        d.ellipse([314, 182, 364, 232], fill=ink)
        d.ellipse([160, 192, 174, 206], fill=white)
        d.ellipse([326, 192, 340, 206], fill=white)
        d.line([(132, 148), (214, 166)], fill=ink, width=18)
        d.line([(380, 148), (298, 166)], fill=ink, width=18)
        # Classic wide sheriff mustache
        d.polygon([(256, 286), (170, 296), (150, 326), (222, 324), (256, 308), (290, 324), (362, 326), (342, 296)], fill=(48, 38, 30, 255))
        d.line([(212, 346), (300, 346)], fill=ink, width=12)

    img.save(str(out_path))
    return out_path


def generate_ep03_textures(tex_dir: Path) -> dict[str, str]:
    tex_dir.mkdir(parents=True, exist_ok=True)
    out: dict[str, str] = {}

    counters = [
        ("cnt_100",      "100", "neon",  640, 300),
        ("cnt_400_gold", "400", "gold",  720, 320),
        ("cnt_12",       "12",  "cyan",  560, 280),
        ("cnt_18",       "18",  "cyan",  560, 280),
        ("cnt_10",       "10",  "cyan",  560, 280),
        ("cnt_14",       "14",  "cyan",  560, 280),
        ("cnt_3_amber",  "3",   "amber", 520, 280),
        ("cnt_2_amber",  "2",   "amber", 520, 280),
        ("cnt_1_amber",  "1",   "amber", 520, 280),
        ("cnt_2_red",    "2",   "red",   560, 300),
        ("cnt_1_red",    "1",   "red",   560, 300),
        ("cnt_0_red",    "0",   "red",   560, 300),
    ]
    for k, lbl, st, w, h in counters:
        out[k] = str(render_word_counter(lbl, tex_dir / f"{k}.png", style=st, width=w, height=h))

    out["sign_hello"] = str(render_cardboard_sign("hello", tex_dir / "sign_hello.png"))
    out["sign_pawn_receipt"] = str(render_cardboard_sign("receipt", tex_dir / "sign_pawn_receipt.png"))
    out["sign_town_vault"] = str(render_vault_sign(tex_dir / "sign_town_vault.png"))
    out["bill_100"] = str(render_hundred_bill(tex_dir / "bill_100.png"))
    out["lcd_1159"] = str(render_lcd_texture("11:59", tex_dir / "lcd_1159.png"))

    for expr in [
        "deadpan", "sealed_lips", "smug_grin", "mia_smile",
        "vance_smug", "vance_yell", "vance_shock", "vance_statue",
        "sheriff_stern", "statue_panic",
    ]:
        out[f"face_{expr}"] = str(render_ep03_face(expr, tex_dir / f"face_{expr}.png"))

    return out
