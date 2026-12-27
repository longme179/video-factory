import React from "react";
import type { LabTelemetryFrame, LabTimeline, OrganRotorConfig } from "./types";

interface RotorWheelProps {
  cx: number;
  cy: number;
  radius: number;
  holes: number;
  angleDeg: number;
  color: string;
  glow: number; // 0..1
  label: string;
  noteLabel?: string;
  showPortFlash?: boolean;
  speedBlur?: number; // 0..1
}

/**
 * Detailed 2.5D machined mechanical siren rotor + slotted stator ring.
 * Spinning inner rotor blades align with outer stator ports -> incandescent glow & radial bloom!
 */
const RotorWheel: React.FC<RotorWheelProps> = ({
  cx,
  cy,
  radius,
  holes,
  angleDeg,
  color,
  glow,
  label,
  noteLabel,
  showPortFlash = true,
  speedBlur = 0,
}) => {
  const outerR = radius;
  const portOuterR = radius * 0.84;
  const portInnerR = radius * 0.48;
  const hubR = radius * 0.34;
  const activeAlpha = Math.max(0, Math.min(1, glow));

  // Build radial stator port wedges
  const portIndices = Array.from({ length: holes }, (_, i) => i);
  const stepRad = (Math.PI * 2) / holes;
  const slotSpan = stepRad * (holes <= 12 ? 0.44 : holes <= 18 ? 0.48 : 0.50);

  const makeWedge = (startA: number, endA: number, rIn: number, rOut: number) => {
    const x1 = Math.cos(startA) * rIn;
    const y1 = Math.sin(startA) * rIn;
    const x2 = Math.cos(startA) * rOut;
    const y2 = Math.sin(startA) * rOut;
    const x3 = Math.cos(endA) * rOut;
    const y3 = Math.sin(endA) * rOut;
    const x4 = Math.cos(endA) * rIn;
    const y4 = Math.sin(endA) * rIn;
    return `M ${x1.toFixed(1)} ${y1.toFixed(1)} L ${x2.toFixed(1)} ${y2.toFixed(1)} A ${rOut} ${rOut} 0 0 1 ${x3.toFixed(1)} ${y3.toFixed(1)} L ${x4.toFixed(1)} ${y4.toFixed(1)} A ${rIn} ${rIn} 0 0 0 ${x1.toFixed(1)} ${y1.toFixed(1)} Z`;
  };

  const gradId = `rotorBloom_${label}_${Math.round(cx)}_${Math.round(cy)}`;
  const metalId = `rotorMetal_${label}_${Math.round(cx)}_${Math.round(cy)}`;

  return (
    <g transform={`translate(${cx}, ${cy})`}>
      <defs>
        <radialGradient id={gradId} cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor={color} stopOpacity={0.75 * activeAlpha} />
          <stop offset="55%" stopColor={color} stopOpacity={0.28 * activeAlpha} />
          <stop offset="100%" stopColor={color} stopOpacity={0} />
        </radialGradient>
        <radialGradient id={metalId} cx="35%" cy="28%" r="72%">
          <stop offset="0%" stopColor="#6D6A62" />
          <stop offset="48%" stopColor="#3B3A37" />
          <stop offset="88%" stopColor="#232325" />
          <stop offset="100%" stopColor="#141518" />
        </radialGradient>
      </defs>

      {/* Outer ambient halo bloom when singing / puffing */}
      {activeAlpha > 0.03 && (
        <circle r={outerR * (1.28 + 0.16 * activeAlpha)} fill={`url(#${gradId})`} />
      )}

      {/* Heavy cast-metal stator housing */}
      <circle
        r={outerR}
        fill={`url(#${metalId})`}
        stroke={activeAlpha > 0.15 ? color : "rgba(255,255,255,0.16)"}
        strokeOpacity={activeAlpha > 0.15 ? 0.45 + 0.45 * activeAlpha : 1}
        strokeWidth={Math.max(2, radius * 0.025)}
      />

      {/* Bevel ring & 4 mounting bolts */}
      <circle
        r={outerR * 0.91}
        fill="none"
        stroke="rgba(0,0,0,0.48)"
        strokeWidth={Math.max(2, radius * 0.02)}
      />
      {[45, 135, 225, 315].map((deg) => {
        const rad = (deg * Math.PI) / 180;
        const bx = Math.cos(rad) * outerR * 0.935;
        const by = Math.sin(rad) * outerR * 0.935;
        return (
          <circle
            key={deg}
            cx={bx}
            cy={by}
            r={Math.max(2.2, radius * 0.026)}
            fill="#1D1E20"
            stroke="rgba(255,255,255,0.18)"
            strokeWidth={0.8}
          />
        );
      })}

      {/* Dark recessed stator cavity */}
      <circle r={portOuterR + 3} fill="#0F1115" stroke="rgba(255,255,255,0.08)" strokeWidth={1.5} />

      {/* Stationary glowing chamber ports */}
      <g>
        {portIndices.map((idx) => {
          const a0 = idx * stepRad - slotSpan / 2;
          const a1 = a0 + slotSpan;
          return (
            <path
              key={idx}
              d={makeWedge(a0, a1, portInnerR, portOuterR)}
              fill={color}
              fillOpacity={0.14 + (showPortFlash ? 0.78 * activeAlpha : 0.48 * activeAlpha)}
            />
          );
        })}
      </g>

      {/* Spinning dark mechanical rotor chopper blades (exact angleDeg from physics integral!) */}
      <g transform={`rotate(${angleDeg.toFixed(1)})`}>
        {speedBlur < 0.72 ? (
          portIndices.map((idx) => {
            const a0 = idx * stepRad + slotSpan * 0.42;
            const a1 = a0 + (stepRad - slotSpan * 0.84);
            return (
              <path
                key={idx}
                d={makeWedge(a0, a1, portInnerR - 2, portOuterR + 1)}
                fill="#14161B"
                fillOpacity={1 - speedBlur * 0.65}
                stroke="rgba(255,255,255,0.08)"
                strokeWidth={0.8}
              />
            );
          })
        ) : (
          /* High-RPM motion-blur ring streaks (> 150 Hz) */
          <>
            <circle
              r={(portInnerR + portOuterR) / 2}
              fill="none"
              stroke={color}
              strokeWidth={portOuterR - portInnerR}
              strokeOpacity={0.22 + 0.35 * activeAlpha}
              strokeDasharray={`${Math.max(6, radius * 0.14)} ${Math.max(4, radius * 0.08)}`}
            />
            <circle
              r={(portInnerR + portOuterR) / 2}
              fill="none"
              stroke="#FFF6DF"
              strokeWidth={(portOuterR - portInnerR) * 0.25}
              strokeOpacity={0.18 * activeAlpha}
              strokeDasharray={`${Math.max(12, radius * 0.28)} ${Math.max(10, radius * 0.22)}`}
            />
          </>
        )}
      </g>

      {/* Center machined brass/steel hub with stamped hole count */}
      <circle r={hubR + 4} fill="#0D0F13" />
      <circle
        r={hubR}
        fill="#D6C9B0"
        stroke={activeAlpha > 0.25 ? "#FFF5DB" : "#7D7567"}
        strokeWidth={Math.max(1.5, radius * 0.02)}
      />
      <circle r={hubR * 0.84} fill="none" stroke="rgba(20,20,22,0.22)" strokeWidth={1.2} />
      <text
        x={0}
        y={radius * 0.11}
        textAnchor="middle"
        fill="#15171A"
        fontFamily="'JetBrains Mono', monospace"
        fontWeight={800}
        fontSize={Math.round(radius * 0.31)}
      >
        {label}
      </text>

      {/* Optional musical note readout underneath rotor (Act 4 Organ) */}
      {noteLabel && (
        <text
          x={0}
          y={outerR + 30}
          textAnchor="middle"
          fill={activeAlpha > 0.08 ? color : "rgba(210, 218, 226, 0.42)"}
          fontFamily="'JetBrains Mono', monospace"
          fontWeight={700}
          fontSize={22}
          letterSpacing={1.5}
          style={activeAlpha > 0.15 ? { filter: `drop-shadow(0 0 8px ${color})` } : undefined}
        >
          {noteLabel}
        </text>
      )}
    </g>
  );
};

