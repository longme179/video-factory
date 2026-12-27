import React from "react";

interface GearProps {
  cx: number;
  cy: number;
  outerR: number;
  innerR: number;
  teeth: number;
  angleDeg: number;
  strokeColor?: string;
  fillColor?: string;
  rubyPivot?: boolean;
}

const MechanicalGear: React.FC<GearProps> = ({
  cx,
  cy,
  outerR,
  innerR,
  teeth,
  angleDeg,
  strokeColor = "#D4AF37",
  fillColor = "#2A2418",
  rubyPivot = true,
}) => {
  const pts: string[] = [];
  const step = (Math.PI * 2) / teeth;
  for (let i = 0; i < teeth; i++) {
    const a0 = i * step;
    const a1 = a0 + step * 0.22;
    const a2 = a0 + step * 0.34;
    const a3 = a0 + step * 0.66;
    const a4 = a0 + step * 0.78;
    const coords = [
      [Math.cos(a0) * innerR, Math.sin(a0) * innerR],
      [Math.cos(a1) * innerR, Math.sin(a1) * innerR],
      [Math.cos(a2) * outerR, Math.sin(a2) * outerR],
      [Math.cos(a3) * outerR, Math.sin(a3) * outerR],
      [Math.cos(a4) * innerR, Math.sin(a4) * innerR],
    ];
    for (const [x, y] of coords) {
      pts.push(`${x.toFixed(1)},${y.toFixed(1)}`);
    }
  }

  return (
    <g transform={`translate(${cx}, ${cy}) rotate(${angleDeg.toFixed(1)})`}>
      <polygon
        points={pts.join(" ")}
        fill={fillColor}
        stroke={strokeColor}
        strokeWidth={2}
        strokeLinejoin="round"
      />
      {/* Skeletonized Swiss watchmaker wheel cutouts */}
      <circle r={innerR * 0.78} fill="none" stroke={strokeColor} strokeWidth={1.4} strokeOpacity={0.65} />
      {[0, 72, 144, 216, 288].map((deg) => {
        const rad = (deg * Math.PI) / 180;
        return (
          <line
            key={deg}
            x1={Math.cos(rad) * (innerR * 0.25)}
            y1={Math.sin(rad) * (innerR * 0.25)}
            x2={Math.cos(rad) * (innerR * 0.76)}
            y2={Math.sin(rad) * (innerR * 0.76)}
            stroke={strokeColor}
            strokeWidth={3.2}
            strokeOpacity={0.8}
          />
        );
      })}
      <circle r={innerR * 0.26} fill="#161410" stroke={strokeColor} strokeWidth={2} />
      {rubyPivot && (
        <circle r={innerR * 0.11} fill="#E04F45" stroke="#FF9B95" strokeWidth={1} />
      )}
    </g>
  );
};

interface SwissGearTurbineProps {
  cx: number;
  cy: number;
  angleDeg: number;
  energy: number; // 0..1 compounding glow intensity
}

/**
 * Interlocking Swiss Champagne-Brass Multiplier Turbine (Right Compound Chamber).
 */
export const SwissGearTurbine: React.FC<SwissGearTurbineProps> = ({
  cx,
  cy,
  angleDeg,
  energy,
}) => {
  const glow = Math.max(0, Math.min(1, energy));
  return (
    <g>
      <defs>
        <radialGradient id="turbineEmeraldGlow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#22C58B" stopOpacity={0.35 * glow} />
          <stop offset="55%" stopColor="#D4AF37" stopOpacity={0.14 * glow} />
          <stop offset="100%" stopColor="#000000" stopOpacity={0} />
        </radialGradient>
      </defs>

      {glow > 0.05 && <circle cx={cx} cy={cy} r={118} fill="url(#turbineEmeraldGlow)" />}

      {/* Secondary meshing pinion gear (counter-rotating at -1.6x ratio!) */}
      <MechanicalGear
        cx={cx + 66}
        cy={cy - 26}
        outerR={34}
        innerR={26}
        teeth={10}
        angleDeg={-angleDeg * 1.6 + 18}
        strokeColor={glow > 0.35 ? "#22C58B" : "#C5A059"}
        fillColor="#17221E"
      />
      {/* Left micro-escapement gear */}
      <MechanicalGear
        cx={cx - 68}
        cy={cy - 22}
        outerR={29}
        innerR={22}
        teeth={9}
        angleDeg={-angleDeg * 1.77 + 8}
        strokeColor="#D4AF37"
        fillColor="#221D14"
      />
      {/* Primary central champagne-brass drive wheel */}
      <MechanicalGear
        cx={cx}
        cy={cy}
        outerR={56}
        innerR={45}
        teeth={16}
        angleDeg={angleDeg}
        strokeColor="#E8C66A"
        fillColor="#2A2316"
      />
    </g>
  );
};
