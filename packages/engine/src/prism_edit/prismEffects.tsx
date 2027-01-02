import React from "react";
import { interpolate, spring } from "remotion";
import { evolvePath } from "@remotion/paths";
import { PRISM_FPS, type LyricSpan } from "./prismTimeline";

/** Shared SVG rainbow gradients + luminous glow filters mounted once per composition. */
export const PrismSvgDefs: React.FC = () => (
  <svg width={0} height={0} style={{ position: "absolute" }}>
    <defs>
      <linearGradient id="prismGradH" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stopColor="#ff3fa4" />
        <stop offset="22%" stopColor="#ffae34" />
        <stop offset="44%" stopColor="#fff066" />
        <stop offset="66%" stopColor="#4dffb8" />
        <stop offset="84%" stopColor="#38d4ff" />
        <stop offset="100%" stopColor="#a86bff" />
      </linearGradient>
      <linearGradient id="prismGradDiag" x1="0%" y1="100%" x2="100%" y2="0%">
        <stop offset="0%" stopColor="#ff3c8a" />
        <stop offset="26%" stopColor="#ff9f38" />
        <stop offset="50%" stopColor="#6bff9e" />
        <stop offset="76%" stopColor="#3be0ff" />
        <stop offset="100%" stopColor="#d45eff" />
      </linearGradient>
      <linearGradient id="prismGradV" x1="0%" y1="100%" x2="0%" y2="0%">
        <stop offset="0%" stopColor="#ff3b9a" />
        <stop offset="35%" stopColor="#ffca47" />
        <stop offset="70%" stopColor="#43f5d4" />
        <stop offset="100%" stopColor="#5cc8ff" />
      </linearGradient>
      <radialGradient id="sunOrbGrad" cx="50%" cy="50%" r="50%">
        <stop offset="0%" stopColor="#ffffff" stopOpacity="1" />
        <stop offset="35%" stopColor="#fff6c4" stopOpacity="0.95" />
        <stop offset="68%" stopColor="#ffbf7a" stopOpacity="0.45" />
        <stop offset="100%" stopColor="#ff6ec7" stopOpacity="0" />
      </radialGradient>
      <filter id="neonGlow" x="-40%" y="-40%" width="180%" height="180%">
        <feGaussianBlur stdDeviation="8" result="b1" />
        <feGaussianBlur stdDeviation="18" result="b2" />
        <feMerge>
          <feMergeNode in="b2" />
          <feMergeNode in="b1" />
          <feMergeNode in="SourceGraphic" />
        </feMerge>
      </filter>
      <filter id="softGlow" x="-30%" y="-30%" width="160%" height="160%">
        <feGaussianBlur stdDeviation="5" result="blur" />
        <feMerge>
          <feMergeNode in="blur" />
          <feMergeNode in="SourceGraphic" />
        </feMerge>
      </filter>
    </defs>
  </svg>
);

/** 4-point twinkling diamond star flare (`✦`) matching @solplayground's skyline & ribbon sparkles! */
export const SparkleStar: React.FC<{
  x: number;
  y: number;
  size: number;
  localFrame: number;
  phase?: number;
  color?: string;
}> = ({ x, y, size, localFrame, phase = 0, color = "#ffffff" }) => {
  const pulse = 0.55 + 0.45 * Math.sin(localFrame * 0.55 + phase);
  const s = size * (0.72 + 0.35 * pulse);
  const rot = (localFrame * 2.5 + phase * 35) % 360;
  return (
    <g transform={`translate(${x}, ${y}) rotate(${rot}) scale(${s / 24})`} opacity={0.4 + 0.6 * pulse}>
      <circle cx={0} cy={0} r={10} fill={color} opacity={0.32} filter="url(#softGlow)" />
      <path
        d="M0,-24 Q2,-2 24,0 Q2,2 0,24 Q-2,2 -24,0 Q-2,-2 0,-24 Z"
        fill={color}
      />
      <circle cx={0} cy={0} r={3.5} fill="#ffffff" />
    </g>
  );
};

