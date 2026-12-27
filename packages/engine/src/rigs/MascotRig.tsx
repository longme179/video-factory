import React from "react";
import type { MascotExpression, MascotSkin } from "@vf/schema";

interface MascotRigProps {
  frame: number;
  fps: number;
  skin?: MascotSkin;
  expression?: MascotExpression;
  x?: number;
  y?: number;
  scale?: number;
  facing?: "right" | "left";
  walking?: boolean;
  holdingProp?: "none" | "lantern" | "sonar-tablet" | "flashlight" | "notebook";
  paleOverride?: boolean;
}

const SKIN_STYLES: Record<
  MascotSkin,
  {
    beanie: string;
    beanieRim: string;
    coat: string;
    coatShade: string;
    scarf: string;
    stripe: string;
    pants: string;
  }
> = {
  "deep-sea-researcher": {
    beanie: "#EAB308",
    beanieRim: "#CA8A04",
    coat: "#1B3B5A",
    coatShade: "#112840",
    scarf: "#D9483B",
    stripe: "#2EE6D6",
    pants: "#101B29",
  },
  "folklore-traveler": {
    beanie: "#F2B705",
    beanieRim: "#C99204",
    coat: "#264B82",
    coatShade: "#1A355E",
    scarf: "#D63A3A",
    stripe: "#3B69AD",
    pants: "#1B2230",
  },
  "arctic-expedition": {
    beanie: "#CBD5E1",
    beanieRim: "#94A3B8",
    coat: "#991B1B",
    coatShade: "#7F1D1D",
    scarf: "#F59E0B",
    stripe: "#F8FAFC",
    pants: "#1E293B",
  },
  "detective-archivist": {
    beanie: "#334155",
    beanieRim: "#1E293B",
    coat: "#475569",
    coatShade: "#334155",
    scarf: "#B45309",
    stripe: "#D4A359",
    pants: "#0F172A",
  },
  "lab-engineer": {
    beanie: "#E7A83B",
    beanieRim: "#C78620",
    coat: "#325874",
    coatShade: "#223E54",
    scarf: "#C93B32",
    stripe: "#E7A83B",
    pants: "#1D2432",
  },
};

