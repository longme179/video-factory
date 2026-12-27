import React from "react";

export type EngineerExpression = "calm" | "laughing" | "worried" | "pale" | "shocked";

interface EngineerRigProps {
  frame: number;
  fps: number;
  x?: number;
  y?: number;
  scale?: number;
  facing?: "left" | "right";
  expression?: EngineerExpression;
  holdingMug?: boolean;
  mugDropProgress?: number; // 0 = held, 0..1 = dropping in shock!
}

/**
 * Second recurring character: Veteran Chief Engineer (grey beard, acoustic headset, olive utility vest)
 * enabling true 2-character visual storytelling & reaction shots (like Abuelo/Mateo in El Silbón).
 */
export const EngineerRig: React.FC<EngineerRigProps> = ({
  frame,
  fps,
  x = 0,
  y = 0,
  scale = 1,
  facing = "left",
  expression = "calm",
  holdingMug = false,
  mugDropProgress = 0,
}) => {
  const t = frame / fps;
  const breathe = Math.sin(t * 2.1 + 1.2) * 2.0;
  const shake = expression === "pale" || expression === "shocked" ? Math.sin(t * 26) * 1.4 : 0;
  const flip = facing === "left" ? -1 : 1;
  const skinFill = expression === "pale" ? "#D5E2EC" : "#EBCDB5";
  const isBlinking = expression !== "shocked" && t % 4.1 > 3.96;

  return (
    <g transform={`translate(${x + shake}, ${y}) scale(${scale * flip}, ${scale})`}>
      <ellipse cx={0} cy={148} rx={48} ry={10} fill="rgba(0,0,0,0.42)" />

      {/* Legs */}
      <rect x={-24} y={92} width={20} height={48} rx={8} fill="#182230" stroke="#070B12" strokeWidth={3.5} />
      <rect x={6} y={92} width={20} height={48} rx={8} fill="#1E293B" stroke="#070B12" strokeWidth={3.5} />
      <rect x={-26} y={134} width={28} height={13} rx={6} fill="#0F172A" stroke="#070B12" strokeWidth={3} />
      <rect x={6} y={134} width={28} height={13} rx={6} fill="#0F172A" stroke="#070B12" strokeWidth={3} />

      {/* Torso: Flannel shirt + Olive Engineer Vest */}
      <g transform={`translate(0, ${breathe * 0.5})`}>
        <path
          d="M -42 12 C -42 2, 42 2, 42 12 L 46 98 C 46 106, -46 106, -46 98 Z"
          fill="#3E5448"
          stroke="#070B12"
          strokeWidth={4}
        />
        {/* Inner shirt V */}
        <polygon points="-14,6 14,6 0,48" fill="#1E293B" stroke="#070B12" strokeWidth={2.5} />
        {/* Utility vest pockets & ID badge */}
        <rect x={-34} y={54} width={22} height={24} rx={4} fill="#2D3E35" stroke="#070B12" strokeWidth={2.5} />
        <rect x={12} y={54} width={22} height={24} rx={4} fill="#2D3E35" stroke="#070B12" strokeWidth={2.5} />
        <rect x={16} y={22} width={18} height={22} rx={2} fill="#F8FAFC" stroke="#070B12" strokeWidth={2} />
        <rect x={19} y={25} width={12} height={6} fill="#2EE6D6" />
      </g>

      {/* Head + Grey Beard + Cap + Acoustic Headset */}
      <g transform={`translate(0, ${-36 + breathe})`}>
        <circle cx={0} cy={0} r={44} fill={skinFill} stroke="#070B12" strokeWidth={4} />
        {/* Grey Veteran Beard */}
        <path
          d="M -38 8 C -36 44, -14 54, 4 54 C 24 54, 42 40, 42 8 C 28 24, -24 24, -38 8 Z"
          fill="#94A3B8"
          stroke="#070B12"
          strokeWidth={3.5}
        />
        {/* Naval Captain / Engineer Cap */}
        <path d="M -44 -12 C -44 -48, 44 -48, 44 -12 Z" fill="#1E293B" stroke="#070B12" strokeWidth={4} />
        <path d="M -42 -14 L 54 -10 L 48 -2 L -42 -6 Z" fill="#0F172A" stroke="#070B12" strokeWidth={3.5} />
        <rect x={-16} y={-34} width={32} height={8} rx={3} fill="#D4A359" />

        {/* Acoustic Headset Cup & Mic Boom */}
        <rect x={-48} y={-8} width={14} height={28} rx={6} fill="#334155" stroke="#070B12" strokeWidth={3} />
        <path d="M -40 16 Q -18 28 6 24" fill="none" stroke="#1E293B" strokeWidth={3.5} strokeLinecap="round" />
        <circle cx={8} cy={24} r={4.5} fill="#0F172A" />

        {/* Eyes & Bushy Grey Brows */}
        <g transform="translate(8, -2)">
          {isBlinking ? (
            <>
              <line x1={-20} y1={0} x2={-8} y2={0} stroke="#070B12" strokeWidth={3.5} strokeLinecap="round" />
              <line x1={8} y1={0} x2={20} y2={0} stroke="#070B12" strokeWidth={3.5} strokeLinecap="round" />
            </>
          ) : (
            <>
              <circle cx={-13} cy={0} r={expression === "pale" || expression === "shocked" ? 6.5 : 4.5} fill="#FFFFFF" stroke="#070B12" strokeWidth={2.5} />
              <circle cx={-12} cy={0} r={expression === "pale" || expression === "shocked" ? 2.4 : 3.2} fill="#070B12" />
              <circle cx={14} cy={0} r={expression === "pale" || expression === "shocked" ? 6.5 : 4.5} fill="#FFFFFF" stroke="#070B12" strokeWidth={2.5} />
              <circle cx={15} cy={0} r={expression === "pale" || expression === "shocked" ? 2.4 : 3.2} fill="#070B12" />
            </>
          )}
          {/* Bushy eyebrows */}
          <path
            d={
              expression === "pale" || expression === "worried"
                ? "M -24 -10 L -6 -16 M 6 -16 L 24 -10"
                : "M -24 -13 L -6 -11 M 6 -11 L 24 -13"
            }
            stroke="#64748B"
            strokeWidth={5.5}
            strokeLinecap="round"
          />
        </g>

        {/* Mouth over beard */}
        <g transform="translate(10, 22)">
          {expression === "laughing" ? (
            <path d="M -11 -2 Q 0 12 11 -2 Z" fill="#0F172A" stroke="#070B12" strokeWidth={2.5} />
          ) : expression === "shocked" || expression === "pale" ? (
            <ellipse cx={0} cy={2} rx={7} ry={8} fill="#0F172A" />
          ) : (
            <line x1={-9} y1={2} x2={9} y2={2} stroke="#070B12" strokeWidth={3.2} strokeLinecap="round" />
          )}
        </g>
      </g>

      {/* Front Arm + Optional Coffee Mug */}
      <g transform={`translate(34, 26) rotate(${holdingMug ? -34 : 8})`}>
        <rect x={-9} y={0} width={18} height={52} rx={9} fill="#4A6356" stroke="#070B12" strokeWidth={3.5} />
        <circle cx={0} cy={52} r={9} fill={skinFill} stroke="#070B12" strokeWidth={3} />
        {holdingMug && (
          <g transform={`translate(4, ${42 + mugDropProgress * 120}) rotate(${34 + mugDropProgress * 95})`}>
            <rect x={0} y={-10} width={22} height={24} rx={4} fill="#E2E8F0" stroke="#070B12" strokeWidth={3} />
            <path d="M 22 -4 C 30 -4, 30 8, 22 8" fill="none" stroke="#070B12" strokeWidth={3} />
            {/* Tiny steam wisps when calm */}
            {mugDropProgress < 0.1 && (
              <path d="M 6 -16 Q 10 -24 6 -30 M 14 -16 Q 18 -24 14 -30" fill="none" stroke="rgba(255,255,255,0.5)" strokeWidth={2} />
            )}
          </g>
        )}
      </g>
    </g>
  );
};
