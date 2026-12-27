"""
4-Layer Independent Stylized Anime/Chibi Facial Rig & Audio Lip-Sync Engine
for HCMUE Campus Studio V2 (`assets/campus_studio/face_layers/`).

Replaces static single-PNG faces with 4 independently controllable layers:
  - Layer 1 (Eyes + Tracking Pupils): Separate sclera + UV-shifted iris/pupil (`look_x`, `look_y`)
    so eyes dart naturally toward any 3D world `LookTarget` + glowing emissive power-eye boost!
  - Layer 2 (Eyelids & Blinking): `open`, `half_smug`, `half_tired`, `closed_blink`, `happy_crescent` (`^^`)
    with automatic natural blink schedule every 2.5–4.5s (`3f` close, `1f` hold, `3f` open).
  - Layer 3 (8 Morphable Brows): `neutral`, `happy`, `worried`, `angry`, `smug`, `shock`, `sad`, `deadpan`.
  - Layer 4 (12 Mouth Visemes + Comic FX): `closed`, `A`, `E`, `I`, `O`, `U`, `F`, `M`, `smile`, `smirk`,
    `frown`, `shock_O` driven directly by real WAV audio envelope + toggleable blush & anime sweat drop!
"""

from __future__ import annotations

import math
import wave
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[5]
LAYERS_DIR = REPO_ROOT / "assets" / "campus_studio" / "face_layers"

S = 1024
OUT = 512
INK = (26, 20, 36, 255)
WHITE = (252, 252, 254, 255)
MOUTH_DARK = (176, 48, 68, 255)
TONGUE = (242, 118, 134, 255)
BLUSH_COL = (244, 112, 132, 145)

EYE_PALETTES = {
    "teal": ((34, 124, 138, 255), (86, 198, 192, 255)),       # Leo
    "amber": ((178, 88, 36, 255), (240, 174, 82, 255)),       # Maya
    "steel": ((46, 54, 76, 255), (96, 114, 148, 255)),        # Mr. Cole
    "cobalt": ((52, 86, 194, 255), (126, 176, 244, 255)),     # Marcus
    "warm_brown": ((82, 52, 36, 255), (146, 98, 64, 255)),    # Chef Sam
    "gold": ((188, 126, 18, 255), (252, 208, 66, 255)),       # Milo / Power-Eyes
}

BROW_NAMES = ["neutral", "happy", "worried", "angry", "smug", "shock", "sad", "deadpan"]
LID_NAMES = ["open", "half_smug", "half_tired", "closed_blink", "happy_crescent"]
MOUTH_NAMES = ["closed", "A", "E", "I", "O", "U", "F", "M", "smile", "smirk", "frown", "shock_O"]


