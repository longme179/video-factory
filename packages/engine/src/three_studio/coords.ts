import * as THREE from "three";
import type { Vec3 } from "./types";

/**
 * Exact 1:1 Coordinate Bridge matching Blender glTF 2.0 `export_yup=True`:
 *   Blender Z-up `(x, y, z)` -> Three.js Y-up `(x, z, -y)`
 *   Blender front `-Y`       -> Three.js front `+Z`
 */
export function blToThree(p: Vec3): Vec3 {
  return [p[0], p[2], -p[1]];
}

export function blVec(p: Vec3): THREE.Vector3 {
  return new THREE.Vector3(p[0], p[2], -p[1]);
}

/**
 * Blender rotation around Z (`rot_z_deg`, CCW looking from +Z, front=-Y at 0 deg)
 * equals Three.js rotation around Y (`rot_y_rad`, CCW looking from +Y, front=+Z at 0 deg)!
 */
export function blRotZToThreeYRad(rotZDeg: number): number {
  return (rotZDeg * Math.PI) / 180;
}

export function clamp01(x: number): number {
  return Math.max(0, Math.min(1, x));
}

export function smoothstep(x: number): number {
  const u = clamp01(x);
  return u * u * (3 - 2 * u);
}

export function lerp(a: number, b: number, u: number): number {
  return a + (b - a) * clamp01(u);
}

export function lerp3(a: Vec3, b: Vec3, u: number): Vec3 {
  const k = clamp01(u);
  return [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
}

/**
 * Compute exact vertical FOV (degrees) for a 9:16 portrait camera matching Blender's
 * 36mm full-frame sensor width (`sensor_fit = AUTO` -> vertical sensor height = 36mm in portrait!).
 */
export function verticalFovFromLensMm(lensMm: number): number {
  // In Blender portrait (1080x1920), AUTO sensor fits 36mm along the LONGER vertical edge!
  const sensorHeightMm = 36.0;
  return (2 * Math.atan(sensorHeightMm / (2 * Math.max(10, lensMm))) * 180) / Math.PI;
}

// ---------------------------------------------------------------------------
// Port of Studio V2 `directing.py` (Order-Invariant 180° Cinematography!)
// ---------------------------------------------------------------------------
const EYE_H = 1.48;
const PORTRAIT_SENSOR_W_MM = 20.25;

function canonicalSideNormalBL(posA: Vec3, posB: Vec3, camSide: 1 | -1): THREE.Vector3 {
  const p1 = posA[0] < posB[0] || (posA[0] === posB[0] && posA[1] <= posB[1]) ? posA : posB;
  const p2 = p1 === posA ? posB : posA;
  const dx = p2[0] - p1[0];
  const dy = p2[1] - p1[1];
  const len = Math.hypot(dx, dy) || 1;
  const ax = dx / len;
  const ay = dy / len;
  // Perpendicular in Blender XY plane
  const nx = -ay * camSide;
  const ny = ax * camSide;
  return new THREE.Vector3(nx, ny, 0);
}

export interface ResolvedCameraBL {
  locBL: Vec3;
  targetBL: Vec3;
  focusBL: Vec3;
  lensMm: number;
  fstop: number;
}

export function computeShotProfile90BL(
  posA: Vec3,
  posB: Vec3,
  camSide: 1 | -1,
  lensMm: number,
  fstop: number,
  u: number
): ResolvedCameraBL {
  const uc = clamp01(u);
  const midX = 0.5 * (posA[0] + posB[0]);
  const midY = 0.5 * (posA[1] + posB[1]);
  const midZ = 0.5 * (posA[2] + posB[2]) + EYE_H;
  const spacing = Math.hypot(posB[0] - posA[0], posB[1] - posA[1]);
  const side = canonicalSideNormalBL(posA, posB, camSide);
  const neededW = Math.max(2.25, spacing + 0.95);
  const dist = (neededW * lensMm) / PORTRAIT_SENSOR_W_MM - 0.28 * uc;
  return {
    locBL: [midX + side.x * dist, midY + side.y * dist, midZ - 0.1],
    targetBL: [midX, midY, midZ - 0.2],
    focusBL: [midX, midY, midZ],
    lensMm,
    fstop,
  };
}

export function computeShotOTSBL(
  speakerPos: Vec3,
  listenerPos: Vec3,
  camSide: 1 | -1,
  lensMm: number,
  fstop: number,
  u: number
): ResolvedCameraBL {
  const uc = clamp01(u);
  const sx = speakerPos[0];
  const sy = speakerPos[1];
  const sz = speakerPos[2] + EYE_H;
  const lx = listenerPos[0];
  const ly = listenerPos[1];
  const lz = listenerPos[2] + EYE_H;

  const dx = sx - lx;
  const dy = sy - ly;
  const len = Math.hypot(dx, dy) || 1;
  const ux = dx / len;
  const uy = dy / len;
  const side = canonicalSideNormalBL(speakerPos, listenerPos, camSide);

  const bx = lx - ux * 1.05 + side.x * 0.58;
  const by = ly - uy * 1.05 + side.y * 0.58;
  const bz = lz + 0.05;

  const tx = sx - ux * 0.08;
  const ty = sy - uy * 0.08;
  const tz = sz - 0.05;

  const vdx = tx - bx;
  const vdy = ty - by;
  const vdz = tz - bz;
  const vlen = Math.hypot(vdx, vdy, vdz) || 1;
  return {
    locBL: [bx + (vdx / vlen) * 0.24 * uc, by + (vdy / vlen) * 0.24 * uc, bz + (vdz / vlen) * 0.24 * uc],
    targetBL: [tx, ty, tz],
    focusBL: [sx, sy, sz],
    lensMm,
    fstop,
  };
}

export function computeShotCloseupBL(
  subjectPos: Vec3,
  partnerPos: Vec3,
  camSide: 1 | -1,
  lensMm: number,
  fstop: number,
  u: number
): ResolvedCameraBL {
  const uc = clamp01(u);
  const sx = subjectPos[0];
  const sy = subjectPos[1];
  const sz = subjectPos[2] + EYE_H;
  const dx = partnerPos[0] - sx;
  const dy = partnerPos[1] - sy;
  const len = Math.hypot(dx, dy) || 1;
  const px = dx / len;
  const py = dy / len;
  const side = canonicalSideNormalBL(subjectPos, partnerPos, camSide);

  const ang = (32 * Math.PI) / 180;
  const cdx = px * Math.cos(ang) + side.x * Math.sin(ang);
  const cdy = py * Math.cos(ang) + side.y * Math.sin(ang);
  const clen = Math.hypot(cdx, cdy) || 1;
  const dist = 1.92 - 0.2 * uc;

  return {
    locBL: [sx + (cdx / clen) * dist, sy + (cdy / clen) * dist, sz - 0.02],
    targetBL: [sx + px * 0.06, sy + py * 0.06, sz - 0.05],
    focusBL: [sx, sy, sz],
    lensMm,
    fstop,
  };
}

export function computeShotPropInsertBL(
  propPos: Vec3,
  approachXY: [number, number],
  distM: number,
  lensMm: number,
  fstop: number,
  u: number
): ResolvedCameraBL {
  const uc = clamp01(u);
  const len = Math.hypot(approachXY[0], approachXY[1]) || 1;
  const ax = approachXY[0] / len;
  const ay = approachXY[1] / len;
  const dCur = Math.max(0.35, distM - 0.14 * uc);
  return {
    locBL: [propPos[0] + ax * dCur, propPos[1] + ay * dCur, propPos[2] + 0.14],
    targetBL: propPos,
    focusBL: propPos,
    lensMm,
    fstop,
  };
}
