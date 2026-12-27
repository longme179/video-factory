import React from "react";
import { SevenSegmentLed } from "./SevenSegmentLed";
import type { LabTelemetryFrame, LabTimeline } from "./types";

interface LabOscilloscopeHudProps {
  timeline: LabTimeline;
  frameIndex: number;
  current: LabTelemetryFrame;
}

export const LabOscilloscopeHud: React.FC<LabOscilloscopeHudProps> = ({
  timeline,
  frameIndex,
  current,
}) => {
  const fps = timeline.fps || 60;
  const nowSec = frameIndex / fps;
  const isOrgan = current.p === "organ-8rotor";

  // Build scrolling frequency trace for Acts 1-3 & 5 (last 180 frames = 3.0s)
  const plotW = 420;
  const plotH = 148;
  const traceFrames = 180;
  const startIdx = Math.max(0, frameIndex - traceFrames);
  const points: { x: number; y: number; cy: number }[] = [];

  if (!isOrgan) {
    for (let i = startIdx; i <= frameIndex; i++) {
      const fr = timeline.frames[i];
      if (!fr) continue;
      // Break curve cleanly across act boundaries (6s, 23s, 62s)
      if (fr.p !== current.p) continue;
      const relX = (i - (frameIndex - traceFrames)) / traceFrames;
      const x = relX * (plotW - 58);
      const y = plotH - 12 - fr.cy * (plotH - 26);
      points.push({ x, y, cy: fr.cy });
    }
  }

  const thresholdY = plotH - 12 - timeline.thresholdNormY * (plotH - 26);
  const polyPoints = points.map((pt) => `${pt.x.toFixed(1)},${pt.y.toFixed(1)}`).join(" ");
  const headPt = points.length > 0 ? points[points.length - 1] : null;

  // Scrolling piano roll window for Act 4 (shows 4.5 seconds scrolling right-to-left into playhead)
  const rollWindowSec = 4.6;
  const rollW = 285;
  const specW = 128;

  return (
    <div
      style={{
        position: "absolute",
        left: 60,
        right: 60,
        bottom: 325,
        height: 222,
        backgroundColor: "rgba(6, 8, 12, 0.90)",
        border: "1.5px solid rgba(255, 255, 255, 0.24)",
        borderRadius: 4,
        boxShadow: "0 16px 48px rgba(0,0,0,0.75), inset 0 0 28px rgba(244,162,54,0.05)",
        display: "flex",
        padding: "16px 22px 14px 24px",
        boxSizing: "border-box",
        fontFamily: "'JetBrains Mono', monospace",
        overflow: "hidden",
      }}
    >
      {/* Subtle oscilloscope background grid */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          backgroundImage:
            "linear-gradient(rgba(255,255,255,0.025) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.025) 1px, transparent 1px)",
          backgroundSize: "28px 28px",
          pointerEvents: "none",
        }}
      />

      {/* LEFT TELEMETRY COLUMN */}
      <div
        style={{
          width: 445,
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          position: "relative",
          zIndex: 2,
          paddingRight: 18,
          borderRight: "1px solid rgba(255,255,255,0.10)",
        }}
      >
        {/* Top Formula & Legend */}
        <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between" }}>
          <div
            style={{
              fontFamily: "Georgia, 'Times New Roman', serif",
              fontStyle: "italic",
              fontSize: 33,
              lineHeight: 1,
              color: "#F3EFE6",
              letterSpacing: 1.5,
              textShadow: "0 0 12px rgba(255,255,255,0.22)",
            }}
          >
            {current.f}
          </div>
          <div
            style={{
              fontSize: 13,
              lineHeight: 1.45,
              color: "rgba(226, 232, 240, 0.68)",
              letterSpacing: 1.1,
              textAlign: "left",
              marginTop: 2,
            }}
          >
            <div>{timeline.legendTop ?? "n = HOLES"}</div>
            <div>{timeline.legendBottom ?? "r = TURNS/S"}</div>
          </div>
        </div>

        {/* Giant 7-Segment LED Readout */}
        <div style={{ display: "flex", alignItems: "flex-end", gap: 12, marginTop: 4 }}>
          <SevenSegmentLed
            value={current.v}
            color={current.col}
            minDigits={3}
            digitWidth={38}
            digitHeight={64}
          />
          <div
            style={{
              fontSize: 18,
              fontWeight: 700,
              color: current.col,
              letterSpacing: 1.5,
              marginBottom: 4,
              textShadow: `0 0 8px ${current.col}66`,
            }}
          >
            {current.u}
          </div>
        </div>

        {/* Live Equation Sub-readout */}
        <div
          style={{
            fontSize: 15,
            fontWeight: 700,
            color: "rgba(235, 240, 245, 0.85)",
            letterSpacing: 1.3,
            whiteSpace: "nowrap",
            overflow: "hidden",
            textOverflow: "ellipsis",
          }}
        >
          {current.s}
        </div>
      </div>

      {/* RIGHT OSCILLOSCOPE / PIANO-ROLL PANEL */}
      <div
        style={{
          flex: 1,
          paddingLeft: 20,
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          position: "relative",
          zIndex: 2,
        }}
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            fontSize: 13,
            letterSpacing: 1.4,
            color: "rgba(226, 232, 240, 0.70)",
          }}
        >
          <span>{isOrgan ? (timeline.organHeader ?? "SIREN ORGAN // PIANO ROLL") : (timeline.scopeHeader ?? "PUFFS/S")}</span>
          {isOrgan && <span style={{ color: "rgba(226,232,240,0.45)" }}>{timeline.organSubHeader ?? "8 ROTORS"}</span>}
        </div>

        {!isOrgan ? (
          /* LIVE FREQUENCY CURVE OSCILLOSCOPE */
          <svg width={plotW} height={plotH} viewBox={`0 0 ${plotW} ${plotH}`} style={{ overflow: "visible" }}>
            <defs>
              <linearGradient id="scopeTraceGrad" x1="0" y1="1" x2="0" y2="0">
                <stop offset="0%" stopColor="#E2534B" />
                <stop offset="45%" stopColor="#F4A236" />
                <stop offset="100%" stopColor="#FFE184" />
              </linearGradient>
            </defs>

            {/* Right axis vertical divider */}
            <line
              x1={plotW - 56}
              y1={8}
              x2={plotW - 56}
              y2={plotH - 8}
              stroke="rgba(255,255,255,0.22)"
              strokeWidth={1}
            />

            {/* 20 Hz NOTE / BEAT threshold dashed line */}
            <line
              x1={0}
              y1={thresholdY}
              x2={plotW - 4}
              y2={thresholdY}
              stroke="rgba(244, 162, 54, 0.45)"
              strokeWidth={1.2}
              strokeDasharray="6 5"
            />
            <text
              x={plotW - 50}
              y={thresholdY - 8}
              fill="rgba(245, 240, 230, 0.85)"
              fontSize={12}
              fontWeight={700}
              letterSpacing={1}
            >
              {timeline.thresholdUpperLabel ?? "NOTE"}
            </text>
            <text
              x={plotW - 50}
              y={thresholdY + 17}
              fill="rgba(244, 162, 54, 0.82)"
              fontSize={12}
              fontWeight={700}
              letterSpacing={1}
            >
              {timeline.thresholdLowerLabel ?? "BEAT"}
            </text>

            {/* Glow trail */}
            {points.length > 1 && (
              <>
                <polyline
                  points={polyPoints}
                  fill="none"
                  stroke={current.col}
                  strokeWidth={6}
                  strokeOpacity={0.22}
                  strokeLinejoin="round"
                  strokeLinecap="round"
                />
                <polyline
                  points={polyPoints}
                  fill="none"
                  stroke="url(#scopeTraceGrad)"
                  strokeWidth={2.8}
                  strokeLinejoin="round"
                  strokeLinecap="round"
                />
              </>
            )}

            {/* Leading active phosphor dot */}
            {headPt && (
              <g>
                <circle cx={headPt.x} cy={headPt.y} r={8} fill={current.col} opacity={0.28} />
                <circle cx={headPt.x} cy={headPt.y} r={3.8} fill="#FFF7DF" />
              </g>
            )}
          </svg>
        ) : (
          /* ACT 4: LIVE SCROLLING PIANO ROLL + 8-BAND SPECTRUM METER */
          <div style={{ display: "flex", alignItems: "center", gap: 12, height: plotH }}>
            {/* Scrolling Piano Roll */}
            <svg width={rollW} height={plotH} viewBox={`0 0 ${rollW} ${plotH}`}>
              {/* 8 horizontal lane hairlines */}
              {timeline.organRotors.map((r, idx) => {
                const y = plotH - 14 - (idx / 7) * (plotH - 26);
                return (
                  <line
                    key={r.id}
                    x1={0}
                    y1={y}
                    x2={rollW}
                    y2={y}
                    stroke="rgba(255,255,255,0.06)"
                    strokeWidth={1}
                  />
                );
              })}

              {/* Playhead line near right edge */}
              <line
                x1={rollW - 14}
                y1={6}
                x2={rollW - 14}
                y2={plotH - 6}
                stroke="rgba(255,255,255,0.45)"
                strokeWidth={1.5}
              />

              {/* Visible note bars */}
              {timeline.organNotes.map((ev, idx) => {
                if (ev.endSec < nowSec - rollWindowSec || ev.startSec > nowSec + 0.15) {
                  return null;
                }
                const playheadX = rollW - 14;
                const x1 = playheadX - (nowSec - ev.startSec) * (playheadX / rollWindowSec);
                const x2 = playheadX - (nowSec - ev.endSec) * (playheadX / rollWindowSec);
                const clampedX1 = Math.max(0, Math.min(playheadX, x1));
                const clampedX2 = Math.max(0, Math.min(playheadX, x2));
                const w = Math.max(2, clampedX2 - clampedX1);
                const y = plotH - 14 - (ev.rotorIdx / 7) * (plotH - 26);
                const isActive = nowSec >= ev.startSec && nowSec <= ev.endSec;

                return (
                  <rect
                    key={idx}
                    x={clampedX1}
                    y={y - 3.2}
                    width={w}
                    height={6.4}
                    rx={2.5}
                    fill={ev.color}
                    opacity={isActive ? 1.0 : 0.62}
                    style={isActive ? { filter: `drop-shadow(0 0 5px ${ev.color})` } : undefined}
                  />
                );
              })}
            </svg>

            {/* Right-aligned 8-band real-time rotor energy bars */}
            <svg width={specW} height={plotH} viewBox={`0 0 ${specW} ${plotH}`}>
              <line
                x1={specW - 2}
                y1={6}
                x2={specW - 2}
                y2={plotH - 6}
                stroke="rgba(255,255,255,0.35)"
                strokeWidth={1.5}
              />
              {timeline.organRotors.map((r, idx) => {
                const level = current.sp[idx] ?? 0;
                const y = plotH - 14 - (idx / 7) * (plotH - 26);
                const barW = Math.max(3, level * (specW - 14));
                return (
                  <g key={r.id}>
                    <rect
                      x={specW - 6 - barW}
                      y={y - 3.5}
                      width={barW}
                      height={7}
                      rx={2}
                      fill={r.color}
                      opacity={level > 0.05 ? 0.95 : 0.16}
                      style={level > 0.1 ? { filter: `drop-shadow(0 0 6px ${r.color})` } : undefined}
                    />
                  </g>
                );
              })}
            </svg>
          </div>
        )}

        {/* Etched @longme179 channel watermark in bottom-right corner */}
        <div
          style={{
            position: "absolute",
            right: 0,
            bottom: -4,
            fontSize: 12,
            letterSpacing: 1.2,
            color: "rgba(255, 255, 255, 0.42)",
          }}
        >
          {timeline.channelHandle}
        </div>
      </div>
    </div>
  );
};