/** Multi-layered animated glowing rainbow light ribbon (outer chromatic halo + rainbow body + blazing white core). */
export const RainbowRibbon: React.FC<{
  d: string;
  progress: number; // 0..1
  tailLength?: number;
  width?: number;
  gradId?: string;
  opacity?: number;
}> = ({ d, progress, tailLength = 0.85, width = 16, gradId = "prismGradDiag", opacity = 0.96 }) => {
  const clamped = Math.max(0.001, Math.min(1, progress));
  const evo = evolvePath(clamped, d);
  const dashLen = evo.strokeDasharray.split(" ")[0];
  const fullLen = parseFloat(dashLen) || 1000;
  const visibleLen = fullLen * Math.min(clamped, tailLength);
  const offset = fullLen * (1 - clamped);

  return (
    <g opacity={opacity} style={{ mixBlendMode: "screen" }}>
      <path
        d={d}
        fill="none"
        stroke={`url(#${gradId})`}
        strokeWidth={width * 2.4}
        strokeLinecap="round"
        strokeDasharray={`${visibleLen} ${fullLen * 2}`}
        strokeDashoffset={offset}
        opacity={0.42}
        filter="url(#neonGlow)"
      />
      <path
        d={d}
        fill="none"
        stroke={`url(#${gradId})`}
        strokeWidth={width}
        strokeLinecap="round"
        strokeDasharray={`${visibleLen} ${fullLen * 2}`}
        strokeDashoffset={offset}
        opacity={0.95}
      />
      <path
        d={d}
        fill="none"
        stroke="#ffffff"
        strokeWidth={Math.max(2.5, width * 0.32)}
        strokeLinecap="round"
        strokeDasharray={`${visibleLen} ${fullLen * 2}`}
        strokeDashoffset={offset}
        opacity={0.92}
      />
    </g>
  );
};

/** Glossy vector traffic sign / Saigon sticker popping in with snappy spring bounce! */
export const VectorStreetSticker: React.FC<{
  kind: "arrow_right" | "arrow_up" | "arrow_diag" | "no_entry" | "sun_diamond" | "badge_hcmue" | "badge_280";
  x: number;
  y: number;
  size: number;
  rotateDeg?: number;
  localFrame: number;
  enterFrame: number;
}> = ({ kind, x, y, size, rotateDeg = 0, localFrame, enterFrame }) => {
  if (localFrame < enterFrame) return null;
  const pop = spring({
    frame: localFrame - enterFrame,
    fps: PRISM_FPS,
    config: { damping: 10, stiffness: 260, mass: 0.6 },
  });
  const wobble = Math.sin((localFrame - enterFrame) * 0.45) * 3.5;

  return (
    <div
      style={{
        position: "absolute",
        left: x - size * 0.5,
        top: y - size * 0.5,
        width: size,
        height: size,
        transform: `scale(${pop}) rotate(${rotateDeg + wobble}deg)`,
        filter: "drop-shadow(0 8px 18px rgba(0,0,0,0.45)) drop-shadow(0 0 12px rgba(72,225,255,0.45))",
      }}
    >
      <svg viewBox="0 0 120 120" width="100%" height="100%">
        {kind === "arrow_right" && (
          <g>
            <rect x="6" y="24" width="108" height="72" rx="14" fill="#1877f2" stroke="#ffffff" strokeWidth="6" />
            <path d="M26 60 H82 M64 40 L88 60 L64 80" fill="none" stroke="#ffffff" strokeWidth="11" strokeLinecap="round" strokeLinejoin="round" />
          </g>
        )}
        {kind === "arrow_up" && (
          <g>
            <circle cx="60" cy="60" r="52" fill="#1877f2" stroke="#ffffff" strokeWidth="6" />
            <path d="M60 88 V32 M38 54 L60 30 L82 54" fill="none" stroke="#ffffff" strokeWidth="11" strokeLinecap="round" strokeLinejoin="round" />
          </g>
        )}
        {kind === "arrow_diag" && (
          <g>
            <circle cx="60" cy="60" r="52" fill="#12a8ff" stroke="#ffffff" strokeWidth="6" />
            <path d="M38 82 L80 40 M50 38 L82 38 L82 70" fill="none" stroke="#ffffff" strokeWidth="10" strokeLinecap="round" strokeLinejoin="round" />
          </g>
        )}
        {kind === "no_entry" && (
          <g>
            <circle cx="60" cy="60" r="52" fill="#e6262f" stroke="#ffffff" strokeWidth="6" />
            <rect x="24" y="48" width="72" height="24" rx="5" fill="#ffffff" />
          </g>
        )}
        {kind === "sun_diamond" && (
          <g transform="rotate(45 60 60)">
            <rect x="18" y="18" width="84" height="84" rx="10" fill="#ffe156" stroke="#ffffff" strokeWidth="6" />
            <circle cx="60" cy="60" r="16" fill="#1d2433" />
            {[0, 45, 90, 135, 180, 225, 270, 315].map((a) => (
              <line
                key={a}
                x1={60 + 23 * Math.cos((a * Math.PI) / 180)}
                y1={60 + 23 * Math.sin((a * Math.PI) / 180)}
                x2={60 + 34 * Math.cos((a * Math.PI) / 180)}
                y2={60 + 34 * Math.sin((a * Math.PI) / 180)}
                stroke="#1d2433"
                strokeWidth="5"
                strokeLinecap="round"
              />
            ))}
          </g>
        )}
        {kind === "badge_hcmue" && (
          <g>
            <rect x="4" y="28" width="112" height="64" rx="12" fill="#0d47a1" stroke="#ffffff" strokeWidth="5" />
            <text x="60" y="69" textAnchor="middle" fill="#ffffff" fontFamily="Montserrat, sans-serif" fontWeight="900" fontSize="25">
              HCMUE
            </text>
          </g>
        )}
        {kind === "badge_280" && (
          <g>
            <rect x="4" y="30" width="112" height="60" rx="12" fill="#1b263b" stroke="#ffd54f" strokeWidth="5" />
            <text x="60" y="68" textAnchor="middle" fill="#ffd54f" fontFamily="Montserrat, sans-serif" fontWeight="900" fontSize="22">
              280 ADV
            </text>
          </g>
        )}
      </svg>
    </div>
  );
};

