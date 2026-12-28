import React, { useEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { Environment, Lightformer, useGLTF, useTexture } from "@react-three/drei";
import {
  Bloom,
  ChromaticAberration,
  DepthOfField,
  EffectComposer,
  ToneMapping,
  Vignette,
} from "@react-three/postprocessing";
import { ToneMappingMode } from "postprocessing";
import { SkeletonUtils } from "three-stdlib";
import { staticFile } from "remotion";
import {
  blRotZToThreeYRad,
  blToThree,
  blVec,
  clamp01,
  computeShotCloseupBL,
  computeShotOTSBL,
  computeShotProfile90BL,
  computeShotPropInsertBL,
  lerp,
  lerp3,
  smoothstep,
  verticalFovFromLensMm,
} from "./coords";
import {
  createFaceCanvasTexture,
  drawFaceCanvas,
  naturalBlinkLid,
} from "./faceRig4Layer";
import type {
  ActorSpec,
  BalloonSpec,
  FilmicMood,
  PropSpec,
  ScreenSlideSpec,
  ShotEntry,
  StringLightSpec,
  Vec3,
  VfxSpec,
} from "./types";

const DRACO_PATH = staticFile("draco/");

const ONE_SHOT_CLIPS = new Set([
  "act_shock_recoil",
  "act_throw_overhand",
  "act_dap_up",
  "act_bow_kneel",
  "act_hero_landing",
]);

const EYE_PALETTES: Record<string, string> = {
  leo: "teal",
  marcus: "amber",
  maya: "warm_brown",
  mr_cole: "steel",
  chef_sam: "gold",
};

const SEED_OFFSETS: Record<string, number> = {
  leo: 7,
  maya: 23,
  marcus: 41,
  mr_cole: 59,
  chef_sam: 73,
};

// ---------------------------------------------------------------------------
// 1. Filmic AgX Lighting & Post-Processing Rig (Studio V2 Golden Standard!)
// ---------------------------------------------------------------------------
interface MoodConfig {
  bg: string;
  fog: string;
  fogDensity: number;
  skyZenith: string;
  skyMid: string;
  skyHorizon: string;
  showStars: boolean;
  moteColor: string;
  exposure: number;
  hemiSky: string;
  hemiGround: string;
  hemiInt: number;
  keyColor: string;
  keyInt: number;
  keyOffset: Vec3; // in Three.js Y-up space relative to focus
  rimColor: string;
  rimInt: number;
  rimOffset: Vec3;
  fillColor: string;
  fillInt: number;
  envInt: number;
}

const MOOD_CONFIGS: Record<FilmicMood, MoodConfig> = {
  filmic_daylight: {
    bg: "#6ea2d6",
    fog: "#8eb6dc",
    fogDensity: 0.0085,
    skyZenith: "#224e92",
    skyMid: "#5b92cf",
    skyHorizon: "#f2cfb0",
    showStars: false,
    moteColor: "#ffecc2",
    exposure: 1.00,
    hemiSky: "#a6d0f8",
    hemiGround: "#1c2432",
    hemiInt: 0.28,
    keyColor: "#ffe4be",
    keyInt: 3.75,
    keyOffset: [16, 20, 14],
    rimColor: "#78beff",
    rimInt: 2.25,
    rimOffset: [-12, 10, -14],
    fillColor: "#88b0e8",
    fillInt: 0.22,
    envInt: 0.20,
  },
  filmic_twilight: {
    bg: "#0e1629",
    fog: "#16223d",
    fogDensity: 0.024,
    skyZenith: "#060a18",
    skyMid: "#152348",
    skyHorizon: "#5c4264",
    showStars: true,
    moteColor: "#8cc2ff",
    exposure: 1.04,
    hemiSky: "#5270b0",
    hemiGround: "#101322",
    hemiInt: 0.34,
    keyColor: "#ffbe76",
    keyInt: 2.75,
    keyOffset: [14, 13, 12],
    rimColor: "#58b0ff",
    rimInt: 2.35,
    rimOffset: [-9, 8, -11],
    fillColor: "#6e8cd6",
    fillInt: 0.28,
    envInt: 0.24,
  },
  filmic_dusk: {
    bg: "#201324",
    fog: "#311e36",
    fogDensity: 0.021,
    skyZenith: "#0e0c22",
    skyMid: "#3b1f42",
    skyHorizon: "#e26e44",
    showStars: true,
    moteColor: "#ffc478",
    exposure: 1.04,
    hemiSky: "#d88052",
    hemiGround: "#1a1224",
    hemiInt: 0.34,
    keyColor: "#ff9d54",
    keyInt: 2.85,
    keyOffset: [16, 10, 11],
    rimColor: "#5cb4ff",
    rimInt: 2.25,
    rimOffset: [-10, 8, -11],
    fillColor: "#a474c8",
    fillInt: 0.32,
    envInt: 0.26,
  },
  filmic_dark_academia: {
    bg: "#070b16",
    fog: "#0f172b",
    fogDensity: 0.027,
    skyZenith: "#04060e",
    skyMid: "#0e162c",
    skyHorizon: "#321c44",
    showStars: true,
    moteColor: "#c6a4ff",
    exposure: 1.04,
    hemiSky: "#3c548a",
    hemiGround: "#0c0f1c",
    hemiInt: 0.28,
    keyColor: "#ffc684",
    keyInt: 2.45,
    keyOffset: [10, 12, 10],
    rimColor: "#48a6ff",
    rimInt: 2.45,
    rimOffset: [-8, 7, -10],
    fillColor: "#607cb8",
    fillInt: 0.24,
    envInt: 0.22,
  },
  filmic_eclipse: {
    bg: "#010207",
    fog: "#050712",
    fogDensity: 0.018,
    skyZenith: "#010104",
    skyMid: "#040612",
    skyHorizon: "#1c0a18",
    showStars: true,
    moteColor: "#ff667e",
    exposure: 1.06,
    hemiSky: "#344a72",
    hemiGround: "#06060c",
    hemiInt: 0.20,
    keyColor: "#dcebff",
    keyInt: 2.65,
    keyOffset: [10, 14, 10],
    rimColor: "#ff3c5c",
    rimInt: 3.45,
    rimOffset: [-8, 8, -10],
    fillColor: "#486296",
    fillInt: 0.18,
    envInt: 0.16,
  },
};

function applyMaterialDesaturate(root: THREE.Object3D, desaturate: boolean): void {
  root.traverse((obj) => {
    if (!(obj as THREE.Mesh).isMesh) return;
    const mesh = obj as THREE.Mesh;
    const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    for (const mat of mats) {
      if (!mat || !("color" in mat)) continue;
      const std = mat as THREE.MeshStandardMaterial;
      if (std.name && std.name.includes("FaceCanvasMat")) continue;
      if (!std.userData.__origColor) {
        std.userData.__origColor = std.color.clone();
      }
      const orig = std.userData.__origColor as THREE.Color;
      if (desaturate) {
        // Deep moody slate-charcoal monochrome so vivid hero + Crimson-Black Aura POP dramatically!
        const lum = orig.r * 0.299 + orig.g * 0.587 + orig.b * 0.114;
        std.color.setRGB(lum * 0.72, lum * 0.76, lum * 0.84);
      } else {
        std.color.copy(orig);
      }
    }
  });
}

// Cached soft radial CanvasTextures for ground contact shadows & atmospheric dust motes
let _contactShadowTex: THREE.CanvasTexture | null = null;
function getContactShadowTexture(): THREE.CanvasTexture {
  if (_contactShadowTex) return _contactShadowTex;
  const c = document.createElement("canvas");
  c.width = 128;
  c.height = 128;
  const ctx = c.getContext("2d")!;
  const g = ctx.createRadialGradient(64, 64, 8, 64, 64, 60);
  g.addColorStop(0, "rgba(8, 10, 22, 0.56)");
  g.addColorStop(0.55, "rgba(8, 10, 22, 0.24)");
  g.addColorStop(1, "rgba(8, 10, 22, 0.0)");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 128, 128);
  _contactShadowTex = new THREE.CanvasTexture(c);
  return _contactShadowTex;
}

let _moteTex: THREE.CanvasTexture | null = null;
function getMoteTexture(): THREE.CanvasTexture {
  if (_moteTex) return _moteTex;
  const c = document.createElement("canvas");
  c.width = 64;
  c.height = 64;
  const ctx = c.getContext("2d")!;
  const g = ctx.createRadialGradient(32, 32, 2, 32, 32, 30);
  g.addColorStop(0, "rgba(255, 255, 255, 1.0)");
  g.addColorStop(0.35, "rgba(255, 255, 255, 0.55)");
  g.addColorStop(1, "rgba(255, 255, 255, 0.0)");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 64, 64);
  _moteTex = new THREE.CanvasTexture(c);
  return _moteTex;
}

const AtmosphericSkyDome: React.FC<{ mood: FilmicMood; centerThree: Vec3 }> = ({ mood, centerThree }) => {
  const cfg = MOOD_CONFIGS[mood];
  const mat = useMemo(() => {
    return new THREE.ShaderMaterial({
      side: THREE.BackSide,
      depthWrite: false,
      fog: false,
      uniforms: {
        uZenith: { value: new THREE.Color(cfg.skyZenith) },
        uMid: { value: new THREE.Color(cfg.skyMid) },
        uHorizon: { value: new THREE.Color(cfg.skyHorizon) },
        uStars: { value: cfg.showStars ? 1.0 : 0.0 },
      },
      vertexShader: `
        varying vec3 vDir;
        void main() {
          vDir = normalize(position);
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }
      `,
      fragmentShader: `
        uniform vec3 uZenith;
        uniform vec3 uMid;
        uniform vec3 uHorizon;
        uniform float uStars;
        varying vec3 vDir;
        float hash(vec3 p) {
          p = fract(p * 0.3183099 + vec3(0.1, 0.2, 0.3));
          p *= 17.0;
          return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
        }
        void main() {
          float h = clamp(vDir.y, 0.0, 1.0);
          vec3 col = mix(uHorizon, uMid, smoothstep(0.0, 0.28, h));
          col = mix(col, uZenith, smoothstep(0.22, 0.82, h));
          if (uStars > 0.5 && h > 0.14) {
            vec3 cell = floor(vDir * 140.0);
            float n = hash(cell);
            if (n > 0.9945) {
              float tw = smoothstep(0.9945, 0.9995, n) * smoothstep(0.14, 0.45, h);
              col += vec3(0.88, 0.94, 1.0) * tw * 0.85;
            }
          }
          gl_FragColor = vec4(col, 1.0);
        }
      `,
    });
  }, [cfg.skyZenith, cfg.skyMid, cfg.skyHorizon, cfg.showStars]);

  useEffect(() => () => mat.dispose(), [mat]);

  return (
    <mesh position={centerThree} material={mat}>
      <sphereGeometry args={[165, 24, 16]} />
    </mesh>
  );
};

