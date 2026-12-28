import * as THREE from "three";
import { staticFile } from "remotion";

export interface FaceLayerParams {
  eyePalette: string;
  pupilVariant: "normal" | "tiny";
  lookX: number; // [-1..+1]
  lookY: number; // [-1..+1]
  lid: string;
  brow: string;
  mouth: string;
  fx: "blush" | "sweat" | "silver_glow" | "gold_glow" | "crimson_glow" | "none";
  fxStrength: number;
}

const IMAGE_CACHE = new Map<string, HTMLImageElement>();
const PENDING_CACHE = new Map<string, Promise<HTMLImageElement>>();

function loadSprite(relPath: string): Promise<HTMLImageElement> {
  const cached = IMAGE_CACHE.get(relPath);
  if (cached) return Promise.resolve(cached);
  const pending = PENDING_CACHE.get(relPath);
  if (pending) return pending;

  const p = new Promise<HTMLImageElement>((resolve, reject) => {
    const img = new Image();
    img.crossOrigin = "anonymous";
    img.onload = () => {
      IMAGE_CACHE.set(relPath, img);
      resolve(img);
    };
    img.onerror = (e) => reject(new Error(`Failed to load face sprite ${relPath}: ${String(e)}`));
    img.src = staticFile(`three_studio/${relPath}`);
  });
  PENDING_CACHE.set(relPath, p);
  return p;
}

const ALL_FACE_SPRITES: string[] = [
  "face_layers/sclera/default.png",
  ...["teal", "amber", "steel", "cobalt", "warm_brown", "gold"].flatMap((p) => [
    `face_layers/iris/${p}_normal.png`,
    `face_layers/iris/${p}_tiny.png`,
  ]),
  ...["open", "half_smug", "half_tired", "closed_blink", "happy_crescent"].map(
    (l) => `face_layers/lids/${l}.png`
  ),
  ...["neutral", "happy", "worried", "angry", "smug", "shock", "sad", "deadpan"].map(
    (b) => `face_layers/brows/${b}.png`
  ),
  ...["closed", "A", "E", "I", "O", "U", "F", "M", "smile", "smirk", "frown", "shock_O"].map(
    (m) => `face_layers/mouths/${m}.png`
  ),
  "face_layers/fx/blush.png",
  "face_layers/fx/sweat.png",
  "faces/cat_smug.png",
  "faces/cat_curious.png",
  "faces/cat_panic.png",
];

let preloadPromise: Promise<void> | null = null;

export function preloadAllFaceSprites(): Promise<void> {
  if (!preloadPromise) {
    preloadPromise = Promise.all(ALL_FACE_SPRITES.map((s) => loadSprite(s).catch(() => null))).then(
      () => undefined
    );
  }
  return preloadPromise;
}

/** Natural studio automatic blink (~every 3.4s: 3f close, 2f hold, 3f open @ 30fps). */
export function naturalBlinkLid(frame: number, seedOffset: number, baseLid: string): string {
  if (baseLid === "closed_blink" || baseLid === "happy_crescent") return baseLid;
  const period = 102; // 3.4s @ 30fps
  const ph = (frame + seedOffset * 17) % period;
  if (ph >= 0 && ph <= 4) return "closed_blink";
  return baseLid;
}

/**
 * Composite all 4 Studio V2 facial layers into a crisp 512x512 CanvasTexture with
 * clamped pupil darting (`lookX`, `lookY`), blinking lids, brows, WAV lip-sync visemes, and FX!
 */
