import * as THREE from "three";

export interface VoxelShapeSpec {
  id: string;
  isTerrain: boolean;
  voxelSize: number;
  origin: [number, number, number];
  dims: [number, number, number];
  byteOffset: number;
  byteLength: number;
  solidCount: number;
}

export interface VoxelManifest {
  version: number;
  islandRx: number;
  islandRy: number;
  palette: [r: number, g: number, b: number, kind: number][];
  shapes: VoxelShapeSpec[];
}

export interface BakedIslandMesh {
  id: string;
  isTerrain: boolean;
  origin: [number, number, number];
  geometry: THREE.BufferGeometry;
  castShadow: boolean;
}

export interface FloatingRuinChunk {
  geometry: THREE.BufferGeometry;
  basePos: [number, number, number];
  driftVel: [number, number, number];
  baseRot: [number, number, number];
  rotSpeed: [number, number, number];
  phase: number;
  bobAmp: number;
}

export interface FloatingDebrisSpec {
  basePos: [number, number, number];
  driftVel: [number, number, number];
  rot: [number, number, number];
  rotSpeed: [number, number, number];
  size: number;
  color: [number, number, number];
  emissive: boolean;
  phase: number;
}

export interface AntiGravPebbleSpec {
  x: number;
  y0: number;
  z: number;
  riseSpeed: number;
  delay: number;
  size: number;
  color: [number, number, number];
  emissive: boolean;
  rotSpeed: [number, number, number];
  phase: number;
}

export interface TrailerVoxelBundle {
  manifest: VoxelManifest;
  mainMeshes: BakedIslandMesh[];
  mirrorMeshes: BakedIslandMesh[];
  cloudGeometries: THREE.BufferGeometry[];
  aftermathChunks: FloatingRuinChunk[];
  aftermathDebris: FloatingDebrisSpec[];
  antiGravPebbles: AntiGravPebbleSpec[];
}

const AO_LUT = new Float32Array([0.52, 0.72, 0.87, 1.0]);
const FACE_SHADE = new Float32Array([0.85, 0.80, 1.0, 0.56, 0.90, 0.76]);
const SRGB_TO_LIN = new Float32Array(256);
for (let i = 0; i < 256; i++) {
  const s = i / 255;
  const lin = s <= 0.04045 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
  SRGB_TO_LIN[i] = lin * 255;
}

let maskScratch = new Int32Array(4096);
let posScratch = new Float32Array(65536 * 3);
let normScratch = new Int8Array(65536 * 3);
let colScratch = new Uint8Array(65536 * 3);
let idxScratch = new Uint32Array(98304);

function ensureMask(len: number): Int32Array {
  if (maskScratch.length < len) maskScratch = new Int32Array(Math.max(len, maskScratch.length * 2));
  return maskScratch;
}

function ensureVerts(verts: number): void {
  const needed = verts * 3;
  if (posScratch.length < needed) {
    const cap = Math.max(needed, posScratch.length * 2);
    const np = new Float32Array(cap); np.set(posScratch); posScratch = np;
    const nn = new Int8Array(cap); nn.set(normScratch); normScratch = nn;
    const nc = new Uint8Array(cap); nc.set(colScratch); colScratch = nc;
  }
}

function ensureIdx(count: number): void {
  if (idxScratch.length < count) {
    const ni = new Uint32Array(Math.max(count, idxScratch.length * 2));
    ni.set(idxScratch);
    idxScratch = ni;
  }
}

function makeRng(seed: number): () => number {
  let s = seed >>> 0;
  return () => {
    s ^= s << 13;
    s ^= s >>> 17;
    s ^= s << 5;
    return (s >>> 0) / 4294967296;
  };
}

function hash3(x: number, y: number, z: number): number {
  let n = Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(z, 2147483647);
  n = (n ^ (n >>> 13)) * 1274126177;
  return ((n ^ (n >>> 16)) >>> 0) / 4294967295;
}

function decodeRLE(buf: Uint8Array, byteOffset: number, byteLength: number, outLen: number): Uint8Array {
  const out = new Uint8Array(outLen);
  const view = new DataView(buf.buffer, buf.byteOffset + byteOffset, byteLength);
  let pos = 0;
  let off = 0;
  while (off + 3 <= byteLength && pos < outLen) {
    const run = view.getUint16(off, true);
    const val = view.getUint8(off + 2);
    off += 3;
    if (val !== 0) {
      out.fill(val, pos, Math.min(outLen, pos + run));
    }
    pos += run;
  }
  return out;
}