const AtmosphericMotes3D: React.FC<{ focusBL: Vec3; mood: FilmicMood; t: number }> = ({
  focusBL,
  mood,
  t,
}) => {
  const cfg = MOOD_CONFIGS[mood];
  const f = blToThree(focusBL);
  const count = 72;

  const { geom, seeds } = useMemo(() => {
    const g = new THREE.BufferGeometry();
    const pos = new Float32Array(count * 3);
    const sd: { bx: number; by: number; bz: number; sp: number; ph: number }[] = [];
    for (let i = 0; i < count; i++) {
      // Deterministic golden-ratio spread around focus
      const a = i * 2.3999632;
      const rad = 0.8 + ((i * 37) % 100) / 100 * 8.5;
      const bx = Math.cos(a) * rad;
      const bz = Math.sin(a) * rad;
      const by = 0.45 + ((i * 53) % 100) / 100 * 5.2;
      sd.push({ bx, by, bz, sp: 0.45 + (i % 7) * 0.12, ph: i * 1.13 });
      pos[i * 3] = bx;
      pos[i * 3 + 1] = by;
      pos[i * 3 + 2] = bz;
    }
    g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    return { geom: g, seeds: sd };
  }, []);

  // Deterministic drift at time t
  const attr = geom.getAttribute("position") as THREE.BufferAttribute;
  for (let i = 0; i < count; i++) {
    const s = seeds[i];
    attr.setXYZ(
      i,
      f[0] + s.bx + Math.sin(t * s.sp + s.ph) * 0.35,
      Math.max(0.2, s.by + Math.cos(t * s.sp * 0.8 + s.ph) * 0.28),
      f[2] + s.bz + Math.cos(t * s.sp * 0.6 + s.ph) * 0.35
    );
  }
  attr.needsUpdate = true;

  const tex = useMemo(() => getMoteTexture(), []);
  return (
    <points geometry={geom}>
      <pointsMaterial
        map={tex}
        color={cfg.moteColor}
        size={0.14}
        transparent
        opacity={0.52}
        depthWrite={false}
        blending={THREE.AdditiveBlending}
        sizeAttenuation
      />
    </points>
  );
};

const FilmicLighting: React.FC<{ mood: FilmicMood; focusBL: Vec3; fogDensityOverride?: number }> = ({
  mood,
  focusBL,
  fogDensityOverride,
}) => {
  const { gl, scene } = useThree();
  const cfg = MOOD_CONFIGS[mood];
  const f = blToThree(focusBL);
  const keyRef = useRef<THREE.DirectionalLight>(null);
  const keyTarget = useMemo(() => new THREE.Object3D(), []);

  useEffect(() => {
    gl.toneMapping = THREE.AgXToneMapping;
    gl.toneMappingExposure = cfg.exposure;
    scene.background = new THREE.Color(cfg.bg);
    scene.fog = new THREE.FogExp2(cfg.fog, fogDensityOverride ?? cfg.fogDensity);
  }, [gl, scene, cfg, fogDensityOverride]);

  useEffect(() => {
    keyTarget.position.set(f[0], f[1], f[2]);
    keyTarget.updateMatrixWorld();
    if (keyRef.current) {
      keyRef.current.target = keyTarget;
      keyRef.current.shadow.camera.updateProjectionMatrix();
    }
  }, [f, keyTarget]);

  return (
    <>
      <primitive object={keyTarget} />
      <AtmosphericSkyDome mood={mood} centerThree={f} />
      {/* 100% Offline, Zero-Suspense Studio IBL using procedural Lightformers */}
      <Environment resolution={128} frames={1} environmentIntensity={cfg.envInt}>
        <Lightformer
          form="ring"
          intensity={1.6}
          color={cfg.hemiSky}
          scale={[18, 18, 1]}
          position={[0, 12, 0]}
          rotation={[Math.PI / 2, 0, 0]}
        />
        <Lightformer
          form="rect"
          intensity={2.2}
          color={cfg.keyColor}
          scale={[10, 6, 1]}
          position={[12, 8, 10]}
          target={[0, 0, 0]}
        />
        <Lightformer
          form="rect"
          intensity={1.8}
          color={cfg.rimColor}
          scale={[10, 5, 1]}
          position={[-10, 6, -12]}
          target={[0, 0, 0]}
        />
        <Lightformer
          form="rect"
          intensity={0.5}
          color={cfg.hemiGround}
          scale={[24, 24, 1]}
          position={[0, -6, 0]}
          rotation={[-Math.PI / 2, 0, 0]}
        />
      </Environment>
      <hemisphereLight args={[cfg.hemiSky, cfg.hemiGround, cfg.hemiInt]} />
      <directionalLight
        ref={keyRef}
        position={[f[0] + cfg.keyOffset[0], f[1] + cfg.keyOffset[1], f[2] + cfg.keyOffset[2]]}
        color={cfg.keyColor}
        intensity={cfg.keyInt}
        castShadow
        shadow-mapSize={[2048, 2048]}
        shadow-radius={4}
        shadow-bias={-0.0005}
        shadow-normalBias={0.032}
        shadow-camera-left={-13}
        shadow-camera-right={13}
        shadow-camera-top={13}
        shadow-camera-bottom={-13}
        shadow-camera-near={1}
        shadow-camera-far={70}
      />
      <directionalLight
        position={[f[0] + cfg.rimOffset[0], f[1] + cfg.rimOffset[1], f[2] + cfg.rimOffset[2]]}
        color={cfg.rimColor}
        intensity={cfg.rimInt}
      />
      <directionalLight
        position={[f[0] - cfg.keyOffset[0] * 0.5, f[1] + 6, f[2] + 8]}
        color={cfg.fillColor}
        intensity={cfg.fillInt}
      />
      {/* Warm cinema practical accent near hero for gentle skin/glasses pop */}
      {mood !== "filmic_daylight" && (
        <pointLight
          position={[f[0] + 2.2, f[1] + 2.4, f[2] + 2.8]}
          color={cfg.keyColor}
          intensity={2.0}
          distance={9.0}
          decay={2}
        />
      )}
    </>
  );
};

// ---------------------------------------------------------------------------
// 2. Draco-Compressed HCMUE Zone Stage Loader
// ---------------------------------------------------------------------------
const ZoneStage: React.FC<{ zoneGlb: string; desaturate?: boolean }> = ({ zoneGlb, desaturate = false }) => {
  const gltf = useGLTF(staticFile(`three_studio/stages/${zoneGlb}.glb`), DRACO_PATH);
  useMemo(() => {
    if ((gltf.scene.userData as Record<string, unknown>).__v3Patched) return;
    (gltf.scene.userData as Record<string, unknown>).__v3Patched = true;
    const box = new THREE.Box3();
    const size = new THREE.Vector3();
    gltf.scene.traverse((obj) => {
      if ((obj as THREE.Mesh).isMesh) {
        const mesh = obj as THREE.Mesh;
        box.setFromObject(mesh);
        box.getSize(size);
        const nm = mesh.name.toLowerCase();
        const isFlatGround =
          size.y < 0.22 ||
          nm.includes("floor") ||
          nm.includes("ground") ||
          nm.includes("asphalt") ||
          nm.includes("road") ||
          nm.includes("line") ||
          nm.includes("court") ||
          nm.includes("slab") ||
          nm.includes("terrain") ||
          nm.includes("sidewalk");
        // Physically separate coplanar court/road overlays to eliminate 100% of Z-fighting!
        if (nm.includes("white_lines") || nm.includes("stall_lines") || nm.includes("lane_lines")) {
          mesh.position.y += 0.014;
        } else if (nm.includes("blue_court") || nm.includes("courtyard") || nm.includes("patio")) {
          mesh.position.y += 0.006;
        }
        mesh.receiveShadow = true;
        mesh.castShadow = !isFlatGround;
        const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
        for (const mat of mats) {
          if (mat && "roughness" in mat) {
            const std = mat as THREE.MeshStandardMaterial;
            const mnm = (std.name || "").toLowerCase();
            // Ground overly bright white campus albedos (Studio V2 Rule: linear <= 0.78!)
            if (mnm.includes("white") || mnm.includes("cream") || mnm.includes("marble")) {
              std.color.multiplyScalar(0.76);
              std.roughness = Math.max(std.roughness, 0.72);
            }
            if (mnm.includes("court_line") || nm.includes("line") || nm.includes("hoop")) {
              std.polygonOffset = true;
              std.polygonOffsetFactor = -2;
              std.polygonOffsetUnits = -2;
            }
          }
        }
      }
    });
  }, [gltf.scene]);
  applyMaterialDesaturate(gltf.scene, desaturate);
  return <primitive object={gltf.scene} />;
};

// ---------------------------------------------------------------------------
// 3. Rigged R15 Vinyl-Pixar Actor + 4-Layer CanvasTexture Face + Look-At Gaze
// ---------------------------------------------------------------------------
interface R15ActorProps {
  spec: ActorSpec;
  shotTimeS: number;
  shotDurS: number;
  shotProgressU: number;
  frame: number;
  visemes?: Record<string, Record<string, string>>;
  worldDesaturate?: boolean;
}

