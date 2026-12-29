"""
VF Studio — Realistic Botanical 3D Tree Forge & HCMUE Campus Tree Upgrader

Replaces all 40 low-poly blobby standalone trees in `assets/three_studio/stages/campus_full.glb`
with AAA game-ready instanced photorealistic 3D trees:
  - 4 optimized Poly Haven CC0 photogrammetry trees (`jacaranda_tree`, `island_tree_01`,
    `island_tree_02`, `tree_small_02`): real decimated branching trunks & limbs (~2.5k tris)
    + 550-750 crisp alpha-masked botanical leaf-sprig cards sampled directly from the real
    Poly Haven 3D leaf cloud (~5-7k tris total per species!).
  - 1 realistic HCMUE Royal Palm (`Roystonea regia` — Cau Vua): ringed pale-grey trunk,
    glossy emerald crownshaft, 20 arched 3D feathered pinnate fronds (~2.2k tris).
  - 1 iconic HCMUE Hero Baobab 1993 (`Adansonia digitata`): fluted bottle-shaped trunk
    with gnarled spreading crown limbs & 780 palmate leaf clusters (~6.5k tris).

All 40 campus instances share just 6 instanced mesh data-blocks inside `campus_full.glb`
so WebGL/Remotion loads & renders at full speed with crisp alpha-masked leaf shadows!
"""

from __future__ import annotations

import math
import random
import shutil
import sys
from pathlib import Path

if "--gen-tex" not in sys.argv:
    import bmesh
    import bpy
    from mathutils import Euler, Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_PH_DIR = REPO_ROOT / "assets" / "three_studio" / "trees_cc0"
OUT_TREES_DIR = REPO_ROOT / "assets" / "three_studio" / "trees_realistic"
TEX_DIR = OUT_TREES_DIR / "textures"
CAMPUS_GLB = REPO_ROOT / "assets" / "three_studio" / "stages" / "campus_full.glb"
CAMPUS_BACKUP = REPO_ROOT / "assets" / "three_studio" / "stages" / "campus_full_pre_trees_bak.glb"
PUB_CAMPUS_GLB = REPO_ROOT / "packages" / "engine" / "public" / "three_studio" / "stages" / "campus_full.glb"
BAOBAB_BARK_ALBEDO = REPO_ROOT / "assets" / "three_studio" / "textures_v4" / "baobab_bark_albedo.webp"
BAOBAB_BARK_NORMAL = REPO_ROOT / "assets" / "three_studio" / "textures_v4" / "baobab_bark_normal.webp"