/** Interlocking glowing prismatic torus rings hovering over pools / bridges (Shots 04 & 05). */
export const PrismaticInfinityRings: React.FC<{
  cx: number;
  cy: number;
  scale?: number;
  localFrame: number;
}> = ({ cx, cy, scale = 1, localFrame }) => {
  const rot = localFrame * 3.8;
  const rings = [
    { dx: -68, dy: 12, rx: 68, ry: 46, tilt: -22, phase: 0 },
    { dx: 18, dy: -20, rx: 76, ry: 52, tilt: 16, phase: 2.1 },
    { dx: 74, dy: 16, rx: 62, ry: 42, tilt: -14, phase: 4.2 },
  ];
  return (
    <g transform={`translate(${cx}, ${cy}) scale(${scale})`} style={{ mixBlendMode: "screen" }}>
      {rings.map((r, i) => {
        const bob = Math.sin(localFrame * 0.25 + r.phase) * 7;
        return (
          <g key={i} transform={`translate(${r.dx}, ${r.dy + bob}) rotate(${r.tilt + Math.sin(localFrame * 0.15 + i) * 6})`}>
            <ellipse cx={0} cy={0} rx={r.rx} ry={r.ry} fill="none" stroke="url(#prismGradH)" strokeWidth={18} opacity={0.45} filter="url(#neonGlow)" />
            <ellipse cx={0} cy={0} rx={r.rx} ry={r.ry} fill="none" stroke="url(#prismGradDiag)" strokeWidth={9} opacity={0.95} />
            <ellipse cx={0} cy={0} rx={r.rx} ry={r.ry} fill="none" stroke="#ffffff" strokeWidth={2.5} opacity={0.9} />
            <SparkleStar x={r.rx * Math.cos((rot * Math.PI) / 180)} y={r.ry * Math.sin((rot * Math.PI) / 180)} size={18} localFrame={localFrame} phase={i * 1.7} />
          </g>
        );
      })}
    </g>
  );
};