export function buildGreedyVoxelGeometry(
  data: Uint8Array,
  sx: number,
  sy: number,
  sz: number,
  palette: [r: number, g: number, b: number, kind: number][],
  voxelSize: number,
  offsetX = 0,
  offsetY = 0,
  offsetZ = 0
): THREE.BufferGeometry | null {
  const strideY = sz;
  const strideX = sy * sz;

  const isSolid = (x: number, y: number, z: number): number => {
    if (x < 0 || x >= sx || y < 0 || y >= sy || z < 0 || z >= sz) return 0;
    return data[x * strideX + y * strideY + z] !== 0 ? 1 : 0;
  };
  const vertexAO = (s1: number, s2: number, c: number): number => (s1 && s2 ? 0 : 3 - (s1 + s2 + c));

  let vCount = 0;
  let iCount = 0;
  const dims = [sx, sy, sz];
  const p0 = [0, 0, 0];
  const p1 = [0, 0, 0];
  const p2 = [0, 0, 0];
  const p3 = [0, 0, 0];

  for (let d = 0; d < 3; d++) {
    const u = (d + 1) % 3;
    const v = (d + 2) % 3;
    const uLen = dims[u];
    const vLen = dims[v];
    if (uLen <= 0 || vLen <= 0) continue;

    const mask = ensureMask(uLen * vLen);
    const dStep = d === 0 ? strideX : d === 1 ? strideY : 1;
    const uStep = u === 0 ? strideX : u === 1 ? strideY : 1;
    const vStep = v === 0 ? strideX : v === 1 ? strideY : 1;
    const nVec = [0, 0, 0];

    for (let dir = -1; dir <= 1; dir += 2) {
      nVec[0] = 0; nVec[1] = 0; nVec[2] = 0;
      nVec[d] = dir;
      const faceShade = FACE_SHADE[d * 2 + (dir > 0 ? 0 : 1)];

      for (let slice = 0; slice < dims[d]; slice++) {
        const nbSlice = slice + dir;
        const nbInBounds = nbSlice >= 0 && nbSlice < dims[d];
        const sliceBase = slice * dStep;
        const nbBase = nbSlice * dStep;
        let hasFace = false;

        for (let j = 0; j < vLen; j++) {
          const rowOff = j * uLen;
          const vOff = j * vStep;
          for (let i = 0; i < uLen; i++) {
            const idx = sliceBase + i * uStep + vOff;
            const pid = data[idx];
            if (pid === 0) {
              mask[rowOff + i] = 0;
              continue;
            }
            if (nbInBounds && data[nbBase + i * uStep + vOff] !== 0) {
              mask[rowOff + i] = 0;
              continue;
            }

            let ax = 0, ay = 0, az = 0;
            if (d === 0) { ax = nbSlice; ay = i; az = j; }
            else if (d === 1) { ax = j; ay = nbSlice; az = i; }
            else { ax = i; ay = j; az = nbSlice; }

            let n00 = 0, n10 = 0, n20 = 0, n01 = 0, n21 = 0, n02 = 0, n12 = 0, n22 = 0;
            if (d === 0) {
              n00 = isSolid(ax, ay - 1, az - 1); n10 = isSolid(ax, ay, az - 1); n20 = isSolid(ax, ay + 1, az - 1);
              n01 = isSolid(ax, ay - 1, az);                                    n21 = isSolid(ax, ay + 1, az);
              n02 = isSolid(ax, ay - 1, az + 1); n12 = isSolid(ax, ay, az + 1); n22 = isSolid(ax, ay + 1, az + 1);
            } else if (d === 1) {
              n00 = isSolid(ax - 1, ay, az - 1); n10 = isSolid(ax - 1, ay, az); n20 = isSolid(ax - 1, ay, az + 1);
              n01 = isSolid(ax, ay, az - 1);                                    n21 = isSolid(ax, ay, az + 1);
              n02 = isSolid(ax + 1, ay, az - 1); n12 = isSolid(ax + 1, ay, az); n22 = isSolid(ax + 1, ay, az + 1);
            } else {
              n00 = isSolid(ax - 1, ay - 1, az); n10 = isSolid(ax, ay - 1, az); n20 = isSolid(ax + 1, ay - 1, az);
              n01 = isSolid(ax - 1, ay, az);                                    n21 = isSolid(ax + 1, ay, az);
              n02 = isSolid(ax - 1, ay + 1, az); n12 = isSolid(ax, ay + 1, az); n22 = isSolid(ax + 1, ay + 1, az);
            }

            const ao0 = vertexAO(n01, n10, n00);
            const ao1 = vertexAO(n21, n10, n20);
            const ao2 = vertexAO(n21, n12, n22);
            const ao3 = vertexAO(n01, n12, n02);
            mask[rowOff + i] = (pid << 8) | (ao0 << 6) | (ao1 << 4) | (ao2 << 2) | ao3;
            hasFace = true;
          }
        }

        if (!hasFace) continue;

        for (let j = 0; j < vLen; j++) {
          for (let i = 0; i < uLen; ) {
            const key = mask[j * uLen + i];
            if (key === 0) { i++; continue; }

            let w = 1;
            while (i + w < uLen && mask[j * uLen + i + w] === key) w++;

            let h = 1;
            outer: while (j + h < vLen) {
              const rowOff = (j + h) * uLen + i;
              for (let k = 0; k < w; k++) {
                if (mask[rowOff + k] !== key) break outer;
              }
              h++;
            }

            for (let dj = 0; dj < h; dj++) {
              const rowOff = (j + dj) * uLen + i;
              for (let di = 0; di < w; di++) mask[rowOff + di] = 0;
            }

            const pid = key >>> 8;
            const ao0 = AO_LUT[(key >>> 6) & 3] * faceShade;
            const ao1 = AO_LUT[(key >>> 4) & 3] * faceShade;
            const ao2 = AO_LUT[(key >>> 2) & 3] * faceShade;
            const ao3 = AO_LUT[key & 3] * faceShade;

            const pal = palette[pid] ?? [190, 185, 178, 0];
            const pr = SRGB_TO_LIN[pal[0] & 255];
            const pg = SRGB_TO_LIN[pal[1] & 255];
            const pb = SRGB_TO_LIN[pal[2] & 255];

            const dPos = (slice + (dir > 0 ? 1 : 0)) * voxelSize;
            const u0Pos = i * voxelSize;
            const u1Pos = (i + w) * voxelSize;
            const v0Pos = j * voxelSize;
            const v1Pos = (j + h) * voxelSize;

            p0[d] = dPos; p0[u] = u0Pos; p0[v] = v0Pos;
            p1[d] = dPos; p1[u] = u1Pos; p1[v] = v0Pos;
            p2[d] = dPos; p2[u] = u1Pos; p2[v] = v1Pos;
            p3[d] = dPos; p3[u] = u0Pos; p3[v] = v1Pos;

            ensureVerts(vCount + 4);
            ensureIdx(iCount + 6);

            const baseV = vCount;
            const pOff = baseV * 3;
            posScratch[pOff] = p0[0] + offsetX; posScratch[pOff + 1] = p0[1] + offsetY; posScratch[pOff + 2] = p0[2] + offsetZ;
            posScratch[pOff + 3] = p1[0] + offsetX; posScratch[pOff + 4] = p1[1] + offsetY; posScratch[pOff + 5] = p1[2] + offsetZ;
            posScratch[pOff + 6] = p2[0] + offsetX; posScratch[pOff + 7] = p2[1] + offsetY; posScratch[pOff + 8] = p2[2] + offsetZ;
            posScratch[pOff + 9] = p3[0] + offsetX; posScratch[pOff + 10] = p3[1] + offsetY; posScratch[pOff + 11] = p3[2] + offsetZ;

            const nx8 = nVec[0] * 127;
            const ny8 = nVec[1] * 127;
            const nz8 = nVec[2] * 127;
            for (let k = 0; k < 4; k++) {
              const no = pOff + k * 3;
              normScratch[no] = nx8;
              normScratch[no + 1] = ny8;
              normScratch[no + 2] = nz8;
            }

            colScratch[pOff] = Math.min(255, Math.round(pr * ao0));
            colScratch[pOff + 1] = Math.min(255, Math.round(pg * ao0));
            colScratch[pOff + 2] = Math.min(255, Math.round(pb * ao0));
            colScratch[pOff + 3] = Math.min(255, Math.round(pr * ao1));
            colScratch[pOff + 4] = Math.min(255, Math.round(pg * ao1));
            colScratch[pOff + 5] = Math.min(255, Math.round(pb * ao1));
            colScratch[pOff + 6] = Math.min(255, Math.round(pr * ao2));
            colScratch[pOff + 7] = Math.min(255, Math.round(pg * ao2));
            colScratch[pOff + 8] = Math.min(255, Math.round(pb * ao2));
            colScratch[pOff + 9] = Math.min(255, Math.round(pr * ao3));
            colScratch[pOff + 10] = Math.min(255, Math.round(pg * ao3));
            colScratch[pOff + 11] = Math.min(255, Math.round(pb * ao3));
            vCount += 4;

            const flipDiag = ao0 + ao2 < ao1 + ao3;
            if (dir > 0) {
              if (flipDiag) {
                idxScratch[iCount] = baseV + 1; idxScratch[iCount + 1] = baseV + 2; idxScratch[iCount + 2] = baseV + 3;
                idxScratch[iCount + 3] = baseV + 1; idxScratch[iCount + 4] = baseV + 3; idxScratch[iCount + 5] = baseV;
              } else {
                idxScratch[iCount] = baseV; idxScratch[iCount + 1] = baseV + 1; idxScratch[iCount + 2] = baseV + 2;
                idxScratch[iCount + 3] = baseV; idxScratch[iCount + 4] = baseV + 2; idxScratch[iCount + 5] = baseV + 3;
              }
            } else {
              if (flipDiag) {
                idxScratch[iCount] = baseV + 1; idxScratch[iCount + 1] = baseV + 3; idxScratch[iCount + 2] = baseV + 2;
                idxScratch[iCount + 3] = baseV + 1; idxScratch[iCount + 4] = baseV; idxScratch[iCount + 5] = baseV + 3;
              } else {
                idxScratch[iCount] = baseV; idxScratch[iCount + 1] = baseV + 2; idxScratch[iCount + 2] = baseV + 1;
                idxScratch[iCount + 3] = baseV; idxScratch[iCount + 4] = baseV + 3; idxScratch[iCount + 5] = baseV + 2;
              }
            }
            iCount += 6;
            i += w;
          }
        }
      }
    }
  }

  if (vCount === 0) return null;
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(posScratch.slice(0, vCount * 3), 3));
  geo.setAttribute("normal", new THREE.BufferAttribute(normScratch.slice(0, vCount * 3), 3, true));
  geo.setAttribute("color", new THREE.BufferAttribute(colScratch.slice(0, vCount * 3), 3, true));
  const indexArr = vCount <= 65535 ? new Uint16Array(idxScratch.subarray(0, iCount)) : idxScratch.slice(0, iCount);
  geo.setIndex(new THREE.BufferAttribute(indexArr, 1));
  geo.computeBoundingBox();
  geo.computeBoundingSphere();
  return geo;
}

