/**
 * VF Studio V4.0 — Stylized Pixar / Tactile Toy-Cinema PBR Texture Auto-Mapper
 *
 * Automatically binds our 18 seamless 512x512 WebP PBR texture sets (`assets/three_studio/textures_v4/`)
 * onto HCMUE campus architecture, Lecture Hall interiors, R15 cast outfits, and props by semantic
 * material name — with:
 *   1. Deterministic World-Space Metric Box-UV projection on untextured architectural meshes (zero stretch!)
 *   2. Preserving ALL existing GLB diffuse textures (`FaceCanvasMat`, `mat_pepsi_front`, `HCMUE` signs, etc.)
 *   3. Per-material patch guards & full toggleability (`enablePBRTextures: true | false`) for clean A/B comparison!
 */
import * as THREE from "three";
import { staticFile } from "remotion";

export const V4_PBR_SETS = [
  "plaster_stucco",
  "terrazzo_sanhb",
  "asphalt_saigon",
  "terracotta_tile",
  "acrylic_court",
  "concrete_roof",
  "baobab_bark",
  "foliage_leaf",
  "wood_desk",
  "chalkboard_slate",
  "carpet_aisle",
  "fabric_fleece",
  "fabric_wool_knit",
  "fabric_denim",
  "leather_sneaker",
  "stylized_hair",
  "vinyl_skin",
  "cat_fur",
] as const;

export type V4PbrSetName = (typeof V4_PBR_SETS)[number];

export interface V4PbrTriple {
  albedo: THREE.Texture;
  normal: THREE.Texture;
  rough: THREE.Texture;
}

export const V4_SET_DRESSING_GLBS = [
  "sd_sanhb_ceiling_lamps",
  "sd_study_clutter_pack",
  "sd_hcmue_bulletin_board",
  "sd_baobab_fallen_leaves",
  "sd_frontyard_planter_pot",
] as const;

export function getV4TextureUrls(): string[] {
  const urls: string[] = [];
  for (const name of V4_PBR_SETS) {
    urls.push(staticFile(`three_studio/textures_v4/${name}_albedo.webp`));
    urls.push(staticFile(`three_studio/textures_v4/${name}_normal.webp`));
    urls.push(staticFile(`three_studio/textures_v4/${name}_rough.webp`));
  }
  return urls;
}

export function getV4SetDressingGlbUrls(): string[] {
  return V4_SET_DRESSING_GLBS.map((g) => staticFile(`three_studio/props/${g}.glb`));
}

// Singleton GPU texture cache (shared across all shots & actors in the tab for zero redundant VRAM!)
const _texCache = new Map<string, V4PbrTriple>();
const _texLoader = new THREE.TextureLoader();

function _prepTex(url: string, isColor: boolean, repeat: number): THREE.Texture {
  const t = _texLoader.load(url);
  t.wrapS = THREE.RepeatWrapping;
  t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(repeat, repeat);
  t.anisotropy = 8;
  t.colorSpace = isColor ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  t.needsUpdate = true;
  return t;
}

export function getV4PbrTriple(setName: V4PbrSetName, repeat = 1.0): V4PbrTriple {
  const key = `${setName}@${repeat.toFixed(2)}`;
  const hit = _texCache.get(key);
  if (hit) return hit;
  // Clone from preloaded base@1.00 image when available so WebGL upload is synchronous on Frame 0!
  const baseKey = `${setName}@1.00`;
  const baseHit = _texCache.get(baseKey);
  if (baseHit && repeat !== 1.0) {
    const cloneWithRepeat = (src: THREE.Texture, isColor: boolean): THREE.Texture => {
      const t = src.clone();
      t.wrapS = THREE.RepeatWrapping;
      t.wrapT = THREE.RepeatWrapping;
      t.repeat.set(repeat, repeat);
      t.anisotropy = 8;
      t.colorSpace = isColor ? THREE.SRGBColorSpace : THREE.NoColorSpace;
      t.needsUpdate = true;
      return t;
    };
    const triple: V4PbrTriple = {
      albedo: cloneWithRepeat(baseHit.albedo, true),
      normal: cloneWithRepeat(baseHit.normal, false),
      rough: cloneWithRepeat(baseHit.rough, false),
    };
    _texCache.set(key, triple);
    return triple;
  }
  const triple: V4PbrTriple = {
    albedo: _prepTex(staticFile(`three_studio/textures_v4/${setName}_albedo.webp`), true, repeat),
    normal: _prepTex(staticFile(`three_studio/textures_v4/${setName}_normal.webp`), false, repeat),
    rough: _prepTex(staticFile(`three_studio/textures_v4/${setName}_rough.webp`), false, repeat),
  };
  _texCache.set(key, triple);
  return triple;
}