export const MascotRig: React.FC<MascotRigProps> = ({
  frame,
  fps,
  skin = "deep-sea-researcher",
  expression = "neutral",
  x = 0,
  y = 0,
  scale = 1,
  facing = "right",
  walking = false,
  holdingProp = "none",
  paleOverride = false,
}) => {
  const s = SKIN_STYLES[skin] || SKIN_STYLES["deep-sea-researcher"];
  const t = frame / fps;

  // Deterministic subtle breathing & walk bob
  const breathe = Math.sin(t * 2.4) * 2.2;
  const walkPhase = walking ? Math.sin(t * 9.5) : 0;
  const walkBob = walking ? Math.abs(Math.sin(t * 9.5)) * -7 : 0;
  const headTilt =
    expression === "curious"
      ? 5
      : expression === "worried" || expression === "pale"
      ? -4 + Math.sin(t * 6) * 0.8
      : Math.sin(t * 1.4) * 1.5;

  // Natural blink every ~3.4 seconds
  const blinkCycle = t % 3.4;
  const isBlinking = expression !== "asleep" && expression !== "shocked" && blinkCycle > 3.26;
  const headFill = paleOverride || expression === "pale" ? "#E2EBF2" : "#F6F1E9";
  const flip = facing === "left" ? -1 : 1;

  const leftLegAngle = walkPhase * 22;
  const rightLegAngle = -walkPhase * 22;
  const leftArmAngle = walking ? -walkPhase * 18 : holdingProp !== "none" ? -28 : 6;
  const rightArmAngle = walking ? walkPhase * 18 : -6;

  return (
    <g transform={`translate(${x}, ${y + walkBob}) scale(${scale * flip}, ${scale})`}>
      {/* Soft ground shadow */}
      <ellipse cx={0} cy={146} rx={44} ry={10} fill="rgba(0,0,0,0.42)" />

      {/* Back Leg */}
      <g transform={`translate(-14, 92) rotate(${rightLegAngle})`}>
        <rect x={-9} y={0} width={18} height={46} rx={8} fill={s.pants} stroke="#070B12" strokeWidth={3.5} />
        <rect x={-10} y={38} width={26} height={13} rx={6} fill="#0D131D" stroke="#070B12" strokeWidth={3} />
      </g>

      {/* Front Leg */}
      <g transform={`translate(14, 92) rotate(${leftLegAngle})`}>
        <rect x={-9} y={0} width={18} height={46} rx={8} fill={s.pants} stroke="#070B12" strokeWidth={3.5} />
        <rect x={-10} y={38} width={26} height={13} rx={6} fill="#141C29" stroke="#070B12" strokeWidth={3} />
      </g>

      {/* Back Arm */}
      <g transform={`translate(-34, 24) rotate(${rightArmAngle})`}>
        <rect x={-9} y={0} width={18} height={54} rx={9} fill={s.coatShade} stroke="#070B12" strokeWidth={3.5} />
        <circle cx={0} cy={54} r={9} fill={headFill} stroke="#070B12" strokeWidth={3} />
      </g>

      {/* Torso / Coat */}
      <g transform={`translate(0, ${breathe * 0.5})`}>
        <path
          d="M -38 14 C -38 4, 38 4, 38 14 L 42 96 C 42 104, -42 104, -42 96 Z"
          fill={s.coat}
          stroke="#070B12"
          strokeWidth={4}
        />
        {/* Coat side shadow */}
        <path
          d="M -38 14 L -16 14 L -18 100 L -42 96 Z"
          fill={s.coatShade}
          opacity={0.75}
        />
        {/* Reflective theme stripe & center zipper */}
        <rect x={-39} y={62} width={78} height={9} fill={s.stripe} opacity={0.85} />
        <line x1={4} y1={14} x2={4} y2={100} stroke="#070B12" strokeWidth={3} />
        {/* Chest pocket */}
        <rect x={14} y={32} width={16} height={14} rx={3} fill={s.coatShade} stroke="#070B12" strokeWidth={2.2} />
      </g>

      {/* Scarf / Collar */}
      <g transform={`translate(0, ${breathe * 0.6})`}>
        <rect x={-34} y={2} width={68} height={18} rx={9} fill={s.scarf} stroke="#070B12" strokeWidth={3.5} />
        <path
          d="M 14 16 L 34 42 L 20 48 L 4 18 Z"
          fill={s.scarf}
          stroke="#070B12"
          strokeWidth={3.2}
        />
      </g>

      {/* Head Assembly */}
      <g transform={`translate(0, ${-34 + breathe}) rotate(${headTilt})`}>
        {/* Round iconic DreadLore-inspired head */}
        <circle cx={0} cy={0} r={44} fill={headFill} stroke="#070B12" strokeWidth={4} />
        {/* Subtle shading crescent on left */}
        <path d="M -26 -35 A 44 44 0 0 0 -26 35 A 36 44 0 0 1 -26 -35 Z" fill="rgba(14,24,42,0.09)" />

        {/* Beanie / Hat */}
        <path
          d="M -44 -10 C -44 -48, 44 -48, 44 -10 Z"
          fill={s.beanie}
          stroke="#070B12"
          strokeWidth={4}
        />
        <rect x={-46} y={-18} width={92} height={16} rx={7} fill={s.beanieRim} stroke="#070B12" strokeWidth={3.8} />
        {/* Beanie knit lines */}
        <line x1={-22} y1={-17} x2={-22} y2={-3} stroke="#070B12" strokeWidth={2} opacity={0.45} />
        <line x1={0} y1={-17} x2={0} y2={-3} stroke="#070B12" strokeWidth={2} opacity={0.45} />
        <line x1={22} y1={-17} x2={22} y2={-3} stroke="#070B12" strokeWidth={2} opacity={0.45} />
        {/* Pom-pom */}
        <circle cx={0} cy={-48} r={10} fill={s.beanie} stroke="#070B12" strokeWidth={3.5} />

        {/* Signature Round Glasses */}
        <g transform="translate(8, 2)">
          <line x1={-3} y1={0} x2={3} y2={0} stroke="#070B12" strokeWidth={3.5} />
          <line x1={-32} y1={-2} x2={-49} y2={-4} stroke="#070B12" strokeWidth={3.2} />
          {/* Left lens */}
          <circle cx={-16} cy={0} r={14} fill="rgba(255,255,255,0.65)" stroke="#070B12" strokeWidth={3.8} />
          {/* Right lens */}
          <circle cx={16} cy={0} r={14} fill="rgba(255,255,255,0.65)" stroke="#070B12" strokeWidth={3.8} />

          {/* Eyes */}
          {expression === "asleep" || isBlinking ? (
            <>
              <path d="M -22 1 Q -16 6 -10 1" fill="none" stroke="#070B12" strokeWidth={3.2} strokeLinecap="round" />
              <path d="M 10 1 Q 16 6 22 1" fill="none" stroke="#070B12" strokeWidth={3.2} strokeLinecap="round" />
            </>
          ) : (
            <>
              <circle
                cx={-13}
                cy={0}
                r={expression === "shocked" ? 3.2 : 4.2}
                fill="#070B12"
              />
              <circle
                cx={19}
                cy={0}
                r={expression === "shocked" ? 3.2 : 4.2}
                fill="#070B12"
              />
              {/* Tiny eye glint */}
              <circle cx={-11.5} cy={-1.5} r={1.3} fill="#FFFFFF" />
              <circle cx={20.5} cy={-1.5} r={1.3} fill="#FFFFFF" />
            </>
          )}

          {/* Eyebrows for strong readability */}
          {expression === "worried" || expression === "pale" ? (
            <>
              <path d="M -25 -14 L -9 -18" stroke="#070B12" strokeWidth={3} strokeLinecap="round" />
              <path d="M 9 -18 L 25 -14" stroke="#070B12" strokeWidth={3} strokeLinecap="round" />
            </>
          ) : expression === "determined" ? (
            <>
              <path d="M -25 -17 L -8 -13" stroke="#070B12" strokeWidth={3.2} strokeLinecap="round" />
              <path d="M 8 -13 L 25 -17" stroke="#070B12" strokeWidth={3.2} strokeLinecap="round" />
            </>
          ) : null}
        </g>

        {/* Mouth expressions */}
        <g transform="translate(8, 25)">
          {expression === "shocked" ? (
            <ellipse cx={0} cy={1} rx={7} ry={9.5} fill="#0F172A" stroke="#070B12" strokeWidth={2.5} />
          ) : expression === "worried" || expression === "pale" ? (
            <path d="M -9 4 Q 0 -3 9 4" fill="none" stroke="#070B12" strokeWidth={3.2} strokeLinecap="round" />
          ) : expression === "curious" ? (
            <circle cx={2} cy={1} r={4.2} fill="#070B12" />
          ) : expression === "determined" ? (
            <line x1={-9} y1={1} x2={9} y2={1} stroke="#070B12" strokeWidth={3.4} strokeLinecap="round" />
          ) : (
            <path d="M -8 0 Q 0 5 8 0" fill="none" stroke="#070B12" strokeWidth={3.2} strokeLinecap="round" />
          )}
        </g>
      </g>

      {/* Front Arm + Held Prop */}
      <g transform={`translate(34, 24) rotate(${leftArmAngle})`}>
        <rect x={-9} y={0} width={18} height={54} rx={9} fill={s.coat} stroke="#070B12" strokeWidth={3.5} />
        <circle cx={0} cy={54} r={9} fill={headFill} stroke="#070B12" strokeWidth={3} />

        {holdingProp === "sonar-tablet" && (
          <g transform="translate(6, 42) rotate(22)">
            <rect x={0} y={-14} width={34} height={26} rx={4} fill="#0B192C" stroke="#070B12" strokeWidth={3} />
            <rect x={4} y={-10} width={26} height={18} rx={2} fill="#0F354C" />
            <path
              d={`M 6 -1 L 12 -1 L 15 ${-7 + Math.sin(t * 14) * 3} L 19 4 L 22 -1 L 28 -1`}
              fill="none"
              stroke="#2EE6D6"
              strokeWidth={2.2}
            />
          </g>
        )}

        {holdingProp === "lantern" && (
          <g transform="translate(2, 56) rotate(28)">
            <circle cx={0} cy={16} r={28} fill="rgba(244, 184, 96, 0.28)" />
            <rect x={-9} y={4} width={18} height={22} rx={3} fill="#FDE68A" stroke="#070B12" strokeWidth={3} />
            <rect x={-11} y={0} width={22} height={6} rx={2} fill="#334155" stroke="#070B12" strokeWidth={2.5} />
            <rect x={-11} y={24} width={22} height={6} rx={2} fill="#334155" stroke="#070B12" strokeWidth={2.5} />
          </g>
        )}

        {holdingProp === "flashlight" && (
          <g transform="translate(4, 48) rotate(20)">
            <polygon points="24,-4 190,-52 190,46 24,6" fill="rgba(46, 230, 214, 0.22)" />
            <rect x={-4} y={-5} width={28} height={12} rx={3} fill="#334155" stroke="#070B12" strokeWidth={2.8} />
            <rect x={20} y={-7} width={7} height={16} rx={2} fill="#E2E8F0" stroke="#070B12" strokeWidth={2.5} />
          </g>
        )}
      </g>
    </g>
  );
};