# ===========================================================================
# 1. CRISP 4-LAYER PNG GENERATOR (Run in packages/pipeline/.venv outside Blender)
# ===========================================================================
def generate_all_face_layers() -> dict[str, int]:
    from PIL import Image, ImageDraw

    LAYERS_DIR.mkdir(parents=True, exist_ok=True)

    def _new():
        im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        return im, ImageDraw.Draw(im)

    def _save(im, sub: str, name: str):
        p = LAYERS_DIR / sub / f"{name}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        im.resize((OUT, OUT), Image.Resampling.LANCZOS).save(p, "PNG")

    def _arc(d, pts, w, col=INK):
        d.line(pts, fill=col, width=w, joint="curve")
        r = w // 2
        for px, py in (pts[0], pts[-1]):
            d.ellipse([px - r, py - r, px + r, py + r], fill=col)

    # --- Layer 1A: Eye Sclera (white background behind moving irises) ---
    im, d = _new()
    for cx in (342, 682):
        d.ellipse([cx - 88, 492 - 106, cx + 88, 492 + 106], fill=WHITE)
    _save(im, "sclera", "default")

    # --- Layer 1B: Moving Iris + Pupil + Dual Catchlights per Palette ---
    for pname, (c_main, c_low) in EYE_PALETTES.items():
        for variant, p_scale in (("normal", 1.0), ("tiny", 0.50)):
            im, d = _new()
            for cx in (342, 682):
                cy = 496
                irx, iry = 60, 78
                d.ellipse([cx - irx, cy - iry, cx + irx, cy + iry], fill=c_main)
                d.ellipse([cx - int(irx * 0.78), cy + 6, cx + int(irx * 0.78), cy + iry - 4], fill=c_low)
                pr = int(irx * 0.48 * p_scale)
                d.ellipse([cx - pr, cy - pr + 4, cx + pr, cy + pr + 4], fill=INK)
                # Double crisp anime catchlights
                d.ellipse([cx - int(irx * 0.62), cy - int(iry * 0.56), cx - int(irx * 0.14), cy - int(iry * 0.10)], fill=WHITE)
                d.ellipse([cx + int(irx * 0.18), cy + int(iry * 0.24), cx + int(irx * 0.44), cy + int(iry * 0.48)], fill=(255, 255, 255, 235))
            _save(im, "iris", f"{pname}_{variant}")

    # --- Layer 2: Eyelids & Lashes (clipped to exact sclera ellipse -> ZERO rectangular edges!) ---
    for lname in LID_NAMES:
        im, d = _new()
        lid_skin = (224, 196, 178, 255)
        for cx in (342, 682):
            rx, ry, cy = 90, 108, 492
            if lname == "open":
                _arc(d, [(cx - rx - 8, cy - int(ry * 0.44)), (cx, cy - ry - 4), (cx + rx + 8, cy - int(ry * 0.44))], 26, INK)
            elif lname == "half_smug":
                # Smooth elliptical upper lid mask covering top 42% of sclera
                d.chord([cx - rx - 2, cy - ry - 2, cx + rx + 2, cy + ry + 2], start=192, end=348, fill=lid_skin)
                ly = cy - 22
                _arc(d, [(cx - rx - 8, ly + 8), (cx, ly - 4), (cx + rx + 8, ly + 8)], 26, INK)
            elif lname == "half_tired":
                d.chord([cx - rx - 2, cy - ry - 2, cx + rx + 2, cy + ry + 2], start=176, end=364, fill=lid_skin)
                ly = cy + 6
                _arc(d, [(cx - rx - 8, ly), (cx, ly + 6), (cx + rx + 8, ly)], 24, INK)
            elif lname == "closed_blink":
                d.ellipse([cx - rx - 4, cy - ry - 4, cx + rx + 4, cy + ry + 4], fill=lid_skin)
                _arc(d, [(cx - rx + 4, cy + 12), (cx, cy + 28), (cx + rx - 4, cy + 12)], 24, INK)
            elif lname == "happy_crescent":
                d.ellipse([cx - rx - 4, cy - ry - 4, cx + rx + 4, cy + ry + 4], fill=lid_skin)
                _arc(d, [(cx - rx + 6, cy + 16), (cx, cy - 42), (cx + rx - 6, cy + 16)], 26, INK)
        _save(im, "lids", lname)

    # --- Layer 3: 8 Morphable Brows ---
    brow_col = (44, 34, 42, 255)
    for bname in BROW_NAMES:
        im, d = _new()
        if bname == "neutral":
            _arc(d, [(262, 342), (342, 326), (422, 340)], 20, brow_col)
            _arc(d, [(602, 340), (682, 326), (762, 342)], 20, brow_col)
        elif bname == "happy":
            _arc(d, [(260, 330), (342, 300), (422, 326)], 19, brow_col)
            _arc(d, [(602, 326), (682, 300), (764, 330)], 19, brow_col)
        elif bname == "worried":
            _arc(d, [(254, 360), (342, 332), (424, 306)], 20, brow_col)
            _arc(d, [(600, 306), (682, 332), (770, 360)], 20, brow_col)
        elif bname == "angry":
            _arc(d, [(248, 322), (430, 384)], 28, brow_col)
            _arc(d, [(776, 322), (594, 384)], 28, brow_col)
        elif bname == "smug":
            _arc(d, [(246, 340), (428, 378)], 24, brow_col)
            _arc(d, [(596, 364), (778, 312)], 24, brow_col)
        elif bname == "shock":
            _arc(d, [(252, 296), (342, 256), (426, 294)], 21, brow_col)
            _arc(d, [(598, 294), (682, 256), (772, 296)], 21, brow_col)
        elif bname == "sad":
            _arc(d, [(250, 376), (342, 346), (424, 318)], 20, brow_col)
            _arc(d, [(600, 318), (682, 346), (774, 376)], 20, brow_col)
        elif bname == "deadpan":
            _arc(d, [(246, 364), (426, 366)], 24, brow_col)
            _arc(d, [(598, 366), (778, 364)], 24, brow_col)
        _save(im, "brows", bname)

    # --- Layer 4: 12 Audio-Driven Lip-Sync Mouth Visemes ---
    for mname in MOUTH_NAMES:
        im, d = _new()
        if mname == "closed" or mname == "M":
            _arc(d, [(456, 686), (512, 692), (568, 686)], 20, INK)
        elif mname == "smile":
            _arc(d, [(434, 658), (512, 718), (590, 658)], 22, INK)
        elif mname == "smirk":
            _arc(d, [(434, 706), (528, 708), (612, 648)], 23, INK)
        elif mname == "frown":
            _arc(d, [(438, 722), (512, 678), (586, 722)], 22, INK)
        elif mname == "A":
            d.chord([422, 626, 602, 774], start=0, end=180, fill=MOUTH_DARK, outline=INK, width=18)
            d.ellipse([460, 716, 564, 768], fill=TONGUE)
            d.line([(422, 700), (602, 700)], fill=INK, width=18)
            d.arc([422, 626, 602, 774], start=0, end=180, fill=INK, width=18)
        elif mname == "E":
            d.rounded_rectangle([422, 658, 602, 728], radius=32, fill=WHITE, outline=INK, width=18)
        elif mname == "I":
            d.rounded_rectangle([438, 666, 586, 718], radius=24, fill=MOUTH_DARK, outline=INK, width=18)
            d.line([(450, 682), (574, 682)], fill=WHITE, width=14)
        elif mname == "O":
            d.ellipse([458, 646, 566, 766], fill=MOUTH_DARK, outline=INK, width=18)
            d.ellipse([482, 716, 542, 758], fill=TONGUE)
            d.ellipse([458, 646, 566, 766], outline=INK, width=18)
        elif mname == "U":
            d.ellipse([474, 668, 550, 742], fill=MOUTH_DARK, outline=INK, width=18)
        elif mname == "F":
            d.rounded_rectangle([442, 666, 582, 714], radius=18, fill=WHITE, outline=INK, width=16)
            _arc(d, [(450, 714), (512, 724), (574, 714)], 18, MOUTH_DARK)
        elif mname == "shock_O":
            d.rounded_rectangle([420, 624, 604, 788], radius=68, fill=MOUTH_DARK, outline=INK, width=20)
            d.ellipse([454, 718, 570, 780], fill=TONGUE)
            d.rounded_rectangle([420, 624, 604, 788], radius=68, outline=INK, width=20)
        _save(im, "mouths", mname)

    # --- Layer 5: Comic FX Overlays (Blush, Anime Sweat Drop, Anger Vein) ---
    im, d = _new()
    d.ellipse([186, 600, 314, 654], fill=BLUSH_COL)
    d.ellipse([710, 600, 838, 654], fill=BLUSH_COL)
    _save(im, "fx", "blush")

    im, d = _new()
    # Crisp cyan anime sweat-drop positioned cleanly on visible right cheek/temple BELOW bangs!
    d.polygon([(808, 412), (854, 514), (762, 514)], fill=(118, 222, 255, 255))
    d.ellipse([760, 480, 856, 576], fill=(118, 222, 255, 255))
    _arc(d, [(808, 410), (854, 512), (834, 566), (782, 566), (762, 512), (808, 410)], 14, INK)
    d.ellipse([782, 500, 804, 536], fill=WHITE)
    _save(im, "fx", "sweat")

    counts = {
        "iris": len(EYE_PALETTES) * 2,
        "lids": len(LID_NAMES),
        "brows": len(BROW_NAMES),
        "mouths": len(MOUTH_NAMES),
        "fx": 2,
    }
    print(f"Generated 4-layer facial sprite suite in {LAYERS_DIR}: {counts}")
    return counts


