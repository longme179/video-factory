import React, { useEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { Environment, Lightformer, useGLTF, useTexture } from "@react-three/drei";
import { EffectComposer, Bloom, DepthOfField, Vignette } from "@react-three/postprocessing";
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
  FilmicMood,
  PropSpec,
  ShotEntry,
  StringLightSpec,
  Vec3,
  VfxSpec,
} from "./types";

const DRACO_PATH = staticFile("draco/");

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
  fogNear: number;
  fogFar: number;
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
  envPreset: "sunset" | "dawn" | "night" | "park" | "city";
  envInt: number;
}

const MOOD_CONFIGS: Record<FilmicMood, MoodConfig> = {
  filmic_daylight: {
    bg: "#9fc5e8",
    fog: "#b4d0ea",
    fogNear: 42,
    fogFar: 185,
    exposure: 1.05,
    hemiSky: "#d8ecff",
    hemiGround: "#3c4654",
    hemiInt: 0.62,
    keyColor: "#fff4df",
    keyInt: 3.1,
    keyOffset: [16, 22, 14],
    rimColor: "#a8d2ff",
    rimInt: 1.15,
    rimOffset: [-12, 10, -14],
    fillColor: "#c8dcff",
    fillInt: 0.55,
    envPreset: "park",
    envInt: 0.42,
  },
  filmic_twilight: {
    bg: "#1a2338",
    fog: "#1d2740",
    fogNear: 34,
    fogFar: 155,
    exposure: 1.02,
    hemiSky: "#6e88c2",
    hemiGround: "#1a1c28",
    hemiInt: 0.62,
    keyColor: "#ffbe7c",
    keyInt: 2.35,
    keyOffset: [15, 14, 14],
    rimColor: "#6fb3ff",
    rimInt: 1.55,
    rimOffset: [-10, 9, -12],
    fillColor: "#8ea8e6",
    fillInt: 0.58,
    envPreset: "dawn",
    envInt: 0.36,
  },
  filmic_dusk: {
    bg: "#342230",
    fog: "#3a2634",
    fogNear: 34,
    fogFar: 155,
    exposure: 1.06,
    hemiSky: "#e69668",
    hemiGround: "#261c2e",
    hemiInt: 0.55,
    keyColor: "#ff9b52",
    keyInt: 3.15,
    keyOffset: [18, 12, 12],
    rimColor: "#78b4ff",
    rimInt: 1.45,
    rimOffset: [-11, 9, -12],
    fillColor: "#c89ce8",
    fillInt: 0.72,
    envPreset: "sunset",
    envInt: 0.48,
  },
  filmic_dark_academia: {
    bg: "#0e1320",
    fog: "#101624",
    fogNear: 26,
    fogFar: 120,
    exposure: 1.04,
    hemiSky: "#4c6294",
    hemiGround: "#11131d",
    hemiInt: 0.46,
    keyColor: "#ffce94",
    keyInt: 2.15,
    keyOffset: [10, 12, 10],
    rimColor: "#58a8ff",
    rimInt: 1.65,
    rimOffset: [-9, 8, -10],
    fillColor: "#7c94c8",
    fillInt: 0.42,
    envPreset: "night",
    envInt: 0.30,
  },
};

const FilmicLighting: React.FC<{ mood: FilmicMood; focusBL: Vec3 }> = ({ mood, focusBL }) => {
  const { gl, scene } = useThree();
  const cfg = MOOD_CONFIGS[mood];
  const f = blToThree(focusBL);
  const keyRef = useRef<THREE.DirectionalLight>(null);
  const keyTarget = useMemo(() => new THREE.Object3D(), []);

  useEffect(() => {
    gl.toneMapping = THREE.AgXToneMapping;
    gl.toneMappingExposure = cfg.exposure;
    scene.background = new THREE.Color(cfg.bg);
    scene.fog = new THREE.Fog(cfg.fog, cfg.fogNear, cfg.fogFar);
  }, [gl, scene, cfg]);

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
        shadow-bias={-0.0005}
        shadow-normalBias={0.035}
        shadow-camera-left={-18}
        shadow-camera-right={18}
        shadow-camera-top={18}
        shadow-camera-bottom={-18}
        shadow-camera-near={1}
        shadow-camera-far={75}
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
    </>
  );
};

// ---------------------------------------------------------------------------
// 2. Draco-Compressed HCMUE Zone Stage Loader
// ---------------------------------------------------------------------------
const ZoneStage: React.FC<{ zoneGlb: string }> = ({ zoneGlb }) => {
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
  return <primitive object={gltf.scene} />;
};

// ---------------------------------------------------------------------------
// 3. Rigged R15 Vinyl-Pixar Actor + 4-Layer CanvasTexture Face + Look-At Gaze
// ---------------------------------------------------------------------------
interface R15ActorProps {
  spec: ActorSpec;
  shotTimeS: number;
  shotProgressU: number;
  frame: number;
  visemes?: Record<string, Record<string, string>>;
}