interface SirenLabStageProps {
  timeline: LabTimeline;
  frameIndex: number;
  current: LabTelemetryFrame;
}

export const SirenLabStage: React.FC<SirenLabStageProps> = ({
  timeline,
  frameIndex,
  current,
}) => {
  const fps = timeline.fps || 60;
  const ts = frameIndex / fps;
  const isExterior = current.p === "exterior-wail" || current.p === "exterior-spindown";

  if (isExterior) {
    // Foggy dusk exterior with rotating mechanical dual-horn tornado siren on utility pole
    const isSpindown = current.p === "exterior-spindown";
    const turretYaw = Math.sin(ts * 1.15) * 18;
    const beaconPulse = isSpindown
      ? Math.max(0.08, (1 - (ts - 62) / 3.8) * (0.5 + 0.5 * Math.sin(ts * 14)))
      : 0.45 + 0.55 * Math.sin(ts * 7.5);
    const waveR1 = ((ts * 180) % 260) + 55;
    const waveR2 = (((ts + 0.65) * 180) % 260) + 55;
    const lampFlicker = isSpindown ? 0.55 + 0.35 * Math.sin(ts * 29) : 0.94 + 0.06 * Math.sin(ts * 9);

    return (
      <svg width={1080} height={1920} viewBox="0 0 1080 1920" style={{ position: "absolute", inset: 0 }}>
        <defs>
          <linearGradient id="nightFogSky" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#040608" />
            <stop offset="28%" stopColor="#0D1216" />
            <stop offset="56%" stopColor="#1B2222" />
            <stop offset="76%" stopColor="#121617" />
            <stop offset="100%" stopColor="#050607" />
          </linearGradient>
          <radialGradient id="streetLampCone" cx="50%" cy="0%" r="90%">
            <stop offset="0%" stopColor="#FFBC5A" stopOpacity={0.55 * lampFlicker} />
            <stop offset="45%" stopColor="#D68A38" stopOpacity={0.18 * lampFlicker} />
            <stop offset="100%" stopColor="#D68A38" stopOpacity={0} />
          </radialGradient>
          <radialGradient id="beaconGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FF3B47" stopOpacity={0.95 * beaconPulse} />
            <stop offset="35%" stopColor="#D82230" stopOpacity={0.38 * beaconPulse} />
            <stop offset="100%" stopColor="#D82230" stopOpacity={0} />
          </radialGradient>
          <radialGradient id="moonGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#DCE6EC" stopOpacity={0.55} />
            <stop offset="35%" stopColor="#9AB0BC" stopOpacity={0.18} />
            <stop offset="100%" stopColor="#9AB0BC" stopOpacity={0} />
          </radialGradient>
        </defs>

        {/* Deep foggy twilight sky */}
        <rect width={1080} height={1920} fill="url(#nightFogSky)" />

        {/* Misty moon in upper left */}
        <circle cx={245} cy={275} r={85} fill="url(#moonGlow)" />
        <circle cx={245} cy={275} r={18} fill="#B8C8CE" opacity={0.58} />

        {/* Drifting night fog strata */}
        <rect
          x={-120 + Math.sin(ts * 0.25) * 45}
          y={760}
          width={1320}
          height={210}
          fill="#28322F"
          opacity={0.28}
        />
        <rect
          x={-120 - Math.sin(ts * 0.18) * 55}
          y={940}
          width={1320}
          height={260}
          fill="#1D2421"
          opacity={0.35}
        />

        {/* Distant dark pine tree skyline */}
        <path
          d="M 0 1320 L 40 1190 L 72 1300 L 118 1140 L 160 1280 L 210 1165 L 265 1295 L 330 1180 L 385 1300 L 460 1195 L 540 1310 L 635 1170 L 710 1290 L 790 1150 L 860 1285 L 935 1160 L 1015 1275 L 1080 1175 L 1080 1920 L 0 1920 Z"
          fill="#0B0E0F"
        />

        {/* Distant bird silhouettes fleeing the siren wail */}
        {[
          { x: 650 + ts * 36, y: 690 - Math.sin(ts * 4) * 14, s: 1.0 },
          { x: 745 + ts * 28, y: 660 + Math.cos(ts * 5) * 10, s: 0.78 },
          { x: 815 + ts * 22, y: 718 - Math.sin(ts * 6 + 1) * 9, s: 0.65 },
        ].map((b, i) => {
          const bx = ((b.x % 1200) + 1200) % 1200 - 60;
          const flap = Math.sin(ts * 12 + i * 2) * 5;
          return (
            <path
              key={i}
              d={`M ${bx - 16 * b.s} ${b.y + flap} Q ${bx - 6 * b.s} ${b.y - 8 * b.s} ${bx} ${b.y} Q ${bx + 6 * b.s} ${b.y - 8 * b.s} ${bx + 16 * b.s} ${b.y + flap}`}
              fill="none"
              stroke="#0E1214"
              strokeWidth={3.2}
              strokeLinecap="round"
            />
          );
        })}

        {/* Warm sodium streetlamp on left with volumetric fog cone */}
        <g>
          <polygon
            points="214,1048 48,1540 375,1540"
            fill="url(#streetLampCone)"
          />
          <rect x={165} y={1035} width={11} height={620} fill="#141819" transform="rotate(-7, 170, 1035)" />
          <rect x={168} y={1036} width={120} height={8} fill="#181C1E" />
          <circle cx={216} cy={1048} r={26} fill="#FFB957" opacity={0.32 * lampFlicker} />
          <circle cx={216} cy={1048} r={8.5} fill="#FFE9B8" opacity={0.95 * lampFlicker} />
        </g>

        {/* Sagging utility power lines */}
        <path d="M -20 915 Q 260 965 540 895 Q 810 955 1100 905" fill="none" stroke="#101315" strokeWidth={3.5} />
        <path d="M -20 955 Q 260 1005 540 935 Q 810 995 1100 945" fill="none" stroke="#0C0F11" strokeWidth={2.4} />

        {/* Acoustic pressure wave rings pulsing off the horn mouth */}
        {current.amp > 0.08 && (
          <g opacity={Math.min(0.65, current.amp * 0.72)}>
            <circle
              cx={672 + turretYaw * 0.4}
              cy={718}
              r={waveR1}
              fill="none"
              stroke="#E8A849"
              strokeWidth={2.5}
              strokeOpacity={Math.max(0, 1 - waveR1 / 315) * 0.45}
            />
            <circle
              cx={672 + turretYaw * 0.4}
              cy={718}
              r={waveR2}
              fill="none"
              stroke="#E2534B"
              strokeWidth={2}
              strokeOpacity={Math.max(0, 1 - waveR2 / 315) * 0.35}
            />
          </g>
        )}

        {/* Main Wooden Utility Pole + Crossarm + Transformer Box */}
        <rect x={516} y={780} width={48} height={1060} fill="#161412" />
        <rect x={516} y={780} width={10} height={1060} fill="#25211C" opacity={0.45} />
        {/* Wooden crossarm */}
        <rect x={402} y={880} width={276} height={24} rx={3} fill="#1B1916" />
        {/* Insulators */}
        {[428, 468, 612, 652].map((ix) => (
          <rect key={ix} x={ix - 6} y={864} width={12} height={18} rx={3} fill="#2B3033" />
        ))}
        {/* Control relay box on pole */}
        <rect x={495} y={972} width={88} height={116} rx={4} fill="#1D2226" stroke="#2D353B" strokeWidth={2} />
        <circle cx={562} cy={996} r={4.5} fill={isSpindown ? "#E2534B" : "#5CC08C"} opacity={beaconPulse} />

        {/* 2.5D Mechanical Dual-Horn Tornado Siren Turret */}
        <g transform={`translate(540, 765) rotate(${(turretYaw * 0.25).toFixed(2)})`}>
          {/* Red aviation beacon glow */}
          <circle cx={0} cy={-62} r={82} fill="url(#beaconGlow)" />
          <rect x={-7} y={-55} width={14} height={20} fill="#25272A" />
          <circle cx={0} cy={-60} r={9} fill="#FF4B55" opacity={0.4 + 0.6 * beaconPulse} />
          <circle cx={0} cy={-60} r={4.5} fill="#FFD6D8" opacity={beaconPulse} />

          {/* Rear counterweight / secondary horn (angled left-back) */}
          <g transform="rotate(-14)">
            <path d="M -28 -20 L -165 -55 L -165 55 L -28 24 Z" fill="#2A2926" stroke="#141516" strokeWidth={3} />
            <ellipse cx={-165} cy={0} rx={24} ry={56} fill="#181715" stroke="#36342F" strokeWidth={3} />
          </g>

          {/* Center motor stator drum */}
          <rect x={-46} y={-44} width={92} height={88} rx={12} fill="#25282B" stroke="#3E4347" strokeWidth={2.5} />
          <circle cx={0} cy={0} r={24} fill="#16181A" stroke="#383C40" strokeWidth={2} />

          {/* Front massive exponential acoustic horn (angled right-up) */}
          <g transform="rotate(-18)">
            <path
              d="M 28 -22 Q 115 -34 190 -92 L 190 92 Q 115 34 28 22 Z"
              fill="#3A3731"
              stroke="#171615"
              strokeWidth={3}
            />
            {/* Warm rim light from beacon & streetlamp */}
            <path d="M 32 -19 Q 115 -30 186 -85" fill="none" stroke="#6E6659" strokeWidth={3} opacity={0.65} />
            {/* Horn mouth opening with dark crimson interior mesh */}
            <ellipse cx={190} cy={0} rx={44} ry={92} fill="#231214" stroke="#4D4840" strokeWidth={4} />
            <ellipse cx={186} cy={0} rx={34} ry={74} fill="#36181A" opacity={0.85} />
            {/* Protective metal grille lines */}
            {[-48, -24, 0, 24, 48].map((gy) => (
              <line key={gy} x1={156} y1={gy} x2={218} y2={gy} stroke="#190E10" strokeWidth={2.5} opacity={0.8} />
            ))}
          </g>
        </g>
      </svg>
    );
  }

  // =========================================================================
  // INTERIOR ANALOG ACOUSTIC LAB BAY (Acts 2, 3, 4)
  // =========================================================================
  const isSingle = current.p === "single-rotor";
  const isDual = current.p === "dual-rotor";
  const isOrgan = current.p === "organ-8rotor";

  // Smooth speed blur factor for Acts 2 & 3
  const speedBlurSingle = Math.max(0, Math.min(1, (current.cy - 0.45) / 0.42));

  return (
    <svg width={1080} height={1920} viewBox="0 0 1080 1920" style={{ position: "absolute", inset: 0 }}>
      <defs>
        <linearGradient id="labWallBg" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#07080A" />
          <stop offset="20%" stopColor="#141412" />
          <stop offset="52%" stopColor="#1B1A16" />
          <stop offset="80%" stopColor="#0D0E10" />
          <stop offset="100%" stopColor="#050608" />
        </linearGradient>
        <radialGradient id="spotWarm" cx="50%" cy="0%" r="85%">
          <stop offset="0%" stopColor="#FFE6B3" stopOpacity={0.34} />
          <stop offset="45%" stopColor="#B89B6B" stopOpacity={0.11} />
          <stop offset="100%" stopColor="#000000" stopOpacity={0} />
        </radialGradient>
      </defs>

      {/* Dark industrial steel test bay wall */}
      <rect width={1080} height={1920} fill="url(#labWallBg)" />

      {/* Subtle architectural steel panel seams */}
      {[180, 360, 540, 720, 900].map((x) => (
        <line key={x} x1={x} y1={240} x2={x} y2={1380} stroke="rgba(255,255,255,0.035)" strokeWidth={2} />
      ))}
      {[520, 840, 1140].map((y) => (
        <line key={y} x1={0} y1={y} x2={1080} y2={y} stroke="rgba(255,255,255,0.035)" strokeWidth={2} />
      ))}

      {/* Overhead studio tungsten spotlight cones */}
      {isSingle && (
        <g>
          <polygon points="540,260 220,1260 860,1260" fill="url(#spotWarm)" />
          <ellipse cx={540} cy={320} rx={52} ry={16} fill="#FFF0CF" opacity={0.35} />
        </g>
      )}
      {isDual && (
        <g>
          <polygon points="315,260 70,1260 560,1260" fill="url(#spotWarm)" />
          <polygon points="765,260 520,1260 1010,1260" fill="url(#spotWarm)" />
          <ellipse cx={315} cy={320} rx={42} ry={14} fill="#FFF0CF" opacity={0.32} />
          <ellipse cx={765} cy={320} rx={42} ry={14} fill="#FFF0CF" opacity={0.32} />
        </g>
      )}
      {isOrgan && (
        <g>
          {[148, 410, 670, 932].map((sx) => (
            <g key={sx}>
              <polygon points={`${sx},290 ${sx - 150},1220 ${sx + 150},1220`} fill="url(#spotWarm)" opacity={0.75} />
              <ellipse cx={sx} cy={330} rx={30} ry={12} fill="#FFF2D6" opacity={0.45} />
            </g>
          ))}
        </g>
      )}

      {/* === ACT 2: SINGLE MACRO 10-HOLE ROTOR === */}
      {isSingle && (
        <g>
          {/* Faint neighbor bay silhouettes for depth */}
          <circle cx={-12} cy={795} r={220} fill="#141517" opacity={0.45} />
          <circle cx={1092} cy={795} r={220} fill="#141517" opacity={0.45} />

          {/* Expanding air puff shockwave ring at slow speeds (< 20 Hz) */}
          {current.m === "puffs" && current.pf > 0.25 && (
            <circle
              cx={540}
              cy={795}
              r={265 + (1 - current.pf) * 95}
              fill="none"
              stroke="#F4A236"
              strokeWidth={3.5}
              strokeOpacity={current.pf * 0.45}
            />
          )}

          <RotorWheel
            cx={540}
            cy={795}
            radius={268}
            holes={10}
            angleDeg={current.a}
            color={current.col}
            glow={current.pf}
            label="10"
            showPortFlash={true}
            speedBlur={speedBlurSingle}
          />
        </g>
      )}

      {/* === ACT 3: DUAL COUPLED ROTORS (10 + 12 = MINOR THIRD 6/5) === */}
      {isDual && (
        <g>
          {/* Mechanical horizontal drive shaft linking both rotors */}
          <rect x={280} y={778} width={520} height={34} rx={6} fill="#25272B" stroke="#44484E" strokeWidth={2} />
          <line x1={300} y1={789} x2={780} y2={789} stroke="rgba(255,255,255,0.18)" strokeWidth={2} />

          {/* Harmonic interference arcs between rotors when 12-hole rotor enters */}
          {current.r2 > 0.08 && (
            <g opacity={current.r2 * 0.72}>
              {[0, 1, 2].map((k) => {
                const waveY = Math.sin(ts * 18 + k * 2.1) * 28;
                return (
                  <path
                    key={k}
                    d={`M 492 795 Q 540 ${795 + waveY} 588 795`}
                    fill="none"
                    stroke={k % 2 === 0 ? "#F4A236" : "#E2534B"}
                    strokeWidth={3}
                    strokeOpacity={0.7}
                  />
                );
              })}
            </g>
          )}

          <RotorWheel
            cx={302}
            cy={795}
            radius={196}
            holes={10}
            angleDeg={current.a}
            color="#F4A236"
            glow={0.85}
            label="10"
            noteLabel="D5 · 587 HZ"
            speedBlur={0.82}
          />
          <RotorWheel
            cx={778}
            cy={795}
            radius={196}
            holes={12}
            angleDeg={current.a}
            color="#E2534B"
            glow={Math.max(0.12, current.r2 * 1.15)}
            label="12"
            noteLabel={current.r2 > 0.1 ? "F5 · 705 HZ" : "SHUTTER CLOSED"}
            speedBlur={0.82}
          />
        </g>
      )}

      {/* === ACT 4: 1950 YAMAHA 8-ROTOR SIREN ORGAN === */}
      {isOrgan && (
        <g>
          {/* Shared twin horizontal drive shafts across top and bottom banks */}
          <rect x={80} y={638} width={920} height={18} fill="#232529" />
          <rect x={80} y={948} width={920} height={18} fill="#232529" />

          {timeline.organRotors.map((r: OrganRotorConfig, idx: number) => {
            const col = idx % 4;
            const row = Math.floor(idx / 4);
            const cx = 148 + col * 261;
            const cy = row === 0 ? 647 : 957;
            const level = current.sp[idx] ?? 0;
            // All 8 rotors spin on the same 29.366 turns/s shaft (exact visual phase!)
            const organAngle = (ts * 29.3665 * 360) % 360;

            return (
              <RotorWheel
                key={r.id}
                cx={cx}
                cy={cy}
                radius={116}
                holes={r.holes}
                angleDeg={organAngle}
                color={r.color}
                glow={level}
                label={String(r.holes)}
                noteLabel={r.note}
                showPortFlash={true}
                speedBlur={0.35 + level * 0.35}
              />
            );
          })}
        </g>
      )}
    </svg>
  );
};