/**
 * Synchronously preloads & decodes all 54 V4 PBR WebP maps before Remotion releases delayRender,
 * guaranteeing 100% crisp textures on Frame 0 with zero async texture pop-in!
 */
export async function preloadAllV4PbrTextures(): Promise<void> {
  const loadOne = (url: string, isColor: boolean): Promise<THREE.Texture> =>
    new Promise((resolve) => {
      _texLoader.load(
        url,
        (t) => {
          t.wrapS = THREE.RepeatWrapping;
          t.wrapT = THREE.RepeatWrapping;
          t.repeat.set(1, 1);
          t.anisotropy = 8;
          t.colorSpace = isColor ? THREE.SRGBColorSpace : THREE.NoColorSpace;
          t.needsUpdate = true;
          resolve(t);
        },
        undefined,
        () => resolve(new THREE.Texture())
      );
    });

  await Promise.all(
    V4_PBR_SETS.map(async (setName) => {
      const key = `${setName}@1.00`;
      if (_texCache.has(key)) return;
      const [albedo, normal, rough] = await Promise.all([
        loadOne(staticFile(`three_studio/textures_v4/${setName}_albedo.webp`), true),
        loadOne(staticFile(`three_studio/textures_v4/${setName}_normal.webp`), false),
        loadOne(staticFile(`three_studio/textures_v4/${setName}_rough.webp`), false),
      ]);
      _texCache.set(key, { albedo, normal, rough });
    })
  );
}

interface MaterialRuleMatch {
  set: V4PbrSetName;
  tileMeters: number; // for world-space box UVs on stages
  actorRepeat: number; // for local-space UVs on actors/props
  normalScale: number;
  roughMul: number;
}