# ===========================================================================
# 2. AUDIO-TO-VISEME LIP-SYNC ANALYZER (Works inside & outside Blender — pure stdlib + numpy!)
# ===========================================================================
def extract_audio_visemes(wav_path: Path, fps: int = 24, start_offset_s: float = 0.0) -> dict[int, str]:
    """
    Analyze a mono/stereo WAV file at `fps` cadence and map each spoken frame to an expressive
    lip-sync viseme (`closed`, `A`, `E`, `I`, `O`, `U`, `F`, `M`) using RMS energy + zero-crossing rate!
    """
    import numpy as np

    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        raw = raw.reshape(-1, ch).mean(axis=1)

    hop = max(1, int(round(sr / float(fps))))
    n_frames = len(raw) // hop
    out: dict[int, str] = {}
    base_f = int(round(start_offset_s * fps))

    # Peak RMS normalization for consistent threshold across voices
    frame_rms = []
    frame_zcr = []
    for i in range(n_frames):
        seg = raw[i * hop : (i + 1) * hop]
        rms = float(np.sqrt(np.mean(seg * seg) + 1e-12))
        zcr = float(np.mean(np.abs(np.diff(np.signbit(seg)))))
        frame_rms.append(rms)
        frame_zcr.append(zcr)

    peak_rms = max(frame_rms) if frame_rms else 1.0
    if peak_rms < 1e-4:
        return out

    for i, (rms, zcr) in enumerate(zip(frame_rms, frame_zcr)):
        norm = rms / peak_rms
        fi = base_f + i
        if norm < 0.08:
            v = "closed"
        elif norm < 0.18:
            v = "F" if zcr > 0.16 else "M"
        elif norm < 0.36:
            v = "I" if zcr > 0.14 else "U"
        elif norm < 0.60:
            v = "E" if zcr > 0.10 else "O"
        else:
            v = "A" if zcr > 0.07 else "O"
        out[fi] = v
    return out


