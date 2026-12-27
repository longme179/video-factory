import React from "react";
import { interpolate, interpolateColors } from "remotion";
import type { MascotExpression, MascotSkin, ResolvedEvent } from "@vf/schema";
import type { ThemePalette } from "../themes";
import { MascotRig } from "../rigs/MascotRig";
import { EngineerRig, type EngineerExpression } from "../rigs/EngineerRig";
import { AbyssalLeviathanRig, SubmersibleRig } from "../rigs/DeepSeaRigs";
import { MarineSnow, SonarRings } from "../vfx";

type AtmosphereMode = "surface-dusk" | "twilight-descent" | "abyss-midnight" | "morning-calm";

const ATMOSPHERE_COLORS: Record<AtmosphereMode, { top: string; mid: string; bottom: string; ridge: string }> = {
  "surface-dusk": {
    top: "#102847",
    mid: "#0B3A57",
    bottom: "#041423",
    ridge: "#05192B",
  },
  "twilight-descent": {
    top: "#081C33",
    mid: "#061529",
    bottom: "#020912",
    ridge: "#041120",
  },
  "abyss-midnight": {
    top: "#030A14",
    mid: "#02070E",
    bottom: "#010409",
    ridge: "#020812",
  },
  "morning-calm": {
    top: "#3B7EA8",
    mid: "#E2A66E",
    bottom: "#143D59",
    ridge: "#0E2D45",
  },
};

