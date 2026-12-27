import React from "react";
import { interpolate, interpolateColors, spring } from "remotion";
import type { MascotExpression, ResolvedEvent } from "@vf/schema";
import type { ThemePalette } from "../themes";

interface EditorialLabProps {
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
 * Lineless Editorial Mascot (Kurzgesagt / El Silbón craft — NO thick cartoon black outlines!
 * Depth comes from tonal shape separation, soft drop shadows, subtle cheek shading, and rim-light).
 */
const LinelessMascot: React.FC<{
  t: number;
  x: number;
  y: number;
  scale?: number;
  facing?: "right" | "left";
  expression?: MascotExpression;
  nightMix?: number;
}> = ({ t, x, y, scale = 1, facing = "right", expression = "curious", nightMix = 0 }) => {
  const breathe = Math.sin(t * 2.4) * 2.2;
  const flip = facing === "left" ? -1 : 1;
  const blink = expression !== "shocked" && t % 3.6 > 3.47;
  const skin = interpolateColors(nightMix, [0, 1], ["#F5E9D8", "#C8CFE0"]);
  const skinShade = interpolateColors(nightMix, [0, 1], ["#E0CDB4", "#9AA5BF"]);
  const coat = interpolateColors(nightMix, [0, 1], ["#365F7D", "#1E324B"]);
  const coatShade = interpolateColors(nightMix, [0, 1], ["#26465E", "#132135"]);
  const beanie = interpolateColors(nightMix, [0, 1], ["#EAB03C", "#B07B27"]);
  const scarf = interpolateColors(nightMix, [0, 1], ["#C83E32", "#88292B"]);

  return (
    <g transform={`translate(${x}, ${y}) scale(${scale * flip}, ${scale})`}>
      {/* Soft ambient contact shadow */}
      <ellipse cx={0} cy={156} rx={52} ry={12} fill="rgba(10, 8, 20, 0.34)" />

      {/* Lineless legs & boots */}
      <rect x={-22} y={96} width={18} height={50} rx={8} fill="#1E2534" />
      <rect x={6} y={96} width={18} height={50} rx={8} fill="#263042" />
      <rect x={-24} y={138} width={28} height={14} rx={7} fill="#141822" />
      <rect x={6} y={138} width={28} height={14} rx={7} fill="#181E2B" />

      {/* Lineless Coat with faceted tonal split */}
      <g transform={`translate(0, ${breathe * 0.4})`}>
        <path d="M -40 16 C -40 4, 40 4, 40 16 L 45 104 C 45 110, -45 110, -45 104 Z" fill={coat} />
        <path d="M -40 16 L -8 16 L -12 108 L -45 104 Z" fill={coatShade} />
        {/* Warm amber rim-light along front edge */}
        <path d="M 38 18 L 43 100" stroke="#F6C87E" strokeWidth={3} opacity={0.45 * (1 - nightMix * 0.5)} strokeLinecap="round" />
        {/* Shirt collar & lab pocket */}
        <polygon points="-10,12 12,12 2,42" fill="#E8DFCE" opacity={0.85} />
        <rect x={14} y={44} width={18} height={16} rx={3} fill={coatShade} />
        <rect x={17} y={36} width={5} height={12} rx={2} fill="#EAB03C" />
        {/* Scarf */}
        <rect x={-35} y={4} width={70} height={18} rx={9} fill={scarf} />
        <path d="M 12 16 L 34 46 L 20 52 L 2 18 Z" fill={scarf} />
      </g>

      {/* Lineless Head + Soft Crescent Shade + Crisp Thin Glasses */}
      <g transform={`translate(0, ${-34 + breathe})`}>
        <circle cx={0} cy={0} r={45} fill={skin} />
        <path d="M -22 -39 A 45 45 0 0 0 -22 39 A 34 45 0 0 1 -22 -39 Z" fill={skinShade} />

        {/* Knit Beanie (lineless!) */}
        <path d="M -45 -10 C -45 -50, 45 -50, 45 -10 Z" fill={beanie} />
        <path d="M -45 -10 C -45 -50, -4 -50, -4 -10 Z" fill="rgba(0,0,0,0.14)" />
        <rect x={-47} y={-18} width={94} height={16} rx={8} fill={interpolateColors(nightMix, [0, 1], ["#CE8E22", "#8E5E1A"])} />
        <circle cx={0} cy={-49} r={10} fill={beanie} />

        {/* Signature Glasses (thin editorial dark rim + lens glare) */}
        <g transform="translate(8, 2)">
          <line x1={-4} y1={0} x2={4} y2={0} stroke="#231D2B" strokeWidth={3} />
          <line x1={-32} y1={-2} x2={-46} y2={-4} stroke="#231D2B" strokeWidth={2.5} />
          <circle cx={-16} cy={0} r={14} fill="rgba(255,255,255,0.28)" stroke="#231D2B" strokeWidth={3.2} />
          <circle cx={16} cy={0} r={14} fill="rgba(255,255,255,0.28)" stroke="#231D2B" strokeWidth={3.2} />
          {/* Diagonal editorial glass glint */}
          <line x1={-22} y1={-6} x2={-12} y2={4} stroke="rgba(255,255,255,0.55)" strokeWidth={2.5} strokeLinecap="round" />
          <line x1={10} y1={-6} x2={20} y2={4} stroke="rgba(255,255,255,0.55)" strokeWidth={2.5} strokeLinecap="round" />

          {blink ? (
            <>
              <path d="M -21 1 Q -16 5 -11 1" fill="none" stroke="#231D2B" strokeWidth={2.8} strokeLinecap="round" />
              <path d="M 11 1 Q 16 5 21 1" fill="none" stroke="#231D2B" strokeWidth={2.8} strokeLinecap="round" />
            </>
          ) : (
            <>
              <circle cx={-13} cy={0} r={expression === "shocked" ? 3 : 4} fill="#1C1624" />
              <circle cx={19} cy={0} r={expression === "shocked" ? 3 : 4} fill="#1C1624" />
            </>
          )}
        </g>

        {/* Expressive Mouth */}
        <g transform="translate(8, 24)">
          {expression === "shocked" ? (
            <ellipse cx={0} cy={1} rx={6.5} ry={8.5} fill="#231D2B" />
          ) : expression === "worried" || expression === "pale" ? (
            <path d="M -8 4 Q 0 -3 8 4" fill="none" stroke="#231D2B" strokeWidth={3} strokeLinecap="round" />
          ) : (
            <path d="M -7 0 Q 0 5 7 0" fill="none" stroke="#231D2B" strokeWidth={3} strokeLinecap="round" />
          )}
        </g>
      </g>
    </g>
  );
};

/**
 * V3 Lineless Editorial Scene Engine for Episode #2 ("The 18.9 Hz Room") & future Editorial Science episodes.
 * Directly applies the 4 high-res El Silbón art-direction breakthroughs + @bitwonder beat-locked visualizers:
 *  - foil-hook: Macro vibrating steel fencing foil in vise + sunlit dust motes + BPM pulses
 *  - lab-wide: Lived-in 1980s Coventry workshop (rafters, open window w/ swaying trees, microscope, binders, chalkboard, extractor fan)
 *  - glasses-peripheral-pov: Looking through glasses rim as grey Shadow Man stands in peripheral vision & vanishes on turn!
 *  - eyeball-resonance-science: @bitwonder-style BPM-locked 5Hz -> 18.9Hz climbing frequency bar & vibrating anatomical eyeball!
 *  - fan-switch-climax: Tracking standing wave to extractor fan -> Bakelite switch OFF -> golden sunlight chord drop!
 *  - bedroom-ac-outro: Cozy moonlit modern bedroom with humming AC fan emitting subtle twilight 18.9 Hz waves!
 */
export const EditorialLab: React.FC<EditorialLabProps> = ({
  localFrame,
  globalFrame,
  durationInFrames,
  fps,
  width,
  height,
  events,
  props,
}) => {
  const mode = (props.mode as string) || "lab-wide";
  const bpm = (props.bpm as number) ?? 114;
  const t = globalFrame / fps;
  const p = localFrame / Math.max(1, durationInFrames);

  // Beat pulse (0..1 decaying every quarter-note beat at 114 BPM!)
  const beatDur = 60 / bpm;
  const beatPhase = (t % beatDur) / beatDur;
  const beatPulse = Math.exp(-beatPhase * 5.5);

  const zoomFrom = (props.zoomFrom as number) ?? 1.0;
  const zoomTo = (props.zoomTo as number) ?? 1.06;
  const zoom = interpolate(p, [0, 1], [zoomFrom, zoomTo]);

  // Subtle organic SVG film grain layer shared across all editorial modes
  const GrainOverlay = () => (
    <svg width={width} height={height} style={{ position: "absolute", inset: 0, pointerEvents: "none", opacity: 0.065 }}>
      <filter id={`edGrain-${mode}`}>
        <feTurbulence type="fractalNoise" baseFrequency="0.82" numOctaves="2" stitchTiles="stitch" />
        <feColorMatrix type="saturate" values="0" />
      </filter>
      <rect width={width} height={height} filter={`url(#edGrain-${mode})`} />
    </svg>
  );

  // =========================================================================
  // 1. MACRO HOOK: VIBRATING FENCING FOIL IN CAST-IRON VISE (18.9 Hz TREMOR!)
  // =========================================================================
  if (mode === "foil-hook") {
    const vib = Math.sin(t * 18.9 * Math.PI * 2) * 14;
    return (
      <div style={{ width, height, backgroundColor: "#1D1624", position: "relative", overflow: "hidden" }}>
        <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{ transform: `scale(${zoom})`, transformOrigin: "50% 48%" }}>
          <defs>
            <linearGradient id="warmWorkshopBg" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#35263B" />
              <stop offset="52%" stopColor="#4A3242" />
              <stop offset="100%" stopColor="#211828" />
            </linearGradient>
            <linearGradient id="sunBeam" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#F6C87E" stopOpacity="0.34" />
              <stop offset="100%" stopColor="#F6C87E" stopOpacity="0" />
            </linearGradient>
          </defs>
          <rect width={width} height={height} fill="url(#warmWorkshopBg)" />

          {/* Blurred warm laboratory shelves & sunlit window geometry in background */}
          <rect x={80} y={180} width={340} height={480} rx={8} fill="#7A5A5E" opacity={0.28} />
          <rect x={95} y={195} width={145} height={215} fill="#F2B974" opacity={0.24} />
          <rect x={260} y={195} width={145} height={215} fill="#F2B974" opacity={0.18} />
          <polygon points="80,180 420,180 960,1380 280,1380" fill="url(#sunBeam)" />

          {/* Heavy timber workbench edge */}
          <rect x={0} y={1180} width={width} height={260} fill="#4E3524" />
          <rect x={0} y={1180} width={width} height={22} fill="#6E4C34" />
          <rect x={0} y={1440} width={width} height={480} fill="#221713" />

          {/* Cast-Iron Bench Vise (lineless faceted shading!) */}
          <g transform="translate(220, 1080)">
            <rect x={-90} y={40} width={180} height={70} rx={8} fill="#2A3444" />
            <rect x={-70} y={-20} width={65} height={95} rx={6} fill="#3C4B61" />
            <rect x={5} y={-20} width={65} height={95} rx={6} fill="#242E3D" />
            <rect x={-120} y={55} width={52} height={16} rx={6} fill="#7B8BA1" />
            <circle cx={-124} cy={63} r={14} fill="#9BAAC0" />
          </g>

          {/* BPM-Synced Concentric Invisible Soundwave Rings radiating from vibrating blade */}
          {[0, 1, 2].map((i) => {
            const rp = ((t * (bpm / 60) * 0.5 + i * 0.33) % 1);
            return (
              <ellipse
                key={i}
                cx={620}
                cy={780}
                rx={70 + rp * 440}
                ry={180 + rp * 380}
                fill="none"
                stroke="#F2A65A"
                strokeWidth={3.5 * (1 - rp)}
                opacity={(1 - rp) * 0.55}
              />
            );
          })}

          {/* Gleaming Steel Fencing Foil Clamped in Vise — Vibrating with Harmonic Ghost Blur! */}
          <g transform="translate(220, 1065)">
            {/* Motion-blur ghost blades showing high-speed 18.9 Hz oscillation */}
            {[-26, -15, 15, 26].map((off, idx) => (
              <path
                key={idx}
                d={`M 0 0 Q 260 ${-160 + off * 0.7} 660 ${-480 + off}`}
                fill="none"
                stroke="#F8E7C8"
                strokeWidth={8 - Math.abs(off) * 0.14}
                opacity={0.22}
                strokeLinecap="round"
              />
            ))}
            {/* Primary vibrating steel blade */}
            <path
              d={`M 0 0 Q 260 ${-160 + vib * 0.5} 660 ${-480 + vib}`}
              fill="none"
              stroke="#E6EFF7"
              strokeWidth={9}
              strokeLinecap="round"
            />
            <path
              d={`M 0 0 Q 260 ${-160 + vib * 0.5} 660 ${-480 + vib}`}
              fill="none"
              stroke="#FFFFFF"
              strokeWidth={3}
              strokeLinecap="round"
            />
            {/* Bell guard hilt */}
            <ellipse cx={16} cy={-10} rx={26} ry={46} transform="rotate(-36 16 -10)" fill="#B8C4D4" />
            <ellipse cx={20} cy={-12} rx={16} ry={34} transform="rotate(-36 20 -12)" fill="#7A899E" />
          </g>

          {/* Floating Sunlit Dust Motes */}
          {Array.from({ length: 28 }).map((_, i) => {
            const dx = ((i * 197 + t * 18) % width);
            const dy = ((i * 313 + Math.sin(t + i) * 35) % 1350);
            return <circle key={i} cx={dx} cy={dy} r={2 + (i % 3) * 1.4} fill="#FDE6B6" opacity={0.25 + 0.35 * beatPulse} />;
          })}

          {/* Crisp Beat-Locked Frequency Pill HUD */}
          <g transform="translate(540, 215)">
            <rect x={-165} y={-32} width={330} height={64} rx={32} fill="rgba(20, 16, 34, 0.78)" />
            <circle cx={-128} cy={0} r={9 + beatPulse * 4} fill="#FF5C6C" />
            <text x={12} y={10} textAnchor="middle" fill="#FAF5EC" fontFamily="JetBrains Mono, monospace" fontSize={28} fontWeight={700} letterSpacing={3}>
              18.9 HZ // ACTIVE
            </text>
          </g>
        </svg>
        <GrainOverlay />
      </div>
    );
  }

