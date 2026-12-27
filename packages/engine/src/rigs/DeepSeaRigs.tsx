import React from "react";

interface SubmersibleRigProps {
  frame: number;
  fps: number;
  x?: number;
  y?: number;
  scale?: number;
  facing?: "right" | "left";
  lightsOn?: boolean;
  alarmFlash?: boolean;
  pitchDeg?: number;
  thrusterBoost?: boolean;
}

/**
 * Detailed 2D articulated deep-sea research submersible (Alvin/Triton inspired)
 * with volumetric headlight cones, spinning propeller, optional thruster boost jets, and buoyancy drift.
 */
export const SubmersibleRig: React.FC<SubmersibleRigProps> = ({
  frame,
  fps,
  x = 540,
  y = 960,
  scale = 1,
  facing = "right",
  lightsOn = true,
  alarmFlash = false,
  pitchDeg = 0,
  thrusterBoost = false,
}) => {
  const t = frame / fps;
  const bobY = Math.sin(t * 1.8) * (thrusterBoost ? 4 : 10);
  const pitch = pitchDeg + Math.sin(t * 1.3) * 2.2;
  const propScaleY = 0.22 + Math.abs(Math.sin(t * (thrusterBoost ? 48 : 24))) * 0.78;
  const flip = facing === "left" ? -1 : 1;
  const beaconPulse = alarmFlash ? (Math.sin(t * 16) > 0 ? 1 : 0.15) : 0.45 + 0.55 * Math.sin(t * 3.5);

  return (
    <g transform={`translate(${x}, ${y + bobY}) rotate(${pitch}) scale(${scale * flip}, ${scale})`}>
      <defs>
        <linearGradient id="subHullGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#F8CF58" />
          <stop offset="55%" stopColor="#D99B1E" />
          <stop offset="100%" stopColor="#85540B" />
        </linearGradient>
        <linearGradient id="subSteelGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#4F657E" />
          <stop offset="100%" stopColor="#1A2635" />
        </linearGradient>
        <linearGradient id="beamGrad" x1="0" y1="0.5" x2="1" y2="0.5">
          <stop offset="0%" stopColor="#9AFBF0" stopOpacity="0.52" />
          <stop offset="55%" stopColor="#2EE6D6" stopOpacity="0.16" />
          <stop offset="100%" stopColor="#2EE6D6" stopOpacity="0" />
        </linearGradient>
        <linearGradient id="jetGrad" x1="1" y1="0.5" x2="0" y2="0.5">
          <stop offset="0%" stopColor="#E0FFFC" stopOpacity="0.92" />
          <stop offset="45%" stopColor="#38BDF8" stopOpacity="0.5" />
          <stop offset="100%" stopColor="#0EA5E9" stopOpacity="0" />
        </linearGradient>
        <radialGradient id="viewportGlow" cx="40%" cy="35%" r="65%">
          <stop offset="0%" stopColor="#9AFBF0" stopOpacity="0.96" />
          <stop offset="60%" stopColor="#1D6B87" stopOpacity="0.9" />
          <stop offset="100%" stopColor="#0A2236" stopOpacity="0.98" />
        </radialGradient>
      </defs>

      {/* Emergency Thruster Cavitation Jet Plume */}
      {thrusterBoost && (
        <g>
          <polygon
            points={`-162,-16 ${-420 - Math.sin(t * 40) * 35},-54 ${-420 - Math.cos(t * 35) * 35},66 -162,28`}
            fill="url(#jetGrad)"
          />
          {Array.from({ length: 14 }).map((_, i) => {
            const p = ((t * 2.8 + i * 0.17) % 1);
            const bx = -168 - p * 310;
            const by = Math.sin(i * 4.7 + t * 9) * (10 + p * 46);
            return (
              <circle
                key={i}
                cx={bx}
                cy={by}
                r={3 + (i % 4) * 3 * (1 - p * 0.4)}
                fill="#E0FFFC"
                opacity={(1 - p) * 0.85}
              />
            );
          })}
        </g>
      )}

      {/* Volumetric dual headlight beam */}
      {lightsOn && (
        <g>
          <polygon points="122,12 620,-135 620,195 122,42" fill="url(#beamGrad)" />
          <polygon points="118,-18 520,-185 520,40 118,4" fill="url(#beamGrad)" opacity={0.55} />
        </g>
      )}

      {/* Rear Thruster & Spinning Propeller */}
      <g transform="translate(-142, 6)">
        <rect x={-16} y={-22} width={28} height={44} rx={6} fill="url(#subSteelGrad)" stroke="#070B12" strokeWidth={4} />
        <g transform={`translate(-22, 0) scale(1, ${propScaleY})`}>
          <ellipse cx={0} cy={-16} rx={5} ry={16} fill="#94A3B8" stroke="#070B12" strokeWidth={3} />
          <ellipse cx={0} cy={16} rx={5} ry={16} fill="#94A3B8" stroke="#070B12" strokeWidth={3} />
        </g>
        <circle cx={-20} cy={0} r={7} fill="#CBD5E1" stroke="#070B12" strokeWidth={3} />
      </g>

      {/* Lower Skid / Ballast Frame */}
      <path d="M -98 58 L 94 58 L 112 76 L -110 76 Z" fill="url(#subSteelGrad)" stroke="#070B12" strokeWidth={4} />
      <line x1={-66} y1={42} x2={-78} y2={62} stroke="#070B12" strokeWidth={6} />
      <line x1={58} y1={42} x2={72} y2={62} stroke="#070B12" strokeWidth={6} />

      {/* Conning Tower / Top Hatch */}
      <path d="M -38 -48 L -28 -86 L 26 -86 L 38 -48 Z" fill="url(#subHullGrad)" stroke="#070B12" strokeWidth={4.5} />
      <rect x={-32} y={-94} width={64} height={11} rx={5} fill="#334155" stroke="#070B12" strokeWidth={3.5} />
      <circle
        cx={0}
        cy={-106}
        r={alarmFlash ? 26 : 16}
        fill={alarmFlash ? `rgba(255, 79, 100, ${0.55 * beaconPulse})` : `rgba(46, 230, 214, ${0.4 * beaconPulse})`}
      />
      <circle
        cx={0}
        cy={-106}
        r={7}
        fill={alarmFlash ? "#FF4F64" : "#2EE6D6"}
        opacity={beaconPulse}
        stroke="#070B12"
        strokeWidth={2.5}
      />

      {/* Main Pressure Hull */}
      <path
        d="M -126 -14 C -126 -54, 48 -62, 114 -30 C 138 -18, 138 28, 114 42 C 52 62, -126 56, -126 18 Z"
        fill="url(#subHullGrad)"
        stroke="#070B12"
        strokeWidth={5}
      />
      <path d="M -52 -52 L -52 50" stroke="#070B12" strokeWidth={3} opacity={0.45} />
      <path d="M 24 -52 L 24 52" stroke="#070B12" strokeWidth={3} opacity={0.45} />
      <rect x={-108} y={-4} width={118} height={16} rx={4} fill="#1E293B" stroke="#070B12" strokeWidth={3} />
      <text x={-98} y={8} fill="#E2E8F0" fontSize={11} fontFamily="JetBrains Mono, monospace" fontWeight={700} letterSpacing={1.5}>
        DSV-07 · ABYSS
      </text>

      {/* Front Acrylic Viewport Dome */}
      <circle cx={78} cy={0} r={34} fill="url(#viewportGlow)" stroke="#1E293B" strokeWidth={8} />
      <circle cx={78} cy={0} r={34} fill="none" stroke="#070B12" strokeWidth={3} />
      <circle cx={74} cy={4} r={11} fill="#0A1A29" opacity={0.72} />
      <path d="M 62 24 C 62 12, 86 12, 86 24" fill="#0A1A29" opacity={0.72} />
      <path d="M 60 -18 A 24 24 0 0 1 92 -14" fill="none" stroke="rgba(255,255,255,0.65)" strokeWidth={4} strokeLinecap="round" />

      {/* Mechanical Sampling Arm */}
      <g transform={`translate(94, 44) rotate(${8 + Math.sin(t * 2.1) * 5})`}>
        <rect x={0} y={-4} width={44} height={9} rx={4} fill="#64748B" stroke="#070B12" strokeWidth={3} />
        <g transform="translate(42, 0) rotate(-25)">
          <rect x={0} y={-3} width={28} height={7} rx={3} fill="#94A3B8" stroke="#070B12" strokeWidth={2.5} />
          <path d="M 26 -6 L 38 -11 M 26 6 L 38 11" stroke="#CBD5E1" strokeWidth={3.5} strokeLinecap="round" />
        </g>
      </g>

      <rect x={112} y={14} width={16} height={14} rx={3} fill="#334155" stroke="#070B12" strokeWidth={3} />
      {lightsOn && <circle cx={128} cy={21} r={5} fill="#E0FFFC" />}
    </g>
  );
};

