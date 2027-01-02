import React, { useEffect, useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import {
  Bloom,
  ChromaticAberration,
  EffectComposer,
  N8AO,
  ToneMapping,
  Vignette,
} from "@react-three/postprocessing";
import { ToneMappingMode } from "postprocessing";
import { RGBELoader } from "three/examples/jsm/loaders/RGBELoader.js";
import {
  MIRROR_YAW_RAD,
  PORTAL_Y,
  type DirectorFrameState,
} from "./directorTimeline";
import type { TrailerVoxelBundle } from "./voxelLoader";

interface HcmueTrailerSceneProps {
  bundle: TrailerVoxelBundle;
  hdrUrl: string;
  state: DirectorFrameState;
  onEnvReady: () => void;
}

const UNIT_BOX = new THREE.BoxGeometry(1, 1, 1);

function buildPortalRingXY(
  radiusVox: number,
  cellSize: number,
  colors: number[],
  opacity: number,
  jitterAmt: number,
  hdrBoost = 1.0
): THREE.InstancedMesh {
  const seen = new Set<string>();
  const coords: [number, number, number][] = [];
  const steps = Math.max(72, radiusVox * 10);
  for (let i = 0; i < steps; i++) {
    const a = (i / steps) * Math.PI * 2;
    const radJ = radiusVox + (jitterAmt > 0 ? Math.sin(a * 7 + i) * jitterAmt : 0);
    const gx = Math.round(Math.cos(a) * radJ);
    const gy = Math.round(Math.sin(a) * radJ);
    const gz = i % 5 === 0 ? 1 : i % 5 === 2 ? -1 : 0;
    const key = `${gx},${gy},${gz}`;
    if (seen.has(key)) continue;
    seen.add(key);
    coords.push([gx, gy, gz]);
  }
  const mat = new THREE.MeshBasicMaterial({
    color: 0xffffff,
    transparent: true,
    opacity,
    depthWrite: false,
    toneMapped: hdrBoost <= 1.01,
  });
  const mesh = new THREE.InstancedMesh(UNIT_BOX, mat, Math.max(1, coords.length));
  const dummy = new THREE.Object3D();
  const col = new THREE.Color();
  for (let i = 0; i < coords.length; i++) {
    const [cx, cy, cz] = coords[i];
    dummy.position.set(cx * cellSize, cy * cellSize, cz * cellSize);
    dummy.scale.setScalar(cellSize * 0.96);
    dummy.updateMatrix();
    mesh.setMatrixAt(i, dummy.matrix);
    col.setHex(colors[i % colors.length]).multiplyScalar(hdrBoost);
    mesh.setColorAt(i, col);
  }
  mesh.instanceMatrix.needsUpdate = true;
  if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
  return mesh;
}

export const HcmueTrailerScene: React.FC<HcmueTrailerSceneProps> = ({
  bundle,
  hdrUrl,
  state,
  onEnvReady,
}) => {
  const { gl, scene, camera } = useThree();

  const skyMeshRef = useRef<THREE.Mesh>(null);
  const mirrorRootRef = useRef<THREE.Group>(null);
  const portalRootRef = useRef<THREE.Group>(null);
  const cloudGroupRef = useRef<THREE.Group>(null);
  const sunLightRef = useRef<THREE.DirectionalLight>(null);
  const hemiLightRef = useRef<THREE.HemisphereLight>(null);
  const rimLightRef = useRef<THREE.DirectionalLight>(null);
  const portalPointRef = useRef<THREE.PointLight>(null);
  const gapPointRef = useRef<THREE.PointLight>(null);

  const antiGravSolidRef = useRef<THREE.InstancedMesh>(null);
  const antiGravEmberRef = useRef<THREE.InstancedMesh>(null);
  const debrisSolidRef = useRef<THREE.InstancedMesh>(null);
  const debrisEmberRef = useRef<THREE.InstancedMesh>(null);
  const ruinRefs = useRef<(THREE.Mesh | null)[]>([]);

  // Configure renderer & load HDRI environment once
  useEffect(() => {
    gl.localClippingEnabled = true;
    gl.shadowMap.enabled = true;
    gl.shadowMap.type = THREE.PCFSoftShadowMap;
    gl.toneMapping = THREE.NoToneMapping;

    const pmrem = new THREE.PMREMGenerator(gl);
    pmrem.compileEquirectangularShader();
    const loader = new RGBELoader();
    let cancelled = false;
    loader.load(
      hdrUrl,
      (tex) => {
        if (cancelled) {
          tex.dispose();
          return;
        }
        const envRT = pmrem.fromEquirectangular(tex);
        tex.dispose();
        scene.environment = envRT.texture;
        pmrem.dispose();
        onEnvReady();
      },
      undefined,
      () => {
        pmrem.dispose();
        if (!cancelled) onEnvReady();
      }
    );
    return () => {
      cancelled = true;
    };
  }, [gl, scene, hdrUrl, onEnvReady]);

  // Shared materials (with HDR clipping plane on mirror material)
  const portalClipPlane = useMemo(() => new THREE.Plane(new THREE.Vector3(0, -1, 0), PORTAL_Y), []);
  const mainVoxelMat = useMemo(
    () =>
      new THREE.MeshStandardMaterial({
        vertexColors: true,
        roughness: 0.84,
        metalness: 0.05,
      }),
    []
  );
  const mirrorVoxelMat = useMemo(
    () =>
      new THREE.MeshStandardMaterial({
        vertexColors: true,
        roughness: 0.84,
        metalness: 0.05,
        clippingPlanes: [portalClipPlane],
        clipShadows: true,
      }),
    [portalClipPlane]
  );
  const cloudMat = useMemo(
    () =>
      new THREE.MeshStandardMaterial({
        vertexColors: true,
        roughness: 0.96,
        metalness: 0.0,
        transparent: true,
        opacity: 0.9,
      }),
    []
  );

  // Sky dome shader (Golden Saigon Sunset -> Apocalyptic Dark Burnt-Orange/Black)
  const skyUniforms = useMemo(
    () => ({
      uTopColor: { value: new THREE.Color(0x1f2252) },
      uMidColor: { value: new THREE.Color(0xe67242) },
      uBottomColor: { value: new THREE.Color(0x3f203b) },
      uSunDir: { value: new THREE.Vector3(-0.76, 0.22, -0.6).normalize() },
      uSunColor: { value: new THREE.Color(0xff9f45).multiplyScalar(1.85) },
      uStarIntensity: { value: 0.22 },
    }),
    []
  );
  const skyMat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        side: THREE.BackSide,
        depthWrite: false,
        uniforms: skyUniforms,
        vertexShader: `
          varying vec3 vDir;
          void main() {
            vDir = normalize(position);
            vec4 wp = modelMatrix * vec4(position, 1.0);
            gl_Position = projectionMatrix * viewMatrix * wp;
          }
        `,
        fragmentShader: `
          uniform vec3 uTopColor;
          uniform vec3 uMidColor;
          uniform vec3 uBottomColor;
          uniform vec3 uSunDir;
          uniform vec3 uSunColor;
          uniform float uStarIntensity;
          varying vec3 vDir;

          float hash31(vec3 p) {
            p = fract(p * 0.1031);
            p += dot(p, p.yzx + 33.33);
            return fract((p.x + p.y) * p.z);
          }

          void main() {
            vec3 dir = normalize(vDir);
            float h = dir.y;
            vec3 col = h >= 0.0
              ? mix(uMidColor, uTopColor, pow(clamp(h, 0.0, 1.0), 0.52))
              : mix(uMidColor, uBottomColor, pow(clamp(-h, 0.0, 1.0), 0.62));
            float sunAmt = max(dot(dir, normalize(uSunDir)), 0.0);
            col += uSunColor * (pow(sunAmt, 180.0) * 1.45 + pow(sunAmt, 12.0) * 0.26);

            // Subtle atmospheric horizon band glow
            float horizonBand = exp(-abs(h) * 8.0);
            col += uMidColor * horizonBand * 0.22;

            if (uStarIntensity > 0.01 && h > 0.05) {
              vec3 cell = floor(dir * 260.0);
              float n = hash31(cell);
              float star = smoothstep(0.9968, 0.9998, n) * uStarIntensity * smoothstep(0.05, 0.35, h);
              col += vec3(1.2, 1.05, 0.95) * star;
            }
            gl_FragColor = vec4(col, 1.0);
          }
        `,
      }),
    [skyUniforms]
  );

  // Overhead horizontal orange-black HDR portal disc + 4 concentric voxel rings + 96 orbiting shards
  const portalUniforms = useMemo(
    () => ({
      uTime: { value: 0 },
      uOpacity: { value: 1 },
    }),
    []
  );
  const portalDiscMat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        toneMapped: false,
        uniforms: portalUniforms,
        vertexShader: `
          varying vec2 vUv;
          void main() {
            vUv = uv * 2.0 - 1.0;
            gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
          }
        `,
        fragmentShader: `
          uniform float uTime;
          uniform float uOpacity;
          varying vec2 vUv;

          float hash21(vec2 p) {
            p = fract(p * vec2(123.34, 456.21));
            p += dot(p, p + 45.32);
            return fract(p.x * p.y);
          }

          void main() {
            float r = length(vUv);
            if (r > 1.0) discard;

            vec2 qUv = floor(vUv * 64.0) / 64.0;
            float qr = length(qUv);
            float qAng = atan(qUv.y, qUv.x);

            float swirl1 = sin(qAng * 7.0 - qr * 18.0 + uTime * 2.8);
            float swirl2 = cos(qAng * 11.0 + qr * 24.0 - uTime * 4.0);
            float flames = smoothstep(0.62, 0.96, abs(sin(qAng * 8.0 + sin(qr * 14.0 - uTime * 2.0) * 1.6)));
            float ember = step(0.91, hash21(floor(qUv * 64.0) + floor(uTime * 4.5)));

            vec3 voidBlack = vec3(0.012, 0.006, 0.005);
            vec3 charredAsh = vec3(0.11, 0.035, 0.018);
            vec3 burntOrange = vec3(1.15, 0.34, 0.05);
            vec3 moltenAmber = vec3(1.85, 0.85, 0.14);
            vec3 hotGold = vec3(2.8, 1.85, 0.72);

            vec3 col = mix(voidBlack, charredAsh, smoothstep(0.18, 0.65, qr) * (0.45 + 0.55 * swirl1));
            col = mix(col, burntOrange, smoothstep(0.45, 0.90, qr) * (0.45 + 0.55 * swirl2));
            col = mix(col, moltenAmber, flames * smoothstep(0.32, 0.95, qr) * 0.9);
            col += burntOrange * smoothstep(0.75, 0.93, r) * 1.65;
            col += hotGold * smoothstep(0.85, 0.96, r) * 1.25;
            col += mix(burntOrange, hotGold, 0.55) * ember * smoothstep(0.24, 0.95, qr) * 0.85;

            float edgeFade = 1.0 - smoothstep(0.90, 1.0, r);
            float alpha = clamp(0.985 * edgeFade, 0.0, 1.0) * uOpacity;
            gl_FragColor = vec4(col, alpha);
          }
        `,
      }),
    [portalUniforms]
  );

  const portalRings = useMemo(() => {
    const r0 = buildPortalRingXY(31, 10.6, [0xfff7ed, 0xfbbf24, 0xf97316], 0.98, 0.45, 2.2);
    const r1 = buildPortalRingXY(34, 10.8, [0xf97316, 0xea580c, 0xc2410c], 0.92, 1.25, 1.45);
    const r2 = buildPortalRingXY(37, 11.2, [0x110a08, 0x1c1210, 0x9a3412, 0xea580c], 0.88, 1.9, 1.0);
    const r3 = buildPortalRingXY(40, 11.6, [0x090605, 0x7c2d12, 0xf97316, 0x18100d], 0.78, 2.6, 1.0);
    r0.position.z = 5;
    r1.position.z = 1;
    r2.position.z = -5;
    r3.position.z = -11;
    return [r0, r1, r2, r3];
  }, []);

  const portalShards = useMemo(() => {
    const count = 96;
    const mat = new THREE.MeshBasicMaterial({
      color: 0xffffff,
      transparent: true,
      opacity: 0.92,
      depthWrite: false,
      toneMapped: false,
    });
    const mesh = new THREE.InstancedMesh(UNIT_BOX, mat, count);
    const dummy = new THREE.Object3D();
    const col = new THREE.Color();
    const shardColors = [0x0d0806, 0x1f120d, 0x9a3412, 0xea580c, 0xf97316, 0xfbbf24];
    for (let i = 0; i < count; i++) {
      const a = (i / count) * Math.PI * 2;
      const rad = 348 + ((i * 43) % 120);
      const zOff = ((i * 23) % 44) - 22;
      const len = 14 + ((i * 17) % 28);
      dummy.position.set(Math.cos(a) * rad, Math.sin(a) * rad, zOff);
      dummy.rotation.set(0, 0, a + Math.PI * 0.5);
      dummy.scale.set(7.5, len, 7.5);
      dummy.updateMatrix();
      mesh.setMatrixAt(i, dummy.matrix);
      const hex = shardColors[i % shardColors.length];
      col.setHex(hex).multiplyScalar(i % 6 >= 4 ? 1.85 : 1.0);
      mesh.setColorAt(i, col);
    }
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    return mesh;
  }, []);

  // Volumetric Portal God-Ray Cone Shader (streams fiery amber shafts downward through fog!)
  const godRayUniforms = useMemo(
    () => ({
      uTime: { value: 0 },
      uOpacity: { value: 0 },
    }),
    []
  );
  const godRayMat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        blending: THREE.AdditiveBlending,
        toneMapped: false,
        uniforms: godRayUniforms,
        vertexShader: `
          varying vec2 vUv;
          varying vec3 vNormalW;
          varying vec3 vViewDir;
          void main() {
            vUv = uv;
            vec4 wp = modelMatrix * vec4(position, 1.0);
            vNormalW = normalize(mat3(modelMatrix) * normal);
            vViewDir = normalize(cameraPosition - wp.xyz);
            gl_Position = projectionMatrix * viewMatrix * wp;
          }
        `,
        fragmentShader: `
          uniform float uTime;
          uniform float uOpacity;
          varying vec2 vUv;
          varying vec3 vNormalW;
          varying vec3 vViewDir;
          void main() {
            float fresnel = pow(abs(dot(normalize(vNormalW), normalize(vViewDir))), 1.35);
            float vFade = smoothstep(0.0, 0.28, vUv.y) * (1.0 - smoothstep(0.75, 1.0, vUv.y));
            float rays = 0.52 + 0.48 * sin(vUv.x * 62.83 + uTime * 0.55) * cos(vUv.x * 37.7 - uTime * 0.35);
            float rays2 = 0.6 + 0.4 * sin(vUv.x * 113.1 - uTime * 0.42 + vUv.y * 2.5);
            vec3 col = mix(vec3(1.15, 0.32, 0.05), vec3(2.1, 0.92, 0.22), vUv.y);
            float alpha = fresnel * vFade * rays * rays2 * 0.22 * uOpacity;
            gl_FragColor = vec4(col, alpha);
          }
        `,
      }),
    [godRayUniforms]
  );

  // Horizontal Climax Gap Volumetric Flare (blazing molten-amber light pouring between Everrich & Inverted Everrich in Shots 5 & 7!)
  const gapFlareUniforms = useMemo(
    () => ({
      uOpacity: { value: 0 },
      uTime: { value: 0 },
    }),
    []
  );
  const gapFlareMat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        blending: THREE.AdditiveBlending,
        toneMapped: false,
        uniforms: gapFlareUniforms,
        vertexShader: `
          varying vec2 vUv;
          void main() {
            vUv = uv * 2.0 - 1.0;
            gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
          }
        `,
        fragmentShader: `
          uniform float uOpacity;
          uniform float uTime;
          varying vec2 vUv;
          void main() {
            float rx = abs(vUv.x);
            float ry = abs(vUv.y);
            float core = exp(-ry * ry * 18.0) * exp(-rx * rx * 2.6);
            float halo = exp(-(rx * rx * 1.4 + ry * ry * 4.5));
            float flicker = 0.92 + 0.08 * sin(uTime * 11.0);
            vec3 col = mix(vec3(1.3, 0.36, 0.05), vec3(2.8, 1.5, 0.42), clamp(core * 1.4, 0.0, 1.0));
            float alpha = (core * 0.72 + halo * 0.24) * flicker * uOpacity;
            gl_FragColor = vec4(col, alpha);
          }
        `,
      }),
    [gapFlareUniforms]
  );

  // Split anti-gravity pebbles & aftermath debris into PBR solid cubes + HDR emissive glowing embers (for lush Bloom!)
  const { solidPebbles, emberPebbles, solidDebris, emberDebris } = useMemo(() => {
    return {
      solidPebbles: bundle.antiGravPebbles.filter((p) => !p.emissive),
      emberPebbles: bundle.antiGravPebbles.filter((p) => p.emissive),
      solidDebris: bundle.aftermathDebris.filter((d) => !d.emissive),
      emberDebris: bundle.aftermathDebris.filter((d) => d.emissive),
    };
  }, [bundle]);

  const solidDebrisMat = useMemo(
    () => new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.86, metalness: 0.06 }),
    []
  );
  const emberDebrisMat = useMemo(
    () => new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false }),
    []
  );

  // Static cloud layout (46 drifting voxel clouds far below the island)
  const cloudSpecs = useMemo(() => {
    const arr: { idx: number; angle: number; radius: number; y: number; speed: number; rotY: number; sc: [number, number, number] }[] = [];
    for (let i = 0; i < 46; i++) {
      const sc = 0.85 + ((i * 19) % 10) * 0.14;
      arr.push({
        idx: i % Math.max(1, bundle.cloudGeometries.length),
        angle: (i * 2.39996) % (Math.PI * 2),
        radius: 65 + ((i * 67) % 690),
        y: -135 - ((i * 37) % 140),
        speed: 0.0052 * (0.65 + ((i * 13) % 10) * 0.07),
        rotY: (i * 1.13) % (Math.PI * 2),
        sc: [sc, sc * (0.75 + (i % 3) * 0.15), sc],
      });
    }
    return arr;
  }, [bundle.cloudGeometries.length]);

  // Seed instance colors once
  useEffect(() => {
    const col = new THREE.Color();
    const fillColors = (mesh: THREE.InstancedMesh | null, list: { color: [number, number, number] }[], isLinearHdr: boolean) => {
      if (!mesh) return;
      for (let i = 0; i < list.length; i++) {
        const [r, g, b] = list[i].color;
        if (isLinearHdr) {
          col.setRGB(r, g, b);
        } else {
          col.setRGB(r, g, b, THREE.SRGBColorSpace);
        }
        mesh.setColorAt(i, col);
      }
      if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    };
    fillColors(antiGravSolidRef.current, solidPebbles, false);
    fillColors(antiGravEmberRef.current, emberPebbles, true);
    fillColors(debrisSolidRef.current, solidDebris, false);
    fillColors(debrisEmberRef.current, emberDebris, true);
  }, [solidPebbles, emberPebbles, solidDebris, emberDebris]);

  // Pre-allocated scratch objects for deterministic frame evaluation
  const scratch = useMemo(
    () => ({
      dummy: new THREE.Object3D(),
      c1: new THREE.Color(),
      c2: new THREE.Color(),
      fog: new THREE.FogExp2(0xc2705e, 0.00024),
      caOffset: new THREE.Vector2(0.0008, 0.0008),
    }),
    []
  );

  // DETERMINISTIC SYNCHRONOUS FRAME UPDATE (runs before every Remotion frame capture -> ZERO dropframes / ZERO drift!)
  useLayoutEffect(() => {
    const t = state.timeSec;
    const persp = camera as THREE.PerspectiveCamera;
    persp.near = 1.8;
    persp.far = 5200;
    persp.fov = state.camFov;
    persp.position.set(state.camPos[0], state.camPos[1], state.camPos[2]);
    persp.up.set(0, 1, 0);
    persp.lookAt(state.camTarget[0], state.camTarget[1], state.camTarget[2]);
    if (Math.abs(state.camRollRad) > 1e-5) {
      persp.rotateZ(state.camRollRad);
    }
    persp.updateProjectionMatrix();
    persp.updateMatrixWorld(true);

    if (skyMeshRef.current) {
      skyMeshRef.current.position.copy(persp.position);
    }

    // Atmosphere & Complex Multi-Light Cinema Blend (Golden Saigon Sunset -> Apocalyptic Burnt-Orange Void)
    const db = state.doomBlend;
    const ecl = state.eclipseFactor;

    skyUniforms.uTopColor.value.setHex(0x1f2252).lerp(scratch.c1.setHex(0x090404), db);
    skyUniforms.uMidColor.value.setHex(0xe67242).lerp(scratch.c1.setHex(0x8e2908), db);
    skyUniforms.uBottomColor.value.setHex(0x3f203b).lerp(scratch.c1.setHex(0x1a0704), db);
    skyUniforms.uSunColor.value.setHex(0xff9f45).lerp(scratch.c1.setHex(0xff6b16), db).multiplyScalar(1.85);
    skyUniforms.uStarIntensity.value = 0.22 + 0.55 * db;

    scratch.fog.color.setHex(0xc2705e).lerp(scratch.c1.setHex(0x4a1608), db);
    scratch.fog.density = state.fogDensity;
    scene.fog = scratch.fog;
    scene.environmentIntensity = 0.42 * (1 - db * 0.42) * (1 - ecl * 0.35);

    cloudMat.color.setHex(0xffc2a3).lerp(scratch.c1.setHex(0x702e1a), db);

    if (sunLightRef.current) {
      sunLightRef.current.color.setHex(0xff994c).lerp(scratch.c1.setHex(0xff6820), db);
      sunLightRef.current.intensity = (2.35 - 0.55 * db) * (1 - ecl * 0.48);
    }
    if (hemiLightRef.current) {
      hemiLightRef.current.color.setHex(0xf29f7e).lerp(scratch.c1.setHex(0x4a1c14), db);
      hemiLightRef.current.groundColor.setHex(0x2c2038).lerp(scratch.c1.setHex(0x1a0806), db);
      hemiLightRef.current.intensity = 0.56 * (1 - db * 0.32);
    }
    if (rimLightRef.current) {
      rimLightRef.current.intensity = 0.45 + 1.55 * db + (state.showAftermath ? 0.55 : 0);
    }
    if (portalPointRef.current) {
      portalPointRef.current.intensity = state.portalLightIntensity * 95;
    }
    if (gapPointRef.current) {
      gapPointRef.current.intensity = state.gapFlareOpacity * 12500;
      const gapY = state.mirrorDeckY * 0.5;
      gapPointRef.current.position.set(74, gapY, 72);
    }

    // Mirror Island Pose & Portal Clipping Plane
    if (mirrorRootRef.current) {
      mirrorRootRef.current.position.set(0, state.mirrorDeckY, 0);
      mirrorRootRef.current.rotation.set(0, MIRROR_YAW_RAD, 0);
    }
    const wantClip = state.mirrorClipActive;
    if ((mirrorVoxelMat.clippingPlanes?.length ?? 0) !== (wantClip ? 1 : 0)) {
      mirrorVoxelMat.clippingPlanes = wantClip ? [portalClipPlane] : [];
      mirrorVoxelMat.clipShadows = wantClip;
      mirrorVoxelMat.needsUpdate = true;
    }

    // Portal Shaders & Ring Rotation
    portalUniforms.uTime.value = t;
    portalUniforms.uOpacity.value = state.portalOpacity;
    if (portalRootRef.current) {
      portalRootRef.current.scale.setScalar(state.portalScale);
    }
    portalRings[0].rotation.z = t * 0.92;
    portalRings[1].rotation.z = -t * 0.62;
    portalRings[2].rotation.z = t * 0.42;
    portalRings[3].rotation.z = -t * 0.28;
    portalShards.rotation.z = t * 0.22;

    // Volumetric God-Rays & Gap Flare
    godRayUniforms.uTime.value = t;
    godRayUniforms.uOpacity.value = state.godRayOpacity;
    gapFlareUniforms.uTime.value = t;
    gapFlareUniforms.uOpacity.value = state.gapFlareOpacity;

    // Voxel Clouds Below Island
    if (cloudGroupRef.current) {
      const children = cloudGroupRef.current.children;
      for (let i = 0; i < children.length && i < cloudSpecs.length; i++) {
        const cs = cloudSpecs[i];
        const ang = cs.angle + cs.speed * t;
        children[i].position.set(Math.cos(ang) * cs.radius, cs.y, Math.sin(ang) * cs.radius);
        children[i].rotation.y = cs.rotY - ang;
      }
    }

    // Subtle Reverse-Gravity Floating Pebbles (Shots 4, 5, 7)
    const updatePebbles = (mesh: THREE.InstancedMesh | null, list: typeof solidPebbles) => {
      if (!mesh) return;
      const active = state.antiGravStrength > 0.01 && !state.showAftermath;
      mesh.visible = active;
      if (!active) return;
      const agT = state.antiGravAgeSec;
      const ceilY = state.mirrorDeckY - 10;
      const dummy = scratch.dummy;
      for (let i = 0; i < list.length; i++) {
        const p = list[i];
        const localT = Math.max(0, agT - p.delay * 0.42);
        const span = Math.max(14, ceilY - p.y0);
        const cycle = (localT * p.riseSpeed) % span;
        const y = p.y0 + cycle;
        const fadeIn = Math.min(1, localT * 1.4);
        const fadeOut = Math.min(1, (span - cycle) / 14);
        const sc = p.size * fadeIn * fadeOut * state.antiGravStrength;
        dummy.position.set(
          p.x + Math.sin(t * 0.9 + p.phase) * 1.8,
          y,
          p.z + Math.cos(t * 0.8 + p.phase) * 1.8
        );
        dummy.rotation.set(p.rotSpeed[0] * t, p.rotSpeed[1] * t, p.rotSpeed[2] * t);
        dummy.scale.setScalar(Math.max(0.001, sc));
        dummy.updateMatrix();
        mesh.setMatrixAt(i, dummy.matrix);
      }
      mesh.instanceMatrix.needsUpdate = true;
    };
    updatePebbles(antiGravSolidRef.current, solidPebbles);
    updatePebbles(antiGravEmberRef.current, emberPebbles);

    // Zero-G Floating Ruin Chunks & 3800 Voxel Debris (Shots 8 & 9 — Nothing Left Except Floating Debris!)
    if (state.showAftermath) {
      const aT = state.aftermathAgeSec;
      for (let i = 0; i < bundle.aftermathChunks.length; i++) {
        const m = ruinRefs.current[i];
        if (!m) continue;
        const ch = bundle.aftermathChunks[i];
        const bob = Math.sin(aT * 0.48 + ch.phase) * ch.bobAmp;
        m.position.set(
          ch.basePos[0] + ch.driftVel[0] * aT,
          ch.basePos[1] + ch.driftVel[1] * aT + bob,
          ch.basePos[2] + ch.driftVel[2] * aT
        );
        m.rotation.set(
          ch.baseRot[0] + ch.rotSpeed[0] * aT,
          ch.baseRot[1] + ch.rotSpeed[1] * aT,
          ch.baseRot[2] + ch.rotSpeed[2] * aT
        );
      }

      const updateDebris = (mesh: THREE.InstancedMesh | null, list: typeof solidDebris) => {
        if (!mesh) return;
        const dummy = scratch.dummy;
        for (let i = 0; i < list.length; i++) {
          const d = list[i];
          const bobX = Math.sin(aT * 0.4 + d.phase) * 1.4;
          const bobY = Math.cos(aT * 0.52 + d.phase * 1.2) * 1.2;
          const bobZ = Math.cos(aT * 0.36 + d.phase * 0.8) * 1.4;
          dummy.position.set(
            d.basePos[0] + d.driftVel[0] * aT + bobX,
            d.basePos[1] + d.driftVel[1] * aT + bobY,
            d.basePos[2] + d.driftVel[2] * aT + bobZ
          );
          dummy.rotation.set(
            d.rot[0] + d.rotSpeed[0] * aT,
            d.rot[1] + d.rotSpeed[1] * aT,
            d.rot[2] + d.rotSpeed[2] * aT
          );
          dummy.scale.setScalar(d.size);
          dummy.updateMatrix();
          mesh.setMatrixAt(i, dummy.matrix);
        }
        mesh.instanceMatrix.needsUpdate = true;
      };
      updateDebris(debrisSolidRef.current, solidDebris);
      updateDebris(debrisEmberRef.current, emberDebris);
    }

    scratch.caOffset.set(state.chromaticOffset, state.chromaticOffset * 0.85);
  }, [
    state,
    camera,
    scene,
    skyUniforms,
    portalUniforms,
    portalRings,
    portalShards,
    godRayUniforms,
    gapFlareUniforms,
    mirrorVoxelMat,
    portalClipPlane,
    cloudMat,
    cloudSpecs,
    solidPebbles,
    emberPebbles,
    solidDebris,
    emberDebris,
    bundle.aftermathChunks,
    scratch,
  ]);

  const gapY = state.mirrorDeckY * 0.5;

  return (
    <>
      {/* Sky Dome */}
      <mesh ref={skyMeshRef} frustumCulled={false} material={skyMat}>
        <sphereGeometry args={[3200, 32, 20]} />
      </mesh>

      {/* Complex Multi-Light Cinema Rig */}
      <directionalLight
        ref={sunLightRef}
        position={[-310, 128, -240]}
        intensity={2.35}
        color="#ff994c"
        castShadow
        shadow-mapSize-width={2048}
        shadow-mapSize-height={2048}
        shadow-camera-near={40}
        shadow-camera-far={1050}
        shadow-camera-left={-310}
        shadow-camera-right={310}
        shadow-camera-top={310}
        shadow-camera-bottom={-310}
        shadow-bias={-0.0004}
        shadow-normalBias={0.14}
      />
      <hemisphereLight ref={hemiLightRef} args={["#f29f7e", "#2c2038", 0.56]} />
      <directionalLight ref={rimLightRef} position={[260, 145, -310]} intensity={0.6} color="#ff7828" />
      <pointLight ref={portalPointRef} position={[0, 392, 0]} color="#ff6b1a" distance={840} decay={1.25} intensity={0} />
      <pointLight ref={gapPointRef} position={[74, 43, 72]} color="#ff8a2a" distance={260} decay={1.35} intensity={0} />

      {/* Voxel Clouds Far Below */}
      <group ref={cloudGroupRef}>
        {cloudSpecs.map((cs, i) => (
          <mesh
            key={i}
            geometry={bundle.cloudGeometries[cs.idx]}
            material={cloudMat}
            scale={cs.sc}
          />
        ))}
      </group>

      {/* Main HCMUE Floating Voxel Island (214 real shapes) */}
      <group visible={state.showMainIsland}>
        {bundle.mainMeshes.map((m) => (
          <mesh
            key={m.id}
            geometry={m.geometry}
            material={mainVoxelMat}
            position={m.origin}
            castShadow={m.castShadow}
            receiveShadow
          />
        ))}
      </group>

      {/* 1:1 Upside-Down Mirror HCMUE Island (214 real mirrored shapes, clipped cleanly by portal plane) */}
      <group ref={mirrorRootRef} visible={state.showMirrorIsland}>
        {bundle.mirrorMeshes.map((m) => (
          <mesh
            key={m.id}
            geometry={m.geometry}
            material={mirrorVoxelMat}
            position={m.origin}
            castShadow={m.castShadow}
            receiveShadow
          />
        ))}
      </group>

      {/* Overhead Horizontal Void-Black & Burnt-Orange Portal at y = 420m */}
      <group ref={portalRootRef} position={[0, PORTAL_Y, 0]} rotation={[Math.PI / 2, 0, 0]} visible={state.showPortal}>
        <mesh material={portalDiscMat}>
          <circleGeometry args={[355, 72]} />
        </mesh>
        {portalRings.map((ring, idx) => (
          <primitive key={idx} object={ring} />
        ))}
        <primitive object={portalShards} />
      </group>

      {/* Volumetric God-Ray Cones Streaming Downward from Overhead Portal */}
      <group position={[0, PORTAL_Y - 228, 0]} visible={state.godRayOpacity > 0.01}>
        <mesh material={godRayMat}>
          <cylinderGeometry args={[260, 440, 420, 48, 1, true]} />
        </mesh>
        <mesh material={godRayMat} rotation={[0, 1.1, 0]}>
          <cylinderGeometry args={[175, 340, 415, 48, 1, true]} />
        </mesh>
      </group>

      {/* Blazing Horizontal Light Shaft Across the HCMUE Block C Climax Gap (Shot 7) */}
      <group position={[74, gapY, 72]} visible={state.gapFlareOpacity > 0.01}>
        <mesh material={gapFlareMat} rotation={[0, Math.PI * 0.5, 0]}>
          <planeGeometry args={[280, 46]} />
        </mesh>
        <mesh material={gapFlareMat} rotation={[0, Math.PI * 0.18, 0]}>
          <planeGeometry args={[280, 46]} />
        </mesh>
        <mesh material={gapFlareMat} rotation={[0, -Math.PI * 0.25, 0]}>
          <planeGeometry args={[280, 46]} />
        </mesh>
      </group>

      {/* Subtle Reverse-Gravity Floating Pebbles & Embers */}
      <instancedMesh
        ref={antiGravSolidRef}
        args={[UNIT_BOX, solidDebrisMat, Math.max(1, solidPebbles.length)]}
        frustumCulled={false}
      />
      <instancedMesh
        ref={antiGravEmberRef}
        args={[UNIT_BOX, emberDebrisMat, Math.max(1, emberPebbles.length)]}
        frustumCulled={false}
      />

      {/* Permanent Zero-G Aftermath Graveyard (240 Real Shattered HCMUE Chunks + 3800 Floating Voxels) */}
      <group visible={state.showAftermath}>
        {bundle.aftermathChunks.map((ch, idx) => (
          <mesh
            key={idx}
            ref={(el) => {
              ruinRefs.current[idx] = el;
            }}
            geometry={ch.geometry}
            material={mainVoxelMat}
            receiveShadow
          />
        ))}
        <instancedMesh
          ref={debrisSolidRef}
          args={[UNIT_BOX, solidDebrisMat, Math.max(1, solidDebris.length)]}
          frustumCulled={false}
        />
        <instancedMesh
          ref={debrisEmberRef}
          args={[UNIT_BOX, emberDebrisMat, Math.max(1, emberDebris.length)]}
          frustumCulled={false}
        />
      </group>

      {/* Cinema HDR Post-Processing: N8AO + MipmapBlur Bloom + AgX + Chromatic Aberration + Vignette */}
      <EffectComposer multisampling={4}>
        <N8AO halfRes aoRadius={2.2} intensity={2.15} distanceFalloff={0.85} color="#090308" />
        <Bloom
          mipmapBlur
          luminanceThreshold={1.06}
          luminanceSmoothing={0.34}
          intensity={state.bloomIntensity}
        />
        <ToneMapping mode={ToneMappingMode.AGX} />
        <ChromaticAberration
          offset={scratch.caOffset}
          radialModulation
          modulationOffset={0.42}
        />
        <Vignette offset={0.28} darkness={state.vignetteDarkness} />
      </EffectComposer>
    </>
  );
};