# ---------------------------------------------------------------------------
# 1. Generate Crisp High-Resolution Botanical Alpha-Cutout Leaf Textures (PIL)
# ---------------------------------------------------------------------------
def generate_botanical_textures() -> dict[str, Path]:
    from PIL import Image, ImageDraw, ImageFilter

    TEX_DIR.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}

    def draw_leaf(
        draw: ImageDraw.ImageDraw,
        cx: float,
        cy: float,
        length: float,
        width: float,
        angle_rad: float,
        base_col: tuple[int, int, int],
        tip_col: tuple[int, int, int],
    ) -> None:
        ca, sa = math.cos(angle_rad), math.sin(angle_rad)
        pts = []
        n = 14
        for i in range(n + 1):
            t = i / n
            # Tapered elliptical tropical leaf profile
            w_t = math.sin(math.pi * (t ** 0.85)) * width * 0.5
            x_l = t * length
            pts.append((cx + x_l * ca - w_t * sa, cy + x_l * sa + w_t * ca))
        for i in range(n, -1, -1):
            t = i / n
            w_t = -math.sin(math.pi * (t ** 0.85)) * width * 0.5
            x_l = t * length
            pts.append((cx + x_l * ca - w_t * sa, cy + x_l * sa + w_t * ca))

        # Slight shaded rim + bright blade fill
        rim = tuple(max(0, int(c * 0.72)) for c in base_col) + (255,)
        fill = (
            int(base_col[0] * 0.65 + tip_col[0] * 0.35),
            int(base_col[1] * 0.65 + tip_col[1] * 0.35),
            int(base_col[2] * 0.65 + tip_col[2] * 0.35),
            255,
        )
        draw.polygon(pts, fill=fill, outline=rim)

        # Central midrib vein
        vein = (min(255, fill[0] + 24), min(255, fill[1] + 28), min(255, fill[2] + 14), 255)
        x1 = cx + length * 0.90 * ca
        y1 = cy + length * 0.90 * sa
        draw.line([(cx, cy), (x1, y1)], fill=vein, width=max(1, int(width * 0.06)))

        # Subtle sunlit highlight half
        hl_pts = []
        for i in range(n + 1):
            t = i / n
            w_t = math.sin(math.pi * (t ** 0.85)) * width * 0.44
            x_l = t * length * 0.94
            hl_pts.append((cx + x_l * ca - w_t * sa, cy + x_l * sa + w_t * ca))
        hl_pts.append((cx + length * 0.94 * ca, cy + length * 0.94 * sa))
        hl_pts.append((cx, cy))
        hl_col = (min(255, tip_col[0] + 10), min(255, tip_col[1] + 14), min(255, tip_col[2] + 6), 110)
        draw.polygon(hl_pts, fill=hl_col)

    # --- A. Tropical Broadleaf Sprig (Oil Trees, Shade Trees, Island Trees) ---
    p_trop = TEX_DIR / "leaf_sprig_tropical.png"
    rng = random.Random(42)
    sz = 512
    img = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img, "RGBA")
    # Main woody twig + 4 side sub-twigs
    twig_col = (84, 62, 42, 255)
    dr.line([(256, 498), (256, 72)], fill=twig_col, width=9)
    sub_twigs = [
        ((256, 405), (120, 290)),
        ((256, 385), (392, 275)),
        ((256, 285), (112, 165)),
        ((256, 265), (400, 155)),
        ((256, 175), (170, 78)),
        ((256, 175), (342, 78)),
    ]
    for a, b in sub_twigs:
        dr.line([a, b], fill=twig_col, width=5)

    # Populate 34 lush overlapping veined leaves along twigs (back-to-front brightness!)
    leaf_specs = []
    # Main stem leaves
    for y in range(410, 95, -44):
        for side in (-1, 1):
            ang = -math.pi * 0.5 + side * rng.uniform(0.55, 1.15)
            leaf_specs.append((256 + side * 6, y, rng.uniform(96, 128), rng.uniform(44, 62), ang))
    # Tip crown leaves
    leaf_specs.append((256, 102, 118, 54, -math.pi * 0.5 + rng.uniform(-0.12, 0.12)))
    # Sub-twig leaves
    for (x0, y0), (x1, y1) in sub_twigs:
        dx, dy = x1 - x0, y1 - y0
        base_ang = math.atan2(dy, dx)
        for frac in (0.35, 0.65, 0.92):
            px, py = x0 + dx * frac, y0 + dy * frac
            for side in (-1, 1):
                ang = base_ang + side * rng.uniform(0.42, 0.85)
                leaf_specs.append((px, py, rng.uniform(82, 116), rng.uniform(38, 54), ang))
        leaf_specs.append((x1, y1, rng.uniform(90, 118), rng.uniform(42, 54), base_ang))

    rng.shuffle(leaf_specs)
    for idx, (lx, ly, ln, wd, ang) in enumerate(leaf_specs):
        bright = 0.72 + 0.45 * (idx / max(1, len(leaf_specs)))
        base_c = (int(46 * bright), int(92 * bright), int(34 * bright))
        tip_c = (int(78 * bright), int(134 * bright), int(48 * bright))
        draw_leaf(dr, lx, ly, ln, wd, ang, base_c, tip_c)

    img.save(p_trop)
    paths["tropical"] = p_trop

    # --- B. Baobab / Jacaranda Fine Compound Palmate Sprig ---
    p_bao = TEX_DIR / "leaf_sprig_baobab.png"
    rng = random.Random(1993)
    img2 = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    dr2 = ImageDraw.Draw(img2, "RGBA")
    dr2.line([(256, 494), (256, 108)], fill=(96, 78, 56, 255), width=8)
    clusters = [
        (256, 128), (156, 172), (356, 172),
        (124, 286), (388, 286), (256, 250),
        (178, 378), (334, 378), (256, 360),
    ]
    for cx, cy in clusters:
        dr2.line([(256, min(460, cy + 75)), (cx, cy)], fill=(96, 78, 56, 255), width=4)
        # 7 radiating palmate leaflets per petiole (authentic Adansonia digitata!)
        n_pet = 7
        for k in range(n_pet):
            a = -math.pi * 1.15 + (k / (n_pet - 1)) * math.pi * 1.30 + rng.uniform(-0.08, 0.08)
            bright = rng.uniform(0.80, 1.20)
            ln = rng.uniform(62, 92) * (1.0 - 0.18 * abs(k - 3) / 3.0)
            wd = rng.uniform(26, 38)
            base_c = (int(56 * bright), int(98 * bright), int(36 * bright))
            tip_c = (int(94 * bright), int(142 * bright), int(54 * bright))
            draw_leaf(dr2, cx, cy, ln, wd, a, base_c, tip_c)

    img2.save(p_bao)
    paths["baobab"] = p_bao

    # --- C. Feathered Royal Palm Frond (`Roystonea regia` — Cau Vua!) ---
    p_palm = TEX_DIR / "palm_frond_royal.png"
    rng = random.Random(77)
    pw, ph = 512, 1024
    img3 = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    dr3 = ImageDraw.Draw(img3, "RGBA")
    # Central tapered emerald rachis (bottom y=1016 -> tip y=18)
    for y in range(1016, 18, -2):
        t = (1016 - y) / 998.0
        half_w = max(2.0, 9.0 * (1.0 - t * 0.82))
        col = (int(78 + 25 * t), int(124 + 32 * t), int(42 + 12 * t), 255)
        dr3.line([(256 - half_w, y), (256 + half_w, y)], fill=col, width=3)

    # 58 pairs of slender drooping pinnate leaflets along both sides of the rachis!
    n_pairs = 58
    for i in range(n_pairs):
        t = i / float(n_pairs - 1)  # 0=base -> 1=tip
        y = 955 - t * 920
        # Silhouette envelope: short at base, fullest at 20-65%, tapering cleanly to point at tip
        env = math.sin(math.pi * (0.08 + 0.90 * t)) ** 0.72
        for side in (-1, 1):
            ln = (48 + 206 * env) * rng.uniform(0.93, 1.04)
            wd = (11 + 8 * env) * rng.uniform(0.88, 1.08)
            # Sweeps forward toward frond tip (-Y) and slightly arches outward
            sweep = 0.28 + 0.82 * (t ** 1.15) + rng.uniform(-0.07, 0.07)
            ang = (-sweep if side == 1 else -math.pi + sweep)
            bright = 0.80 + 0.38 * (1.0 - abs(t - 0.55)) + rng.uniform(-0.08, 0.08)
            base_c = (int(42 * bright), int(96 * bright), int(34 * bright))
            tip_c = (int(84 * bright), int(146 * bright), int(50 * bright))
            draw_leaf(dr3, 256 + side * 3, y, ln, wd, ang, base_c, tip_c)

    # Resize down cleanly to 256x512 for crisp anti-aliased edges + tiny GLB footprint!
    img3 = img3.resize((256, 512), Image.Resampling.LANCZOS)
    img3.save(p_palm)
    paths["palm"] = p_palm
    print("  [TEX OK] Generated 3 botanical RGBA cutout atlases in", TEX_DIR, flush=True)
    return paths