  // =========================================================================
  // 2. LIVED-IN 1980s COVENTRY MEDICAL LAB (El Silbón 3x Detail Density!)
  // =========================================================================
  if (mode === "lab-wide") {
    const startNight = (props.initialNightMix as number) ?? 0;
    const endNight = (props.targetNightMix as number) ?? startNight;
    const shiftFrame = (props.transitionLocalFrame as number) ?? Math.floor(durationInFrames * 0.45);
    const nightMix =
      endNight !== startNight
        ? interpolate(localFrame, [shiftFrame, shiftFrame + 42], [startNight, endNight], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          })
        : startNight;

    const showShadow = Boolean(props.showShadowMan);
    const fanSpinning = props.fanSpinning !== false;
    const fanAngle = fanSpinning ? t * 420 : (props.fanStoppedAngle as number) ?? 35;
    const foilBuzz = fanSpinning ? Math.sin(t * 18.9 * Math.PI * 2) * 8 : 0;

    const wallColor = interpolateColors(nightMix, [0, 1], ["#DCD5BE", "#2B324C"]);
    const wainscotColor = interpolateColors(nightMix, [0, 1], ["#406985", "#19253B"]);
    const floorColor = interpolateColors(nightMix, [0, 1], ["#6A533C", "#1A1926"]);
    const skyColor = interpolateColors(nightMix, [0, 1], ["#89B6C9", "#0D152C"]);
    const mascotExpr = (props.mascotExpression as MascotExpression) || (nightMix > 0.5 ? "worried" : "curious");