function cloneMirroredGeometryY(srcGeo: THREE.BufferGeometry, heightM: number): THREE.BufferGeometry {
  const geo = new THREE.BufferGeometry();
  const srcPos = srcGeo.getAttribute("position") as THREE.BufferAttribute;
  const posArr = new Float32Array(srcPos.array.length);
  posArr.set(srcPos.array as Float32Array);
  for (let i = 1; i < posArr.length; i += 3) posArr[i] = heightM - posArr[i];
  geo.setAttribute("position", new THREE.BufferAttribute(posArr, 3));

  const srcNorm = srcGeo.getAttribute("normal") as THREE.BufferAttribute;
  const normArr = new Int8Array(srcNorm.array.length);
  normArr.set(srcNorm.array as Int8Array);
  for (let i = 1; i < normArr.length; i += 3) normArr[i] = -normArr[i];
  geo.setAttribute("normal", new THREE.BufferAttribute(normArr, 3, true));

  const srcCol = srcGeo.getAttribute("color");
  if (srcCol) geo.setAttribute("color", srcCol);

  const srcIdx = srcGeo.getIndex();
  if (srcIdx) {
    const arr = srcIdx.array;
    const idxCopy = arr instanceof Uint32Array ? new Uint32Array(arr.length) : new Uint16Array(arr.length);
    idxCopy.set(arr);
    for (let k = 0; k + 2 < idxCopy.length; k += 3) {
      const tmp = idxCopy[k + 1];
      idxCopy[k + 1] = idxCopy[k + 2];
      idxCopy[k + 2] = tmp;
    }
    geo.setIndex(new THREE.BufferAttribute(idxCopy, 1));
  }

  if (srcGeo.boundingBox) {
    const bb = srcGeo.boundingBox;
    geo.boundingBox = new THREE.Box3(
      new THREE.Vector3(bb.min.x, heightM - bb.max.y, bb.min.z),
      new THREE.Vector3(bb.max.x, heightM - bb.min.y, bb.max.z)
    );
  }
  if (srcGeo.boundingSphere) {
    const bs = srcGeo.boundingSphere;
    geo.boundingSphere = new THREE.Sphere(
      new THREE.Vector3(bs.center.x, heightM - bs.center.y, bs.center.z),
      bs.radius
    );
  }
  return geo;
}