# ---------------------------------------------------------------------------
# 2. Helper: Create Clean Alpha-Masked Leaf Material & PBR Bark Material
# ---------------------------------------------------------------------------
def _make_leaf_material(name: str, tex_path: Path, roughness: float = 0.62) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    if hasattr(mat, "blend_method"):
        mat.blend_method = "CLIP"
    if hasattr(mat, "alpha_threshold"):
        mat.alpha_threshold = 0.42

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.35

    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(tex_path), check_existing=True)
    img.pack()
    tex.image = img

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_bark_material(name: str, diff_path: Path, nor_path: Path | None = None, tint: tuple[float, float, float] | None = None) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.88

    tex_d = nt.nodes.new("ShaderNodeTexImage")
    im_d = bpy.data.images.load(str(diff_path), check_existing=False)
    im_d.scale(512, 512)
    im_d.pack()
    tex_d.image = im_d

    if tint is not None:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs["B"].default_value = (tint[0], tint[1], tint[2], 1.0)
        nt.links.new(tex_d.outputs["Color"], mix.inputs["A"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    else:
        nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])

    if nor_path and nor_path.exists():
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        im_n = bpy.data.images.load(str(nor_path), check_existing=False)
        im_n.colorspace_settings.name = "Non-Color"
        im_n.scale(512, 512)
        im_n.pack()
        tex_n.image = im_n
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.65
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _add_crossed_sprig_card(
    bm: bmesh.types.BMesh,
    uv_layer,
    pos: Vector,
    dir_out: Vector,
    card_size: float,
    rng: random.Random,
    mat_idx: int,
) -> None:
    """Adds a 2-plane curved/crossed botanical sprig card (8 tris) oriented radially outward."""
    up = dir_out.normalized() if dir_out.length > 1e-4 else Vector((0, 0, 1))
    # Add gentle organic tilt variation
    up = (up + Vector((rng.uniform(-0.45, 0.45), rng.uniform(-0.45, 0.45), rng.uniform(-0.25, 0.35)))).normalized()
    ref = Vector((0, 0, 1)) if abs(up.z) < 0.9 else Vector((1, 0, 0))
    t1 = up.cross(ref).normalized()
    t2 = up.cross(t1).normalized()

    spin = rng.uniform(0, math.pi * 2.0)
    cs, sn = math.cos(spin), math.sin(spin)
    u_ax = t1 * cs + t2 * sn
    v_ax = -t1 * sn + t2 * cs

    hs = card_size * 0.50
    bend = card_size * 0.14

    for plane_i in range(2):
        ax = u_ax if plane_i == 0 else v_ax
        nrm = v_ax if plane_i == 0 else -u_ax
        # 2-segment slightly arched quad (4 tris per plane -> organic 3D volume from every angle!)
        p00 = pos - ax * hs - up * (hs * 0.55)
        p10 = pos + ax * hs - up * (hs * 0.55)
        p01 = pos - ax * hs + up * (hs * 0.18) + nrm * bend
        p11 = pos + ax * hs + up * (hs * 0.18) + nrm * bend
        p02 = pos - ax * hs + up * (hs * 0.95) - nrm * (bend * 0.4)
        p12 = pos + ax * hs + up * (hs * 0.95) - nrm * (bend * 0.4)

        v00 = bm.verts.new(p00)
        v10 = bm.verts.new(p10)
        v01 = bm.verts.new(p01)
        v11 = bm.verts.new(p11)
        v02 = bm.verts.new(p02)
        v12 = bm.verts.new(p12)

        for quad, uvs in (
            ((v00, v10, v11, v01), ((0.0, 0.0), (1.0, 0.0), (1.0, 0.5), (0.0, 0.5))),
            ((v01, v11, v12, v02), ((0.0, 0.5), (1.0, 0.5), (1.0, 1.0), (0.0, 1.0))),
        ):
            f = bm.faces.new(quad)
            f.material_index = mat_idx
            f.smooth = True
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv


