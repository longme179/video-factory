import React from "react";
import { AbsoluteFill, Audio, OffthreadVideo, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

export interface CloudCue {
  id: string;
  role: "narrator" | "mochi" | "boss" | "bot";
  text: string;
  style: "hook" | "calm" | "shout" | "glitch" | "hype" | "loop";
  start: number;
  end: number;
  start_frame: number;
  end_frame: number;
}

export interface CloudAcademyTimeline {
  episode_id: string;
  title: string;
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
  markers: {
    blackout_start: number;
    blackout_end: number;
    [k: string]: number;
  };
  cues: CloudCue[];
}

export const CloudAcademyComposition: React.FC<{ timeline: CloudAcademyTimeline }> = ({ timeline }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const nowSec = frame / (fps || timeline.fps || 24);

  const bStart = timeline.markers?.blackout_start ?? 999;
  const bEnd = timeline.markers?.blackout_end ?? 999;
  const isBlackout = nowSec >= bStart && nowSec < bEnd;

  const activeCue = React.useMemo(() => {
    if (isBlackout) return null;
    return (timeline.cues || []).find((c) => nowSec >= c.start - 0.04 && nowSec <= c.end + 0.14) || null;
  }, [timeline.cues, nowSec, isBlackout]);

  const cuePop = activeCue
    ? spring({
        frame: Math.max(0, Math.round((nowSec - activeCue.start) * fps)),
        fps,
        config: { damping: 14, stiffness: 260, mass: 0.5 },
      })
    : 0;

  const isTopZone = activeCue?.style === "hook" || activeCue?.style === "loop";
  const isShout = activeCue?.style === "shout" || activeCue?.style === "hype";
  const isGlitch = activeCue?.style === "glitch";

  const jitterX = isShout ? Math.sin(frame * 2.4) * 3.5 : isGlitch ? (frame % 3 === 0 ? 4 : -3) : 0;
  const jitterY = isShout ? Math.cos(frame * 3.1) * 2.5 : 0;
  const scale = isShout ? 0.94 + 0.12 * cuePop : 0.96 + 0.06 * cuePop;

  const fontUrl = staticFile(timeline.fontSrc || "active_cloud/PlayfairDisplay-ExtraBold.ttf");

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      <style>{`
        @font-face {
          font-family: 'StorybookSerif';
          src: url('${fontUrl}') format('truetype');
          font-weight: 800;
          font-style: normal;
        }
      `}</style>

      <Audio src={staticFile(timeline.audioSrc)} />

      {/* Rendered 24fps Blender 5.2 EEVEE Next Footage (pure #000000 during 2.00s Earth Blackout!) */}
      {!isBlackout && (
        <OffthreadVideo
          src={staticFile(timeline.videoSrc)}
          muted
          style={{ width: "100%", height: "100%", objectFit: "cover" }}
        />
      )}

      {/* Subtle Soft Edge Vignette */}
      {!isBlackout && (
        <AbsoluteFill
          style={{
            pointerEvents: "none",
            background: "radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 62%, rgba(12,8,24,0.28) 100%)",
          }}
        />
      )}

      {/* Subtle Channel Watermark (@longme179) — hidden during 2.00s pure black blackout */}
      {!isBlackout && timeline.showWatermark && (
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
            textShadow: "0 2px 8px rgba(0,0,0,0.85), 0 0 2px rgba(0,0,0,0.95)",
            pointerEvents: "none",
          }}
        >
          {timeline.channelHandle}
        </div>
      )}

      {/* EXPRESSIVE STORYBOOK SERIF + GLITCH CAPTIONS (Zero captions during 10.5s parkour & 2s blackout!) */}
      {activeCue && (
        <div
          style={{
            position: "absolute",
            left: 62,
            right: 62,
            ...(isTopZone ? { top: 285 } : { bottom: 465 }),
            display: "flex",
            justifyContent: "center",
            pointerEvents: "none",
          }}
        >
          <div
            style={{
              transform: `translate(${jitterX.toFixed(1)}px, ${jitterY.toFixed(1)}px) scale(${scale.toFixed(3)})`,
              textAlign: "center",
              fontFamily: isGlitch ? "'JetBrains Mono', monospace" : "'StorybookSerif', Georgia, serif",
              fontWeight: 800,
              fontSize: isShout ? 54 : isGlitch ? 46 : isTopZone ? 46 : 48,
              lineHeight: 1.18,
              letterSpacing: isGlitch ? 1.5 : 0.3,
              color: isGlitch ? "#FF4EB8" : activeCue.role === "boss" && isShout ? "#FFE66D" : "#FFFBF0",
              WebkitTextStroke: isGlitch ? "2.5px #12061A" : "3.2px #140E1C",
              paintOrder: "stroke fill",
              textShadow: isGlitch
                ? "0 0 18px rgba(255, 62, 178, 0.85), -3px 0 0 rgba(56, 242, 255, 0.85), 0 6px 18px rgba(0,0,0,0.95)"
                : "0 6px 20px rgba(0,0,0,0.92), 0 2px 4px rgba(0,0,0,0.95)",
            }}
          >
            {activeCue.text}
          </div>
        </div>
      )}
    </AbsoluteFill>
  );
};