/** SHOWSTOPPER: Giant translucent glowing Roman-numeral celestial clock rising behind SGU Toa C (Shot 09)! */
export const GiantRomanClock: React.FC<{ localFrame: number }> = ({ localFrame }) => {
  const rise = interpolate(localFrame, [0, 12], [90, 0], { extrapolateRight: "clamp" });
  const op = interpolate(localFrame, [0, 8], [0, 0.94], { extrapolateRight: "clamp" });
  const cx = 540;
  const cy = 405 + rise;
  const R = 375;
  const numerals = ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"];
  const minAngle = -28 + localFrame * 4.2;
  const hrAngle = 215 + localFrame * 0.9;

  return (
    <g opacity={op} style={{ mixBlendMode: "screen" }}>
      {/* Soft luminous glass dial */}
      <circle cx={cx} cy={cy} r={R} fill="rgba(45, 76, 132, 0.42)" />
      <circle cx={cx} cy={cy} r={R} fill="none" stroke="url(#prismGradH)" strokeWidth={18} opacity={0.55} filter="url(#neonGlow)" />
      <circle cx={cx} cy={cy} r={R} fill="none" stroke="url(#prismGradDiag)" strokeWidth={8} />
      <circle cx={cx} cy={cy} r={R - 22} fill="none" stroke="rgba(255,255,255,0.48)" strokeWidth={2.5} />
      <circle cx={cx} cy={cy} r={R - 98} fill="none" stroke="rgba(255,255,255,0.35)" strokeWidth={2} />

      {/* 60 minute ticks */}
      {Array.from({ length: 60 }).map((_, i) => {
        const a = (i * 6 - 90) * (Math.PI / 180);
        const major = i % 5 === 0;
        const r1 = R - (major ? 22 : 14);
        const r2 = R - 5;
        return (
          <line
            key={i}
            x1={cx + r1 * Math.cos(a)}
            y1={cy + r1 * Math.sin(a)}
            x2={cx + r2 * Math.cos(a)}
            y2={cy + r2 * Math.sin(a)}
            stroke="#fff7d6"
            strokeWidth={major ? 4 : 1.5}
            opacity={major ? 0.9 : 0.45}
          />
        );
      })}

      {/* 12 Roman Numerals */}
      {numerals.map((num, i) => {
        const a = (i * 30 - 90) * (Math.PI / 180);
        const rx = cx + (R - 60) * Math.cos(a);
        const ry = cy + (R - 60) * Math.sin(a);
        return (
          <text
            key={num}
            x={rx}
            y={ry + 14}
            textAnchor="middle"
            fill="#fff8e0"
            fontFamily="'Playfair Display', Georgia, serif"
            fontWeight="700"
            fontSize={44}
            filter="url(#softGlow)"
          >
            {num}
          </text>
        );
      })}

      {/* Sweeping metallic gold hands */}
      <g transform={`translate(${cx}, ${cy}) rotate(${hrAngle})`}>
        <polygon points="-9,32 0,-215 9,32" fill="#ffe09e" filter="url(#softGlow)" />
      </g>
      <g transform={`translate(${cx}, ${cy}) rotate(${minAngle})`}>
        <polygon points="-6,42 0,-305 6,42" fill="#ffffff" filter="url(#neonGlow)" />
      </g>
      <circle cx={cx} cy={cy} r={14} fill="#fff3c4" stroke="#ff9f43" strokeWidth={4} />

      {/* Rainbow neon glow pulsing beneath SGU's lower Romanesque arches */}
      <rect x={120} y={715} width={840} height={58} rx={28} fill="url(#prismGradH)" opacity={0.55} filter="url(#neonGlow)" />
    </g>
  );
};