# ---------------------------------------------------------------------------
# 3. Optimize Each Poly Haven CC0 Tree -> ~5-7k Tris Photorealistic Prototype
# ---------------------------------------------------------------------------
def optimize_polyhaven_tree(
    slug: str,
    leaf_tex: Path,
    target_cards: int = 620,
    card_scale_ratio: float = 0.145,
    trunk_target_tris: int = 2600,
) -> Path:
    out_glb = OUT_TREES_DIR / f"ph_{slug}_opt.glb"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    src_gltf = RAW_PH_DIR / slug / f"{slug}_1k.gltf"
    bpy.ops.import_scene.gltf(filepath=str(src_gltf))

    objs = [o for o in bpy.data.objects if o.type == "MESH"]
    if not objs:
        raise RuntimeError(f"No mesh imported for {slug}")
    obj = objs[0]
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Identify leaf material slot vs wood (trunk + branches) slots
    leaf_slot_indices = set()
    wood_slot_indices = set()
    for i, m in enumerate(obj.data.materials):
        if m and "leaf" in m.name.lower() or (m and "leaves" in m.name.lower()):
            leaf_slot_indices.add(i)
        else:
            wood_slot_indices.add(i)

    # Sample leaf positions directly from the REAL Poly Haven leaf polygon centers!
    mesh = obj.data
    leaf_pts = []
    # Stride over polygons quickly so we don't allocate millions of Python vectors
    n_polys = len(mesh.polygons)
    stride = max(1, n_polys // 45000)
    for pi in range(0, n_polys, stride):
        poly = mesh.polygons[pi]
        if poly.material_index in leaf_slot_indices:
            leaf_pts.append(poly.center.copy())

    if not leaf_pts:
        raise RuntimeError(f"No leaf polygons found in {slug}!")

    # Compute tree bounds & normalize height = 10.0m, base at Z = 0.0, XY centered at trunk base!
    all_verts = [v.co for v in mesh.vertices]
    z_min = min(v.z for v in all_verts)
    z_max = max(v.z for v in all_verts)
    orig_h = max(0.5, z_max - z_min)
    # Find trunk base centroid (vertices in bottom 8% of height)
    base_vs = [v for v in all_verts if v.z <= z_min + orig_h * 0.08]
    bx = sum(v.x for v in base_vs) / max(1, len(base_vs))
    by = sum(v.y for v in base_vs) / max(1, len(base_vs))
    scale_to_10m = 10.0 / orig_h

    # Voxel-downsample leaf cloud in normalized 10m space to exact `target_cards` well-distributed branch tips!
    norm_leaf_pts = [Vector(((p.x - bx) * scale_to_10m, (p.y - by) * scale_to_10m, (p.z - z_min) * scale_to_10m)) for p in leaf_pts]
    canopy_ctr = sum(norm_leaf_pts, Vector((0, 0, 0))) / len(norm_leaf_pts)

    # Binary-search voxel cell size to hit target_cards cleanly
    lo, hi = 0.15, 2.2
    sampled: list[Vector] = []
    for _ in range(10):
        mid = 0.5 * (lo + hi)
        inv = 1.0 / mid
        buckets: dict[tuple[int, int, int], Vector] = {}
        for p in norm_leaf_pts:
            k = (int(math.floor(p.x * inv)), int(math.floor(p.y * inv)), int(math.floor(p.z * inv)))
            if k not in buckets:
                buckets[k] = p
        sampled = list(buckets.values())
        if len(sampled) > target_cards:
            lo = mid
        else:
            hi = mid

    # Strip all leaf polygons from the original high-poly mesh -> keep ONLY real photogrammetry trunk + branches!
    bm_wood = bmesh.new()
    bm_wood.from_mesh(mesh)
    leaf_faces = [f for f in bm_wood.faces if f.material_index in leaf_slot_indices]
    bmesh.ops.delete(bm_wood, geom=leaf_faces, context="FACES")
    # Remove orphan vertices
    orphan_vs = [v for v in bm_wood.verts if not v.link_faces]
    if orphan_vs:
        bmesh.ops.delete(bm_wood, geom=orphan_vs, context="VERTS")
    # Normalize transform into 10m height, base at origin (0,0,0)!
    for v in bm_wood.verts:
        v.co.x = (v.co.x - bx) * scale_to_10m
        v.co.y = (v.co.y - by) * scale_to_10m
        v.co.z = (v.co.z - z_min) * scale_to_10m
    bm_wood.to_mesh(mesh)
    bm_wood.free()

    # Decimate trunk + branches cleanly down to ~trunk_target_tris
    cur_polys = max(1, len(mesh.polygons))
    if cur_polys > trunk_target_tris:
        mod = obj.modifiers.new(name="DecimateWood", type="DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = max(0.008, min(1.0, trunk_target_tris / float(cur_polys)))
        bpy.ops.object.modifier_apply(modifier=mod.name)

    # Replace heavy 1K bark textures with compact packed 512px PBR bark material!
    tex_folder = RAW_PH_DIR / slug / "textures"
    diff_cands = sorted(tex_folder.glob("*diff_1k.jpg"))
    trunk_diff = next((p for p in diff_cands if "trunk" in p.name or slug + "_diff" in p.name), diff_cands[0])
    nor_cands = sorted(tex_folder.glob("*nor_gl_1k.jpg"))
    trunk_nor = next((p for p in nor_cands if "trunk" in p.name or slug + "_nor" in p.name), nor_cands[0] if nor_cands else None)

    mat_bark = _make_bark_material(f"mat_tree_bark_{slug}", trunk_diff, trunk_nor)
    mat_leaf = _make_leaf_material(f"mat_tree_leaf_{slug}", leaf_tex, roughness=0.60)

    obj.data.materials.clear()
    obj.data.materials.append(mat_bark)
    obj.data.materials.append(mat_leaf)
    for poly in obj.data.polygons:
        poly.material_index = 0
        poly.use_smooth = True

    # Append the lush crossed botanical sprig cards right onto the real branch tips!
    bm_full = bmesh.new()
    bm_full.from_mesh(obj.data)
    uv_layer = bm_full.loops.layers.uv.verify()
    rng = random.Random(hash(slug) & 0xFFFF)
    card_sz = 10.0 * card_scale_ratio
    for pt in sampled:
        out_dir = pt - canopy_ctr
        sz_j = card_sz * rng.uniform(0.78, 1.28)
        _add_crossed_sprig_card(bm_full, uv_layer, pt, out_dir, sz_j, rng, mat_idx=1)

    bm_full.to_mesh(obj.data)
    bm_full.free()
    obj.data.update()
    obj.name = f"Proto_{slug}"
    obj.data.name = f"Mesh_Proto_{slug}"

    # Purge unused orphan data blocks before exporting
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    OUT_TREES_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format="GLB",
        export_yup=True,
        export_materials="EXPORT",
        export_image_format="WEBP",
        export_image_quality=82,
    )
    kb = out_glb.stat().st_size / 1024.0
    print(
        f"  [PH OPT OK] {slug:16s} | wood+leaves={len(obj.data.polygons):5d} polys ({len(sampled)} sprigs) | {kb:6.1f} KB",
        flush=True,
    )
    return out_glb


# ---------------------------------------------------------------------------
# 4. Build Realistic HCMUE Royal Palm (`Roystonea regia` — Cau Vua!)
# ---------------------------------------------------------------------------
def build_royal_palm_prototype(palm_tex: Path) -> Path:
    out_glb = OUT_TREES_DIR / "hcmue_royal_palm_opt.glb"
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # Materials: Pale concrete-grey ringed trunk, glossy green crownshaft, feathered alpha fronds
    trunk_diff = next((RAW_PH_DIR / "island_tree_01" / "textures").glob("*_diff_1k.jpg"))
    trunk_nor = next((RAW_PH_DIR / "island_tree_01" / "textures").glob("*_nor_gl_1k.jpg"))
    mat_trunk = _make_bark_material("mat_royal_palm_trunk", trunk_diff, trunk_nor, tint=(0.82, 0.80, 0.76))

    mat_shaft = bpy.data.materials.new(name="mat_royal_palm_crownshaft")
    mat_shaft.use_nodes = True
    bsdf_s = mat_shaft.node_tree.nodes.get("Principled BSDF")
    bsdf_s.inputs["Base Color"].default_value = (0.14, 0.34, 0.11, 1.0)
    bsdf_s.inputs["Roughness"].default_value = 0.42

    mat_frond = _make_leaf_material("mat_royal_palm_frond", palm_tex, roughness=0.52)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()

    # Normalized height = 10.0m (trunk 0..7.2m, crownshaft 7.2..8.5m, arched fronds reaching ~10.0m!)
    n_seg = 12
    n_rings = 22
    prev_ring = None
    for ri in range(n_rings + 1):
        t = ri / float(n_rings)
        z = t * 7.35
        # Classic Roystonea regia slightly swollen mid-lower belly + gentle natural lean
        belly = 0.05 * math.sin(math.pi * (t ** 0.75))
        flare = 0.14 * ((1.0 - min(1.0, t * 5.0)) ** 2)
        ring_ridge = 0.012 * math.sin(t * math.pi * 24.0)
        rad = max(0.16, 0.28 * (1.0 - 0.32 * t) + belly + flare + ring_ridge)
        lean_x = 0.16 * (t ** 1.6)
        ring = []
        for si in range(n_seg):
            a = 2.0 * math.pi * si / n_seg
            v = bm.verts.new((lean_x + rad * math.cos(a), rad * math.sin(a), z))
            ring.append(v)
        if prev_ring is not None:
            for si in range(n_seg):
                sj = (si + 1) % n_seg
                f = bm.faces.new((prev_ring[si], prev_ring[sj], ring[sj], ring[si]))
                f.material_index = 0
                f.smooth = True
                u0, u1 = si / n_seg * 2.0, (si + 1) / n_seg * 2.0
                v0, v1 = (ri - 1) / n_rings * 5.0, ri / n_rings * 5.0
                for loop, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                    loop[uv_layer].uv = uv
        prev_ring = ring

    # Smooth emerald crownshaft (Z = 7.25 .. 8.55m)
    shaft_rings = 6
    prev_s = None
    for ri in range(shaft_rings + 1):
        t = ri / float(shaft_rings)
        z = 7.25 + t * 1.30
        rad = 0.215 * (1.0 - 0.15 * t) + 0.018 * math.sin(math.pi * t)
        lean_x = 0.16 * ((z / 7.35) ** 1.6)
        ring = []
        for si in range(n_seg):
            a = 2.0 * math.pi * si / n_seg
            ring.append(bm.verts.new((lean_x + rad * math.cos(a), rad * math.sin(a), z)))
        if prev_s is not None:
            for si in range(n_seg):
                sj = (si + 1) % n_seg
                f = bm.faces.new((prev_s[si], prev_s[sj], ring[sj], ring[si]))
                f.material_index = 1
                f.smooth = True
        prev_s = ring

    # 20 gracefully arched feathered pinnate fronds in 3 phyllotaxis tiers!
    crown_top = Vector((0.20, 0.0, 8.48))
    rng = random.Random(303)
    tiers = [
        # (count, z_off, elev_start_deg, droop_deg, length_m, width_m)
        (5, 0.05, 62.0, 38.0, 2.55, 1.05),   # Upper rising plume fronds
        (8, -0.05, 32.0, 68.0, 3.25, 1.32),  # Middle sweeping royal fronds
        (7, -0.18, 8.0, 88.0, 3.15, 1.28),   # Lower graceful drooping fronds
    ]
    golden_angle = 2.3999632
    idx_f = 0
    for count, z_off, elev_deg, droop_deg, flen, fwid in tiers:
        for k in range(count):
            az = idx_f * golden_angle + rng.uniform(-0.14, 0.14)
            idx_f += 1
            ca, sa = math.cos(az), math.sin(az)
            fwd = Vector((ca, sa, 0.0))
            side = Vector((-sa, ca, 0.0))
            origin = crown_top + Vector((0, 0, z_off)) + fwd * 0.10

            # Build 6-segment arched V-folded palm frond (real 3D V-cross-section so leaflets droop naturally!)
            n_st = 6
            len_j = flen * rng.uniform(0.92, 1.08)
            wid_j = fwid * rng.uniform(0.92, 1.08)
            elev = math.radians(elev_deg + rng.uniform(-5, 5))
            droop = math.radians(droop_deg + rng.uniform(-6, 6))
            twist = rng.uniform(-0.18, 0.18)

            rows = []
            for s in range(n_st + 1):
                u = s / float(n_st)
                # Parabolic botanical arch curve
                ang_u = elev - droop * (u ** 1.35)
                dist = u * len_j
                # Integrate approx position along arch
                r_horiz = dist * math.cos(elev - droop * 0.45 * (u ** 1.25))
                z_u = dist * math.sin(elev) - 0.52 * len_j * (u ** 2.15) * math.sin(droop)
                ctr = origin + fwd * r_horiz + Vector((0, 0, z_u))

                # Width & V-fold dihedral droop for leaflets
                hw = wid_j * 0.5 * (0.45 + 0.55 * math.sin(math.pi * (0.10 + 0.85 * u)))
                v_drop = hw * 0.24
                s_vec = (side * math.cos(twist * u) + Vector((0, 0, 1)) * math.sin(twist * u)).normalized()
                vl = bm.verts.new(ctr - s_vec * hw - Vector((0, 0, v_drop)))
                vm = bm.verts.new(ctr)
                vr = bm.verts.new(ctr + s_vec * hw - Vector((0, 0, v_drop)))
                rows.append((vl, vm, vr, u))

            for s in range(n_st):
                vl0, vm0, vr0, u0 = rows[s]
                vl1, vm1, vr1, u1 = rows[s + 1]
                for quad, uvs in (
                    ((vl0, vm0, vm1, vl1), ((0.0, u0), (0.5, u0), (0.5, u1), (0.0, u1))),
                    ((vm0, vr0, vr1, vm1), ((0.5, u0), (1.0, u0), (1.0, u1), (0.5, u1))),
                ):
                    f = bm.faces.new(quad)
                    f.material_index = 2
                    f.smooth = True
                    for loop, uv in zip(f.loops, uvs):
                        loop[uv_layer].uv = uv

    mesh = bpy.data.meshes.new("Mesh_Proto_RoyalPalm")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_trunk)
    mesh.materials.append(mat_shaft)
    mesh.materials.append(mat_frond)

    obj = bpy.data.objects.new("Proto_RoyalPalm", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format="GLB",
        export_yup=True,
        export_materials="EXPORT",
        export_image_format="WEBP",
        export_image_quality=84,
    )
    kb = out_glb.stat().st_size / 1024.0
    print(f"  [PALM OK]   hcmue_royal_palm | {len(mesh.polygons):5d} polys (20 arched fronds) | {kb:6.1f} KB", flush=True)
    return out_glb