    return (
      <div style={{ width, height, backgroundColor: "#141022", position: "relative", overflow: "hidden" }}>
        <svg
          width={width}
          height={height}
          viewBox={`0 0 ${width} ${height}`}
          style={{
            transform: `translate(${interpolate(p, [0, 1], [(props.panFrom as number) ?? -18, (props.panTo as number) ?? 18])}px, 0) scale(${zoom})`,
            transformOrigin: "50% 52%",
          }}
        >
          {/* Ceiling Timber Rafters (direct El Silbón 03_ranch_interior.png craft!) */}
          <rect x={0} y={0} width={width} height={310} fill={interpolateColors(nightMix, [0, 1], ["#463621", "#141321"])} />
          {[140, 340, 540, 740, 940].map((rx) => (
            <polygon key={rx} points={`${rx - 22},0 ${rx + 22},0 ${rx + 38},310 ${rx - 38},310`} fill="rgba(0,0,0,0.22)" />
          ))}

          {/* Main Cream Plaster Wall & Cobalt Wainscot */}
          <rect x={0} y={310} width={width} height={740} fill={wallColor} />
          <rect x={0} y={1050} width={width} height={260} fill={wainscotColor} />
          <rect x={0} y={1044} width={width} height={14} fill={interpolateColors(nightMix, [0, 1], ["#5C442E", "#1F2235"])} />
          {/* Wooden Plank Floor */}
          <rect x={0} y={1310} width={width} height={610} fill={floorColor} />
          {[1380, 1470, 1580, 1700].map((fy) => (
            <line key={fy} x1={0} y1={fy} x2={width} y2={fy} stroke="rgba(0,0,0,0.16)" strokeWidth={3} />
          ))}

          {/* Tall Workshop Window Looking Out to Swaying Trees & Coventry Sky */}
          <g transform="translate(68, 390)">
            <rect x={0} y={0} width={270} height={470} fill={skyColor} />
            {/* Swaying trees outside window */}
            <g transform={`translate(${Math.sin(t * 1.4) * 5}, 0)`}>
              <circle cx={65} cy={320} r={85} fill={interpolateColors(nightMix, [0, 1], ["#4F785B", "#152533"])} />
              <circle cx={195} cy={350} r={95} fill={interpolateColors(nightMix, [0, 1], ["#3E644C", "#0F1C29"])} />
            </g>
            {/* Window mullions */}
            <rect x={0} y={0} width={270} height={470} fill="none" stroke={interpolateColors(nightMix, [0, 1], ["#5C442E", "#1C2134"])} strokeWidth={18} />
            <line x1={135} y1={0} x2={135} y2={470} stroke={interpolateColors(nightMix, [0, 1], ["#5C442E", "#1C2134"])} strokeWidth={10} />
            <line x1={0} y1={235} x2={270} y2={235} stroke={interpolateColors(nightMix, [0, 1], ["#5C442E", "#1C2134"])} strokeWidth={10} />
          </g>

          {/* Chalkboard Covered in Acoustic Standing-Wave Formulas */}
          <g transform="translate(385, 420)">
            <rect x={0} y={0} width={350} height={240} rx={6} fill={interpolateColors(nightMix, [0, 1], ["#293D34", "#151D2B"])} />
            <rect x={-10} y={-10} width={370} height={260} rx={8} fill="none" stroke={interpolateColors(nightMix, [0, 1], ["#78573B", "#26253A"])} strokeWidth={12} />
            <path d="M 28 110 Q 100 45 175 110 T 322 110" fill="none" stroke="#F4EBD7" strokeWidth={3.5} opacity={0.75} />
            <path d="M 28 110 Q 100 175 175 110 T 322 110" fill="none" stroke="#F2A65A" strokeWidth={2.5} strokeDasharray="8 6" opacity={0.7} />
            <text x={28} y={55} fill="#F4EBD7" fontSize={20} fontFamily="JetBrains Mono, monospace" opacity={0.8}>
              f = 18.9 Hz
            </text>
            <text x={28} y={205} fill="#F2A65A" fontSize={18} fontFamily="JetBrains Mono, monospace" opacity={0.78}>
              STANDING WAVE // LAB 04
            </text>
          </g>

          {/* CHEKHOV'S GUN #2: WALL-MOUNTED INDUSTRIAL EXTRACTOR FAN + RED TOGGLE SWITCH */}
          <g transform="translate(880, 505)">
            <circle cx={0} cy={0} r={92} fill="#252C38" />
            <circle cx={0} cy={0} r={76} fill="#121720" />
            {/* Spinning blades */}
            <g transform={`rotate(${fanAngle})`}>
              {[0, 90, 180, 270].map((a) => (
                <ellipse key={a} cx={0} cy={-38} rx={18} ry={34} transform={`rotate(${a})`} fill="#59677D" />
              ))}
              <circle cx={0} cy={0} r={16} fill="#8896AC" />
            </g>
            {/* Slatted fan safety grille */}
            {[-48, -16, 16, 48].map((gy) => (
              <line key={gy} x1={-76} y1={gy} x2={76} y2={gy} stroke="#364152" strokeWidth={4} />
            ))}
            {/* Invisible standing-wave pulses radiating when fan is ON */}
            {fanSpinning && (
              <circle cx={0} cy={0} r={96 + beatPulse * 48} fill="none" stroke="#E85566" strokeWidth={3} opacity={0.42 * beatPulse} />
            )}
            {/* Vintage Switch Box right below fan */}
            <rect x={-22} y={118} width={44} height={66} rx={6} fill="#364152" />
            <rect x={-8} y={fanSpinning ? 132 : 154} width={16} height={22} rx={3} fill={fanSpinning ? "#E85566" : "#22C55E"} />
          </g>

          {/* Hanging Pendant Workshop Lamp + Warm Cone */}
          <line x1={540} y1={0} x2={540} y2={260} stroke="#1B1926" strokeWidth={5} />
          <polygon points="480,315 600,315 570,255 510,255" fill="#2A3342" />
          <polygon points="485,315 595,315 860,1310 220,1310" fill={interpolateColors(nightMix, [0, 1], ["#FCE3A6", "#8FA8D6"])} opacity={0.14} />

          {/* Heavy Wooden Workbench with Clutter: Microscope, Binders, Oscilloscope, Coffee Mug & Vibrating Fencing Foil! */}
          <g transform="translate(115, 975)">
            <rect x={0} y={0} width={850} height={36} rx={4} fill={interpolateColors(nightMix, [0, 1], ["#785437", "#2B2538"])} />
            <rect x={34} y={36} width={32} height={300} fill={interpolateColors(nightMix, [0, 1], ["#5C3E27", "#1E1B2B"])} />
            <rect x={784} y={36} width={32} height={300} fill={interpolateColors(nightMix, [0, 1], ["#5C3E27", "#1E1B2B"])} />

            {/* Brass Microscope */}
            <g transform="translate(95, -88)">
              <rect x={-26} y={76} width={52} height={12} rx={3} fill="#C6943B" />
              <path d="M 8 76 Q 28 42 8 10" fill="none" stroke="#D9A84E" strokeWidth={10} strokeLinecap="round" />
              <rect x={-16} y={-4} width={18} height={54} rx={4} transform="rotate(24 -7 23)" fill="#E3BC6B" />
            </g>

            {/* Stacked Laboratory Binders */}
            <rect x={200} y={-22} width={88} height={22} rx={2} fill="#B84B3E" />
            <rect x={208} y={-42} width={78} height={20} rx={2} fill="#3E6985" />
            <rect x={214} y={-58} width={68} height={16} rx={2} fill="#D9A84E" />

            {/* Glowing Analog Oscilloscope */}
            <g transform="translate(340, -108)">
              <rect x={0} y={0} width={148} height={108} rx={8} fill="#2A3545" />
              <rect x={14} y={14} width={96} height={68} rx={5} fill="#091D1A" />
              <path
                d={`M 20 48 Q 44 ${48 - (fanSpinning ? 22 : 2)} 62 48 T 104 48`}
                fill="none"
                stroke={fanSpinning ? "#38F2C4" : "#64748B"}
                strokeWidth={3.5}
              />
              <circle cx={128} cy={30} r={7} fill="#EAB03C" />
              <circle cx={128} cy={56} r={7} fill="#E85566" />
            </g>

            {/* CHEKHOV'S GUN #1: CLAMPED FENCING FOIL VIBRATING ON BENCH VISE */}
            <g transform="translate(650, -32)">
              <rect x={-26} y={6} width={52} height={28} rx={4} fill="#394659" />
              <line x1={0} y1={8} x2={165} y2={-95 + foilBuzz} stroke="#F4EFE6" strokeWidth={5} strokeLinecap="round" />
              {fanSpinning && (
                <>
                  <line x1={0} y1={8} x2={165} y2={-108} stroke="#F4EFE6" strokeWidth={3} opacity={0.28} />
                  <line x1={0} y1={8} x2={165} y2={-82} stroke="#F4EFE6" strokeWidth={3} opacity={0.28} />
                </>
              )}
            </g>
          </g>

          {/* Peripheral Shadow Man lurking right behind the mascot during night dread! */}
          {showShadow && (
            <g
              transform={`translate(${810 + Math.sin(t * 2) * 8}, 1030)`}
              opacity={interpolate(localFrame, [15, 55], [0, 0.88], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })}
            >
              <ellipse cx={0} cy={-70} rx={95} ry={210} fill="rgba(22, 14, 38, 0.65)" />
              <path d="M -72 190 C -68 20, -40 -28, 0 -28 C 40 -28, 68 20, 72 190 Z" fill="#1C152B" />
              <ellipse cx={0} cy={-86} rx={36} ry={48} fill="#2A223D" />
              <circle cx={-12} cy={-90} r={4.5} fill="#FAF5EC" opacity={0.78} />
              <circle cx={12} cy={-90} r={4.5} fill="#FAF5EC" opacity={0.78} />
            </g>
          )}