export function drawFaceCanvas(
  ctx: CanvasRenderingContext2D,
  size: number,
  params: FaceLayerParams
): void {
  ctx.clearRect(0, 0, size, size);

  const sclera = IMAGE_CACHE.get("face_layers/sclera/default.png");
  const iris = IMAGE_CACHE.get(`face_layers/iris/${params.eyePalette}_${params.pupilVariant}.png`);
  const lid = IMAGE_CACHE.get(`face_layers/lids/${params.lid}.png`);
  const brow = IMAGE_CACHE.get(`face_layers/brows/${params.brow}.png`);
  const mouth = IMAGE_CACHE.get(`face_layers/mouths/${params.mouth}.png`);

  // Layer 1a: Sclera + clipped UV-shifting Iris/Pupil
  if (sclera) {
    ctx.drawImage(sclera, 0, 0, size, size);
    if (iris && params.lid !== "closed_blink" && params.lid !== "happy_crescent") {
      ctx.save();
      // Shift iris smoothly inside sclera bounds
      const dx = Math.max(-0.042, Math.min(0.042, params.lookX * 0.038)) * size;
      const dy = Math.max(-0.036, Math.min(0.036, -params.lookY * 0.030)) * size;
      ctx.globalCompositeOperation = "source-atop";
      ctx.drawImage(iris, dx, dy, size, size);
      ctx.restore();
    }
  }

  // Layer 2: Seamless elliptical eyelids (or closed-eye happy crescents ^^)
  if (lid) {
    if (params.lid === "closed_blink" || params.lid === "happy_crescent") {
      ctx.clearRect(0, 0, size, size);
    }
    ctx.drawImage(lid, 0, 0, size, size);
  }

  // Layer 3: Morphable eyebrows
  if (brow) {
    ctx.drawImage(brow, 0, 0, size, size);
  }

  // Layer 4: 12-viseme WAV lip-sync mouth
  if (mouth) {
    ctx.drawImage(mouth, 0, 0, size, size);
  }

  // Optional Blush / Anime Sweat Drop / Luminous Aura Eye Glow Trails FX
  if (params.fx === "silver_glow" || params.fx === "gold_glow" || params.fx === "crimson_glow") {
    const strength = Math.max(0.15, Math.min(1, params.fxStrength || 0.95));
    const isSilver = params.fx === "silver_glow";
    const isCrimson = params.fx === "crimson_glow";
    const coreCol = isCrimson
      ? "rgba(255, 220, 225, 1.0)"
      : isSilver
        ? "rgba(245, 252, 255, 1.0)"
        : "rgba(255, 250, 215, 1.0)";
    const haloCol = isCrimson
      ? "rgba(255, 28, 58, 0.92)"
      : isSilver
        ? "rgba(120, 225, 255, 0.78)"
        : "rgba(255, 200, 60, 0.78)";
    const trailCol = isCrimson
      ? "rgba(220, 18, 45, 0.72)"
      : isSilver
        ? "rgba(175, 240, 255, 0.55)"
        : "rgba(255, 215, 95, 0.55)";
    ctx.save();
    // For Crimson-Black aura, paint dark obsidian smoke halo first so the blazing red core pops violently!
    if (isCrimson) {
      ctx.globalAlpha = strength * 0.78;
      for (const [ex, ey] of [
        [size * 0.34, size * 0.45],
        [size * 0.66, size * 0.45],
      ]) {
        const dg = ctx.createRadialGradient(ex, ey, size * 0.02, ex, ey, size * 0.16);
        dg.addColorStop(0, "rgba(18, 2, 6, 0.95)");
        dg.addColorStop(0.65, "rgba(48, 4, 12, 0.55)");
        dg.addColorStop(1, "rgba(0,0,0,0)");
        ctx.fillStyle = dg;
        ctx.beginPath();
        ctx.arc(ex, ey, size * 0.16, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    ctx.globalCompositeOperation = "lighter";
    ctx.globalAlpha = strength;
    const eyeCenters: [number, number][] = [
      [size * 0.34, size * 0.45],
      [size * 0.66, size * 0.45],
    ];
    for (const [ex, ey] of eyeCenters) {
      // Glowing iris halo
      const g = ctx.createRadialGradient(ex, ey, size * 0.015, ex, ey, size * 0.13);
      g.addColorStop(0, coreCol);
      g.addColorStop(0.32, haloCol);
      g.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(ex, ey, size * 0.13, 0, Math.PI * 2);
      ctx.fill();

      // Wispy luminous smoke trails streaming outward/upward from outer corners
      const dir = ex < size * 0.5 ? -1 : 1;
      ctx.strokeStyle = trailCol;
      ctx.lineCap = "round";
      ctx.lineWidth = size * 0.022;
      ctx.beginPath();
      ctx.moveTo(ex, ey);
      ctx.quadraticCurveTo(ex + dir * size * 0.11, ey - size * 0.04, ex + dir * size * 0.19, ey - size * 0.14);
      ctx.stroke();

      ctx.lineWidth = size * 0.012;
      ctx.beginPath();
      ctx.moveTo(ex, ey + size * 0.015);
      ctx.quadraticCurveTo(ex + dir * size * 0.09, ey - size * 0.09, ex + dir * size * 0.14, ey - size * 0.19);
      ctx.stroke();
    }
    ctx.restore();
  } else if (params.fx !== "none" && params.fxStrength > 0.01) {
    const fxImg = IMAGE_CACHE.get(`face_layers/fx/${params.fx}.png`);
    if (fxImg) {
      ctx.save();
      ctx.globalAlpha = Math.max(0, Math.min(1, params.fxStrength));
      ctx.drawImage(fxImg, 0, 0, size, size);
      ctx.restore();
    }
  }
}

export function createFaceCanvasTexture(): {
  canvas: HTMLCanvasElement;
  ctx: CanvasRenderingContext2D;
  texture: THREE.CanvasTexture;
} {
  const canvas = document.createElement("canvas");
  canvas.width = 512;
  canvas.height = 512;
  const ctx = canvas.getContext("2d")!;
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.flipY = false; // glTF 2.0 UV origin is top-left!
  texture.anisotropy = 4;
  return { canvas, ctx, texture };
}

export function getCatFaceTexture(variant: "cat_smug" | "cat_curious" | "cat_panic" = "cat_smug"): THREE.Texture | null {
  const img = IMAGE_CACHE.get(`faces/${variant}.png`);
  if (!img) return null;
  const tex = new THREE.Texture(img);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.flipY = false;
  tex.needsUpdate = true;
  return tex;
}
