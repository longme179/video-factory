export const TRAILER_WIDTH = 1080;
export const TRAILER_HEIGHT = 1920;
export const TRAILER_FPS = 30;
export const TRAILER_DURATION_SEC = 62.0;
export const TRAILER_TOTAL_FRAMES = Math.round(TRAILER_FPS * TRAILER_DURATION_SEC);
export const TRAILER_HOOKB_OFFSET_SEC = 6.4;
export const TRAILER_HOOKB_DURATION_SEC = TRAILER_DURATION_SEC - TRAILER_HOOKB_OFFSET_SEC;
export const TRAILER_HOOKB_TOTAL_FRAMES = Math.round(TRAILER_FPS * TRAILER_HOOKB_DURATION_SEC);
export const TRAILER_COLDOPEN_PREFIX_SEC = 4.2;
export const TRAILER_COLDOPEN_DURATION_SEC = TRAILER_DURATION_SEC + TRAILER_COLDOPEN_PREFIX_SEC;
export const TRAILER_COLDOPEN_TOTAL_FRAMES = Math.round(TRAILER_FPS * TRAILER_COLDOPEN_DURATION_SEC);
export const PORTAL_Y = 420;
export const MIRROR_YAW_RAD = (10 * Math.PI) / 180;

export type TrailerVariant = "original" | "hookB" | "coldOpen";

export type TrailerShotId =
  | "cold_open_worlds"
  | "cold_open_portal"
  | "cold_open_ruins"
  | "cold_open_rewind"
  | "establishing"
  | "portal_open"
  | "island_emerge"
  | "reverse_gravity"
  | "slow_descent"
  | "title_pause"
  | "climax_gap"
  | "smash_black"
  | "aftermath_debris"
  | "end_title";

export interface DirectorFrameState {
  shotId: TrailerShotId;
  timeSec: number;
  shotProgress: number;
  camPos: [number, number, number];
  camTarget: [number, number, number];
  camFov: number;
  camRollRad: number;

  showMainIsland: boolean;
  showMirrorIsland: boolean;
  mirrorDeckY: number;
  mirrorClipActive: boolean;
  showPortal: boolean;
  portalScale: number;
  portalOpacity: number;
  showAftermath: boolean;
  aftermathAgeSec: number;
  antiGravAgeSec: number;
  antiGravStrength: number;

  doomBlend: number;
  eclipseFactor: number;
  fogDensity: number;
  godRayOpacity: number;
  gapFlareOpacity: number;
  portalLightIntensity: number;
  bloomIntensity: number;
  chromaticOffset: number;
  vignetteDarkness: number;

  blackoutOpacity: number;
  seismicFlashOpacity: number;
  locatorOpacity: number;
  coldHookOpacity: number;
  coldHookScale: number;
  rewindCardOpacity: number;
  rewindCardScale: number;
  midTitleOpacity: number;
  midTitleScale: number;
  endTitleOpacity: number;
  endTitleScale: number;
}

function clamp(v: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, v));
}

function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * t;
}