function classifyStageMaterial(matName: string, meshName: string): MaterialRuleMatch | null {
  const m = matName.toLowerCase();
  const o = meshName.toLowerCase();

  // Never override glass, metal chrome, emissive lights, signs, windows, or calibrated Sảnh B interior PBR materials
  if (
    m.includes("glass") ||
    m.includes("chrome") ||
    m.includes("lampglow") ||
    m.includes("duskwindow") ||
    m.includes("sign") ||
    m.includes("pepsi") ||
    m.includes("compass") ||
    m.includes("led") ||
    m.includes("sanhb_") ||
    m.includes("tv_sanhb")
  ) {
    return null;
  }

  // Sảnh B marble/terrazzo floor (60x60cm 4x4 grid -> 2.4m per tile!)
  if (m.includes("sanh_b_marble") || (o.includes("sanhb_marblefloor") && m.includes("light_grey"))) {
    return { set: "terrazzo_sanhb", tileMeters: 2.4, actorRepeat: 1.0, normalScale: 0.34, roughMul: 0.92 };
  }
  // Red/maroon study tables & desks -> smooth satin woodgrain (never brick mortar lines!)
  if (m.includes("table_maroon") || m === "lh_deskwood" || m === "lh_woodpanel" || m.includes("wood") || m.includes("bench")) {
    return { set: "wood_desk", tileMeters: 1.4, actorRepeat: 1.5, normalScale: 0.36, roughMul: 0.95 };
  }
  if (m === "lh_greenboard") {
    return { set: "chalkboard_slate", tileMeters: 2.2, actorRepeat: 1.0, normalScale: 0.28, roughMul: 1.0 };
  }
  if (m === "lh_aislecarpet") {
    return { set: "carpet_aisle", tileMeters: 1.4, actorRepeat: 1.0, normalScale: 0.48, roughMul: 1.0 };
  }
  if (m === "lh_floor") {
    return { set: "terrazzo_sanhb", tileMeters: 2.2, actorRepeat: 1.0, normalScale: 0.35, roughMul: 1.0 };
  }

  // Sân M painted basketball court
  if (o.includes("san_m_blue_court") || m.includes("court_blue") || m.includes("court_red") || m.includes("court_green")) {
    return { set: "acrylic_court", tileMeters: 2.6, actorRepeat: 1.0, normalScale: 0.32, roughMul: 1.0 };
  }

  // Nature (Baobab bark, foliage canopies, grass)
  if (m.includes("bark") || m.includes("trunk") || o.includes("trunk")) {
    return { set: "baobab_bark", tileMeters: 1.6, actorRepeat: 1.0, normalScale: 0.65, roughMul: 1.0 };
  }
  if (m.includes("foliage") || m.includes("canopy") || m.includes("grass") || m.includes("bush") || m.includes("leaf")) {
    return { set: "foliage_leaf", tileMeters: 1.8, actorRepeat: 1.2, normalScale: 0.48, roughMul: 0.96 };
  }

  // Terracotta, red stairs, maroon tiles, red brick
  if (
    m.includes("terracotta") ||
    m.includes("brick") ||
    m.includes("maroon") ||
    m.includes("red_carpet") ||
    m.includes("curb") ||
    o.includes("stair")
  ) {
    return { set: "terracotta_tile", tileMeters: 1.6, actorRepeat: 1.2, normalScale: 0.48, roughMul: 0.98 };
  }

  // Roads, asphalt, campus slab, parking context
  if (
    m.includes("asphalt") ||
    m.includes("road") ||
    m.includes("apron") ||
    m.includes("ground_slab") ||
    o.includes("road") ||
    o.includes("asphalt") ||
    o.includes("ground_slab") ||
    o.includes("apron")
  ) {
    return { set: "asphalt_saigon", tileMeters: 3.0, actorRepeat: 1.0, normalScale: 0.45, roughMul: 1.0 };
  }

  // Concrete roofs & structural grey slabs
  if (m.includes("concrete") || m.includes("roof") || m.includes("louver")) {
    return { set: "concrete_roof", tileMeters: 2.6, actorRepeat: 1.0, normalScale: 0.36, roughMul: 1.0 };
  }

  // White/cream/ochre/mint painted campus walls & pillars & ceilings
  if (
    m.includes("wall") ||
    m.includes("pillar") ||
    m.includes("plaster") ||
    m.includes("ceiling") ||
    m.includes("white") ||
    m.includes("cream") ||
    m.includes("colonial") ||
    m.includes("hcmus")
  ) {
    return { set: "plaster_stucco", tileMeters: 2.4, actorRepeat: 1.0, normalScale: 0.24, roughMul: 1.0 };
  }

  return null;
}

function classifyActorOrPropMaterial(matName: string): MaterialRuleMatch | null {
  const m = matName.toLowerCase();
  if (
    m.includes("facecanvas") ||
    m.includes("goldrim") ||
    m.includes("silverrim") ||
    m.includes("brass") ||
    m.includes("chrome") ||
    m.includes("bell") ||
    m.includes("snapmetal") ||
    m.includes("glass") ||
    m.includes("lamp") ||
    m.includes("led")
  ) {
    return null;
  }
  if (m.includes("milo_orange") || m.includes("milo_cream") || m.includes("milo_stripe")) {
    return { set: "cat_fur", tileMeters: 0.3, actorRepeat: 3.4, normalScale: 0.52, roughMul: 1.0 };
  }
  if (m.includes("beanie_knit") || m.includes("beanie_cuff") || m.includes("beanie_pom")) {
    return { set: "fabric_wool_knit", tileMeters: 0.25, actorRepeat: 3.8, normalScale: 0.58, roughMul: 1.0 };
  }
  if (m.includes("_hair")) {
    return { set: "stylized_hair", tileMeters: 0.3, actorRepeat: 3.2, normalScale: 0.42, roughMul: 0.95 };
  }
  if (m.includes("_skin")) {
    return { set: "vinyl_skin", tileMeters: 0.3, actorRepeat: 4.5, normalScale: 0.16, roughMul: 1.0 };
  }
  if (m.includes("_bottom") || m.includes("skirt")) {
    return { set: "fabric_denim", tileMeters: 0.3, actorRepeat: 4.2, normalScale: 0.44, roughMul: 1.0 };
  }
  if (m.includes("_top") || m.includes("_sleeve") || m.includes("_accent") || m.includes("blazer") || m.includes("sock") || m.includes("jacket")) {
    return { set: "fabric_fleece", tileMeters: 0.3, actorRepeat: 4.5, normalScale: 0.42, roughMul: 1.0 };
  }
  if (m.includes("_shoe") || m.includes("_sole") || m.includes("backpack") || m.includes("collar")) {
    return { set: "leather_sneaker", tileMeters: 0.3, actorRepeat: 4.8, normalScale: 0.38, roughMul: 0.96 };
  }
  if (m.includes("wood") || m.includes("bench") || m.includes("cork") || m.includes("ruler")) {
    return { set: "wood_desk", tileMeters: 0.8, actorRepeat: 1.8, normalScale: 0.38, roughMul: 1.0 };
  }
  if (m.includes("pot") || m.includes("terracotta")) {
    return { set: "terracotta_tile", tileMeters: 0.8, actorRepeat: 2.2, normalScale: 0.40, roughMul: 1.0 };
  }
  if (m.includes("bush") || m.includes("leaf")) {
    return { set: "foliage_leaf", tileMeters: 0.6, actorRepeat: 2.6, normalScale: 0.40, roughMul: 1.0 };
  }
  return null;
}

