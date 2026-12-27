import React from "react";
import { interpolate } from "remotion";
import type { MascotExpression, MascotSkin, ResolvedEvent } from "@vf/schema";
import type { ThemePalette } from "../themes";
import { MascotRig } from "../rigs/MascotRig";
import { EngineerRig, type EngineerExpression } from "../rigs/EngineerRig";
import { AbyssalLeviathanRig } from "../rigs/DeepSeaRigs";
import { MarineSnow, SonarRings } from "../vfx";

interface ActionCue {
  id: string;
  localFrame?: number;
  expression?: MascotExpression;
  engineerExpression?: EngineerExpression;
  highlightInstrument?: "hydrophone" | "pressure" | "sonar" | "none";
  pressureLevel?: number; // 0..1
  sonarAlert?: boolean;
  lightsOut?: boolean;
  leviathanReveal?: boolean;
}

interface CutawayStageProps {
  localFrame: number;
  globalFrame: number;
  durationInFrames: number;
  fps: number;
  width: number;
  height: number;
  theme: ThemePalette;
  mascotSkin: MascotSkin;
  events: ResolvedEvent[];
  props: Record<string, unknown>;
}

/**
 * Flat 2D Submersible Cutaway Interior + Circular Viewport POV Mask
 * (homage to El Silbón's ranch cutaway + crack-in-wall peek + 3 Chekhov's Guns).
 * Houses the 3 planted instruments on the cabin bulkhead:
 *   1. Hydrophone Frequency Scope
 *   2. Hull Pressure Gauge (0 -> 1100 ATM)
 *   3. Active Sonar Radar & Ping Button
 */