function buildCloudGeometries(): THREE.BufferGeometry[] {
  const cloudPal: [number, number, number, number][] = [
    [0, 0, 0, 0],
    [248, 246, 250, 0],
    [224, 228, 240, 0],
    [194, 200, 218, 0],
  ];
  const templates: THREE.BufferGeometry[] = [];
  for (let t = 0; t < 4; t++) {
    const sx = 18 + (t % 2) * 6;
    const sy = 6;
    const sz = 14 + ((t + 1) % 2) * 4;
    const grid = new Uint8Array(sx * sy * sz);
    const strideY = sz;
    const strideX = sy * sz;
    const puffs = 5 + (t % 3);
    for (let p = 0; p < puffs; p++) {
      const px = 3 + (((p * 7 + t * 5) % 10) / 10) * (sx - 6);
      const pz = 3 + (((p * 11 + t * 3) % 10) / 10) * (sz - 6);
      const radX = 3.2 + ((p + t) % 3) * 1.4;
      const radZ = 2.8 + ((p * 2 + t) % 3) * 1.2;
      const hTop = 2.4 + ((p + t * 2) % 3) * 1.1;
      for (let x = 0; x < sx; x++) {
        for (let y = 0; y < sy; y++) {
          for (let z = 0; z < sz; z++) {
            const nx = (x + 0.5 - px) / radX;
            const nz = (z + 0.5 - pz) / radZ;
            const ny = Math.max(0, y / hTop);
            if (nx * nx + nz * nz + ny * ny * 1.1 <= 1.0) {
              grid[x * strideX + y * strideY + z] = y === 0 ? 3 : y >= hTop - 1.1 ? 1 : 2;
            }
          }
        }
      }
    }
    const vs = 4.6;
    const geo = buildGreedyVoxelGeometry(grid, sx, sy, sz, cloudPal, vs, -sx * vs * 0.5, -sy * vs * 0.5, -sz * vs * 0.5);
    if (geo) templates.push(geo);
  }
  return templates;
}