const R15Actor: React.FC<R15ActorProps> = ({ spec, shotTimeS, shotProgressU, frame, visemes }) => {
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
    const speed = spec.action_speed ?? 1.0;
    const rawT = Math.max(0, shotTimeS * speed);
    const evalT =
      spec.action_loop === false
        ? Math.min(clip.duration - 0.001, rawT)
        : rawT % Math.max(0.01, clip.duration);
    mixer.setTime(evalT);
  }

  // 2. Anatomical Head/Neck/Eye Look-At Gaze (`Neck 35% + Head 65% + EyeLook`)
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
      // In Three.js Y-up (front = +Z): +rotY turns left (+X), -rotX pitches nose UP!
      if (neckBone) {
        neckBone.rotation.x += (-headPitch * 0.35 * Math.PI) / 180;
        neckBone.rotation.y += (headYaw * 0.35 * Math.PI) / 180;
      }
      if (headBone) {
        headBone.rotation.x += (-headPitch * 0.65 * Math.PI) / 180;
        headBone.rotation.y += (headYaw * 0.65 * Math.PI) / 180;
      }
      lookX = Math.max(-1, Math.min(1, (relYaw - headYaw) / 28));
      lookY = Math.max(-1, Math.min(1, (relPitch - headPitch) / 22));
    }
  }

  // 3. Update 4-Layer CanvasTexture Face Rig (Lip-Sync Visemes + Automatic Blink + Pupils!)
  if (faceRig) {
    const fs = spec.face || {};
    const baseLid = fs.lid || "open";
    const lid = naturalBlinkLid(frame, SEED_OFFSETS[spec.preset] || 11, baseLid);
    let mouth = fs.mouth || "closed";
    if (fs.speaking_role && visemes?.[fs.speaking_role]) {
      const v = visemes[fs.speaking_role][String(frame)];
      if (v && v !== "closed") mouth = v as typeof mouth;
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

  return (
    <group position={posThree} rotation={[0, rotYRad, 0]}>
      <primitive object={cloned} />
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

const DiscoPartyRig3D: React.FC<{ posBL: Vec3; t: number }> = ({ posBL, t }) => {
  const p = blToThree(posBL);
  const ang = t * 3.2;
  return (
    <group position={p}>
      <mesh rotation={[0, ang, 0]}>
        <icosahedronGeometry args={[0.24, 1]} />
        <meshStandardMaterial color="#e6eeff" metalness={0.95} roughness={0.08} emissive="#90c2ff" emissiveIntensity={0.45} />
      </mesh>
      <pointLight position={[Math.cos(ang) * 1.4, -0.8, Math.sin(ang) * 1.4]} color="#ff38a8" intensity={7.5} distance={7.5} decay={2} />
      <pointLight position={[Math.cos(ang + 2.1) * 1.4, -0.8, Math.sin(ang + 2.1) * 1.4]} color="#28e2ff" intensity={7.5} distance={7.5} decay={2} />
      <pointLight position={[Math.cos(ang + 4.2) * 1.4, -0.8, Math.sin(ang + 4.2) * 1.4]} color="#ffde38" intensity={6.5} distance={7.5} decay={2} />
    </group>
  );
};

const ComicPopup3D: React.FC<{ vfx: VfxSpec; t: number }> = ({ vfx, t }) => {
  const { camera } = useThree();
  const tex = useTexture(staticFile(`three_studio/vfx_sprites/${vfx.kind}.png`));
  const dt = t - vfx.start_s;
  if (dt < 0 || dt > vfx.duration_s || !vfx.pos_bl) return null;
  const u = dt / Math.max(0.05, vfx.duration_s);
  // 3-frame snappy 1.16x overshoot pop-in!
  const pop = u < 0.16 ? lerp(0.08, 1.16, u / 0.16) : u < 0.28 ? lerp(1.16, 1.0, (u - 0.16) / 0.12) : u > 0.82 ? lerp(1.0, 0.05, (u - 0.82) / 0.18) : 1.0;
  const aspect = tex.image ? tex.image.height / Math.max(1, tex.image.width) : 0.5;
  const w = (vfx.scale ?? 0.92) * pop;
  const p = blToThree([vfx.pos_bl[0], vfx.pos_bl[1], vfx.pos_bl[2] + 0.15 * u]);

  return (
    <mesh position={p} quaternion={camera.quaternion}>
      <planeGeometry args={[w, w * aspect]} />
      <meshBasicMaterial map={tex} transparent depthTest={false} toneMapped={false} />
    </mesh>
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

  const bokehScale = enableDOF && fstop <= 2.3 ? Math.max(1.2, (2.8 - fstop) * 2.2) : 0;

  return (
    <>
      <FilmicLighting mood={shot.mood} focusBL={shot.focus_bl} />
      <ZoneStage zoneGlb={shot.zone_glb} />

      {shot.actors.map((actor) => (
        <R15Actor
          key={`${shot.id}_${actor.id}`}
          spec={actor}
          shotTimeS={shotTimeS}
          shotProgressU={u}
          frame={frame}
          visemes={visemes}
        />
      ))}

      {(shot.props || []).map((prop) => (
        <PropInstance key={`${shot.id}_${prop.id}`} prop={prop} shotProgressU={u} t={t} />
      ))}

      {(shot.string_lights || []).map((sl, i) => (
        <StringLights3D key={`${shot.id}_sl_${i}`} spec={sl} />
      ))}

      {shot.disco_pos_bl && <DiscoPartyRig3D posBL={shot.disco_pos_bl} t={t} />}

      {(shot.vfx || [])
        .filter((v) => v.kind === "huss" || v.kind === "exclamation" || v.kind === "question")
        .map((v) => (
          <ComicPopup3D key={v.id} vfx={v} t={t} />
        ))}

      <EffectComposer multisampling={4}>
        <Bloom mipmapBlur luminanceThreshold={1.25} luminanceSmoothing={0.25} intensity={0.28} />
        {bokehScale > 0 ? (
          <DepthOfField target={focusPos3} focalLength={0.04} bokehScale={bokehScale} height={480} />
        ) : (
          <></>
        )}
        <Vignette offset={0.34} darkness={0.38} />
      </EffectComposer>
    </>
  );
};