# ---------------------------------------------------------------------------
# 5. Build Iconic Realistic HCMUE Hero Baobab 1993 (`Adansonia digitata`)
# ---------------------------------------------------------------------------
def build_hero_baobab_prototype(baobab_leaf_tex: Path) -> Path:
    out_glb = OUT_TREES_DIR / "hcmue_hero_baobab_opt.glb"
    bpy.ops.wm.read_factory_settings(use_empty=True)

    bark_diff = BAOBAB_BARK_ALBEDO if BAOBAB_BARK_ALBEDO.exists() else next((RAW_PH_DIR / "jacaranda_tree" / "textures").glob("*trunk*diff*.jpg"))
    bark_nor = BAOBAB_BARK_NORMAL if BAOBAB_BARK_NORMAL.exists() else None
    mat_bark = _make_bark_material("mat_hero_baobab_bark", bark_diff, bark_nor, tint=(0.95, 0.90, 0.85))
    mat_leaf = _make_leaf_material("mat_hero_baobab_leaf", baobab_leaf_tex, roughness=0.58)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    rng = random.Random(1993)

    def add_branch_tube(
        pts: list[Vector],
        radii: list[float],
        n_sides: int,
        flute_amp: float = 0.0,
        uv_v_scale: float = 0.5,
    ) -> None:
        rings = []
        cum_len = 0.0
        for idx, (pt, rad) in enumerate(zip(pts, radii)):
            if idx > 0:
                cum_len += (pt - pts[idx - 1]).length
            if idx == 0:
                tang = (pts[1] - pts[0]).normalized()
            elif idx == len(pts) - 1:
                tang = (pts[-1] - pts[-2]).normalized()
            else:
                tang = (pts[idx + 1] - pts[idx - 1]).normalized()
            ref = Vector((1, 0, 0)) if abs(tang.x) < 0.85 else Vector((0, 1, 0))
            ax1 = tang.cross(ref).normalized()
            ax2 = tang.cross(ax1).normalized()
            ring = []
            for s in range(n_sides):
                a = 2.0 * math.pi * s / n_sides
                # Characteristic fluted/buttressed Baobab trunk ribs!
                flute = 1.0 + flute_amp * (0.65 * math.sin(a * 5.0 + idx * 0.2) + 0.35 * math.cos(a * 8.0))
                r_s = rad * flute
                v = bm.verts.new(pt + (ax1 * math.cos(a) + ax2 * math.sin(a)) * r_s)
                ring.append(v)
            rings.append((ring, cum_len))

        for i in range(len(rings) - 1):
            r0, v0 = rings[i]
            r1, v1 = rings[i + 1]
            for s in range(n_sides):
                sj = (s + 1) % n_sides
                f = bm.faces.new((r0[s], r0[sj], r1[sj], r1[s]))
                f.material_index = 0
                f.smooth = True
                u0, u1 = s / n_sides * 2.0, (s + 1) / n_sides * 2.0
                for loop, uv in zip(f.loops, ((u0, v0 * uv_v_scale), (u1, v0 * uv_v_scale), (u1, v1 * uv_v_scale), (u0, v1 * uv_v_scale))):
                    loop[uv_layer].uv = uv

    # Iconic thick fluted bottle-shaped Baobab trunk (height 0..4.5m, normalized tree total ~10m!)
    trunk_pts = [
        Vector((0.0, 0.0, -0.15)),
        Vector((0.02, -0.02, 0.70)),
        Vector((0.05, 0.02, 1.85)),
        Vector((0.04, 0.05, 3.10)),
        Vector((0.0, 0.03, 4.35)),
    ]
    trunk_rads = [1.42, 1.18, 1.08, 0.94, 0.74]
    add_branch_tube(trunk_pts, trunk_rads, n_sides=16, flute_amp=0.11, uv_v_scale=0.35)

    # 8 thick gnarled primary crown limbs radiating outward & upward + 24 secondary branches!
    leaf_anchors: list[tuple[Vector, Vector]] = []
    n_prim = 8
    for i in range(n_prim):
        az = (2.0 * math.pi * i / n_prim) + rng.uniform(-0.22, 0.22)
        p0 = Vector((math.cos(az) * 0.42, math.sin(az) * 0.42, 3.95 + rng.uniform(-0.2, 0.35)))
        reach = rng.uniform(3.4, 4.6)
        top_z = rng.uniform(7.2, 8.6)
        p1 = Vector((math.cos(az) * reach * 0.42, math.sin(az) * reach * 0.42, 5.45 + rng.uniform(-0.3, 0.4)))
        p2 = Vector((math.cos(az + 0.14) * reach * 0.78, math.sin(az + 0.14) * reach * 0.78, top_z - 0.65))
        p3 = Vector((math.cos(az + 0.18) * reach, math.sin(az + 0.18) * reach, top_z))
        add_branch_tube([p0, p1, p2, p3], [0.42, 0.30, 0.18, 0.08], n_sides=8, flute_amp=0.04)

        # 3 sub-branches off each primary limb
        for sub_k in range(3):
            s_az = az + (sub_k - 1) * 0.55 + rng.uniform(-0.15, 0.15)
            sp0 = p1.lerp(p2, 0.35 + sub_k * 0.28)
            s_reach = rng.uniform(1.5, 2.5)
            sp1 = sp0 + Vector((math.cos(s_az) * s_reach * 0.55, math.sin(s_az) * s_reach * 0.55, rng.uniform(0.65, 1.25)))
            sp2 = sp0 + Vector((math.cos(s_az) * s_reach, math.sin(s_az) * s_reach, rng.uniform(1.1, 2.0)))
            add_branch_tube([sp0, sp1, sp2], [0.16, 0.10, 0.04], n_sides=6)
            # Populate rich palmate foliage clusters around branch tips!
            for _ in range(28):
                base_p = sp1.lerp(sp2, rng.uniform(0.15, 1.0))
                off = Vector((rng.uniform(-1.35, 1.35), rng.uniform(-1.35, 1.35), rng.uniform(-0.55, 1.10)))
                pt = base_p + off
                pt.z = max(5.2, pt.z)
                leaf_anchors.append((pt, pt - Vector((0, 0, 5.6))))

    # Additional lush umbrella dome crown leaves on top!
    for _ in range(110):
        a = rng.uniform(0, 2.0 * math.pi)
        r = math.sqrt(rng.uniform(0.0, 1.0)) * 4.8
        z = 7.2 + (1.0 - (r / 5.2) ** 2) * 2.4 + rng.uniform(-0.45, 0.55)
        pt = Vector((r * math.cos(a), r * math.sin(a), z))
        leaf_anchors.append((pt, pt - Vector((0, 0, 5.8))))

    for pt, out_dir in leaf_anchors:
        _add_crossed_sprig_card(bm, uv_layer, pt, out_dir, rng.uniform(1.25, 1.85), rng, mat_idx=1)

    mesh = bpy.data.meshes.new("Mesh_Proto_HeroBaobab")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_bark)
    mesh.materials.append(mat_leaf)

    obj = bpy.data.objects.new("Proto_HeroBaobab", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format="GLB",
        export_yup=True,
        export_materials="EXPORT",
        export_image_format="WEBP",
        export_image_quality=84,
    )
    kb = out_glb.stat().st_size / 1024.0
    print(f"  [BAOBAB OK] hcmue_hero_baobab | {len(mesh.polygons):5d} polys ({len(leaf_anchors)} sprigs) | {kb:6.1f} KB", flush=True)
    return out_glb