function extractSeededRuinChunk(
  data: Uint8Array,
  sp: VoxelShapeSpec,
  palette: [number, number, number, number][],
  rng: () => number,
  isInverted: boolean
): FloatingRuinChunk | null {
  const [sx, sy, sz] = sp.dims;
  const strideY = sz;
  const strideX = sy * sz;

  let seedX = -1, seedY = -1, seedZ = -1;
  for (let tries = 0; tries < 36; tries++) {
    const tx = Math.floor(rng() * sx);
    const ty = Math.floor(rng() * sy);
    const tz = Math.floor(rng() * sz);
    if (data[tx * strideX + ty * strideY + tz] !== 0) {
      seedX = tx; seedY = ty; seedZ = tz;
      break;
    }
  }
  if (seedX < 0) return null;

  const isTerr = sp.isTerrain;
  const rx = isTerr ? 3 + Math.floor(rng() * 3) : 5 + Math.floor(rng() * 6);
  const ry = isTerr ? 3 + Math.floor(rng() * 3) : 5 + Math.floor(rng() * 5);
  const rz = isTerr ? 3 + Math.floor(rng() * 3) : 5 + Math.floor(rng() * 6);

  const x0 = Math.max(0, seedX - rx);
  const x1 = Math.min(sx - 1, seedX + rx);
  const y0 = Math.max(0, seedY - ry);
  const y1 = Math.min(sy - 1, seedY + ry);
  const z0 = Math.max(0, seedZ - rz);
  const z1 = Math.min(sz - 1, seedZ + rz);

  const dxLen = x1 - x0 + 1;
  const dyLen = y1 - y0 + 1;
  const dzLen = z1 - z0 + 1;
  const sub = new Uint8Array(dxLen * dyLen * dzLen);
  const subStrideY = dzLen;
  const subStrideX = dyLen * dzLen;
  const invRx = 1 / Math.max(1, rx);
  const invRy = 1 / Math.max(1, ry);
  const invRz = 1 / Math.max(1, rz);

  let solid = 0;
  for (let x = x0; x <= x1; x++) {
    const nx = (x - seedX) * invRx;
    for (let y = y0; y <= y1; y++) {
      const ny = (y - seedY) * invRy;
      for (let z = z0; z <= z1; z++) {
        const pid = data[x * strideX + y * strideY + z];
        if (pid === 0) continue;
        const nz = (z - seedZ) * invRz;
        if (Math.hypot(nx, ny, nz) > 0.72 + 0.44 * hash3(x, y, z)) continue;
        sub[(x - x0) * subStrideX + (y - y0) * subStrideY + (z - z0)] = pid;
        solid++;
      }
    }
  }
  if (solid < 18) return null;

  const vs = sp.voxelSize * (isTerr ? 1.05 : 1.38);
  const geo = buildGreedyVoxelGeometry(
    sub, dxLen, dyLen, dzLen, palette, vs,
    -dxLen * vs * 0.5, -dyLen * vs * 0.5, -dzLen * vs * 0.5
  );
  if (!geo) return null;

  const wx = sp.origin[0] + seedX * sp.voxelSize;
  const wy = sp.origin[1] + seedY * sp.voxelSize;
  const wz = sp.origin[2] + seedZ * sp.voxelSize;

  // Concentrate visually dramatic hero ruins around camera flight corridor [0..180, -35..115, -140..210]
  const spreadX = wx * 0.8 + (rng() - 0.5) * 44;
  const spreadY = (isInverted ? 68 - wy * 0.45 : wy * 0.6 + 8) + (rng() - 0.35) * 78;
  const spreadZ = wz * 0.8 + (rng() - 0.5) * 44;

  const rLen = Math.max(1, Math.hypot(spreadX, spreadZ));
  const outSpd = 0.7 + rng() * 1.6;
  return {
    geometry: geo,
    basePos: [spreadX, spreadY, spreadZ],
    driftVel: [(spreadX / rLen) * outSpd, (rng() - 0.45) * 0.9, (spreadZ / rLen) * outSpd],
    baseRot: [
      (isInverted ? Math.PI : 0) + (rng() - 0.5) * 1.4,
      rng() * Math.PI * 2,
      (rng() - 0.5) * 1.4,
    ],
    rotSpeed: [(rng() - 0.5) * 0.16, (rng() - 0.5) * 0.18, (rng() - 0.5) * 0.14],
    phase: rng() * Math.PI * 2,
    bobAmp: 1.2 + rng() * 2.4,
  };
}