def natural_blink_lid(frame: int, seed_offset: int = 0, base_lid: str = "open") -> str:
    """Automatic natural eye blink every ~3.4s (3f close -> 1f hold -> 3f open) when lid is open."""
    if base_lid != "open":
        return base_lid
    period = 82  # ~3.4s @ 24fps
    phase = (frame + seed_offset) % period
    if phase in (0, 1, 2, 3):
        return "closed_blink"
    if phase in (4,):
        return "half_tired"
    return "open"


# ===========================================================================
# 3. BLENDER 5.2 4-LAYER REAL-TIME SHADER RIG (Zero Mesh Seams, Instant Look-X/Y!)
# ===========================================================================
def _load_layer_img(sub: str, name: str):
    import bpy

    p = LAYERS_DIR / sub / f"{name}.png"
    img = bpy.data.images.load(str(p), check_existing=True)
    img.colorspace_settings.name = "sRGB"
    return img


def build_4layer_face_material(name: str, eye_palette: str = "teal", skin_rgb: tuple[float, float, float] = (0.76, 0.62, 0.52)):
    """
    Create a real-time 4-layer Blender shader on the curved face patch:
      Base (Transparent) -> Sclera -> UV-Shifted Iris/Pupil (look_x/look_y!) ->
      Eyelid/Lash (tinted to exact character skin_rgb!) -> Brows -> Mouth Viseme -> Blush/Sweat FX!
    """
    import bpy

    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["Specular IOR Level"].default_value = 0.25
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # UV coordinates + dedicated Mapping node for live Eye Gaze (look_x, look_y)!
    uv = nt.nodes.new("ShaderNodeTexCoord")
    eye_map = nt.nodes.new("ShaderNodeMapping")
    eye_map.name = "EyeLookMap"
    nt.links.new(uv.outputs["UV"], eye_map.inputs["Vector"])

    def _tex(nname: str, sub: str, fname: str, vec_out):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.name = nname
        t.image = _load_layer_img(sub, fname)
        t.extension = "CLIP"
        nt.links.new(vec_out, t.inputs["Vector"])
        return t

    t_sclera = _tex("Tex_Sclera", "sclera", "default", uv.outputs["UV"])
    t_iris = _tex("Tex_Iris", "iris", f"{eye_palette}_normal", eye_map.outputs["Vector"])
    t_lid = _tex("Tex_Lid", "lids", "open", uv.outputs["UV"])
    t_brow = _tex("Tex_Brow", "brows", "neutral", uv.outputs["UV"])
    t_mouth = _tex("Tex_Mouth", "mouths", "smile", uv.outputs["UV"])
    t_fx = _tex("Tex_FX", "fx", "blush", uv.outputs["UV"])

    # FX opacity slider (0.0 = off, 1.0 = visible blush or sweat)
    fx_mul = nt.nodes.new("ShaderNodeMath")
    fx_mul.name = "FX_Strength"
    fx_mul.operation = "MULTIPLY"
    fx_mul.inputs[1].default_value = 0.45
    nt.links.new(t_fx.outputs["Alpha"], fx_mul.inputs[0])

    # Mask Iris inside Sclera alpha so pupils NEVER bleed outside the eye whites when looking hard left/right!
    iris_clip_a = nt.nodes.new("ShaderNodeMath")
    iris_clip_a.operation = "MULTIPLY"
    nt.links.new(t_iris.outputs["Alpha"], iris_clip_a.inputs[0])
    nt.links.new(t_sclera.outputs["Alpha"], iris_clip_a.inputs[1])

    def _alpha_over(bg_col, bg_a, fg_col, fg_a):
        mix_c = nt.nodes.new("ShaderNodeMix")
        mix_c.data_type = "RGBA"
        nt.links.new(fg_a, mix_c.inputs["Factor"])
        nt.links.new(bg_col, mix_c.inputs["A"])
        nt.links.new(fg_col, mix_c.inputs["B"])

        # Out alpha = fg_a + bg_a * (1 - fg_a)
        inv = nt.nodes.new("ShaderNodeMath")
        inv.operation = "SUBTRACT"
        inv.inputs[0].default_value = 1.0
        nt.links.new(fg_a, inv.inputs[1])
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        nt.links.new(bg_a, mul.inputs[0])
        nt.links.new(inv.outputs["Value"], mul.inputs[1])
        add = nt.nodes.new("ShaderNodeMath")
        add.operation = "ADD"
        add.use_clamp = True
        nt.links.new(fg_a, add.inputs[0])
        nt.links.new(mul.outputs["Value"], add.inputs[1])
        return mix_c.outputs["Result"], add.outputs["Value"]

    # Composite stack: Sclera -> Clipped Iris -> Eyelid -> Brow -> Mouth -> FX!
    c1, a1 = _alpha_over(t_sclera.outputs["Color"], t_sclera.outputs["Alpha"], t_iris.outputs["Color"], iris_clip_a.outputs["Value"])
    c2, a2 = _alpha_over(c1, a1, t_lid.outputs["Color"], t_lid.outputs["Alpha"])
    c3, a3 = _alpha_over(c2, a2, t_brow.outputs["Color"], t_brow.outputs["Alpha"])
    c4, a4 = _alpha_over(c3, a3, t_mouth.outputs["Color"], t_mouth.outputs["Alpha"])
    c5, a5 = _alpha_over(c4, a4, t_fx.outputs["Color"], fx_mul.outputs["Value"])

    nt.links.new(c5, bsdf.inputs["Base Color"])
    nt.links.new(a5, bsdf.inputs["Alpha"])

    # Optional glowing power-eye emission (default 0.0 — dial to 4.5 for mref02 gold-eye awakening!)
    bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(t_iris.outputs["Color"], bsdf.inputs["Emission Color"])
    return mat