# ---------------------------------------------------------------------------
# 6. Upgrade ALL 40 Standalone Trees in `campus_full.glb` Using glTF Instancing!
# ---------------------------------------------------------------------------
def upgrade_campus_full_glb(proto_glbs: dict[str, Path]) -> None:
    if not CAMPUS_BACKUP.exists():
        shutil.copy2(CAMPUS_GLB, CAMPUS_BACKUP)
        print(f"  [BACKUP] Saved original campus_full.glb -> {CAMPUS_BACKUP.name}", flush=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(CAMPUS_BACKUP))

    # Import all 6 optimized tree prototypes & grab their reusable shared Mesh data-blocks
    proto_meshes: dict[str, tuple[bpy.types.Mesh, float]] = {}
    for key, glb_p in proto_glbs.items():
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(glb_p))
        added = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
        if not added:
            raise RuntimeError(f"Failed to import prototype {key} from {glb_p}")
        po = added[0]
        bpy.context.view_layer.objects.active = po
        po.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        bb = [Vector(c) for c in po.bound_box]
        ph = max(0.5, max(v.z for v in bb) - min(v.z for v in bb))
        m_data = po.data
        m_data.name = f"InstMesh_{key}"
        proto_meshes[key] = (m_data, ph)
        # Remove temporary prototype object (keep mesh data alive via fake user!)
        m_data.use_fake_user = True
        for o in [o for o in bpy.data.objects if o not in before]:
            bpy.data.objects.remove(o, do_unlink=True)

    # Identify all 40 standalone trees to replace with instanced realistic counterparts!
    targets: list[tuple[bpy.types.Object, str]] = []
    oil_cycle = ["jacaranda", "island01", "island02", "island01"]
    shade_cycle = ["island01", "jacaranda", "island02", "tree_small02"]
    park_cycle = ["tree_small02", "island02", "island01", "jacaranda"]

    for o in sorted(bpy.data.objects, key=lambda x: x.name):
        if o.type != "MESH":
            continue
        nm = o.name
        if nm == "HeroBaobab_1993_Tree":
            targets.append((o, "baobab"))
        elif nm.startswith("RoyalPalm_"):
            targets.append((o, "royal_palm"))
        elif nm.startswith("OilTree_280ADV_"):
            idx = int(nm.split("_")[-1])
            targets.append((o, oil_cycle[idx % len(oil_cycle)]))
        elif nm.startswith("ShadeTree_CentralParking_"):
            idx = int(nm.split("_")[-1])
            targets.append((o, shade_cycle[idx % len(shade_cycle)]))
        elif nm.startswith("ParkTree_West_"):
            idx = int(nm.split("_")[-1])
            targets.append((o, park_cycle[idx % len(park_cycle)]))

    print(f"  [CAMPUS UPGRADE] Replacing {len(targets)} standalone HCMUE trees with instanced realistic species:", flush=True)
    rng = random.Random(2026)
    replaced = 0
    for old_obj, sp_key in targets:
        # Compute exact world ground anchor (trunk center XY, ground Z0, target height H)
        bb = [old_obj.matrix_world @ Vector(c) for c in old_obj.bound_box]
        mn = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
        mx = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
        cx = 0.5 * (mn.x + mx.x)
        cy = 0.5 * (mn.y + mx.y)
        z0 = mn.z
        orig_h = max(3.5, mx.z - mn.z)

        proto_mesh, proto_h = proto_meshes[sp_key]
        scale_h = (orig_h / proto_h) * (1.06 if sp_key == "baobab" else rng.uniform(0.95, 1.07))
        scale_xy = scale_h * (1.08 if sp_key == "baobab" else rng.uniform(0.92, 1.08))

        new_name = old_obj.name
        parent_cols = list(old_obj.users_collection) or [bpy.context.scene.collection]
        bpy.data.objects.remove(old_obj, do_unlink=True)

        # Create instanced object sharing `proto_mesh` (ZERO duplicate geometry in GLB!)
        new_obj = bpy.data.objects.new(new_name, proto_mesh)
        new_obj.location = (cx, cy, z0)
        new_obj.rotation_euler = Euler((0.0, 0.0, rng.uniform(0.0, 2.0 * math.pi)), "XYZ")
        new_obj.scale = (scale_xy, scale_xy, scale_h)
        for c in parent_cols:
            c.objects.link(new_obj)
        replaced += 1

    # Strip the 2 legacy merged blobby trees (`(50.5, 124.0)` duplicate Hero Baobab & `(34.1, 231.2)` THTH tree)
    # out of `Solid_mat_foliage_canopy` and `Solid_mat_bark_trunk`, keeping balcony planters & Block C wood trim intact!
    legacy_tree_spots = [
        (50.5, 124.0, 6.2, False),   # Duplicate of HeroBaobab_1993_Tree (already replaced above!)
        (34.1, 231.2, 6.8, True),    # Legacy merged blobby tree near THTH / Sân M -> spawn realistic jacaranda!
    ]
    for obj_nm in ("Solid_mat_foliage_canopy", "Solid_mat_bark_trunk", "Ground_mat_bark_trunk"):
        so = bpy.data.objects.get(obj_nm)
        if not so or so.type != "MESH":
            continue
        bm_s = bmesh.new()
        bm_s.from_mesh(so.data)
        mw = so.matrix_world
        del_faces = []
        for f in bm_s.faces:
            c = mw @ f.calc_center_median()
            if c.z > 13.0:
                continue
            for tx, ty, rad, _ in legacy_tree_spots:
                if (c.x - tx) ** 2 + (c.y - ty) ** 2 <= rad * rad:
                    # Keep ground curb/planter rings (< 0.45m) on bark, delete trunk & high canopy!
                    if obj_nm == "Solid_mat_foliage_canopy" or c.z >= 0.35:
                        del_faces.append(f)
                        break
        if del_faces:
            bmesh.ops.delete(bm_s, geom=del_faces, context="FACES")
            orphan_vs = [v for v in bm_s.verts if not v.link_faces]
            if orphan_vs:
                bmesh.ops.delete(bm_s, geom=orphan_vs, context="VERTS")
            bm_s.to_mesh(so.data)
            so.data.update()
            print(f"  [STRIP LEGACY] Removed {len(del_faces)} old blobby tree faces from {obj_nm}", flush=True)
        bm_s.free()

    # Spawn realistic instanced jacaranda at the cleaned THTH courtyard spot (34.1, 231.2)
    for tx, ty, _, spawn_new in legacy_tree_spots:
        if spawn_new:
            pm, ph = proto_meshes["jacaranda"]
            s_h = 11.4 / ph
            no = bpy.data.objects.new("THTH_Courtyard_RealisticTree_00", pm)
            no.location = (tx, ty, 0.02)
            no.rotation_euler = Euler((0.0, 0.0, 1.15), "XYZ")
            no.scale = (s_h * 0.96, s_h * 0.96, s_h)
            bpy.context.scene.collection.objects.link(no)
            replaced += 1

    # Purge unused data-blocks from deleted blobby trees
    for m_data, _ in proto_meshes.values():
        m_data.use_fake_user = False
    bpy.ops.outliner.orphans_purge(do_recursive=True)

    # Export upgraded `campus_full.glb` with Draco compression + WebP textures!
    bpy.ops.export_scene.gltf(
        filepath=str(CAMPUS_GLB),
        export_format="GLB",
        export_yup=True,
        export_materials="EXPORT",
        export_image_format="WEBP",
        export_image_quality=82,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
    )
    mb = CAMPUS_GLB.stat().st_size / (1024.0 * 1024.0)
    print(f"  [CAMPUS EXPORTED] Replaced {replaced} trees -> {CAMPUS_GLB.name}: {mb:.2f} MB (Draco + WebP)!", flush=True)

    if PUB_CAMPUS_GLB.parent.exists():
        if PUB_CAMPUS_GLB.exists():
            PUB_CAMPUS_GLB.unlink()
        shutil.copy2(CAMPUS_GLB, PUB_CAMPUS_GLB)
        print(f"  [STAGED] Updated {PUB_CAMPUS_GLB}", flush=True)