export const CutawayStage: React.FC<CutawayStageProps> = ({
  localFrame,
  globalFrame,
  durationInFrames,
  fps,
  width,
  height,
  theme,
  mascotSkin,
  events,
  props,
}) => {
  const mode = (props.mode as "interior" | "viewport-pov") || "interior";
  const progress = localFrame / Math.max(1, durationInFrames);
  const t = globalFrame / fps;

  // Evaluate sequential action cues triggered by WhisperX words
  const actionCues = (props.actionCues as ActionCue[]) || [];
  let expression: MascotExpression = (props.initialExpression as MascotExpression) || "neutral";
  let engineerExpr: EngineerExpression = (props.initialEngineerExpression as EngineerExpression) || "calm";
  let highlightInstrument = (props.highlightInstrument as "hydrophone" | "pressure" | "sonar" | "none" | undefined) || "none";
  let pressureLevel = (props.initialPressure as number) ?? 0.35;
  let sonarAlert = Boolean(props.initialSonarAlert);
  let lightsOut = Boolean(props.initialLightsOut);
  let leviathanReveal = Boolean(props.initialLeviathanReveal);

  for (const cue of actionCues) {
    if (cue.localFrame !== undefined && localFrame >= cue.localFrame) {
      if (cue.expression) expression = cue.expression;
      if (cue.engineerExpression) engineerExpr = cue.engineerExpression;
      if (cue.highlightInstrument) highlightInstrument = cue.highlightInstrument;
      if (cue.pressureLevel !== undefined) pressureLevel = cue.pressureLevel;
      if (cue.sonarAlert !== undefined) sonarAlert = cue.sonarAlert;
      if (cue.lightsOut !== undefined) lightsOut = cue.lightsOut;
      if (cue.leviathanReveal !== undefined) leviathanReveal = cue.leviathanReveal;
    }
  }

  // Camera shake during hull_creak / impact_boom / alarm_beep
  const shaking = events.some(
    (e) =>
      (e.sound === "hull_creak" || e.sound === "impact_boom" || e.sound === "bloop_groan") &&
      globalFrame >= e.frame &&
      globalFrame < e.frame + 42
  );
  const shakeX = shaking ? Math.sin(globalFrame * 2.9) * 8 : 0;
  const shakeY = shaking ? Math.cos(globalFrame * 3.7) * 6 : 0;

  // === POV MODE: CIRCULAR STEEL PORTHOLE VIEWPORT LOOKING INTO THE ABYSS ===
  if (mode === "viewport-pov") {
    const levX = interpolate(progress, [0, 1], [760, 460]);
    const levScale = interpolate(progress, [0, 1], [1.05, 1.48]);
    return (
      <div style={{ width, height, backgroundColor: "#02050A", position: "relative", overflow: "hidden" }}>
        <svg
          width={width}
          height={height}
          viewBox={`0 0 ${width} ${height}`}
          style={{ transform: `translate(${shakeX}px, ${shakeY}px)` }}
        >
          <defs>
            <clipPath id="portholeClip">
              <circle cx={540} cy={840} r={390} />
            </clipPath>
            <radialGradient id="abyssOutside" cx="50%" cy="50%" r="55%">
              <stop offset="0%" stopColor="#0E2E47" />
              <stop offset="65%" stopColor="#04111F" />
              <stop offset="100%" stopColor="#01050A" />
            </radialGradient>
          </defs>

          {/* Outside Abyssal World clipped to Circular Submersible Viewport */}
          <g clipPath="url(#portholeClip)">
            <rect x={140} y={440} width={800} height={800} fill="url(#abyssOutside)" />
            <SonarRings frame={globalFrame} fps={fps} cx={540} cy={840} events={events} color={theme.accentPrimary} maxRadius={420} />
            <AbyssalLeviathanRig
              frame={globalFrame}
              fps={fps}
              x={levX}
              y={840}
              scale={levScale}
              opacity={0.95}
              eyeGlow={0.95}
              facing="left"
            />
            <MarineSnow frame={globalFrame} fps={fps} width={width} height={height} count={36} color={theme.accentPrimary} />
            {/* Thick acrylic glass glare */}
            <path d="M 280 610 A 320 320 0 0 1 680 540" fill="none" stroke="rgba(255,255,255,0.16)" strokeWidth={18} strokeLinecap="round" />
          </g>

          {/* Heavy Bolted Titanium Porthole Frame Mask */}
          <circle cx={540} cy={840} r={404} fill="none" stroke="#182433" strokeWidth={46} />
          <circle cx={540} cy={840} r={382} fill="none" stroke="#060B12" strokeWidth={8} />
          <circle cx={540} cy={840} r={426} fill="none" stroke="#060B12" strokeWidth={8} />
          {Array.from({ length: 12 }).map((_, i) => {
            const ang = (i * Math.PI * 2) / 12;
            const bx = 540 + Math.cos(ang) * 404;
            const by = 840 + Math.sin(ang) * 404;
            return <circle key={i} cx={bx} cy={by} r={11} fill="#334155" stroke="#060B12" strokeWidth={3} />;
          })}

          {/* Porthole HUD label */}
          <text
            x={540}
            y={370}
            textAnchor="middle"
            fill={sonarAlert ? theme.accentDanger : theme.accentPrimary}
            fontFamily="JetBrains Mono, monospace"
            fontSize={24}
            fontWeight={700}
            letterSpacing={4}
          >
            {sonarAlert ? "PROXIMITY ALERT // 12 METERS" : "VIEWPORT CAM // 10,912 M"}
          </text>
        </svg>
      </div>
    );
  }

  // === INTERIOR CUTAWAY MODE: SUBMERSIBLE CABIN + 3 CHEKHOV'S GUN INSTRUMENTS ===
  const panFrom = (props.cameraPanFrom as number) ?? 0;
  const panTo = (props.cameraPanTo as number) ?? 0;
  const panX = interpolate(progress, [0, 1], [panFrom, panTo]);
  const zoom = interpolate(progress, [0, 1], [(props.zoomFrom as number) ?? 1, (props.zoomTo as number) ?? 1.04]);
  const redStrobe = sonarAlert ? 0.14 + 0.14 * Math.sin(t * 14) : 0;
  const showEngineer = props.showEngineer !== false;

  return (
    <div style={{ width, height, backgroundColor: "#04080F", position: "relative", overflow: "hidden" }}>
      <svg
        width={width}
        height={height}
        viewBox={`0 0 ${width} ${height}`}
        style={{
          transform: `translate(${panX + shakeX}px, ${shakeY}px) scale(${zoom})`,
          transformOrigin: "50% 52%",
        }}
      >
        <defs>
          <linearGradient id="cabinWall" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={lightsOut ? "#050A12" : "#18283B"} />
            <stop offset="100%" stopColor={lightsOut ? "#03060B" : "#0D1826"} />
          </linearGradient>
          <radialGradient id="cabinLamp" cx="50%" cy="20%" r="65%">
            <stop offset="0%" stopColor={sonarAlert ? "#FF4F64" : "#8FF7EC"} stopOpacity={lightsOut ? "0.02" : "0.24"} />
            <stop offset="100%" stopColor="#04080F" stopOpacity="0" />
          </radialGradient>
        </defs>

        {/* Outer Abyssal Water Visible Outside Hull */}
        <rect width={width} height={height} fill="#020812" />
        <MarineSnow frame={globalFrame} fps={fps} width={width} height={height} count={24} color={theme.accentPrimary} />

        {/* Rounded Submersible Interior Hull */}
        <rect x={54} y={240} width={width - 108} height={1240} rx={120} fill="url(#cabinWall)" stroke="#334155" strokeWidth={18} />
        <rect x={54} y={240} width={width - 108} height={1240} rx={120} fill="none" stroke="#060B12" strokeWidth={6} />

        {/* Interior Structural Steel Hull Ribs & Overhead Pipes */}
        {[260, 540, 820].map((rx) => (
          <line key={rx} x1={rx} y1={256} x2={rx} y2={1255} stroke="rgba(4, 10, 18, 0.45)" strokeWidth={12} />
        ))}
        <path d="M 110 340 L 970 340" stroke="#293C52" strokeWidth={10} opacity={lightsOut ? 0.25 : 0.75} />
        <path d="M 110 356 L 970 356" stroke="#1E2D40" strokeWidth={6} opacity={lightsOut ? 0.2 : 0.65} />

        {/* Overhead Lamp Glow */}
        <rect x={64} y={250} width={width - 128} height={1220} rx={112} fill="url(#cabinLamp)" />
        {/* Ceiling Light Fixture */}
        <rect x={440} y={252} width={200} height={22} rx={10} fill={lightsOut ? "#1E293B" : sonarAlert ? "#FF4F64" : "#E0FFFC"} stroke="#060B12" strokeWidth={4} />

        {/* Cabin Floor Deck */}
        <rect x={70} y={1255} width={width - 140} height={210} rx={24} fill="#0A121D" stroke="#060B12" strokeWidth={5} />

        {/* Circular Rear Window Looking Out into Abyss (where Leviathan can appear!) */}
        <g transform="translate(540, 610)">
          <defs>
            <clipPath id="cabinWindowClip">
              <circle cx={0} cy={0} r={168} />
            </clipPath>
          </defs>
          <circle cx={0} cy={0} r={186} fill="#1E293B" stroke="#060B12" strokeWidth={6} />
          <g clipPath="url(#cabinWindowClip)">
            <rect x={-180} y={-180} width={360} height={360} fill="#020B16" />
            {leviathanReveal && (
              <AbyssalLeviathanRig
                frame={globalFrame}
                fps={fps}
                x={80}
                y={10}
                scale={0.72}
                opacity={0.92}
                eyeGlow={0.95}
                facing="left"
              />
            )}
            <SonarRings frame={globalFrame} fps={fps} cx={0} cy={0} events={events} color={theme.accentPrimary} maxRadius={180} />
          </g>
          <circle cx={0} cy={0} r={168} fill="none" stroke="#060B12" strokeWidth={6} />
        </g>

        {/* === CHEKHOV'S GUN #1: HYDROPHONE FREQUENCY SCOPE (LEFT BULKHEAD) === */}
        <g transform="translate(132, 790)">
          <rect
            x={0}
            y={0}
            width={255}
            height={176}
            rx={12}
            fill="#071320"
            stroke={highlightInstrument === "hydrophone" || sonarAlert ? theme.accentDanger : "#334155"}
            strokeWidth={highlightInstrument === "hydrophone" ? 5 : 4}
          />
          <rect x={16} y={36} width={223} height={106} rx={6} fill="#030D17" stroke="#16324A" strokeWidth={2} />
          <text x={18} y={24} fill={theme.accentPrimary} fontSize={15} fontFamily="JetBrains Mono, monospace" fontWeight={700}>
            01 // HYDROPHONE
          </text>
          {/* Live animated frequency waveform */}
          <path
            d={Array.from({ length: 36 })
              .map((_, i) => {
                const wx = 22 + i * 6;
                const amp = sonarAlert ? 36 : 14;
                const wy = 90 + Math.sin(i * 0.65 + t * (sonarAlert ? 18 : 7)) * amp * Math.sin((i / 35) * Math.PI);
                return `${i === 0 ? "M" : "L"} ${wx} ${wy}`;
              })
              .join(" ")}
            fill="none"
            stroke={sonarAlert ? theme.accentDanger : theme.accentPrimary}
            strokeWidth={3.5}
          />
          <text x={18} y={162} fill={theme.textMuted} fontSize={14} fontFamily="JetBrains Mono, monospace">
            {sonarAlert ? "SPIKE: 42-115 Hz!" : "BAND: 10–120 Hz"}
          </text>
        </g>

        {/* === CHEKHOV'S GUN #2: HULL PRESSURE GAUGE (CENTER-TOP CONSOLE) === */}
        <g transform="translate(540, 880)">
          <circle
            cx={0}
            cy={0}
            r={82}
            fill="#0A1624"
            stroke={highlightInstrument === "pressure" || pressureLevel > 0.78 ? theme.accentDanger : "#475569"}
            strokeWidth={highlightInstrument === "pressure" ? 6 : 5}
          />
          <path d="M -52 34 A 62 62 0 1 1 52 34" fill="none" stroke="#1E3A54" strokeWidth={8} />
          <path d="M 22 -58 A 62 62 0 0 1 52 34" fill="none" stroke={theme.accentDanger} strokeWidth={9} />
          <g
            transform={`rotate(${-115 + pressureLevel * 225 + (pressureLevel > 0.75 ? Math.sin(t * 32) * 5 : 0)})`}
          >
            <line x1={0} y1={12} x2={0} y2={-54} stroke="#FF5266" strokeWidth={5} strokeLinecap="round" />
          </g>
          <circle cx={0} cy={0} r={9} fill="#E2E8F0" />
          <text x={0} y={54} textAnchor="middle" fill={theme.textPrimary} fontSize={15} fontFamily="JetBrains Mono, monospace" fontWeight={700}>
            {Math.round(100 + pressureLevel * 1020)} ATM
          </text>
        </g>

        {/* === CHEKHOV'S GUN #3: ACTIVE SONAR RADAR (RIGHT BULKHEAD) === */}
        <g transform="translate(692, 790)">
          <rect
            x={0}
            y={0}
            width={255}
            height={176}
            rx={12}
            fill="#071320"
            stroke={highlightInstrument === "sonar" || sonarAlert ? theme.accentPrimary : "#334155"}
            strokeWidth={highlightInstrument === "sonar" ? 5 : 4}
          />
          <text x={18} y={24} fill={theme.accentPrimary} fontSize={15} fontFamily="JetBrains Mono, monospace" fontWeight={700}>
            03 // ACTIVE SONAR
          </text>
          <g transform="translate(128, 102)">
            <circle r={56} fill="#03131E" stroke="#14445C" strokeWidth={2.5} />
            <circle r={34} fill="none" stroke="#14445C" strokeWidth={1.5} />
            {/* Rotating radar sweep line */}
            <line
              x1={0}
              y1={0}
              x2={Math.cos(t * 2.6) * 54}
              y2={Math.sin(t * 2.6) * 54}
              stroke={theme.accentPrimary}
              strokeWidth={3}
            />
            {/* Massive approaching crimson radar contact blip! */}
            {sonarAlert && (
              <circle
                cx={-18}
                cy={-22}
                r={8 + Math.sin(t * 14) * 3}
                fill={theme.accentDanger}
              />
            )}
          </g>
        </g>

        {/* Mascot + Veteran Chief Engineer Inside Submersible Cabin (2-Character Storytelling!) */}
        <MascotRig
          frame={globalFrame}
          fps={fps}
          skin={mascotSkin}
          expression={expression}
          x={(props.mascotX as number) ?? 370}
          y={1115}
          scale={1.26}
          facing={(props.mascotFacing as "right" | "left") ?? "right"}
          holdingProp={lightsOut ? "flashlight" : "sonar-tablet"}
          paleOverride={expression === "pale"}
        />
        {showEngineer && (
          <EngineerRig
            frame={globalFrame}
            fps={fps}
            x={710}
            y={1115}
            scale={1.28}
            facing="left"
            expression={engineerExpr}
            holdingMug={!sonarAlert}
          />
        )}

        {/* Emergency Red Cabin Strobe Overlay */}
        {redStrobe > 0 && <rect width={width} height={height} fill="#FF2A44" opacity={redStrobe} />}
        {/* Power-Out Pitch-Black Overlay (leaving subtle glowing instruments & flashlight!) */}
        {lightsOut && <rect width={width} height={height} fill="#010308" opacity={0.68} />}
      </svg>
    </div>
  );
};
