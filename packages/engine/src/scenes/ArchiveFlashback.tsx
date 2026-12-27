import React from "react";
import { interpolate } from "remotion";
import type { ThemePalette } from "../themes";

interface FlashbackBeat {
  id: string;
  visual: "hydrophone-network" | "scale-comparison" | "spectrogram" | "icequake-fracture";
  title?: string;
  caption?: string;
  localStartFrame?: number;
}

interface ArchiveFlashbackProps {
  localFrame: number;
  globalFrame: number;
  durationInFrames: number;
  fps: number;
  width: number;
  height: number;
  theme: ThemePalette;
  props: Record<string, unknown>;
}

/**
 * Modular Archive / Shadow-Puppet Lore Stage (homage to El Silbón's 00:30-01:12 parchment scroll).
 * Reskins cleanly via style ("sonar-blueprint" | "parchment" | "newsprint") and animates
 * sequenced silhouette/diagram beats driven by WhisperX trigger words.
 */
export const ArchiveFlashback: React.FC<ArchiveFlashbackProps> = ({
  localFrame,
  globalFrame,
  durationInFrames,
  fps,
  width,
  height,
  theme,
  props,
}) => {
  const style = (props.style as "sonar-blueprint" | "parchment" | "newsprint") || "sonar-blueprint";
  const headerTag = (props.headerTag as string) || "DECLASSIFIED ARCHIVE // SOSUS";
  const beats = (props.beats as FlashbackBeat[]) || [
    { id: "b1", visual: "hydrophone-network", title: "COLD WAR LISTENING GRID", localStartFrame: 0 },
  ];

  // Pick currently active beat based on resolved localStartFrame
  let activeBeat = beats[0];
  let beatLocalFrame = localFrame;
  for (let i = 0; i < beats.length; i++) {
    const startF = beats[i].localStartFrame ?? Math.floor((i * durationInFrames) / beats.length);
    if (localFrame >= startF) {
      activeBeat = beats[i];
      beatLocalFrame = localFrame - startF;
    }
  }

  const isBlueprint = style === "sonar-blueprint";
  const frameBg = isBlueprint ? "#071B2C" : theme.archiveBg;
  const ink = isBlueprint ? "#D7F7F3" : theme.archiveInk;
  const accent = isBlueprint ? "#FF5266" : theme.archiveAccent;
  const secondary = isBlueprint ? "#2EE6D6" : "#B45309";
  const t = globalFrame / fps;

  const beatFade = interpolate(beatLocalFrame, [0, 14], [0, 1], { extrapolateRight: "clamp" });

  return (
    <div
      style={{
        width,
        height,
        backgroundColor: "#04070D",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        position: "relative",
      }}
    >
      {/* Outer Staged Frame (Pinned Blueprint Plate / Parchment Scroll) */}
      <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`}>
        {/* Dark studio backdrop lines */}
        <line x1={74} y1={0} x2={74} y2={height} stroke="rgba(255,255,255,0.06)" strokeWidth={2} />
        <line x1={width - 74} y1={0} x2={width - 74} y2={height} stroke="rgba(255,255,255,0.06)" strokeWidth={2} />

        {/* Corner anchor cables/ropes */}
        <line x1={30} y1={170} x2={108} y2={235} stroke={secondary} strokeWidth={4} opacity={0.5} />
        <line x1={width - 30} y1={170} x2={width - 108} y2={235} stroke={secondary} strokeWidth={4} opacity={0.5} />
        <line x1={30} y1={1480} x2={108} y2={1415} stroke={secondary} strokeWidth={4} opacity={0.5} />
        <line x1={width - 30} y1={1480} x2={width - 108} y2={1415} stroke={secondary} strokeWidth={4} opacity={0.5} />

        {/* Main Archive Plate */}
        <rect
          x={82}
          y={210}
          width={width - 164}
          height={1220}
          rx={18}
          fill={frameBg}
          stroke={secondary}
          strokeWidth={4}
        />

        {/* Blueprint grid inside plate */}
        {isBlueprint && (
          <g opacity={0.18}>
            {Array.from({ length: 16 }).map((_, i) => (
              <line key={`h-${i}`} x1={82} y1={210 + i * 76} x2={width - 82} y2={210 + i * 76} stroke={secondary} strokeWidth={1.2} />
            ))}
            {Array.from({ length: 12 }).map((_, i) => (
              <line key={`v-${i}`} x1={82 + i * 76} y1={210} x2={82 + i * 76} y2={1430} stroke={secondary} strokeWidth={1.2} />
            ))}
          </g>
        )}

        {/* Corner Bolts */}
        {[
          [110, 238],
          [width - 110, 238],
          [110, 1402],
          [width - 110, 1402],
        ].map(([bx, by], i) => (
          <circle key={i} cx={bx} cy={by} r={9} fill="#04070D" stroke={secondary} strokeWidth={3} />
        ))}

        {/* Plate Header Tag */}
        <text
          x={width / 2}
          y={276}
          textAnchor="middle"
          fill={secondary}
          fontFamily="JetBrains Mono, monospace"
          fontSize={22}
          fontWeight={700}
          letterSpacing={4}
        >
          {headerTag}
        </text>
        <line x1={140} y1={298} x2={width - 140} y2={298} stroke={secondary} strokeWidth={2} opacity={0.35} />

        {/* Beat Sub-title */}
        {activeBeat.title && (
          <text
            x={width / 2}
            y={356}
            textAnchor="middle"
            fill={ink}
            fontFamily="Montserrat, sans-serif"
            fontSize={36}
            fontWeight={800}
            letterSpacing={2}
            opacity={beatFade}
          >
            {activeBeat.title}
          </text>
        )}

        {/* === BEAT VISUAL 1: COLD WAR SOSUS HYDROPHONE NETWORK === */}
        {activeBeat.visual === "hydrophone-network" && (
          <g opacity={beatFade}>
            {/* Ocean floor contour */}
            <path d="M 110 1180 Q 320 1120 540 1170 T 970 1135 L 970 1320 L 110 1320 Z" fill="rgba(0,0,0,0.35)" />
            {/* 3 Anchored Seafloor Hydrophone Listening Towers */}
            {[240, 540, 840].map((hx, idx) => {
              const pulse = (t * 0.9 + idx * 0.25) % 1;
              return (
                <g key={hx} transform={`translate(${hx}, 1090)`}>
                  <line x1={0} y1={65} x2={0} y2={-90} stroke={ink} strokeWidth={5} />
                  <circle cx={0} cy={-95} r={22} fill="#09243A" stroke={secondary} strokeWidth={4} />
                  <circle cx={0} cy={-95} r={24 + pulse * 140} fill="none" stroke={secondary} strokeWidth={2.5} opacity={(1 - pulse) * 0.75} />
                  <text x={0} y={95} textAnchor="middle" fill={secondary} fontSize={18} fontFamily="JetBrains Mono, monospace">
                    NODE 0{idx + 1}
                  </text>
                </g>
              );
            })}
            {/* Incoming Colossal Red Acoustic Wavefront Sweeping Across */}
            <g>
              {[0, 1, 2].map((w) => {
                const wx = interpolate((beatLocalFrame + w * 40) % 160, [0, 160], [130, 950]);
                return (
                  <path
                    key={w}
                    d={`M ${wx} 460 Q ${wx + 65} 720 ${wx} 980`}
                    fill="none"
                    stroke={accent}
                    strokeWidth={7 - w * 1.5}
                    opacity={0.78 - w * 0.2}
                  />
                );
              })}
              {/* Cold War Soviet submarine silhouette above */}
              <g transform={`translate(${interpolate(beatLocalFrame, [0, 180], [260, 760], { extrapolateRight: "clamp" })}, 560)`}>
                <path
                  d="M -110 0 C -95 -24, 75 -24, 110 0 C 75 24, -95 24, -110 0 Z"
                  fill={ink}
                  opacity={0.85}
                />
                <rect x={-18} y={-44} width={38} height={26} rx={4} fill={ink} opacity={0.85} />
                <text x={0} y={54} textAnchor="middle" fill={ink} fontSize={18} fontFamily="JetBrains Mono, monospace" opacity={0.7}>
                  BUILT TO HUNT SUBMARINES
                </text>
              </g>
            </g>
          </g>
        )}

        {/* === BEAT VISUAL 2: ICONIC SILHOUETTE SCALE COMPARISON === */}
        {activeBeat.visual === "scale-comparison" && (
          <g opacity={beatFade}>
            {/* Row 1: Human Diver (1.8m) */}
            <g transform="translate(170, 500)">
              <text x={0} y={-18} fill={secondary} fontSize={20} fontFamily="JetBrains Mono, monospace">
                01 // HUMAN DIVER — 1.8 METERS
              </text>
              <line x1={0} y1={24} x2={46} y2={24} stroke={ink} strokeWidth={6} strokeLinecap="round" />
              <circle cx={52} cy={24} r={7} fill={ink} />
            </g>

            {/* Row 2: Blue Whale (30m — Loudest known animal) */}
            <g transform="translate(170, 690)">
              <text x={0} y={-24} fill={secondary} fontSize={20} fontFamily="JetBrains Mono, monospace">
                02 // BLUE WHALE — 30 METERS (188 dB)
              </text>
              <path
                d="M 0 32 C 65 -14, 240 -16, 360 14 L 415 -14 L 400 22 L 420 50 L 355 36 C 240 60, 65 56, 0 32 Z"
                fill={ink}
                opacity={0.9}
              />
            </g>

            {/* Row 3: Hypothetical Bloop Source (Glowing Crimson Colossal Silhouette) */}
            <g
              transform="translate(150, 960)"
              opacity={interpolate(beatLocalFrame, [24, 52], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })}
            >
              <text x={20} y={-50} fill={accent} fontSize={22} fontWeight={700} fontFamily="JetBrains Mono, monospace">
                03 // IF BIOLOGICAL — 100+ METERS ???
              </text>
              <path
                d="M 0 65 C 120 -45, 450 -52, 690 25 L 775 -38 L 745 48 L 780 120 L 680 86 C 450 140, 120 132, 0 65 Z"
                fill={accent}
                opacity={0.28 + 0.12 * Math.sin(t * 4)}
                stroke={accent}
                strokeWidth={4}
              />
              <text
                x={370}
                y={68}
                textAnchor="middle"
                fill={accent}
                fontSize={72}
                fontWeight={900}
                fontFamily="Montserrat, sans-serif"
              >
                ? ? ?
              </text>
            </g>
          </g>
        )}

        {/* === BEAT VISUAL 3: NOAA 1997 SPECTROGRAM & FREQUENCY CURVE === */}
        {activeBeat.visual === "spectrogram" && (
          <g opacity={beatFade}>
            <rect x={145} y={440} width={790} height={580} rx={8} fill="#030C16" stroke={secondary} strokeWidth={2.5} />
            {/* Frequency Axis */}
            {[100, 75, 50, 25].map((hz, i) => (
              <g key={hz}>
                <line x1={145} y1={500 + i * 125} x2={935} y2={500 + i * 125} stroke={secondary} opacity={0.18} strokeDasharray="6 6" />
                <text x={162} y={492 + i * 125} fill={secondary} fontSize={18} fontFamily="JetBrains Mono, monospace">
                  {hz} Hz
                </text>
              </g>
            ))}
            {/* Animated Rising Bloop Spectrogram Curve */}
            <path
              d="M 220 920 C 340 905, 460 855, 560 720 C 640 610, 710 520, 810 495 C 855 485, 885 520, 900 590"
              fill="none"
              stroke={accent}
              strokeWidth={14}
              strokeLinecap="round"
              strokeDasharray="1200"
              strokeDashoffset={interpolate(beatLocalFrame, [0, 95], [1200, 0], { extrapolateRight: "clamp" })}
            />
            <path
              d="M 220 920 C 340 905, 460 855, 560 720 C 640 610, 710 520, 810 495 C 855 485, 885 520, 900 590"
              fill="none"
              stroke="#FFD0D6"
              strokeWidth={4}
              strokeLinecap="round"
              strokeDasharray="1200"
              strokeDashoffset={interpolate(beatLocalFrame, [0, 95], [1200, 0], { extrapolateRight: "clamp" })}
            />
            {/* Live Peak Counter */}
            <text x={540} y={1120} textAnchor="middle" fill={accent} fontFamily="JetBrains Mono, monospace" fontSize={36} fontWeight={700}>
              PEAK: {Math.round(interpolate(beatLocalFrame, [0, 90], [38, 215], { extrapolateRight: "clamp" }))} dB · DURATION: 60s
            </text>
            <text x={540} y={1175} textAnchor="middle" fill={ink} fontFamily="JetBrains Mono, monospace" fontSize={22} opacity={0.78}>
              ORGANIC FREQUENCY RISE · NOT A MACHINE
            </text>
          </g>
        )}

        {/* === BEAT VISUAL 4: ANTARCTIC ICEQUAKE FRACTURE === */}
        {activeBeat.visual === "icequake-fracture" && (
          <g opacity={beatFade}>
            {/* Massive Glacial Ice Shelf splitting apart */}
            {(() => {
              const split = interpolate(beatLocalFrame, [15, 75], [0, 56], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
              });
              return (
                <g>
                  {/* Left Shelf */}
                  <polygon
                    points={`140,680 510,640 480,820 520,990 140,990`}
                    fill="#B9E3F5"
                    opacity={0.85}
                    stroke={secondary}
                    strokeWidth={3}
                  />
                  {/* Right Calving Block sliding down */}
                  <g transform={`translate(${split}, ${split * 0.7}) rotate(${split * 0.14}, 680, 820)`}>
                    <polygon
                      points="522,640 930,670 930,990 532,990 492,820"
                      fill="#7CC3E0"
                      opacity={0.9}
                      stroke={secondary}
                      strokeWidth={3}
                    />
                  </g>
                  {/* Glowing Fracture Lightning Line */}
                  <polyline
                    points="512,635 482,760 526,860 500,995"
                    fill="none"
                    stroke={accent}
                    strokeWidth={6}
                    opacity={0.85}
                  />
                  {/* Water line */}
                  <rect x={140} y={960} width={800} height={240} fill="rgba(4, 24, 42, 0.72)" />
                  <text x={540} y={1120} textAnchor="middle" fill={ink} fontFamily="JetBrains Mono, monospace" fontSize={26} fontWeight={700}>
                    OFFICIAL NOAA CONCLUSION (2005):
                  </text>
                  <text x={540} y={1168} textAnchor="middle" fill={secondary} fontFamily="JetBrains Mono, monospace" fontSize={24}>
                    ANTARCTIC CRYOSEISM (ICEQUAKE)
                  </text>
                </g>
              );
            })()}
          </g>
        )}
      </svg>
    </div>
  );
};
