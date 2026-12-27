import React from "react";
import type { LabTelemetryFrame, LabTimeline, OrganRotorConfig } from "./types";

interface OrbitalRingProps {
  cx: number;
  cy: number;
  radius: number;
  angleDeg: number; // 0 deg = 12 o'clock (top)
  color: string;
  spark: number; // 0..1 strike flash / plasma glow
  plasmaBlur: number; // 0 = solid planet + comet tail, 1 = continuous glowing halo (>20 Hz)
  ratioLabel?: string;
  noteLabel?: string;
  orbRadius?: number;
}

/**
 * Single concentric machined astronomical orbital ring with glowing orbiting planet,
 * comet trail, 12-o'clock spark shockwave, and high-speed plasma halo fusion!
 */
const OrbitalRing: React.FC<OrbitalRingProps> = ({
  cx,
  cy,
  radius,
  angleDeg,
  color,
  spark,
  plasmaBlur,
  ratioLabel,
  noteLabel,
  orbRadius = 14,
}) => {
  const rad = ((angleDeg - 90) * Math.PI) / 180;
  const ox = cx + Math.cos(rad) * radius;
  const oy = cy + Math.sin(rad) * radius;
  const topY = cy - radius;

  // Build tapered comet trail behind the orbiting planet (45 deg arc when slow -> 300 deg when speeding up)
  const trailSpanDeg = 28 + plasmaBlur * 250;
  const trailSteps = 10;
  const trailSegments = Array.from({ length: trailSteps }, (_, i) => {
    const t0 = i / trailSteps;
    const t1 = (i + 1) / trailSteps;
    const a0 = ((angleDeg - 90 - t0 * trailSpanDeg) * Math.PI) / 180;
    const a1 = ((angleDeg - 90 - t1 * trailSpanDeg) * Math.PI) / 180;
    return {
      x1: cx + Math.cos(a0) * radius,
      y1: cy + Math.sin(a0) * radius,
      x2: cx + Math.cos(a1) * radius,
      y2: cy + Math.sin(a1) * radius,
      opacity: (1 - t0) * (0.45 + 0.45 * spark),
      width: Math.max(2, orbRadius * 0.72 * (1 - t0 * 0.75)),
    };
  });

  const activeGlow = Math.max(0, Math.min(1, spark));

  return (
    <g>
      {/* Subtle machined metallic circular orbit track */}
      <circle
        cx={cx}
        cy={cy}
        r={radius}
        fill="none"
        stroke="rgba(180, 210, 240, 0.14)"
        strokeWidth={2}
      />

      {/* Full-ring incandescent plasma halo when singing as a continuous pitch (>20 Hz) */}
      {(plasmaBlur > 0.15 || activeGlow > 0.15) && (
        <>
          <circle
            cx={cx}
            cy={cy}
            r={radius}
            fill="none"
            stroke={color}
            strokeWidth={14 * Math.max(plasmaBlur, activeGlow * 0.75)}
            strokeOpacity={0.18 * activeGlow + 0.14 * plasmaBlur * activeGlow}
          />
          <circle
            cx={cx}
            cy={cy}
            r={radius}
            fill="none"
            stroke={color}
            strokeWidth={3.2 + 2.4 * activeGlow}
            strokeOpacity={0.25 + 0.72 * activeGlow * Math.max(0.35, plasmaBlur)}
          />
        </>
      )}

      {/* Comet trail behind orbiting planet */}
      {plasmaBlur < 0.92 &&
        trailSegments.map((seg, i) => (
          <line
            key={i}
            x1={seg.x1.toFixed(1)}
            y1={seg.y1.toFixed(1)}
            x2={seg.x2.toFixed(1)}
            y2={seg.y2.toFixed(1)}
            stroke={color}
            strokeWidth={seg.width}
            strokeOpacity={seg.opacity * (1 - plasmaBlur * 0.45)}
            strokeLinecap="round"
          />
        ))}

      {/* 12 o'clock laser crossing spark & expanding shockwave ripple! */}
      {activeGlow > 0.08 && plasmaBlur < 0.85 && (
        <g>
          <circle
            cx={cx}
            cy={topY}
            r={12 + (1 - activeGlow) * 46}
            fill="none"
            stroke={color}
            strokeWidth={2.5}
            strokeOpacity={activeGlow * 0.78}
          />
          <circle cx={cx} cy={topY} r={18 * activeGlow} fill={color} opacity={0.45 * activeGlow} />
          <circle cx={cx} cy={topY} r={6.5 * activeGlow} fill="#FFFFFF" opacity={0.95 * activeGlow} />
        </g>
      )}

      {/* Luminous orbiting planet / energy orb */}
      <g opacity={0.45 + 0.55 * Math.max(activeGlow, 1 - plasmaBlur * 0.5)}>
        <circle cx={ox} cy={oy} r={orbRadius * (1.8 + 0.6 * activeGlow)} fill={color} opacity={0.28 + 0.25 * activeGlow} />
        <circle cx={ox} cy={oy} r={orbRadius} fill={color} />
        <circle cx={ox} cy={oy} r={orbRadius * 0.48} fill="#FFFFFF" opacity={0.92} />
      </g>

      {/* Ratio badge on left equator & optional note badge on right equator */}
      {ratioLabel && (
        <g transform={`translate(${cx - radius}, ${cy})`}>
          <circle r={17} fill="#090D16" stroke={color} strokeWidth={1.6} strokeOpacity={0.75} />
          <text
            x={0}
            y={5}
            textAnchor="middle"
            fill={color}
            fontFamily="'JetBrains Mono', monospace"
            fontWeight={800}
            fontSize={14}
          >
            {ratioLabel}
          </text>
        </g>
      )}
      {noteLabel && (
        <text
          x={cx + radius + 16}
          y={cy + 5}
          textAnchor="start"
          fill={activeGlow > 0.08 ? color : "rgba(210, 224, 240, 0.36)"}
          fontFamily="'JetBrains Mono', monospace"
          fontWeight={700}
          fontSize={16}
          letterSpacing={1}
          style={activeGlow > 0.15 ? { filter: `drop-shadow(0 0 6px ${color})` } : undefined}
        >
          {noteLabel}
        </text>
      )}
    </g>
  );
};

