import React, { useMemo } from "react";
import { interpolate } from "remotion";
import type { WordTimestamp } from "@vf/schema";

interface WordHighlightCaptionProps {
  words: WordTimestamp[];
  currentTimeSec: number;
  accentColor: string;
}

interface CaptionChunk {
  words: WordTimestamp[];
  start: number;
  end: number;
}

const PUNCT_END = /[.!?…,:;]$/;

function buildChunks(words: WordTimestamp[]): CaptionChunk[] {
  const chunks: CaptionChunk[] = [];
  let current: WordTimestamp[] = [];

  for (let i = 0; i < words.length; i++) {
    const w = words[i];
    const prev = current[current.length - 1];
    const bigGap = prev ? w.start - prev.end > 0.38 : false;
    const prevCharLen = current.reduce((acc, x) => acc + x.word.length + 1, 0);

    if (
      current.length > 0 &&
      (current.length >= 3 ||
        bigGap ||
        prevCharLen + w.word.length > 22 ||
        (prev && PUNCT_END.test(prev.word) && current.length >= 2))
    ) {
      chunks.push({
        words: current,
        start: current[0].start,
        end: current[current.length - 1].end,
      });
      current = [];
    }
    current.push(w);
  }

  if (current.length > 0) {
    chunks.push({
      words: current,
      start: current[0].start,
      end: current[current.length - 1].end,
    });
  }
  return chunks;
}

export const WordHighlightCaption: React.FC<WordHighlightCaptionProps> = ({
  words,
  currentTimeSec,
  accentColor,
}) => {
  const chunks = useMemo(() => buildChunks(words), [words]);

  const activeChunk = chunks.find(
    (c) => currentTimeSec >= c.start - 0.04 && currentTimeSec <= c.end + 0.24
  );

  if (!activeChunk) return null;

  const enterProgress = interpolate(
    currentTimeSec - activeChunk.start,
    [-0.04, 0.08],
    [0, 1],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );

  return (
    <div
      style={{
        position: "absolute",
        left: 56,
        right: 56,
        bottom: 295, // ~81% down on 1920px: DreadLore lower-third safe zone above Shorts/TikTok UI
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        pointerEvents: "none",
        transform: `translateY(${(1 - enterProgress) * 10}px)`,
        opacity: enterProgress,
      }}
    >
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "center",
          gap: "8px 28px",
          textAlign: "center",
          lineHeight: 1.22,
        }}
      >
        {activeChunk.words.map((w, idx) => {
          const isActive =
            currentTimeSec >= w.start - 0.03 && currentTimeSec <= w.end + 0.05;
          const isSpoken = currentTimeSec > w.end + 0.05;
          return (
            <span
              key={`${w.start}-${idx}`}
              style={{
                fontFamily: "Montserrat, Space Grotesk, sans-serif",
                fontWeight: 800,
                fontSize: 55,
                letterSpacing: "0.01em",
                color: isActive ? accentColor : isSpoken ? "#F8FAFC" : "#E2E8F0",
                WebkitTextStroke: "10px #06090F",
                paintOrder: "stroke fill",
                textShadow: "0 6px 18px rgba(0, 0, 0, 0.85)",
                transform: isActive ? "scale(1.05)" : "scale(1)",
                display: "inline-block",
              }}
            >
              {w.word}
            </span>
          );
        })}
      </div>
    </div>
  );
};
