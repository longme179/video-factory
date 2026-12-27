from __future__ import annotations

"""
Generate ultra-crisp RGBA textures for "IN THIS TOWN" Episode 02: "THE ONE-DOLLAR TAG".
  - Floating Holographic Price Tags ($45, $120, $18, $75, $500, $500 controlled, $2, $1 dim/flicker, $10,000,000 jackpot!)
  - Mason Jar Digital Counters ($498, $499, $500 gold flash)
  - Expressive 2D Roblox Face Decals (deadpan, smug grin, mayor smug/shock/miserable, laughing, barber dizzy)
  - Stylized $1 Bill Texture
"""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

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


def render_price_tag(
    text: str,
    out_path: Path,
    style: str = "neon",
    width: int = 768,
    height: int = 320,
) -> Path:
    """
    Render a bold, glowing holographic pill price tag with transparent background & soft outer bloom.
    Styles:
      - 'neon': bright #39FF14 holographic tag (citizens, $2 barber, $500 mayor)
      - 'dim': washed-out olive-gray #6B7A69 ($1 tag normal)
      - 'flicker': sputtering dim olive-gray ($1 tag glitch frame)
      - 'controlled': dimmed/crossed $500 tag (Mayor mowing lawn in Shot 7)
      - 'jackpot': massive blinding radiant gold #FFD700 + neon green #39FF14 ($10,000,000!)
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)

    pad_x, pad_y = 48, 42
    box = [pad_x, pad_y, width - pad_x, height - pad_y]
    radius = (height - 2 * pad_y) // 2

    if style == "jackpot":
        border_col = (255, 224, 64, 255)
        glow_col = (255, 215, 0, 220)
        bg_col = (14, 34, 16, 232)
        text_col = (255, 245, 165, 255)
        text_glow = (57, 255, 20, 235)
        stroke_w = 14
    elif style == "dim":
        border_col = (122, 138, 118, 220)
        glow_col = (95, 110, 92, 85)
        bg_col = (26, 30, 25, 215)
        text_col = (145, 162, 140, 235)
        text_glow = (107, 122, 105, 80)
        stroke_w = 8
    elif style == "flicker":
        border_col = (84, 92, 82, 150)
        glow_col = (70, 78, 68, 40)
        bg_col = (20, 22, 19, 175)
        text_col = (98, 108, 96, 165)
        text_glow = (70, 80, 68, 35)
        stroke_w = 7
    elif style == "controlled":
        border_col = (155, 92, 82, 210)
        glow_col = (170, 70, 60, 100)
        bg_col = (28, 20, 20, 220)
        text_col = (180, 130, 120, 225)
        text_glow = (160, 75, 65, 90)
        stroke_w = 9
    else:  # 'neon'
        border_col = (57, 255, 20, 255)
        glow_col = (57, 255, 20, 215)
        bg_col = (7, 28, 10, 228)
        text_col = (188, 255, 172, 255)
        text_glow = (57, 255, 20, 240)
        stroke_w = 11

    # Outer holographic bloom pill
    gd.rounded_rectangle(box, radius=radius, outline=glow_col, width=stroke_w + 14)
    glow = glow.filter(ImageFilter.GaussianBlur(radius=18))
    img = Image.alpha_composite(img, glow)

    # Crisp dark translucent pill body + vivid border
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box, radius=radius, fill=bg_col, outline=border_col, width=stroke_w)

    # Subtle inner holographic shine line along top
    inner_box = [pad_x + 14, pad_y + 12, width - pad_x - 14, height - pad_y - 12]
    d.rounded_rectangle(
        inner_box,
        radius=max(10, radius - 12),
        outline=(border_col[0], border_col[1], border_col[2], 90),
        width=3,
    )

    # Choose largest font size that fits cleanly inside pill with generous margin
    avail_w = (width - 2 * pad_x) - 72
    avail_h = (height - 2 * pad_y) - 48
    font_size = 160
    font = _load_font(font_size)
    while font_size > 38:
        font = _load_font(font_size)
        bb = d.textbbox((0, 0), text, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        if tw <= avail_w and th <= avail_h:
            break
        font_size -= 6

    bb = d.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = (width - tw) // 2 - bb[0]
    ty = (height - th) // 2 - bb[1]

    # Text outer bloom
    tg = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    tgd = ImageDraw.Draw(tg)
    tgd.text((tx, ty), text, font=font, fill=text_glow, stroke_width=6, stroke_fill=text_glow)
    tg = tg.filter(ImageFilter.GaussianBlur(radius=10))
    img = Image.alpha_composite(img, tg)

    d = ImageDraw.Draw(img)
    d.text((tx, ty), text, font=font, fill=text_col, stroke_width=3, stroke_fill=border_col)

    # Extra decorations for special styles
    if style == "jackpot":
        # Crisp golden-white 4-point star sparkles around the $10,000,000 tag
        for sx, sy, sr in [(74, 62, 26), (width - 78, 66, 28), (94, height - 66, 20), (width - 96, height - 62, 22)]:
            pts = [
                (sx, sy - sr),
                (sx + sr * 0.25, sy - sr * 0.25),
                (sx + sr, sy),
                (sx + sr * 0.25, sy + sr * 0.25),
                (sx, sy + sr),
                (sx - sr * 0.25, sy + sr * 0.25),
                (sx - sr, sy),
                (sx - sr * 0.25, sy - sr * 0.25),
            ]
            d.polygon(pts, fill=(255, 252, 210, 255))
    elif style == "controlled":
        # Diagonal glowing crimson strike-through indicating mayor is currently OWNED/controlled!
        d.line([(pad_x + 36, height - pad_y - 26), (width - pad_x - 36, pad_y + 26)], fill=(255, 72, 64, 245), width=16)

    img.save(str(out_path))
    return out_path


def render_roblox_face(expression: str, out_path: Path, size: int = 512) -> Path:
    """
    Render crisp, stylized Roblox-style 2D face decals on transparent RGBA canvas.
    Expressions:
      - 'deadpan': calm minimalist dots + flat brows + straight mouth (Narrator default)
      - 'smug_grin': confident cocked brow + crisp victorious asymmetrical smirk (Narrator finale)
      - 'mayor_smug': thick smug raised eyebrow + pompous half-lidded eyes + wide smirk + mustache
      - 'mayor_shock': huge white bug-eyes + tiny dilated pupils + wide gaping O-mouth + dropped mustache
      - 'mayor_miserable': angry/exhausted furrowed V-brows + tired eyes + grimace + blue sweat drop
      - 'laugh': cheerful squinting crescent eyes + wide laughing open mouth (kids & pointing crowd)
      - 'barber_dizzy': hilarious wide comical spiral/off-center eyes + open dizzy 'O' grin (backflipping barber)
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    ink = (18, 20, 26, 255)
    white = (248, 250, 255, 255)
    mouth_red = (185, 52, 60, 255)
    sweat_blue = (64, 186, 255, 245)

    if expression == "deadpan":
        # Clean Roblox dot-oval eyes + flat deadpan brows + short neutral line mouth
        d.ellipse([150, 178, 198, 236], fill=ink)
        d.ellipse([314, 178, 362, 236], fill=ink)
        # Tiny eye shine
        d.ellipse([162, 190, 176, 206], fill=white)
        d.ellipse([326, 190, 340, 206], fill=white)
        # Flat deadpan eyebrows
        d.rounded_rectangle([136, 142, 214, 160], radius=6, fill=ink)
        d.rounded_rectangle([298, 142, 376, 160], radius=6, fill=ink)
        # Straight deadpan mouth
        d.rounded_rectangle([206, 326, 306, 344], radius=7, fill=ink)

    elif expression == "smug_grin":
        # Confident eyes (slightly narrowed) + raised right brow + crisp deadpan-smug grin!
        d.ellipse([150, 186, 200, 234], fill=ink)
        d.ellipse([312, 186, 362, 234], fill=ink)
        d.ellipse([162, 196, 178, 210], fill=white)
        d.ellipse([324, 196, 340, 210], fill=white)
        # Flat left brow, cocked high right brow
        d.line([(136, 158), (212, 162)], fill=ink, width=16)
        d.line([(298, 152), (376, 128)], fill=ink, width=16)
        # Crisp victorious asymmetrical smirk-grin with white teeth flash!
        d.arc([168, 256, 356, 368], start=12, end=162, fill=ink, width=16)
        d.chord([192, 286, 342, 358], start=10, end=158, fill=white, outline=ink, width=10)

    elif expression == "mayor_smug":
        # Half-lidded pompous eyes + dramatically raised left brow + classic handlebar mustache + smug smirk
        d.ellipse([142, 174, 204, 234], fill=white, outline=ink, width=7)
        d.ellipse([308, 174, 370, 234], fill=white, outline=ink, width=7)
        d.ellipse([160, 192, 192, 224], fill=ink)
        d.ellipse([326, 192, 358, 224], fill=ink)
        # Pompous eyelids cutting across top of eyes
        d.line([(136, 188), (210, 196)], fill=ink, width=12)
        d.line([(302, 196), (376, 188)], fill=ink, width=12)
        # High smug raised brow on left, low confident brow on right
        d.line([(134, 140), (206, 118)], fill=ink, width=18)
        d.line([(304, 148), (378, 154)], fill=ink, width=18)
        # Classic dark mustache + smug smirk underneath
        d.polygon([(256, 288), (180, 294), (156, 316), (222, 318), (256, 304), (290, 318), (356, 316), (332, 294)], fill=(38, 36, 40, 255))
        d.arc([204, 304, 326, 368], start=15, end=155, fill=ink, width=12)

    elif expression == "mayor_shock":
        # Giant wide-eyed shock + tiny pinprick pupils + sky-high brows + huge gaping O-mouth!
        d.ellipse([122, 152, 224, 254], fill=white, outline=ink, width=10)
        d.ellipse([288, 152, 390, 254], fill=white, outline=ink, width=10)
        d.ellipse([162, 192, 186, 216], fill=ink)
        d.ellipse([326, 192, 350, 216], fill=ink)
        # Sky-high shocked eyebrows
        d.arc([120, 96, 226, 152], start=195, end=345, fill=ink, width=16)
        d.arc([286, 96, 392, 152], start=195, end=345, fill=ink, width=16)
        # Shocked wide open mouth
        d.ellipse([198, 298, 314, 412], fill=(42, 16, 20, 255), outline=ink, width=12)
        d.chord([214, 362, 298, 406], start=180, end=360, fill=mouth_red)

    elif expression == "mayor_miserable":
        # Miserable hunched scowl + clenched grimace teeth + drooping mustache + giant stylized blue sweat drops!
        d.ellipse([146, 196, 204, 244], fill=white, outline=ink, width=8)
        d.ellipse([308, 196, 366, 244], fill=white, outline=ink, width=8)
        d.ellipse([168, 212, 192, 236], fill=ink)
        d.ellipse([320, 212, 344, 236], fill=ink)
        # Furrowed angry miserable brows
        d.line([(132, 166), (218, 200)], fill=ink, width=18)
        d.line([(380, 166), (294, 200)], fill=ink, width=18)
        # Clenched miserable scowl
        d.rounded_rectangle([182, 316, 330, 368], radius=16, fill=white, outline=ink, width=10)
        d.line([(186, 342), (326, 342)], fill=ink, width=6)
        for gx in (218, 256, 294):
            d.line([(gx, 320), (gx, 364)], fill=ink, width=6)
        # Giant stylized blue sweat drops on forehead/cheeks
        for sx, sy, sr in [(94, 158, 26), (414, 184, 30), (398, 286, 20)]:
            d.polygon([(sx, sy - sr * 1.4), (sx - sr * 0.78, sy), (sx + sr * 0.78, sy)], fill=sweat_blue)
            d.ellipse([sx - sr * 0.78, sy - sr * 0.55, sx + sr * 0.78, sy + sr * 0.95], fill=sweat_blue)
            d.ellipse([sx - sr * 0.3, sy - sr * 0.1, sx, sy + sr * 0.35], fill=(220, 246, 255, 255))

    elif expression == "laugh":
        # Classic Roblox joyful laughing face: squinting ^ ^ eyes + huge open laughing mouth!
        d.arc([132, 168, 218, 240], start=195, end=345, fill=ink, width=16)
        d.arc([294, 168, 380, 240], start=195, end=345, fill=ink, width=16)
        d.chord([164, 254, 348, 394], start=0, end=180, fill=(46, 18, 22, 255), outline=ink, width=12)
        d.rectangle([176, 298, 336, 326], fill=white, outline=ink, width=6)
        d.chord([204, 344, 308, 390], start=180, end=360, fill=mouth_red)

    elif expression == "barber_dizzy":
        # Comical stunned/dizzy off-size wide eyes + wiggly 'O' mouth mid-backflip!
        d.ellipse([128, 160, 216, 248], fill=white, outline=ink, width=9)
        d.ellipse([300, 174, 372, 246], fill=white, outline=ink, width=9)
        d.ellipse([156, 182, 186, 212], fill=ink)
        d.ellipse([322, 204, 350, 232], fill=ink)
        d.line([(136, 134), (206, 148)], fill=ink, width=14)
        d.line([(300, 152), (376, 128)], fill=ink, width=14)
        d.ellipse([212, 304, 300, 384], fill=(46, 18, 22, 255), outline=ink, width=11)

    img.save(str(out_path))
    return out_path