def main() -> None:
    if "--gen-tex" in sys.argv:
        generate_botanical_textures()
        return
    tex_paths = {
        "tropical": TEX_DIR / "leaf_sprig_tropical.png",
        "baobab": TEX_DIR / "leaf_sprig_baobab.png",
        "palm": TEX_DIR / "palm_frond_royal.png",
    }
    if "--reuse-protos" in sys.argv:
        proto_glbs = {
            "jacaranda": OUT_TREES_DIR / "ph_jacaranda_tree_opt.glb",
            "island01": OUT_TREES_DIR / "ph_island_tree_01_opt.glb",
            "island02": OUT_TREES_DIR / "ph_island_tree_02_opt.glb",
            "tree_small02": OUT_TREES_DIR / "ph_tree_small_02_opt.glb",
            "royal_palm": OUT_TREES_DIR / "hcmue_royal_palm_opt.glb",
            "baobab": OUT_TREES_DIR / "hcmue_hero_baobab_opt.glb",
        }
        upgrade_campus_full_glb(proto_glbs)
        return
    proto_glbs = {
        "jacaranda": optimize_polyhaven_tree("jacaranda_tree", tex_paths["baobab"], target_cards=680, card_scale_ratio=0.145, trunk_target_tris=2800),
        "island01": optimize_polyhaven_tree("island_tree_01", tex_paths["tropical"], target_cards=620, card_scale_ratio=0.155, trunk_target_tris=2600),
        "island02": optimize_polyhaven_tree("island_tree_02", tex_paths["tropical"], target_cards=580, card_scale_ratio=0.165, trunk_target_tris=2400),
        "tree_small02": optimize_polyhaven_tree("tree_small_02", tex_paths["tropical"], target_cards=540, card_scale_ratio=0.165, trunk_target_tris=2200),
        "royal_palm": build_royal_palm_prototype(tex_paths["palm"]),
        "baobab": build_hero_baobab_prototype(tex_paths["baobab"]),
    }
    upgrade_campus_full_glb(proto_glbs)


if __name__ == "__main__":
    main()
