import React from "react";
import { AbsoluteFill, Audio, OffthreadVideo, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

export interface CampusCue {
  id: string;
  role: "minh" | "khai" | "linh" | "hung" | "chu_nam";
  text: string;
  style: "hook" | "calm" | "authority" | "shout" | "taunt" | "hype" | "warm" | "punch";
  start: number;
  end: number;
  start_frame: number;
  end_frame: number;
}

export interface CampusStoryTimeline {
  episode_id: string;
  title: string;
  series?: string;
  fps: number;
  duration_s: number;
  total_frames: number;
  width?: number;
  height?: number;
  videoSrc: string;
  audioSrc: string;
  fontSrc: string;
  channelHandle: string;
  showWatermark: boolean;
  markers: Record<string, number>;
  silent_caption_windows?: [number, number][];
  cues: CampusCue[];
}

export const CampusStoryComposition: React.FC<{ timeline: CampusStoryTimeline }> = ({ timeline }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const nowSec = frame / (fps || timeline.fps || 24);

  const drop2Start = timeline.markers?.drop2_start ?? 999;
  const drop2End = timeline.markers?.drop2_end ?? 999;
  const isDarkGymBlackout = nowSec >= drop2Start + 0.25 && nowSec < drop2End - 0.10;

  const isSilentWindow = React.useMemo(() => {
    const wins = timeline.silent_caption_windows || [];
    return wins.some(([s, e]) => nowSec >= s && nowSec <= e);
  }, [timeline.silent_caption_windows, nowSec]);

  const activeCue = React.useMemo(() => {
    if (isSilentWindow) return null;
    return (timeline.cues || []).find((c) => nowSec >= c.start - 0.03 && nowSec <= c.end + 0.10) || null;
  }, [timeline.cues, nowSec, isSilentWindow]);

  // Balanced 2-chunk or 3-chunk phrasing so lines stay ultra-punchy with ZERO single-word orphan wraps!
  const visiblePhrase = React.useMemo(() => {
    if (!activeCue) return "";
    const words = activeCue.text.split(/\s+/).filter(Boolean);
    if (words.length <= 7) return activeCue.text;
    const progress = Math.max(
      0,
      Math.min(0.999, (nowSec - activeCue.start) / Math.max(0.2, activeCue.end - activeCue.start)),
    );
    if (words.length <= 14) {
      const mid = Math.ceil(words.length / 2);
      return progress < 0.50 ? words.slice(0, mid).join(" ") : words.slice(mid).join(" ");
    }
    const c1 = Math.ceil(words.length / 3);
    const c2 = Math.ceil((words.length * 2) / 3);
    if (progress < 0.333) return words.slice(0, c1).join(" ");
    if (progress < 0.667) return words.slice(c1, c2).join(" ");
    return words.slice(c2).join(" ");
  }, [activeCue, nowSec]);

  const cuePop = activeCue
    ? spring({
        frame: Math.max(0, Math.round((nowSec - activeCue.start) * fps)),
        fps,
        config: { damping: 15, stiffness: 280, mass: 0.48 },
      })
    : 0;

  const isHook = activeCue?.style === "hook";
  const isIntense = activeCue?.style === "shout" || activeCue?.style === "taunt" || activeCue?.style === "hype";
  const scale = isIntense ? 0.94 + 0.09 * cuePop : 0.96 + 0.05 * cuePop;

  const textColor =
    activeCue?.role === "khai"
      ? "#FF9EB0"
      : activeCue?.role === "hung" && activeCue?.style === "authority"
        ? "#FFE066"
        : activeCue?.role === "linh"
          ? "#FFE57F"
          : activeCue?.style === "punch"
            ? "#FFEE75"
            : "#FFFFFF";

  const fontUrl = staticFile(timeline.fontSrc || "active_campus/Montserrat-900.ttf");

  return (
    <AbsoluteFill style={{ backgroundColor: "#040508", overflow: "hidden" }}>
      <style>{`
        @font-face {
          font-family: 'CampusSansBold';
          src: url('${fontUrl}') format('truetype');
          font-weight: 900;
          font-style: normal;
        }
      `}</style>

      <Audio src={staticFile(timeline.audioSrc)} />

      <OffthreadVideo
        src={staticFile(timeline.videoSrc)}
        muted
        style={{ width: "100%", height: "100%", objectFit: "cover" }}
      />

      {/* Subtle cinematic vignette */}
      <AbsoluteFill
        style={{
          pointerEvents: "none",
          background: "radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 64%, rgba(6,8,16,0.28) 100%)",
        }}
      />

      {/* Subtle Channel Watermark (@longme179) — fades cleanly during Dark Gym Suspense */}
      {timeline.showWatermark && !isDarkGymBlackout && (
        <div
          style={{
            position: "absolute",
            top: 236,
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

      {/* HIGH-VISIBILITY BOLD SANS-SERIF CAPTIONS (Montserrat Black + Soft Dark Contrast Pill, zero Serif!) */}
      {activeCue && visiblePhrase && (
        <div
          style={{
            position: "absolute",
            left: 56,
            right: 56,
            ...(isHook ? { top: 268 } : { bottom: 448 }),
            display: "flex",
            justifyContent: "center",
            pointerEvents: "none",
          }}
        >
          <div
            style={{
              transform: `scale(${scale.toFixed(3)})`,
              backgroundColor: "rgba(10, 12, 20, 0.64)",
              padding: "14px 28px",
              borderRadius: 22,
              border: "2px solid rgba(255, 255, 255, 0.14)",
              boxShadow: "0 10px 28px rgba(0, 0, 0, 0.55)",
              maxWidth: 940,
              textAlign: "center",
              fontFamily: "'CampusSansBold', 'Montserrat', sans-serif",
              fontWeight: 900,
              fontSize: isIntense ? 48 : 44,
              lineHeight: 1.22,
              letterSpacing: 0.4,
              textWrap: "balance" as const,
              color: textColor,
              WebkitTextStroke: "2.4px #090B12",
              paintOrder: "stroke fill",
              textShadow: "0 4px 12px rgba(0,0,0,0.95)",
            }}
          >
            {visiblePhrase}
          </div>
        </div>
      )}
    </AbsoluteFill>
  );
};