const R15Actor: React.FC<R15ActorProps> = ({
  spec,
  shotTimeS,
  shotDurS,
  shotProgressU,
  frame,
  visemes,
  worldDesaturate = false,
}) => {
  const isCat = spec.preset === "milo";
  const castGltf = useGLTF(staticFile(`three_studio/cast/${spec.preset}.glb`), DRACO_PATH);
  const animGltf = useGLTF(
    staticFile(isCat ? "three_studio/actions_cat_v3.glb" : "three_studio/actions_humanoid_v3.glb"),
    DRACO_PATH
  );
  const hatGltf = useGLTF(
    staticFile(`three_studio/props/${spec.party_hat || "party_hat_blue"}.glb`),
    DRACO_PATH
  );
  const heldGltf = useGLTF(
    staticFile(`three_studio/props/${spec.held_prop?.glb || "red_grading_pen"}.glb`),
    DRACO_PATH
  );

  // Clone skeleton cleanly so multiple actors never share bone transforms!
  const cloned = useMemo(() => {
    const root = SkeletonUtils.clone(castGltf.scene);
    root.traverse((o) => {
      if ((o as THREE.Mesh).isMesh) {
        const m = o as THREE.Mesh;
        m.castShadow = true;
        m.receiveShadow = true;
        // Clone materials per actor instance so FaceCanvasMat is unique per character!
        if (Array.isArray(m.material)) {
          m.material = m.material.map((mat) => mat.clone());
        } else if (m.material) {
          m.material = m.material.clone();
        }
      }
    });
    return root;
  }, [castGltf.scene]);

  const hatClone = useMemo(() => {
    const h = hatGltf.scene.clone(true);
    h.traverse((o) => {
      if ((o as THREE.Mesh).isMesh) {
        o.castShadow = true;
      }
    });
    return h;
  }, [hatGltf.scene]);

  const heldClone = useMemo(() => {
    const h = heldGltf.scene.clone(true);
    h.traverse((o) => {
      if ((o as THREE.Mesh).isMesh) {
        o.castShadow = true;
      }
    });
    return h;
  }, [heldGltf.scene]);

  const faceRig = useMemo(() => (isCat ? null : createFaceCanvasTexture()), [isCat]);

  // Bind FaceCanvasMat to our live 4-Layer CanvasTexture once
  useEffect(() => {
    if (!faceRig) return;
    cloned.traverse((o) => {
      if ((o as THREE.Mesh).isMesh) {
        const m = o as THREE.Mesh;
        const mats = Array.isArray(m.material) ? m.material : [m.material];
        for (const mat of mats) {
          if (mat && mat.name.includes("FaceCanvasMat")) {
            const std = mat as THREE.MeshStandardMaterial;
            std.map = faceRig.texture;
            std.transparent = true;
            std.alphaTest = 0.04;
            std.depthWrite = false;
            std.needsUpdate = true;
          }
        }
      }
    });
  }, [cloned, faceRig]);

  // Attach/detach party hat cleanly on Head bone
  useEffect(() => {
    const headBone = cloned.getObjectByName("Head");
    if (!headBone) return;
    if (spec.party_hat) {
      if (hatClone.parent !== headBone) {
        headBone.add(hatClone);
      }
      if (isCat) {
        // Sit mini gold party hat cleanly on top of Milo's crown between his ears!
        hatClone.position.set(0, 0.16, 0.04);
        hatClone.rotation.set(0.65, 0, 0);
      } else if (spec.party_hat === "knit_beanie") {
        // Hug Leo's wavy hair crown snugly without covering eyes or round gold glasses!
        hatClone.position.set(0, 0.255, -0.015);
        hatClone.rotation.set(-0.14, 0, 0);
      } else if (spec.party_hat === "gold_crown") {
        hatClone.position.set(0, 0.29, 0.0);
        hatClone.rotation.set(-0.08, 0, 0);
      } else {
        hatClone.position.set(0, 0.34, 0);
        hatClone.rotation.set(0, 0, 0);
      }
      hatClone.visible = true;
    } else {
      hatClone.visible = false;
    }
    return () => {
      if (hatClone.parent === headBone) headBone.remove(hatClone);
    };
  }, [cloned, hatClone, spec.party_hat, isCat]);

  // Attach/detach held hand prop (magnifying glass, ruler, red grading pen, textbook!)
  useEffect(() => {
    if (isCat) return;
    const handName = spec.held_prop?.hand === "L" ? "Hand.L" : "Hand.R";
    const handBone = cloned.getObjectByName(handName);
    if (!handBone) return;
    if (spec.held_prop) {
      if (heldClone.parent !== handBone) {
        handBone.add(heldClone);
      }
      const off = spec.held_prop.offset || [0, 0.06, 0.02];
      const rot = spec.held_prop.rot_deg || [0, 0, 0];
      const sc = spec.held_prop.scale ?? 1.0;
      heldClone.position.set(off[0], off[1], off[2]);
      heldClone.rotation.set(
        (rot[0] * Math.PI) / 180,
        (rot[1] * Math.PI) / 180,
        (rot[2] * Math.PI) / 180
      );
      heldClone.scale.set(sc, sc, sc);
      heldClone.visible = true;
    } else {
      heldClone.visible = false;
    }
    return () => {
      if (heldClone.parent === handBone) handBone.remove(heldClone);
    };
  }, [cloned, heldClone, spec.held_prop, isCat]);

  const mixer = useMemo(() => new THREE.AnimationMixer(cloned), [cloned]);

  // Compute actor world position & deterministic animation + Look-At Gaze + 4-Layer Face on EVERY frame!
  const curPosBL = spec.end_pos_bl ? lerp3(spec.pos_bl, spec.end_pos_bl, shotProgressU) : spec.pos_bl;
  const posThree = blToThree(curPosBL);
  const rotYRad = blRotZToThreeYRad(spec.rot_z_deg);

  // 1. Deterministic AnimationClip Evaluation (`0.000ms` drift across any frame!)
  const clip = useMemo(() => {
    const clips = animGltf.animations || [];
    return (
      clips.find((c) => c.name === spec.action) ||
      clips.find((c) => c.name.includes(spec.action)) ||
      clips[0] ||
      null
    );
  }, [animGltf.animations, spec.action]);

  let lookX = 0;
  let lookY = 0;

  if (clip) {
    mixer.stopAllAction();
    const act = mixer.clipAction(clip);
    act.reset();
    act.play();
    // ANTI-MOONWALK & ZERO-SKATING VELOCITY SYNC:
    // For walk/sprint with `end_pos_bl`, lock animation playback speed to exact world ground speed
    // (`walk = 0.96 m/cycle`, `sprint = 1.36 m/cycle`) so planted feet stay glued to the pavement!
    let speed = spec.action_speed ?? 1.0;
    if (
      spec.end_pos_bl &&
      (spec.action === "act_walk_natural" ||
        spec.action === "act_pocket_cool_walk" ||
        spec.action === "act_sprint_urgent")
    ) {
      const distM = Math.hypot(
        spec.end_pos_bl[0] - spec.pos_bl[0],
        spec.end_pos_bl[1] - spec.pos_bl[1]
      );
      const metersPerCycle =
        spec.action === "act_sprint_urgent"
          ? 1.36
          : spec.action === "act_pocket_cool_walk"
            ? 0.88
            : 0.96;
      const worldSpeedMps = distM / Math.max(0.1, shotDurS);
      if (distM > 0.15) {
        // Exact cycles/sec * clip.duration -> zero foot sliding!
        speed = Math.max(0.45, Math.min(2.2, (worldSpeedMps / metersPerCycle) * clip.duration));
      }
    }
    const phaseOff = spec.phase_offset_s ?? 0.0;
    const rawT = Math.max(0, (shotTimeS + phaseOff) * speed);
    const shouldLoop = spec.action_loop ?? !ONE_SHOT_CLIPS.has(spec.action);
    const evalT = !shouldLoop
      ? Math.min(clip.duration - 0.001, rawT)
      : rawT % Math.max(0.01, clip.duration);
    mixer.setTime(evalT);
  }

  // Resolve 30fps Audio Lip-Sync Viseme (checks speaking_role, actor.id, and preset!)
  const fs = spec.face || {};
  const speakingKey = fs.speaking_role;
  const activeViseme =
    (speakingKey && visemes?.[speakingKey]?.[String(frame)]) ||
    (speakingKey && visemes?.[spec.id]?.[String(frame)]) ||
    undefined;
  const isSpeakingNow = Boolean(activeViseme && activeViseme !== "closed");

  // 2. Anatomical Head/Neck/Eye Look-At Gaze (`Neck 35% + Head 65% + EyeLook`) + Speaking Micro-Nods!
  if (!isCat && spec.look_at_bl) {
    const headWorldBL: Vec3 = [curPosBL[0], curPosBL[1], curPosBL[2] + 1.48];
    const dx = spec.look_at_bl[0] - headWorldBL[0];
    const dy = spec.look_at_bl[1] - headWorldBL[1];
    const dz = spec.look_at_bl[2] - headWorldBL[2];
    const horiz = Math.hypot(dx, dy);
    if (horiz > 0.01) {
      const targetYaw = (Math.atan2(dx, -dy) * 180) / Math.PI;
      const relYaw = ((((targetYaw - spec.rot_z_deg + 180) % 360) + 360) % 360) - 180;
      const relPitch = (Math.atan2(dz, horiz) * 180) / Math.PI;
      const headYaw = Math.max(-52, Math.min(52, relYaw * 0.85));
      const headPitch = Math.max(-26, Math.min(26, relPitch * 0.85));

      const neckBone = cloned.getObjectByName("Neck");
      const headBone = cloned.getObjectByName("Head");
      const speakNod = isSpeakingNow ? Math.sin(frame * 0.36) * 0.032 : 0;
      const speakTilt = isSpeakingNow ? Math.cos(frame * 0.24) * 0.022 : 0;
      // In Three.js Y-up (front = +Z): +rotY turns left (+X), -rotX pitches nose UP!
      if (neckBone) {
        neckBone.rotation.x += (-headPitch * 0.35 * Math.PI) / 180 + speakNod * 0.35;
        neckBone.rotation.y += (headYaw * 0.35 * Math.PI) / 180;
      }
      if (headBone) {
        headBone.rotation.x += (-headPitch * 0.65 * Math.PI) / 180 + speakNod * 0.65;
        headBone.rotation.y += (headYaw * 0.65 * Math.PI) / 180;
        headBone.rotation.z += speakTilt;
      }
      lookX = Math.max(-1, Math.min(1, (relYaw - headYaw) / 28));
      lookY = Math.max(-1, Math.min(1, (relPitch - headPitch) / 22));
    }
  }

  // 3. Update 4-Layer CanvasTexture Face Rig (30fps WAV Lip-Sync Visemes + Automatic Blink + Pupils!)
  if (faceRig) {
    const baseLid = fs.lid || "open";
    const lid = naturalBlinkLid(frame, SEED_OFFSETS[spec.preset] || 11, baseLid);
    let mouth = fs.mouth || "closed";
    if (activeViseme && activeViseme !== "closed") {
      mouth = activeViseme as typeof mouth;
    }
    drawFaceCanvas(faceRig.ctx, 512, {
      eyePalette: EYE_PALETTES[spec.preset] || "teal",
      pupilVariant: fs.pupil || "normal",
      lookX,
      lookY,
      lid,
      brow: fs.brow || "neutral",
      mouth,
      fx: fs.fx || "none",
      fxStrength: fs.fx_strength ?? 0,
    });
    faceRig.texture.needsUpdate = true;
  }

  // Selective-Color Time-Freeze: non-hero actors turn stone monochrome while hero stays vivid!
  const shouldDesatActor = worldDesaturate && !(spec.keep_color ?? spec.preset === "leo");
  applyMaterialDesaturate(cloned, shouldDesatActor);

  const contactTex = useMemo(() => getContactShadowTexture(), []);

  return (
    <group position={posThree} rotation={[0, rotYRad, 0]}>
      <primitive object={cloned} />
      {/* Soft grounded ambient contact shadow directly beneath feet */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.018, 0]}>
        <circleGeometry args={[isCat ? 0.24 : 0.44, 24]} />
        <meshBasicMaterial map={contactTex} transparent depthWrite={false} opacity={0.85} />
      </mesh>
    </group>
  );
};