interface PolyrhythmOrreryStageProps {
  timeline: LabTimeline;
  frameIndex: number;
  current: LabTelemetryFrame;
}

// Deterministic observatory starfield coordinates
const STARS = Array.from({ length: 46 }, (_, i) => {
  const sx = ((i * 197 + 83) % 1020) + 30;
  const sy = ((i * 313 + 127) % 1320) + 220;
  const sr = (i % 3 === 0 ? 2.2 : 1.3);
  const phase = i * 1.17;
  return { sx, sy, sr, phase };
});

export const PolyrhythmOrreryStage: React.FC<PolyrhythmOrreryStageProps> = ({
  timeline,
  frameIndex,
  current,
}) => {
  const fps = timeline.fps || 60;
  const ts = frameIndex / fps;
  const cx = 540;
  const cy = 830;

  const isUnzip = current.p === "chord-unzip" || current.p === "loop-rejoin";
  const isPoly32 = current.p === "poly-3-2";
  const isTriad = current.p === "major-to-minor";
  const isOrrery = current.p === "organ-8rotor";
  const isMinorShift = isTriad && ts >= 28.85;

  // Compute smooth plasma blur factor (0 below 20 Hz, 1 when singing as continuous chord!)
  const plasma = Math.max(0, Math.min(1, (current.cy - 0.42) / 0.36));

  // Background cosmic nebula hue reacts to Major (radiant emerald/cyan) vs Minor (cosmic coral/violet)
  const nebulaPrimary = isMinorShift ? "#F25C78" : isTriad ? "#34D399" : isOrrery ? "#6366F1" : "#38D9F5";
  const nebulaSecondary = isMinorShift ? "#7C3AED" : "#1D4ED8";

  // Pre-compute active orb positions for Act 4 constellation chords
  const orreryRadii = [78, 111, 144, 177, 210, 243, 276, 309];
  const orreryOrbs = isOrrery
    ? timeline.organRotors.map((r: OrganRotorConfig, idx: number) => {
        const level = current.sp[idx] ?? 0;
        // Visually hypnotic orbital speed scaled proportionally to ratio n (10..30)
        const visAng = (ts * (r.holes * 14.5)) % 360;
        const rad = ((visAng - 90) * Math.PI) / 180;
        const radius = orreryRadii[idx];
        return {
          idx,
          r,
          level,
          visAng,
          radius,
          x: cx + Math.cos(rad) * radius,
          y: cy + Math.sin(rad) * radius,
        };
      })
    : [];

  return (
    <svg width={1080} height={1920} viewBox="0 0 1080 1920" style={{ position: "absolute", inset: 0 }}>
      <defs>
        <linearGradient id="cosmicLabBg" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#03050A" />
          <stop offset="28%" stopColor="#080D1B" />
          <stop offset="56%" stopColor="#0D1426" />
          <stop offset="82%" stopColor="#070A14" />
          <stop offset="100%" stopColor="#030408" />
        </linearGradient>
        <radialGradient id="nebulaAura" cx="50%" cy="44%" r="48%">
          <stop offset="0%" stopColor={nebulaPrimary} stopOpacity={0.22 + current.amp * 0.14} />
          <stop offset="48%" stopColor={nebulaSecondary} stopOpacity={0.12} />
          <stop offset="100%" stopColor="#03050A" stopOpacity={0} />
        </radialGradient>
        <linearGradient id="laserNeedleGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#38D9F5" stopOpacity={0.9} />
          <stop offset="100%" stopColor="#38D9F5" stopOpacity={0.12} />
        </linearGradient>
      </defs>

      {/* Deep Cosmic Observatory Backdrop */}
      <rect width={1080} height={1920} fill="url(#cosmicLabBg)" />
      <rect width={1080} height={1920} fill="url(#nebulaAura)" />

      {/* Subtle twinkling starfield */}
      {STARS.map((st, idx) => (
        <circle
          key={idx}
          cx={st.sx}
          cy={st.sy}
          r={st.sr}
          fill="#DCEEFF"
          opacity={0.16 + 0.22 * (0.5 + 0.5 * Math.sin(ts * 2.1 + st.phase))}
        />
      ))}

      {/* Subtle astronomical degree dial crosshair behind Orrery */}
      <circle cx={cx} cy={cy} r={345} fill="none" stroke="rgba(160, 200, 240, 0.08)" strokeWidth={1.5} strokeDasharray="4 10" />
      <line x1={cx - 365} y1={cy} x2={cx + 365} y2={cy} stroke="rgba(160, 200, 240, 0.06)" strokeWidth={1} />
      <line x1={cx} y1={cy - 365} x2={cx} y2={cy + 365} stroke="rgba(160, 200, 240, 0.06)" strokeWidth={1} />

      {/* 12 O'CLOCK PHOSPHOR TRIGGER LASER NEEDLE */}
      <line
        x1={cx}
        y1={cy - 355}
        x2={cx}
        y2={cy}
        stroke="url(#laserNeedleGrad)"
        strokeWidth={2.4}
      />
      {/* Top 12-o'clock sensor prism */}
      <polygon
        points={`${cx},${cy - 368} ${cx + 10},${cy - 354} ${cx},${cy - 340} ${cx - 10},${cy - 354}`}
        fill="#38D9F5"
        opacity={0.85}
      />
      <text
        x={cx + 18}
        y={cy - 349}
        fill="rgba(56, 217, 245, 0.72)"
        fontFamily="'JetBrains Mono', monospace"
        fontWeight={700}
        fontSize={14}
        letterSpacing={1.6}
      >
        12:00 BEAT
      </text>

      {/* Center Observatory Brass/Crystal Hub */}
      <circle cx={cx} cy={cy} r={22} fill="#09101E" stroke={nebulaPrimary} strokeWidth={2} strokeOpacity={0.6} />
      <circle cx={cx} cy={cy} r={7} fill={nebulaPrimary} opacity={0.85} />

      {/* === ACT 1 (CHORD UNZIP) & ACT 5 (SEAMLESS LOOP) === */}
      {isUnzip && (
        <g>
          {/* Radiant harmonic core halo when fast */}
          {plasma > 0.3 && (
            <circle cx={cx} cy={cy} r={240} fill={nebulaPrimary} opacity={0.07 * plasma} />
          )}
          <OrbitalRing
            cx={cx}
            cy={cy}
            radius={158}
            angleDeg={current.a}
            color="#F6B84E"
            spark={Math.max(current.pf, plasma * 0.85)}
            plasmaBlur={plasma}
            ratioLabel="2"
            noteLabel={plasma > 0.4 ? "A3" : undefined}
            orbRadius={16}
          />
          <OrbitalRing
            cx={cx}
            cy={cy}
            radius={246}
            angleDeg={current.a3 ?? 0}
            color="#38D9F5"
            spark={Math.max(current.pf3 ?? 0, plasma * 0.88)}
            plasmaBlur={plasma}
            ratioLabel="3"
            noteLabel={plasma > 0.4 ? "E4" : undefined}
            orbRadius={16}
          />
          {current.r2 > 0.04 && (
            <g opacity={Math.min(1, current.r2 * 2.2)}>
              <OrbitalRing
                cx={cx}
                cy={cy}
                radius={320}
                angleDeg={current.a2 ?? 0}
                color="#A78BFA"
                spark={plasma * 0.8}
                plasmaBlur={plasma}
                ratioLabel="4"
                noteLabel="A4"
                orbRadius={13}
              />
            </g>
          )}
        </g>
      )}

      {/* === ACT 2: 3 : 2 POLYRHYTHM ACCELERATION -> PERFECT FIFTH === */}
      {isPoly32 && (
        <g>
          {/* Vibrating harmonic resonance bridge between Ring 2 & Ring 3 once fused past 20 Hz */}
          {plasma > 0.35 && (
            <g opacity={(plasma - 0.35) * 1.1}>
              {[0, 1, 2, 3, 4, 5].map((k) => {
                const a = (k * 60 + ts * 32) * (Math.PI / 180);
                return (
                  <line
                    key={k}
                    x1={cx + Math.cos(a) * 175}
                    y1={cy + Math.sin(a) * 175}
                    x2={cx + Math.cos(a) * 288}
                    y2={cy + Math.sin(a) * 288}
                    stroke={k % 2 === 0 ? "#F6B84E" : "#38D9F5"}
                    strokeWidth={2}
                    strokeOpacity={0.35}
                  />
                );
              })}
            </g>
          )}
          <OrbitalRing
            cx={cx}
            cy={cy}
            radius={175}
            angleDeg={current.a}
            color="#F6B84E"
            spark={current.pf}
            plasmaBlur={plasma}
            ratioLabel="2"
            noteLabel={plasma > 0.55 ? "A3" : "×2"}
            orbRadius={18}
          />
          <OrbitalRing
            cx={cx}
            cy={cy}
            radius={288}
            angleDeg={current.a3 ?? 0}
            color="#38D9F5"
            spark={current.pf3 ?? 0}
            plasmaBlur={plasma}
            ratioLabel="3"
            noteLabel={plasma > 0.55 ? "E4" : "×3"}
            orbRadius={18}
          />
        </g>
      )}

      {/* === ACT 3: 4:5:6 MAJOR TRIAD -> 10:12:15 MINOR TRIAD === */}
      {isTriad && (
        <g>
          {/* Rotating geometric harmonic triangle connecting the 3 rings */}
          {(() => {
            const p1a = (ts * 38 - 90) * (Math.PI / 180);
            const p2a = (ts * 38 + 30) * (Math.PI / 180);
            const p3a = (ts * 38 + 150) * (Math.PI / 180);
            const midR = isMinorShift ? 216 : 230;
            const pts = [
              `${(cx + Math.cos(p1a) * 145).toFixed(1)},${(cy + Math.sin(p1a) * 145).toFixed(1)}`,
              `${(cx + Math.cos(p2a) * midR).toFixed(1)},${(cy + Math.sin(p2a) * midR).toFixed(1)}`,
              `${(cx + Math.cos(p3a) * 308).toFixed(1)},${(cy + Math.sin(p3a) * 308).toFixed(1)}`,
            ].join(" ");
            return (
              <polygon
                points={pts}
                fill={isMinorShift ? "#F25C78" : "#34D399"}
                fillOpacity={0.09}
                stroke={isMinorShift ? "#F25C78" : "#34D399"}
                strokeWidth={2.4}
                strokeOpacity={0.62}
              />
            );
          })()}

          <OrbitalRing
            cx={cx}
            cy={cy}
            radius={145}
            angleDeg={current.a}
            color="#F6B84E"
            spark={0.86}
            plasmaBlur={0.92}
            ratioLabel={isMinorShift ? "10" : "4"}
            noteLabel="A3"
            orbRadius={15}
          />
          <OrbitalRing
            cx={cx}
            cy={cy}
            radius={isMinorShift ? 216 : 230}
            angleDeg={current.a2 ?? 0}
            color={isMinorShift ? "#F25C78" : "#34D399"}
            spark={0.94}
            plasmaBlur={0.92}
            ratioLabel={isMinorShift ? "12" : "5"}
            noteLabel={isMinorShift ? "C4" : "C#4"}
            orbRadius={17}
          />
          <OrbitalRing
            cx={cx}
            cy={cy}
            radius={308}
            angleDeg={current.a3 ?? 0}
            color="#38D9F5"
            spark={0.86}
            plasmaBlur={0.92}
            ratioLabel={isMinorShift ? "15" : "6"}
            noteLabel="E4"
            orbRadius={15}
          />
        </g>
      )}

      {/* === ACT 4: 8-RING CELESTIAL COSMIC ORRERY SYMPHONY === */}
      {isOrrery && (
        <g>
          {/* Living harmonic constellation lines connecting simultaneously singing rings! */}
          {orreryOrbs.map((o1, i) =>
            orreryOrbs.slice(i + 1).map((o2) => {
              const pairStrength = Math.min(o1.level, o2.level);
              if (pairStrength < 0.22) return null;
              return (
                <line
                  key={`${o1.idx}-${o2.idx}`}
                  x1={o1.x.toFixed(1)}
                  y1={o1.y.toFixed(1)}
                  x2={o2.x.toFixed(1)}
                  y2={o2.y.toFixed(1)}
                  stroke={o2.r.color}
                  strokeWidth={1.6 + pairStrength * 1.8}
                  strokeOpacity={pairStrength * 0.48}
                />
              );
            })
          )}

          {/* Render all 8 concentric rings synced 1:1 to live symphony envelopes */}
          {orreryOrbs.map((o) => (
            <OrbitalRing
              key={o.r.id}
              cx={cx}
              cy={cy}
              radius={o.radius}
              angleDeg={o.visAng}
              color={o.r.color}
              spark={o.level}
              plasmaBlur={0.42 + o.level * 0.52}
              ratioLabel={String(o.r.holes)}
              noteLabel={o.r.note}
              orbRadius={8.5 + o.level * 4.5}
            />
          ))}
        </g>
      )}
    </svg>
  );
};
