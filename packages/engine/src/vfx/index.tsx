import React from "react";
import { interpolate } from "remotion";
import type { ResolvedEvent } from "@vf/schema";

interface MarineSnowProps {
  frame: number;
  fps: number;
  width: number;
  height: number;
  count?: number;
  color?: string;
  speed?: number;
}

/** Deterministic deep-sea marine snow & bioluminescent specks */
export const MarineSnow: React.FC<MarineSnowProps> = ({
  frame,
  fps,
  width,
  height,
  count = 42,
  color = "#7DF9EC",
  speed = 1,
}) => {
  const t = frame / fps;
  return (
    <g>
      {Array.from({ length: count }).map((_, i) => {
        const seed1 = ((i * 7919) % 1000) / 1000;
        const seed2 = ((i * 6271) % 1000) / 1000;
        const depth = 0.35 + (i % 5) * 0.16;
        const x = ((seed1 * width + Math.sin(t * 0.5 + i) * 28 * depth + t * 14 * depth * speed) % (width + 40)) - 20;
        const y = ((seed2 * height + t * 22 * depth * speed) % (height + 40)) - 20;
        const r = 1.4 + depth * 2.8;
        const alpha = (0.14 + 0.38 * depth) * (0.65 + 0.35 * Math.sin(t * 2.2 + i * 1.7));
        return (
          <circle
            key={i}
            cx={x}
            cy={y}
            r={r}
            fill={i % 4 === 0 ? color : "#DCEBF7"}
            opacity={alpha}
          />
        );
      })}
    </g>
  );
};

interface SonarRingsProps {
  frame: number;
  fps: number;
  cx: number;
  cy: number;
  events: ResolvedEvent[];
  sounds?: string[];
  color?: string;
  maxRadius?: number;
}

/** Diegetic visual sound waves synced directly to resolved audio events */
export const SonarRings: React.FC<SonarRingsProps> = ({
  frame,
  fps,
  cx,
  cy,
  events,
  sounds = ["sonar_ping", "bloop_groan"],
  color = "#2EE6D6",
  maxRadius = 620,
}) => {
  const activeEvents = events.filter(
    (e) => sounds.includes(e.sound) && frame >= e.frame && frame < e.frame + fps * 2.6
  );

  return (
    <g>
      {activeEvents.map((ev) => {
        const age = (frame - ev.frame) / fps;
        const isBloop = ev.sound === "bloop_groan";
        const ringColor = isBloop ? "#FF5266" : color;
        return [0, 0.22, 0.44].map((delay, idx) => {
          const p = (age - delay) / 1.9;
          if (p <= 0 || p >= 1) return null;
          const r = 24 + p * maxRadius * (isBloop ? 1.25 : 1);
          const opacity = (1 - p) * (1 - p) * (isBloop ? 0.72 : 0.6);
          return (
            <circle
              key={`${ev.id}-${idx}`}
              cx={cx}
              cy={cy}
              r={r}
              fill="none"
              stroke={ringColor}
              strokeWidth={(isBloop ? 6 : 3.5) * (1 - p * 0.55)}
              strokeDasharray={isBloop ? "18 10" : undefined}
              opacity={opacity}
            />
          );
        });
      })}
    </g>
  );
};

interface SceneTransitionWrapperProps {
  localFrame: number;
  durationInFrames: number;
  transitionIn: string;
  children: React.ReactNode;
}

export const SceneTransitionWrapper: React.FC<SceneTransitionWrapperProps> = ({
  localFrame,
  transitionIn,
  children,
}) => {
  if (transitionIn === "crossfade") {
    const opacity = interpolate(localFrame, [0, 14], [0, 1], { extrapolateRight: "clamp" });
    return <div style={{ width: "100%", height: "100%", opacity }}>{children}</div>;
  }

  if (transitionIn === "black-flash") {
    const flashOpacity = interpolate(localFrame, [0, 3, 7], [1, 0.9, 0], { extrapolateRight: "clamp" });
    return (
      <div style={{ width: "100%", height: "100%", position: "relative" }}>
        {children}
        {flashOpacity > 0.01 && (
          <div
            style={{
              position: "absolute",
              inset: 0,
              backgroundColor: "#000000",
              opacity: flashOpacity,
              pointerEvents: "none",
            }}
          />
        )}
      </div>
    );
  }

  if (transitionIn === "dip-to-black") {
    const blackOpacity = interpolate(localFrame, [0, 10, 22], [1, 0.85, 0], { extrapolateRight: "clamp" });
    return (
      <div style={{ width: "100%", height: "100%", position: "relative" }}>
        {children}
        {blackOpacity > 0.01 && (
          <div
            style={{
              position: "absolute",
              inset: 0,
              backgroundColor: "#000000",
              opacity: blackOpacity,
              pointerEvents: "none",
            }}
          />
        )}
      </div>
    );
  }

  return <div style={{ width: "100%", height: "100%" }}>{children}</div>;
};

interface CinematicOverlayProps {
  channelHandle: string;
  width: number;
  height: number;
}

export const CinematicOverlay: React.FC<CinematicOverlayProps> = ({
  channelHandle,
  width,
  height,
}) => {
  return (
    <div style={{ position: "absolute", inset: 0, pointerEvents: "none" }}>
      {/* Soft cinematic vignette */}
      <svg width={width} height={height} style={{ position: "absolute", inset: 0 }}>
        <defs>
          <radialGradient id="globalVignette" cx="50%" cy="46%" r="65%">
            <stop offset="58%" stopColor="#000000" stopOpacity="0" />
            <stop offset="100%" stopColor="#000000" stopOpacity="0.62" />
          </radialGradient>
        </defs>
        <rect width={width} height={height} fill="url(#globalVignette)" />
      </svg>

      {/* Channel watermark in bottom-left safe spot (matching DreadLore placement) */}
      <div
        style={{
          position: "absolute",
          left: 34,
          bottom: 42,
          fontFamily: "Space Grotesk, Montserrat, sans-serif",
          fontSize: 24,
          fontWeight: 600,
          color: "rgba(244, 248, 252, 0.42)",
          letterSpacing: "0.02em",
          textShadow: "0 2px 6px rgba(0,0,0,0.8)",
        }}
      >
        {channelHandle}
      </div>
    </div>
  );
};