// ---------------------------------------------------------------------------
// 4. Props, Glowing Party String Lights, Disco Rig & Stylized 3D VFX Popups
// ---------------------------------------------------------------------------
const PropInstance: React.FC<{ prop: PropSpec; shotProgressU: number; t: number }> = ({
  prop,
  shotProgressU,
  t,
}) => {
  const gltf = useGLTF(staticFile(`three_studio/props/${prop.glb}.glb`), DRACO_PATH);
  const cloned = useMemo(() => {
    const c = gltf.scene.clone(true);
    c.traverse((o) => {
      if ((o as THREE.Mesh).isMesh) {
        o.castShadow = true;
        o.receiveShadow = true;
      }
    });
    return c;
  }, [gltf.scene]);

  const baseBL = prop.end_pos_bl ? lerp3(prop.pos_bl, prop.end_pos_bl, shotProgressU) : prop.pos_bl;
  const bounceZ = prop.bounce_amp
    ? prop.bounce_amp * Math.abs(Math.sin(t * (prop.bounce_hz || 4.0) * Math.PI))
    : 0;
  const p3 = blToThree([baseBL[0], baseBL[1], baseBL[2] + bounceZ]);
  const r = prop.rot_deg || [0, 0, 0];
  const sc = prop.scale ?? 1.0;

  return (
    <primitive
      object={cloned}
      position={p3}
      rotation={[(r[0] * Math.PI) / 180, (r[2] * Math.PI) / 180, (-r[1] * Math.PI) / 180]}
      scale={[sc, sc, sc]}
    />
  );
};

const StringLights3D: React.FC<{ spec: StringLightSpec }> = ({ spec }) => {
  const a = blVec(spec.start_bl);
  const b = blVec(spec.end_bl);
  const count = spec.count ?? 11;
  const sag = spec.sag ?? 0.55;
  const palette = spec.colors || ["#ffdd55", "#ff5268", "#48dcff", "#66ff94"];

  const bulbs = useMemo(() => {
    const out: { pos: Vec3; color: string }[] = [];
    for (let i = 0; i < count; i++) {
      const u = i / Math.max(1, count - 1);
      const p = new THREE.Vector3().lerpVectors(a, b, u);
      p.y -= 4 * sag * u * (1 - u);
      out.push({ pos: [p.x, p.y, p.z], color: palette[i % palette.length] });
    }
    return out;
  }, [a, b, count, sag, palette]);

  const mid = new THREE.Vector3().lerpVectors(a, b, 0.5);
  mid.y -= sag + 0.4;

  return (
    <group>
      {bulbs.map((bItem, i) => (
        <mesh key={i} position={bItem.pos}>
          <sphereGeometry args={[0.095, 10, 8]} />
          <meshStandardMaterial
            color={bItem.color}
            emissive={bItem.color}
            emissiveIntensity={3.2}
            toneMapped={false}
          />
        </mesh>
      ))}
      <pointLight position={[mid.x, mid.y, mid.z]} color="#ffdf9e" intensity={6.5} distance={11} decay={2} />
    </group>
  );
};

const ProjectorScreenSlide3D: React.FC<{ slide: ScreenSlideSpec }> = ({ slide }) => {
  const tex = useTexture(staticFile(`three_studio/slides/${slide.png}`));
  useMemo(() => {
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = 4;
  }, [tex]);
  const p = blToThree(slide.pos_bl);
  const [w, h] = slide.size || [4.18, 2.35];
  const rotY = blRotZToThreeYRad(slide.rot_z_deg ?? 0);
  return (
    <group position={p} rotation={[0, rotY, 0]}>
      <mesh>
        <planeGeometry args={[w, h]} />
        <meshStandardMaterial
          map={tex}
          emissiveMap={tex}
          emissive="#ffffff"
          emissiveIntensity={0.82}
          roughness={0.35}
          metalness={0.0}
        />
      </mesh>
      {/* Gentle projector bounce glow illuminating the front rows */}
      <pointLight position={[0, -0.2, 2.2]} color="#dce8ff" intensity={3.2} distance={8.5} decay={2} />
    </group>
  );
};

const PartyBalloons3D: React.FC<{ balloons: BalloonSpec[]; t: number }> = ({ balloons, t }) => {
  const palette = ["#ff5c8a", "#48dcff", "#ffd447", "#7cf08f", "#c07cff", "#ff844b"];
  return (
    <group>
      {balloons.map((b, i) => {
        const ph = b.bob_phase ?? i * 1.17;
        const bob = Math.sin(t * 2.1 + ph) * 0.14;
        const sway = Math.cos(t * 1.4 + ph) * 0.08;
        const p = blToThree([b.pos_bl[0] + sway, b.pos_bl[1], b.pos_bl[2] + bob]);
        const col = b.color || palette[i % palette.length];
        const sc = b.scale ?? 1.0;
        return (
          <group key={i} position={p} scale={[sc, sc, sc]}>
            <mesh scale={[0.88, 1.08, 0.88]} castShadow>
              <sphereGeometry args={[0.24, 18, 14]} />
              <meshPhysicalMaterial color={col} roughness={0.2} metalness={0.05} clearcoat={0.85} clearcoatRoughness={0.12} />
            </mesh>
            <mesh position={[0, -0.27, 0]}>
              <coneGeometry args={[0.032, 0.055, 8]} />
              <meshStandardMaterial color={col} roughness={0.3} />
            </mesh>
            <mesh position={[0, -0.78, 0]}>
              <cylinderGeometry args={[0.005, 0.005, 1.0, 5]} />
              <meshBasicMaterial color="#d8dce8" transparent opacity={0.55} />
            </mesh>
          </group>
        );
      })}
    </group>
  );
};

const DiscoPartyRig3D: React.FC<{ posBL: Vec3; t: number }> = ({ posBL, t }) => {
  const p = blToThree(posBL);
  const ang = t * 3.0;
  const beamColors = ["#ff38a8", "#28e2ff", "#ffde38"];
  const beamMats = useMemo(() => {
    return beamColors.map(
      (col) =>
        new THREE.ShaderMaterial({
          transparent: true,
          depthWrite: false,
          side: THREE.DoubleSide,
          blending: THREE.AdditiveBlending,
          uniforms: { uColor: { value: new THREE.Color(col) } },
          vertexShader: `
            varying vec2 vUv;
            varying vec3 vNormalView;
            varying vec3 vViewDir;
            void main() {
              vUv = uv;
              vec4 mvPos = modelViewMatrix * vec4(position, 1.0);
              vNormalView = normalize(normalMatrix * normal);
              vViewDir = normalize(-mvPos.xyz);
              gl_Position = projectionMatrix * mvPos;
            }
          `,
          fragmentShader: `
            uniform vec3 uColor;
            varying vec2 vUv;
            varying vec3 vNormalView;
            varying vec3 vViewDir;
            void main() {
              float ndv = clamp(abs(dot(normalize(vNormalView), normalize(vViewDir))), 0.0001, 1.0);
              float edgeSoft = pow(ndv, 1.65);
              float vertFade = smoothstep(0.0, 0.42, vUv.y) * smoothstep(1.0, 0.72, vUv.y);
              float alpha = edgeSoft * vertFade * 0.22;
              gl_FragColor = vec4(uColor, alpha);
            }
          `,
        })
    );
  }, []);
  useEffect(() => () => beamMats.forEach((m) => m.dispose()), [beamMats]);

  return (
    <group position={p}>
      <mesh rotation={[0, ang, 0]}>
        <icosahedronGeometry args={[0.26, 1]} />
        <meshStandardMaterial color="#e6eeff" metalness={0.95} roughness={0.08} emissive="#90c2ff" emissiveIntensity={0.55} />
      </mesh>
      {/* Silky Fresnel-Feathered Volumetric Disco Light Beams */}
      {beamMats.map((mat, idx) => {
        const a = ang + idx * 2.094;
        return (
          <group key={idx} rotation={[0, a, 0]}>
            <group rotation={[0.42, 0, 0]} position={[0, -0.1, 0]}>
              <mesh position={[0, -1.9, 0]} material={mat}>
                <coneGeometry args={[1.22, 3.8, 24, 1, true]} />
              </mesh>
            </group>
          </group>
        );
      })}
      <pointLight position={[Math.cos(ang) * 1.4, -0.8, Math.sin(ang) * 1.4]} color="#ff38a8" intensity={7.5} distance={8.5} decay={2} />
      <pointLight position={[Math.cos(ang + 2.1) * 1.4, -0.8, Math.sin(ang + 2.1) * 1.4]} color="#28e2ff" intensity={7.5} distance={8.5} decay={2} />
      <pointLight position={[Math.cos(ang + 4.2) * 1.4, -0.8, Math.sin(ang + 4.2) * 1.4]} color="#ffde38" intensity={6.5} distance={8.5} decay={2} />
    </group>
  );
};

const ComicPopup3D: React.FC<{ vfx: VfxSpec; t: number }> = ({ vfx, t }) => {
  const { camera } = useThree();
  const tex = useTexture(staticFile(`three_studio/vfx_sprites/${vfx.kind}.png`));
  const glowTex = useMemo(() => getMoteTexture(), []);
  const dt = t - vfx.start_s;
  if (dt < 0 || dt > vfx.duration_s || !vfx.pos_bl) return null;
  const u = dt / Math.max(0.05, vfx.duration_s);
  const pop =
    u < 0.14
      ? lerp(0.08, 1.22, u / 0.14)
      : u < 0.26
        ? lerp(1.22, 1.0, (u - 0.14) / 0.12)
        : u > 0.80
          ? lerp(1.0, 0.04, (u - 0.80) / 0.20)
          : 1.0;
  const aspect = tex.image ? tex.image.height / Math.max(1, tex.image.width) : 0.5;
  const w = (vfx.scale ?? 0.92) * pop;
  const p = blToThree([vfx.pos_bl[0], vfx.pos_bl[1], vfx.pos_bl[2] + 0.18 * u]);
  const tiltZ = Math.sin(u * Math.PI * 2.5) * 0.07;

  return (
    <group position={p} quaternion={camera.quaternion}>
      {/* Silky soft radial glow halo (zero hard circle edge!) */}
      <mesh position={[0, 0, -0.02]}>
        <planeGeometry args={[w * 1.45, w * 1.45]} />
        <meshBasicMaterial
          map={glowTex}
          color={vfx.color || "#ffcf48"}
          transparent
          opacity={0.42 * (1 - u * 0.6)}
          blending={THREE.AdditiveBlending}
          depthTest={false}
          toneMapped={false}
        />
      </mesh>
      <mesh rotation={[0, 0, tiltZ]}>
        <planeGeometry args={[w, w * aspect]} />
        <meshBasicMaterial map={tex} transparent depthTest={false} toneMapped={false} />
      </mesh>
    </group>
  );
};

/**
 * Explosive 3D Velocity-Streaked Spark Burst + Expanding Additive Shockwave Ring!
 */