interface ParallaxExteriorProps {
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

export const ParallaxExterior: React.FC<ParallaxExteriorProps> = ({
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
  const mode = (props.mode as AtmosphereMode) || "abyss-midnight";
  const transitionToMode = props.transitionToMode as AtmosphereMode | undefined;
  const transitionLocalFrame = (props.transitionLocalFrame as number) ?? Math.floor(durationInFrames * 0.55);

  const shiftT = transitionToMode
    ? interpolate(localFrame, [transitionLocalFrame, transitionLocalFrame + 48], [0, 1], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      })
    : 0;

  const cA = ATMOSPHERE_COLORS[mode] || ATMOSPHERE_COLORS["abyss-midnight"];
  const cB = transitionToMode ? ATMOSPHERE_COLORS[transitionToMode] : cA;

  const topCol = interpolateColors(shiftT, [0, 1], [cA.top, cB.top]);
  const midCol = interpolateColors(shiftT, [0, 1], [cA.mid, cB.mid]);
  const botCol = interpolateColors(shiftT, [0, 1], [cA.bottom, cB.bottom]);
  const ridgeCol = interpolateColors(shiftT, [0, 1], [cA.ridge, cB.ridge]);

  const progress = localFrame / Math.max(1, durationInFrames);
  const cameraZoomFrom = (props.cameraZoomFrom as number) ?? 1.0;
  const cameraZoomTo = (props.cameraZoomTo as number) ?? 1.07;
  const zoom = interpolate(progress, [0, 1], [cameraZoomFrom, cameraZoomTo]);

  const showSubmersible = props.showSubmersible !== false;
  const showLeviathan = Boolean(props.showLeviathan);
  const leviathanCloseUp = Boolean(props.leviathanCloseUp);
  const showMascotOnDeck = Boolean(props.showMascotOnDeck);
  const subAlarm = Boolean(props.subAlarm);
  const subLightsOffAfter = props.subLightsOffAfter as number | undefined;
  const subLightsOn = subLightsOffAfter !== undefined ? localFrame < subLightsOffAfter : props.subLightsOn !== false;

  const depthStart = (props.depthStart as number) ?? 0;
  const depthEnd = (props.depthEnd as number) ?? depthStart;
  const currentDepth = Math.round(interpolate(progress, [0, 1], [depthStart, depthEnd]));
  const showDepthHud = Boolean(props.showDepthHud);

  const subX = interpolate(progress, [0, 1], [(props.subStartX as number) ?? 310, (props.subEndX as number) ?? 560]);
  const subY = interpolate(progress, [0, 1], [(props.subStartY as number) ?? 780, (props.subEndY as number) ?? 920]);
  const subScale = (props.subScale as number) ?? 1.05;

  const levStartX = (props.leviathanStartX as number) ?? 740;
  const levEndX = (props.leviathanEndX as number) ?? 460;
  const levX = interpolate(progress, [0, 1], [levStartX, levEndX]);
  const levY = (props.leviathanY as number) ?? 820;
  const levScale = (props.leviathanScale as number) ?? (leviathanCloseUp ? 2.15 : 1.35);

  const initialMascotExpr = (props.mascotExpression as MascotExpression) || "curious";
  const actionCues = (props.actionCues as Array<{ localFrame?: number; expression?: MascotExpression }>) || [];
  let mascotExpr: MascotExpression = initialMascotExpr;
  for (const cue of actionCues) {
    if (cue.localFrame !== undefined && localFrame >= cue.localFrame && cue.expression) {
      mascotExpr = cue.expression;
    }
  }
  const ringCx = (props.sonarOriginX as number) ?? (showSubmersible ? subX + 60 : 540);
  const ringCy = (props.sonarOriginY as number) ?? (showSubmersible ? subY : 820);

  // Subtle ambient camera shake on impact/bloop events
  const activeImpact = events.some(
    (e) => (e.sound === "impact_boom" || e.sound === "bloop_groan") && globalFrame >= e.frame && globalFrame < e.frame + 36
  );
  const shakeX = activeImpact ? Math.sin(globalFrame * 2.3) * 5 : 0;
  const shakeY = activeImpact ? Math.cos(globalFrame * 3.1) * 4 : 0;

  return (
    <div style={{ width, height, position: "relative", overflow: "hidden", backgroundColor: botCol }}>
      <svg
        width={width}
        height={height}
        viewBox={`0 0 ${width} ${height}`}
        style={{
          transform: `translate(${shakeX}px, ${shakeY}px) scale(${zoom})`,
          transformOrigin: "50% 48%",
        }}
      >
        <defs>
          <linearGradient id="oceanBgGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={topCol} />
            <stop offset="48%" stopColor={midCol} />
            <stop offset="100%" stopColor={botCol} />
          </linearGradient>
          <linearGradient id="sunShaftGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#8FF7EC" stopOpacity="0.24" />
            <stop offset="100%" stopColor="#8FF7EC" stopOpacity="0" />
          </linearGradient>
        </defs>

        {/* Layer 1: Atmospheric Ocean Depth Gradient */}
        <rect width={width} height={height} fill="url(#oceanBgGrad)" />

        {/* Volumetric Surface Light Shafts (fade out as depth increases or night/abyss hits) */}
        {(mode === "surface-dusk" || mode === "morning-calm") && shiftT < 0.9 && (
          <g opacity={(1 - shiftT) * 0.85}>
            <polygon points="140,0 320,0 190,1080 20,1080" fill="url(#sunShaftGrad)" />
            <polygon points="460,0 690,0 590,1240 340,1240" fill="url(#sunShaftGrad)" />
            <polygon points="820,0 980,0 1080,1040 890,1040" fill="url(#sunShaftGrad)" />
            {/* Shimmering water surface line */}
            <path
              d={`M 0 118 Q 270 ${106 + Math.sin(localFrame * 0.06) * 8} 540 118 T 1080 118 L 1080 0 L 0 0 Z`}
              fill="rgba(143, 247, 236, 0.14)"
            />
          </g>
        )}

        {/* Layer 2: Distant Abyssal Trench Ridges (Slow Parallax) */}
        <g transform={`translate(${-progress * 45}, 0)`}>
          <path
            d="M -60 1280 L 140 1090 L 360 1185 L 620 1030 L 890 1160 L 1180 1050 L 1180 1920 L -60 1920 Z"
            fill={ridgeCol}
            opacity={0.72}
          />
        </g>

        {/* Diegetic Acoustic Sonar / Bloop Rings */}
        <SonarRings
          frame={globalFrame}
          fps={fps}
          cx={ringCx}
          cy={ringCy}
          events={events}
          color={theme.accentPrimary}
          maxRadius={660}
        />

        {/* Layer 3: Colossal Abyssal Leviathan Silhouette (Behind submersible or Close-Up Loop!) */}
        {showLeviathan && (
          <AbyssalLeviathanRig
            frame={globalFrame}
            fps={fps}
            x={levX}
            y={levY}
            scale={levScale}
            opacity={(props.leviathanOpacity as number) ?? 0.9}
            eyeGlow={(props.leviathanEyeGlow as number) ?? 0.92}
            facing={(props.leviathanFacing as "left" | "right") ?? "left"}
          />
        )}

        {/* Layer 4: Submersible or Research Deck Mascot */}
        {showSubmersible && (
          <SubmersibleRig
            frame={globalFrame}
            fps={fps}
            x={subX}
            y={subY}
            scale={subScale}
            facing={(props.subFacing as "right" | "left") ?? "right"}
            lightsOn={subLightsOn}
            alarmFlash={subAlarm}
          />
        )}

        {showMascotOnDeck && (
          <g>
            {/* Warm sunrise sun (fades out) -> Midnight moon & stars (fade in on shiftT!) */}
            <g opacity={1 - shiftT}>
              <circle cx={780} cy={430} r={145} fill="rgba(253, 224, 152, 0.22)" />
              <circle cx={780} cy={430} r={78} fill="#FDE68A" />
              {/* Stylized soft clouds */}
              <ellipse cx={260} cy={340} rx={170} ry={42} fill="rgba(255,244,226,0.35)" />
              <ellipse cx={720} cy={270} rx={150} ry={34} fill="rgba(255,244,226,0.28)" />
            </g>
            <g opacity={shiftT}>
              {/* Crescent Moon + Starfield */}
              <circle cx={790} cy={340} r={54} fill="#E2E8F0" />
              <circle cx={810} cy={328} r={46} fill={topCol} />
              {[
                [140, 210], [280, 160], [420, 250], [560, 180], [670, 230],
                [920, 190], [210, 390], [490, 340], [950, 360], [110, 480],
              ].map(([sx, sy], idx) => (
                <circle key={idx} cx={sx} cy={sy} r={2.5 + (idx % 2)} fill="#F8FAFC" opacity={0.55 + 0.35 * Math.sin(globalFrame * 0.07 + idx)} />
              ))}
            </g>

            {/* Ocean Horizon Band */}
            <rect x={0} y={840} width={width} height={360} fill={interpolateColors(shiftT, [0, 1], ["#184E77", "#030B17"])} />
            {/* Shimmering wave highlights on ocean surface */}
            {[900, 960, 1030, 1110].map((wy, i) => (
              <line
                key={wy}
                x1={120 + Math.sin(globalFrame * 0.04 + i) * 35}
                y1={wy}
                x2={940 - Math.sin(globalFrame * 0.04 + i) * 35}
                y2={wy}
                stroke={shiftT > 0.5 ? "rgba(46,230,214,0.22)" : "rgba(253,224,152,0.35)"}
                strokeWidth={4}
                strokeDasharray="90 55"
              />
            ))}

            {/* Ship Bridge Mast & Warm Deck Lamp */}
            <rect x={680} y={760} width={22} height={420} fill="#1E293B" stroke="#060B12" strokeWidth={4} />
            <circle cx={691} cy={835} r={shiftT > 0.2 ? 95 : 20} fill={`rgba(251, 191, 36, ${0.28 * shiftT})`} />
            <rect x={668} y={822} width={46} height={22} rx={6} fill={shiftT > 0.2 ? "#FDE68A" : "#475569"} stroke="#060B12" strokeWidth={3} />

            {/* Stylized research vessel deck */}
            <rect x={0} y={1180} width={width} height={140} fill="#1E2E42" stroke="#060B12" strokeWidth={5} />
            <rect x={0} y={1180} width={width} height={18} fill="#EAB308" stroke="#060B12" strokeWidth={4} />
            {/* Railing */}
            <line x1={0} y1={1100} x2={width} y2={1100} stroke="#94A3B8" strokeWidth={6} />
            {[120, 320, 520, 720, 920].map((rx) => (
              <line key={rx} x1={rx} y1={1100} x2={rx} y2={1180} stroke="#64748B" strokeWidth={5} />
            ))}
            <MascotRig
              frame={globalFrame}
              fps={fps}
              skin={mascotSkin}
              expression={mascotExpr}
              x={340}
              y={1040}
              scale={1.18}
              holdingProp={shiftT > 0.3 ? "lantern" : "sonar-tablet"}
              paleOverride={mascotExpr === "pale"}
            />
            {Boolean(props.showEngineerOnDeck) && (
              <EngineerRig
                frame={globalFrame}
                fps={fps}
                x={620}
                y={1040}
                scale={1.2}
                facing="left"
                expression={
                  shiftT > 0.3
                    ? "shocked"
                    : ((props.engineerDeckExpression as EngineerExpression) || "laughing")
                }
                holdingMug={shiftT <= 0.3}
              />
            )}
          </g>
        )}

        {/* Layer 5: Foreground Trench Floor Silhouettes & Marine Snow */}
        <g transform={`translate(${-progress * 90}, 0)`}>
          <path
            d="M -80 1540 L 180 1440 L 420 1560 L 760 1455 L 1060 1530 L 1220 1470 L 1220 1920 L -80 1920 Z"
            fill="#02060C"
          />
          {/* Swaying hydrothermal vents / abyssal sea fans */}
          {[140, 360, 790, 960].map((vx, i) => (
            <path
              key={vx}
              d={`M ${vx} 1520 Q ${vx + Math.sin(globalFrame * 0.04 + i) * 14} 1450 ${vx + (i % 2 === 0 ? -12 : 14)} 1390`}
              fill="none"
              stroke="#0C2238"
              strokeWidth={7}
              strokeLinecap="round"
            />
          ))}
        </g>

        <MarineSnow frame={globalFrame} fps={fps} width={width} height={height} count={48} color={theme.accentPrimary} />
      </svg>

      {/* Optional Minimalist Top Depth HUD */}
      {showDepthHud && (
        <div
          style={{
            position: "absolute",
            top: 96,
            left: 56,
            right: 56,
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            fontFamily: "JetBrains Mono, monospace",
            fontSize: 22,
            letterSpacing: "0.1em",
            color: theme.accentPrimary,
            textShadow: "0 2px 10px rgba(0,0,0,0.9)",
          }}
        >
          <span>DEPTH // {currentDepth.toLocaleString()} M</span>
          <span style={{ color: currentDepth > 8000 ? theme.accentDanger : theme.textMuted }}>
            {currentDepth > 8000 ? "HADAL ZONE" : currentDepth > 3000 ? "ABYSSAL ZONE" : "SURFACE"}
          </span>
        </div>
      )}
    </div>
  );
};
