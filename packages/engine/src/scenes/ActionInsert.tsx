import React from "react";
import { interpolate, spring } from "remotion";
import type { ResolvedEvent } from "@vf/schema";
import type { ThemePalette } from "../themes";
import { AbyssalLeviathanRig, SubmersibleRig } from "../rigs/DeepSeaRigs";
import { EngineerRig } from "../rigs/EngineerRig";
import { MarineSnow, SonarRings } from "../vfx";

interface ActionInsertProps {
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
 * High-energy visual storytelling insert archetype (`action-insert`):
 * Directly animates concrete verbs, comparisons, instruments, and climax beats so the screen
 * NEVER sits static while the narrator speaks.
 */
export const ActionInsert: React.FC<ActionInsertProps> = ({
  localFrame,
  globalFrame,
  durationInFrames,
  fps,
  width,
  height,
  theme,
  events,
  props,
}) => {
  const variant = (props.variant as string) || "split-volcano-warship";
  const t = globalFrame / fps;
  const p = localFrame / Math.max(1, durationInFrames);

  // =========================================================================
  // 1. SPLIT-SCREEN: UNDERWATER VOLCANO vs. NAVAL WARSHIP -> SHATTERED BY BLOOP
  // =========================================================================
  if (variant === "split-volcano-warship") {
    const shatterFrame = Math.floor(durationInFrames * 0.56);
    const shatterT = interpolate(localFrame, [shatterFrame, shatterFrame + 22], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    const shakeX = localFrame >= shatterFrame && localFrame < shatterFrame + 28 ? Math.sin(localFrame * 3.8) * 14 : 0;
    const shakeY = localFrame >= shatterFrame && localFrame < shatterFrame + 28 ? Math.cos(localFrame * 4.5) * 10 : 0;

    return (
      <div style={{ width, height, backgroundColor: "#030912", position: "relative", overflow: "hidden" }}>
        <svg
          width={width}
          height={height}
          viewBox={`0 0 ${width} ${height}`}
          style={{ transform: `translate(${shakeX}px, ${shakeY}px)` }}
        >
          {/* TOP HALF: ERUPTING UNDERWATER VOLCANO */}
          <g transform={`translate(0, ${-shatterT * 36})`}>
            <rect x={0} y={0} width={width} height={height / 2 - 4} fill="#140C14" />
            <radialGradient id="lavaGlow" cx="50%" cy="85%" r="60%">
              <stop offset="0%" stopColor="#FF5232" stopOpacity="0.68" />
              <stop offset="55%" stopColor="#9A1F24" stopOpacity="0.28" />
              <stop offset="100%" stopColor="#140C14" stopOpacity="0" />
            </radialGradient>
            <rect x={0} y={0} width={width} height={height / 2} fill="url(#lavaGlow)" />
            {/* Volcano cone */}
            <polygon points="180,950 470,560 610,560 900,950" fill="#1C1418" stroke="#070508" strokeWidth={5} />
            {/* Erupting magma plume & rising embers */}
            <path
              d={`M 480 565 Q 540 ${330 - Math.sin(t * 9) * 24} 600 565 Z`}
              fill="#FF6B35"
              opacity={0.85}
            />
            {Array.from({ length: 16 }).map((_, i) => {
              const ep = (t * 1.4 + i * 0.13) % 1;
              const ex = 540 + Math.sin(i * 3.1) * (40 + ep * 190);
              const ey = 560 - ep * 380;
              return <circle key={i} cx={ex} cy={ey} r={5 + (i % 4) * 3} fill={i % 2 === 0 ? "#FDE047" : "#FF5232"} opacity={1 - ep} />;
            })}
            <text x={540} y={220} textAnchor="middle" fill="#FF9E64" fontFamily="Montserrat, sans-serif" fontSize={48} fontWeight={900} letterSpacing={6}>
              01 // VOLCANO
            </text>
          </g>

          {/* BOTTOM HALF: NAVAL WARSHIP & SONAR BLAST */}
          <g transform={`translate(0, ${shatterT * 36})`}>
            <rect x={0} y={height / 2 + 4} width={width} height={height / 2} fill="#071829" />
            {/* Warship Silhouette */}
            <g transform={`translate(${interpolate(p, [0, 1], [460, 580])}, 1290)`}>
              <polygon points="-280,0 280,0 230,68 -240,68" fill="#1E293B" stroke="#05090F" strokeWidth={5} />
              <rect x={-110} y={-78} width={160} height={78} fill="#28374D" stroke="#05090F" strokeWidth={4} />
              <line x1={-30} y1={-78} x2={-30} y2={-155} stroke="#94A3B8" strokeWidth={6} />
              {/* Radar dish spinning */}
              <ellipse cx={-30} cy={-155} rx={36 * Math.abs(Math.sin(t * 4))} ry={10} fill="#2EE6D6" />
              {/* Depth charge sonar waves */}
              {[0, 0.35, 0.7].map((off, idx) => {
                const sp = (t * 0.9 + off) % 1;
                return (
                  <path
                    key={idx}
                    d={`M ${-90 - sp * 180} ${75 + sp * 180} Q 0 ${130 + sp * 220} ${90 + sp * 180} ${75 + sp * 180}`}
                    fill="none"
                    stroke="#2EE6D6"
                    strokeWidth={4}
                    opacity={(1 - sp) * 0.75}
                  />
                );
              })}
            </g>
            <text x={540} y={1085} textAnchor="middle" fill="#2EE6D6" fontFamily="Montserrat, sans-serif" fontSize={48} fontWeight={900} letterSpacing={6}>
              02 // WARSHIP
            </text>
          </g>

          {/* Split Divider Bar */}
          <rect x={0} y={height / 2 - 5} width={width} height={10} fill="#05080F" />

          {/* MASSIVE CRIMSON ACOUSTIC WAVE SHATTERING BOTH AT SHATTER FRAME! */}
          {shatterT > 0.01 && (
            <g opacity={shatterT}>
              <rect x={0} y={height / 2 - 140 * shatterT} width={width} height={280 * shatterT} fill="rgba(10, 4, 12, 0.92)" />
              <path
                d={Array.from({ length: 54 })
                  .map((_, i) => {
                    const wx = i * 20;
                    const wy = height / 2 + Math.sin(i * 0.6 + t * 24) * (92 * Math.sin((i / 53) * Math.PI) * shatterT);
                    return `${i === 0 ? "M" : "L"} ${wx} ${wy}`;
                  })
                  .join(" ")}
                fill="none"
                stroke="#FF4F64"
                strokeWidth={10}
              />
              <text
                x={540}
                y={height / 2 + 16}
                textAnchor="middle"
                fill="#FFFFFF"
                fontFamily="Montserrat, sans-serif"
                fontSize={58}
                fontWeight={900}
                letterSpacing={5}
                style={{ textShadow: "0 4px 22px #FF4F64" }}
              >
                LOUDER THAN BOTH
              </text>
            </g>
          )}
        </svg>
      </div>
    );
  }

  // =========================================================================
  // 2. INSTRUMENT SPOTLIGHT: 3 CHEKHOV'S GUNS / ECU CRACKING PRESSURE GAUGE / SLAMMING SWITCH
  // =========================================================================
  if (variant === "switch-slam" || variant === "gauge-crack") {
    const slamT = spring({ frame: Math.max(0, localFrame - 18), fps, config: { damping: 11, stiffness: 200 } });
    const isSlam = variant === "switch-slam";
    const shakeX = localFrame > 18 && localFrame < 42 ? Math.sin(localFrame * 4.5) * 14 : 0;

    return (
      <div style={{ width, height, backgroundColor: "#050B14", position: "relative", overflow: "hidden" }}>
        <svg
          width={width}
          height={height}
          viewBox={`0 0 ${width} ${height}`}
          style={{ transform: `translate(${shakeX}px, 0)` }}
        >
          {/* Steel console background panel with bolts */}
          <rect x={70} y={240} width={940} height={1160} rx={36} fill="#111D2C" stroke="#334155" strokeWidth={12} />
          <rect x={110} y={280} width={860} height={1080} rx={24} fill="#0A1320" stroke="#1E293B" strokeWidth={4} />

          {isSlam ? (
            <g transform="translate(540, 810)">
              {/* Warning Hazard Stripes */}
              <rect x={-300} y={-340} width={600} height={86} rx={10} fill="#1E293B" stroke="#F59E0B" strokeWidth={4} />
              <text x={0} y={-284} textAnchor="middle" fill="#F59E0B" fontFamily="JetBrains Mono, monospace" fontSize={36} fontWeight={700} letterSpacing={5}>
                MANUAL ACTIVE SONAR
              </text>

              {/* Giant Red Push Button Housing */}
              <circle cx={0} cy={20} r={220} fill="#1E293B" stroke="#060B12" strokeWidth={12} />
              <circle
                cx={0}
                cy={20}
                r={178}
                fill={slamT > 0.5 ? "#FF2A44" : "#B91C1C"}
                stroke="#060B12"
                strokeWidth={8}
                transform={`scale(${1 - slamT * 0.08})`}
              />
              <text x={0} y={36} textAnchor="middle" fill="#FFFFFF" fontFamily="Montserrat, sans-serif" fontSize={54} fontWeight={900} letterSpacing={6}>
                PING
              </text>

              {/* Mascot Gloved Hand slamming down onto button! */}
              <g transform={`translate(${interpolate(slamT, [0, 1], [340, 40])}, ${interpolate(slamT, [0, 1], [360, 75])}) rotate(-18)`}>
                <rect x={-45} y={40} width={95} height={360} rx={36} fill="#1B3B5A" stroke="#060B12" strokeWidth={8} />
                <circle cx={0} cy={24} r={68} fill="#F6F1E9" stroke="#060B12" strokeWidth={8} />
              </g>

              {/* Blinding Cyan Shockwave Flash on Slam! */}
              {slamT > 0.5 && (
                <circle
                  cx={0}
                  cy={20}
                  r={180 + (localFrame - 18) * 26}
                  fill="none"
                  stroke="#2EE6D6"
                  strokeWidth={16}
                  opacity={Math.max(0, 1 - (localFrame - 18) / 36)}
                />
              )}
            </g>
          ) : (
            /* ECU CRACKING HULL PRESSURE GAUGE (CLICK. CLICK.) */
            <g transform="translate(540, 810)">
              <text x={0} y={-365} textAnchor="middle" fill="#FF4F64" fontFamily="JetBrains Mono, monospace" fontSize={36} fontWeight={700} letterSpacing={6}>
                HULL PRESSURE // CRITICAL
              </text>
              <circle cx={0} cy={0} r={290} fill="#08121E" stroke="#475569" strokeWidth={24} />
              <path d="M -185 125 A 225 225 0 1 1 185 125" fill="none" stroke="#1E3A54" strokeWidth={28} />
              <path d="M 85 -208 A 225 225 0 0 1 185 125" fill="none" stroke="#FF4F64" strokeWidth={32} />

              {/* Needle trembling violently into RED ZONE */}
              <g transform={`rotate(${interpolate(p, [0, 0.7, 1], [45, 118, 128]) + Math.sin(t * 44) * 6})`}>
                <line x1={0} y1={35} x2={0} y2={-205} stroke="#FF4F64" strokeWidth={14} strokeLinecap="round" />
              </g>
              <circle cx={0} cy={0} r={28} fill="#E2E8F0" stroke="#060B12" strokeWidth={6} />

              {/* Live Digital Readout climbing past 1,100 ATM */}
              <text x={0} y={145} textAnchor="middle" fill="#FF4F64" fontFamily="JetBrains Mono, monospace" fontSize={54} fontWeight={700}>
                {Math.round(interpolate(p, [0, 1], [1040, 1148]))} ATM
              </text>

              {/* Animated Glass Spiderweb Crack appearing on CLICK! */}
              {p > 0.35 && (
                <g stroke="rgba(224, 248, 255, 0.82)" strokeWidth={4} fill="none">
                  <polyline points="120,-180 65,-85 110,-25 45,35" />
                  <polyline points="65,-85 -15,-110 -80,-65" />
                  {p > 0.6 && <polyline points="45,35 125,95 190,65" />}
                  {p > 0.6 && <polyline points="45,35 -40,115 -115,155" />}
                </g>
              )}
            </g>
          )}
        </svg>
      </div>
    );
  }

  // =========================================================================
  // 3. RADAR KEEL REVEAL: MASSIVE ENTITY BLIP FILLING RADAR RIGHT UNDER SUB!
  // =========================================================================
  if (variant === "radar-keel-reveal") {
    const revealP = interpolate(p, [0.22, 0.72], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
    return (
      <div style={{ width, height, backgroundColor: "#030A12", position: "relative", overflow: "hidden" }}>
        <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`}>
          <text x={540} y={240} textAnchor="middle" fill={revealP > 0.3 ? "#FF4F64" : "#2EE6D6"} fontFamily="JetBrains Mono, monospace" fontSize={36} fontWeight={700} letterSpacing={6}>
            {revealP > 0.3 ? "CONTACT DIRECTLY BELOW KEEL" : "SONAR SWEEP // PASSIVE"}
          </text>

          <g transform="translate(540, 820)">
            <circle r={390} fill="#041522" stroke="#184C66" strokeWidth={12} />
            <circle r={270} fill="none" stroke="#184C66" strokeWidth={3} strokeDasharray="10 10" />
            <circle r={150} fill="none" stroke="#184C66" strokeWidth={3} strokeDasharray="10 10" />
            <line x1={-390} y1={0} x2={390} y2={0} stroke="#184C66" strokeWidth={2} />
            <line x1={0} y1={-390} x2={0} y2={390} stroke="#184C66" strokeWidth={2} />

            {/* Giant Terrifying Crimson Contact Mass blooming across radar */}
            {revealP > 0.05 && (
              <g opacity={revealP}>
                <ellipse
                  cx={0}
                  cy={65}
                  rx={290 * revealP}
                  ry={165 * revealP}
                  fill="rgba(255, 79, 100, 0.36)"
                  stroke="#FF4F64"
                  strokeWidth={6}
                />
                <text x={0} y={115} textAnchor="middle" fill="#FF8A98" fontFamily="JetBrains Mono, monospace" fontSize={30} fontWeight={700}>
                  MASS: UNKNOWN (120M+)
                </text>
              </g>
            )}

            {/* Tiny DSV-7 Sub Icon right in center (shows horrifying scale!) */}
            <polygon points="0,-24 18,16 -18,16" fill="#FDE047" stroke="#040A12" strokeWidth={3} />
            <text x={0} y={-38} textAnchor="middle" fill="#FDE047" fontFamily="JetBrains Mono, monospace" fontSize={20} fontWeight={700}>
              DSV-07 (YOU)
            </text>

            {/* Bright Sweeping Radar Arm */}
            <g transform={`rotate(${t * 145})`}>
              <line x1={0} y1={0} x2={0} y2={-385} stroke="#2EE6D6" strokeWidth={6} />
              <path d="M 0 0 L 0 -385 A 385 385 0 0 0 -130 -362 Z" fill="rgba(46, 230, 214, 0.18)" />
            </g>
          </g>
        </svg>
      </div>
    );
  }

  // =========================================================================
  // 4. EMERGENCY ASCENT: SUB BLASTING UPWARD WHILE ROAR CHASES FROM BELOW!
  // =========================================================================
  if (variant === "emergency-ascent") {
    const subY = interpolate(p, [0, 1], [1160, 560]);
    const subX = interpolate(p, [0, 1], [410, 620]);
    const levY = interpolate(p, [0, 1], [1340, 1620]);
    return (
      <div style={{ width, height, backgroundColor: "#030B16", position: "relative", overflow: "hidden" }}>
        <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`}>
          <defs>
            <linearGradient id="ascentGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#0E3859" />
              <stop offset="55%" stopColor="#051629" />
              <stop offset="100%" stopColor="#01050B" />
            </linearGradient>
          </defs>
          <rect width={width} height={height} fill="url(#ascentGrad)" />
          <MarineSnow frame={globalFrame} fps={fps} width={width} height={height} count={60} speed={4.5} color="#7DF9EC" />

          {/* Roaring Crimson Shockwaves chasing up from the abyss below */}
          <SonarRings frame={globalFrame} fps={fps} cx={520} cy={1450} events={events} color="#FF4F64" maxRadius={920} />

          {/* Recoiling Leviathan fading below */}
          <AbyssalLeviathanRig frame={globalFrame} fps={fps} x={480} y={levY} scale={1.35} opacity={0.75} facing="right" />

          {/* DSV-7 Climbing sharply upward at -50 deg with roaring jet thrusters! */}
          <SubmersibleRig
            frame={globalFrame}
            fps={fps}
            x={subX}
            y={subY}
            scale={1.08}
            pitchDeg={-48}
            thrusterBoost={true}
            alarmFlash={true}
          />
        </svg>
      </div>
    );
  }

  // =========================================================================
  // 5. EVIDENCE TWIST: DUAL HYDROPHONE TAPE PRINTOUT + ENGINEER GOING PALE!
  // =========================================================================
  if (variant === "tape-comparison") {
    const slideT = interpolate(p, [0, 0.35], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
    const paleMoment = p > 0.52;
    return (
      <div style={{ width, height, backgroundColor: "#08121E", position: "relative", overflow: "hidden" }}>
        <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`}>
          {/* Warm desk surface backdrop */}
          <rect width={width} height={height} fill="#0D1B2A" />

          {/* Two Hydrophone Printout Paper Strips Sliding In Side-by-Side */}
          <g transform={`translate(0, ${(1 - slideT) * -280})`}>
            {/* Strip 1: 1997 FILE */}
            <rect x={85} y={190} width={910} height={240} rx={10} fill="#E6DEC8" stroke="#070B12" strokeWidth={5} />
            <text x={125} y={240} fill="#1E293B" fontFamily="JetBrains Mono, monospace" fontSize={24} fontWeight={700}>
              ARCHIVE // NOAA 1997 ("THE BLOOP")
            </text>
            <path
              d="M 130 345 L 280 345 Q 380 250 470 345 L 880 345"
              fill="none"
              stroke="#0F172A"
              strokeWidth={7}
            />
            <text x={680} y={395} fill="#64748B" fontFamily="JetBrains Mono, monospace" fontSize={20} fontWeight={700}>
              SINGLE FRACTURE EVENT
            </text>

            {/* Strip 2: LAST NIGHT TAPE (OUR PING -> ANSWERING BLOOP!) */}
            <rect x={85} y={470} width={910} height={275} rx={10} fill="#F2EBD9" stroke={paleMoment ? "#FF4F64" : "#070B12"} strokeWidth={6} />
            <text x={125} y={520} fill="#B91C1C" fontFamily="JetBrains Mono, monospace" fontSize={24} fontWeight={700}>
              DSV-07 // LAST NIGHT (10,380 M)
            </text>
            {/* Our Ping (Cyan) */}
            <path d="M 130 635 L 250 635 L 275 560 L 300 635 L 540 635" fill="none" stroke="#0284C7" strokeWidth={7} />
            <text x={215} y={695} fill="#0284C7" fontFamily="JetBrains Mono, monospace" fontSize={19} fontWeight={700}>
              OUR PING
            </text>
            {/* Answering Identical Wave (Crimson Highlight Box!) */}
            <path
              d="M 540 635 Q 640 535 740 635 L 920 635"
              fill="none"
              stroke="#DC2626"
              strokeWidth={8}
            />
            {paleMoment && (
              <g>
                <rect x={515} y={540} width={265} height={135} rx={8} fill="rgba(220,38,38,0.14)" stroke="#DC2626" strokeWidth={4} strokeDasharray="10 6" />
                <text x={648} y={715} textAnchor="middle" fill="#DC2626" fontFamily="Montserrat, sans-serif" fontSize={24} fontWeight={900}>
                  IT ANSWERED BACK
                </text>
              </g>
            )}
          </g>

          {/* Chief Engineer Reaction Shot Below (goes PALE & drops coffee mug!) */}
          <EngineerRig
            frame={globalFrame}
            fps={fps}
            x={540}
            y={1145}
            scale={1.85}
            facing="left"
            expression={paleMoment ? "pale" : "worried"}
            holdingMug={true}
            mugDropProgress={paleMoment ? interpolate(p, [0.52, 0.72], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : 0}
          />
        </svg>
      </div>
    );
  }

  // =========================================================================
  // 6. CIRCULAR FINALE: LOOKING UP AT SHIP HULL AS LEVIATHAN RISES BENEATH!
  // =========================================================================
  const eyeOpen = interpolate(p, [0.15, 0.62], [0.08, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const zoom = interpolate(p, [0, 1], [1.0, 1.14]);
  return (
    <div style={{ width, height, backgroundColor: "#01050B", position: "relative", overflow: "hidden" }}>
      <svg
        width={width}
        height={height}
        viewBox={`0 0 ${width} ${height}`}
        style={{ transform: `scale(${zoom})`, transformOrigin: "50% 50%" }}
      >
        <defs>
          <radialGradient id="surfaceGlowUp" cx="50%" cy="14%" r="55%">
            <stop offset="0%" stopColor="#1B4D6E" stopOpacity="0.55" />
            <stop offset="60%" stopColor="#041221" stopOpacity="0.9" />
            <stop offset="100%" stopColor="#010409" stopOpacity="1" />
          </radialGradient>
        </defs>
        <rect width={width} height={height} fill="url(#surfaceGlowUp)" />
        {/* Tiny Research Ship Hull silhouetted high above on surface */}
        <path d="M 380 260 L 700 260 L 660 310 L 420 310 Z" fill="#020810" stroke="#2EE6D6" strokeWidth={2} opacity={0.75} />
        <SonarRings frame={globalFrame} fps={fps} cx={540} cy={880} events={events} color="#2EE6D6" maxRadius={720} />

        {/* Colossal Eldritch Leviathan Rising Directly Underneath & Opening Its Eye! */}
        <AbyssalLeviathanRig
          frame={globalFrame}
          fps={fps}
          x={630}
          y={890}
          scale={2.0}
          opacity={0.97}
          eyeGlow={1.0}
          eyeOpen={eyeOpen}
          facing="left"
        />
        <MarineSnow frame={globalFrame} fps={fps} width={width} height={height} count={44} color="#7DF9EC" />
      </svg>
    </div>
  );
};