interface AbyssalLeviathanRigProps {
  frame: number;
  fps: number;
  x?: number;
  y?: number;
  scale?: number;
  opacity?: number;
  eyeGlow?: number;
  eyeOpen?: number; // 0 = closed slit, 1 = wide open haunting eye
  facing?: "right" | "left";
}

/**
 * Truly unsettling, eldritch deep-sea abyssal horror silhouette (Lovecraftian / Subnautica / DreadLore style):
 * Colossal shadowy cranium disappearing into abyssal mist, pale bioluminescent slit-eye that dilates & opens,
 * glowing rib-like acoustic resonance chambers, and slow undulating shadow tendrils.
 */
export const AbyssalLeviathanRig: React.FC<AbyssalLeviathanRigProps> = ({
  frame,
  fps,
  x = 540,
  y = 740,
  scale = 1,
  opacity = 0.94,
  eyeGlow = 0.92,
  eyeOpen = 1,
  facing = "left",
}) => {
  const t = frame / fps;
  const swim = Math.sin(t * 1.05);
  const pulse = 0.65 + 0.35 * Math.sin(t * 2.4);
  const flip = facing === "right" ? -1 : 1;
  const lidScaleY = Math.max(0.05, Math.min(1, eyeOpen));

  return (
    <g
      transform={`translate(${x}, ${y + swim * 14}) scale(${scale * flip}, ${scale})`}
      opacity={opacity}
    >
      <defs>
        <radialGradient id="eldritchMist" cx="35%" cy="48%" r="65%">
          <stop offset="0%" stopColor="#0C263D" stopOpacity="0.85" />
          <stop offset="55%" stopColor="#040E1A" stopOpacity="0.7" />
          <stop offset="100%" stopColor="#02060C" stopOpacity="0" />
        </radialGradient>
        <linearGradient id="eldritchBody" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#102236" />
          <stop offset="45%" stopColor="#07121F" />
          <stop offset="100%" stopColor="#02060C" />
        </linearGradient>
        <radialGradient id="eyeHalo" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#7DF9EC" stopOpacity="0.95" />
          <stop offset="40%" stopColor="#2EE6D6" stopOpacity="0.35" />
          <stop offset="100%" stopColor="#2EE6D6" stopOpacity="0" />
        </radialGradient>
      </defs>

      {/* Eerie Volumetric Shadow Halo behind massive body */}
      <ellipse cx={20} cy={10} rx={360} ry={210} fill="url(#eldritchMist)" />

      {/* Undulating Shadow Tendrils / Abyssal Filaments */}
      {[-65, -20, 35, 82].map((ty, idx) => {
        const wave = Math.sin(t * 1.4 + idx * 1.1) * 26;
        return (
          <path
            key={ty}
            d={`M 160 ${ty} C 260 ${ty + wave}, 340 ${ty - wave}, 460 ${ty + wave * 0.7}`}
            fill="none"
            stroke="#061220"
            strokeWidth={18 - idx * 2}
            strokeLinecap="round"
            opacity={0.85}
          />
        );
      })}

      {/* Massive Sweeping Abyssal Silhouette Torso & Cranial Crest */}
      <path
        d="M -310 12 C -290 -96, -150 -158, 30 -138 C 165 -122, 275 -82, 360 -20 C 310 48, 225 104, 40 118 C -135 130, -255 96, -310 12 Z"
        fill="url(#eldritchBody)"
        stroke="#02050A"
        strokeWidth={5}
      />

      {/* Jagged Ossified Dorsal Crest Ridges (subtle rim-lit edges, not cartoonish spikes) */}
      <path
        d="M -220 -104 C -165 -168, -95 -162, -55 -134 C -15 -186, 55 -172, 95 -126 C 145 -164, 210 -142, 248 -92"
        fill="none"
        stroke="#1C3D5A"
        strokeWidth={5}
        strokeLinecap="round"
        opacity={0.72}
      />
      <path
        d="M -275 -42 C -215 -112, -85 -134, 95 -108"
        fill="none"
        stroke="#2EE6D6"
        strokeWidth={3}
        opacity={0.38}
      />

      {/* Bioluminescent Acoustic Resonance Chambers along Flank (throbbing when Bloop sounds!) */}
      {[-65, -18, 30, 78, 126].map((gx, i) => {
        const chamberGlow = 0.18 + 0.55 * (0.5 + 0.5 * Math.sin(t * 2.8 - i * 0.65));
        return (
          <g key={gx} transform={`translate(${gx}, 10) rotate(-14)`}>
            <path d="M 0 -54 C 18 -14, 18 22, -4 58" fill="none" stroke="#02050A" strokeWidth={11} strokeLinecap="round" />
            <path
              d="M 2 -48 C 14 -12, 14 18, -2 50"
              fill="none"
              stroke={i % 2 === 0 ? "#2EE6D6" : "#FF5266"}
              strokeWidth={3.2}
              opacity={chamberGlow * eyeGlow}
            />
          </g>
        );
      })}

      {/* Deep Sunken Shadow Cavern & Translucent Needle Mandible */}
      <path
        d="M -292 22 C -240 62, -145 78, -88 54"
        fill="none"
        stroke="#010307"
        strokeWidth={14}
        strokeLinecap="round"
      />
      {/* Subtle ghostly pale baleen/fang hints inside dark maw */}
      {[-255, -232, -208, -184, -158, -134].map((tx, idx) => (
        <line
          key={tx}
          x1={tx}
          y1={36 + idx * 3}
          x2={tx + 4}
          y2={56 + idx * 2}
          stroke="#94B8CE"
          strokeWidth={2.8}
          opacity={0.35}
          strokeLinecap="round"
        />
      ))}

      {/* HAUNTING COLOSSAL ABYSSAL EYE (Slowly opens & locks onto viewer) */}
      <g transform="translate(-192, -22)">
        <circle cx={0} cy={0} r={66 * eyeGlow * lidScaleY} fill="url(#eyeHalo)" opacity={0.62 * pulse} />
        {/* Heavy dark brow shadow */}
        <path d="M -52 -24 Q 0 -46 54 -14" fill="none" stroke="#18344E" strokeWidth={6} strokeLinecap="round" />
        {/* Opening eyelid aperture */}
        <g transform={`scale(1, ${lidScaleY})`}>
          <path
            d="M -46 0 Q 0 -28 46 0 Q 0 28 -46 0 Z"
            fill="#020810"
            stroke="#1B3C58"
            strokeWidth={3.5}
          />
          {/* Pale eerie glowing iris */}
          <ellipse cx={-2} cy={0} rx={22} ry={16} fill="#5FF5E6" opacity={0.85 * eyeGlow} />
          <ellipse cx={-2} cy={0} rx={15} ry={12} fill="#B4FDF5" opacity={0.9 * eyeGlow} />
          {/* Vertical slit pupil dilating subtly */}
          <ellipse cx={-2} cy={0} rx={3.6 + Math.sin(t * 2.2) * 0.9} ry={15} fill="#02060D" />
          {/* Specular abyss glint */}
          <circle cx={-10} cy={-6} r={3.5} fill="#FFFFFF" opacity={0.9} />
        </g>
      </g>

      {/* Secondary smaller sensory bioluminescent pits near snout */}
      {[-268, -248, -228].map((px, i) => (
        <circle
          key={px}
          cx={px}
          cy={-12 - i * 8}
          r={3.2}
          fill="#7DF9EC"
          opacity={0.4 + 0.45 * Math.sin(t * 3 + i)}
        />
      ))}
    </g>
  );
};
