import React from "react";
import { AbsoluteFill, Audio, staticFile, useCurrentFrame } from "remotion";
import { CoinPhysicsChamber } from "./CoinPhysicsChamber";
import { SplitFlapCounter } from "./SplitFlapCounter";
import type { WealthTimeline } from "./types";

interface WealthMachineCompositionProps {
  timeline: WealthTimeline;
}

function fmtUsd(val: number): string {
  return `$${Math.round(val).toLocaleString("en-US")}`;
}

export const WealthMachineComposition: React.FC<WealthMachineCompositionProps> = ({ timeline }) => {
  const frame = useCurrentFrame();
  const fps = timeline.fps || 60;
  const clampedIdx = Math.max(0, Math.min(timeline.frames.length - 1, frame));
  const current = timeline.frames[clampedIdx];
  const nowSec = frame / fps;

  // Merge Whisper split-punctuation tokens (e.g. "$3" + ",887." -> "$3,887.", "3.2" + "%" -> "3.2%")
  const rawWords = timeline.words || [];
  const words: typeof rawWords = [];
  for (const w of rawWords) {
    const trimmed = w.word.trim();
    if (words.length > 0 && /^[,%.]/.test(trimmed)) {
      const prev = words[words.length - 1];
      words[words.length - 1] = { ...prev, word: prev.word + trimmed, end: w.end };
    } else {
      words.push(w);
    }
  }
  let activeChunk: { word: string; isCurrent: boolean }[] = [];
  if (words.length > 0) {
    const activeIdx = words.findIndex((w) => nowSec >= w.start - 0.06 && nowSec <= w.end + 0.14);
    if (activeIdx >= 0) {
      const chunkSize = 5;
      const chunkStart = Math.floor(activeIdx / chunkSize) * chunkSize;
      const slice = words.slice(chunkStart, chunkStart + chunkSize);
      activeChunk = slice.map((w, i) => ({
        word: w.word,
        isCurrent: chunkStart + i === activeIdx,
      }));
    }
  }

  const yrInt = Math.min(timeline.totalYears, Math.floor(current.y));
  const yearStr = `YR ${String(yrInt).padStart(2, "0")}`;
  const showCta = current.p === "cta" || nowSec >= (timeline.milestones?.cta ?? timeline.durationSec - 8.5);
  const showVerdictGlow = current.p === "verdict" || showCta;

  return (
    <AbsoluteFill
      style={{
        background: "radial-gradient(ellipse at 50% 35%, #161A24 0%, #0B0D11 58%, #050608 100%)",
        overflow: "hidden",
      }}
    >
      <Audio src={staticFile(timeline.audioSrc)} />

      {/* Subtle brushed-obsidian vertical hairline texture */}
      <AbsoluteFill
        style={{
          pointerEvents: "none",
          backgroundImage:
            "repeating-linear-gradient(90deg, rgba(212,175,55,0.015) 0px, rgba(212,175,55,0.015) 1px, transparent 1px, transparent 6px)",
        }}
      />

      {/* TOP SWISS CHRONOMETER HEADER + YEAR SPLIT-FLAP */}
      <div
        style={{
          position: "absolute",
          top: 178,
          left: 64,
          right: 64,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          gap: 16,
          zIndex: 10,
        }}
      >
        {/* Luxury Champagne Brass Eyebrow Pill */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 14,
            padding: "10px 26px",
            borderRadius: 999,
            backgroundColor: "rgba(20, 23, 31, 0.92)",
            border: "1.5px solid rgba(212, 175, 55, 0.55)",
            boxShadow: "0 8px 28px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.08)",
          }}
        >
          <span
            style={{
              width: 9,
              height: 9,
              borderRadius: "50%",
              backgroundColor: "#D4AF37",
              boxShadow: "0 0 10px #D4AF37",
            }}
          />
          <span
            style={{
              fontFamily: "'Montserrat', sans-serif",
              fontWeight: 900,
              fontSize: 28,
              letterSpacing: 3,
              color: "#F6EFE0",
              textTransform: "uppercase",
            }}
          >
            {timeline.hookHeader}
          </span>
        </div>

        {/* Mechanical Solari Split-Flap Row: Left Real Value | Center Year | Right Compound Balance */}
        <div
          style={{
            width: "100%",
            display: "flex",
            justifyContent: "space-between",
            alignItems: "flex-end",
            marginTop: 6,
          }}
        >
          <SplitFlapCounter
            label="CASH REAL POWER"
            text={fmtUsd(current.cr)}
            color="#FF6B57"
            tileWidth={34}
            tileHeight={54}
            fontSize={29}
          />
          <SplitFlapCounter
            label="CHRONO"
            text={yearStr}
            color="#E8C66A"
            tileWidth={31}
            tileHeight={54}
            fontSize={26}
          />
          <SplitFlapCounter
            label="TURBINE BALANCE"
            text={fmtUsd(current.kn)}
            color="#22C58B"
            tileWidth={34}
            tileHeight={54}
            fontSize={29}
          />
        </div>
      </div>

      {/* CENTER DUAL-CHAMBER COIN PHYSICS VAULT & 30-YEAR CHRONOGRAPH CURVE */}
      <CoinPhysicsChamber timeline={timeline} frameIndex={clampedIdx} current={current} />

      {/* MINIMALIST LUXURY SUBTITLES (Clean Ivory & Champagne Brass — zero cartoonish bounce!) */}
      {activeChunk.length > 0 && (
        <div
          style={{
            position: "absolute",
            left: 72,
            right: 72,
            bottom: 318,
            display: "flex",
            justifyContent: "center",
            flexWrap: "wrap",
            gap: "6px 14px",
            zIndex: 15,
          }}
        >
          {activeChunk.map((tok, i) => (
            <span
              key={i}
              style={{
                fontFamily: "'Montserrat', sans-serif",
                fontWeight: tok.isCurrent ? 900 : 700,
                fontSize: 39,
                letterSpacing: 0.4,
                color: tok.isCurrent ? "#F2D27A" : "#F3F1EA",
                textShadow: tok.isCurrent
                  ? "0 4px 18px rgba(0,0,0,0.95), 0 0 16px rgba(212,175,55,0.45)"
                  : "0 4px 14px rgba(0,0,0,0.92)",
              }}
            >
              {tok.word}
            </span>
          ))}
        </div>
      )}

      {/* FINAL VERDICT + SUBTLE LUXURY BIO SIMULATOR CTA TICKER */}
      <div
        style={{
          position: "absolute",
          left: 64,
          right: 64,
          bottom: 206,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          gap: 10,
          zIndex: 15,
        }}
      >
        {showCta ? (
          <div
            style={{
              padding: "13px 30px",
              borderRadius: 10,
              background: "linear-gradient(135deg, rgba(212,175,55,0.22) 0%, rgba(34,197,139,0.18) 100%)",
              border: "1.5px solid rgba(212, 175, 55, 0.72)",
              boxShadow: "0 10px 30px rgba(0,0,0,0.7)",
              fontFamily: "'JetBrains Mono', monospace",
              fontWeight: 800,
              fontSize: 22,
              letterSpacing: 2.2,
              color: "#F6E2A4",
              textTransform: "uppercase",
            }}
          >
            {timeline.ctaLabel}
          </div>
        ) : (
          <div
            style={{
              fontFamily: "'JetBrains Mono', monospace",
              fontSize: 15,
              letterSpacing: 2,
              color: showVerdictGlow ? "rgba(77, 240, 179, 0.85)" : "rgba(212, 175, 55, 0.42)",
            }}
          >
            {showVerdictGlow
              ? `FINAL VERDICT · ${current.rx.toFixed(1)}× REAL PURCHASING POWER`
              : `OBSIDIAN VAULT SIMULATION · ${timeline.channelHandle}`}
          </div>
        )}

        <div
          style={{
            fontFamily: "'JetBrains Mono', monospace",
            fontSize: 14,
            letterSpacing: 1.8,
            color: "rgba(255, 255, 255, 0.36)",
          }}
        >
          {timeline.channelHandle}
        </div>
      </div>

      {/* Subtle warm luxury edge vignette */}
      <AbsoluteFill
        style={{
          pointerEvents: "none",
          zIndex: 20,
          background:
            "radial-gradient(ellipse at 50% 46%, rgba(0,0,0,0) 52%, rgba(0,0,0,0.62) 100%)",
        }}
      />
    </AbsoluteFill>
  );
};