const SparkBurst3D: React.FC<{ vfx: VfxSpec; t: number }> = ({ vfx, t }) => {
  const { camera } = useThree();
  const sc = vfx.scale ?? 1.0;
  const primaryCol = vfx.color || "#ffdf5c";

  const sparks = useMemo(() => {
    const arr: { dx: number; dy: number; dz: number; spd: number; col: string }[] = [];
    const cols = [primaryCol, "#ffffff", "#48e2ff", "#ff844b"];
    for (let i = 0; i < 26; i++) {
      const a = i * 2.3999632;
      const elev = -0.35 + ((i * 29) % 100) / 100 * 1.25;
      const r = Math.cos(elev);
      arr.push({
        dx: Math.cos(a) * r,
        dy: Math.sin(elev),
        dz: Math.sin(a) * r,
        spd: (1.5 + ((i * 43) % 100) / 100 * 2.4) * sc,
        col: cols[i % cols.length],
      });
    }
    return arr;
  }, [primaryCol, sc]);

  const dt = t - vfx.start_s;
  if (dt < 0 || dt > vfx.duration_s || !vfx.pos_bl) return null;
  const u = clamp01(dt / Math.max(0.08, vfx.duration_s));
  const origin = blToThree(vfx.pos_bl);

  const fade = Math.pow(1 - u, 1.5);
  const ringR = lerp(0.18, 1.65 * sc, smoothstep(u));

  return (
    <group position={origin}>
      <mesh quaternion={camera.quaternion}>
        <ringGeometry args={[ringR * 0.86, ringR, 32]} />
        <meshBasicMaterial
          color={primaryCol}
          transparent
          opacity={0.75 * fade}
          blending={THREE.AdditiveBlending}
          depthWrite={false}
          side={THREE.DoubleSide}
          toneMapped={false}
        />
      </mesh>
      {sparks.map((s, idx) => {
        const px = s.dx * s.spd * u;
        const py = s.dy * s.spd * u - 1.35 * u * u;
        const pz = s.dz * s.spd * u;
        const sz = (0.042 + 0.025 * (idx % 3)) * fade * sc;
        return (
          <mesh key={idx} position={[px, py, pz]}>
            <octahedronGeometry args={[Math.max(0.005, sz), 0]} />
            <meshBasicMaterial
              color={s.col}
              transparent
              opacity={fade}
              blending={THREE.AdditiveBlending}
              depthWrite={false}
              toneMapped={false}
            />
          </mesh>
        );
      })}
    </group>
  );
};

/**
 * THEATRICAL ANIME SHOCKWAVE + PRISMATIC LIGHT-BENDING LENS + TAPERED PLASMA SLASH CRESCENTS
 * + 12 CRACKLING 3D LIGHTNING BOLTS (`slash_arc`)!
 * 100% NaN-proof custom GLSL shaders (`clamp(..., 0.0001, 1.0)`).
 */
const EnergyArc3D: React.FC<{ vfx: VfxSpec; t: number }> = ({ vfx, t }) => {
  const { camera } = useThree();
  const col = vfx.color || "#48e2ff";
  const secCol = vfx.secondary_color || "#ffd447";
  const sc = vfx.scale ?? 1.0;

  // Shader 1: Gravitational Light-Bending Prismatic Dispersion Shell (chromatic R/G/B rim split!)
  const lensMat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        blending: THREE.AdditiveBlending,
        uniforms: {
          uPrimary: { value: new THREE.Color(col) },
          uSecondary: { value: new THREE.Color(secCol) },
          uOpacity: { value: 0.9 },
          uTime: { value: 0.0 },
        },
        vertexShader: `
          varying vec3 vNormalView;
          varying vec3 vViewPos;
          varying vec3 vLocalPos;
          void main() {
            vLocalPos = position;
            vec4 mvPos = modelViewMatrix * vec4(position, 1.0);
            vViewPos = -mvPos.xyz;
            vNormalView = normalize(normalMatrix * normal);
            gl_Position = projectionMatrix * mvPos;
          }
        `,
        fragmentShader: `
          uniform vec3 uPrimary;
          uniform vec3 uSecondary;
          uniform float uOpacity;
          uniform float uTime;
          varying vec3 vNormalView;
          varying vec3 vViewPos;
          varying vec3 vLocalPos;
          void main() {
            float camDist = length(vViewPos);
            float camFade = smoothstep(0.6, 2.2, camDist);
            vec3 vDir = vViewPos / max(camDist, 0.001);
            vec3 nDir = normalize(vNormalView);
            float ndv = clamp(abs(dot(nDir, vDir)), 0.0, 1.0);
            float inv = clamp(1.0 - ndv, 0.0001, 1.0);
            // Prismatic chromatic dispersion bands simulating light bending through warped air!
            float rimWide = pow(inv, 1.45);
            float rimMid = pow(inv, 2.8);
            float rimHot = pow(inv, 5.2);
            float az = atan(vLocalPos.z, vLocalPos.x);
            float ripple = 0.78 + 0.22 * sin(az * 16.0 + vLocalPos.y * 18.0 - uTime * 18.0);
            vec3 prism = uPrimary * rimWide * 0.85 + uSecondary * rimMid * 1.15 + vec3(1.0, 0.98, 0.95) * rimHot * 1.65;
            float alpha = clamp((rimWide * 0.42 + rimMid * 0.65 + rimHot * 0.95) * ripple * camFade * uOpacity, 0.0, 1.0);
            gl_FragColor = vec4(prism, alpha);
          }
        `,
      }),
    [col, secCol]
  );

  // Shader 2: Razor-Tapered Turbulent Anime Plasma Slash Crescent Ribbon!
  const slashMat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        blending: THREE.AdditiveBlending,
        uniforms: {
          uColor: { value: new THREE.Color(col) },
          uEdge: { value: new THREE.Color(secCol) },
          uOpacity: { value: 0.95 },
          uTime: { value: 0.0 },
        },
        vertexShader: `
          varying vec2 vUv;
          void main() {
            vUv = uv;
            gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
          }
        `,
        fragmentShader: `
          uniform vec3 uColor;
          uniform vec3 uEdge;
          uniform float uOpacity;
          uniform float uTime;
          varying vec2 vUv;
          void main() {
            // Taper sharply to razor points at arc ends (vUv.x=0 & 1) and thin smoothly across width (vUv.y)
            float along = pow(clamp(sin(vUv.x * 3.14159265), 0.0001, 1.0), 1.45);
            float across = pow(clamp(sin(vUv.y * 3.14159265), 0.0001, 1.0), 1.85);
            float plasma = 0.72 + 0.28 * sin(vUv.x * 26.0 - uTime * 24.0 + vUv.y * 10.0);
            float core = pow(clamp(across, 0.0001, 1.0), 2.4);
            vec3 c = mix(uEdge, uColor, across) + vec3(1.0, 0.98, 0.94) * core * 0.95;
            gl_FragColor = vec4(c, along * across * plasma * uOpacity);
          }
        `,
      }),
    [col, secCol]
  );

  // Shader 3: Soft Anamorphic Diamond Starburst Lens Flare (ZERO hard rectangular edges!)
  const flareMat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        blending: THREE.AdditiveBlending,
        uniforms: {
          uColor: { value: new THREE.Color(col) },
          uSecondary: { value: new THREE.Color(secCol) },
          uOpacity: { value: 1.0 },
        },
        vertexShader: `
          varying vec2 vUv;
          void main() {
            vUv = uv;
            gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
          }
        `,
        fragmentShader: `
          uniform vec3 uColor;
          uniform vec3 uSecondary;
          uniform float uOpacity;
          varying vec2 vUv;
          void main() {
            vec2 p = (vUv - 0.5) * 2.0;
            float r = length(p);
            float core = exp(-r * 6.5);
            float hStreak = exp(-abs(p.y) * 26.0) * exp(-abs(p.x) * 2.4);
            float vStreak = exp(-abs(p.x) * 28.0) * exp(-abs(p.y) * 3.8);
            float diag1 = exp(-abs(p.x + p.y) * 22.0) * exp(-r * 3.2) * 0.45;
            float diag2 = exp(-abs(p.x - p.y) * 22.0) * exp(-r * 3.2) * 0.45;
            float intensity = clamp(core * 1.45 + hStreak * 1.15 + vStreak * 0.85 + diag1 + diag2, 0.0, 2.0);
            float edgeFade = smoothstep(1.0, 0.72, r);
            vec3 c = uColor * (hStreak + vStreak) + uSecondary * (diag1 + diag2) + vec3(1.0, 0.99, 0.96) * (core + hStreak * 0.65);
            gl_FragColor = vec4(c, clamp(intensity * edgeFade * uOpacity, 0.0, 1.0));
          }
        `,
      }),
    [col, secCol]
  );

  useEffect(
    () => () => {
      lensMat.dispose();
      slashMat.dispose();
      flareMat.dispose();
    },
    [lensMat, slashMat, flareMat]
  );

  const bolts = useMemo(() => {
    const arr: { a: number; elev: number; len: number; jag: number }[] = [];
    for (let i = 0; i < 12; i++) {
      arr.push({
        a: (i / 12.0) * Math.PI * 2 + (i % 3) * 0.14,
        elev: -0.45 + ((i * 37) % 100) / 100 * 1.15,
        len: 0.55 + (i % 4) * 0.28,
        jag: (i % 2 === 0 ? 1 : -1) * 0.22,
      });
    }
    return arr;
  }, []);

  const dt = t - vfx.start_s;
  if (dt < 0 || dt > vfx.duration_s || !vfx.pos_bl) return null;
  const u = clamp01(dt / Math.max(0.08, vfx.duration_s));
  const ease = 1.0 - Math.pow(1.0 - u, 3.0);
  const fade = u < 0.08 ? smoothstep(u / 0.08) : Math.pow(Math.max(0.0001, 1.0 - u), 1.15);
  const origin = blToThree(vfx.pos_bl);

  lensMat.uniforms.uOpacity.value = 0.95 * fade;
  lensMat.uniforms.uTime.value = t;
  slashMat.uniforms.uOpacity.value = 0.98 * fade;
  slashMat.uniforms.uTime.value = t;
  flareMat.uniforms.uOpacity.value = clamp01(1.0 - u * 1.65);

  const lensR = lerp(0.18, 2.85 * sc, ease);
  const slashR = lerp(0.45, 2.45 * sc, ease);
  const flareScale = (0.75 + 1.85 * ease) * Math.pow(Math.max(0.0001, 1.0 - u * 1.5), 1.2) * sc;

  return (
    <group position={origin}>
      {/* 1. Expanding 3D Gravitational Light-Bending Prismatic Refraction Shell */}
      <mesh material={lensMat} scale={[lensR, lensR, lensR]}>
        <sphereGeometry args={[1, 36, 22]} />
      </mesh>

      {/* 2. Dual Sweeping Razor-Tapered Anime Plasma Slash Crescents (bold, high-contrast 3D arcs!) */}
      <group rotation={[0.42, -1.8 + ease * 4.2, 0.28]} scale={[slashR, sc * (0.58 + 0.42 * fade), slashR]}>
        <mesh material={slashMat}>
          <cylinderGeometry args={[1.0, 0.82, 0.62, 44, 1, true, 0, Math.PI * 1.35]} />
        </mesh>
      </group>
      <group rotation={[-0.48, 1.5 - ease * 3.8, -0.38]} scale={[slashR * 1.14, sc * (0.48 + 0.36 * fade), slashR * 1.14]}>
        <mesh material={slashMat}>
          <cylinderGeometry args={[1.0, 0.84, 0.54, 44, 1, true, 0, Math.PI * 1.2]} />
        </mesh>
      </group>

      {/* 3. Ground/Air Mach Shockwave Disk expanding horizontally */}
      <mesh rotation={[-Math.PI / 2 + 0.14, 0, ease * 2.0]}>
        <ringGeometry args={[Math.max(0.05, lensR * 0.82), lensR * 1.08, 48]} />
        <meshBasicMaterial
          color="#ffffff"
          transparent
          opacity={0.78 * fade}
          blending={THREE.AdditiveBlending}
          depthWrite={false}
          side={THREE.DoubleSide}
          toneMapped={false}
        />
      </mesh>

      {/* 4. 12 Razor-Thin Jagged 3-Segment 3D Electric Lightning Arcs bursting from impact center! */}
      {bolts.map((b, idx) => {
        const rr = lerp(0.18, 1.95 * sc, ease) * (0.68 + (idx % 3) * 0.18);
        const flick = ((Math.floor(t * 30) + idx) % 3 === 0) ? 1.0 : 0.42;
        const bx = Math.cos(b.a) * Math.cos(b.elev) * rr;
        const by = Math.sin(b.elev) * rr;
        const bz = Math.sin(b.a) * Math.cos(b.elev) * rr;
        const segLen = b.len * 0.42 * sc;
        const k = b.jag * 1.85;
        return (
          <group key={idx} position={[bx, by, bz]} rotation={[b.elev, -b.a, b.jag]}>
            <mesh rotation={[0, 0, k * 0.9]}>
              <boxGeometry args={[segLen, 0.011, 0.011]} />
              <meshBasicMaterial
                color="#ffffff"
                transparent
                opacity={0.95 * fade * flick}
                blending={THREE.AdditiveBlending}
                depthWrite={false}
                toneMapped={false}
              />
            </mesh>
            <mesh position={[segLen * 0.82, segLen * 0.24 * (idx % 2 === 0 ? 1 : -1), 0]} rotation={[0, 0, -k * 1.6]}>
              <boxGeometry args={[segLen * 0.85, 0.009, 0.009]} />
              <meshBasicMaterial
                color={col}
                transparent
                opacity={0.90 * fade * flick}
                blending={THREE.AdditiveBlending}
                depthWrite={false}
                toneMapped={false}
              />
            </mesh>
            <mesh position={[segLen * 1.48, -segLen * 0.14 * (idx % 2 === 0 ? 1 : -1), 0]} rotation={[0, 0, k * 1.2]}>
              <boxGeometry args={[segLen * 0.62, 0.007, 0.007]} />
              <meshBasicMaterial
                color={secCol}
                transparent
                opacity={0.82 * fade * flick}
                blending={THREE.AdditiveBlending}
                depthWrite={false}
                toneMapped={false}
              />
            </mesh>
          </group>
        );
      })}

      {/* 5. Soft GLSL Anamorphic Diamond Starburst Flare (zero hard rectangular edges!) */}
      {flareScale > 0.02 && (
        <group quaternion={camera.quaternion}>
          <mesh material={flareMat} scale={[3.8 * flareScale, 2.6 * flareScale, 1]}>
            <planeGeometry args={[1, 1]} />
          </mesh>
        </group>
      )}

      {/* Crisp dynamic rim-light flash illuminating both characters without blowing out faces! */}
      <pointLight position={[0, 0, 0]} color={col} intensity={9.5 * fade} distance={10} decay={2} />
    </group>
  );
};