function lerp3(
  a: [number, number, number],
  b: [number, number, number],
  t: number
): [number, number, number] {
  return [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
}

function smoothstep(t: number): number {
  const c = clamp(t, 0, 1);
  return c * c * (3 - 2 * c);
}

function easeOutCubic(t: number): number {
  const c = clamp(t, 0, 1);
  return 1 - Math.pow(1 - c, 3);
}

function easeInOutSine(t: number): number {
  const c = clamp(t, 0, 1);
  return 0.5 - 0.5 * Math.cos(c * Math.PI);
}

export function evaluateDirectorFrame(
  timeSec: number,
  variant: TrailerVariant = "original"
): DirectorFrameState {
  if (variant === "coldOpen") {
    const tc = clamp(timeSec, 0, TRAILER_COLDOPEN_DURATION_SEC);
    const rewindCardOpacity =
      tc < 3.32
        ? 0
        : tc < 3.44
        ? smoothstep((tc - 3.32) / 0.12)
        : tc < 4.24
        ? 1
        : tc < 4.62
        ? 1 - smoothstep((tc - 4.24) / 0.38)
        : 0;
    const rewindCardScale = lerp(0.985, 1.025, clamp((tc - 3.32) / 1.3, 0, 1));

    if (tc >= TRAILER_COLDOPEN_PREFIX_SEC) {
      const base = evaluateDirectorFrame(tc - TRAILER_COLDOPEN_PREFIX_SEC, "original");
      return {
        ...base,
        rewindCardOpacity,
        rewindCardScale,
      };
    }

    if (tc < 1.75) {
      // COLD-OPEN BEAT 1 (0.00 - 1.75s): Smooth IMAX Dolly-Push — Two Worlds Colliding Over HCMUE
      const p = tc / 1.75;
      const e = easeInOutSine(p);
      const camPos = lerp3([-52, 28, 178], [-30, 30, 156], e);
      const camTarget = lerp3([36, 56, 76], [44, 54, 74], e);
      const camFov = lerp(66, 58, e);
      const camRollRad = lerp(-0.012, 0.004, e);
      const coldHookOpacity = tc < 1.63 ? 1.0 : 1.0 - smoothstep((tc - 1.63) / 0.12);
      const coldHookScale = lerp(0.99, 1.028, p);

      return {
        shotId: "cold_open_worlds",
        timeSec: 36.0 + tc,
        shotProgress: p,
        camPos,
        camTarget,
        camFov,
        camRollRad,
        showMainIsland: true,
        showMirrorIsland: true,
        mirrorDeckY: lerp(144, 130, p),
        mirrorClipActive: false,
        showPortal: false,
        portalScale: 0.01,
        portalOpacity: 0,
        showAftermath: false,
        aftermathAgeSec: 0,
        antiGravAgeSec: 5.2 + tc * 1.4,
        antiGravStrength: 1.0,
        doomBlend: 0.94,
        eclipseFactor: 0.34,
        fogDensity: 0.00034,
        godRayOpacity: 0.38,
        gapFlareOpacity: lerp(0.20, 0.34, p),
        portalLightIntensity: 140,
        bloomIntensity: lerp(0.96, 1.16, p),
        chromaticOffset: lerp(0.0012, 0.0022, p),
        vignetteDarkness: 0.52,
        blackoutOpacity: 0,
        seismicFlashOpacity: 0,
        locatorOpacity: 0,
        coldHookOpacity,
        coldHookScale,
        rewindCardOpacity: 0,
        rewindCardScale: 1,
        midTitleOpacity: 0,
        midTitleScale: 1,
        endTitleOpacity: 0,
        endTitleScale: 1,
      };
    }

    if (tc < 2.55) {
      // COLD-OPEN BEAT 2 (1.75 - 2.55s): Smooth Low-Angle Tilt-Zoom into the Roaring Sky Portal
      const p = (tc - 1.75) / 0.8;
      const e = easeInOutSine(p);
      const camPos = lerp3([24, 15, 144.5], [26, 26, 145.0], e);
      const camTarget = lerp3([14, 195, 36], [0, 355, 0], e);
      const camFov = lerp(70, 56, e);
      const camRollRad = lerp(0.014, -0.008, e);

      return {
        shotId: "cold_open_portal",
        timeSec: 12.2 + (tc - 1.75) * 1.4,
        shotProgress: p,
        camPos,
        camTarget,
        camFov,
        camRollRad,
        showMainIsland: true,
        showMirrorIsland: false,
        mirrorDeckY: 506,
        mirrorClipActive: true,
        showPortal: true,
        portalScale: lerp(0.92, 1.04, e),
        portalOpacity: 1.0,
        showAftermath: false,
        aftermathAgeSec: 0,
        antiGravAgeSec: 6.4 + (tc - 1.75) * 1.8,
        antiGravStrength: 1.0,
        doomBlend: 0.88,
        eclipseFactor: 0.24,
        fogDensity: 0.00036,
        godRayOpacity: 0.85,
        gapFlareOpacity: 0,
        portalLightIntensity: 320,
        bloomIntensity: 1.32,
        chromaticOffset: lerp(0.0018, 0.0028, p),
        vignetteDarkness: 0.56,
        blackoutOpacity: 0,
        seismicFlashOpacity: p < 0.14 ? (1 - p / 0.14) * 0.22 : 0,
        locatorOpacity: 0,
        coldHookOpacity: 0,
        coldHookScale: 1,
        rewindCardOpacity: 0,
        rewindCardScale: 1,
        midTitleOpacity: 0,
        midTitleScale: 1,
        endTitleOpacity: 0,
        endTitleScale: 1,
      };
    }

    if (tc < 3.3) {
      // COLD-OPEN BEAT 3 (2.55 - 3.30s): Smooth Glide Through Shattered Zero-G Ruins & Embers
      const p = (tc - 2.55) / 0.75;
      const e = easeInOutSine(p);
      const camPos = lerp3([-115, 36, 140], [-62, 32, 86], e);
      const camTarget = lerp3([16, 26, -12], [0, 28, -28], e);
      const camFov = lerp(58, 46, e);
      const camRollRad = lerp(-0.06, -0.012, e);
      const flashOut = tc > 3.16 ? Math.sin(((tc - 3.16) / 0.14) * Math.PI * 0.5) * 0.62 : 0;

      return {
        shotId: "cold_open_ruins",
        timeSec: 49.5 + (tc - 2.55) * 1.5,
        shotProgress: p,
        camPos,
        camTarget,
        camFov,
        camRollRad,
        showMainIsland: false,
        showMirrorIsland: false,
        mirrorDeckY: 84.8,
        mirrorClipActive: false,
        showPortal: false,
        portalScale: 0.01,
        portalOpacity: 0,
        showAftermath: true,
        aftermathAgeSec: 3.5 + (tc - 2.55) * 1.5,
        antiGravAgeSec: 0,
        antiGravStrength: 0,
        doomBlend: 1.0,
        eclipseFactor: 0.4,
        fogDensity: 0.00046,
        godRayOpacity: 0,
        gapFlareOpacity: 0,
        portalLightIntensity: 0,
        bloomIntensity: 1.36,
        chromaticOffset: lerp(0.0018, 0.0042, p * p),
        vignetteDarkness: 0.6,
        blackoutOpacity: 0,
        seismicFlashOpacity: Math.max(p < 0.15 ? (1 - p / 0.15) * 0.25 : 0, flashOut),
        locatorOpacity: 0,
        coldHookOpacity: 0,
        coldHookScale: 1,
        rewindCardOpacity: 0,
        rewindCardScale: 1,
        midTitleOpacity: 0,
        midTitleScale: 1,
        endTitleOpacity: 0,
        endTitleScale: 1,
      };
    }

    // COLD-OPEN BEAT 4 (3.30 - 4.20s): Stark Time-Snap Blackout -> "60 SECONDS EARLIER" -> Seamless Hand-Off to 62s Original!
    const p = (tc - 3.3) / 0.9;
    return {
      shotId: "cold_open_rewind",
      timeSec: 0,
      shotProgress: p,
      camPos: [455, 152, 515],
      camTarget: [4, -8, 22],
      camFov: 56,
      camRollRad: 0,
      showMainIsland: false,
      showMirrorIsland: false,
      mirrorDeckY: 506,
      mirrorClipActive: true,
      showPortal: false,
      portalScale: 0.01,
      portalOpacity: 0,
      showAftermath: false,
      aftermathAgeSec: 0,
      antiGravAgeSec: 0,
      antiGravStrength: 0,
      doomBlend: 0,
      eclipseFactor: 0,
      fogDensity: 0.00022,
      godRayOpacity: 0,
      gapFlareOpacity: 0,
      portalLightIntensity: 0,
      bloomIntensity: 0.52,
      chromaticOffset: 0.0006,
      vignetteDarkness: 0.42,
      blackoutOpacity: 1.0,
      seismicFlashOpacity: tc < 3.42 ? (1 - (tc - 3.3) / 0.12) * 0.45 : 0,
      locatorOpacity: 0,
      coldHookOpacity: 0,
      coldHookScale: 1,
      rewindCardOpacity,
      rewindCardScale,
      midTitleOpacity: 0,
      midTitleScale: 1,
      endTitleOpacity: 0,
      endTitleScale: 1,
    };
  }

  if (variant === "hookB") {
    const tHook = clamp(timeSec, 0, TRAILER_HOOKB_DURATION_SEC);
    if (tHook >= 7.6) {
      return evaluateDirectorFrame(tHook + TRAILER_HOOKB_OFFSET_SEC, "original");
    }

    const shotProgress = tHook / 7.6;
    const camEase = easeInOutSine(shotProgress);
    const openEase = easeOutCubic(shotProgress);
    const swayX = Math.sin(tHook * 1.15) * 0.25;
    const swayY = Math.cos(tHook * 0.95) * 0.18;

    const camPos = lerp3([24 + swayX, 9.5 + swayY, 144.5], [27, 29, 146], camEase);
    const camTarget = lerp3([23, 38, 78], [0, 326, 0], smoothstep(clamp((shotProgress - 0.18) / 0.82, 0, 1)));
    const camFov = lerp(68, 62, camEase);
    const camRollRad = lerp(-0.008, 0.004, camEase);

    const locatorOpacity =
      tHook < 3.0 ? 1.0 : tHook < 3.8 ? 1.0 - smoothstep((tHook - 3.0) / 0.8) : 0;

    return {
      shotId: "portal_open",
      timeSec: tHook + TRAILER_HOOKB_OFFSET_SEC,
      shotProgress,
      camPos,
      camTarget,
      camFov,
      camRollRad,
      showMainIsland: true,
      showMirrorIsland: false,
      mirrorDeckY: 506,
      mirrorClipActive: true,
      showPortal: true,
      portalScale: lerp(0.56, 1.0, openEase),
      portalOpacity: lerp(0.94, 1.0, clamp(shotProgress * 2.5, 0, 1)),
      showAftermath: false,
      aftermathAgeSec: 0,
      antiGravAgeSec: 2.8 + tHook * 1.05,
      antiGravStrength: lerp(0.76, 1.0, smoothstep(shotProgress)),
      doomBlend: lerp(0.32, 0.74, smoothstep(shotProgress)),
      eclipseFactor: lerp(0.06, 0.22, openEase),
      fogDensity: lerp(0.00024, 0.00036, openEase),
      godRayOpacity: lerp(0.46, 0.78, openEase),
      gapFlareOpacity: 0,
      portalLightIntensity: lerp(165, 290, openEase),
      bloomIntensity: lerp(0.84, 1.28, openEase),
      chromaticOffset: lerp(0.001, 0.0016, openEase),
      vignetteDarkness: lerp(0.46, 0.54, openEase),
      blackoutOpacity: 0,
      seismicFlashOpacity: 0,
      locatorOpacity,
      coldHookOpacity: 0,
      coldHookScale: 1,
      rewindCardOpacity: 0,
      rewindCardScale: 1,
      midTitleOpacity: 0,
      midTitleScale: 1,
      endTitleOpacity: 0,
      endTitleScale: 1,
    };
  }

  const t = clamp(timeSec, 0, TRAILER_DURATION_SEC);

  // Pure slow constant linear descent (10.8 m/s) across Shots 3-5;
  // After the 2.3s black title-card ellipsis (38.0-40.3s), Shot 7 continues slow linear descent (4.7 m/s)
  // down onto HCMUE's towering Block C (40.3m), stopping at deckY=84.8m (~4.2m razor-thin gap, ZERO collision!)
  const mirrorDeckY =
    t < 40.3
      ? clamp(506 - Math.max(0, t - 14.0) * 10.8, 246.8, 506)
      : clamp(106.0 - (t - 40.3) * 4.71, 84.8, 106.0);
  const mirrorClipActive = mirrorDeckY > 286;

  let shotId: TrailerShotId = "establishing";
  let shotProgress = 0;
  let camPos: [number, number, number] = [445, 138, 485];
  let camTarget: [number, number, number] = [8, 12, 36];
  let camFov = 54;
  let camRollRad = 0;

  let showMainIsland = true;
  let showMirrorIsland = false;
  let showPortal = false;
  let portalScale = 0.01;
  let portalOpacity = 0;
  let showAftermath = false;
  let aftermathAgeSec = 0;
  let antiGravAgeSec = 0;
  let antiGravStrength = 0;

  let doomBlend = 0;
  let eclipseFactor = 0;
  let fogDensity = 0.00024;
  let godRayOpacity = 0;
  let gapFlareOpacity = 0;
  let portalLightIntensity = 0;
  let bloomIntensity = 0.48;
  let chromaticOffset = 0.0006;
  let vignetteDarkness = 0.46;

  let blackoutOpacity = 0;
  let seismicFlashOpacity = 0;
  let locatorOpacity = 0;
  let midTitleOpacity = 0;
  let midTitleScale = 1;
  let endTitleOpacity = 0;
  let endTitleScale = 1;

  if (t < 6.4) {
    // SHOT 1 (0.0 - 6.4s): Golden Hour 9:16 Portrait Aerial Establishing Sweep
    // Song: Quiet lush strings -> "Don't they know it's the end of the world..."
    shotId = "establishing";
    shotProgress = t / 6.4;
    const e = easeInOutSine(shotProgress);
    camPos = lerp3([455, 152, 515], [330, 108, 405], e);
    camTarget = lerp3([4, -8, 22], [12, 16, 46], e);
    camFov = lerp(56, 50, e);
    doomBlend = 0;
    fogDensity = 0.00022;
    bloomIntensity = 0.52;
    vignetteDarkness = 0.42;
    blackoutOpacity = t < 0.85 ? 1 - smoothstep(t / 0.85) : 0;
    locatorOpacity =
      t < 1.1 ? 0 : t < 1.8 ? smoothstep((t - 1.1) / 0.7) : t < 5.1 ? 1 : 1 - smoothstep((t - 5.1) / 0.9);
  } else if (t < 14.0) {
    // SHOT 2 (6.4 - 14.0s): Iconic HCMUE Front Gate (280 An Duong Vuong) + Block A Low-Angle Tilt-Up to Portal (y=420m)
    // Stays strictly inside the open An Duong Vuong street corridor (z=143.5..146, clear of Adj_SGU at z>=148.5)
    shotId = "portal_open";
    shotProgress = (t - 6.4) / 7.6;
    const camEase = easeInOutSine(shotProgress);
    camPos = lerp3([24, 8.5, 143.5], [27, 29, 146], camEase);
    camTarget = lerp3([26, 20, 96], [0, 326, 0], smoothstep(clamp((shotProgress - 0.14) / 0.82, 0, 1)));
    camFov = lerp(56, 62, camEase);

    const openT = clamp((shotProgress - 0.16) / 0.84, 0, 1);
    const openEase = easeOutCubic(openT);
    showPortal = openT > 0;
    portalScale = 0.02 + openEase * 0.98;
    portalOpacity = clamp(openT * 2.2, 0, 1);
    doomBlend = smoothstep(shotProgress) * 0.72;
    fogDensity = lerp(0.00024, 0.00036, openEase);
    godRayOpacity = openEase * 0.72;
    portalLightIntensity = openEase * 280;
    bloomIntensity = lerp(0.54, 1.25, openEase);
    chromaticOffset = lerp(0.0007, 0.0016, openEase);
    vignetteDarkness = 0.52;
  } else if (t < 22.0) {
    // SHOT 3 (14.0 - 22.0s): High-Altitude 9:16 Portal Emergence — Cut ON THE EXACT 14.00s Choral Brass Drop!
    // 1:1 Upside-down HCMUE island emerges slowly downward out of the 710m orange-black portal (deckY: 506m -> 419.6m)
    shotId = "island_emerge";
    shotProgress = (t - 14.0) / 8.0;
    const e = easeInOutSine(shotProgress);
    camPos = lerp3([-385, 325, 425], [-285, 255, 365], e);
    camTarget = lerp3([0, 395, 0], [-14, 345, 16], e);
    camFov = lerp(56, 52, e);
    camRollRad = lerp(-0.014, 0.012, e);

    showMirrorIsland = true;
    showPortal = true;
    portalScale = 1.0 + 0.014 * Math.sin(t * 2.8);
    portalOpacity = 1.0;
    doomBlend = lerp(0.74, 0.88, shotProgress);
    fogDensity = 0.00034;
    godRayOpacity = 0.65;
    portalLightIntensity = 310;
    bloomIntensity = 1.18;
    chromaticOffset = 0.0012;
    vignetteDarkness = 0.54;
  } else if (t < 29.0) {
    // SHOT 4 (22.0 - 29.0s): Inside HCMUE Parking Yard / Central Courtyard Looking Steeply Up Towering Block C (40.3m) — Subtle Reverse Gravity!
    shotId = "reverse_gravity";
    shotProgress = (t - 22.0) / 7.0;
    const e = easeInOutSine(shotProgress);
    const swayX = Math.sin(t * 1.35) * 0.35;
    const swayY = Math.cos(t * 1.05) * 0.25;
    camPos = lerp3([2 + swayX, 9.5 + swayY, 72], [14 + swayX, 13.5 + swayY, 71], e);
    camTarget = lerp3([68, 34, 72], [68, 175, 58], e);
    camFov = lerp(60, 56, e);
    camRollRad = Math.sin(t * 0.8) * 0.006;

    showMirrorIsland = true;
    showPortal = true;
    portalScale = 1.0 + 0.01 * Math.sin(t * 2.8);
    portalOpacity = 1.0;

    antiGravAgeSec = Math.max(0, t - 21.5);
    antiGravStrength = smoothstep(clamp((t - 21.8) / 2.0, 0, 1));
    doomBlend = lerp(0.88, 0.94, shotProgress);
    eclipseFactor = lerp(0.28, 0.58, shotProgress);
    fogDensity = 0.00036;
    godRayOpacity = 0.42;
    portalLightIntensity = 220;
    bloomIntensity = 0.94;
    chromaticOffset = 0.0011;
    vignetteDarkness = 0.54;
  } else if (t < 38.0) {
    // SHOT 5 (29.0 - 38.0s): Monumental 9:16 Vertical Profile Two-Shot — Slow Linear Descent (NO Collision Shown!)
    // Song: Second devastating chorus ("Don't they know it's the end of the world...")
    // deckY: 344.0m -> 246.8m: BOTH entire islands framed vertically! Portal seals cleanly as spire clears y=286m (t=34.37s)!
    shotId = "slow_descent";
    shotProgress = (t - 29.0) / 9.0;
    const e = easeInOutSine(shotProgress);
    camPos = lerp3([625, 148, 345], [565, 118, 175], e);
    camTarget = lerp3([-10, 152, 20], [-25, 118, 30], e);
    camFov = lerp(58, 52, e);
    camRollRad = lerp(0.008, -0.008, e);

    showMirrorIsland = true;
    const closeT = clamp((t - 34.37) / 3.0, 0, 1);
    showPortal = closeT < 1;
    portalScale = mirrorClipActive ? 1.0 : Math.max(0.01, 1 - closeT * closeT);
    portalOpacity = mirrorClipActive ? 1.0 : Math.max(0, 1 - closeT * closeT);

    antiGravAgeSec = Math.max(0, t - 21.5);
    antiGravStrength = 1.0;
    doomBlend = lerp(0.94, 1.0, shotProgress);
    eclipseFactor = 0.52;
    fogDensity = 0.00038;
    godRayOpacity = 0.35 * (1 - closeT);
    gapFlareOpacity = 0;
    portalLightIntensity = 180 * (1 - closeT);
    bloomIntensity = lerp(0.92, 1.12, shotProgress);
    chromaticOffset = lerp(0.0012, 0.0017, shotProgress);
    vignetteDarkness = 0.54;
  } else if (t < 40.3) {
    // BEAT 6 (38.0 - 40.3s): Stark Breathless Title Pause
    // Song: "...it ended when you said..." (-34.4 dB silence pause at 144.0s!)
    shotId = "title_pause";
    shotProgress = (t - 38.0) / 2.3;
    showMainIsland = false;
    showMirrorIsland = false;
    blackoutOpacity = 1.0;
    midTitleOpacity =
      shotProgress < 0.2
        ? smoothstep(shotProgress / 0.2)
        : shotProgress < 0.8
        ? 1
        : 1 - smoothstep((shotProgress - 0.8) / 0.2);
    midTitleScale = lerp(0.97, 1.04, shotProgress);
  } else if (t < 44.8) {
    // SHOT 7 (40.3 - 44.8s): ICONIC HCMUE CLIMAX — From Parking Yard / Courtyard Looking Straight Across Block A/B at Towering Block C (40.3m)
    // Closing to a ~4.2m blinding molten-amber gap with Inverted Block C right on "Goooooood-byyyyyye..." -> SMASH-CUT!
    shotId = "climax_gap";
    shotProgress = (t - 40.3) / 4.5;
    const e = smoothstep(shotProgress);
    const tremorAmp = shotProgress * shotProgress * 0.42;
    const tx = Math.sin(t * 43.0) * tremorAmp;
    const ty = Math.cos(t * 51.0) * tremorAmp;

    camPos = lerp3([-18 + tx, 14 + ty, 74], [4 + tx, 24 + ty, 73], e);
    camTarget = lerp3([74, 48, 70], [76, 43, 68], e);
    camFov = lerp(52, 40, e);
    camRollRad = Math.sin(t * 37.0) * shotProgress * 0.005;

    showMirrorIsland = true;
    showPortal = false;
    antiGravAgeSec = Math.max(0, t - 21.5);
    antiGravStrength = 1.0;
    doomBlend = 1.0;
    eclipseFactor = 0.35;
    fogDensity = 0.00044;
    gapFlareOpacity = lerp(0.45, 0.92, shotProgress);
    bloomIntensity = lerp(1.02, 1.38, shotProgress);
    chromaticOffset = lerp(0.0014, 0.0032, shotProgress * shotProgress);
    vignetteDarkness = lerp(0.54, 0.66, shotProgress);
  } else if (t < 46.0) {
    // SMASH-CUT TO PITCH BLACK (44.8 - 46.0s) -> CATACLYSM BOOM AT EXACT 45.95s (Song 150.00s!)
    shotId = "smash_black";
    shotProgress = (t - 44.8) / 1.2;
    showMainIsland = false;
    showMirrorIsland = false;
    showPortal = false;
    blackoutOpacity = 1.0;
    if (t >= 45.82 && t < 46.0) {
      const f = (t - 45.82) / 0.18;
      seismicFlashOpacity = Math.sin(f * Math.PI) * 0.36;
    }
  } else if (t < 55.8) {
    // SHOT 8 (46.0 - 55.8s): Haunting Zero-G Floating Debris Graveyard — Eye-Level Horizon Glide Through Shattered Ruins!
    shotId = "aftermath_debris";
    shotProgress = (t - 46.0) / 9.8;
    const e = easeInOutSine(shotProgress);
    camPos = lerp3([188, 18, 218], [52, 24, 62], e);
    camTarget = lerp3([-24, 42, -28], [-44, 34, -46], e);
    camFov = lerp(54, 48, e);
    camRollRad = lerp(0.018, 0.088, e);

    showMainIsland = false;
    showMirrorIsland = false;
    showPortal = false;
    showAftermath = true;
    aftermathAgeSec = t - 46.0;

    doomBlend = 1.0;
    fogDensity = 0.00048;
    bloomIntensity = 1.18;
    chromaticOffset = 0.0012;
    vignetteDarkness = 0.56;
    blackoutOpacity = t < 46.95 ? 1 - smoothstep((t - 46.0) / 0.95) : 0;
  } else {
    // SHOT 9 (55.8 - 62.0s): End Title Reveal ("HCMUE / INCURSION") over Dimming Zero-G Ruins -> Natural Song Fade Out
    shotId = "end_title";
    shotProgress = (t - 55.8) / 6.2;
    const e = easeInOutSine(shotProgress);
    camPos = lerp3([52, 24, 62], [18, 26, 20], e);
    camTarget = lerp3([-44, 34, -46], [-56, 36, -62], e);
    camFov = 48;
    camRollRad = lerp(0.088, 0.11, e);

    showMainIsland = false;
    showMirrorIsland = false;
    showPortal = false;
    showAftermath = true;
    aftermathAgeSec = t - 46.0;

    doomBlend = 1.0;
    fogDensity = 0.00058;
    bloomIntensity = 0.98;
    chromaticOffset = 0.0009;
    vignetteDarkness = 0.66;

    blackoutOpacity =
      shotProgress < 0.22
        ? lerp(0.42, 0.66, shotProgress / 0.22)
        : shotProgress < 0.78
        ? 0.66
        : lerp(0.66, 1.0, smoothstep((shotProgress - 0.78) / 0.22));
    endTitleOpacity =
      shotProgress < 0.2
        ? smoothstep(shotProgress / 0.2)
        : shotProgress < 0.78
        ? 1
        : 1 - smoothstep((shotProgress - 0.78) / 0.22);
    endTitleScale = lerp(0.97, 1.03, shotProgress);
  }

  return {
    shotId,
    timeSec: t,
    shotProgress,
    camPos,
    camTarget,
    camFov,
    camRollRad,
    showMainIsland,
    showMirrorIsland,
    mirrorDeckY,
    mirrorClipActive,
    showPortal,
    portalScale,
    portalOpacity,
    showAftermath,
    aftermathAgeSec,
    antiGravAgeSec,
    antiGravStrength,
    doomBlend,
    eclipseFactor,
    fogDensity,
    godRayOpacity,
    gapFlareOpacity,
    portalLightIntensity,
    bloomIntensity,
    chromaticOffset,
    vignetteDarkness,
    blackoutOpacity,
    seismicFlashOpacity,
    locatorOpacity,
    coldHookOpacity: 0,
    coldHookScale: 1,
    rewindCardOpacity: 0,
    rewindCardScale: 1,
    midTitleOpacity,
    midTitleScale,
    endTitleOpacity,
    endTitleScale,
  };
}