let cachedPromise: Promise<TrailerVoxelBundle> | null = null;

export function loadTrailerVoxelBundle(manifestUrl: string, binUrl: string): Promise<TrailerVoxelBundle> {
  if (cachedPromise) return cachedPromise;
  cachedPromise = (async () => {
    const [mResp, bResp] = await Promise.all([fetch(manifestUrl), fetch(binUrl)]);
    if (!mResp.ok || !bResp.ok) {
      throw new Error(`Failed to fetch voxel assets: ${mResp.status} / ${bResp.status}`);
    }
    const manifest = (await mResp.json()) as VoxelManifest;
    const binBytes = new Uint8Array(await bResp.arrayBuffer());

    const rng = makeRng(20261230);
    const mainMeshes: BakedIslandMesh[] = [];
    const mirrorMeshes: BakedIslandMesh[] = [];
    const aftermathChunks: FloatingRuinChunk[] = [];
    const aftermathDebris: FloatingDebrisSpec[] = [];
    const antiGravPebbles: AntiGravPebbleSpec[] = [];

    for (let i = 0; i < manifest.shapes.length; i++) {
      const sp = manifest.shapes[i];
      const [sx, sy, sz] = sp.dims;
      const decoded = decodeRLE(binBytes, sp.byteOffset, sp.byteLength, sx * sy * sz);
      const geo = buildGreedyVoxelGeometry(decoded, sx, sy, sz, manifest.palette, sp.voxelSize);
      if (!geo) continue;

      const castShadow = !sp.isTerrain || sp.voxelSize < 1.5;
      mainMeshes.push({
        id: sp.id,
        isTerrain: sp.isTerrain,
        origin: [sp.origin[0], sp.origin[1], sp.origin[2]],
        geometry: geo,
        castShadow,
      });

      const heightM = sy * sp.voxelSize;
      const mirrorGeo = cloneMirroredGeometryY(geo, heightM);
      mirrorMeshes.push({
        id: `Mirror_${sp.id}`,
        isTerrain: sp.isTerrain,
        origin: [sp.origin[0], -(sp.origin[1] + heightM), sp.origin[2]],
        geometry: mirrorGeo,
        castShadow,
      });

      // Extract real multi-voxel ruin chunks for Shot 8 & 9 aftermath
      const wantNormal = aftermathChunks.length < 235;
      if (wantNormal) {
        const c1 = extractSeededRuinChunk(decoded, sp, manifest.palette, rng, false);
        if (c1) aftermathChunks.push(c1);
        if (i % 3 === 0 && aftermathChunks.length < 245) {
          const c2 = extractSeededRuinChunk(decoded, sp, manifest.palette, rng, true);
          if (c2) aftermathChunks.push(c2);
        }
      }

      // Sample real palette colors for floating zero-G debris & anti-gravity pebbles
      const strideY = sz;
      const strideX = sy * sz;
      const debrisPerShape = sp.isTerrain ? 22 : 16;
      let dSpawned = 0;
      for (let t = 0; t < debrisPerShape * 4 && dSpawned < debrisPerShape; t++) {
        const rx = Math.floor(rng() * sx);
        const ry = Math.floor(rng() * sy);
        const rz = Math.floor(rng() * sz);
        const pid = decoded[rx * strideX + ry * strideY + rz];
        if (pid === 0) continue;
        const pal = manifest.palette[pid] ?? [180, 175, 168, 0];
        const wx = sp.origin[0] + (rx + 0.5) * sp.voxelSize;
        const wy = sp.origin[1] + (ry + 0.5) * sp.voxelSize;
        const wz = sp.origin[2] + (rz + 0.5) * sp.voxelSize;
        const isEmber = rng() < 0.16;
        const rLen = Math.max(1, Math.hypot(wx, wz));
        aftermathDebris.push({
          basePos: [
            wx * 0.92 + (rng() - 0.5) * 65,
            wy * 0.8 + (rng() - 0.42) * 145,
            wz * 0.92 + (rng() - 0.5) * 65,
          ],
          driftVel: [(wx / rLen) * (0.8 + rng() * 2.0), (rng() - 0.45) * 1.4, (wz / rLen) * (0.8 + rng() * 2.0)],
          rot: [rng() * 6.28, rng() * 6.28, rng() * 6.28],
          rotSpeed: [(rng() - 0.5) * 0.8, (rng() - 0.5) * 0.8, (rng() - 0.5) * 0.8],
          size: isEmber ? 0.55 + rng() * 0.75 : 0.48 + rng() * 1.25,
          color: isEmber ? [2.8, 1.05, 0.22] : [pal[0] / 255, pal[1] / 255, pal[2] / 255],
          emissive: isEmber,
          phase: rng() * 6.28,
        });
        dSpawned++;
      }

      // Sample courtyard & campus surface pebbles for Shot 5–7 reverse gravity
      if (!sp.isTerrain && antiGravPebbles.length < 750) {
        for (let p = 0; p < 5; p++) {
          const rx = Math.floor(rng() * sx);
          const rz = Math.floor(rng() * sz);
          for (let ry = sy - 1; ry >= 0; ry--) {
            const pid = decoded[rx * strideX + ry * strideY + rz];
            if (pid !== 0) {
              const pal = manifest.palette[pid] ?? [180, 175, 168, 0];
              const isEmber = rng() < 0.22;
              antiGravPebbles.push({
                x: sp.origin[0] + (rx + 0.5) * sp.voxelSize,
                y0: sp.origin[1] + (ry + 1.0) * sp.voxelSize,
                z: sp.origin[2] + (rz + 0.5) * sp.voxelSize,
                riseSpeed: 3.2 + rng() * 6.8,
                delay: rng() * 6.5,
                size: isEmber ? 0.35 + rng() * 0.45 : 0.38 + rng() * 0.65,
                color: isEmber ? [2.6, 0.95, 0.18] : [pal[0] / 255, pal[1] / 255, pal[2] / 255],
                emissive: isEmber,
                rotSpeed: [(rng() - 0.5) * 1.4, (rng() - 0.5) * 1.4, (rng() - 0.5) * 1.4],
                phase: rng() * 6.28,
              });
              break;
            }
          }
        }
      }
    }

    // Add curated hero floating pebbles right inside HCMUE Parking Yard (Shot 4), Front Gate / Block A, and Block C roof gap (Shot 7)!
    for (let k = 0; k < 240; k++) {
      const isEmber = rng() < 0.34;
      const zone = k % 3;
      const px = zone === 0 ? 28 + (rng() - 0.5) * 62 : zone === 1 ? 74 + (rng() - 0.5) * 58 : 34 + (rng() - 0.5) * 68;
      const py = zone === 0 ? 2 + rng() * 24 : zone === 1 ? 26 + rng() * 20 : 3 + rng() * 22;
      const pz = zone === 0 ? 72 + (rng() - 0.5) * 28 : zone === 1 ? 72 + (rng() - 0.5) * 44 : 118 + (rng() - 0.5) * 32;
      antiGravPebbles.push({
        x: px,
        y0: py,
        z: pz,
        riseSpeed: zone === 1 ? 2.1 + rng() * 3.2 : 3.8 + rng() * 5.8,
        delay: rng() * 3.0,
        size: isEmber ? 0.32 + rng() * 0.44 : 0.4 + rng() * 0.72,
        color: isEmber ? [3.2, 1.15, 0.22] : [0.78, 0.74, 0.68],
        emissive: isEmber,
        rotSpeed: [(rng() - 0.5) * 1.6, (rng() - 0.5) * 1.6, (rng() - 0.5) * 1.6],
        phase: rng() * 6.28,
      });
    }

    // Extra foreground bricks, green leaves, and embers rising right in front of 280 An Duong Vuong Gate & Block A for Hook-B Frame 0
    for (let k = 0; k < 96; k++) {
      const kind = k % 3;
      const isEmber = kind === 2;
      const col: [number, number, number] = isEmber
        ? [3.1, 1.12, 0.24]
        : kind === 1
        ? [0.22 + rng() * 0.14, 0.46 + rng() * 0.18, 0.18 + rng() * 0.1]
        : [0.76 + rng() * 0.14, 0.72 + rng() * 0.12, 0.66 + rng() * 0.12];
      antiGravPebbles.push({
        x: 6 + rng() * 42,
        y0: 1.5 + rng() * 14,
        z: 108 + rng() * 30,
        riseSpeed: 3.4 + rng() * 4.8,
        delay: rng() * 2.2,
        size: isEmber ? 0.24 + rng() * 0.32 : 0.32 + rng() * 0.48,
        color: col,
        emissive: isEmber,
        rotSpeed: [(rng() - 0.5) * 1.8, (rng() - 0.5) * 1.8, (rng() - 0.5) * 1.8],
        phase: rng() * 6.28,
      });
    }

    const cloudGeometries = buildCloudGeometries();

    return {
      manifest,
      mainMeshes,
      mirrorMeshes,
      cloudGeometries,
      aftermathChunks,
      aftermathDebris,
      antiGravPebbles,
    };
  })();
  return cachedPromise;
}