/**
 * Volumetric Sky-Piercing 3D Aura Pillar + Animated Spiral Energy Ribbons + Rising Plasma Embers!
 * 100% NaN-proof shaders (`clamp(..., 0.0001, 1.0)` before `pow`).
 */
const AuraPillar3D: React.FC<{ vfx: VfxSpec; t: number }> = ({ vfx, t }) => {
  const col = vfx.color || "#48e2ff";
  const darkVoid = Boolean(vfx.secondary_color);
  const sc = vfx.scale ?? 1.0;

  const matOuter = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        blending: THREE.AdditiveBlending,
        uniforms: {
          uColor: { value: new THREE.Color(col) },
          uOpacity: { value: 0.5 },
          uTime: { value: 0.0 },
        },
        vertexShader: `
          varying vec2 vUv;
          varying vec3 vNormalView;
          varying vec3 vViewDir;
          void main() {
            vUv = uv;
            vec4 mvPos = modelViewMatrix * vec4(position, 1.0);
            vNormalView = normalize(normalMatrix * normal);
            vViewDir = normalize(-mvPos.xyz);
            gl_Position = projectionMatrix * mvPos;
          }
        `,
        fragmentShader: `
          uniform vec3 uColor;
          uniform float uOpacity;
          uniform float uTime;
          varying vec2 vUv;
          varying vec3 vNormalView;
          varying vec3 vViewDir;
          void main() {
            float ndv = clamp(abs(dot(normalize(vNormalView), normalize(vViewDir))), 0.0001, 1.0);
            float fres = pow(ndv, 1.35);
            float vert = smoothstep(0.0, 0.05, vUv.y) * smoothstep(1.0, 0.42, vUv.y);
            // Animated upward energy plasma striations!
            float streak = 0.72 + 0.28 * sin(vUv.x * 37.699 + vUv.y * 18.0 - uTime * 9.5);
            float spiral = 0.80 + 0.20 * sin(vUv.x * 12.566 - vUv.y * 28.0 + uTime * 7.2);
            gl_FragColor = vec4(uColor, fres * vert * streak * spiral * uOpacity);
          }
        `,
      }),
    [col]
  );
  useEffect(() => () => matOuter.dispose(), [matOuter]);

  const embers = useMemo(() => {
    const arr: { a: number; rad: number; sp: number; ph: number; sz: number }[] = [];
    for (let i = 0; i < 24; i++) {
      arr.push({
        a: i * 2.3999632,
        rad: 0.55 + ((i * 37) % 100) / 100 * 1.15,
        sp: 3.2 + (i % 5) * 1.1,
        ph: (i * 0.43) % 1.0,
        sz: 0.045 + (i % 3) * 0.022,
      });
    }
    return arr;
  }, []);

  const dt = t - vfx.start_s;
  if (dt < 0 || dt > vfx.duration_s || !vfx.pos_bl) return null;
  const u = clamp01(dt / Math.max(0.1, vfx.duration_s));
  const ramp = u < 0.10 ? smoothstep(u / 0.10) : u > 0.90 ? smoothstep((1 - u) / 0.10) : 1.0;
  const pulse = 1.0 + 0.09 * Math.sin(t * 15.0);
  matOuter.uniforms.uOpacity.value = (darkVoid ? 0.78 : 0.48) * ramp;
  matOuter.uniforms.uTime.value = t;
  const origin = blToThree(vfx.pos_bl);
  const beamH = 52;

  return (
    <group position={origin}>
      {/* Optional Obsidian-Black Void Core for Red-Black Anime Aura! */}
      {darkVoid && (
        <mesh position={[0, beamH * 0.5, 0]} scale={[sc * 0.46 * pulse, 1, sc * 0.46 * pulse]}>
          <cylinderGeometry args={[0.92, 0.58, beamH, 20, 1, true]} />
          <meshBasicMaterial
            color={vfx.secondary_color || "#050106"}
            transparent
            opacity={0.90 * ramp}
            side={THREE.DoubleSide}
            depthWrite={false}
          />
        </mesh>
      )}
      {/* Outer Fresnel turbulent plasma aura column */}
      <mesh position={[0, beamH * 0.5, 0]} material={matOuter} scale={[sc * pulse, 1, sc * pulse]}>
        <cylinderGeometry args={[1.15, 0.68, beamH, 28, 1, true]} />
      </mesh>
      {/* 2 Rising Twisted Energy Rings spiraling up the column */}
      {[0, 0.5].map((off, idx) => {
        const ry = (((t * 0.85 + off) % 1.0) * 14.0) + 0.4;
        const rFade = Math.sin(((t * 0.85 + off) % 1.0) * Math.PI) * ramp;
        return (
          <mesh
            key={idx}
            position={[0, ry, 0]}
            rotation={[Math.PI / 2 + 0.16 * Math.sin(t * 4 + idx), 0.16 * Math.cos(t * 4 + idx), t * 3.5]}
            scale={[sc, sc, 1]}
          >
            <torusGeometry args={[1.12, 0.048, 8, 32]} />
            <meshBasicMaterial
              color={idx === 0 ? col : "#ffffff"}
              transparent
              opacity={0.78 * rFade}
              blending={THREE.AdditiveBlending}
              depthWrite={false}
              toneMapped={false}
            />
          </mesh>
        );
      })}
      {/* 24 Rising Glowing Plasma Embers shooting skyward around the beam */}
      {embers.map((e, i) => {
        const y = ((t * e.sp + e.ph * 14.0) % 14.0) + 0.2;
        const ang = e.a + t * 1.4;
        return (
          <mesh key={i} position={[Math.cos(ang) * e.rad * sc, y, Math.sin(ang) * e.rad * sc]}>
            <octahedronGeometry args={[e.sz * sc, 0]} />
            <meshBasicMaterial
              color={i % 3 === 0 ? "#ffffff" : col}
              transparent
              opacity={0.85 * ramp * (1.0 - y / 15.0)}
              blending={THREE.AdditiveBlending}
              depthWrite={false}
              toneMapped={false}
            />
          </mesh>
        );
      })}
      {/* Layered Glowing Ground Aura Pool + Rotating Outer Rune Ring */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.05, 0]} scale={[sc * pulse, sc * pulse, 1]}>
        <ringGeometry args={[0.45, 1.55, 36]} />
        <meshBasicMaterial
          color={col}
          transparent
          opacity={0.76 * ramp}
          blending={THREE.AdditiveBlending}
          depthWrite={false}
          side={THREE.DoubleSide}
          toneMapped={false}
        />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, t * 1.6]} position={[0, 0.07, 0]} scale={[sc, sc, 1]}>
        <ringGeometry args={[1.72, 1.92, 8]} />
        <meshBasicMaterial
          color={col}
          transparent
          opacity={0.58 * ramp}
          blending={THREE.AdditiveBlending}
          depthWrite={false}
          side={THREE.DoubleSide}
          toneMapped={false}
        />
      </mesh>
      <pointLight position={[0, 2.4, 0]} color={col} intensity={6.2 * ramp} distance={16} decay={2} />
    </group>
  );
};