/** SHOWSTOPPER: 6-Step Ascending Rainbow Architectural Echo Clones flanking EverRich Infinity (Shot 03)! */
export const TowerCloneCascade: React.FC<{ localFrame: number }> = ({ localFrame }) => {
  const clones = [
    { x: 56, y: 610, w: 80, h: 470, color: "#fff078", delay: 0 },
    { x: 148, y: 520, w: 92, h: 560, color: "#80ffab", delay: 3 },
    { x: 248, y: 428, w: 102, h: 652, color: "#3ef3ff", delay: 6 },
    { x: 358, y: 332, w: 112, h: 748, color: "#8d82ff", delay: 9 },
    { x: 478, y: 235, w: 124, h: 845, color: "#ff48b0", delay: 12 },
  ];
  return (
    <g style={{ mixBlendMode: "screen" }}>
      {clones.map((c, idx) => {
        const p = spring({
          frame: Math.max(0, localFrame - c.delay),
          fps: PRISM_FPS,
          config: { damping: 14, stiffness: 210 },
        });
        const ySlide = (1 - p) * 260;
        return (
          <g key={idx} opacity={p * 0.88} transform={`translate(0, ${ySlide})`}>
            {/* Stepped skyscraper silhouette matching EverRich U-tower crown */}
            <rect x={c.x} y={c.y + 42} width={c.w} height={c.h} fill={c.color} opacity={0.52} filter="url(#softGlow)" />
            <rect x={c.x + c.w * 0.14} y={c.y + 16} width={c.w * 0.72} height={30} fill={c.color} opacity={0.78} />
            <rect x={c.x + c.w * 0.34} y={c.y} width={c.w * 0.32} height={22} fill="#ffffff" opacity={0.9} />
            {/* Luminous window grid scanlines */}
            {Array.from({ length: 14 }).map((_, row) => (
              <line
                key={row}
                x1={c.x + 6}
                y1={c.y + 62 + row * 26}
                x2={c.x + c.w - 6}
                y2={c.y + 62 + row * 26}
                stroke="#ffffff"
                strokeWidth={2.5}
                opacity={0.45}
              />
            ))}
            <SparkleStar x={c.x + c.w * 0.5} y={c.y - 4} size={26} localFrame={localFrame} phase={idx * 1.4} color="#ffffff" />
          </g>
        );
      })}
      {/* Twinkling star flare atop the real EverRich tower right-center + diagonal shooting comets! */}
      <SparkleStar x={708} y={138} size={40} localFrame={localFrame} phase={0.4} color="#fff7d6" />
      <SparkleStar x={578} y={156} size={30} localFrame={localFrame} phase={2.2} color="#80f4ff" />
      {[0, 1, 2].map((k) => {
        const u = ((localFrame + k * 7) % 20) / 20;
        const x1 = 120 + u * 860;
        const y1 = 120 + k * 95 + u * 180;
        return (
          <line
            key={k}
            x1={x1 - 150}
            y1={y1 - 34}
            x2={x1}
            y2={y1}
            stroke="url(#prismGradH)"
            strokeWidth={3.5}
            strokeLinecap="round"
            opacity={Math.sin(u * Math.PI) * 0.9}
            filter="url(#softGlow)"
          />
        );
      })}
    </g>
  );
};

/** SHOWSTOPPER: Rotating Segmented Rainbow HUD Ring for Top-Down Sân M / Baobab Orbit (Shot 10)! */
export const SpectrumHudRing: React.FC<{ localFrame: number }> = ({ localFrame }) => {
  const cx = 540;
  const cy = 540;
  const R = 278;
  const rot = localFrame * 4.5;
  const segs = 36;
  return (
    <g style={{ mixBlendMode: "screen" }}>
      <circle cx={cx} cy={cy} r={R} fill="none" stroke="url(#prismGradH)" strokeWidth={24} opacity={0.48} filter="url(#neonGlow)" />
      <g transform={`translate(${cx}, ${cy}) rotate(${rot})`}>
        {Array.from({ length: segs }).map((_, i) => {
          const a = (i * (360 / segs) * Math.PI) / 180;
          const hue = (i * 10 + localFrame * 8) % 360;
          const h = 16 + 18 * Math.abs(Math.sin(i * 0.6 + localFrame * 0.35));
          return (
            <line
              key={i}
              x1={(R - 14) * Math.cos(a)}
              y1={(R - 14) * Math.sin(a)}
              x2={(R + h) * Math.cos(a)}
              y2={(R + h) * Math.sin(a)}
              stroke={`hsl(${hue}, 100%, 70%)`}
              strokeWidth={7}
              strokeLinecap="round"
            />
          );
        })}
        <circle cx={0} cy={0} r={R - 22} fill="none" stroke="#ffffff" strokeWidth={3} strokeDasharray="18 14" opacity={0.85} />
        <circle cx={0} cy={0} r={R + 48} fill="none" stroke="url(#prismGradDiag)" strokeWidth={3} strokeDasharray="110 70" opacity={0.75} />
      </g>
      <SparkleStar x={cx + (R + 48) * Math.cos((rot * Math.PI) / 180)} y={cy + (R + 48) * Math.sin((rot * Math.PI) / 180)} size={24} localFrame={localFrame} />
      <SparkleStar x={cx - (R + 48) * Math.cos((rot * Math.PI) / 180)} y={cy - (R + 48) * Math.sin((rot * Math.PI) / 180)} size={22} localFrame={localFrame} phase={2} />
    </g>
  );
};