          {/* Lineless Editorial Mascot Working in the Coventry Lab */}
          <LinelessMascot
            t={t}
            x={(props.mascotX as number) ?? 420}
            y={1210}
            scale={1.36}
            facing={(props.mascotFacing as "right" | "left") ?? "right"}
            expression={mascotExpr}
            nightMix={nightMix}
          />
        </svg>
        <GrainOverlay />
      </div>
    );
  }

  // =========================================================================
  // 3. PERIPHERAL VISION POV: SHADOW MAN AT GLASSES RIM -> VANISHES ON TURN!
  // =========================================================================
  if (mode === "glasses-peripheral-pov") {
    const turnP = interpolate(p, [0.55, 0.85], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
    const worldPanX = interpolate(turnP, [0, 1], [0, -240]);
    const shadowAlpha = interpolate(turnP, [0, 0.45, 0.75], [0.92, 0.4, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

    return (
      <div style={{ width, height, backgroundColor: "#0E0C1A", position: "relative", overflow: "hidden" }}>
        <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`}>
          {/* Blurry dark midnight lab background panning as head turns */}
          <g transform={`translate(${worldPanX}, 0)`}>
            <rect x={-100} y={0} width={1500} height={height} fill="#1A1D33" />
            <rect x={-100} y={1150} width={1500} height={770} fill="#121424" />
            {/* Blurry workshop shelves */}
            <rect x={140} y={480} width={320} height={580} fill="#232945" rx={8} />
            <rect x={540} y={520} width={280} height={200} fill="#162133" rx={8} />

            {/* TALL SMOKY GREY SHADOW MAN STANDING MOTIONLESS AT RIGHT PERIPHERY */}
            <g transform={`translate(930, 860) scale(${1 + Math.sin(t * 18.9) * 0.012})`} opacity={shadowAlpha}>
              <ellipse cx={0} cy={0} rx={155} ry={340} fill="rgba(115, 108, 145, 0.25)" />
              <path d="M -115 360 C -105 40, -64 -55, 0 -55 C 64 -55, 105 40, 115 360 Z" fill="#28233B" />
              <path d="M -52 -135 L -40 -215 L 0 -232 L 40 -215 L 52 -135 L 30 -35 L 0 -20 L -30 -35 Z" fill="#5A556E" />
              <circle cx={-18} cy={-138} r={6} fill="#FAF5EC" opacity={0.85} />
              <circle cx={18} cy={-138} r={6} fill="#FAF5EC" opacity={0.85} />
            </g>
          </g>

          {/* Dark Round Glasses Rim Frame Foreground Mask (POV!) */}
          <path
            d="M 0 0 H 1080 V 1920 H 0 Z M 305 870 m -260, 0 a 260,260 0 1,0 520,0 a 260,260 0 1,0 -520,0 M 775 870 m -260, 0 a 260,260 0 1,0 520,0 a 260,260 0 1,0 -520,0"
            fill="#07060F"
            fillRule="evenodd"
            opacity={0.88}
          />
          <circle cx={305} cy={870} r={260} fill="none" stroke="#2D263D" strokeWidth={22} />
          <circle cx={775} cy={870} r={260} fill="none" stroke="#2D263D" strokeWidth={22} />

          {/* Status Text */}
          <text x={540} y={320} textAnchor="middle" fill={shadowAlpha > 0.2 ? "#FF5C6C" : "#B9A9C2"} fontFamily="JetBrains Mono, monospace" fontSize={28} fontWeight={700} letterSpacing={5}>
            {shadowAlpha > 0.2 ? "PERIPHERAL VISION // MOTION DETECTED" : "DIRECT GAZE // NOTHING THERE"}
          </text>
        </svg>
        <GrainOverlay />
      </div>
    );
  }

  // =========================================================================
  // 4. @bitwonder SIGNATURE MOMENT: CLIMBING 5 HZ -> 18.9 HZ EYEBALL RESONANCE!
  // =========================================================================
  if (mode === "eyeball-resonance-science") {
    const hz = interpolate(p, [0.06, 0.88], [5.0, 18.9], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
    const isResonant = hz >= 17.5;
    const eyeVibX = isResonant ? Math.sin(t * 18.9 * Math.PI * 2) * 9 : Math.sin(t * hz * 4) * 2;
    const eyeVibY = isResonant ? Math.cos(t * 18.9 * Math.PI * 2) * 5 : 0;

    return (
      <div style={{ width, height, backgroundColor: "#120F22", position: "relative", overflow: "hidden" }}>
        <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`}>
          {/* @bitwonder Crisp Retro-Scientific Perspective Grid */}
          <g opacity={0.22}>
            {Array.from({ length: 18 }).map((_, i) => (
              <line key={`h${i}`} x1={0} y1={i * 110} x2={width} y2={i * 110} stroke="#F2A65A" strokeWidth={1.5} />
            ))}
            {Array.from({ length: 12 }).map((_, i) => (
              <line key={`v${i}`} x1={i * 100} y1={0} x2={i * 100} y2={height} stroke="#F2A65A" strokeWidth={1.5} />
            ))}
          </g>

          {/* Header & Giant Climbing Frequency Digital Readout */}
          <text x={540} y={195} textAnchor="middle" fill="#B9A9C2" fontFamily="JetBrains Mono, monospace" fontSize={24} fontWeight={700} letterSpacing={6}>
            HUMAN EYEBALL RESONANT FREQUENCY
          </text>
          <text
            x={540}
            y={310}
            textAnchor="middle"
            fill={isResonant ? "#FF5C6C" : "#F2A65A"}
            fontFamily="Montserrat, sans-serif"
            fontSize={108}
            fontWeight={900}
          >
            {hz.toFixed(1)} Hz
          </text>

          {/* Anatomical Lineless Editorial Cross-Section of Human Eyeball Vibrating! */}
          <g transform={`translate(${540 + eyeVibX}, ${710 + eyeVibY})`}>
            {/* Expanding Beat-Locked Resonance Halos */}
            {[0, 1, 2].map((r) => (
              <circle
                key={r}
                cx={0}
                cy={0}
                r={185 + r * 52 + beatPulse * 24}
                fill="none"
                stroke={isResonant ? "#FF5C6C" : "#4B86A3"}
                strokeWidth={4 - r}
                opacity={(isResonant ? 0.65 : 0.35) * (1 - r * 0.25)}
              />
            ))}
            {/* Sclera & Optic Nerve */}
            <path d="M 155 -35 L 285 -46 L 285 46 L 155 35 Z" fill="#D8A79E" />
            <circle cx={0} cy={0} r={175} fill="#F4EDE0" />
            <circle cx={8} cy={0} r={150} fill="#E6D9C5" />
            {/* Cornea & Glowing Iris */}
            <ellipse cx={-148} cy={0} rx={36} ry={82} fill="#6CA9C7" opacity={0.85} />
            <ellipse cx={-162} cy={0} rx={16} ry={42} fill="#181226" />
            {/* Retina Projection Showing Ghostly Silhouette Mirage at 18.9 Hz! */}
            <path
              d="M 110 -105 A 138 138 0 0 1 110 105"
              fill="none"
              stroke={isResonant ? "#FF5C6C" : "#F2A65A"}
              strokeWidth={12}
              strokeLinecap="round"
            />
            {isResonant && (
              <text x={0} y={12} textAnchor="middle" fill="#FF5C6C" fontFamily="Montserrat, sans-serif" fontSize={34} fontWeight={900} letterSpacing={4}>
                OPTICAL SMEAR
              </text>
            )}
          </g>

          {/* @bitwonder Climbing 16-Bar Equalizer / Frequency Ladder (Synced to Arpeggio!) */}
          <g transform="translate(110, 1080)">
            {Array.from({ length: 16 }).map((_, idx) => {
              const barHz = 5 + idx * (14 / 15);
              const lit = hz >= barHz;
              const h = 48 + idx * 13 + (lit ? beatPulse * 26 : 0);
              const col = idx > 12 ? "#FF5C6C" : idx > 8 ? "#F2A65A" : "#4B86A3";
              return (
                <rect
                  key={idx}
                  x={idx * 55}
                  y={250 - h}
                  width={38}
                  height={h}
                  rx={6}
                  fill={lit ? col : "rgba(255,255,255,0.08)"}
                />
              );
            })}
            <text x={0} y={295} fill="#B9A9C2" fontFamily="JetBrains Mono, monospace" fontSize={22}>
              5.0 Hz
            </text>
            <text x={860} y={295} textAnchor="end" fill="#FF5C6C" fontFamily="JetBrains Mono, monospace" fontSize={24} fontWeight={700}>
              18.9 Hz · RESONANCE LOCK
            </text>
          </g>
        </svg>
        <GrainOverlay />
      </div>
    );
  }

  // =========================================================================
  // 5. CLIMAX FAN SWITCH -> CUT-TO-SILENCE -> GOLDEN SUNLIGHT CHORD DROP!
  // =========================================================================
  if (mode === "fan-switch-climax") {
    const flipFrame = (props.switchFlipLocalFrame as number) ?? Math.floor(durationInFrames * 0.36);
    const isOff = localFrame >= flipFrame;
    const dropT = spring({ frame: Math.max(0, localFrame - (flipFrame + 28)), fps, config: { damping: 14, stiffness: 110 } });
    const bgCol = interpolateColors(dropT, [0, 1], ["#191B30", "#E8C382"]);
    const fanRot = isOff
      ? flipFrame * 7 + interpolate(localFrame - flipFrame, [0, 40], [0, 95], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })
      : localFrame * 7;

    return (
      <div style={{ width, height, backgroundColor: bgCol, position: "relative", overflow: "hidden" }}>
        <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`}>
          <rect width={width} height={height} fill={bgCol} />

          {/* Sunburst Golden Rays Blooming on the @bitwonder Chord Drop! */}
          {dropT > 0.02 && (
            <g transform="translate(540, 740)" opacity={dropT * 0.55}>
              {Array.from({ length: 12 }).map((_, i) => (
                <polygon
                  key={i}
                  points="0,0 -48,-950 48,-950"
                  transform={`rotate(${i * 30 + t * 8})`}
                  fill="#FFF3D1"
                />
              ))}
            </g>
          )}

          {/* Industrial Fan Decelerating to Dead Stop */}
          <g transform="translate(540, 520)">
            <circle cx={0} cy={0} r={195} fill="#252C38" />
            <circle cx={0} cy={0} r={164} fill="#121720" />
            <g transform={`rotate(${fanRot})`}>
              {[0, 90, 180, 270].map((a) => (
                <ellipse key={a} cx={0} cy={-80} rx={36} ry={72} transform={`rotate(${a})`} fill="#6A7A94" />
              ))}
              <circle cx={0} cy={0} r={34} fill="#9BAAC0" />
            </g>
          </g>

          {/* Heavy Vintage Bakelite Toggle Switch Snapping OFF */}
          <g transform="translate(540, 980)">
            <rect x={-120} y={-150} width={240} height={300} rx={24} fill="#2D3748" />
            <rect x={-88} y={-115} width={176} height={230} rx={16} fill="#1A202C" />
            {/* Switch lever snapping down */}
            <rect
              x={-48}
              y={isOff ? 12 : -84}
              width={96}
              height={76}
              rx={12}
              fill={isOff ? "#22C55E" : "#E85566"}
            />
            <text x={0} y={-172} textAnchor="middle" fill={dropT > 0.4 ? "#231B14" : "#FAF5EC"} fontFamily="JetBrains Mono, monospace" fontSize={32} fontWeight={700} letterSpacing={5}>
              {isOff ? "EXTRACTOR FAN // OFF" : "EXTRACTOR FAN // 18.9 HZ"}
            </text>
          </g>

          {/* Mascot celebrating clarity on Chord Drop! */}
          {dropT > 0.2 && (
            <g opacity={dropT}>
              <text x={540} y={1340} textAnchor="middle" fill="#231B14" fontFamily="Montserrat, sans-serif" fontSize={44} fontWeight={900} letterSpacing={4}>
                THE GHOST VANISHED
              </text>
            </g>
          )}
        </svg>
        <GrainOverlay />
      </div>
    );
  }

  // =========================================================================
  // 6. PLAYFUL-EERIE TWIST OUTRO: MODERN MOONLIT BEDROOM + HUMMING AC FAN!
  // =========================================================================
  return (
    <div style={{ width, height, backgroundColor: "#0E1021", position: "relative", overflow: "hidden" }}>
      <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{ transform: `scale(${zoom})`, transformOrigin: "50% 48%" }}>
        {/* Moonlit Bedroom Wall & Floor */}
        <rect width={width} height={1340} fill="#1B2038" />
        <rect y={1340} width={width} height={580} fill="#111424" />

        {/* Moonlit Window with Crescent Moon & Gently Swaying Sheer Curtains */}
        <g transform="translate(110, 340)">
          <rect width={330} height={520} rx={6} fill="#0C1329" />
          <circle cx={225} cy={135} r={44} fill="#F4E7C8" />
          <circle cx={242} cy={124} r={38} fill="#0C1329" />
          {/* Moonbeam across room */}
          <polygon points="0,520 330,520 620,1340 160,1340" fill="#A9C4EB" opacity={0.1} />
          {/* Curtains */}
          <path d={`M 0 0 L 90 0 Q ${75 + Math.sin(t * 1.4) * 14} 260 110 520 L 0 520 Z`} fill="#2E3659" opacity={0.85} />
          <path d={`M 330 0 L 240 0 Q ${255 - Math.sin(t * 1.4) * 14} 260 220 520 L 330 520 Z`} fill="#2E3659" opacity={0.85} />
        </g>

        {/* Wall-Mounted Modern AC Unit Humming Quietly + Concentric 18.9 Hz Waves! */}
        <g transform="translate(580, 390)">
          {[0, 1, 2].map((i) => {
            const rp = ((t * 0.65 + i * 0.33) % 1);
            return (
              <circle
                key={i}
                cx={185}
                cy={75}
                r={55 + rp * 420}
                fill="none"
                stroke="#F2A65A"
                strokeWidth={3.5 * (1 - rp)}
                opacity={(1 - rp) * 0.5}
              />
            );
          })}
          <rect x={0} y={0} width={370} height={124} rx={18} fill="#36415E" />
          <rect x={16} y={76} width={338} height={26} rx={6} fill="#1A2036" />
          {/* Glowing green power LED */}
          <circle cx={332} cy={42} r={7} fill="#38F2C4" opacity={0.55 + 0.45 * beatPulse} />
        </g>

        {/* Bedside Nightstand & Glowing Digital Clock (02:14) */}
        <g transform="translate(170, 1140)">
          <rect x={0} y={0} width={190} height={200} rx={8} fill="#2B2438" />
          <rect x={28} y={-48} width={132} height={48} rx={6} fill="#14111F" />
          <text x={94} y={-15} textAnchor="middle" fill="#FF5C6C" fontFamily="JetBrains Mono, monospace" fontSize={28} fontWeight={700}>
            02:14
          </text>
        </g>

        {/* Mascot Sitting Up Looking Slowly Toward the Dark Corner */}
        <LinelessMascot t={t} x={560} y={1210} scale={1.34} facing="right" expression="worried" nightMix={0.85} />
      </svg>
      <GrainOverlay />
    </div>
  );
};
