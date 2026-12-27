import React from "react";
import { interpolate, spring } from "remotion";
import type { MascotExpression, ResolvedEvent } from "@vf/schema";
import type { ThemePalette } from "../themes";

interface SubwayPlatformProps {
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
 * Lineless Night-Shift Station Attendant Mascot (@longme179 brand avatar in vintage conductor cap & lanyard).
 */
const StationMascot: React.FC<{
  t: number;
  x: number;
  y: number;
  scale?: number;
  facing?: "right" | "left";
  expression?: MascotExpression;
  eerieReflection?: boolean;
}> = ({ t, x, y, scale = 1, facing = "right", expression = "curious", eerieReflection = false }) => {
  const breathe = Math.sin(t * 2.4) * 2.0;
  const flip = facing === "left" ? -1 : 1;
  const blink = !eerieReflection && expression !== "shocked" && t % 3.8 > 3.68;
  const skin = eerieReflection ? "#CED7E6" : "#F5E9D8";
  const skinShade = eerieReflection ? "#9BA8BF" : "#E0CDB4";

  return (
    <g transform={`translate(${x}, ${y}) scale(${scale * flip}, ${scale})`}>
      <ellipse cx={0} cy={156} rx={52} ry={12} fill="rgba(6, 8, 16, 0.42)" />
      {/* Legs */}
      <rect x={-22} y={96} width={18} height={50} rx={8} fill="#141C2B" />
      <rect x={6} y={96} width={18} height={50} rx={8} fill="#1B2538" />
      <rect x={-24} y={138} width={28} height={14} rx={7} fill="#0D121C" />
      <rect x={6} y={138} width={28} height={14} rx={7} fill="#111826" />

      {/* Navy Station Uniform Jacket (Lineless Tonal Planes) */}
      <g transform={`translate(0, ${breathe * 0.4})`}>
        <path d="M -42 16 C -42 4, 42 4, 42 16 L 46 104 C 46 110, -46 110, -46 104 Z" fill="#1F3652" />
        <path d="M -42 16 L -8 16 L -12 108 L -46 104 Z" fill="#15263B" />
        {/* Warm yellow transit stripe & brass buttons */}
        <rect x={-43} y={76} width={86} height={8} fill="#EAB03C" opacity={0.9} />
        <circle cx={8} cy={36} r={3.5} fill="#EAB03C" />
        <circle cx={8} cy={56} r={3.5} fill="#EAB03C" />
        {/* Red Scarf / Transit Lanyard */}
        <rect x={-35} y={4} width={70} height={16} rx={8} fill="#C83E32" />
        <path d="M 10 16 L 30 46 L 17 51 L 2 18 Z" fill="#C83E32" />
      </g>

      {/* Head + Signature Round Glasses + Vintage Transit Conductor Cap */}
      <g transform={`translate(0, ${-34 + breathe})`}>
        <circle cx={0} cy={0} r={45} fill={skin} />
        <path d="M -22 -39 A 45 45 0 0 0 -22 39 A 34 45 0 0 1 -22 -39 Z" fill={skinShade} />

        {/* Vintage Navy Conductor Cap + Gold Emblem */}
        <path d="M -48 -14 L -38 -48 C -15 -56, 15 -56, 38 -48 L 48 -14 Z" fill="#182B42" />
        <rect x={-46} y={-20} width={92} height={10} rx={4} fill="#EAB03C" />
        <path d="M -38 -12 L 54 -10 L 48 -2 L -38 -4 Z" fill="#0D1624" />
        <circle cx={4} cy={-34} r={7} fill="#F4C96B" />

        {/* Signature Round Glasses */}
        <g transform="translate(8, 2)">
          <line x1={-4} y1={0} x2={4} y2={0} stroke="#1B1926" strokeWidth={3} />
          <circle cx={-16} cy={0} r={14} fill="rgba(255,255,255,0.28)" stroke="#1B1926" strokeWidth={3.2} />
          <circle cx={16} cy={0} r={14} fill="rgba(255,255,255,0.28)" stroke="#1B1926" strokeWidth={3.2} />
          {blink ? (
            <>
              <path d="M -21 1 Q -16 5 -11 1" fill="none" stroke="#1B1926" strokeWidth={2.8} strokeLinecap="round" />
              <path d="M 11 1 Q 16 5 21 1" fill="none" stroke="#1B1926" strokeWidth={2.8} strokeLinecap="round" />
            </>
          ) : (
            <>
              <circle cx={-13} cy={0} r={eerieReflection ? 2.5 : expression === "shocked" ? 3 : 4} fill="#14121F" />
              <circle cx={19} cy={0} r={eerieReflection ? 2.5 : expression === "shocked" ? 3 : 4} fill="#14121F" />
            </>
          )}
        </g>

        {/* Mouth */}
        <g transform="translate(8, 24)">
          {eerieReflection ? (
            /* Uncanny wide calm smile on the reflection inside the train! */
            <path d="M -13 -2 Q 0 11 13 -2" fill="none" stroke="#14121F" strokeWidth={3.4} strokeLinecap="round" />
          ) : expression === "shocked" ? (
            <ellipse cx={0} cy={1} rx={6.5} ry={8.5} fill="#14121F" />
          ) : expression === "worried" || expression === "pale" ? (
            <path d="M -8 4 Q 0 -3 8 4" fill="none" stroke="#14121F" strokeWidth={3} strokeLinecap="round" />
          ) : (
            <path d="M -7 0 Q 0 4 7 0" fill="none" stroke="#14121F" strokeWidth={3} strokeLinecap="round" />
          )}
        </g>
      </g>
    </g>
  );
};

/**
 * Lineless Editorial Underground Subway Engine for Episode #3 ("Night Shift at Platform 0"):
 *  - clock-platform-hook: Vaulted tiled station, flickering warm fluorescent, split-flap clock 03:16 -> 03:17, distant train headlights
 *  - clipboard-rules: Viral Rules-Horror wooden clipboard spotlighting Rule 1, Rule 2, Rule 3 sequentially
 *  - train-window-count: Dark vintage train glides in -> windows light up 1-2-3-4 -> eerie crimson 5th window flickers on!
 *  - watch-glass-tap: Split ECU: foggy train window rippling on TAP-TAP-TAP + brass wristwatch frozen at 03:17
 *  - broken-chime-bars: @bitwonder 4-Note Station Chime visual bars -> Note 4 shatters into RED SIGNAL LOST on dead silence!
 *  - reflection-rule4-reveal: Dark mirrored carriage glass reveals the Mascot's OWN smiling reflection holding "RULE 4: DO NOT LET HIM OUT."
 */
export const SubwayPlatform: React.FC<SubwayPlatformProps> = ({
  localFrame,
  globalFrame,
  durationInFrames,
  fps,
  width,
  height,
  props,
}) => {
  const mode = (props.mode as string) || "clock-platform-hook";
  const bpm = (props.bpm as number) ?? 116;
  const t = globalFrame / fps;
  const p = localFrame / Math.max(1, durationInFrames);
  const beatDur = 60 / bpm;
  const beatPulse = Math.exp(-((t % beatDur) / beatDur) * 5.0);
  const zoom = interpolate(p, [0, 1], [(props.zoomFrom as number) ?? 1.0, (props.zoomTo as number) ?? 1.06]);

  const Grain = () => (
    <svg width={width} height={height} style={{ position: "absolute", inset: 0, pointerEvents: "none", opacity: 0.065 }}>
      <filter id={`subGrain-${mode}`}>
        <feTurbulence type="fractalNoise" baseFrequency="0.82" numOctaves="2" stitchTiles="stitch" />
        <feColorMatrix type="saturate" values="0" />
      </filter>
      <rect width={width} height={height} filter={`url(#subGrain-${mode})`} />
    </svg>
  );

  // =========================================================================
  // 1. PLATFORM 0 HOOK: VAULTED SUBWAY + SPLIT-FLAP CLOCK 03:16 -> 03:17
  // =========================================================================
  if (mode === "clock-platform-hook") {
    const flipped = localFrame >= 36;
    const flicker = Math.sin(t * 27) > -0.82 ? 1 : 0.45;
    return (
      <div style={{ width, height, backgroundColor: "#0D131E", position: "relative", overflow: "hidden" }}>
        <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{ transform: `scale(${zoom})`, transformOrigin: "50% 50%" }}>
          {/* Vaulted Underground Station Ceiling & Cream/Teal Tile Walls */}
          <rect width={width} height={height} fill="#141C2B" />
          <path d="M 0 0 L 1080 0 L 1080 340 Q 540 210 0 340 Z" fill="#0B101A" />
          {/* Subway Brick/Tile Courses */}
          <rect x={0} y={340} width={width} height={640} fill="#213242" />
          {[420, 500, 580, 660, 740, 820, 900].map((ty) => (
            <line key={ty} x1={0} y1={ty} x2={width} y2={ty} stroke="rgba(255,255,255,0.05)" strokeWidth={2} />
          ))}
          {/* Green-Teal Subway Trim Band */}
          <rect x={0} y={560} width={width} height={42} fill="#2A5863" />

          {/* Hanging Flickering Warm Fluorescent Light + Cone */}
          <g opacity={flicker}>
            <rect x={310} y={248} width={460} height={20} rx={8} fill="#F9E5B4" />
            <polygon points="310,268 770,268 980,1450 100,1450" fill="#F9E5B4" opacity={0.11} />
          </g>

          {/* Enamel Station Sign: PLATFORM 0 */}
          <g transform="translate(540, 445)">
            <rect x={-230} y={-50} width={460} height={100} rx={14} fill="#111926" stroke="#EAB03C" strokeWidth={5} />
            <text x={0} y={14} textAnchor="middle" fill="#FAF5EC" fontFamily="Montserrat, sans-serif" fontSize={48} fontWeight={900} letterSpacing={8}>
              PLATFORM 0
            </text>
          </g>

          {/* Hanging Vintage Split-Flap Station Clock (Flips 03:16 -> 03:17!) */}
          <g transform="translate(540, 665)">
            <rect x={-175} y={-68} width={350} height={136} rx={16} fill="#0B0F17" stroke="#364359" strokeWidth={5} />
            <line x1={-165} y1={0} x2={165} y2={0} stroke="#04070C" strokeWidth={6} />
            <text
              x={0}
              y={26}
              textAnchor="middle"
              fill={flipped ? "#FF5C6C" : "#F5E9D0"}
              fontFamily="JetBrains Mono, monospace"
              fontSize={74}
              fontWeight={700}
              letterSpacing={6}
            >
              {flipped ? "03:17" : "03:16"}
            </text>
          </g>

          {/* Dark Tunnel Arch & Distant Twin Train Headlights on the Left */}
          <g transform="translate(0, 980)">
            <rect x={0} y={0} width={width} height={220} fill="#080C14" />
            {/* Glowing distant headlights */}
            <circle cx={190} cy={115} r={14 + beatPulse * 6} fill="#FDE68A" opacity={0.75} />
            <circle cx={245} cy={115} r={14 + beatPulse * 6} fill="#FDE68A" opacity={0.75} />
            <circle cx={218} cy={115} r={95 + beatPulse * 35} fill="rgba(253, 230, 138, 0.14)" />
          </g>

          {/* Concrete Platform + Iconic Yellow Tactile Safety Line */}
          <rect x={0} y={1185} width={width} height={735} fill="#242C3A" />
          <rect x={0} y={1185} width={width} height={24} fill="#364256" />
          <rect x={0} y={1245} width={width} height={28} fill="#EAB03C" />

          {/* Glowing Vintage Vending Machine Glow on Right for Rich Background Detail */}
          <g transform="translate(835, 760)">
            <rect width={165} height={425} rx={8} fill="#1B2838" />
            <rect x={16} y={24} width={133} height={210} rx={6} fill="#5EC2B7" opacity={0.28} />
            {[65, 120, 175].map((sy) => (
              <line key={sy} x1={22} y1={sy} x2={142} y2={sy} stroke="#1B2838" strokeWidth={5} />
            ))}
          </g>

          {/* Lineless Night-Shift Station Mascot Standing Behind Yellow Line */}
          <StationMascot t={t} x={430} y={1195} scale={1.38} facing="left" expression="curious" />
        </svg>
        <Grain />
      </div>
    );
  }