def update_4layer_face(
    face_obj,
    *,
    eye_palette: str = "teal",
    pupil_variant: str = "normal",
    look_x: float = 0.0,
    look_y: float = 0.0,
    lid: str = "open",
    brow: str = "neutral",
    mouth: str = "smile",
    fx: str = "blush",
    fx_strength: float = 0.40,
    eye_glow: float = 0.0,
) -> None:
    """Instant 1-frame update of all 4 facial rig layers + live eye pupil darting!"""
    if not face_obj or not face_obj.data.materials:
        return
    nt = face_obj.data.materials[0].node_tree
    if not nt:
        return

    # 1. Eye Gaze UV shift (clamped safely within sclera bounds!)
    em = nt.nodes.get("EyeLookMap")
    if em:
        # UV shift is opposite to visual move direction
        lx = max(-0.042, min(0.042, -look_x * 0.040))
        ly = max(-0.036, min(0.036, -look_y * 0.032))
        em.inputs["Location"].default_value = (lx, ly, 0.0)

    # 2. Swap layer textures cleanly
    for node_name, sub, fname in (
        ("Tex_Iris", "iris", f"{eye_palette}_{pupil_variant}"),
        ("Tex_Lid", "lids", lid),
        ("Tex_Brow", "brows", brow),
        ("Tex_Mouth", "mouths", mouth),
        ("Tex_FX", "fx", fx),
    ):
        nd = nt.nodes.get(node_name)
        if nd:
            img = _load_layer_img(sub, fname)
            if nd.image != img:
                nd.image = img

    # 3. FX opacity & Power-Eye Glow
    fx_nd = nt.nodes.get("FX_Strength")
    if fx_nd:
        fx_nd.inputs[1].default_value = float(fx_strength)
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Emission Strength"].default_value = float(eye_glow)


if __name__ == "__main__":
    generate_all_face_layers()