/**
 * Colossal Full-Campus Overhead 3D Aura Shockwave Dome + Turbulent Plasma Wavefront + Radial Energy Streaks!
 * 100% NaN-proof (clamped dot + smooth camera-proximity fade = ZERO black frames when camera passes near shell!).
 */
const AuraShockwave3D: React.FC<{ vfx: VfxSpec; t: number }> = ({ vfx, t }) => {
  const col = vfx.color || "#ff1e3c";
  const secCol = vfx.secondary_color || "#0a0208";
  const maxR = (vfx.scale ?? 1.0) * 48.0;

  const domeMat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        blending: THREE.AdditiveBlending,
        uniforms: {
          uColor: { value: new THREE.Color(col) },
          uOpacity: { value: 0.65 },
          uTime: { value: 0.0 },
        },
        vertexShader: `
          varying vec3 vNormalView;
          varying vec3 vViewPos;
          varying vec3 vLocalPos;
          void main() {
            vLocalPos = position;
            vec4 mvPos = modelViewMatrix * vec4(position, 1.0);
            vViewPos = -mvPos.xyz;
            vNormalView = normalize(normalMatrix * normal);
            gl_Position = projectionMatrix * mvPos;
          }
        `,
        fragmentShader: `
          uniform vec3 uColor;
          uniform float uOpacity;
          uniform float uTime;
          varying vec3 vNormalView;
          varying vec3 vViewPos;
          varying vec3 vLocalPos;
          void main() {
            float camDist = length(vViewPos);
            // Smoothly fade near camera lens to guarantee zero harsh clip or grazing NaN!
            float camFade = smoothstep(2.0, 9.0, camDist);
            vec3 vDir = vViewPos / max(camDist, 0.001);
            vec3 nDir = normalize(vNormalView);
            float ndv = clamp(abs(dot(nDir, vDir)), 0.0, 1.0);
            float rim = pow(clamp(1.0 - ndv, 0.0001, 1.0), 2.1);
            float band = smoothstep(0.0, 0.22, vLocalPos.y);
            // Turbulent anime plasma energy ripples across the shockwave dome!
            float az = atan(vLocalPos.z, vLocalPos.x);
            float turb = 0.72 + 0.28 * sin(az * 14.0 + vLocalPos.y * 22.0 - uTime * 8.0)
                               * cos(az * 7.0 - vLocalPos.y * 12.0 + uTime * 5.0);
            vec3 hotCol = mix(uColor, vec3(1.0, 0.85, 0.88), rim * 0.42);
            gl_FragColor = vec4(hotCol, (0.12 + 0.88 * rim) * band * turb * camFade * uOpacity);
          }
        `,
      }),
    [col]
  );
  useEffect(() => () => domeMat.dispose(), [domeMat]);

  const blastRays = useMemo(() => {
    const arr: { a: number; len: number; spd: number }[] = [];
    for (let i = 0; i < 28; i++) {
      arr.push({
        a: (i / 28.0) * Math.PI * 2 + (i % 3) * 0.04,
        len: 3.5 + (i % 4) * 2.2,
        spd: 0.82 + (i % 5) * 0.08,
      });
    }
    return arr;
  }, []);

  const dt = t - vfx.start_s;
  if (dt < 0 || dt > vfx.duration_s || !vfx.pos_bl) return null;
  const u = clamp01(dt / Math.max(0.2, vfx.duration_s));
  const ease = 1.0 - Math.pow(1.0 - u, 2.6);
  const curR = lerp(1.6, maxR, ease);
  const fade = u < 0.12 ? smoothstep(u / 0.12) : Math.pow(Math.max(0.0001, 1.0 - u), 0.72);
  domeMat.uniforms.uOpacity.value = 0.88 * fade;
  domeMat.uniforms.uTime.value = t;

  const origin = blToThree(vfx.pos_bl);
  const ring2R = lerp(0.8, maxR * 0.74, clamp01(ease * 1.12));

  return (
    <group position={origin}>
      {/* Blazing Fresnel Turbulent Crimson energy shockwave dome */}
      <mesh material={domeMat} scale={[curR, curR * 0.62, curR]}>
        <sphereGeometry args={[1, 40, 22, 0, Math.PI * 2, 0, Math.PI * 0.52]} />
      </mesh>
      {/* Leading incandescent crimson-white ground shock ring */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.38, 0]}>
        <ringGeometry args={[Math.max(0.2, curR * 0.94), curR * 1.03, 72]} />
        <meshBasicMaterial
          color="#ffd0d8"
          transparent
          opacity={0.92 * fade}
          blending={THREE.AdditiveBlending}
          depthWrite={false}
          side={THREE.DoubleSide}
          toneMapped={false}
        />
      </mesh>
      {/* Primary thick crimson plasma blast ring */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.32, 0]}>
        <ringGeometry args={[Math.max(0.2, curR * 0.80), curR * 0.98, 72]} />
        <meshBasicMaterial
          color={col}
          transparent
          opacity={0.85 * fade}
          blending={THREE.AdditiveBlending}
          depthWrite={false}
          side={THREE.DoubleSide}
          toneMapped={false}
        />
      </mesh>
      {/* Trailing obsidian-black void pressure ring */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.24, 0]}>
        <ringGeometry args={[Math.max(0.2, ring2R * 0.74), ring2R, 64]} />
        <meshBasicMaterial
          color={secCol}
          transparent
          opacity={0.62 * fade}
          depthWrite={false}
          side={THREE.DoubleSide}
        />
      </mesh>
      {/* 28 Radially Exploding Crimson Lightning/Energy Streaks flying across campus rooftops */}
      {blastRays.map((ray, i) => {
        const rr = curR * ray.spd;
        return (
          <mesh
            key={i}
            position={[Math.cos(ray.a) * rr, 0.75 + (i % 4) * 0.45, Math.sin(ray.a) * rr]}
            rotation={[0, -ray.a, 0]}
          >
            <boxGeometry args={[ray.len, 0.14, 0.16]} />
            <meshBasicMaterial
              color={i % 3 === 0 ? "#ffffff" : col}
              transparent
              opacity={0.86 * fade}
              blending={THREE.AdditiveBlending}
              depthWrite={false}
              toneMapped={false}
            />
          </mesh>
        );
      })}
      {/* High-altitude overhead crimson wash over campus rooftops */}
      <pointLight position={[0, 14.0, 0]} color={col} intensity={48.0 * fade} distance={92} decay={1.5} />
    </group>
  );
};

/**
 * Slow Falling Luminous Stars/Embers drifting down across an Eclipse sky & pooling at hero's feet!
 */
const FallingStars3D: React.FC<{ focusBL: Vec3; t: number; starColor?: string }> = ({
  focusBL,
  t,
  starColor = "#a8ecff",
}) => {
  const f = blToThree(focusBL);
  const stars = useMemo(() => {
    const arr: { bx: number; by: number; bz: number; sp: number; len: number; ph: number }[] = [];
    for (let i = 0; i < 56; i++) {
      const a = i * 2.3999632;
      const rad = 0.65 + ((i * 29) % 100) / 100 * 11.5;
      arr.push({
        bx: Math.cos(a) * rad,
        by: ((i * 41) % 100) / 100 * 12.0,
        bz: Math.sin(a) * rad,
        sp: 0.75 + (i % 5) * 0.22,
        len: 0.26 + (i % 4) * 0.11,
        ph: i * 0.77,
      });
    }
    return arr;
  }, []);

  return (
    <group>
      {stars.map((s, i) => {
        const y = ((s.by - t * s.sp) % 12.0 + 12.0) % 12.0 + 0.06;
        const nearFloor = y < 0.35;
        return (
          <mesh
            key={i}
            position={[f[0] + s.bx, y, f[2] + s.bz]}
            rotation={nearFloor ? [-Math.PI / 2, 0, s.ph] : [0, 0, 0.08]}
          >
            <boxGeometry args={[0.026, nearFloor ? 0.026 : s.len, 0.026]} />
            <meshBasicMaterial
              color={i % 4 === 0 ? "#ffffff" : starColor}
              transparent
              opacity={nearFloor ? 0.92 : 0.80}
              blending={THREE.AdditiveBlending}
              depthWrite={false}
              toneMapped={false}
            />
          </mesh>
        );
      })}
      {/* Luminous starlight/crimson energy puddle pooling on the pavement around the hero's feet */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[f[0], 0.03, f[2]]}>
        <circleGeometry args={[2.1, 32]} />
        <meshBasicMaterial
          color={starColor}
          transparent
          opacity={0.26 + 0.07 * Math.sin(t * 3.0)}
          blending={THREE.AdditiveBlending}
          depthWrite={false}
          toneMapped={false}
        />
      </mesh>
    </group>
  );
};

/**
 * 84 Tumbling Metallic Celebration Confetti Ribbons drifting through party & disco shots!
 */
const ConfettiShower3D: React.FC<{ focusBL: Vec3; t: number }> = ({ focusBL, t }) => {
  const f = blToThree(focusBL);
  const palette = ["#ff4d8d", "#48e2ff", "#ffe047", "#74f28a", "#c87cff", "#ff8c42"];
  const pieces = useMemo(() => {
    const arr: { bx: number; by: number; bz: number; sp: number; rx: number; ry: number; col: string }[] = [];
    for (let i = 0; i < 84; i++) {
      const a = i * 2.3999632;
      const rad = 0.5 + ((i * 31) % 100) / 100 * 4.6;
      arr.push({
        bx: Math.cos(a) * rad,
        by: 0.4 + ((i * 59) % 100) / 100 * 4.2,
        bz: Math.sin(a) * rad,
        sp: 0.45 + (i % 6) * 0.14,
        rx: 2.4 + (i % 5) * 0.9,
        ry: 1.9 + (i % 4) * 1.1,
        col: palette[i % palette.length],
      });
    }
    return arr;
  }, []);

  return (
    <group>
      {pieces.map((p, i) => {
        const yLoop = ((p.by - t * p.sp) % 4.4 + 4.4) % 4.4 + 0.15;
        const xDrift = f[0] + p.bx + Math.sin(t * 1.8 + i) * 0.22;
        const zDrift = f[2] + p.bz + Math.cos(t * 1.5 + i) * 0.22;
        return (
          <mesh key={i} position={[xDrift, yLoop, zDrift]} rotation={[t * p.rx + i, t * p.ry, i * 0.4]}>
            <planeGeometry args={[0.075, 0.042]} />
            <meshStandardMaterial
              color={p.col}
              emissive={p.col}
              emissiveIntensity={0.45}
              roughness={0.22}
              metalness={0.55}
              side={THREE.DoubleSide}
            />
          </mesh>
        );
      })}
    </group>
  );
};

// ---------------------------------------------------------------------------
// 5. Master Deterministic Camera & Shot Controller
// ---------------------------------------------------------------------------
interface ThreeCampusSceneProps {
  shot: ShotEntry;
  frame: number;
  t: number;
  visemes?: Record<string, Record<string, string>>;
  enableN8AO?: boolean;
  enableDOF?: boolean;
}