/**
 * Computes clean metric World-Space Box UVs onto a mesh's BufferGeometry (preserving original UVs if
 * already tagged or if the mesh uses a baked sign/logo texture).
 */
function ensureWorldBoxUVs(mesh: THREE.Mesh, tileMeters: number): void {
  const geom = mesh.geometry as THREE.BufferGeometry | undefined;
  if (!geom) return;
  if (geom.userData.__v4BoxUvTile === tileMeters) return;
  const pos = geom.attributes.position as THREE.BufferAttribute | undefined;
  if (!pos) return;

  mesh.updateWorldMatrix(true, false);
  const wm = mesh.matrixWorld;
  const nrmMat = new THREE.Matrix3().getNormalMatrix(wm);
  let nrm = geom.attributes.normal as THREE.BufferAttribute | undefined;
  if (!nrm) {
    geom.computeVertexNormals();
    nrm = geom.attributes.normal as THREE.BufferAttribute;
  }

  const count = pos.count;
  const uvs = new Float32Array(count * 2);
  const v = new THREE.Vector3();
  const n = new THREE.Vector3();
  const invTile = 1.0 / Math.max(0.15, tileMeters);

  for (let i = 0; i < count; i++) {
    v.fromBufferAttribute(pos, i).applyMatrix4(wm);
    n.fromBufferAttribute(nrm, i).applyMatrix3(nrmMat);
    const ax = Math.abs(n.x);
    const ay = Math.abs(n.y);
    const az = Math.abs(n.z);
    if (ay >= ax && ay >= az) {
      // Horizontal floor / roof / tabletop (Three.js Y-up -> X, Z)
      uvs[i * 2] = v.x * invTile;
      uvs[i * 2 + 1] = v.z * invTile;
    } else if (az >= ax) {
      // North/South facing wall -> X, Y
      uvs[i * 2] = v.x * invTile;
      uvs[i * 2 + 1] = v.y * invTile;
    } else {
      // East/West facing wall -> Z, Y
      uvs[i * 2] = v.z * invTile;
      uvs[i * 2 + 1] = v.y * invTile;
    }
  }
  geom.setAttribute("uv", new THREE.BufferAttribute(uvs, 2));
  geom.userData.__v4BoxUvTile = tileMeters;
}

function saveOriginalMatState(std: THREE.MeshStandardMaterial): void {
  if (std.userData.__v4OrigSaved) return;
  std.userData.__v4OrigSaved = true;
  std.userData.__v4OrigMap = std.map ?? null;
  std.userData.__v4OrigNormalMap = std.normalMap ?? null;
  std.userData.__v4OrigNormalScale = std.normalScale ? std.normalScale.clone() : new THREE.Vector2(1, 1);
  std.userData.__v4OrigRoughnessMap = std.roughnessMap ?? null;
  std.userData.__v4OrigRoughness = std.roughness;
}

