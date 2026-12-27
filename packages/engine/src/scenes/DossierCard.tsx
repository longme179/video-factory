import React from "react";
import { interpolate, spring } from "remotion";
import type { ResolvedEvent } from "@vf/schema";
import type { ThemePalette } from "../themes";
import { AbyssalLeviathanRig } from "../rigs/DeepSeaRigs";

interface DossierCardProps {
  localFrame: number;
  globalFrame: number;
  durationInFrames: number;
  fps: number;
  width: number;
  height: number;
  theme: ThemePalette;
  events: ResolvedEvent[];
  props: Record<string, unknown>;
}

/**
 * @longme179 Original Signature Specimen & Analog Field-Recorder Card:
 * Replaces generic RPG threat bars with a bespoke editorial identity:
 *  - Spinning dual-reel analog field tape deck (Nagra-inspired) + live bouncing VU meter
 *  - Tilted tactile Polaroid specimen photo pinned with masking tape & slamming crimson case stamp
 *  - Dual-channel live acoustic ribbon & archival telemetry strip
 */
export const DossierCard: React.FC<DossierCardProps> = ({
  localFrame,
  globalFrame,
  fps,
  width,
  height,
  theme,
  props,
}) => {
  const title = (props.title as string) || "18.9 HZ";
  const subtitle = (props.subtitle as string) || "THE GHOST FREQUENCY";
  const stampText = (props.meterVerdict as string) || "VERIFIED CASE";
  const footerLine1 = (props.footerLine1 as string) || "COVENTRY, UK · MEDICAL LAB 04";
  const footerLine2 = (props.footerLine2 as string) || "SILENT TO EARS · VISIBLE TO EYES";
  const portraitType = (props.portraitType as "leviathan" | "shadow-18hz" | "platform-0") || "shadow-18hz";
  const tapeLabel = (props.archiveStamp as string) || "TAPE #002 · 1980s";
  const bpm = (props.bpm as number) ?? 114;

  const t = globalFrame / fps;
  const beatDur = 60 / bpm;
  const beatPulse = Math.exp(-((t % beatDur) / beatDur) * 5.2);

  // Tactile physics: Polaroid drops softly onto desk, then crimson case stamp slams onto corner!
  const polaroidPop = spring({
    frame: localFrame,
    fps,
    config: { damping: 14, stiffness: 130 },
  });
  const deckPop = spring({
    frame: Math.max(0, localFrame - 6),
    fps,
    config: { damping: 15, stiffness: 120 },
  });
  const stampPop = spring({
    frame: Math.max(0, localFrame - 34),
    fps,
    config: { damping: 10, stiffness: 210 },
  });

  const reelAngle = t * 145;
  const vuNeedleDeg = -34 + beatPulse * 54 + Math.sin(t * 17) * 8;
  const typed1 = footerLine1.slice(
    0,
    Math.floor(interpolate(localFrame, [12, 46], [0, footerLine1.length], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }))
  );
  const typed2 = footerLine2.slice(
    0,
    Math.floor(interpolate(localFrame, [28, 68], [0, footerLine2.length], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }))
  );

  return (
    <div
      style={{
        width,
        height,
        backgroundColor: "#17131E",
        position: "relative",
        overflow: "hidden",
      }}
    >
      <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`}>
        <defs>
          <radialGradient id="deskLampWash" cx="50%" cy="32%" r="72%">
            <stop offset="0%" stopColor="#382A42" />
            <stop offset="58%" stopColor="#1D1727" />
            <stop offset="100%" stopColor="#0E0B14" />
          </radialGradient>
          <filter id="specimenGrain">
            <feTurbulence type="fractalNoise" baseFrequency="0.8" numOctaves="2" stitchTiles="stitch" />
            <feColorMatrix type="saturate" values="0" />
          </filter>
          <filter id="softDrop" x="-15%" y="-15%" width="130%" height="130%">
            <feDropShadow dx="0" dy="22" stdDeviation="20" floodColor="#040208" floodOpacity="0.65" />
          </filter>
        </defs>

        {/* Warm Editorial Desk Surface + Subtle Blueprint Mat Lines */}
        <rect width={width} height={height} fill="url(#deskLampWash)" />
        <g opacity={0.14}>
          {Array.from({ length: 24 }).map((_, i) => (
            <line key={`h${i}`} x1={0} y1={i * 80} x2={width} y2={i * 80} stroke="#E8C99B" strokeWidth={1.2} />
          ))}
          {Array.from({ length: 14 }).map((_, i) => (
            <line key={`v${i}`} x1={i * 80} y1={0} x2={i * 80} y2={height} stroke="#E8C99B" strokeWidth={1.2} />
          ))}
        </g>

        {/* ================================================================
            TOP HERO: SPINNING DUAL-REEL FIELD RECORDER DECK (Nagra-style!)
            ================================================================ */}
        <g
          transform={`translate(540, ${interpolate(deckPop, [0, 1], [140, 295])})`}
          opacity={deckPop}
          filter="url(#softDrop)"
        >
          {/* Brushed Gunmetal Recorder Chassis */}
          <rect x={-420} y={-135} width={840} height={240} rx={22} fill="#252B39" />
          <rect x={-404} y={-119} width={808} height={208} rx={14} fill="#1A1F2B" />
          {/* Warm Brushed Brass Accent Strip */}
          <rect x={-404} y={-119} width={808} height={28} rx={10} fill="#30384A" />
          <circle cx={-370} cy={-105} r={6 + beatPulse * 2} fill="#FF5C6C" />
          <text
            x={-350}
            y={-99}
            fill="#F4EBD7"
            fontFamily="JetBrains Mono, monospace"
            fontSize={16}
            fontWeight={700}
            letterSpacing={3}
          >
            FIELD RECORDER // {tapeLabel}
          </text>
          <text
            x={378}
            y={-99}
            textAnchor="end"
            fill="#F2A65A"
            fontFamily="JetBrains Mono, monospace"
            fontSize={16}
            fontWeight={700}
            letterSpacing={2}
          >
            @longme179
          </text>

          {/* Left Spinning Tape Reel */}
          <g transform="translate(-250, 2)">
            <circle r={72} fill="#0F131C" />
            <circle r={62} fill="#3A4357" />
            <g transform={`rotate(${reelAngle})`}>
              {[0, 120, 240].map((a) => (
                <path
                  key={a}
                  d="M -10 -18 L 10 -18 L 22 -52 L -22 -52 Z"
                  transform={`rotate(${a})`}
                  fill="#181D29"
                />
              ))}
              <circle r={18} fill="#C6943B" />
              <circle r={7} fill="#141822" />
            </g>
          </g>

          {/* Right Spinning Tape Reel */}
          <g transform="translate(250, 2)">
            <circle r={72} fill="#0F131C" />
            <circle r={54} fill="#3A4357" />
            <g transform={`rotate(${reelAngle * 1.12})`}>
              {[0, 120, 240].map((a) => (
                <path
                  key={a}
                  d="M -10 -18 L 10 -18 L 22 -46 L -22 -46 Z"
                  transform={`rotate(${a})`}
                  fill="#181D29"
                />
              ))}
              <circle r={18} fill="#C6943B" />
              <circle r={7} fill="#141822" />
            </g>
          </g>

          {/* Moving Magnetic Tape Thread Between Reels */}
          <line x1={-195} y1={52} x2={195} y2={52} stroke="#8F6748" strokeWidth={4} opacity={0.8} />

          {/* Center Illuminated Analog VU Meter (Bouncing Live on Beat!) */}
          <g transform="translate(0, -4)">
            <rect x={-136} y={-58} width={272} height={114} rx={10} fill="#F5E9D0" />
            <rect x={-126} y={-48} width={252} height={94} rx={6} fill="#EFE0BE" />
            {/* VU Scale Arc */}
            <path d="M -86 24 A 92 92 0 0 1 86 24" fill="none" stroke="#2D241C" strokeWidth={4} />
            <path d="M 38 -36 A 92 92 0 0 1 86 24" fill="none" stroke="#D93829" strokeWidth={7} />
            <text x={-78} y={-28} fill="#3B2F23" fontFamily="JetBrains Mono, monospace" fontSize={14} fontWeight={700} letterSpacing={2}>
              VU
            </text>
            <text x={78} y={-28} textAnchor="end" fill="#D93829" fontFamily="JetBrains Mono, monospace" fontSize={14} fontWeight={700} letterSpacing={1}>
              +3 dB
            </text>
            {/* Bouncing Needle */}
            <g transform={`translate(0, 42) rotate(${vuNeedleDeg})`}>
              <line x1={0} y1={0} x2={0} y2={-78} stroke="#D93829" strokeWidth={4.5} strokeLinecap="round" />
            </g>
            <circle cx={0} cy={42} r={10} fill="#252B39" />
          </g>
        </g>

        {/* ================================================================
            CENTER HERO: TILTED EDITORIAL POLAROID SPECIMEN + MASKING TAPE + STAMP
            ================================================================ */}
        <g
          transform={`translate(540, 895) rotate(${interpolate(polaroidPop, [0, 1], [-8, -2.2])}) scale(${0.86 + 0.14 * polaroidPop})`}
          opacity={polaroidPop}
          filter="url(#softDrop)"
        >
          {/* Warm Off-White Polaroid Card Base */}
          <rect x={-355} y={-395} width={710} height={805} rx={10} fill="#F3ECE0" />
          {/* Subtle inner paper shading */}
          <rect x={-355} y={245} width={710} height={165} rx={8} fill="#EBE2D1" />

          {/* Translucent Masking Tape Strip Holding Polaroid at Top */}
          <rect
            x={-110}
            y={-425}
            width={220}
            height={58}
            rx={3}
            transform="rotate(2.4 0 -395)"
            fill="rgba(232, 206, 152, 0.78)"
          />

          {/* Framed Specimen Photo Window */}
          <defs>
            <clipPath id="polaroidPhotoClip">
              <rect x={-315} y={-355} width={630} height={585} rx={4} />
            </clipPath>
          </defs>
          <g clipPath="url(#polaroidPhotoClip)">
            <rect
              x={-315}
              y={-355}
              width={630}
              height={585}
              fill={portraitType === "shadow-18hz" ? "#261B38" : "#07182B"}
            />
            <linearGradient id="polGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={portraitType === "shadow-18hz" ? "#211738" : "#0E2E4A"} />
              <stop offset="60%" stopColor={portraitType === "shadow-18hz" ? "#542F54" : "#081C30"} />
              <stop offset="100%" stopColor={portraitType === "shadow-18hz" ? "#C2654A" : "#030B14"} />
            </linearGradient>
            <rect x={-315} y={-355} width={630} height={585} fill="url(#polGrad)" />

            {portraitType === "platform-0" ? (
              /* Lineless Editorial Subway Car at Platform 0 (4 amber windows + eerie 5th silhouette!) */
              <g transform="translate(0, 0)">
                {/* Arched tiled tunnel ceiling */}
                <path d="M -320 -360 L 320 -360 L 320 240 L -320 240 Z" fill="#131B29" />
                <path d="M -320 -200 Q 0 -330 320 -200 L 320 -360 L -320 -360 Z" fill="#0B111C" />
                {/* Platform 0 enamel sign */}
                <rect x={-135} y={-285} width={270} height={52} rx={8} fill="#1E293B" stroke="#EAB03C" strokeWidth={3} />
                <text x={0} y={-250} textAnchor="middle" fill="#FAF5EC" fontFamily="Montserrat, sans-serif" fontSize={26} fontWeight={900} letterSpacing={5}>
                  PLATFORM 0
                </text>
                {/* Vintage Dark Subway Train Carriage */}
                <rect x={-295} y={-145} width={590} height={240} rx={16} fill="#1F3545" />
                <rect x={-295} y={25} width={590} height={22} fill="#C93B32" />
                {/* 4 Warm Lit Windows + 1 Eerie Crimson Window #5 with Silhouette */}
                {[-225, -112, 0, 112, 225].map((wx, idx) => {
                  const isFifth = idx === 4;
                  const glow = isFifth ? (Math.sin(t * 9) > -0.3 ? "#FF5C6C" : "#3A1620") : "#F5C469";
                  return (
                    <g key={wx} transform={`translate(${wx}, -62)`}>
                      <rect x={-38} y={-50} width={76} height={96} rx={10} fill={glow} opacity={isFifth ? 0.85 : 0.9} />
                      {isFifth && (
                        <g>
                          <circle cx={0} cy={-10} r={16} fill="#140C18" />
                          <path d="M -22 46 C -20 14, 20 14, 22 46 Z" fill="#140C18" />
                          <circle cx={-5} cy={-12} r={2.5} fill="#FAF5EC" />
                          <circle cx={5} cy={-12} r={2.5} fill="#FAF5EC" />
                        </g>
                      )}
                    </g>
                  );
                })}
                {/* Platform Edge & Yellow Tactile Safety Line */}
                <rect x={-320} y={108} width={640} height={140} fill="#252C38" />
                <rect x={-320} y={128} width={640} height={18} fill="#EAB03C" />
              </g>
            ) : portraitType === "shadow-18hz" ? (
              <g transform="translate(0, -35)">
                {[0, 1, 2].map((r) => (
                  <circle
                    key={r}
                    cx={0}
                    cy={-45}
                    r={80 + ((localFrame * 3.2 + r * 72) % 230)}
                    fill="none"
                    stroke="#F4C078"
                    strokeWidth={3.2}
                    opacity={Math.max(0, 0.55 - ((localFrame * 3.2 + r * 72) % 230) / 400)}
                  />
                ))}
                {/* Lineless Faceted Shadow Entity */}
                <path d="M -185 270 C -175 110, -90 68, 0 68 C 90 68, 175 110, 185 270 Z" fill="#1D172B" />
                <path d="M 0 68 C 90 68, 175 110, 185 270 L 0 270 Z" fill="#120E1D" opacity={0.65} />
                <path d="M -72 -78 L -56 -164 L 0 -184 L 56 -164 L 72 -78 L 44 48 L 0 68 L -44 48 Z" fill="#777285" />
                <path d="M 0 -184 L 56 -164 L 72 -78 L 44 48 L 0 68 Z" fill="#524D61" />
                <ellipse cx={-25} cy={-68} rx={16} ry={10} fill="#161124" />
                <ellipse cx={25} cy={-68} rx={16} ry={10} fill="#161124" />
                <circle cx={-25} cy={-68} r={4} fill="#FAF5EC" />
                <circle cx={25} cy={-68} r={4} fill="#FAF5EC" />
                <line
                  x1={-280}
                  y1={142 + Math.sin(t * 48) * 6}
                  x2={280}
                  y2={142 - Math.sin(t * 48) * 6}
                  stroke="#FCE3A6"
                  strokeWidth={4.5}
                  opacity={0.82}
                />
              </g>
            ) : (
              <AbyssalLeviathanRig frame={globalFrame} fps={fps} x={45} y={-50} scale={1.12} opacity={0.95} facing="left" />
            )}
          </g>

          {/* Polaroid Bottom Handwritten / Editorial Title Margin */}
          <text
            x={-305}
            y={308}
            fill="#1E1824"
            fontFamily="Montserrat, sans-serif"
            fontSize={title.length > 8 ? 46 : 62}
            fontWeight={900}
            letterSpacing={2}
          >
            {title}
          </text>
          <text
            x={-305}
            y={360}
            fill="#5C4E46"
            fontFamily="JetBrains Mono, monospace"
            fontSize={24}
            fontWeight={700}
            letterSpacing={3}
          >
            {subtitle.replace(/^\[|\]$/g, "").trim()}
          </text>

          {/* SLAMMING CRIMSON INK CASE STAMP ON POLAROID TOP-RIGHT MARGIN (Zero overlap!) */}
          {localFrame >= 34 && (
            <g
              transform={`translate(178, 286) rotate(-9) scale(${interpolate(stampPop, [0, 1], [1.85, 1.0])})`}
              opacity={Math.min(1, stampPop * 1.4)}
            >
              <rect x={-148} y={-30} width={296} height={60} rx={7} fill="rgba(243, 236, 224, 0.92)" stroke="#C92A2A" strokeWidth={5.5} />
              <rect x={-140} y={-22} width={280} height={44} rx={3} fill="rgba(201, 42, 42, 0.08)" stroke="#C92A2A" strokeWidth={1.8} />
              <text
                x={0}
                y={7}
                textAnchor="middle"
                fill="#C92A2A"
                fontFamily="Montserrat, sans-serif"
                fontSize={stampText.length > 16 ? 17 : 21}
                fontWeight={900}
                letterSpacing={2}
              >
                {stampText.slice(0, 22)}
              </text>
            </g>
          )}
        </g>

        {/* ================================================================
            BOTTOM LIVE ACOUSTIC WAVEFORM RIBBON + METADATA TELEMETRY
            ================================================================ */}
        <g transform="translate(540, 1410)">
          <path
            d={Array.from({ length: 76 })
              .map((_, i) => {
                const wx = -380 + i * 10;
                const amp = (12 + beatPulse * 24) * Math.sin((i / 75) * Math.PI);
                const wy = Math.sin(i * 0.55 + t * 14) * amp;
                return `${i === 0 ? "M" : "L"} ${wx} ${wy}`;
              })
              .join(" ")}
            fill="none"
            stroke={theme.accentPrimary}
            strokeWidth={4}
            strokeLinecap="round"
          />
          <text
            x={0}
            y={56}
            textAnchor="middle"
            fill="#FAF5EC"
            fontFamily="JetBrains Mono, monospace"
            fontSize={23}
            fontWeight={700}
            letterSpacing={3.5}
          >
            {typed1}
          </text>
          <text
            x={0}
            y={94}
            textAnchor="middle"
            fill={theme.accentPrimary}
            fontFamily="JetBrains Mono, monospace"
            fontSize={20}
            letterSpacing={3}
          >
            {typed2}
          </text>
        </g>

        {/* Subtle Film Grain */}
        <rect width={width} height={height} filter="url(#specimenGrain)" opacity={0.075} />
      </svg>
    </div>
  );
};
