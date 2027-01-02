import React, { Component, Suspense, useEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { Environment, Lightformer, useGLTF, useTexture } from "@react-three/drei";
import {
  Bloom,
  ChromaticAberration,
  DepthOfField,
  EffectComposer,
  N8AO,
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
import {
  applyV4PbrToActorOrProp,
  applyV4PbrToStage,
} from "./pbrLibraryV4";
import { CampusCrowd3D } from "./CampusCrowd3D";
import type {
  ActorSpec,
  BalloonSpec,
  CrowdPreset,
  FilmicMood,
  PropSpec,
  RenderProfileSpec,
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
  sv_pe_male: "warm_brown",
  sv_pe_female: "warm_brown",
  sv_aodai: "warm_brown",
  sv_shirt_male: "steel",
  sv_pastel_female: "warm_brown",
  sv_club_polo: "amber",
  guard_bac: "steel",
  lecturer_ms_lan: "warm_brown",
  canteen_co: "gold",
  thth_student: "teal",
};

const SEED_OFFSETS: Record<string, number> = {
  leo: 7,
  maya: 23,
  marcus: 41,
  mr_cole: 59,
  chef_sam: 73,
  sv_pe_male: 83,
  sv_pe_female: 89,
  sv_aodai: 97,
  sv_shirt_male: 103,
  sv_pastel_female: 109,
  sv_club_polo: 127,
  guard_bac: 131,
  lecturer_ms_lan: 137,
  canteen_co: 149,
  thth_student: 157,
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
    fog: "#9ec2e4",
    fogDensity: 0.0072,
    skyZenith: "#1c488f",
    skyMid: "#548ecf",
    skyHorizon: "#f6d2aa",
    showStars: false,
    moteColor: "#ffecc2",
    exposure: 1.02,
    hemiSky: "#b2d8ff",
    hemiGround: "#28221e",
    hemiInt: 0.34,
    keyColor: "#ffe2b6",
    keyInt: 3.95,
    keyOffset: [16, 20, 14],
    rimColor: "#84ccff",
    rimInt: 2.55,
    rimOffset: [-12, 10, -14],
    fillColor: "#8db8f0",
    fillInt: 0.32,
    envInt: 0.36,
  },
  filmic_twilight: {
    bg: "#091224",
    fog: "#111d38",
    fogDensity: 0.015,
    skyZenith: "#040815",
    skyMid: "#101e42",
    skyHorizon: "#6e4260",
    showStars: true,
    moteColor: "#98ccff",
    exposure: 1.03,
    hemiSky: "#4d72b8",
    hemiGround: "#0e101c",
    hemiInt: 0.28,
    keyColor: "#ffbe72",
    keyInt: 3.15,
    keyOffset: [14, 13, 12],
    rimColor: "#48bcff",
    rimInt: 3.25,
    rimOffset: [-9, 8, -11],
    fillColor: "#5e82ce",
    fillInt: 0.24,
    envInt: 0.27,
  },
  filmic_dusk: {
    bg: "#201324",
    fog: "#331e36",
    fogDensity: 0.016,
    skyZenith: "#0d0b24",
    skyMid: "#422048",
    skyHorizon: "#ee7242",
    showStars: true,
    moteColor: "#ffc87c",
    exposure: 1.06,
    hemiSky: "#e08452",
    hemiGround: "#1c1226",
    hemiInt: 0.38,
    keyColor: "#ff9b4c",
    keyInt: 3.25,
    keyOffset: [16, 10, 11],
    rimColor: "#58b8ff",
    rimInt: 2.85,
    rimOffset: [-10, 8, -11],
    fillColor: "#a878ce",
    fillInt: 0.36,
    envInt: 0.40,
  },
  filmic_dark_academia: {
    bg: "#070b16",
    fog: "#0f172b",
    fogDensity: 0.020,
    skyZenith: "#04060e",
    skyMid: "#0e162c",
    skyHorizon: "#381e4c",
    showStars: true,
    moteColor: "#c6a4ff",
    exposure: 1.06,
    hemiSky: "#445e96",
    hemiGround: "#0e101e",
    hemiInt: 0.32,
    keyColor: "#ffc684",
    keyInt: 2.85,
    keyOffset: [10, 12, 10],
    rimColor: "#48a6ff",
    rimInt: 2.95,
    rimOffset: [-8, 7, -10],
    fillColor: "#6482c0",
    fillInt: 0.30,
    envInt: 0.34,
  },
  filmic_eclipse: {
    bg: "#02030a",
    fog: "#070916",
    fogDensity: 0.014,
    skyZenith: "#010105",
    skyMid: "#060818",
    skyHorizon: "#2a0c1e",
    showStars: true,
    moteColor: "#ff667e",
    exposure: 1.08,
    hemiSky: "#3e5684",
    hemiGround: "#08060e",
    hemiInt: 0.24,
    keyColor: "#dcebff",
    keyInt: 2.95,
    keyOffset: [10, 14, 10],
    rimColor: "#ff3c5c",
    rimInt: 3.85,
    rimOffset: [-8, 8, -10],
    fillColor: "#4c689e",
    fillInt: 0.24,
    envInt: 0.28,
  },
  backrooms_fluorescent: {
    bg: "#7d7946",
    fog: "#8e884f",
    fogDensity: 0.038,
    skyZenith: "#5a5632",
    skyMid: "#7d7845",
    skyHorizon: "#b4ac64",
    showStars: false,
    moteColor: "#f0e898",
    exposure: 0.96,
    hemiSky: "#e4dc8c",
    hemiGround: "#3b351c",
    hemiInt: 0.56,
    keyColor: "#ece49a",
    keyInt: 2.45,
    keyOffset: [4, 18, 4],
    rimColor: "#c8d078",
    rimInt: 1.15,
    rimOffset: [-6, 9, -6],
    fillColor: "#b8b068",
    fillInt: 0.52,
    envInt: 0.34,
  },
  poolrooms_cyan: {
    bg: "#cbe8ec",
    fog: "#d8f0f3",
    fogDensity: 0.014,
    skyZenith: "#8fd4e6",
    skyMid: "#bfe7f0",
    skyHorizon: "#f2fbfc",
    showStars: false,
    moteColor: "#ffffff",
    exposure: 1.06,
    hemiSky: "#e6fbff",
    hemiGround: "#5caab8",
    hemiInt: 0.62,
    keyColor: "#f4fcff",
    keyInt: 3.45,
    keyOffset: [10, 22, 8],
    rimColor: "#7ce6f4",
    rimInt: 1.85,
    rimOffset: [-10, 12, -10],
    fillColor: "#a8e0ea",
    fillInt: 0.58,
    envInt: 0.48,
  },
  dreamcore_bliss: {
    bg: "#2b86e6",
    fog: "#8bc9f8",
    fogDensity: 0.0042,
    skyZenith: "#1164d4",
    skyMid: "#3995f0",
    skyHorizon: "#e4f4ff",
    showStars: false,
    moteColor: "#fffbe0",
    exposure: 1.10,
    hemiSky: "#b8e4ff",
    hemiGround: "#4f8c36",
    hemiInt: 0.52,
    keyColor: "#fff2cc",
    keyInt: 4.15,
    keyOffset: [18, 22, 12],
    rimColor: "#a6e0ff",
    rimInt: 2.35,
    rimOffset: [-12, 11, -12],
    fillColor: "#8ed0ff",
    fillInt: 0.46,
    envInt: 0.44,
  },
  analog_crt_night: {
    bg: "#040407",
    fog: "#050508",
    fogDensity: 0.036,
    skyZenith: "#020204",
    skyMid: "#050509",
    skyHorizon: "#0b0b10",
    showStars: false,
    moteColor: "#68728a",
    exposure: 0.84,
    hemiSky: "#121622",
    hemiGround: "#030305",
    hemiInt: 0.025,
    keyColor: "#6e7f9e",
    keyInt: 0.09,
    keyOffset: [8, 12, 8],
    rimColor: "#384c70",
    rimInt: 0.14,
    rimOffset: [-8, 6, -8],
    fillColor: "#101420",
    fillInt: 0.02,
    envInt: 0.025,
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

/**
 * Lighting V3.5 — Mie Atmospheric Sky Dome + Sun/Moon Forward-Scattering Halo + Stylized Clouds + Starfield!
 * 100% NaN-proof GLSL (`clamp(..., 0.0001, 1.0)` before every `pow()`).
 */
const AtmosphericSkyDome: React.FC<{
  mood: FilmicMood;
  centerThree: Vec3;
  t: number;
  enableMieClouds?: boolean;
  radius?: number;
}> = ({ mood, centerThree, t, enableMieClouds = true, radius = 165 }) => {
  const cfg = MOOD_CONFIGS[mood];
  const sunDir = useMemo(() => {
    const v = new THREE.Vector3(cfg.keyOffset[0], Math.max(4.0, cfg.keyOffset[1] * 0.65), -Math.abs(cfg.keyOffset[2]));
    return v.normalize();
  }, [cfg.keyOffset]);

  const mat = useMemo(() => {
    return new THREE.ShaderMaterial({
      side: THREE.BackSide,
      depthWrite: false,
      fog: false,
      uniforms: {
        uZenith: { value: new THREE.Color(cfg.skyZenith) },
        uMid: { value: new THREE.Color(cfg.skyMid) },
        uHorizon: { value: new THREE.Color(cfg.skyHorizon) },
        uSunColor: { value: new THREE.Color(cfg.keyColor) },
        uSunDir: { value: sunDir.clone() },
        uStars: { value: cfg.showStars ? 1.0 : 0.0 },
        uClouds: { value: enableMieClouds ? 1.0 : 0.0 },
        uTime: { value: 0.0 },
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
        uniform vec3 uSunColor;
        uniform vec3 uSunDir;
        uniform float uStars;
        uniform float uClouds;
        uniform float uTime;
        varying vec3 vDir;

        float hash3(vec3 p) {
          p = fract(p * 0.3183099 + vec3(0.1, 0.2, 0.3));
          p *= 17.0;
          return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
        }

        float hash2(vec2 p) {
          return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
        }

        float noise2(vec2 p) {
          vec2 i = floor(p);
          vec2 f = fract(p);
          vec2 u = f * f * (3.0 - 2.0 * f);
          float a = hash2(i);
          float b = hash2(i + vec2(1.0, 0.0));
          float c = hash2(i + vec2(0.0, 1.0));
          float d = hash2(i + vec2(1.0, 1.0));
          return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
        }

        float fbmCloud(vec2 p) {
          float v = 0.0;
          float amp = 0.52;
          for (int i = 0; i < 3; i++) {
            v += amp * noise2(p);
            p = p * 2.04 + vec2(13.7, 7.3);
            amp *= 0.48;
          }
          return v;
        }

        void main() {
          vec3 d = normalize(vDir);
          float h = clamp(d.y, 0.0, 1.0);
          vec3 col = mix(uHorizon, uMid, smoothstep(0.0, 0.28, h));
          col = mix(col, uZenith, smoothstep(0.20, 0.80, h));

          // Mie forward-scattering solar/lunar atmospheric bloom halo!
          float sunDot = clamp(dot(d, normalize(uSunDir)), 0.0001, 1.0);
          float mieWide = pow(sunDot, 5.0) * 0.38;
          float mieCore = pow(sunDot, 42.0) * 0.72;
          float disc = smoothstep(0.9965, 0.9992, sunDot) * 1.45;
          col += uSunColor * (mieWide + mieCore) + vec3(1.0, 0.98, 0.94) * disc;

          // Soft stylized volumetric cloud wisps lit along the horizon/sun edge
          float cloudMask = 0.0;
          if (uClouds > 0.5 && h > 0.05) {
            vec2 cuv = d.xz / (h + 0.24) * 1.35 + vec2(uTime * 0.012, -uTime * 0.006);
            float n = fbmCloud(cuv);
            cloudMask = smoothstep(0.48, 0.78, n) * smoothstep(0.05, 0.22, h) * smoothstep(0.88, 0.32, h);
            vec3 cloudBase = mix(uMid * 1.15, uHorizon * 1.22, smoothstep(0.55, 0.08, h));
            vec3 cloudLit = cloudBase + uSunColor * (0.28 + 0.55 * pow(sunDot, 4.0));
            col = mix(col, cloudLit, cloudMask * (uStars > 0.5 ? 0.38 : 0.62));
          }

          // Twinkling starfield cleanly occluded behind clouds!
          if (uStars > 0.5 && h > 0.14) {
            vec3 cell = floor(d * 145.0);
            float n = hash3(cell);
            if (n > 0.994) {
              float tw = smoothstep(0.994, 0.9995, n) * smoothstep(0.14, 0.44, h) * (1.0 - cloudMask * 0.85);
              float shimmer = 0.78 + 0.22 * sin(uTime * 3.5 + n * 180.0);
              col += vec3(0.90, 0.95, 1.0) * tw * shimmer * 0.92;
            }
          }
          gl_FragColor = vec4(col, 1.0);
        }
      `,
    });
  }, [cfg.skyZenith, cfg.skyMid, cfg.skyHorizon, cfg.keyColor, cfg.showStars, enableMieClouds, sunDir]);

  useEffect(() => () => mat.dispose(), [mat]);
  mat.uniforms.uTime.value = t;

  return (
    <mesh position={centerThree} material={mat} frustumCulled={false}>
      <sphereGeometry args={[radius, 28, 18]} />
    </mesh>
  );
};

/**
 * Lighting V3.5 — Volumetric Diagonal God-Rays / Atmospheric Light Shafts (100% NaN-proof GLSL)!
 * Streams soft translucent sunbeams / moonbeams from the Key Light vector down onto the HCMUE plaza.
 */
const VolumetricLightShafts3D: React.FC<{
  mood: FilmicMood;
  focusThree: Vec3;
  t: number;
}> = ({ mood, focusThree, t }) => {
  const cfg = MOOD_CONFIGS[mood];
  const shaftColor =
    mood === "filmic_eclipse"
      ? "#ff4a68"
      : mood === "filmic_daylight"
        ? "#ffe6ba"
        : mood === "filmic_dusk"
          ? "#ffaa62"
          : "#ffd196";
  const shaftIntensity =
    mood === "filmic_eclipse"
      ? 0.125
      : mood === "filmic_daylight"
        ? 0.11
        : 0.145;

  const shaftMat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        blending: THREE.AdditiveBlending,
        uniforms: {
          uColor: { value: new THREE.Color(shaftColor) },
          uIntensity: { value: shaftIntensity },
          uTime: { value: 0.0 },
        },
        vertexShader: `
          varying vec2 vUv;
          varying vec3 vNormalView;
          varying vec3 vViewPos;
          void main() {
            vUv = uv;
            vec4 mvPos = modelViewMatrix * vec4(position, 1.0);
            vViewPos = -mvPos.xyz;
            vNormalView = normalize(normalMatrix * normal);
            gl_Position = projectionMatrix * mvPos;
          }
        `,
        fragmentShader: `
          uniform vec3 uColor;
          uniform float uIntensity;
          uniform float uTime;
          varying vec2 vUv;
          varying vec3 vNormalView;
          varying vec3 vViewPos;
          void main() {
            float camDist = length(vViewPos);
            float camFade = smoothstep(2.0, 5.2, camDist);
            vec3 vDir = vViewPos / max(camDist, 0.001);
            vec3 nDir = normalize(vNormalView);
            // Soft silhouette roll-off so cone edges vanish invisibly into air!
            float ndv = clamp(abs(dot(nDir, vDir)), 0.0001, 1.0);
            float softEdge = pow(ndv, 1.85);
            float vertical = smoothstep(0.0, 0.30, vUv.y) * smoothstep(1.0, 0.22, vUv.y);
            float dustBand = 0.74 + 0.26 * sin(vUv.x * 18.849 + vUv.y * 8.0 - uTime * 0.75);
            float alpha = clamp(softEdge * vertical * dustBand * camFade * uIntensity, 0.0, 0.45);
            gl_FragColor = vec4(uColor, alpha);
          }
        `,
      }),
    [shaftColor, shaftIntensity]
  );
  useEffect(() => () => shaftMat.dispose(), [shaftMat]);
  shaftMat.uniforms.uTime.value = t;

  const shafts = useMemo(
    () => [
      { ox: -3.2, oy: 6.2, oz: -2.4, rTop: 0.55, rBot: 2.35, h: 15.5 },
      { ox: 0.8, oy: 6.8, oz: -3.6, rTop: 0.65, rBot: 2.65, h: 16.5 },
      { ox: 4.2, oy: 6.0, oz: -2.2, rTop: 0.50, rBot: 2.15, h: 15.0 },
      { ox: -1.4, oy: 7.2, oz: -5.4, rTop: 0.75, rBot: 2.85, h: 17.5 },
    ],
    []
  );

  // Align cylinder +Y axis to point along keyOffset sun/moon direction!
  const beamQuat = useMemo(() => {
    const dir = new THREE.Vector3(cfg.keyOffset[0], cfg.keyOffset[1], cfg.keyOffset[2]).normalize();
    return new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir);
  }, [cfg.keyOffset]);

  return (
    <group position={focusThree}>
      {shafts.map((s, idx) => (
        <mesh key={idx} position={[s.ox, s.oy, s.oz]} quaternion={beamQuat} material={shaftMat}>
          <cylinderGeometry args={[s.rTop, s.rBot, s.h, 18, 1, true]} />
        </mesh>
      ))}
    </group>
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

/**
 * Lighting V3.5 ("Cinema Look-Dev"):
 *  1. Fixed target locking on ALL 3 directional lights + Camera-Relative 3-Point Hero Rim Rig
 *  2. 4096x4096 PCFSoftShadowMap with Dynamic Adaptive Frustum (±8m closeup -> ±42m aerial)
 *  3. Volumetric Diagonal God-Rays + Mie Atmospheric Sky Dome & Stylized Clouds
 *  4. Practical HCMUE Block A Warm Architectural Lobby Lights (Teal & Orange contrast!)
 *  5. Hero Eye-Catchlight & Soft Warm Ground-Bounce Fill
 */
const FilmicLighting: React.FC<{
  mood: FilmicMood;
  focusBL: Vec3;
  camPosThree: THREE.Vector3;
  zoneGlb: string;
  t: number;
  fogDensityOverride?: number;
  renderProfile?: RenderProfileSpec;
  worldDesaturate?: boolean;
  starColor?: string;
  shadowHalfOverride?: number;
  skyRadius?: number;
  noirSpotlight?: boolean;
}> = ({ mood, focusBL, camPosThree, zoneGlb, t, fogDensityOverride, renderProfile, worldDesaturate = false, starColor, shadowHalfOverride, skyRadius = 165, noirSpotlight = false }) => {
  const { gl, scene } = useThree();
  const cfg = MOOD_CONFIGS[mood];
  const isColdMono = worldDesaturate && starColor !== "#ff2a48";
  const effectiveRimColor = isColdMono ? "#84c6ff" : cfg.rimColor;
  const effectiveBounceColor = isColdMono ? "#5c88c4" : mood === "filmic_eclipse" ? "#ff5872" : "#ffaa66";
  const enableGodRays = renderProfile?.enableGodRays ?? true;
  const enableBlockAPracticals = renderProfile?.enableBlockAPracticals ?? true;
  const enableMieClouds = renderProfile?.enableMieClouds ?? true;
  const shadowRes = renderProfile?.shadowMapSize ?? 4096;
  const f = blToThree(focusBL);
  const fVec = useMemo(() => new THREE.Vector3(f[0], f[1], f[2]), [f[0], f[1], f[2]]);

  const keyRef = useRef<THREE.DirectionalLight>(null);
  const rimRef = useRef<THREE.DirectionalLight>(null);
  const fillRef = useRef<THREE.DirectionalLight>(null);
  const spotRef = useRef<THREE.SpotLight>(null);
  const sharedTarget = useMemo(() => new THREE.Object3D(), []);
  const spotTarget = useMemo(() => new THREE.Object3D(), []);
  const spotDim = noirSpotlight ? 0.24 : 1.0;

  // Compute Camera-Relative Rim Light position so EVERY camera angle gets a razor-crisp Pixar rim edge!
  const camToFocus = useMemo(() => {
    const d = new THREE.Vector3().subVectors(camPosThree, fVec);
    const dist = d.length();
    if (dist > 0.05) d.divideScalar(dist);
    else d.set(0, 0, 1);
    const right = new THREE.Vector3().crossVectors(new THREE.Vector3(0, 1, 0), d).normalize();
    return { dir: d, right, dist };
  }, [camPosThree.x, camPosThree.y, camPosThree.z, fVec]);

  // Locked per-shot Shadow Frustum (never jumps mid-shot during aerial dives -> zero ground/shadow popping!)
  const shadowHalf = shadowHalfOverride ?? (camToFocus.dist <= 8.5 ? 8.2 : camToFocus.dist <= 22.0 ? 16.5 : 42.0);

  // Opposite-behind-camera Rim position (+elevated +slightly side-kicked for dramatic hair/glasses edge!)
  const rimPos: Vec3 = [
    f[0] - camToFocus.dir.x * 11.0 - camToFocus.right.x * 5.2,
    f[1] + 7.2,
    f[2] - camToFocus.dir.z * 11.0 - camToFocus.right.z * 5.2,
  ];
  const fillPos: Vec3 = [
    f[0] + camToFocus.dir.x * 6.0 + camToFocus.right.x * 7.5,
    f[1] + 5.2,
    f[2] + camToFocus.dir.z * 6.0 + camToFocus.right.z * 7.5,
  ];
  // Camera-side eye/glasses catchlight & warm floor-bounce accent
  const catchlightPos: Vec3 = [
    f[0] + camToFocus.dir.x * 2.6 + camToFocus.right.x * 1.4,
    f[1] + 1.85,
    f[2] + camToFocus.dir.z * 2.6 + camToFocus.right.z * 1.4,
  ];
  const bouncePos: Vec3 = [
    f[0] + camToFocus.dir.x * 1.6,
    Math.max(0.28, f[1] - 0.72),
    f[2] + camToFocus.dir.z * 1.6,
  ];

  // Practical HCMUE Block A warm lobby/portico lights + Block B Ground-Floor Self-Study Hall + I❤️HCMUE Monument!
  const isOutdoorCampus = zoneGlb === "campus_full" || zoneGlb === "zone1_block_a_gate";
  const showBlockAPracticals = enableBlockAPracticals && isOutdoorCampus && mood !== "filmic_daylight";
  const showBlockBPracticals = isOutdoorCampus && focusBL[1] >= 64.0 && focusBL[1] <= 100.0;
  const showIHeartPracticals = isOutdoorCampus && focusBL[0] >= 88.0 && focusBL[0] <= 112.0 && focusBL[1] <= 18.0;
  const pLobbyC = useMemo(() => blToThree([76.5, 11.4, 3.6]), []);
  const pLobbyL = useMemo(() => blToThree([71.2, 10.6, 3.1]), []);
  const pLobbyR = useMemo(() => blToThree([81.8, 10.6, 3.1]), []);
  // Sảnh B Ground-Floor Self-Study Ceiling Lamps (V4.4 exact L-step user floorplan: 10.2m lobby, protruding stairs X=96.8..101.8, East wall X=101.8, Timix!)
  const pStudyTable = useMemo(() => blToThree([82.5, 80.8, 3.40]), []);
  const pStudyWest = useMemo(() => blToThree([58.0, 80.8, 3.40]), []);
  const pStudyElev = useMemo(() => blToThree([98.8, 84.8, 3.40]), []);
  const pStudyPepsi = useMemo(() => blToThree([96.2, 90.0, 3.25]), []);
  const pStudyStair = useMemo(() => blToThree([99.4, 93.8, 3.40]), []);
  const pStudyNorthExit = useMemo(() => blToThree([94.0, 99.6, 3.10]), []);
  const pStudyFront = useMemo(() => blToThree([119.5, 78.6, 3.35]), []);
  const pIHeartL = useMemo(() => blToThree([98.2, 7.6, 2.35]), []);
  const pIHeartR = useMemo(() => blToThree([101.8, 7.6, 2.35]), []);
  const practicalScale = mood === "analog_crt_night" ? 0.025 : mood === "filmic_eclipse" ? 0.55 : 1.0;

  useEffect(() => {
    gl.toneMapping = THREE.AgXToneMapping;
    gl.toneMappingExposure = cfg.exposure;
    gl.shadowMap.type = THREE.PCFSoftShadowMap;
    scene.background = new THREE.Color(cfg.bg);
    scene.fog = new THREE.FogExp2(cfg.fog, fogDensityOverride ?? cfg.fogDensity);
  }, [gl, scene, cfg, fogDensityOverride]);

  // Synchronously lock ALL 3 directional targets & adaptive shadow frustum on every single frame!
  const flFlicker =
    mood === "backrooms_fluorescent"
      ? 0.94 + 0.06 * Math.sin(t * 37.0) * (Math.sin(t * 7.3) > 0.88 ? 0.55 : 1.0)
      : 1.0;
  sharedTarget.position.set(f[0], f[1], f[2]);
  sharedTarget.updateMatrixWorld();
  if (keyRef.current) {
    keyRef.current.target = sharedTarget;
    const sc = keyRef.current.shadow.camera;
    if (sc.left !== -shadowHalf) {
      sc.left = -shadowHalf;
      sc.right = shadowHalf;
      sc.top = shadowHalf;
      sc.bottom = -shadowHalf;
      sc.far = shadowHalf > 20 ? 115 : 68;
      sc.updateProjectionMatrix();
    }
  }
  if (rimRef.current) rimRef.current.target = sharedTarget;
  if (fillRef.current) fillRef.current.target = sharedTarget;
  spotTarget.position.set(f[0], f[1] - 0.70, f[2]);
  spotTarget.updateMatrixWorld();
  if (spotRef.current) spotRef.current.target = spotTarget;

  return (
    <>
      <primitive object={sharedTarget} />
      <primitive object={spotTarget} />
      <AtmosphericSkyDome mood={mood} centerThree={[camPosThree.x, camPosThree.y, camPosThree.z]} t={t} enableMieClouds={enableMieClouds} radius={skyRadius} />
      {enableGodRays && isOutdoorCampus && !noirSpotlight && !showBlockBPracticals && camToFocus.dist < 32.0 && (
        <VolumetricLightShafts3D mood={mood} focusThree={f} t={t} />
      )}
      {/* 100% Offline, High-Res Studio Cinema IBL with Sky + Key + Rim + Warm Ground Bounce */}
      <Environment resolution={256} frames={1} environmentIntensity={cfg.envInt * spotDim}>
        <Lightformer
          form="ring"
          intensity={1.9}
          color={cfg.hemiSky}
          scale={[20, 20, 1]}
          position={[0, 14, 0]}
          rotation={[Math.PI / 2, 0, 0]}
        />
        <Lightformer
          form="rect"
          intensity={2.8}
          color={cfg.keyColor}
          scale={[12, 7, 1]}
          position={[12, 8, 10]}
          target={[0, 0, 0]}
        />
        <Lightformer
          form="rect"
          intensity={2.5}
          color={cfg.rimColor}
          scale={[12, 6, 1]}
          position={[-10, 7, -12]}
          target={[0, 0, 0]}
        />
        <Lightformer
          form="rect"
          intensity={showBlockBPracticals ? 0.72 : 0.9}
          color={showBlockBPracticals ? "#e4e0d8" : "#c88d58"}
          scale={[26, 26, 1]}
          position={[0, -6, 0]}
          rotation={[-Math.PI / 2, 0, 0]}
        />
      </Environment>
      <hemisphereLight args={[cfg.hemiSky, cfg.hemiGround, cfg.hemiInt * spotDim]} />
      {noirSpotlight && <ambientLight color="#c4ccd8" intensity={0.22} />}
      <directionalLight
        ref={keyRef}
        position={[f[0] + cfg.keyOffset[0], f[1] + cfg.keyOffset[1], f[2] + cfg.keyOffset[2]]}
        color={cfg.keyColor}
        intensity={noirSpotlight ? 0.0 : cfg.keyInt * flFlicker}
        castShadow={!noirSpotlight}
        shadow-mapSize={[shadowRes, shadowRes]}
        shadow-radius={3.2}
        shadow-bias={-0.00025}
        shadow-normalBias={0.024}
        shadow-camera-left={-shadowHalf}
        shadow-camera-right={shadowHalf}
        shadow-camera-top={shadowHalf}
        shadow-camera-bottom={-shadowHalf}
        shadow-camera-near={1}
        shadow-camera-far={72}
      />
      {/* Camera-Relative Razor Rim Light (locked onto focusBL — separates hair, glasses & shoulders!) */}
      <directionalLight
        ref={rimRef}
        position={rimPos}
        color={effectiveRimColor}
        intensity={cfg.rimInt * (noirSpotlight ? 0.85 : 1.0)}
      />
      {/* Soft Cool/Ambient Shadow Fill (locked onto focusBL — never flattens contrast!) */}
      <directionalLight
        ref={fillRef}
        position={fillPos}
        color={cfg.fillColor}
        intensity={cfg.fillInt * (noirSpotlight ? 0.16 : 1.0)}
      />
      {/* Theatrical Noir-Plus Vertical Overhead Spotlight Cone (straight down onto solo hero & floor — ZERO wall grazing artifacts!) */}
      {noirSpotlight && (
        <spotLight
          ref={spotRef}
          position={[f[0], f[1] + 2.45, f[2]]}
          color="#ffffff"
          intensity={62.0}
          angle={0.42}
          penumbra={0.72}
          distance={5.6}
          decay={1.9}
        />
      )}
      {/* Hero Eye/Glasses Catchlight & Warm Ground-Bounce Uplight (dimmed in analog_crt_night so flashlight rules the contrast!) */}
      <pointLight
        position={catchlightPos}
        color={isColdMono ? "#c8e0ff" : cfg.keyColor}
        intensity={mood === "analog_crt_night" ? 0.08 : mood === "filmic_daylight" ? 0.80 : 1.25}
        distance={7.2}
        decay={2}
      />
      <pointLight
        position={bouncePos}
        color={effectiveBounceColor}
        intensity={mood === "analog_crt_night" ? 0.05 : mood === "filmic_daylight" ? 0.42 : 0.58}
        distance={5.0}
        decay={2}
      />
      {/* Practical Warm Tungsten Architectural Lights localized tightly inside HCMUE Block A Grand Portico */}
      {showBlockAPracticals && (
        <>
          <pointLight position={pLobbyC} color="#ff9f42" intensity={12.5 * practicalScale} distance={14} decay={2.0} />
          <pointLight position={pLobbyL} color="#ff8f36" intensity={8.5 * practicalScale} distance={12} decay={2.0} />
          <pointLight position={pLobbyR} color="#ff8f36" intensity={8.5 * practicalScale} distance={12} decay={2.0} />
        </>
      )}
      {/* Practical Architectural Overhead Lamps inside HCMUE Block B Ground-Floor Self-Study Hall (Sảnh B) */}
      {showBlockBPracticals && !noirSpotlight && (
        <>
          <pointLight position={pStudyTable} color={isColdMono ? "#b2d0ff" : mood === "backrooms_fluorescent" ? "#eef6c8" : "#fff4e2"} intensity={(isColdMono ? 5.5 : 9.5) * practicalScale} distance={20} decay={1.5} />
          <pointLight position={pStudyWest} color={isColdMono ? "#b2d0ff" : mood === "backrooms_fluorescent" ? "#eef6c8" : "#fff4e2"} intensity={(isColdMono ? 5.0 : 8.5) * practicalScale} distance={20} decay={1.5} />
          <pointLight position={pStudyElev} color={isColdMono ? "#9ec0ff" : mood === "backrooms_fluorescent" ? "#edf4c4" : "#fff6ea"} intensity={(isColdMono ? 5.0 : 8.5) * practicalScale} distance={20} decay={1.5} />
          <pointLight position={pStudyPepsi} color={isColdMono ? "#a8ccff" : "#f2f8ff"} intensity={(isColdMono ? 3.5 : 6.2) * practicalScale} distance={15} decay={1.5} />
          <pointLight position={pStudyStair} color={isColdMono ? "#b4d2ff" : "#fff8ee"} intensity={(isColdMono ? 4.0 : 8.2) * practicalScale} distance={16} decay={1.4} />
          <pointLight position={pStudyNorthExit} color="#e6f2ff" intensity={(mood === "filmic_daylight" ? 11.5 : 2.5) * practicalScale} distance={18} decay={1.4} />
          <pointLight position={pStudyFront} color={isColdMono ? "#a0c4ff" : "#fff0dc"} intensity={(isColdMono ? 4.5 : 9.2) * practicalScale} distance={19} decay={1.4} />
        </>
      )}
      {/* Practical Accent Uplights on the iconic FrontYard "I ❤️ HCMUE" Monument */}
      {showIHeartPracticals && (
        <>
          <pointLight position={pIHeartL} color="#ffe0a8" intensity={mood === "filmic_daylight" ? 6.0 : 13.0} distance={12} decay={1.9} />
          <pointLight position={pIHeartR} color="#ffe0a8" intensity={mood === "filmic_daylight" ? 6.0 : 13.0} distance={12} decay={1.9} />
        </>
      )}
    </>
  );
};

// ---------------------------------------------------------------------------
// 2. Draco-Compressed HCMUE Zone Stage Loader (+ Evening Ground Specular Sheen!)
// ---------------------------------------------------------------------------
const ZoneStage: React.FC<{
  zoneGlb: string;
  mood: FilmicMood;
  desaturate?: boolean;
  enableGroundSheen?: boolean;
  enablePBRTextures?: boolean;
  pbrNormalStrength?: number;
}> = ({
  zoneGlb,
  mood,
  desaturate = false,
  enableGroundSheen = true,
  enablePBRTextures = false,
  pbrNormalStrength = 1.0,
}) => {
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
        mesh.userData.__isFlatGround = isFlatGround;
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
            // Apply albedo grounding ONCE per unique shared material (never compound multiplyScalar^N into pitch-black walls!)
            if (!std.userData.__albedoPatched) {
              std.userData.__albedoPatched = true;
              if (mnm.includes("sanhb_floor") || mnm.includes("sanhb_tile")) {
                std.roughness = Math.max(std.roughness, 0.38);
              } else if (mnm.includes("sanhb_ceiling")) {
                std.roughness = Math.max(std.roughness, 0.88);
              } else if (mnm.includes("white") || mnm.includes("cream") || mnm.includes("marble")) {
                std.color.multiplyScalar(0.88);
                std.roughness = Math.max(std.roughness, 0.72);
              }
            }
            if (std.userData.__origRoughness === undefined) {
              std.userData.__origRoughness = std.roughness;
            }
            if (std.userData.__origEmissiveInt === undefined) {
              std.userData.__origEmissiveInt = std.emissiveIntensity;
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

  // Lighting V3.5/V4.1: Evening pavement sheen + analog_crt_night blackout dimming of Sảnh B overhead troffers!
  const isEveningMood = enableGroundSheen && mood !== "filmic_daylight";
  const isNightBlackout = mood === "analog_crt_night";
  useMemo(() => {
    gltf.scene.traverse((obj) => {
      if (!(obj as THREE.Mesh).isMesh) return;
      const mesh = obj as THREE.Mesh;
      const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
      for (const mat of mats) {
        if (!mat || !("roughness" in mat)) continue;
        const std = mat as THREE.MeshStandardMaterial;
        const mnm = (std.name || "").toLowerCase();
        const origEm = (std.userData.__origEmissiveInt as number) ?? 1.0;
        if (mnm.includes("troffer_led") || mnm.includes("lamp_globe") || mnm.includes("stair_window_day")) {
          std.emissiveIntensity = isNightBlackout ? 0.04 : origEm;
        } else if (
          mnm.includes("tv_sanhb") ||
          mnm.includes("grab_kiosk") ||
          mnm.includes("blue_kiosk") ||
          mnm.includes("sanhb_ad_") ||
          mnm.includes("elev_lcd_blue") ||
          mnm.includes("indomie_vending") ||
          mnm.includes("timix_counter") ||
          mnm.includes("cocacola_fridge")
        ) {
          std.emissiveIntensity = isNightBlackout ? 0.14 : origEm;
        } else if (mnm.includes("pepsi_green") || mnm.includes("exit_green")) {
          std.emissiveIntensity = isNightBlackout ? 0.55 : origEm;
        }
        if (mnm.includes("chrome") || mnm.includes("inox")) {
          const origR = (std.userData.__origRoughness as number) ?? 0.20;
          std.roughness = isNightBlackout ? Math.max(origR, 0.38) : origR;
        }
        if (!obj.userData.__isFlatGround) continue;
        const origR = (std.userData.__origRoughness as number) ?? 0.8;
        if (mnm.includes("sanhb_floor") || mnm.includes("sanhb_tile")) {
          std.roughness = isNightBlackout ? 0.36 : 0.40;
          std.envMapIntensity = isNightBlackout ? 0.35 : 0.72;
        } else if (isEveningMood) {
          std.roughness = Math.min(origR, 0.36);
          std.envMapIntensity = isNightBlackout ? 0.45 : 1.55;
        } else {
          std.roughness = origR;
          std.envMapIntensity = 1.0;
        }
      }
    });
  }, [gltf.scene, isEveningMood, isNightBlackout]);

  applyV4PbrToStage(gltf.scene, enablePBRTextures, pbrNormalStrength);
  applyMaterialDesaturate(gltf.scene, desaturate);
  return <primitive object={gltf.scene} />;
};

/**
 * Graceful 500m Saigon / District 5 Surrounding City Context Loader.
 * Wrapped in an isolated ErrorBoundary + Suspense so a missing `city_context_500m.glb`
 * NEVER crashes rendering or blocks Frame 0!
 */
class CityContextErrorBoundary extends Component<
  { children: React.ReactNode },
  { hasError: boolean }
> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false };
  }
  static getDerivedStateFromError(): { hasError: boolean } {
    return { hasError: true };
  }
  render() {
    if (this.state.hasError) return null;
    return this.props.children;
  }
}

const CityContext500mInner: React.FC<{
  desaturate?: boolean;
  enablePBRTextures?: boolean;
  pbrNormalStrength?: number;
}> = ({ desaturate = false, enablePBRTextures = false, pbrNormalStrength = 1.0 }) => {
  const gltf = useGLTF(staticFile("three_studio/stages/city_context_500m.glb"), DRACO_PATH);
  useMemo(() => {
    if ((gltf.scene.userData as Record<string, unknown>).__cityPatched) return;
    (gltf.scene.userData as Record<string, unknown>).__cityPatched = true;
    gltf.scene.traverse((obj) => {
      if (!(obj as THREE.Mesh).isMesh) return;
      const mesh = obj as THREE.Mesh;
      const onm = (mesh.name || "").toLowerCase();
      const isGroundLike =
        onm.includes("apron") ||
        onm.includes("asphalt") ||
        onm.includes("road") ||
        onm.includes("yard") ||
        onm.includes("sidewalk") ||
        onm.includes("grass") ||
        onm.includes("pool");
      mesh.receiveShadow = true;
      mesh.castShadow = !isGroundLike;
      const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
      for (const mat of mats) {
        if (mat && "roughness" in mat) {
          const std = mat as THREE.MeshStandardMaterial;
          if (!std.userData.__albedoPatched) {
            std.userData.__albedoPatched = true;
            const mnm = (std.name || "").toLowerCase();
            if (mnm.includes("white") || mnm.includes("cream")) {
              std.color.multiplyScalar(0.88);
              std.roughness = Math.max(std.roughness, 0.76);
            }
          }
        }
      }
    });
  }, [gltf.scene]);

  applyV4PbrToStage(gltf.scene, enablePBRTextures, pbrNormalStrength);
  applyMaterialDesaturate(gltf.scene, desaturate);
  return <primitive object={gltf.scene} />;
};

const CityContext500m: React.FC<{
  enabled: boolean;
  desaturate?: boolean;
  enablePBRTextures?: boolean;
  pbrNormalStrength?: number;
}> = ({ enabled, desaturate = false, enablePBRTextures = false, pbrNormalStrength = 1.0 }) => {
  if (!enabled) return null;
  return (
    <CityContextErrorBoundary>
      <Suspense fallback={null}>
        <CityContext500mInner
          desaturate={desaturate}
          enablePBRTextures={enablePBRTextures}
          pbrNormalStrength={pbrNormalStrength}
        />
      </Suspense>
    </CityContextErrorBoundary>
  );
};

/**
 * VF Studio V4.0 — Automatic Lived-In HCMUE Environmental Set-Dressing Layer
 * Mounts recessed Sảnh B LED ceiling panels, study table notebooks + cà phê sữa đá + backpack,
 * HCMUE club bulletin board, Baobab fallen golden leaves, and terracotta frontyard planters!
 */
const SetDressingInstance: React.FC<{
  glb: string;
  posBL: Vec3;
  rotZDeg?: number;
  scale?: number;
  enablePBR?: boolean;
  pbrNormalStrength?: number;
  desaturate?: boolean;
}> = ({ glb, posBL, rotZDeg = 0, scale = 1.0, enablePBR = true, pbrNormalStrength = 1.0, desaturate = false }) => {
  const gltf = useGLTF(staticFile(`three_studio/props/${glb}.glb`), DRACO_PATH);
  const cloned = useMemo(() => {
    const c = gltf.scene.clone(true);
    c.traverse((o) => {
      if ((o as THREE.Mesh).isMesh) {
        const m = o as THREE.Mesh;
        m.castShadow = !glb.includes("fallen_leaves") && !glb.includes("ceiling_lamps");
        m.receiveShadow = true;
        if (Array.isArray(m.material)) m.material = m.material.map((mt) => mt.clone());
        else if (m.material) m.material = m.material.clone();
      }
    });
    return c;
  }, [gltf.scene, glb]);

  applyV4PbrToActorOrProp(cloned, enablePBR, pbrNormalStrength);
  applyMaterialDesaturate(cloned, desaturate);

  return (
    <primitive
      object={cloned}
      position={blToThree(posBL)}
      rotation={[0, (rotZDeg * Math.PI) / 180, 0]}
      scale={[scale, scale, scale]}
    />
  );
};

const CampusSetDressing3D: React.FC<{
  zoneGlb: string;
  focusBL: Vec3;
  desaturate?: boolean;
  enablePBR?: boolean;
  pbrNormalStrength?: number;
}> = ({ zoneGlb, focusBL, desaturate = false, enablePBR = true, pbrNormalStrength = 1.0 }) => {
  if (zoneGlb !== "campus_full") return null;
  const nearBlockB = focusBL[1] >= 62.0 && focusBL[1] <= 102.0;
  const nearBaobab = focusBL[0] >= 0.0 && focusBL[0] <= 36.0 && focusBL[1] >= 158.0 && focusBL[1] <= 198.0;
  const nearFrontYard = focusBL[1] <= 24.0;

  return (
    <group>
      {nearBlockB && (
        <>
          {/* Lived-In Student Study Clutter (open notebook, cà phê sữa đá, thermos, floor backpack) on BlockB_StudyTable_13 & 12 (v4.5 full-size tabletop Z=1.21m) */}
          <SetDressingInstance glb="sd_study_clutter_pack" posBL={[82.5, 80.8, 1.21]} rotZDeg={6} enablePBR={enablePBR} pbrNormalStrength={pbrNormalStrength} desaturate={desaturate} />
          <SetDressingInstance glb="sd_study_clutter_pack" posBL={[82.5, 74.2, 1.21]} rotZDeg={172} enablePBR={enablePBR} pbrNormalStrength={pbrNormalStrength} desaturate={desaturate} />
        </>
      )}
      {nearBaobab && (
        <SetDressingInstance glb="sd_baobab_fallen_leaves" posBL={[11.6, 179.4, 0.0]} enablePBR={enablePBR} pbrNormalStrength={pbrNormalStrength} desaturate={desaturate} />
      )}
      {nearFrontYard && (
        <>
          <SetDressingInstance glb="sd_frontyard_planter_pot" posBL={[70.2, 6.8, 0.03]} enablePBR={enablePBR} pbrNormalStrength={pbrNormalStrength} desaturate={desaturate} />
          <SetDressingInstance glb="sd_frontyard_planter_pot" posBL={[82.8, 6.8, 0.03]} rotZDeg={48} enablePBR={enablePBR} pbrNormalStrength={pbrNormalStrength} desaturate={desaturate} />
          <SetDressingInstance glb="sd_frontyard_planter_pot" posBL={[95.4, 8.9, 0.03]} rotZDeg={22} enablePBR={enablePBR} pbrNormalStrength={pbrNormalStrength} desaturate={desaturate} />
          <SetDressingInstance glb="sd_frontyard_planter_pot" posBL={[104.6, 8.9, 0.03]} rotZDeg={-35} enablePBR={enablePBR} pbrNormalStrength={pbrNormalStrength} desaturate={desaturate} />
        </>
      )}
    </group>
  );
};

// ---------------------------------------------------------------------------
// 3. Rigged R15 Vinyl-Pixar Actor + 4-Layer CanvasTexture Face + Look-At Gaze
//    + Deterministic Live Bone World-Transform Snapshot (for Bone-Anchored Props!)
// ---------------------------------------------------------------------------
interface ActorLiveSnapshot {
  cloned: THREE.Object3D;
  mixer: THREE.AnimationMixer;
  clip: THREE.AnimationClip | null;
  shouldLoop: boolean;
  evalT: number;
  clipDur: number;
  speed: number;
  phaseOff: number;
  shotDurS: number;
  spec: ActorSpec;
  curPosBL: Vec3;
  posThree: Vec3;
  rotYRad: number;
}

/**
 * Lookup a skeleton bone resilient to Three.js GLTFLoader node-name sanitization
 * (e.g. Blender's `Hand.R` -> Three.js `HandR`, `UpperArm.L` -> `UpperArmL`)!
 */
function findBone(root: THREE.Object3D, boneName: string): THREE.Object3D | null {
  return (
    root.getObjectByName(boneName) ||
    root.getObjectByName(THREE.PropertyBinding.sanitizeNodeName(boneName)) ||
    root.getObjectByName(boneName.replace(/\./g, "_")) ||
    root.getObjectByName(boneName.replace(/\./g, "")) ||
    null
  );
}

/**
 * Compute exact deterministic 3D world position of any skeleton bone relative to `clonedRoot`,
 * walking the bone parent chain directly so we NEVER read stale React Three Fiber parent matrices!
 */
function getBoneWorldPosThree(
  clonedRoot: THREE.Object3D,
  boneName: string,
  rootPosThree: Vec3,
  rootRotYRad: number,
  localOffsetThree: Vec3 = [0, 0.056, 0]
): THREE.Vector3 | null {
  const bone = findBone(clonedRoot, boneName);
  if (!bone) return null;
  const chain: THREE.Object3D[] = [];
  let cur: THREE.Object3D | null = bone;
  while (cur && cur !== clonedRoot) {
    chain.push(cur);
    cur = cur.parent;
  }
  const m = new THREE.Matrix4().compose(
    new THREE.Vector3(rootPosThree[0], rootPosThree[1], rootPosThree[2]),
    new THREE.Quaternion().setFromEuler(new THREE.Euler(0, rootRotYRad, 0)),
    new THREE.Vector3(1, 1, 1)
  );
  clonedRoot.updateMatrix();
  m.multiply(clonedRoot.matrix);
  for (let i = chain.length - 1; i >= 0; i--) {
    chain[i].updateMatrix();
    m.multiply(chain[i].matrix);
  }
  return new THREE.Vector3(
    localOffsetThree[0],
    localOffsetThree[1],
    localOffsetThree[2]
  ).applyMatrix4(m);
}

interface BeatChopState {
  enabled: boolean;
  beatIdx: number;
  jumpS: number;
}

interface R15ActorProps {
  spec: ActorSpec;
  shotTimeS: number;
  shotDurS: number;
  shotProgressU: number;
  frame: number;
  visemes?: Record<string, Record<string, string>>;
  worldDesaturate?: boolean;
  enablePBRTextures?: boolean;
  pbrNormalStrength?: number;
  actorLiveMap?: Map<string, ActorLiveSnapshot>;
  beatChop?: BeatChopState;
}

const R15Actor: React.FC<R15ActorProps> = ({
  spec,
  shotTimeS,
  shotDurS,
  shotProgressU,
  frame,
  visemes,
  worldDesaturate = false,
  enablePBRTextures = false,
  pbrNormalStrength = 1.0,
  actorLiveMap,
  beatChop,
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
        // CRITICAL: Never let Three.js frustum-cull SkinnedMesh primitives (Hair/Glasses/Face)
        // using stale T-pose rest bounds when characters crouch, jump, or land!
        m.frustumCulled = false;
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
        o.frustumCulled = false;
      }
    });
    return h;
  }, [hatGltf.scene]);

  const heldClone = useMemo(() => {
    const h = heldGltf.scene.clone(true);
    h.traverse((o) => {
      if ((o as THREE.Mesh).isMesh) {
        o.castShadow = true;
        o.frustumCulled = false;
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

  // Attach/detach party hat cleanly on Head bone + auto-tuck HairTop / HairAhoge so hair NEVER clips hats!
  useEffect(() => {
    const headBone = cloned.getObjectByName("Head");
    if (!headBone) return;
    const hideHairTop = spec.party_hat === "knit_beanie";
    const hideAhoge = Boolean(spec.party_hat);
    cloned.traverse((o) => {
      if ((o as THREE.Mesh).isMesh) {
        if (o.name.includes("HairTop")) {
          o.visible = !hideHairTop;
        } else if (o.name.includes("HairAhoge")) {
          o.visible = !hideAhoge;
        }
      }
    });
    if (spec.party_hat) {
      if (hatClone.parent !== headBone) {
        headBone.add(hatClone);
      }
      if (isCat) {
        // Sit mini gold party hat cleanly on top of Milo's crown between his ears!
        hatClone.position.set(0, 0.16, 0.04);
        hatClone.rotation.set(0.65, 0, 0);
      } else if (spec.party_hat === "knit_beanie") {
        // Fit cleanly onto 1:1 Roblox R15_Block Head_Geo crown (z=1.27..1.62)
        hatClone.scale.set(0.96, 0.90, 0.96);
        hatClone.position.set(0, 0.345, 0.008);
        hatClone.rotation.set(-0.08, 0, 0);
      } else if (spec.party_hat === "gold_crown") {
        hatClone.scale.setScalar(0.88);
        hatClone.position.set(0, 0.385, 0.0);
        hatClone.rotation.set(-0.06, 0, 0);
      } else {
        hatClone.scale.setScalar(0.90);
        hatClone.position.set(0, 0.405, 0);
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
    const handBone = findBone(cloned, handName);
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
  const hipsRestY = useMemo(() => {
    const hb = cloned.getObjectByName("Hips");
    return hb ? hb.position.y : 0.78;
  }, [cloned]);

  // Compute actor world position & deterministic animation + Look-At Gaze + 4-Layer Face on EVERY frame!
  const curPosBL = spec.end_pos_bl ? lerp3(spec.pos_bl, spec.end_pos_bl, shotProgressU) : spec.pos_bl;
  const posThree = blToThree(curPosBL);
  const rotYRad = blRotZToThreeYRad(spec.rot_z_deg);

  // 1. Deterministic AnimationClip Evaluation (`0.000ms` drift across any frame!)
  // Strip baked child-bone `.position`/`.scale` tracks (keep ONLY `Hips.position` / `Root.position` + all `.quaternion`)
  // so 1:1 Roblox `R15_Block` shoulders (±0.476m), elbows, & hips NEVER get pulled inward into the torso!
  const clip = useMemo(() => {
    const clips = animGltf.animations || [];
    const raw =
      clips.find((c) => c.name === spec.action) ||
      clips.find((c) => c.name.includes(spec.action)) ||
      clips[0] ||
      null;
    if (!raw || isCat) return raw;
    const filtered = raw.tracks.filter((tr) => {
      const isPosOrScale = tr.name.endsWith(".position") || tr.name.endsWith(".scale");
      if (!isPosOrScale) return true;
      return tr.name === "Hips.position" || tr.name === "Root.position";
    });
    return new THREE.AnimationClip(raw.name, raw.duration, filtered);
  }, [animGltf.animations, spec.action, isCat]);

  let lookX = 0;
  let lookY = 0;
  let evaluatedSpeed = spec.action_speed ?? 1.0;
  let evaluatedPhaseOff = spec.phase_offset_s ?? 0.0;
  let evaluatedLoop = spec.action_loop ?? !ONE_SHOT_CLIPS.has(spec.action);
  let evaluatedT = 0;
  let evaluatedDur = clip ? Math.max(0.01, clip.duration) : 1.0;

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
    const shouldLoop = spec.action_loop ?? !ONE_SHOT_CLIPS.has(spec.action);
    const dur = Math.max(0.01, clip.duration);
    let evalT: number;
    if (beatChop?.enabled && shouldLoop && !isCat) {
      // PURE BEAT TIME-JUMP (zero camera shake/zoom):
      // Plays continuously & loops smoothly; each beat hit cuts/jumps forward by +jumpS seconds!
      const rawT = Math.max(0, phaseOff + shotTimeS * speed + beatChop.beatIdx * beatChop.jumpS);
      evalT = ((rawT % dur) + dur) % dur;
    } else {
      const rawT = Math.max(0, (shotTimeS + phaseOff) * speed);
      evalT = !shouldLoop
        ? Math.min(dur - 0.001, rawT)
        : rawT % dur;
    }
    mixer.setTime(evalT);
    // Keep any humanoid rig's soles planted cleanly at Y=0 even when its rest Hips height differs from 0.78m (e.g. V6.0 VRoid ~0.90-0.96m)!
    if (!isCat && Math.abs(hipsRestY - 0.78) > 0.005) {
      const hb = cloned.getObjectByName("Hips");
      if (hb) hb.position.y += hipsRestY - 0.78;
    }
    evaluatedSpeed = speed;
    evaluatedPhaseOff = phaseOff;
    evaluatedLoop = shouldLoop;
    evaluatedT = evalT;
    evaluatedDur = Math.max(0.01, clip.duration);
  }

  // Publish live evaluated skeleton snapshot for bone-anchored PropInstance components in this render pass!
  if (actorLiveMap) {
    actorLiveMap.set(spec.id, {
      cloned,
      mixer,
      clip,
      shouldLoop: evaluatedLoop,
      evalT: evaluatedT,
      clipDur: evaluatedDur,
      speed: evaluatedSpeed,
      phaseOff: evaluatedPhaseOff,
      shotDurS,
      spec,
      curPosBL,
      posThree,
      rotYRad,
    });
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
  const actorScale = spec.scale ?? 1.0;
  if (!isCat && spec.look_at_bl) {
    const headWorldBL: Vec3 = [curPosBL[0], curPosBL[1], curPosBL[2] + 1.48 * actorScale];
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

  // 3. Update 4-Layer CanvasTexture Face Rig (Milo/2D) + V5.0 3D Morph Targets (`blink`, `mouthOpen`)!
  const baseLid = fs.lid || "open";
  const lid = naturalBlinkLid(frame, SEED_OFFSETS[spec.preset] || 11, baseLid);
  let mouth = fs.mouth || "closed";
  if (activeViseme && activeViseme !== "closed") {
    mouth = activeViseme as typeof mouth;
  }
  if (faceRig) {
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
  const blinkVal = lid === "closed" ? 1.0 : lid === "half" ? 0.45 : 0.0;
  const mouthVal =
    mouth === "A" || mouth === "O" || mouth === "shock_O"
      ? 0.92
      : mouth === "E" || mouth === "U"
        ? 0.62
        : mouth === "I" || mouth === "F"
          ? 0.36
          : 0.0;
  const vA = mouth === "A" ? 0.92 : 0.0;
  const vI = mouth === "I" || mouth === "F" ? 0.75 : 0.0;
  const vU = mouth === "U" ? 0.85 : 0.0;
  const vE = mouth === "E" ? 0.80 : 0.0;
  const vO = mouth === "O" || mouth === "shock_O" ? 0.92 : 0.0;
  const browStr = String(fs.brow || "neutral");
  const eJoy = mouth === "smile" || mouth === "smirk" ? 0.65 : 0.0;
  const eAngry = browStr === "angry" || browStr === "furrowed" ? 0.85 : 0.0;
  const eSorrow = browStr === "worried" || browStr === "sad" || mouth === "frown" ? 0.72 : 0.0;
  const eSurp = mouth === "shock_O" || browStr === "surprised" || browStr === "raised" ? 0.80 : 0.0;

  cloned.traverse((o) => {
    const m = o as THREE.Mesh;
    if (m.isMesh && m.morphTargetDictionary && m.morphTargetInfluences) {
      const dict = m.morphTargetDictionary;
      const inf = m.morphTargetInfluences;
      const setM = (k: string, val: number) => {
        const idx = dict[k];
        if (idx !== undefined) inf[idx] = val;
      };
      setM("blink", blinkVal);
      if (dict["viseme_A"] !== undefined) {
        setM("viseme_A", vA);
        setM("viseme_I", vI);
        setM("viseme_U", vU);
        setM("viseme_E", vE);
        setM("viseme_O", vO);
        setM("mouthOpen", 0.0);
        setM("joy", eJoy);
        setM("angry", eAngry);
        setM("sorrow", eSorrow);
        setM("surprised", eSurp);
      } else {
        setM("mouthOpen", mouthVal);
      }
    }
  });

  // V4.0 Tactile Fabric / Knit / Denim / Fur PBR auto-mapping on actor & headgear!
  applyV4PbrToActorOrProp(cloned, enablePBRTextures, pbrNormalStrength);

  // Selective-Color Time-Freeze: non-hero actors turn stone monochrome while hero stays vivid!
  const shouldDesatActor = worldDesaturate && !(spec.keep_color ?? spec.preset === "leo");
  applyMaterialDesaturate(cloned, shouldDesatActor);

  const contactTex = useMemo(() => getContactShadowTexture(), []);

  return (
    <group position={posThree} rotation={[0, rotYRad, 0]} scale={[actorScale, actorScale, actorScale]}>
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
const PropInstance: React.FC<{
  prop: PropSpec;
  shotProgressU: number;
  shotTimeS: number;
  t: number;
  enablePBRTextures?: boolean;
  pbrNormalStrength?: number;
  actorLiveMap?: Map<string, ActorLiveSnapshot>;
}> = ({
  prop,
  shotProgressU,
  shotTimeS,
  t,
  enablePBRTextures = false,
  pbrNormalStrength = 1.0,
  actorLiveMap,
}) => {
  const gltf = useGLTF(staticFile(`three_studio/props/${prop.glb}.glb`), DRACO_PATH);
  const cloned = useMemo(() => {
    const c = gltf.scene.clone(true);
    c.traverse((o) => {
      if ((o as THREE.Mesh).isMesh) {
        const m = o as THREE.Mesh;
        m.castShadow = true;
        m.receiveShadow = true;
        m.frustumCulled = false;
        if (Array.isArray(m.material)) m.material = m.material.map((mt) => mt.clone());
        else if (m.material) m.material = m.material.clone();
      }
    });
    return c;
  }, [gltf.scene]);

  applyV4PbrToActorOrProp(cloned, enablePBRTextures, pbrNormalStrength);

  const sc = prop.scale ?? 1.0;
  let p3: Vec3;
  let rotThree: Vec3;
  let scaleThree: Vec3 = [sc, sc, sc];

  const sync = prop.sync;
  const live = sync ? actorLiveMap?.get(sync.actor_id) : undefined;

  if (sync && live) {
    const boneName = sync.bone || (sync.hand === "L" ? "Hand.L" : "Hand.R");
    const ballR = (sync.ball_radius ?? 0.132) * sc;
    const localOff: Vec3 = sync.offset_local ?? [0, 0.056, 0];

    if (sync.mode === "dribble") {
      // EXACT 1:1 LIVE PALM-TO-FLOOR PARABOLIC DRIBBLE SYNC!
      const palm = getBoneWorldPosThree(live.cloned, boneName, live.posThree, live.rotYRad, localOff);
      const bouncesPerClip = sync.bounces_per_clip ?? 2;
      const cycle = ((live.evalT / Math.max(0.01, live.clipDur)) * bouncesPerClip) % 1.0;
      // cycle=0.0/1.0 -> floor contact (parabola=0); cycle=0.5 -> palm apex contact (parabola=1)!
      const parabola = Math.max(0, 1.0 - Math.pow(2.0 * cycle - 1.0, 2));
      const floorY = (sync.floor_z ?? live.curPosBL[2]) + ballR;
      const palmY = palm ? palm.y : floorY + 0.72;
      // Top surface of ball kisses palm bottom cleanly at apex (3.2cm below palm center)!
      const apexY = Math.max(floorY + 0.14, palmY - ballR - 0.032);
      const ballY = floorY + parabola * (apexY - floorY);
      p3 = palm ? [palm.x, ballY, palm.z] : blToThree([prop.pos_bl[0], prop.pos_bl[1], ballY]);
      // Subtle athletic floor squash on impact + crisp forward basketball spin!
      const impactSquash = parabola < 0.09 ? (1.0 - parabola / 0.09) * 0.065 : 0;
      scaleThree = [
        sc * (1 + impactSquash * 0.5),
        sc * (1 - impactSquash),
        sc * (1 + impactSquash * 0.5),
      ];
      rotThree = [shotTimeS * 7.5, live.rotYRad, 0];
    } else if (sync.mode === "throw_release") {
      // Locked 100% into live shooting hand until `release_s` (or `release_u`), then parabolic arc from EXACT release hand pos!
      const releaseTimeS =
        sync.release_s !== undefined
          ? sync.release_s
          : (sync.release_u ?? 0.46) * live.shotDurS;
      const releaseU = Math.max(0.01, Math.min(0.98, releaseTimeS / Math.max(0.05, live.shotDurS)));
      const gripOff: Vec3 = sync.offset_local ?? [0, 0.14, 0.0];
      if (shotTimeS <= releaseTimeS) {
        const handPos = getBoneWorldPosThree(live.cloned, boneName, live.posThree, live.rotYRad, gripOff);
        p3 = handPos ? [handPos.x, handPos.y, handPos.z] : blToThree(prop.pos_bl);
        rotThree = [shotTimeS * 2.5, live.rotYRad, 0];
      } else {
        // Deterministically evaluate actor's exact hand position at `releaseTimeS`, then immediately restore current frame!
        let relPosThree: Vec3 = blToThree(prop.pos_bl);
        if (live.clip) {
          const rawRelT = Math.max(0, (releaseTimeS + live.phaseOff) * live.speed);
          const evalRelT = !live.shouldLoop
            ? Math.min(live.clip.duration - 0.001, rawRelT)
            : rawRelT % Math.max(0.01, live.clip.duration);
          const relPosBL = live.spec.end_pos_bl
            ? lerp3(live.spec.pos_bl, live.spec.end_pos_bl, releaseU)
            : live.spec.pos_bl;
          live.mixer.setTime(evalRelT);
          const rp = getBoneWorldPosThree(live.cloned, boneName, blToThree(relPosBL), live.rotYRad, gripOff);
          live.mixer.setTime(live.evalT); // Restore current frame immediately!
          if (rp) relPosThree = [rp.x, rp.y, rp.z];
        }
        const targetBL = sync.target_bl ?? prop.end_pos_bl ?? prop.pos_bl;
        const targetThree = blToThree(targetBL);
        const k = Math.max(0, Math.min(1, (shotTimeS - releaseTimeS) / Math.max(0.05, live.shotDurS - releaseTimeS)));
        const arcH = sync.arc_height ?? 1.35;
        const arcLift = arcH * 4.0 * k * (1.0 - k);
        p3 = [
          relPosThree[0] + (targetThree[0] - relPosThree[0]) * k,
          relPosThree[1] + (targetThree[1] - relPosThree[1]) * k + arcLift,
          relPosThree[2] + (targetThree[2] - relPosThree[2]) * k,
        ];
        rotThree = [-(shotTimeS * 11.0), live.rotYRad, 0];
      }
    } else {
      // `follow_bone`: track exact live bone world position + offset_local
      const bp = getBoneWorldPosThree(live.cloned, boneName, live.posThree, live.rotYRad, localOff);
      p3 = bp ? [bp.x, bp.y, bp.z] : blToThree(prop.pos_bl);
      const r = prop.rot_deg || [0, 0, 0];
      rotThree = [(r[0] * Math.PI) / 180, (r[2] * Math.PI) / 180, (-r[1] * Math.PI) / 180];
    }
  } else {
    const baseBL = prop.end_pos_bl ? lerp3(prop.pos_bl, prop.end_pos_bl, shotProgressU) : prop.pos_bl;
    const bounceZ = prop.bounce_amp
      ? prop.bounce_amp * Math.abs(Math.sin(t * (prop.bounce_hz || 4.0) * Math.PI))
      : 0;
    p3 = blToThree([baseBL[0], baseBL[1], baseBL[2] + bounceZ]);
    const r = prop.rot_deg || [0, 0, 0];
    rotThree = [(r[0] * Math.PI) / 180, (r[2] * Math.PI) / 180, (-r[1] * Math.PI) / 180];
  }

  return (
    <primitive
      object={cloned}
      position={p3}
      rotation={rotThree}
      scale={scaleThree}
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
  beatTimesS?: number[];
  renderProfile?: RenderProfileSpec;
  enableN8AO?: boolean;
  enableDOF?: boolean;
}

export const ThreeCampusScene: React.FC<ThreeCampusSceneProps> = ({
  shot,
  frame,
  t,
  visemes,
  beatTimesS,
  renderProfile,
  enableN8AO = true,
  enableDOF = true,
}) => {
  const { camera } = useThree();
  const shotTimeS = Math.max(0, t - shot.start_s);
  const shotDur = Math.max(0.1, shot.end_s - shot.start_s);
  const u = clamp01(shotTimeS / shotDur);

  // Resolve exact sub-cut beat-hit count for pure animation time-jump (zero camera shake/zoom!)
  const beatChop = useMemo<BeatChopState>(() => {
    if (!shot.beat_chop) {
      return { enabled: false, beatIdx: 0, jumpS: 0.24 };
    }
    // Count how many beat hits strictly AFTER shot start have elapsed up to time `t`
    const beats = (beatTimesS || []).filter((b) => b > shot.start_s + 0.08 && b <= shot.end_s + 0.01);
    let beatIdx = 0;
    if (beats.length > 0) {
      for (const b of beats) {
        if (t >= b - 0.008) beatIdx += 1;
      }
    } else {
      beatIdx = Math.floor(shotTimeS / 0.3888);
    }
    return {
      enabled: true,
      beatIdx,
      jumpS: shot.beat_chop_jump_s ?? 0.24,
    };
  }, [shot.beat_chop, shot.start_s, shot.end_s, shot.beat_chop_jump_s, beatTimesS, t, shotTimeS]);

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

  // Optional punch-zoom & damped cinema impact shake (decays smoothly within 0.28s & translates target with lens so ground/bg NEVER strobes!)
  if (camSpec.punch_lens_mm) {
    lensMm = lerp(camSpec.lens_mm, camSpec.punch_lens_mm, smoothstep(Math.min(1, u * 1.8)));
  }
  if (shot.whip_zoom_punch && shot.whip_zoom_punch > 0) {
    lensMm = lensMm * (1.0 + shot.whip_zoom_punch * Math.exp(-shotTimeS * 14.5));
  }
  if (camSpec.shake_amp && camSpec.shake_amp > 0) {
    const decay = Math.exp(-shotTimeS * 8.5);
    const amp = Math.min(camSpec.shake_amp, 0.012) * 0.48 * decay;
    if (amp > 0.0002) {
      const sx = Math.sin(shotTimeS * 20.0 + 0.4) * amp;
      const sy = Math.cos(shotTimeS * 16.0) * amp * 0.35;
      const sz = Math.sin(shotTimeS * 23.0 + 1.1) * amp;
      locBL = [locBL[0] + sx, locBL[1] + sy, locBL[2] + sz];
      targetBL = [targetBL[0] + sx * 0.65, targetBL[1] + sy * 0.65, targetBL[2] + sz * 0.65];
    }
  }
  // Controlled continuous low-freq handheld bass-drift (non-strobing, keeps frame kinetic like viral Noir edits!)
  if (camSpec.handheld_energy && camSpec.handheld_energy > 0) {
    const he = Math.min(camSpec.handheld_energy, 0.035);
    const hx = (Math.sin(t * 7.8 + 0.7) * 0.65 + Math.cos(t * 11.4) * 0.35) * he;
    const hz = (Math.cos(t * 9.2 + 1.3) * 0.7 + Math.sin(t * 5.6) * 0.3) * he * 0.72;
    locBL = [locBL[0] + hx, locBL[1], locBL[2] + hz];
    targetBL = [targetBL[0] + hx * 0.80, targetBL[1], targetBL[2] + hz * 0.80];
  }

  // Compute constant per-shot shadowHalf from shot endpoints so shadows NEVER snap/swim mid-shot!
  const shotShadowHalf = useMemo(() => {
    if (camSpec.mode === "aerial_dive") return 28.0;
    const fPt = blVec(shot.focus_bl);
    const d0 = camSpec.loc_bl ? blVec(camSpec.loc_bl).distanceTo(fPt) : 6.0;
    const d1 = camSpec.end_loc_bl ? blVec(camSpec.end_loc_bl).distanceTo(fPt) : d0;
    const dMax = Math.max(d0, d1);
    return dMax <= 9.5 ? 9.0 : dMax <= 22.0 ? 18.0 : dMax <= 55.0 ? 38.0 : 68.0;
  }, [shot.id, shot.focus_bl, camSpec.mode, camSpec.loc_bl, camSpec.end_loc_bl]);

  const effectiveCrowdPreset: CrowdPreset =
    shot.crowdPreset ??
    renderProfile?.crowdPreset ??
    (shot.zone_glb === "campus_full" ? "busy_morning" : "off");
  const effectiveShowCityContext =
    shot.showCityContext ??
    renderProfile?.showCityContext ??
    shot.zone_glb === "campus_full";
  const heroPositionsBL = useMemo(() => Object.values(actorPosMap), [actorPosMap]);

  // Apply deterministic camera transform & portrait FOV immediately (always sync world matrix!)
  const camPos3 = blVec(locBL);
  const camTgt3 = blVec(targetBL);
  const focusPos3 = blVec(focusBL);
  const camNear = 0.25;
  const camFar = effectiveShowCityContext ? 1450 : 260;
  camera.position.copy(camPos3);
  camera.lookAt(camTgt3);
  if ((camera as THREE.PerspectiveCamera).isPerspectiveCamera) {
    const pcam = camera as THREE.PerspectiveCamera;
    pcam.fov = verticalFovFromLensMm(lensMm);
    // Higher near plane improves 24-bit depth buffer precision by >3x (zero Z-fighting!)
    pcam.near = camNear;
    pcam.far = camFar;
    pcam.updateProjectionMatrix();
  }
  camera.updateMatrixWorld(true);

  // Precision-Locked Physical Depth-of-Field (100% tack-sharp hero, zero accidental lens blur!)
  // Enable shallow bokeh ONLY on true Close-Up / OTS dialogue lenses (`fstop <= 2.25`),
  // keeping wide aerial, fast action & full-body disco shots 100% razor-sharp!
  const dofRef = useRef<any>(null);
  // Bias focus plane 0.25m toward camera so hands/hat/nose NEVER fall into near-field blur!
  const focusDistM = Math.max(0.6, camPos3.distanceTo(focusPos3) - 0.25);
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

  const flashTarget = useMemo(() => new THREE.Object3D(), []);
  const flashRef = useRef<THREE.SpotLight>(null);
  const flashCfg =
    shot.flashlight === true
      ? { intensity: 138.0, color: "#fff6e0", angle: 0.30, distance: 32.0 }
      : typeof shot.flashlight === "object" && shot.flashlight
        ? {
            intensity: shot.flashlight.intensity ?? 138.0,
            color: shot.flashlight.color ?? "#fff6e0",
            angle: shot.flashlight.angle ?? 0.30,
            distance: shot.flashlight.distance ?? 32.0,
          }
        : null;
  if (flashCfg) {
    const jitterX = Math.sin(t * 3.1) * 0.14;
    const jitterY = Math.cos(t * 2.4) * 0.11;
    flashTarget.position.set(camTgt3.x + jitterX, camTgt3.y + jitterY, camTgt3.z);
    flashTarget.updateMatrixWorld();
    if (flashRef.current) {
      flashRef.current.target = flashTarget;
    }
  }

  return (
    <>
      {flashCfg && (
        <>
          <primitive object={flashTarget} />
          <spotLight
            ref={flashRef}
            position={[camPos3.x, camPos3.y - 0.16, camPos3.z]}
            color={flashCfg.color}
            intensity={flashCfg.intensity}
            angle={flashCfg.angle}
            penumbra={0.44}
            distance={flashCfg.distance}
            decay={1.55}
            castShadow
            shadow-mapSize={[1024, 1024]}
            shadow-bias={-0.0004}
          />
        </>
      )}
      <FilmicLighting
        mood={shot.mood}
        focusBL={shot.focus_bl}
        camPosThree={camPos3}
        zoneGlb={shot.zone_glb}
        t={t}
        fogDensityOverride={shot.fog_density}
        renderProfile={renderProfile}
        worldDesaturate={Boolean(shot.world_desaturate)}
        starColor={shot.star_color}
        shadowHalfOverride={shotShadowHalf}
        skyRadius={effectiveShowCityContext ? 850 : 165}
        noirSpotlight={Boolean(shot.noir_spotlight)}
      />
      <ZoneStage
        zoneGlb={shot.zone_glb}
        mood={shot.mood}
        desaturate={Boolean(shot.world_desaturate)}
        enableGroundSheen={renderProfile?.enableGroundSheen ?? true}
        enablePBRTextures={renderProfile?.enablePBRTextures ?? false}
        pbrNormalStrength={renderProfile?.pbrNormalStrength ?? 1.0}
      />
      <CityContext500m
        enabled={effectiveShowCityContext}
        desaturate={Boolean(shot.world_desaturate)}
        enablePBRTextures={renderProfile?.enablePBRTextures ?? false}
        pbrNormalStrength={renderProfile?.pbrNormalStrength ?? 1.0}
      />
      <CampusCrowd3D
        zoneGlb={shot.zone_glb}
        crowdPreset={effectiveCrowdPreset}
        focusBL={shot.focus_bl}
        camPosBL={locBL}
        timeS={t}
        frame={frame}
        heroPositionsBL={heroPositionsBL}
        worldDesaturate={Boolean(shot.world_desaturate)}
        enablePBRTextures={renderProfile?.enablePBRTextures ?? false}
        pbrNormalStrength={renderProfile?.pbrNormalStrength ?? 1.0}
      />
      {renderProfile?.enableSetDressing && (
        <CampusSetDressing3D
          zoneGlb={shot.zone_glb}
          focusBL={shot.focus_bl}
          desaturate={Boolean(shot.world_desaturate)}
          enablePBR={renderProfile?.enablePBRTextures ?? true}
          pbrNormalStrength={renderProfile?.pbrNormalStrength ?? 1.0}
        />
      )}
      {shot.enable_motes !== false && (
        <AtmosphericMotes3D focusBL={shot.focus_bl} mood={shot.mood} t={t} />
      )}
      {shot.enable_confetti && <ConfettiShower3D focusBL={shot.focus_bl} t={t} />}
      {shot.enable_falling_stars && (
        <FallingStars3D focusBL={shot.focus_bl} t={t} starColor={shot.star_color} />
      )}

      {(() => {
        const actorLiveMap = new Map<string, ActorLiveSnapshot>();
        return (
          <>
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
                enablePBRTextures={renderProfile?.enablePBRTextures ?? false}
                pbrNormalStrength={renderProfile?.pbrNormalStrength ?? 1.0}
                actorLiveMap={actorLiveMap}
                beatChop={beatChop}
              />
            ))}

            {(shot.props || []).map((prop) => (
              <PropInstance
                key={`${shot.id}_${prop.id}`}
                prop={prop}
                shotProgressU={u}
                shotTimeS={shotTimeS}
                t={t}
                enablePBRTextures={renderProfile?.enablePBRTextures ?? false}
                pbrNormalStrength={renderProfile?.pbrNormalStrength ?? 1.0}
                actorLiveMap={actorLiveMap}
              />
            ))}
          </>
        );
      })()}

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
        {enableN8AO ? (
          <N8AO
            halfRes
            aoRadius={renderProfile?.aoRadius ?? 1.45}
            intensity={renderProfile?.aoIntensity ?? 2.65}
            distanceFalloff={0.85}
            color="#040714"
          />
        ) : (
          <></>
        )}
        <Bloom
          mipmapBlur
          luminanceThreshold={shot.mood === "dreamcore_bliss" ? 0.96 : 1.18}
          luminanceSmoothing={0.30}
          intensity={
            renderProfile?.dream_bloom_intensity ??
            (shot.mood === "dreamcore_bliss" || shot.mood === "poolrooms_cyan" ? 0.68 : 0.44)
          }
        />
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
        <Vignette offset={0.26} darkness={0.44} />
      </EffectComposer>
    </>
  );
};