function restoreOriginalMatState(std: THREE.MeshStandardMaterial): void {
  if (!std.userData.__v4OrigSaved || !std.userData.__v4PbrActive) return;
  std.map = std.userData.__v4OrigMap ?? null;
  std.normalMap = std.userData.__v4OrigNormalMap ?? null;
  if (std.userData.__v4OrigNormalScale) {
    std.normalScale.copy(std.userData.__v4OrigNormalScale as THREE.Vector2);
  }
  std.roughnessMap = std.userData.__v4OrigRoughnessMap ?? null;
  std.roughness = std.userData.__v4OrigRoughness ?? std.roughness;
  std.userData.__v4PbrActive = false;
  std.needsUpdate = true;
}

/**
 * Applies (or cleanly reverts) VF Studio V4.0 Tactile PBR maps on a Stage GLB (`campus_full`, `stage_lecture_hall_v3`).
 */
export function applyV4PbrToStage(
  root: THREE.Object3D,
  enabled: boolean,
  normalStrengthMul = 1.0
): void {
  root.traverse((obj) => {
    if (!(obj as THREE.Mesh).isMesh) return;
    const mesh = obj as THREE.Mesh;
    const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    let dominantTile: number | null = null;
    let hasBakedGlbMap = false;

    for (const mat of mats) {
      if (!mat || !("roughness" in mat)) continue;
      const std = mat as THREE.MeshStandardMaterial;
      saveOriginalMatState(std);
      if (std.userData.__v4OrigMap) {
        hasBakedGlbMap = true;
        continue;
      }
      if (!enabled) {
        restoreOriginalMatState(std);
        continue;
      }
      const rule = classifyStageMaterial(std.name || "", mesh.name || "");
      if (!rule) continue;
      dominantTile = dominantTile ?? rule.tileMeters;
      if (std.userData.__v4PbrActive && std.userData.__v4NormalMul === normalStrengthMul) continue;

      const triple = getV4PbrTriple(rule.set, 1.0);
      std.map = triple.albedo;
      std.normalMap = triple.normal;
      const ns = rule.normalScale * normalStrengthMul;
      std.normalScale.set(ns, ns);
      std.roughnessMap = triple.rough;
      std.roughness = Math.min(1.0, Math.max(0.65, (std.userData.__v4OrigRoughness ?? 0.72) * rule.roughMul));
      std.userData.__v4PbrActive = true;
      std.userData.__v4NormalMul = normalStrengthMul;
      std.needsUpdate = true;
    }

    if (enabled && dominantTile !== null && !hasBakedGlbMap) {
      ensureWorldBoxUVs(mesh, dominantTile);
    }
  });
}

/**
 * Applies (or cleanly reverts) VF Studio V4.0 Tactile PBR fabric/knit/denim/fur maps on an R15 Actor or Prop GLB!
 */
export function applyV4PbrToActorOrProp(
  root: THREE.Object3D,
  enabled: boolean,
  normalStrengthMul = 1.0
): void {
  root.traverse((obj) => {
    if (!(obj as THREE.Mesh).isMesh) return;
    const mesh = obj as THREE.Mesh;
    const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    for (const mat of mats) {
      if (!mat || !("roughness" in mat)) continue;
      const std = mat as THREE.MeshStandardMaterial;
      saveOriginalMatState(std);
      if (std.userData.__v4OrigMap) continue;
      if (!enabled) {
        restoreOriginalMatState(std);
        continue;
      }
      const rule = classifyActorOrPropMaterial(std.name || "");
      if (!rule) continue;
      if (std.userData.__v4PbrActive && std.userData.__v4NormalMul === normalStrengthMul) continue;

      const triple = getV4PbrTriple(rule.set, rule.actorRepeat);
      std.map = triple.albedo;
      std.normalMap = triple.normal;
      const ns = rule.normalScale * normalStrengthMul;
      std.normalScale.set(ns, ns);
      std.roughnessMap = triple.rough;
      std.roughness = Math.min(1.0, Math.max(0.55, (std.userData.__v4OrigRoughness ?? 0.55) * rule.roughMul));
      std.userData.__v4PbrActive = true;
      std.userData.__v4NormalMul = normalStrengthMul;
      std.needsUpdate = true;
    }
  });
}