export const ThreeCampusScene: React.FC<ThreeCampusSceneProps> = ({
  shot,
  frame,
  t,
  visemes,
  enableN8AO = true,
  enableDOF = true,
}) => {
  const { camera } = useThree();
  const shotTimeS = Math.max(0, t - shot.start_s);
  const shotDur = Math.max(0.1, shot.end_s - shot.start_s);
  const u = clamp01(shotTimeS / shotDur);

  // Resolve actor positions first for 180-deg directing presets!
  const actorPosMap = useMemo(() => {
    const map: Record<string, Vec3> = {};
    for (const a of shot.actors) {
      map[a.id] = a.end_pos_bl ? lerp3(a.pos_bl, a.end_pos_bl, u) : a.pos_bl;
    }
    return map;
  }, [shot.actors, u]);

  const camSpec = shot.camera;
  let locBL: Vec3 = camSpec.loc_bl || [0, -5, 2];
  let targetBL: Vec3 = camSpec.target_bl || [0, 0, 1.4];
  let focusBL: Vec3 = shot.focus_bl;
  let lensMm = camSpec.lens_mm;
  const fstop = camSpec.fstop ?? 2.4;

  if (camSpec.mode === "aerial_dive" || camSpec.mode === "custom") {
    const uu = camSpec.mode === "aerial_dive" ? smoothstep(u) : u;
    if (camSpec.loc_bl && camSpec.end_loc_bl) locBL = lerp3(camSpec.loc_bl, camSpec.end_loc_bl, uu);
    if (camSpec.target_bl && camSpec.end_target_bl) targetBL = lerp3(camSpec.target_bl, camSpec.end_target_bl, uu);
    focusBL = targetBL;
  } else if (camSpec.mode === "profile_90" && camSpec.speaker_id && camSpec.listener_id) {
    const r = computeShotProfile90BL(
      actorPosMap[camSpec.speaker_id] || shot.focus_bl,
      actorPosMap[camSpec.listener_id] || shot.focus_bl,
      camSpec.cam_side ?? -1,
      lensMm,
      fstop,
      u
    );
    locBL = r.locBL;
    targetBL = r.targetBL;
    focusBL = r.focusBL;
  } else if (camSpec.mode === "ots" && camSpec.speaker_id && camSpec.listener_id) {
    const r = computeShotOTSBL(
      actorPosMap[camSpec.speaker_id] || shot.focus_bl,
      actorPosMap[camSpec.listener_id] || shot.focus_bl,
      camSpec.cam_side ?? -1,
      lensMm,
      fstop,
      u
    );
    locBL = r.locBL;
    targetBL = r.targetBL;
    focusBL = r.focusBL;
  } else if (camSpec.mode === "closeup" && camSpec.speaker_id && camSpec.listener_id) {
    const r = computeShotCloseupBL(
      actorPosMap[camSpec.speaker_id] || shot.focus_bl,
      actorPosMap[camSpec.listener_id] || shot.focus_bl,
      camSpec.cam_side ?? -1,
      lensMm,
      fstop,
      u
    );
    locBL = r.locBL;
    targetBL = r.targetBL;
    focusBL = r.focusBL;
  } else if (camSpec.mode === "prop_insert" && camSpec.prop_pos_bl) {
    const r = computeShotPropInsertBL(
      camSpec.prop_pos_bl,
      camSpec.approach_xy || [0, -1],
      camSpec.dist_m ?? 1.45,
      lensMm,
      fstop,
      u
    );
    locBL = r.locBL;
    targetBL = r.targetBL;
    focusBL = r.focusBL;
  }

  // Optional punch-zoom & impact shake!
  if (camSpec.punch_lens_mm) {
    lensMm = lerp(camSpec.lens_mm, camSpec.punch_lens_mm, smoothstep(Math.min(1, u * 1.8)));
  }
  if (camSpec.shake_amp && camSpec.shake_amp > 0) {
    const amp = camSpec.shake_amp;
    locBL = [
      locBL[0] + Math.sin(t * 58) * amp,
      locBL[1] + Math.cos(t * 47) * amp * 0.5,
      locBL[2] + Math.sin(t * 71 + 1.2) * amp,
    ];
  }

  // Apply deterministic camera transform & portrait FOV immediately
  const camPos3 = blVec(locBL);
  const camTgt3 = blVec(targetBL);
  const focusPos3 = blVec(focusBL);
  camera.position.copy(camPos3);
  camera.lookAt(camTgt3);
  if ((camera as THREE.PerspectiveCamera).isPerspectiveCamera) {
    const pcam = camera as THREE.PerspectiveCamera;
    pcam.fov = verticalFovFromLensMm(lensMm);
    // Higher near plane improves 24-bit depth buffer precision by >3x (zero Z-fighting!)
    pcam.near = 0.25;
    pcam.far = 220;
    pcam.updateProjectionMatrix();
  }

  // Precision-Locked Physical Depth-of-Field (100% tack-sharp hero, zero accidental lens blur!)
  // Enable shallow bokeh ONLY on true Close-Up / OTS dialogue lenses (`fstop <= 2.25`),
  // keeping wide aerial, fast action & full-body disco shots 100% razor-sharp!
  const dofRef = useRef<any>(null);
  // Bias focus plane 0.25m toward camera so hands/hat/nose NEVER fall into near-field blur!
  const focusDistM = Math.max(0.6, camPos3.distanceTo(focusPos3) - 0.25);
  const camNear = 0.25;
  const camFar = 220;
  let bokehScale = 0;
  let worldFocusRange = 5.5;
  if (enableDOF && fstop <= 2.15) {
    if (fstop <= 2.02) {
      // Tight Close-Up portrait: razor-sharp face/shoulders (~3.8m deep zone), creamy far bokeh
      bokehScale = 2.6;
      worldFocusRange = 3.8;
    } else {
      // OTS dialogue: entire speaker (hat + face + raised hands) tack-sharp, far campus softly blurred
      bokehScale = 1.8;
      worldFocusRange = 5.5;
    }
  }

  // Exact normalized orthographic depth matching `postprocessing` CircleOfConfusionMaterial!
  const normFocusDist = clamp01((focusDistM - camNear) / (camFar - camNear));
  const normFocusRange = clamp01(worldFocusRange / (camFar - camNear));

  // Force-sync DOF uniforms deterministically on EVERY frame (never lags 1 frame behind shot cuts!)
  if (dofRef.current && dofRef.current.cocMaterial) {
    dofRef.current.cocMaterial.focusDistance = normFocusDist;
    dofRef.current.cocMaterial.focusRange = normFocusRange;
    dofRef.current.bokehScale = bokehScale;
  }

  const hasImpactHit = (shot.vfx || []).some(
    (v) =>
      (v.kind === "impact_flash" ||
        v.kind === "impact_silhouette" ||
        v.kind === "slash_arc" ||
        v.kind === "spark_burst") &&
      t >= v.start_s &&
      t <= v.start_s + 0.26
  );
  const caOffset = useMemo(
    () => (hasImpactHit ? new THREE.Vector2(0.0046, 0.0022) : new THREE.Vector2(0.00024, 0.00018)),
    [hasImpactHit]
  );

  return (
    <>
      <FilmicLighting mood={shot.mood} focusBL={shot.focus_bl} fogDensityOverride={shot.fog_density} />
      <ZoneStage zoneGlb={shot.zone_glb} desaturate={Boolean(shot.world_desaturate)} />
      {shot.enable_motes !== false && (
        <AtmosphericMotes3D focusBL={shot.focus_bl} mood={shot.mood} t={t} />
      )}
      {shot.enable_confetti && <ConfettiShower3D focusBL={shot.focus_bl} t={t} />}
      {shot.enable_falling_stars && (
        <FallingStars3D focusBL={shot.focus_bl} t={t} starColor={shot.star_color} />
      )}

      {shot.actors.map((actor) => (
        <R15Actor
          key={`${shot.id}_${actor.id}`}
          spec={actor}
          shotTimeS={shotTimeS}
          shotDurS={shotDur}
          shotProgressU={u}
          frame={frame}
          visemes={visemes}
          worldDesaturate={Boolean(shot.world_desaturate)}
        />
      ))}

      {(shot.props || []).map((prop) => (
        <PropInstance key={`${shot.id}_${prop.id}`} prop={prop} shotProgressU={u} t={t} />
      ))}

      {(shot.string_lights || []).map((sl, i) => (
        <StringLights3D key={`${shot.id}_sl_${i}`} spec={sl} />
      ))}

      {shot.balloons && shot.balloons.length > 0 && (
        <PartyBalloons3D balloons={shot.balloons} t={t} />
      )}

      {shot.screen_slide && <ProjectorScreenSlide3D slide={shot.screen_slide} />}

      {shot.disco_pos_bl && <DiscoPartyRig3D posBL={shot.disco_pos_bl} t={t} />}

      {(shot.vfx || [])
        .filter((v) =>
          v.kind === "huss" ||
          v.kind === "minus2" ||
          v.kind === "fail_3" ||
          v.kind === "score_525" ||
          v.kind === "aura_zero" ||
          v.kind === "exclamation" ||
          v.kind === "question"
        )
        .map((v) => (
          <ComicPopup3D key={v.id} vfx={v} t={t} />
        ))}

      {(shot.vfx || [])
        .filter((v) => v.kind === "spark_burst")
        .map((v) => (
          <SparkBurst3D key={v.id} vfx={v} t={t} />
        ))}

      {(shot.vfx || [])
        .filter((v) => v.kind === "slash_arc")
        .map((v) => (
          <EnergyArc3D key={v.id} vfx={v} t={t} />
        ))}

      {(shot.vfx || [])
        .filter((v) => v.kind === "aura_pillar")
        .map((v) => (
          <AuraPillar3D key={v.id} vfx={v} t={t} />
        ))}

      {(shot.vfx || [])
        .filter((v) => v.kind === "aura_shockwave")
        .map((v) => (
          <AuraShockwave3D key={v.id} vfx={v} t={t} />
        ))}

      <EffectComposer multisampling={4}>
        <Bloom mipmapBlur luminanceThreshold={1.38} luminanceSmoothing={0.25} intensity={0.34} />
        {bokehScale > 0 ? (
          <DepthOfField
            ref={dofRef}
            focusDistance={normFocusDist}
            focalLength={normFocusRange}
            bokehScale={bokehScale}
            resolutionScale={1.0}
          />
        ) : (
          <></>
        )}
        {/* True Blender-5.2-identical AgX Tone Mapping inside HDR EffectComposer (zero NaN blotches!) */}
        <ToneMapping mode={ToneMappingMode.AGX} />
        <ChromaticAberration offset={caOffset} radialModulation modulationOffset={0.45} />
        <Vignette offset={0.28} darkness={0.46} />
      </EffectComposer>
    </>
  );
};