/** SHOWSTOPPER: 4-Way Rainbow Zebra Crosswalk Equalizer Bars + Curved Intersection Lasers (Shot 12)! */
export const CrosswalkEqualizer: React.FC<{ localFrame: number }> = ({ localFrame }) => {
  const pulse = (i: number) => 0.45 + 0.55 * Math.abs(Math.sin(localFrame * 0.55 + i * 0.65));
  const hueOf = (i: number) => `hsl(${(i * 28 + localFrame * 14) % 360}, 100%, 66%)`;
  const bars = Array.from({ length: 12 });

  return (
    <g style={{ mixBlendMode: "screen" }}>
      {/* Top & Bottom Zebra Crosswalks across Nguyen Van Cu */}
      {[175, 835].map((yPos, side) =>
        bars.map((_, i) => {
          const x = 235 + i * 54;
          const h = 54 + 44 * pulse(i + side * 4);
          return (
            <rect
              key={`tb_${side}_${i}`}
              x={x}
              y={yPos - h * 0.5}
              width={26}
              height={h}
              rx={6}
              fill={hueOf(i + side * 3)}
              opacity={0.85}
              filter="url(#softGlow)"
            />
          );
        })
      )}
      {/* Left & Right Zebra Crosswalks across An Duong Vuong */}
      {[145, 920].map((xPos, side) =>
        bars.slice(0, 9).map((_, i) => {
          const y = 315 + i * 56;
          const w = 52 + 42 * pulse(i + side * 5);
          return (
            <rect
              key={`lr_${side}_${i}`}
              x={xPos - w * 0.5}
              y={y}
              width={w}
              height={24}
              rx={6}
              fill={hueOf(i + 6 + side * 4)}
              opacity={0.85}
              filter="url(#softGlow)"
            />
          );
        })
      )}
      {/* Crisscrossing Curved Neon Intersection Turn Lasers */}
      <RainbowRibbon d="M 40,460 Q 480,470 590,40" progress={Math.min(1, localFrame / 14)} width={12} opacity={0.92} />
      <RainbowRibbon d="M 1040,620 Q 560,610 470,1040" progress={Math.min(1, (localFrame + 4) / 15)} width={12} opacity={0.92} />
      <RainbowRibbon d="M 40,580 L 1040,520" progress={Math.min(1, (localFrame + 2) / 12)} width={10} opacity={0.8} />
    </g>
  );
};

/** Authentic @solplayground Editorial Serif Kinetic Typography (Playfair Display Regular + Italic). */
export const EditorialLyric: React.FC<{
  xPct: number;
  yPct: number;
  align?: "left" | "center" | "right";
  darkInk?: boolean;
  spans: LyricSpan[];
  localFrame: number;
}> = ({ xPct, yPct, align = "left", darkInk = false, spans, localFrame }) => {
  const translateX = align === "center" ? "-50%" : align === "right" ? "-100%" : "0%";
  const color = darkInk ? "#111622" : "#ffffff";
  const shadow = darkInk
    ? "0 2px 18px rgba(255,255,255,0.85)"
    : "0 4px 28px rgba(0,0,0,0.68), 0 0 22px rgba(255,245,220,0.45)";

  return (
    <div
      style={{
        position: "absolute",
        left: `${xPct}%`,
        top: `${yPct}%`,
        transform: `translate(${translateX}, -50%)`,
        textAlign: align,
        fontFamily: "'Playfair Display', Georgia, serif",
        color,
        textShadow: shadow,
        lineHeight: 0.96,
        letterSpacing: "-0.02em",
        pointerEvents: "none",
        zIndex: 30,
        whiteSpace: "nowrap",
      }}
    >
      {spans.map((sp, sIdx) => {
        const delay = sp.delayFrames ?? 0;
        const chars = Array.from(sp.text);
        return (
          <React.Fragment key={sIdx}>
            {sp.newLine && <br />}
            <span
              style={{
                fontStyle: sp.italic ? "italic" : "normal",
                fontWeight: sp.italic ? 500 : 400,
                fontSize: sp.sizePx ?? 64,
                display: "inline-block",
              }}
            >
              {chars.map((ch, cIdx) => {
                const f = localFrame - delay - cIdx * 0.7;
                const op = interpolate(f, [0, 4.5], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
                const dy = interpolate(f, [0, 5], [14, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
                return (
                  <span
                    key={cIdx}
                    style={{
                      display: "inline-block",
                      opacity: op,
                      transform: `translateY(${dy}px)`,
                      whiteSpace: "pre",
                    }}
                  >
                    {ch}
                  </span>
                );
              })}
            </span>
          </React.Fragment>
        );
      })}
    </div>
  );
};
