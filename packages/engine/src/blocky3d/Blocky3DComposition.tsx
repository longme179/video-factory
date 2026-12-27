import React from "react";
import { AbsoluteFill, Audio, OffthreadVideo, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import type { Blocky3DTimeline, Blocky3DWord } from "./types";

interface Blocky3DCompositionProps {
  timeline: Blocky3DTimeline;
}

function normalizeToken(w: string): string {
  return w.replace(/[^a-zA-Z0-9:]/g, "").toLowerCase();
}

function mergePunctuationTokens(rawWords: Blocky3DWord[]): Blocky3DWord[] {
  const merged: Blocky3DWord[] = [];
  for (const w of rawWords) {
    const trimmed = w.word.trim();
    if (merged.length > 0 && /^[,%.:\-]/.test(trimmed)) {
      const prev = merged[merged.length - 1];
      merged[merged.length - 1] = { ...prev, word: prev.word + trimmed, end: w.end };
    } else {
      merged.push({ ...w, word: trimmed });
    }
  }
  return merged;
}

export const Blocky3DComposition: React.FC<Blocky3DCompositionProps> = ({ timeline }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const nowSec = frame / (fps || timeline.fps || 30);
  const smashEnabled = timeline.beats?.smash_cut_black !== false;
  const smashFrame = typeof timeline.beats?.smash_cut_frame === "number"
    ? timeline.beats.smash_cut_frame
    : timeline.durationInFrames;
  const vignetteStrength = typeof timeline.beats?.vignetteStrength === "number"
    ? timeline.beats.vignetteStrength
    : 0.42;

  // INSTANT SMASH-CUT TO PURE SOLID BLACK (#000000) when enabled (Episode 01 horror ending)
  const isSmashBlack = smashEnabled && frame >= smashFrame;

  const words = React.useMemo(() => mergePunctuationTokens(timeline.words || []), [timeline.words]);
  const ruleSet = React.useMemo(
    () => new Set((timeline.captionTheme?.ruleWords || []).map((x) => x.toLowerCase())),
    [timeline.captionTheme]
  );
  const twistSet = React.useMemo(
    () => new Set((timeline.captionTheme?.twistWords || []).map((x) => x.toLowerCase())),
    [timeline.captionTheme]
  );

  // Determine active 3–4 word punchy caption chunk strictly above bottom 22% safe zone!
  let activeChunk: { word: string; isCurrent: boolean; startSec: number; accent: "none" | "rule" | "twist" }[] = [];
  if (!isSmashBlack && words.length > 0) {
    const activeIdx = words.findIndex((w) => nowSec >= w.start - 0.04 && nowSec <= w.end + 0.14);
    if (activeIdx >= 0) {
      const chunkSize = 4;
      const chunkStart = Math.floor(activeIdx / chunkSize) * chunkSize;
      const slice = words.slice(chunkStart, chunkStart + chunkSize);
      activeChunk = slice.map((w, i) => {
        const norm = normalizeToken(w.word);
        const accent: "none" | "rule" | "twist" = twistSet.has(norm)
          ? "twist"
          : ruleSet.has(norm)
          ? "rule"
          : "none";
        return {
          word: w.word,
          isCurrent: chunkStart + i === activeIdx,
          startSec: w.start,
          accent,
        };
      });
    }
  }

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      <Audio src={staticFile(timeline.audioSrc)} />

      {/* Rendered 3D Low-Poly Blender EEVEE Footage (vanishes cleanly on smashFrame!) */}
      {!isSmashBlack && (
        <OffthreadVideo
          src={staticFile(timeline.videoSrc)}
          muted
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
          }}
        />
      )}

      {/* Subtle Edge Vignette (never obscures center 60% safe zone) */}
      {!isSmashBlack && vignetteStrength > 0 && (
        <AbsoluteFill
          style={{
            pointerEvents: "none",
            background: `radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 56%, rgba(0,0,0,${vignetteStrength.toFixed(2)}) 100%)`,
          }}
        />
      )}

      {/* Subtle Channel Watermark (@longme179) safely inside upper-right below top 12% bar */}
      {!isSmashBlack && timeline.showWatermark && (
        <div
          style={{
            position: "absolute",
            top: 238,
            right: 44,
            fontFamily: "'JetBrains Mono', monospace",
            fontWeight: 700,
            fontSize: 22,
            letterSpacing: 1.4,
            color: "rgba(255, 255, 255, 0.56)",
            textShadow: "0 2px 8px rgba(0,0,0,0.88), 0 0 2px rgba(0,0,0,0.95)",
            pointerEvents: "none",
          }}
        >
          {timeline.channelHandle}
        </div>
      )}

      {/* BOLD WORD-BY-WORD SYNCED CAPTIONS — STRICTLY ABOVE BOTTOM 22% SAFE ZONE (bottom: 24% -> 460px) */}
      {!isSmashBlack && activeChunk.length > 0 && (
        <div
          style={{
            position: "absolute",
            left: 58,
            right: 58,
            bottom: 455,
            display: "flex",
            justifyContent: "center",
            flexWrap: "wrap",
            gap: "8px 18px",
            pointerEvents: "none",
          }}
        >
          {activeChunk.map((tok, i) => {
            const pop = tok.isCurrent
              ? spring({
                  frame: Math.max(0, Math.round((nowSec - tok.startSec) * fps)),
                  fps,
                  config: { damping: 14, stiffness: 260, mass: 0.5 },
                })
              : 0;
            const scale = tok.isCurrent ? 1.0 + 0.08 * pop : 1.0;

            let color = timeline.captionTheme?.primaryColor ?? "#FFFFFF";
            if (tok.accent === "twist") {
              color = timeline.captionTheme?.twistAccentColor ?? "#FF3B47";
            } else if (tok.accent === "rule") {
              color = timeline.captionTheme?.ruleAccentColor ?? "#7CFF9B";
            } else if (tok.isCurrent) {
              color = "#F4F8FF";
            }

            const glowColor =
              tok.accent === "twist"
                ? (timeline.captionTheme?.twistAccentColor === "#FFD700" ? "rgba(255, 215, 0, 0.65)" : "rgba(255, 59, 71, 0.60)")
                : tok.accent === "rule"
                ? "rgba(57, 255, 20, 0.55)"
                : "rgba(0, 0, 0, 0.92)";

            return (
              <span
                key={i}
                style={{
                  display: "inline-block",
                  transform: `scale(${scale.toFixed(3)})`,
                  fontFamily: "'Montserrat', sans-serif",
                  fontWeight: 900,
                  fontSize: tok.isCurrent ? 56 : 52,
                  lineHeight: 1.12,
                  letterSpacing: 0.5,
                  textTransform: "uppercase",
                  color,
                  WebkitTextStroke: "3px #05070B",
                  paintOrder: "stroke fill",
                  textShadow: `0 6px 18px rgba(0,0,0,0.95), 0 0 18px ${glowColor}`,
                  opacity: tok.isCurrent || tok.accent !== "none" ? 1.0 : 0.88,
                }}
              >
                {tok.word}
              </span>
            );
          })}
        </div>
      )}
    </AbsoluteFill>
  );
};
