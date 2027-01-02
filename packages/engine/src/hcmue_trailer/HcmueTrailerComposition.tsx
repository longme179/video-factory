import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ThreeCanvas } from "@remotion/three";
import {
  AbsoluteFill,
  Audio,
  continueRender,
  delayRender,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import {
  evaluateDirectorFrame,
  TRAILER_COLDOPEN_DURATION_SEC,
  TRAILER_DURATION_SEC,
  TRAILER_FPS,
  TRAILER_HOOKB_DURATION_SEC,
  type TrailerVariant,
} from "./directorTimeline";
import { HcmueTrailerScene } from "./HcmueTrailerScene";
import { loadTrailerVoxelBundle, type TrailerVoxelBundle } from "./voxelLoader";

const MANIFEST_URL = staticFile("hcmue_trailer/voxel_manifest.json");
const BIN_URL = staticFile("hcmue_trailer/hcmue_voxels.bin");
const HDR_URL = staticFile("hcmue_trailer/saigon_sky.hdr");
const AUDIO_URL = staticFile("hcmue_trailer/trailer_master.wav");
const AUDIO_HOOKB_URL = staticFile("hcmue_trailer/trailer_master_hookb.wav");
const AUDIO_COLDOPEN_URL = staticFile("hcmue_trailer/trailer_master_coldopen.wav");

const FilmGrainOverlay: React.FC<{ frame: number; opacity?: number }> = ({ frame, opacity = 0.11 }) => {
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
    let s = ((frame + 1) * 2654435761) >>> 0;
    for (let i = 0; i < data.length; i += 4) {
      s ^= s << 13;
      s ^= s >>> 17;
      s ^= s << 5;
      const n = 98 + (((s & 0xff) + ((s >>> 8) & 0xff)) >> 2);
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

export interface HcmueTrailerProps {
  variant?: TrailerVariant;
}

export const HcmueTrailerComposition: React.FC<HcmueTrailerProps> = ({ variant = "original" }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const timeSec = frame / (fps || TRAILER_FPS);
  const state = useMemo(() => evaluateDirectorFrame(timeSec, variant), [timeSec, variant]);
  const isHookB = variant === "hookB";
  const isColdOpen = variant === "coldOpen";
  const totalDurSec = isColdOpen
    ? TRAILER_COLDOPEN_DURATION_SEC
    : isHookB
    ? TRAILER_HOOKB_DURATION_SEC
    : TRAILER_DURATION_SEC;
  const audioSrc = isColdOpen ? AUDIO_COLDOPEN_URL : isHookB ? AUDIO_HOOKB_URL : AUDIO_URL;
  const hookBLocatorT = Math.max(0, Math.min(1, (timeSec - 1.35) / 1.45));
  const hookBLocatorEase = hookBLocatorT * hookBLocatorT * (3 - 2 * hookBLocatorT);
  const hookBLocatorTop = 685 + hookBLocatorEase * 320;

  const [bundle, setBundle] = useState<TrailerVoxelBundle | null>(null);
  const [envReady, setEnvReady] = useState(false);
  const [handle] = useState(() => delayRender("Loading 6.77M HCMUE Voxels + HDRI"));
  const releasedRef = useRef(false);

  useEffect(() => {
    let alive = true;
    loadTrailerVoxelBundle(MANIFEST_URL, BIN_URL)
      .then((b) => {
        if (alive) setBundle(b);
      })
      .catch((err) => {
        console.error("Failed loading trailer voxel bundle:", err);
        if (alive && !releasedRef.current) {
          releasedRef.current = true;
          continueRender(handle);
        }
      });
    return () => {
      alive = false;
    };
  }, [handle]);

  const handleEnvReady = useCallback(() => {
    setEnvReady(true);
  }, []);

  useEffect(() => {
    if (bundle && envReady && !releasedRef.current) {
      const r1 = requestAnimationFrame(() => {
        requestAnimationFrame(() => {
          if (!releasedRef.current) {
            releasedRef.current = true;
            continueRender(handle);
          }
        });
      });
      return () => cancelAnimationFrame(r1);
    }
  }, [bundle, envReady, handle]);

  return (
    <AbsoluteFill style={{ backgroundColor: "#050304", overflow: "hidden" }}>
      <Audio src={audioSrc} />

      {bundle && (
        <ThreeCanvas
          width={width}
          height={height}
          shadows="percentage"
          dpr={1}
          gl={{
            antialias: true,
            powerPreference: "high-performance",
            preserveDrawingBuffer: true,
          }}
          camera={{ fov: state.camFov, near: 1.8, far: 5200 }}
        >
          <HcmueTrailerScene
            bundle={bundle}
            hdrUrl={HDR_URL}
            state={state}
            onEnvReady={handleEnvReady}
          />
        </ThreeCanvas>
      )}

      {/* Subtle top/bottom vertical cinema atmospheric framing gradient */}
      <AbsoluteFill
        style={{
          pointerEvents: "none",
          background:
            "linear-gradient(180deg, rgba(6,3,3,0.42) 0%, rgba(6,3,3,0.0) 14%, rgba(6,3,3,0.0) 84%, rgba(6,3,3,0.52) 100%)",
        }}
      />

      {/* Deterministic 35mm organic film grain */}
      <FilmGrainOverlay frame={frame} opacity={0.1} />

      {/* Opening locator — Hook-B floats in the clean amber sky band between Block A and the Portal */}
      {state.locatorOpacity > 0.005 &&
        (isHookB ? (
          <div
            style={{
              position: "absolute",
              top: hookBLocatorTop,
              left: 0,
              right: 0,
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              opacity: state.locatorOpacity,
              pointerEvents: "none",
            }}
          >
            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: 16,
                fontFamily: "'Montserrat', sans-serif",
                fontWeight: 900,
                fontSize: 48,
                letterSpacing: "0.28em",
                paddingLeft: "0.28em",
                color: "#fff7ef",
                textShadow:
                  "0 0 28px rgba(249,115,22,0.55), 0 4px 22px rgba(0,0,0,0.98), 0 0 12px rgba(0,0,0,0.88)",
              }}
            >
              <span
                style={{
                  width: 36,
                  height: 3,
                  backgroundColor: "#f97316",
                  boxShadow: "0 0 14px rgba(249,115,22,0.95)",
                }}
              />
              <span>HCMUE</span>
              <span
                style={{
                  width: 36,
                  height: 3,
                  backgroundColor: "#f97316",
                  boxShadow: "0 0 14px rgba(249,115,22,0.95)",
                }}
              />
            </div>
            <div
              style={{
                marginTop: 10,
                fontFamily: "'JetBrains Mono', monospace",
                fontWeight: 700,
                fontSize: 22,
                letterSpacing: "0.24em",
                paddingLeft: "0.24em",
                color: "rgba(255, 236, 214, 0.96)",
                textShadow: "0 2px 16px rgba(0,0,0,0.98), 0 0 10px rgba(0,0,0,0.9)",
              }}
            >
              280 AN DUONG VUONG · SAIGON
            </div>
          </div>
        ) : (
          <div
            style={{
              position: "absolute",
              left: 68,
              bottom: 185,
              opacity: state.locatorOpacity,
              fontFamily: "'JetBrains Mono', monospace",
              color: "rgba(255, 236, 214, 0.92)",
              fontSize: 24,
              letterSpacing: "0.24em",
              textTransform: "uppercase",
              textShadow: "0 2px 18px rgba(0,0,0,0.92)",
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
              <span
                style={{
                  width: 34,
                  height: 2,
                  backgroundColor: "#f97316",
                  boxShadow: "0 0 12px rgba(249,115,22,0.85)",
                }}
              />
              <span>280 AN DUONG VUONG · SAIGON</span>
            </div>
          </div>
        ))}

      {/* Cold-Open Frame-0 Viral Cinema Hook ("WHAT IF AN INCURSION HIT HCMUE?") */}
      {state.coldHookOpacity > 0.005 && (
        <div
          style={{
            position: "absolute",
            top: 805,
            left: 0,
            right: 0,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            opacity: state.coldHookOpacity,
            transform: `scale(${state.coldHookScale})`,
            pointerEvents: "none",
            padding: "42px 56px",
            background:
              "radial-gradient(ellipse 72% 68% at 50% 50%, rgba(10,3,2,0.56) 0%, rgba(10,3,2,0.22) 48%, rgba(10,3,2,0.0) 76%)",
          }}
        >
          <div
            style={{
              textAlign: "center",
              fontFamily: "'Montserrat', sans-serif",
              fontWeight: 900,
              fontSize: 52,
              lineHeight: 1.22,
              letterSpacing: "0.14em",
              paddingLeft: "0.14em",
              color: "#fff8f0",
              textShadow:
                "0 0 26px rgba(0,0,0,0.98), 0 6px 24px rgba(0,0,0,0.98), 0 0 38px rgba(249,115,22,0.42)",
            }}
          >
            <div>WHAT IF AN INCURSION</div>
            <div style={{ marginTop: 6 }}>
              HIT{" "}
              <span
                style={{
                  color: "#fb923c",
                  textShadow:
                    "0 0 34px rgba(249,115,22,0.85), 0 6px 24px rgba(0,0,0,0.98)",
                }}
              >
                HCMUE
              </span>
              ?
            </div>
          </div>
          <div
            style={{
              marginTop: 18,
              display: "flex",
              alignItems: "center",
              gap: 14,
              fontFamily: "'JetBrains Mono', monospace",
              fontWeight: 700,
              fontSize: 22,
              letterSpacing: "0.24em",
              paddingLeft: "0.24em",
              color: "#fff3e6",
              textShadow: "0 2px 16px rgba(0,0,0,0.98), 0 0 12px rgba(0,0,0,0.96)",
            }}
          >
            <span
              style={{
                width: 28,
                height: 2,
                backgroundColor: "#f97316",
                boxShadow: "0 0 12px rgba(249,115,22,0.95)",
              }}
            />
            <span>280 AN DUONG VUONG · SAIGON</span>
            <span
              style={{
                width: 28,
                height: 2,
                backgroundColor: "#f97316",
                boxShadow: "0 0 12px rgba(249,115,22,0.95)",
              }}
            />
          </div>
        </div>
      )}

      {/* Cinema Blackout / Smash-Cut Layer */}
      {state.blackoutOpacity > 0.005 && (
        <AbsoluteFill
          style={{
            backgroundColor: "#020102",
            opacity: state.blackoutOpacity,
            pointerEvents: "none",
          }}
        />
      )}

      {/* Subtle Seismic Burnt-Orange Pulse on the 45.95s Cataclysm Boom */}
      {state.seismicFlashOpacity > 0.005 && (
        <AbsoluteFill
          style={{
            background:
              "radial-gradient(circle at 50% 50%, rgba(255,112,28,0.85) 0%, rgba(168,36,8,0.4) 45%, rgba(0,0,0,0) 80%)",
            opacity: state.seismicFlashOpacity,
            pointerEvents: "none",
          }}
        />
      )}

      {/* Cold-Open Time-Rewind Bridge Card ("60 SECONDS EARLIER") */}
      {state.rewindCardOpacity > 0.005 && (
        <AbsoluteFill
          style={{
            justifyContent: "center",
            alignItems: "center",
            opacity: state.rewindCardOpacity,
            transform: `scale(${state.rewindCardScale})`,
            pointerEvents: "none",
          }}
        >
          <div
            style={{
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              padding: "0 56px",
            }}
          >
            <div
              style={{
                width: 96,
                height: 2,
                backgroundColor: "#f97316",
                boxShadow: "0 0 18px rgba(249,115,22,0.9)",
                marginBottom: 24,
              }}
            />
            <div
              style={{
                fontFamily: "'JetBrains Mono', monospace",
                fontWeight: 700,
                fontSize: 40,
                letterSpacing: "0.3em",
                paddingLeft: "0.3em",
                color: "#f8efe6",
                textShadow:
                  "0 0 28px rgba(249,115,22,0.48), 0 4px 20px rgba(0,0,0,0.95)",
              }}
            >
              60 SECONDS EARLIER
            </div>
            <div
              style={{
                width: 96,
                height: 2,
                backgroundColor: "#f97316",
                boxShadow: "0 0 18px rgba(249,115,22,0.9)",
                marginTop: 24,
              }}
            />
          </div>
        </AbsoluteFill>
      )}

      {/* Mid-Trailer Breathless Pause Title Card ("TWO WORLDS. ONE END.") */}
      {state.midTitleOpacity > 0.005 && (
        <AbsoluteFill
          style={{
            justifyContent: "center",
            alignItems: "center",
            opacity: state.midTitleOpacity,
            transform: `scale(${state.midTitleScale})`,
            pointerEvents: "none",
          }}
        >
          <div
            style={{
              textAlign: "center",
              fontFamily: "'Montserrat', sans-serif",
              fontWeight: 800,
              fontSize: 48,
              lineHeight: 1.45,
              letterSpacing: "0.34em",
              color: "#f8efe6",
              textShadow: "0 0 36px rgba(249, 115, 22, 0.45), 0 4px 20px rgba(0,0,0,0.9)",
              padding: "0 56px",
            }}
          >
            <div>TWO WORLDS.</div>
            <div style={{ color: "#fb923c", marginTop: 14 }}>ONE END.</div>
          </div>
        </AbsoluteFill>
      )}

      {/* Final Title Reveal ("HCMUE Will Return in Avengers: Secret Wars") */}
      {state.endTitleOpacity > 0.005 && (
        <AbsoluteFill
          style={{
            justifyContent: "center",
            alignItems: "center",
            opacity: state.endTitleOpacity,
            transform: `scale(${state.endTitleScale})`,
            pointerEvents: "none",
          }}
        >
          <div style={{ textAlign: "center", padding: "0 56px", maxWidth: 980 }}>
            <div
              style={{
                fontFamily: "'Montserrat', sans-serif",
                fontWeight: 700,
                fontSize: 44,
                letterSpacing: "0.18em",
                paddingLeft: "0.18em",
                color: "#f6efe7",
                textShadow: "0 4px 28px rgba(0,0,0,0.95)",
              }}
            >
              HCMUE Will Return
            </div>
            <div
              style={{
                marginTop: 18,
                marginBottom: 20,
                fontFamily: "'Montserrat', sans-serif",
                fontWeight: 700,
                fontStyle: "italic",
                fontSize: 28,
                letterSpacing: "0.24em",
                paddingLeft: "0.24em",
                color: "rgba(244, 214, 186, 0.76)",
                textShadow: "0 2px 16px rgba(0,0,0,0.92)",
              }}
            >
              in
            </div>
            <div
              style={{
                fontFamily: "'Montserrat', sans-serif",
                fontWeight: 900,
                fontSize: 56,
                lineHeight: 1.24,
                letterSpacing: "0.12em",
                paddingLeft: "0.12em",
                color: "#fb923c",
                textShadow: "0 0 38px rgba(249,115,22,0.68), 0 6px 28px rgba(0,0,0,0.95)",
              }}
            >
              Avengers: Secret Wars
            </div>
          </div>
        </AbsoluteFill>
      )}

      {/* Persistent Subtle Creator Watermark (@longme179) */}
      <div
        style={{
          position: "absolute",
          top: 56,
          right: 52,
          opacity:
            !isHookB && !isColdOpen && timeSec < 0.6
              ? Math.max(0, timeSec / 0.6) * 0.48
              : timeSec > totalDurSec - 0.7
              ? Math.max(0, (totalDurSec - timeSec) / 0.7) * 0.48
              : 0.48,
          fontFamily: "'JetBrains Mono', monospace",
          fontWeight: 700,
          fontSize: 22,
          letterSpacing: "0.1em",
          color: "rgba(255, 245, 235, 0.95)",
          textShadow: "0 2px 12px rgba(0,0,0,0.85)",
          pointerEvents: "none",
        }}
      >
        @longme179
      </div>
    </AbsoluteFill>
  );
};
