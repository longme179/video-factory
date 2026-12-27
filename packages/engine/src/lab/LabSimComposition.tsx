import React from "react";
import { AbsoluteFill, Audio, staticFile, useCurrentFrame } from "remotion";
import { LabOscilloscopeHud } from "./LabOscilloscopeHud";
import { PolyrhythmOrreryStage } from "./PolyrhythmOrreryStage";
import { SirenLabStage } from "./SirenLabStage";
import type { LabTimeline } from "./types";

interface LabSimCompositionProps {
  timeline: LabTimeline;
}

function formatRecClock(baseHours: number, baseMins: number, baseSecs: number, elapsedSec: number): string {
  const total = Math.floor(baseHours * 3600 + baseMins * 60 + baseSecs + elapsedSec);
  const hh = String(Math.floor(total / 3600) % 24).padStart(2, "0");
  const mm = String(Math.floor((total % 3600) / 60)).padStart(2, "0");
  const ss = String(total % 60).padStart(2, "0");
  return `${hh}:${mm}:${ss}`;
}

export const LabSimComposition: React.FC<LabSimCompositionProps> = ({ timeline }) => {
  const frame = useCurrentFrame();
  const fps = timeline.fps || 60;
  const clampedIdx = Math.max(0, Math.min(timeline.frames.length - 1, frame));
  const current = timeline.frames[clampedIdx];
  const nowSec = frame / fps;

  // Find active minimalist retro caption
  const activeCaption = timeline.captions.find((c) => nowSec >= c.startSec && nowSec <= c.endSec);

  // Subtle blinking REC LED dot (1 Hz)
  const recBlink = Math.floor(nowSec * 2) % 2 === 0;
  const isPowerLost = current.p === "exterior-spindown";
  const recClock = formatRecClock(3, 17, 0, nowSec);

  // Subtle camera micro-shake during loud climax / peak
  const shakeAmt = current.p === "organ-8rotor" ? 0.55 : current.amp * 0.85;
  const dx = Math.sin(frame * 0.73) * shakeAmt;
  const dy = Math.cos(frame * 0.91) * shakeAmt;

  const pillColor = timeline.accentColor ?? "#E5284B";
  const pillGlow = timeline.accentGlow ?? pillColor;
  const isLongBanner = timeline.hookBanner.length > 30;

  return (
    <AbsoluteFill style={{ backgroundColor: "#040507", overflow: "hidden" }}>
      <Audio src={staticFile(timeline.audioSrc)} />

      {/* Center Interactive 2.5D Physics Stage */}
      <AbsoluteFill style={{ transform: `translate(${dx.toFixed(2)}px, ${dy.toFixed(2)}px)` }}>
        {timeline.experiment === "polyrhythm-chords" ? (
          <PolyrhythmOrreryStage timeline={timeline} frameIndex={clampedIdx} current={current} />
        ) : (
          <SirenLabStage timeline={timeline} frameIndex={clampedIdx} current={current} />
        )}
      </AbsoluteFill>

      {/* LAYER 1: PERSISTENT TOP HOOK BANNER + ANALOG CCTV TELEMETRY */}
      <div
        style={{
          position: "absolute",
          top: 326,
          left: 0,
          right: 0,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          zIndex: 10,
        }}
      >
        <div
          style={{
            background:
              pillColor !== pillGlow
                ? `linear-gradient(135deg, ${pillColor} 0%, #0EA5E9 100%)`
                : pillColor,
            color: "#FFFFFF",
            fontFamily: "'Montserrat', sans-serif",
            fontWeight: 900,
            fontSize: isLongBanner ? 38 : 47,
            letterSpacing: 0.4,
            padding: isLongBanner ? "13px 26px" : "13px 34px",
            borderRadius: 14,
            boxShadow: `0 10px 34px ${pillGlow}66, inset 0 2px 0 rgba(255,255,255,0.26)`,
            textTransform: "uppercase",
            lineHeight: 1.05,
            whiteSpace: "nowrap",
          }}
        >
          {timeline.hookBanner}
        </div>

        {/* Analog REC / LAB-XX / Clock strip */}
        <div
          style={{
            marginTop: 18,
            display: "flex",
            alignItems: "center",
            gap: 20,
            fontFamily: "'JetBrains Mono', monospace",
            fontWeight: 700,
            fontSize: 23,
            letterSpacing: 2.2,
            color: isPowerLost ? "#FF5E57" : "rgba(240, 244, 248, 0.88)",
            textShadow: "0 2px 10px rgba(0,0,0,0.95)",
          }}
        >
          <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
            <span
              style={{
                width: 11,
                height: 11,
                borderRadius: "50%",
                backgroundColor: "#FF3344",
                opacity: recBlink ? 1 : 0.2,
                boxShadow: "0 0 10px #FF3344",
                display: "inline-block",
              }}
            />
            REC
          </span>
          <span>{current.c}</span>
          <span>{isPowerLost ? "POWER LOST" : recClock}</span>
        </div>
      </div>

      {/* LAYER 3: MINIMALIST RETRO INSTRUMENT SUBTITLE */}
      {activeCaption && (
        <div
          style={{
            position: "absolute",
            left: 72,
            right: 72,
            bottom: 582,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            gap: 8,
            zIndex: 10,
          }}
        >
          {activeCaption.lines.map((line, i) => (
            <div
              key={i}
              style={{
                fontFamily: "'JetBrains Mono', monospace",
                fontWeight: 700,
                fontSize: 40,
                lineHeight: 1.18,
                letterSpacing: 2.4,
                color: "#F7F5EE",
                textAlign: "center",
                textTransform: "uppercase",
                textShadow:
                  "0 4px 16px rgba(0,0,0,0.95), 0 0 18px rgba(244, 162, 54, 0.22)",
              }}
            >
              {line}
            </div>
          ))}
        </div>
      )}

      {/* LAYER 4: PERSISTENT ANALOG OSCILLOSCOPE + 7-SEGMENT LED + PIANO-ROLL HUD */}
      <div style={{ position: "relative", zIndex: 10, width: "100%", height: "100%" }}>
        <LabOscilloscopeHud timeline={timeline} frameIndex={clampedIdx} current={current} />
      </div>

      {/* ANALOG CRT SCANLINES + WARM VIGNETTE + SUBTLE FILM GRAIN OVERLAY */}
      <AbsoluteFill
        style={{
          pointerEvents: "none",
          zIndex: 20,
          backgroundImage:
            "repeating-linear-gradient(0deg, rgba(0,0,0,0.16) 0px, rgba(0,0,0,0.16) 1px, transparent 1px, transparent 4px)",
        }}
      />
      <AbsoluteFill
        style={{
          pointerEvents: "none",
          zIndex: 21,
          background:
            "radial-gradient(ellipse at 50% 48%, rgba(0,0,0,0) 44%, rgba(0,0,0,0.68) 100%)",
        }}
      />
    </AbsoluteFill>
  );
};