  // =========================================================================
  // 2. VIRAL RULES-HORROR CLIPBOARD: 3 RULES SPOTLIGHTED ONE BY ONE!
  // =========================================================================
  if (mode === "clipboard-rules") {
    const activeRule = p < 0.34 ? 1 : p < 0.67 ? 2 : 3;
    const pop = spring({ frame: localFrame, fps, config: { damping: 14, stiffness: 120 } });
    const rules = [
      {
        num: "RULE 01",
        text: "At 03:17 AM, a blank train stops. Count the lit windows — there must be FOUR.",
        accent: "#F2A65A",
      },
      {
        num: "RULE 02",
        text: "If someone taps the glass from inside, DO NOT look at their reflection. Check your watch.",
        accent: "#5EC2B7",
      },
      {
        num: "RULE 03",
        text: "Never step across the yellow line until the departure chime plays ALL FOUR NOTES.",
        accent: "#FF5C6C",
      },
    ];

    return (
      <div style={{ width, height, backgroundColor: "#111622", position: "relative", overflow: "hidden" }}>
        <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`}>
          <rect width={width} height={height} fill="#111622" />
          {/* Wooden Clipboard Base */}
          <g transform={`translate(540, 815) rotate(${interpolate(pop, [0, 1], [-4, -1.2])}) scale(${0.92 + 0.08 * pop})`}>
            <rect x={-440} y={-620} width={880} height={1220} rx={28} fill="#5E4029" />
            <rect x={-405} y={-555} width={810} height={1120} rx={8} fill="#EFE6D3" />
            {/* Steel Clipboard Clamp */}
            <rect x={-135} y={-645} width={270} height={95} rx={14} fill="#475569" />
            <circle cx={0} cy={-618} r={16} fill="#1E293B" />

            {/* Manual Header */}
            <text x={0} y={-480} textAnchor="middle" fill="#1E1B24" fontFamily="Montserrat, sans-serif" fontSize={40} fontWeight={900} letterSpacing={4}>
              PLATFORM 0 · NIGHT SHIFT
            </text>
            <text x={0} y={-440} textAnchor="middle" fill="#C83E32" fontFamily="JetBrains Mono, monospace" fontSize={22} fontWeight={700} letterSpacing={3}>
              MANDATORY SAFETY PROTOCOL
            </text>
            <line x1={-340} y1={-414} x2={340} y2={-414} stroke="#1E1B24" strokeWidth={4} />

            {/* 3 Highlighted Rules Cards */}
            {rules.map((r, idx) => {
              const rNum = idx + 1;
              const isAct = activeRule === rNum;
              const yPos = -360 + idx * 290;
              return (
                <g key={r.num} transform={`translate(0, ${yPos})`} opacity={isAct ? 1 : 0.42}>
                  <rect
                    x={-350}
                    y={0}
                    width={700}
                    height={250}
                    rx={14}
                    fill={isAct ? "#182132" : "#DDD2BE"}
                  />
                  <rect x={-350} y={0} width={16} height={250} rx={6} fill={r.accent} />
                  <text
                    x={-305}
                    y={56}
                    fill={isAct ? r.accent : "#5C4E46"}
                    fontFamily="JetBrains Mono, monospace"
                    fontSize={28}
                    fontWeight={700}
                    letterSpacing={4}
                  >
                    {r.num} {isAct ? "◀ ACTIVE" : ""}
                  </text>
                  <foreignObject x={-305} y={76} width={625} height={160}>
                    <div
                      style={{
                        fontFamily: "Space Grotesk, Montserrat, sans-serif",
                        fontSize: 32,
                        fontWeight: 700,
                        lineHeight: 1.32,
                        color: isAct ? "#FAF5EC" : "#2D251E",
                      }}
                    >
                      {r.text}
                    </div>
                  </foreignObject>
                </g>
              );
            })}
          </g>
        </svg>
        <Grain />
      </div>
    );
  }

  // =========================================================================
  // 3. TRAIN ARRIVAL & WINDOW COUNT: 1 - 2 - 3 - 4 ... THEN EERIE 5TH WINDOW!
  // =========================================================================
  if (mode === "train-window-count") {
    const trainX = interpolate(p, [0, 0.34], [1180, 0], { extrapolateRight: "clamp" });
    const countStage = p < 0.36 ? 0 : p < 0.48 ? 1 : p < 0.58 ? 2 : p < 0.68 ? 3 : p < 0.78 ? 4 : 5;
    const fifthLit = countStage >= 5;

    return (
      <div style={{ width, height, backgroundColor: "#0D131E", position: "relative", overflow: "hidden" }}>
        <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`}>
          <rect width={width} height={height} fill="#141D2C" />
          <rect x={0} y={240} width={width} height={740} fill="#1E2D3D" />
          <rect x={0} y={480} width={width} height={36} fill="#2A5863" />

          {/* Big Counting HUD at Top */}
          <text
            x={540}
            y={235}
            textAnchor="middle"
            fill={fifthLit ? "#FF5C6C" : "#F2A65A"}
            fontFamily="Montserrat, sans-serif"
            fontSize={72}
            fontWeight={900}
            letterSpacing={6}
          >
            {countStage === 0 ? "03:17 ARRIVING" : fifthLit ? "WINDOWS LIT: 5 !" : `WINDOWS LIT: ${countStage} / 4`}
          </text>

          {/* Vintage Subway Train Gliding In Across Platform 0 */}
          <g transform={`translate(${trainX}, 540)`}>
            <rect x={-40} y={0} width={1160} height={470} rx={26} fill="#1C3142" />
            <rect x={-40} y={320} width={1160} height={34} fill="#C83E32" />
            {/* Blank Destination Board */}
            <rect x={370} y={24} width={340} height={54} rx={8} fill="#0B111A" />
            <text x={540} y={60} textAnchor="middle" fill="#475569" fontFamily="JetBrains Mono, monospace" fontSize={24} letterSpacing={6}>
              [ BLANK ]
            </text>

            {/* 5 Train Windows Counting Up 1 -> 2 -> 3 -> 4 -> 5! */}
            {[115, 315, 515, 715, 915].map((wx, idx) => {
              const wNum = idx + 1;
              const isLit = countStage >= wNum;
              const isFifth = wNum === 5;
              const fillCol = !isLit ? "#0D1622" : isFifth ? "#FF5C6C" : "#F5C469";
              return (
                <g key={wx} transform={`translate(${wx}, 195)`}>
                  <rect x={-68} y={-88} width={136} height={176} rx={16} fill={fillCol} opacity={isLit ? 0.92 : 0.95} />
                  {isLit && (
                    <text
                      x={0}
                      y={-106}
                      textAnchor="middle"
                      fill={isFifth ? "#FF5C6C" : "#F5C469"}
                      fontFamily="Montserrat, sans-serif"
                      fontSize={40}
                      fontWeight={900}
                    >
                      {wNum}
                    </text>
                  )}
                  {/* Eerie Silhouette Inside Forbidden 5th Window! */}
                  {isFifth && isLit && (
                    <g>
                      <circle cx={0} cy={-16} r={28} fill="#150C1B" />
                      <path d="M -38 86 C -34 26, 34 26, 38 86 Z" fill="#150C1B" />
                      <circle cx={-9} cy={-18} r={4.5} fill="#FAF5EC" />
                      <circle cx={9} cy={-18} r={4.5} fill="#FAF5EC" />
                    </g>
                  )}
                </g>
              );
            })}
          </g>

          {/* Platform Floor & Yellow Safety Line */}
          <rect x={0} y={1080} width={width} height={840} fill="#232B38" />
          <rect x={0} y={1140} width={width} height={28} fill="#EAB03C" />
          <StationMascot t={t} x={240} y={1160} scale={1.32} facing="right" expression={fifthLit ? "shocked" : "worried"} />
        </svg>
        <Grain />
      </div>
    );
  }

  // =========================================================================
  // 4. TAP-TAP-TAP ON FOGGY GLASS + FROZEN WRISTWATCH AT 03:17
  // =========================================================================
  if (mode === "watch-glass-tap") {
    const tapPulse = Math.max(0, Math.sin(t * 7.5));
    const stuckJitter = Math.sin(t * 28) * 2.5;
    return (
      <div style={{ width, height, backgroundColor: "#0B0F19", position: "relative", overflow: "hidden" }}>
        <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`}>
          {/* Top Half: Foggy Train Glass Rippling from Inside Taps */}
          <rect x={60} y={150} width={960} height={560} rx={24} fill="#1B2A3A" />
          <rect x={90} y={180} width={900} height={500} rx={16} fill="#111C29" />
          {/* Ghostly Handprint Pressed Against Foggy Glass */}
          <circle cx={540} cy={430} r={46 + tapPulse * 145} fill="none" stroke="#FF5C6C" strokeWidth={5} opacity={tapPulse * 0.7} />
          <circle cx={540} cy={430} r={22 + tapPulse * 85} fill="none" stroke="#F5E9D0" strokeWidth={3} opacity={tapPulse * 0.6} />
          <text x={540} y={245} textAnchor="middle" fill="#FF5C6C" fontFamily="JetBrains Mono, monospace" fontSize={32} fontWeight={700} letterSpacing={8}>
            TAP · TAP · TAP
          </text>

          {/* Bottom Half: Vintage Brass Wristwatch Frozen Dead at 03:17 */}
          <g transform="translate(540, 1085)">
            <rect x={-72} y={-295} width={144} height={590} rx={24} fill="#463122" />
            <circle cx={0} cy={0} r={215} fill="#C6943B" />
            <circle cx={0} cy={0} r={188} fill="#F3ECE0" />
            {/* Dial Hour Marks */}
            {Array.from({ length: 12 }).map((_, i) => {
              const a = (i * Math.PI * 2) / 12;
              return (
                <line
                  key={i}
                  x1={Math.cos(a) * 150}
                  y1={Math.sin(a) * 150}
                  x2={Math.cos(a) * 172}
                  y2={Math.sin(a) * 172}
                  stroke="#1E1824"
                  strokeWidth={i % 3 === 0 ? 7 : 3}
                />
              );
            })}
            {/* Hour Hand at 3, Minute Hand at 17, Second Hand Twitching Frozen! */}
            <line x1={0} y1={0} x2={98} y2={16} stroke="#1E1824" strokeWidth={12} strokeLinecap="round" />
            <line x1={0} y1={0} x2={136} y2={-32} stroke="#1E1824" strokeWidth={8} strokeLinecap="round" />
            <g transform={`rotate(${102 + stuckJitter})`}>
              <line x1={0} y1={24} x2={0} y2={-152} stroke="#D93829" strokeWidth={4.5} strokeLinecap="round" />
            </g>
            <circle cx={0} cy={0} r={14} fill="#1E1824" />
            <text x={0} y={96} textAnchor="middle" fill="#C92A2A" fontFamily="JetBrains Mono, monospace" fontSize={28} fontWeight={700}>
              03:17 · FROZEN
            </text>
          </g>
        </svg>
        <Grain />
      </div>
    );
  }

  // =========================================================================
  // 5. @bitwonder BROKEN 4-NOTE DEPARTURE CHIME VISUALIZER!
  // =========================================================================
  if (mode === "broken-chime-bars") {
    const notesLit = p < 0.2 ? 1 : p < 0.4 ? 2 : p < 0.62 ? 3 : 4; // 4 = BROKEN RED X!
    const broken = notesLit === 4;
    const notes = [
      { label: "F#5", h: 320 },
      { label: "D5", h: 250 },
      { label: "A4", h: 190 },
      { label: "E5", h: 290 },
    ];
    return (
      <div style={{ width, height, backgroundColor: "#0E101E", position: "relative", overflow: "hidden" }}>
        <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`}>
          <text
            x={540}
            y={255}
            textAnchor="middle"
            fill={broken ? "#FF5C6C" : "#F2A65A"}
            fontFamily="Montserrat, sans-serif"
            fontSize={52}
            fontWeight={900}
            letterSpacing={5}
          >
            {broken ? "NOTE 4 // SIGNAL CUT" : "DEPARTURE CHIME"}
          </text>
          <text x={540} y={315} textAnchor="middle" fill="#9BA8BF" fontFamily="JetBrains Mono, monospace" fontSize={24} letterSpacing={4}>
            RULE 03: WAIT FOR ALL FOUR NOTES
          </text>

          {/* 4 Giant @bitwonder Musical Note Pillars */}
          <g transform="translate(130, 990)">
            {notes.map((n, idx) => {
              const num = idx + 1;
              const isLit = notesLit >= num;
              const isBroken4 = num === 4 && broken;
              const col = isBroken4 ? "#FF3B4E" : isLit ? "#5EC2B7" : "rgba(255,255,255,0.08)";
              const x = idx * 215;
              return (
                <g key={n.label}>
                  <rect
                    x={x}
                    y={-n.h}
                    width={165}
                    height={n.h}
                    rx={18}
                    fill={isBroken4 ? "rgba(255,59,78,0.18)" : col}
                    stroke={isBroken4 ? "#FF3B4E" : "none"}
                    strokeWidth={6}
                    strokeDasharray={isBroken4 ? "14 10" : undefined}
                  />
                  {isBroken4 && (
                    <text x={x + 82} y={-n.h / 2 + 28} textAnchor="middle" fill="#FF3B4E" fontFamily="Montserrat, sans-serif" fontSize={92} fontWeight={900}>
                      ✕
                    </text>
                  )}
                  <text x={x + 82} y={56} textAnchor="middle" fill={isBroken4 ? "#FF5C6C" : "#FAF5EC"} fontFamily="JetBrains Mono, monospace" fontSize={34} fontWeight={700}>
                    0{num} · {n.label}
                  </text>
                </g>
              );
            })}
          </g>
        </svg>
        <Grain />
      </div>
    );
  }

  // =========================================================================
  // 6. JAW-DROPPING CLIMAX TWIST: MIRRORED WINDOW REFLECTION + "RULE 4: DO NOT LET HIM OUT."
  // =========================================================================
  const rule4Reveal = interpolate(p, [0.35, 0.55], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const doorClose = interpolate(p, [0.82, 0.96], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div style={{ width, height, backgroundColor: "#0B0E18", position: "relative", overflow: "hidden" }}>
      <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{ transform: `scale(${zoom})`, transformOrigin: "50% 48%" }}>
        {/* Dark Mirrored Train Carriage Window Framing */}
        <rect width={width} height={height} fill="#142230" />
        <rect x={85} y={180} width={910} height={1120} rx={36} fill="#0A131E" stroke="#2D4357" strokeWidth={18} />

        {/* Diagonal Glass Reflection Sheen */}
        <polygon points="120,180 420,180 180,1280 85,1280" fill="rgba(255,255,255,0.06)" />

        {/* THE SHOCKING TWIST: MASCOT'S OWN SMILING REFLECTION STANDING *INSIDE* THE TRAIN! */}
        <StationMascot t={t} x={540} y={660} scale={2.25} facing="left" eerieReflection={true} />

        {/* REFLECTION HOLDING UP CLIPBOARD WITH CRIMSON HANDWRITTEN "RULE 4"!! */}
        <g
          transform={`translate(540, ${interpolate(rule4Reveal, [0, 1], [1260, 1020])}) rotate(-2)`}
          opacity={rule4Reveal}
        >
          <rect x={-340} y={-145} width={680} height={275} rx={16} fill="#EFE6D3" />
          <rect x={-340} y={-145} width={680} height={18} rx={6} fill="#C83E32" />
          <text x={0} y={-68} textAnchor="middle" fill="#7A6A5E" fontFamily="JetBrains Mono, monospace" fontSize={24} fontWeight={700} letterSpacing={4}>
            SCRIBBLED IN RED INK AT THE BOTTOM:
          </text>
          <text x={0} y={8} textAnchor="middle" fill="#C92A2A" fontFamily="Montserrat, sans-serif" fontSize={44} fontWeight={900} letterSpacing={3}>
            RULE 4:
          </text>
          <text x={0} y={76} textAnchor="middle" fill="#18121E" fontFamily="Montserrat, sans-serif" fontSize={46} fontWeight={900} letterSpacing={2}>
            DO NOT LET HIM OUT.
          </text>
        </g>

        {/* Sliding Steel Subway Doors Slamming Shut on Final 4th Note! */}
        {doorClose > 0.01 && (
          <g>
            <rect x={0} y={0} width={540 * doorClose} height={height} fill="#182636" />
            <rect x={width - 540 * doorClose} y={0} width={540 * doorClose} height={height} fill="#182636" />
          </g>
        )}
      </svg>
      <Grain />
    </div>
  );
};
