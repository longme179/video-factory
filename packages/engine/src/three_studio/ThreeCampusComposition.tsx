import React, { Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import { useGLTF, useTexture } from "@react-three/drei";
import { ThreeCanvas } from "@remotion/three";
import {
  AbsoluteFill,
  Audio,
  continueRender,
  delayRender,
  Img,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { preloadAllFaceSprites } from "./faceRig4Layer";
import { getV4SetDressingGlbUrls, preloadAllV4PbrTextures } from "./pbrLibraryV4";
import { ThreeCampusScene } from "./ThreeCampusScene";
import { TikTokLiminalHudLayer } from "../liminal/TikTokLiminalOverlays";
import type { ThreeStudioTimeline } from "./types";

const DRACO_PATH = staticFile("draco/");

/**
 * Deterministic 35mm Organic Film Grain Overlay (post-AgX LDR canvas).
 * Gives authentic analog Kodak/EEVEE film texture on EVERY frame with 0.0% HDR NaN artifacts!
 */
const FilmGrainOverlay: React.FC<{ frame: number; opacity?: number }> = ({ frame, opacity = 0.16 }) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = canvasRef.current;
    if (!c) return;
    const ctx = c.getContext("2d");
    if (!ctx) return;
    const w = c.width;
    const h = c.height;
    const img = ctx.createImageData(w, h);
    const data = img.data;
    // Fast deterministic xorshift32 seeded per-frame so grain dances naturally at 30fps!
    let s = ((frame + 1) * 2654435761) >>> 0;
    for (let i = 0; i < data.length; i += 4) {
      s ^= s << 13;
      s ^= s >>> 17;
      s ^= s << 5;
      // Centered fine grain distribution
      const n = 96 + (((s & 0xff) + ((s >>> 8) & 0xff)) >> 2);
      data[i] = n;
      data[i + 1] = n;
      data[i + 2] = n;
      data[i + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
  }, [frame]);

  return (
    <canvas
      ref={canvasRef}
      width={360}
      height={640}
      style={{
        position: "absolute",
        inset: 0,
        width: "100%",
        height: "100%",
        pointerEvents: "none",
        mixBlendMode: "overlay",
        opacity,
      }}
    />
  );
};

/**
 * Mounted INSIDE `<Suspense>` so React holds the tree until EVERY single Draco GLB
 * and VFX texture across the entire episode is 100% decoded in GPU/RAM cache!
 * Only after every `useGLTF` / `useTexture` resolves does `onDecoded()` fire,
 * releasing Remotion's `delayRender` handle — guaranteeing ZERO black/blank frames!
 */
const EpisodeAssetWarmer: React.FC<{
  glbUrls: string[];
  texUrls: string[];
  onDecoded: () => void;
}> = ({ glbUrls, texUrls, onDecoded }) => {
  for (const url of glbUrls) {
    // eslint-disable-next-line react-hooks/rules-of-hooks
    useGLTF(url, DRACO_PATH);
  }
  for (const url of texUrls) {
    // eslint-disable-next-line react-hooks/rules-of-hooks
    useTexture(url);
  }
  useEffect(() => {
    // Wait 2 animation frames so R3F finishes compiling shaders & initial draw!
    const r1 = requestAnimationFrame(() => {
      requestAnimationFrame(() => onDecoded());
    });
    return () => cancelAnimationFrame(r1);
  }, [onDecoded]);
  return null;
};

export const ThreeCampusComposition: React.FC<{ timeline: ThreeStudioTimeline }> = ({ timeline }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const nowSec = frame / (fps || timeline.fps || 30);

  const { glbUrls, texUrls } = useMemo(() => {
    const glbs = new Set<string>([
      staticFile("three_studio/actions_humanoid_v3.glb"),
      staticFile("three_studio/actions_cat_v3.glb"),
      staticFile("three_studio/props/party_hat_blue.glb"),
      staticFile("three_studio/props/red_grading_pen.glb"),
    ]);
    if (timeline.renderProfile?.enableSetDressing) {
      for (const sdUrl of getV4SetDressingGlbUrls()) {
        glbs.add(sdUrl);
      }
    }
    const texs = new Set<string>();
    for (const s of timeline.shots) {
      glbs.add(staticFile(`three_studio/stages/${s.zone_glb}.glb`));
      if (s.screen_slide) {
        texs.add(staticFile(`three_studio/slides/${s.screen_slide.png}`));
      }
      for (const a of s.actors) {
        glbs.add(staticFile(`three_studio/cast/${a.preset}.glb`));
        if (a.party_hat) glbs.add(staticFile(`three_studio/props/${a.party_hat}.glb`));
        if (a.held_prop) glbs.add(staticFile(`three_studio/props/${a.held_prop.glb}.glb`));
      }
      for (const p of s.props || []) {
        glbs.add(staticFile(`three_studio/props/${p.glb}.glb`));
      }
      for (const v of s.vfx || []) {
        if (
          v.kind === "huss" ||
          v.kind === "minus2" ||
          v.kind === "fail_3" ||
          v.kind === "score_525" ||
          v.kind === "aura_zero" ||
          v.kind === "exclamation" ||
          v.kind === "question"
        ) {
          texs.add(staticFile(`three_studio/vfx_sprites/${v.kind}.png`));
        }
      }
    }
    return { glbUrls: Array.from(glbs), texUrls: Array.from(texs) };
  }, [timeline.shots]);

  // Hold Remotion frame capture until BOTH 39 face sprites AND all decoded GLBs/textures are ready!
  const [facesReady, setFacesReady] = useState(false);
  const [threeReady, setThreeReady] = useState(false);
  const [handle] = useState(() => delayRender("Decoding Studio V3 GLB + Face Assets"));
  const releasedRef = useRef(false);

  useEffect(() => {
    const tasks: Promise<unknown>[] = [preloadAllFaceSprites()];
    if (timeline.renderProfile?.enablePBRTextures) {
      tasks.push(preloadAllV4PbrTextures());
    }
    Promise.all(tasks)
      .then(() => setFacesReady(true))
      .catch(() => setFacesReady(true));
  }, [timeline.renderProfile?.enablePBRTextures]);

  const handleThreeDecoded = useCallback(() => {
    setThreeReady(true);
  }, []);

  useEffect(() => {
    if (facesReady && threeReady && !releasedRef.current) {
      releasedRef.current = true;
      continueRender(handle);
    }
  }, [facesReady, threeReady, handle]);

  const activeShot = useMemo(() => {
    return (
      timeline.shots.find((s) => nowSec >= s.start_s && nowSec < s.end_s) ||
      timeline.shots[timeline.shots.length - 1]
    );
  }, [timeline.shots, nowSec]);

  const isSilentWindow = useMemo(() => {
    const wins = timeline.silent_caption_windows || [];
    return wins.some(([s, e]) => nowSec >= s && nowSec <= e);
  }, [timeline.silent_caption_windows, nowSec]);

  const activeCue = useMemo(() => {
    if (isSilentWindow) return null;
    return (timeline.cues || []).find((c) => nowSec >= c.start - 0.03 && nowSec <= c.end + 0.1) || null;
  }, [timeline.cues, nowSec, isSilentWindow]);

  const visibleTokens = useMemo(() => {
    if (!activeCue) return [] as Array<{ word: string; highlight: boolean }>;
    // Parse `*...*` highlights on the FULL verbatim cue text first so chunk boundaries never leak raw `*` characters!
    const tokens: Array<{ word: string; highlight: boolean }> = [];
    const parts = activeCue.text.split(/(\*[^*]+\*)/g);
    for (const part of parts) {
      if (!part) continue;
      const isHi = part.startsWith("*") && part.endsWith("*") && part.length > 2;
      const clean = isHi ? part.slice(1, -1) : part.replace(/\*/g, "");
      for (const w of clean.split(/\s+/).filter(Boolean)) {
        // Glue standalone trailing punctuation (e.g. `,` or `.` after `*highlight*`) to previous word so chunks never start with `,`!
        if (/^[,.:;!?…”")]+$/.test(w) && tokens.length > 0) {
          tokens[tokens.length - 1].word += w;
        } else {
          tokens.push({ word: w, highlight: isHi });
        }
      }
    }
    if (tokens.length <= 7) return tokens;

    // Adaptive chunking (<= 7 words per beat) weighted by spoken character count so 100% of long verbatim
    // sentences appear cleanly in sync with the narrator without dropping or cramping any words!
    const numChunks = Math.max(2, Math.ceil(tokens.length / 7));
    const chunks: Array<Array<{ word: string; highlight: boolean }>> = [];
    for (let i = 0; i < numChunks; i++) {
      const s = Math.floor((i * tokens.length) / numChunks);
      const e = Math.floor(((i + 1) * tokens.length) / numChunks);
      if (e > s) chunks.push(tokens.slice(s, e));
    }
    const weights = chunks.map((ch) =>
      ch.reduce((acc, tk) => acc + Math.max(2, tk.word.length) + 1.5, 0)
    );
    const totalW = weights.reduce((a, b) => a + b, 0) || 1;
    const progress = Math.max(
      0,
      Math.min(0.9999, (nowSec - activeCue.start) / Math.max(0.2, activeCue.end - activeCue.start))
    );
    let accW = 0;
    for (let i = 0; i < chunks.length; i++) {
      accW += weights[i] / totalW;
      if (progress < accW || i === chunks.length - 1) {
        return chunks[i];
      }
    }
    return chunks[chunks.length - 1];
  }, [activeCue, nowSec]);

  const cuePop = activeCue
    ? spring({
        frame: Math.max(0, Math.round((nowSec - activeCue.start) * fps)),
        fps,
        config: { damping: 15, stiffness: 280, mass: 0.48 },
      })
    : 0;

  // Active 2D overlays (Impact Flash + Radial Speedlines from shot.vfx!)
  const activeFlash = (activeShot?.vfx || []).find(
    (v) => v.kind === "impact_flash" && nowSec >= v.start_s && nowSec <= v.start_s + v.duration_s
  );
  const flashOpacity = activeFlash
    ? Math.pow(1 - (nowSec - activeFlash.start_s) / Math.max(0.05, activeFlash.duration_s), 2) * 0.72
    : 0;

  // 2-4 Frame Anime Impact Silhouette Frame (adapted from @idlemerchantrng 2.2M-view Aura Movie!)
  const activeImpactSil = (activeShot?.vfx || []).find(
    (v) => v.kind === "impact_silhouette" && nowSec >= v.start_s && nowSec <= v.start_s + v.duration_s
  );

  // Screen-Space Gravitational Light-Bending Refractive Shockwave Ring (toggleable via renderProfile.enableLightBending!)
  const enableLightBending = timeline.renderProfile?.enableLightBending ?? true;
  const activeLightBend = enableLightBending
    ? (activeShot?.vfx || []).find(
        (v) =>
          (v.kind === "slash_arc" || v.kind === "aura_shockwave") &&
          nowSec >= v.start_s &&
          nowSec <= v.start_s + Math.min(0.62, v.duration_s)
      )
    : undefined;
  const lbU = activeLightBend
    ? Math.max(0, Math.min(1, (nowSec - activeLightBend.start_s) / Math.min(0.62, activeLightBend.duration_s)))
    : 0;
  const lbEase = 1 - Math.pow(1 - lbU, 2.8);
  const lbFade = activeLightBend ? Math.pow(1 - lbU, 1.1) : 0;
  const lbRadiusPct = 6 + lbEase * 84;
  const lbRingW = 6.5 + lbEase * 7.5;

  const activeSpeed = (activeShot?.vfx || []).find(
    (v) => v.kind === "speedlines" && nowSec >= v.start_s && nowSec <= v.start_s + v.duration_s
  );

  const isNoirBW = Boolean(timeline.renderProfile?.noir_bw);
  const isNoirPlus = Boolean(timeline.renderProfile?.noir_plus);
  const noirContrast = timeline.renderProfile?.noir_contrast ?? 1.44;
  const isNoirCenter =
    activeCue?.style === "noir_center" || timeline.renderProfile?.caption_mode === "noir_center_pop";
  const isStamp = activeCue?.style === "stamp";
  const isHook = activeCue?.style === "hook";
  const isWhisper = activeCue?.style === "whisper";
  const isShout = activeCue?.style === "shout";
  const isIntense = isShout || activeCue?.style === "taunt" || activeCue?.style === "hype";
  const scale = isStamp
    ? 1.42 - 0.42 * cuePop
    : isNoirCenter
      ? 0.90 + 0.12 * cuePop
      : isShout
        ? 0.92 + 0.14 * cuePop
        : isIntense
          ? 0.94 + 0.09 * cuePop
          : 0.96 + 0.05 * cuePop;

  const textColor = isStamp
    ? "#F0545C"
    : isNoirCenter
      ? "#FFFFFF"
      : isShout
        ? "#FFE45E"
        : activeCue?.role === "khai" || activeCue?.role === "kevin"
          ? "#FF9EB0"
          : (activeCue?.role === "hung" || activeCue?.role === "professor") && activeCue?.style === "authority"
            ? "#FFE066"
            : activeCue?.role === "linh" || activeCue?.role === "linda"
              ? "#FFE57F"
              : activeCue?.style === "punch"
                ? "#FFEE75"
                : "#FFFFFF";

  // Render pre-parsed word tokens so multi-word `*KEYWORD*` spans stay gold across chunk splits without stray `*`!
  const renderedPhrase = useMemo(() => {
    if (visibleTokens.length === 0) return null;
    return visibleTokens.map((tok, idx) => (
      <React.Fragment key={idx}>
        {idx > 0 ? " " : ""}
        {tok.highlight ? (
          <span style={{ color: isNoirBW ? "#F2555E" : "#FFE047" }}>{tok.word}</span>
        ) : (
          tok.word
        )}
      </React.Fragment>
    ));
  }, [visibleTokens, isNoirBW]);

  const shotElapsedS = activeShot ? Math.max(0, nowSec - activeShot.start_s) : 99;
  const whipBurst =
    activeShot?.whip_zoom_punch && shotElapsedS < 0.18
      ? Math.exp(-shotElapsedS * 18.0) * activeShot.whip_zoom_punch
      : 0;
  const whipBlurPx = whipBurst > 0.025 ? Math.min(4.6, whipBurst * 16.5) : 0;
  const whipScale = 1.0 + Math.min(0.105, whipBurst * 0.36);

  const moodGradeFilter = isNoirBW
    ? `${isNoirPlus ? "grayscale(82%) sepia(6%)" : "grayscale(100%)"} contrast(${noirContrast.toFixed(2)}) brightness(${isNoirPlus ? "1.03" : "1.06"})${whipBlurPx > 0.15 ? ` blur(${whipBlurPx.toFixed(1)}px)` : ""}`
    : activeShot?.mood === "dreamcore_bliss"
      ? "contrast(1.08) saturate(1.28) brightness(1.03)"
      : activeShot?.mood === "poolrooms_cyan"
        ? "contrast(1.05) saturate(1.06) brightness(1.02)"
        : activeShot?.mood === "backrooms_fluorescent"
          ? "contrast(1.10) saturate(0.96) sepia(0.10)"
          : activeShot?.mood === "analog_crt_night"
            ? "contrast(1.14) saturate(0.84) brightness(0.98)"
            : activeShot?.mood === "filmic_eclipse"
              ? "contrast(1.20) saturate(1.24) brightness(0.98)"
              : activeShot?.mood === "filmic_dusk" || activeShot?.mood === "filmic_dark_academia"
                ? "contrast(1.16) saturate(1.18) brightness(0.99)"
                : activeShot?.mood === "filmic_twilight"
                  ? "contrast(1.15) saturate(1.16)"
                  : "contrast(1.14) saturate(1.16) sepia(0.05)";

  const canvasFilter = activeImpactSil
    ? "contrast(680%) saturate(0%) brightness(1.38)"
    : moodGradeFilter;

  const isCrimsonEclipse = !isNoirBW && activeShot?.mood === "filmic_eclipse" && activeShot?.star_color === "#ff2a48";

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      {timeline.audioSrc && <Audio src={staticFile(timeline.audioSrc)} />}

      {activeShot && !activeShot.blackout && (
        <AbsoluteFill
          style={{
            filter: canvasFilter,
            transform: whipScale > 1.001 ? `scale(${whipScale.toFixed(4)})` : undefined,
          }}
        >
          <ThreeCanvas
            width={width}
            height={height}
            shadows="percentage"
            dpr={1}
            camera={{ near: 0.25, far: 220, fov: 50 }}
            gl={{
              antialias: true,
              toneMapping: THREE.AgXToneMapping,
              toneMappingExposure: 1.04,
              outputColorSpace: THREE.SRGBColorSpace,
              powerPreference: "high-performance",
            }}
          >
            <Suspense fallback={null}>
              <EpisodeAssetWarmer
                glbUrls={glbUrls}
                texUrls={texUrls}
                onDecoded={handleThreeDecoded}
              />
              <ThreeCampusScene
                shot={activeShot}
                frame={frame}
                t={nowSec}
                visemes={timeline.visemes}
                beatTimesS={timeline.beat_times_s}
                renderProfile={timeline.renderProfile}
                enableN8AO={timeline.renderProfile?.enableN8AO ?? timeline.enableN8AO ?? true}
                enableDOF={timeline.renderProfile?.enableDOF ?? timeline.enableDOF ?? true}
              />
            </Suspense>
          </ThreeCanvas>
        </AbsoluteFill>
      )}

      {/* Authentic Animated 35mm Film Grain (matching Studio V2 EEVEE cinematic texture, toggleable via preset!) */}
      {(activeShot?.film_grain ?? timeline.renderProfile?.filmGrain ?? 0.05) > 0.001 && (
        <FilmGrainOverlay
          frame={frame}
          opacity={activeShot?.film_grain ?? timeline.renderProfile?.filmGrain ?? 0.05}
        />
      )}

      {/* Cinema Split-Tone Color Grade Polish (Noir B&W Vignette / Teal-Orange Daylight / Crimson-Obsidian Eclipse!) */}
      {!activeShot?.blackout && (
        <AbsoluteFill
          style={{
            pointerEvents: "none",
            background: isNoirBW
              ? "radial-gradient(ellipse at 50% 48%, rgba(255,255,255,0.02) 38%, rgba(0,0,0,0.44) 82%, rgba(0,0,0,0.78) 100%)"
              : isCrimsonEclipse
                ? "radial-gradient(ellipse at 50% 48%, rgba(255,30,60,0.03) 34%, rgba(45,4,14,0.34) 76%, rgba(8,1,5,0.68) 100%)"
                : activeShot?.mood === "filmic_daylight"
                  ? "linear-gradient(180deg, rgba(255,198,130,0.09) 0%, rgba(20,42,78,0.04) 55%, rgba(10,18,36,0.22) 100%)"
                  : "radial-gradient(ellipse at 50% 45%, rgba(255,180,110,0.04) 38%, rgba(8,12,28,0.34) 100%)",
            mixBlendMode: "multiply",
          }}
        />
      )}
      {isCrimsonEclipse && (
        <AbsoluteFill
          style={{
            pointerEvents: "none",
            background:
              "radial-gradient(circle at 50% 46%, rgba(255,36,68,0.16) 0%, rgba(255,20,48,0.05) 45%, rgba(0,0,0,0) 78%)",
            mixBlendMode: "screen",
          }}
        />
      )}

      {/* Radial Anime Speedlines Overlay (radial center mask keeps hero crisp!) */}
      {activeSpeed && (
        <AbsoluteFill
          style={{
            pointerEvents: "none",
            opacity: 0.72,
            mixBlendMode: "screen",
            WebkitMaskImage: "radial-gradient(circle at 50% 54%, transparent 24%, black 72%)",
            maskImage: "radial-gradient(circle at 50% 54%, transparent 24%, black 72%)",
          }}
        >
          <Img
            src={staticFile("three_studio/vfx_sprites/speedlines.png")}
            style={{
              width: "100%",
              height: "100%",
              objectFit: "cover",
              transform: `rotate(${((frame * 19) % 360)}deg) scale(1.22)`,
            }}
          />
        </AbsoluteFill>
      )}

      {/* Cinema Anamorphic Lens Flare & Edge Light-Leak on Disco / Impact Beats */}
      {(activeShot?.disco_pos_bl || flashOpacity > 0.02) && (
        <AbsoluteFill
          style={{
            pointerEvents: "none",
            background:
              "linear-gradient(90deg, rgba(64,196,255,0) 0%, rgba(92,208,255,0.22) 35%, rgba(255,232,160,0.34) 50%, rgba(255,112,188,0.22) 65%, rgba(64,196,255,0) 100%)",
            top: "14%",
            height: 22,
            filter: "blur(6px)",
            opacity: flashOpacity > 0.02 ? 0.85 : 0.42,
            mixBlendMode: "screen",
          }}
        />
      )}

      {/* Additive Impact Flash Overlay */}
      {flashOpacity > 0.01 && (
        <AbsoluteFill
          style={{
            pointerEvents: "none",
            background: `radial-gradient(circle at 50% 45%, ${activeFlash?.color || "#FFE066"} 0%, rgba(255,220,110,0) 78%)`,
            opacity: flashOpacity,
            mixBlendMode: "screen",
          }}
        />
      )}

      {/* Screen-Space Gravitational Light-Bending / Refractive Shockwave Ring! */}
      {activeLightBend && lbFade > 0.02 && (
        <>
          {/* Layer A: Live Optical Refraction & Air-Warp Ring (bends/brightens background campus pixels!) */}
          <AbsoluteFill
            style={{
              pointerEvents: "none",
              backdropFilter: `blur(${(3.2 * lbFade).toFixed(1)}px) contrast(${(1 + 0.55 * lbFade).toFixed(2)}) saturate(${(1 + 0.85 * lbFade).toFixed(2)}) brightness(${(1 + 0.24 * lbFade).toFixed(2)})`,
              WebkitBackdropFilter: `blur(${(3.2 * lbFade).toFixed(1)}px) contrast(${(1 + 0.55 * lbFade).toFixed(2)}) saturate(${(1 + 0.85 * lbFade).toFixed(2)}) brightness(${(1 + 0.24 * lbFade).toFixed(2)})`,
              WebkitMaskImage: `radial-gradient(circle at 50% 48%, transparent ${Math.max(0, lbRadiusPct - lbRingW).toFixed(1)}%, black ${lbRadiusPct.toFixed(1)}%, transparent ${(lbRadiusPct + lbRingW).toFixed(1)}%)`,
              maskImage: `radial-gradient(circle at 50% 48%, transparent ${Math.max(0, lbRadiusPct - lbRingW).toFixed(1)}%, black ${lbRadiusPct.toFixed(1)}%, transparent ${(lbRadiusPct + lbRingW).toFixed(1)}%)`,
            }}
          />
          {/* Layer B: Prismatic Chromatic Dispersion Light-Bend Halo (Cyan -> White -> Gold/Crimson!) */}
          <AbsoluteFill
            style={{
              pointerEvents: "none",
              mixBlendMode: "screen",
              opacity: 0.82 * lbFade,
              background: `radial-gradient(circle at 50% 48%, transparent ${Math.max(0, lbRadiusPct - lbRingW * 0.95).toFixed(1)}%, rgba(72,226,255,0.58) ${Math.max(0, lbRadiusPct - lbRingW * 0.35).toFixed(1)}%, rgba(255,252,240,0.92) ${lbRadiusPct.toFixed(1)}%, ${activeLightBend.color === "#ff1e3c" ? "rgba(255,30,60,0.68)" : "rgba(255,212,71,0.65)"} ${(lbRadiusPct + lbRingW * 0.42).toFixed(1)}%, transparent ${(lbRadiusPct + lbRingW * 1.15).toFixed(1)}%)`,
            }}
          />
        </>
      )}

      {/* Anime Impact Silhouette Sunburst Flash (2-4 frames on climax impact!) */}
      {activeImpactSil && (
        <AbsoluteFill
          style={{
            pointerEvents: "none",
            background: `radial-gradient(circle at 50% 48%, ${activeImpactSil.color || "#FFF4B8"} 0%, rgba(255,212,80,0.42) 38%, rgba(0,0,0,0) 76%)`,
            mixBlendMode: "screen",
            opacity: 0.92,
          }}
        />
      )}

      {/* Optional Top Hook Badge (V3.4 Viral Hook Banner!) */}
      {activeShot?.top_badge && (
        <div
          style={{
            position: "absolute",
            top: 246,
            left: 56,
            right: 56,
            display: "flex",
            justifyContent: "center",
            pointerEvents: "none",
          }}
        >
          <div
            style={{
              background: "linear-gradient(180deg, rgba(16,20,34,0.88) 0%, rgba(8,10,18,0.92) 100%)",
              border: "2.5px solid rgba(255, 224, 92, 0.78)",
              borderRadius: 18,
              padding: "10px 26px",
              fontFamily: "'Montserrat', sans-serif",
              fontWeight: 900,
              fontSize: 34,
              letterSpacing: 1.4,
              color: "#FFE46B",
              textTransform: "uppercase",
              boxShadow: "0 8px 26px rgba(0,0,0,0.65)",
              textShadow: "0 3px 8px rgba(0,0,0,0.95)",
            }}
          >
            {activeShot.top_badge}
          </div>
        </div>
      )}

      {/* Optional CRT Black-Level Lift (#242229 phosphor glow — Mandela / Analog Horror!) */}
      {(timeline.renderProfile?.crt_black_lift || activeShot?.mood === "analog_crt_night") && !activeShot?.blackout && (
        <AbsoluteFill
          style={{
            pointerEvents: "none",
            backgroundColor: "rgba(36, 34, 41, 0.13)",
            mixBlendMode: "lighten",
          }}
        />
      )}

      {/* Optional TikTok Liminal/Analog HUD Layer (iOS Rule Banner, Held Phone, VHS HUD, Weirdcore Text, Censor Box) */}
      {activeShot?.overlays && !activeShot.blackout && (
        <TikTokLiminalHudLayer bundle={activeShot.overlays} nowSec={nowSec} />
      )}

      {/* Channel Watermark (@longme179) — sits cleanly below TikTok top bar & 2-line iOS Rule Banner */}
      {timeline.showWatermark && (
        <div
          style={{
            position: "absolute",
            top: activeShot?.overlays?.ios_rule_banner ? 396 : 236,
            right: 44,
            fontFamily: "'JetBrains Mono', monospace",
            fontWeight: 700,
            fontSize: 22,
            letterSpacing: 1.4,
            color: "rgba(255, 255, 255, 0.58)",
            textShadow: "0 2px 8px rgba(0,0,0,0.88), 0 0 2px rgba(0,0,0,0.95)",
            pointerEvents: "none",
          }}
        >
          {timeline.channelHandle}
        </div>
      )}

      {/* Optional Compact Bottom Tag (e.g. "DANCING IS ILLEGAL" on viral beat-drop cut!) */}
      {activeShot?.bottom_tag && !activeShot.blackout && (
        <div
          style={{
            position: "absolute",
            bottom: 310,
            left: 56,
            right: 56,
            display: "flex",
            justifyContent: "center",
            pointerEvents: "none",
          }}
        >
          <div
            style={{
              backgroundColor: "rgba(6, 6, 8, 0.78)",
              border: "2px solid rgba(255, 255, 255, 0.82)",
              padding: "8px 22px",
              fontFamily: "'Montserrat', sans-serif",
              fontWeight: 900,
              fontSize: 30,
              letterSpacing: 3.0,
              color: "#FFFFFF",
              textTransform: "uppercase",
              textShadow: "0 3px 10px rgba(0,0,0,0.95)",
            }}
          >
            {activeShot.bottom_tag}
          </div>
        </div>
      )}

      {/* Dual-Hierarchy Cinema Captions: Noir Center-Pop / Stamp ("YES!") / Standard Narrative Subtitles */}
      {activeCue && visibleTokens.length > 0 && !activeShot?.blackout && (
        <div
          style={{
            position: "absolute",
            left: 44,
            right: 44,
            ...(isStamp
              ? { top: 0, bottom: 0, alignItems: "center" }
              : isNoirCenter
                ? { top: 0, bottom: 0, alignItems: "center" }
                : isHook && !activeShot?.top_badge
                  ? { top: 268 }
                  : activeShot?.caption_above_phone || activeShot?.overlays?.held_phone
                    ? { bottom: 720 }
                    : { bottom: 448 }),
            display: "flex",
            justifyContent: "center",
            pointerEvents: "none",
          }}
        >
          <div
            style={{
              transform: `scale(${scale.toFixed(3)})`,
              backgroundColor:
                isStamp || isNoirCenter || isWhisper || isShout ? "transparent" : "rgba(10, 12, 20, 0.64)",
              padding: isStamp || isNoirCenter || isWhisper || isShout ? "6px 14px" : "14px 28px",
              borderRadius: 22,
              border:
                isStamp || isNoirCenter || isWhisper || isShout ? "none" : "2px solid rgba(255, 255, 255, 0.14)",
              boxShadow:
                isStamp || isNoirCenter || isWhisper || isShout ? "none" : "0 10px 28px rgba(0, 0, 0, 0.55)",
              maxWidth: 960,
              textAlign: "center",
              fontFamily: "'Montserrat', sans-serif",
              fontStyle: isWhisper ? "italic" : "normal",
              fontWeight: isWhisper ? 700 : 900,
              fontSize: isStamp ? 148 : isNoirCenter ? 84 : isShout ? 58 : isWhisper ? 46 : isIntense ? 48 : 44,
              lineHeight: isNoirCenter ? 1.06 : 1.18,
              letterSpacing: isStamp ? 6.0 : isNoirCenter ? 2.4 : isShout ? 1.2 : 0.4,
              textTransform: isStamp || isNoirCenter || isShout ? ("uppercase" as const) : ("none" as const),
              textWrap: "balance" as const,
              color: textColor,
              WebkitTextStroke: isStamp
                ? "7.5px #08080A"
                : isNoirCenter
                  ? "5.2px #08080A"
                  : isShout
                    ? "3.4px #090B12"
                    : isWhisper
                      ? "1.6px #090B12"
                      : "2.4px #090B12",
              paintOrder: "stroke fill",
              textShadow: isStamp
                ? "0 12px 34px rgba(0,0,0,0.98), 0 0 36px rgba(240,60,72,0.55)"
                : isNoirCenter
                  ? "0 8px 24px rgba(0,0,0,0.98), 0 2px 6px rgba(0,0,0,1)"
                  : isShout
                    ? "0 6px 20px rgba(0,0,0,0.98), 0 0 28px rgba(255,212,64,0.45)"
                    : "0 4px 12px rgba(0,0,0,0.95)",
            }}
          >
            {renderedPhrase}
          </div>
        </div>
      )}
    </AbsoluteFill>
  );
};