def render_dollar_bill(out_path: Path, width: int = 512, height: int = 256) -> Path:
    """Stylized clean green $1 bill texture for floating bills, mason jar, and cash brick."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", (width, height), (92, 166, 86, 255))
    d = ImageDraw.Draw(img)
    # Cream/light-green inner border
    d.rectangle([16, 16, width - 16, height - 16], fill=(146, 202, 134, 255), outline=(44, 96, 42, 255), width=10)
    d.rectangle([34, 34, width - 34, height - 34], outline=(60, 120, 56, 255), width=4)
    # Center oval seal
    d.ellipse([width // 2 - 74, height // 2 - 74, width // 2 + 74, height // 2 + 74], fill=(84, 150, 78, 255), outline=(36, 84, 34, 255), width=8)
    f_big = _load_font(96)
    f_sm = _load_font(46)
    bb = d.textbbox((0, 0), "$1", font=f_big)
    d.text(((width - (bb[2] - bb[0])) // 2 - bb[0], (height - (bb[3] - bb[1])) // 2 - bb[1]), "$1", font=f_big, fill=(235, 252, 225, 255))
    for cx, cy in [(52, 42), (width - 96, 42), (52, height - 96), (width - 96, height - 96)]:
        d.text((cx, cy), "1", font=f_sm, fill=(36, 84, 34, 255))
    img.save(str(out_path))
    return out_path


def generate_ep02_textures(tex_dir: Path) -> dict[str, str]:
    tex_dir.mkdir(parents=True, exist_ok=True)
    out: dict[str, str] = {}

    # Floating Price Tags
    tags = [
        ("tag_45", "$45", "neon", 640, 280),
        ("tag_120", "$120", "neon", 640, 280),
        ("tag_18", "$18", "neon", 640, 280),
        ("tag_75", "$75", "neon", 640, 280),
        ("tag_30", "$30", "neon", 640, 280),
        ("tag_500", "$500", "neon", 768, 320),
        ("tag_500_ctrl", "$500", "controlled", 768, 320),
        ("tag_2", "$2", "neon", 600, 280),
        ("tag_1_dim", "$1", "dim", 540, 260),
        ("tag_1_flicker", "$1", "flicker", 540, 260),
        ("tag_10m", "$10,000,000", "jackpot", 1280, 340),
        # Mason Jar Counters
        ("jar_498", "$498", "neon", 680, 280),
        ("jar_499", "$499", "neon", 680, 280),
        ("jar_500", "$500", "jackpot", 768, 300),
    ]
    for key, label, style, w, h in tags:
        out[key] = str(render_price_tag(label, tex_dir / f"{key}.png", style=style, width=w, height=h))

    # Expressive 2D Roblox Face Decals
    for expr in ["deadpan", "smug_grin", "mayor_smug", "mayor_shock", "mayor_miserable", "laugh", "barber_dizzy"]:
        out[f"face_{expr}"] = str(render_roblox_face(expr, tex_dir / f"face_{expr}.png"))

    # Stylized $1 Bill
    out["dollar_1"] = str(render_dollar_bill(tex_dir / "dollar_1.png"))
    return out
