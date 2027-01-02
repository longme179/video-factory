import React from "react";
import { AbsoluteFill, Audio, OffthreadVideo, Sequence, interpolate, staticFile, useCurrentFrame } from "remotion";
import "@fontsource/playfair-display/400.css";
import "@fontsource/playfair-display/500-italic.css";
import "@fontsource/playfair-display/700.css";
import "@fontsource/playfair-display/700-italic.css";
import { PRISM_SHOTS, type PrismShotSpec } from "./prismTimeline";
import {
  CrosswalkEqualizer,
  EditorialLyric,
  GiantRomanClock,
  PrismSvgDefs,
  PrismaticInfinityRings,
  RainbowRibbon,
  SparkleStar,
  SpectrumHudRing,
  TowerCloneCascade,
  VectorStreetSticker,
} from "./prismEffects";

const ShotMotionGraphics: React.FC<{ shot: PrismShotSpec; localFrame: number; duration: number }> = ({
  shot,
  localFrame,
  duration,
}) => {
  const u = localFrame / Math.max(1, duration - 1);

  switch (shot.effect) {
    case "traffic_stickers":
      return (
        <>
          <svg viewBox="0 0 1080 1080" style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>
            {/* Crackling cyan/magenta electric arcs around the glowing red lens */}
            <path
              d={`M 390,460 L 420,${420 + (localFrame % 3) * 10} L 455,445 L 490,${390 - (localFrame % 2) * 14}`}
              fill="none"
              stroke="#48e8ff"
              strokeWidth={7}
              filter="url(#neonGlow)"
              opacity={0.92}
            />
            <path
              d={`M 415,520 L 458,${485 + (localFrame % 4) * 8} L 495,512 L 540,460`}
              fill="none"
              stroke="#ff44b8"
              strokeWidth={6}
              filter="url(#neonGlow)"
              opacity={0.9}
            />
            {/* 3D Spiraling rainbow light ribbon wrapping right around the traffic light pole! */}
            <RainbowRibbon
              d="M 190,260 C 260,440 760,430 740,620 C 720,760 440,860 300,980"
              progress={interpolate(localFrame, [3, 21], [0.05, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })}
              width={20}
            />
            <SparkleStar x={538} y={452} size={36} localFrame={localFrame} color="#fff7cc" />
            <SparkleStar x={496} y={325} size={22} localFrame={localFrame} phase={1.7} color="#72f2ff" />
          </svg>
          <VectorStreetSticker kind="sun_diamond" x={470} y={142} size={146} rotateDeg={-4} localFrame={localFrame} enterFrame={2} />
          <VectorStreetSticker kind="arrow_right" x={720} y={348} size={156} rotateDeg={-12} localFrame={localFrame} enterFrame={4} />
          <VectorStreetSticker kind="no_entry" x={662} y={494} size={98} rotateDeg={8} localFrame={localFrame} enterFrame={6} />
          <VectorStreetSticker kind="badge_280" x={235} y={445} size={148} rotateDeg={-10} localFrame={localFrame} enterFrame={8} />
          <VectorStreetSticker kind="no_entry" x={200} y={650} size={92} rotateDeg={-6} localFrame={localFrame} enterFrame={10} />
          <VectorStreetSticker kind="badge_hcmue" x={290} y={845} size={152} rotateDeg={6} localFrame={localFrame} enterFrame={12} />
          <VectorStreetSticker kind="arrow_right" x={818} y={928} size={172} rotateDeg={-8} localFrame={localFrame} enterFrame={14} />
        </>
      );

    case "sun_halo_sky":
      return (
        <>
          {/* Dreamy pastel cotton-candy rainbow sky wash */}
          <div
            style={{
              position: "absolute",
              inset: 0,
              background:
                "linear-gradient(155deg, rgba(102,216,255,0.46) 0%, rgba(255,142,214,0.42) 34%, rgba(255,226,138,0.34) 62%, rgba(92,68,160,0.18) 100%)",
              mixBlendMode: "screen",
            }}
          />
          <svg viewBox="0 0 1080 1080" style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>
            {/* Glowing Chromatic Sun Orb + Concentric Halo Rings + Prism Spike Rays */}
            <circle cx={435} cy={275} r={195} fill="url(#sunOrbGrad)" style={{ mixBlendMode: "screen" }} />
            <circle
              cx={435}
              cy={275}
              r={118 + u * 26}
              fill="none"
              stroke="url(#prismGradH)"
              strokeWidth={4}
              strokeDasharray="160 40 90 35"
              transform={`rotate(${localFrame * 3} 435 275)`}
              opacity={0.85}
              filter="url(#softGlow)"
            />
            {[0, 32, 68, 112, 148, 210, 255, 310].map((deg, idx) => {
              const a = ((deg + localFrame * 1.4) * Math.PI) / 180;
              const r0 = 132;
              const r1 = 225 + (idx % 3) * 42;
              return (
                <line
                  key={deg}
                  x1={435 + r0 * Math.cos(a)}
                  y1={275 + r0 * Math.sin(a)}
                  x2={435 + r1 * Math.cos(a)}
                  y2={275 + r1 * Math.sin(a)}
                  stroke="url(#prismGradDiag)"
                  strokeWidth={6}
                  strokeLinecap="round"
                  opacity={0.78}
                  filter="url(#softGlow)"
                />
              );
            })}
            <SparkleStar x={690} y={185} size={28} localFrame={localFrame} phase={0.5} />
            <SparkleStar x={245} y={395} size={22} localFrame={localFrame} phase={2.1} />
          </svg>
        </>
      );

    case "tower_clone_cascade":
      return (
        <svg viewBox="0 0 1080 1080" style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>
          <TowerCloneCascade localFrame={localFrame} />
        </svg>
      );

    case "pool_infinity_rings":
      return (
        <>
          {/* Iridescent magenta->cyan wash over Library Tower G */}
          <div
            style={{
              position: "absolute",
              left: "40%",
              top: "12%",
              width: "30%",
              height: "54%",
              background: "linear-gradient(180deg, rgba(255,48,148,0.58) 0%, rgba(162,88,255,0.48) 50%, rgba(44,235,255,0.55) 100%)",
              mixBlendMode: "color-dodge",
              filter: "blur(26px)",
              opacity: 0.72,
            }}
          />
          <svg viewBox="0 0 1080 1080" style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>
            {/* Pastel rainbow arc across sky + rainbow lane trails over Ho Boi Lam Son */}
            <RainbowRibbon d="M 60,340 Q 340,120 720,250" progress={Math.min(1, localFrame / 14)} width={14} opacity={0.68} />
            <RainbowRibbon d="M 40,860 Q 320,660 660,570" progress={Math.min(1, localFrame / 16)} width={16} opacity={0.9} />
            <PrismaticInfinityRings cx={340} cy={630} scale={1.12} localFrame={localFrame} />
            <SparkleStar x={555} y={240} size={28} localFrame={localFrame} />
            <SparkleStar x={790} y={420} size={24} localFrame={localFrame} phase={1.9} />
          </svg>
        </>
      );

    case "topdown_overpass_ribbons":
      return (
        <svg viewBox="0 0 1080 1080" style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>
          {/* Twin rainbow light ribbons racing down BOTH NVC medians + arcing across the pedestrian overpass! */}
          <RainbowRibbon d="M 380,1080 C 385,780 390,420 400,0" progress={Math.min(1, localFrame / 16)} width={18} />
          <RainbowRibbon d="M 700,0 C 695,340 690,680 680,1080" progress={Math.min(1, (localFrame + 3) / 16)} width={18} />
          <RainbowRibbon d="M 110,540 Q 540,490 970,540" progress={Math.min(1, localFrame / 12)} width={22} gradId="prismGradH" />
          <PrismaticInfinityRings cx={245} cy={320} scale={0.96} localFrame={localFrame} />
          <SparkleStar x={540} y={515} size={34} localFrame={localFrame} />
        </svg>
      );

    case "block_a_column_pulse": {
      const waveY = interpolate(localFrame, [0, 26], [840, 210], { extrapolateRight: "clamp" });
      const colXs = [350, 422, 496, 584, 658, 730];
      return (
        <svg viewBox="0 0 1080 1080" style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>
          {/* Glowing cyan -> lime -> gold light bars climbing all 6 classical HCMUE Block A columns! */}
          {colXs.map((cx, i) => {
            const delay = Math.abs(i - 2.5) * 2.2;
            const colProg = interpolate(localFrame - delay, [0, 18], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
            const topY = 760 - colProg * 425;
            return (
              <g key={cx} style={{ mixBlendMode: "screen" }}>
                <line x1={cx} y1={760} x2={cx} y2={topY} stroke="url(#prismGradV)" strokeWidth={18} strokeLinecap="round" opacity={0.55} filter="url(#neonGlow)" />
                <line x1={cx} y1={760} x2={cx} y2={topY} stroke="#ffffff" strokeWidth={5} strokeLinecap="round" opacity={0.85} />
              </g>
            );
          })}
          {/* Horizontal neon sweep along the neoclassical frieze + blazing star burst on the central pediment! */}
          <RainbowRibbon d="M 160,335 Q 540,285 920,335" progress={Math.min(1, localFrame / 18)} width={16} gradId="prismGradH" />
          <line x1={180} y1={waveY} x2={900} y2={waveY} stroke="url(#prismGradH)" strokeWidth={10} opacity={0.45} filter="url(#neonGlow)" />
          <SparkleStar x={540} y={248} size={52 * Math.min(1, localFrame / 12)} localFrame={localFrame} color="#fff7cc" />
          {[
            [210, 140], [860, 165], [340, 115], [755, 130], [150, 290], [925, 275],
          ].map(([sx, sy], idx) => (
            <SparkleStar key={idx} x={sx} y={sy} size={18 + (idx % 3) * 6} localFrame={localFrame} phase={idx * 1.3} />
          ))}
        </svg>
      );
    }

    case "moto_flash_arrows":
      return (
        <>
          <svg viewBox="0 0 1080 1080" style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>
            {/* Neon red dot-matrix traffic signal circles flashing top-right */}
            <circle cx={780} cy={145} r={54} fill="#ff2424" opacity={0.85} filter="url(#neonGlow)" />
            <circle cx={910} cy={145} r={54} fill="#ff2424" opacity={0.75} filter="url(#neonGlow)" />
            <RainbowRibbon d="M 90,940 Q 450,520 880,180" progress={1} width={16} opacity={0.85} />
          </svg>
          <VectorStreetSticker kind="arrow_diag" x={450} y={440} size={130} rotateDeg={-12} localFrame={localFrame} enterFrame={0} />
          <VectorStreetSticker kind="arrow_up" x={540} y={560} size={120} rotateDeg={10} localFrame={localFrame} enterFrame={1} />
          <VectorStreetSticker kind="arrow_right" x={295} y={625} size={135} rotateDeg={-16} localFrame={localFrame} enterFrame={2} />
          <VectorStreetSticker kind="sun_diamond" x={225} y={895} size={132} rotateDeg={6} localFrame={localFrame} enterFrame={3} />
        </>
      );

    case "lhp_celestial_halo": {
      const planeX = interpolate(localFrame, [0, 38], [60, 1020]);
      const planeY = 665 - Math.sin(u * Math.PI) * 145;
      return (
        <>
          {/* Pastel rainbow facade sheen sweeping across LHP's colonial colonnade */}
          <div
            style={{
              position: "absolute",
              left: 0,
              top: "38%",
              width: "100%",
              height: "42%",
              background:
                "linear-gradient(90deg, rgba(255,95,185,0.34), rgba(255,212,92,0.30), rgba(80,245,212,0.34), rgba(152,112,255,0.32))",
              mixBlendMode: "screen",
              filter: "blur(24px)",
            }}
          />
          <svg viewBox="0 0 1080 1080" style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>
            {/* Colossal iridescent celestial halo ring radiating behind LHP 1928 Clock Tower! */}
            <circle cx={600} cy={310} r={260} fill="none" stroke="url(#prismGradH)" strokeWidth={28} opacity={0.48} filter="url(#neonGlow)" />
            <circle cx={600} cy={310} r={220} fill="none" stroke="url(#prismGradDiag)" strokeWidth={10} opacity={0.9} />
            <circle cx={600} cy={310} r={182} fill="none" stroke="#ffffff" strokeWidth={3} strokeDasharray="36 22" transform={`rotate(${localFrame * 2.5} 600 310)`} opacity={0.85} />
            {/* Flying prismatic triangular paper-plane & multi-strand rainbow ribbons streaking across arches! */}
            <RainbowRibbon d="M 30,720 C 310,640 620,460 1050,560" progress={Math.min(1, localFrame / 26)} width={18} />
            <RainbowRibbon d="M 80,610 C 360,720 680,610 1040,470" progress={Math.min(1, (localFrame + 6) / 28)} width={12} gradId="prismGradH" />
            <g transform={`translate(${planeX}, ${planeY}) rotate(-14)`} filter="url(#softGlow)">
              <polygon points="-44,-22 52,0 -44,24 -22,0" fill="url(#prismGradDiag)" stroke="#ffffff" strokeWidth={4} />
            </g>
            {[
              [470, 120], [720, 145], [820, 290], [380, 260], [600, 95],
            ].map(([sx, sy], idx) => (
              <SparkleStar key={idx} x={sx} y={sy} size={22 + (idx % 2) * 10} localFrame={localFrame} phase={idx * 1.1} />
            ))}
          </svg>
        </>
      );
    }

    case "sgu_giant_clock":
      return (
        <svg viewBox="0 0 1080 1080" style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>
          <GiantRomanClock localFrame={localFrame} />
        </svg>
      );

    case "san_m_hud_ring":
      return (
        <svg viewBox="0 0 1080 1080" style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>
          <SpectrumHudRing localFrame={localFrame} />
        </svg>
      );

    case "adv_wavy_comic_flash": {
      // Signature 0.25s hand-drawn comic / ink-outline rotoscope freeze flash near end of Shot 11!
      const isComicFlash = localFrame >= 24 && localFrame <= 30;
      return (
        <>
          {isComicFlash && (
            <div
              style={{
                position: "absolute",
                inset: 0,
                background:
                  "repeating-linear-gradient(125deg, rgba(255,255,255,0.28) 0px, rgba(255,255,255,0.28) 4px, rgba(255,105,196,0.22) 4px, rgba(72,225,255,0.22) 14px)",
                mixBlendMode: "difference",
                opacity: 0.72,
              }}
            />
          )}
          <svg viewBox="0 0 1080 1080" style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>
            {/* Wavy multi-strand rainbow speed ribbons weaving right across the 280 ADV motorbike stream! */}
            {[230, 390, 560, 730].map((yBase, idx) => {
              const amp = 46 + idx * 8;
              const phase = localFrame * 14 + idx * 60;
              const d = `M -40,${yBase} C 260,${yBase - amp} 520,${yBase + amp} 800,${yBase - amp * 0.7} S 1120,${yBase + amp * 0.5} 1120,${yBase}`;
              return (
                <g key={idx} transform={`translate(${((phase % 120) - 60) * 0.2}, 0)`}>
                  <RainbowRibbon d={d} progress={Math.min(1, (localFrame + idx * 3) / 16)} width={idx % 2 === 0 ? 18 : 12} gradId="prismGradH" opacity={0.86} />
                </g>
              );
            })}
            {isComicFlash && (
              <g opacity={0.92}>
                <rect x={22} y={22} width={1036} height={1036} fill="none" stroke="#ffffff" strokeWidth={12} strokeDasharray="44 18" />
                <SparkleStar x={260} y={320} size={36} localFrame={localFrame} color="#fff275" />
                <SparkleStar x={810} y={620} size={40} localFrame={localFrame} color="#48f5ff" />
              </g>
            )}
          </svg>
        </>
      );
    }

    case "crosswalk_equalizer":
      return (
        <svg viewBox="0 0 1080 1080" style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>
          <CrosswalkEqualizer localFrame={localFrame} />
        </svg>
      );

    case "nvc_chevron_spirals":
      return (
        <svg viewBox="0 0 1080 1080" style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>
          {/* Twin spiraling rainbow comet ribbons flying up Dai lo 3 lan Nguyen Van Cu! */}
          <RainbowRibbon d="M 190,1080 C 260,720 420,380 510,160 C 590,40 820,260 890,480" progress={Math.min(1, localFrame / 18)} width={20} />
          <RainbowRibbon d="M 280,1080 C 370,760 490,460 560,220 C 640,120 840,340 940,560" progress={Math.min(1, (localFrame + 4) / 20)} width={13} gradId="prismGradH" />
          {/* Animated pulsing neon chevron road sign (`>>>>`) beside the skybridge */}
          {[0, 1, 2, 3].map((k) => {
            const lit = (Math.floor(localFrame / 2) + k) % 4 === 0 ? 1 : 0.45;
            const cx = 560 + k * 42;
            const cy = 515;
            return (
              <path
                key={k}
                d={`M ${cx},${cy - 26} L ${cx + 26},${cy} L ${cx},${cy + 26}`}
                fill="none"
                stroke={`hsl(${(k * 55 + localFrame * 14) % 360}, 100%, 66%)`}
                strokeWidth={12}
                strokeLinecap="round"
                strokeLinejoin="round"
                opacity={lit}
                filter="url(#neonGlow)"
              />
            );
          })}
          <SparkleStar x={515} y={170} size={34} localFrame={localFrame} />
          <SparkleStar x={885} y={480} size={28} localFrame={localFrame} phase={1.4} />
        </svg>
      );

    case "river_of_light":
      return (
        <svg viewBox="0 0 1080 1080" style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>
          {/* Surging liquid-light river of prismatic ribbons flooding Nguyen Van Cu central carriageway! */}
          <RainbowRibbon d="M 520,1080 C 510,740 535,380 560,-20" progress={Math.min(1, localFrame / 10)} width={52} gradId="prismGradV" opacity={0.85} />
          <RainbowRibbon d="M 415,1080 C 440,720 490,360 545,-20" progress={Math.min(1, (localFrame + 2) / 11)} width={20} />
          <RainbowRibbon d="M 650,1080 C 615,720 575,360 575,-20" progress={Math.min(1, (localFrame + 3) / 11)} width={20} gradId="prismGradH" />
          <SparkleStar x={545} y={240} size={46} localFrame={localFrame} color="#ffffff" />
          <SparkleStar x={495} y={560} size={28} localFrame={localFrame} phase={1.8} />
          <SparkleStar x={605} y={760} size={24} localFrame={localFrame} phase={3.1} />
        </svg>
      );

    case "skyline_crystal_finale": {
      // Climax builds from 0 -> 1 across 56 frames (16.25-18.58s), exploding the entire District 5 skyline in magenta->gold->cyan!
      const blast = interpolate(localFrame, [4, 30], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
      return (
        <>
          {/* Dreamy pastel twilight-aurora sky wash over upper night horizon */}
          <div
            style={{
              position: "absolute",
              inset: 0,
              background:
                "linear-gradient(170deg, rgba(112,68,215,0.52) 0%, rgba(255,78,176,0.44) 36%, rgba(255,212,110,0.34) 64%, rgba(36,225,255,0.46) 100%)",
              mixBlendMode: "screen",
              opacity: 0.55 + blast * 0.4,
            }}
          />
          <div
            style={{
              position: "absolute",
              inset: 0,
              background:
                "linear-gradient(105deg, rgba(255,34,148,0.68) 0%, rgba(182,76,255,0.52) 32%, rgba(255,212,72,0.50) 64%, rgba(36,232,255,0.66) 100%)",
              mixBlendMode: "color-dodge",
              opacity: blast * 0.85,
            }}
          />
          <svg viewBox="0 0 1080 1080" style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>
            {/* Twin colossal rainbow lasso ribbons sweeping around the entire District 5 4-school skyline! */}
            <RainbowRibbon
              d="M -40,860 C 260,640 580,540 1040,560 C 1100,580 960,720 680,740 C 360,760 120,600 -20,420"
              progress={Math.min(1, localFrame / 28)}
              width={30}
            />
            <RainbowRibbon
              d="M 1120,440 C 780,500 480,620 80,640 C 180,460 540,360 980,380"
              progress={Math.min(1, (localFrame + 5) / 30)}
              width={18}
              gradId="prismGradH"
            />
            {/* 28 sparkling 4-point crystal stars erupting across every District 5 campus roof! */}
            {Array.from({ length: 28 }).map((_, i) => {
              const appear = localFrame >= 6 + Math.floor(i * 0.9);
              if (!appear) return null;
              const sx = 65 + ((i * 197) % 950);
              const sy = 240 + ((i * 131) % 480);
              const col = i % 3 === 0 ? "#ffffff" : i % 3 === 1 ? "#fff29a" : "#7df5ff";
              return <SparkleStar key={i} x={sx} y={sy} size={18 + (i % 4) * 9} localFrame={localFrame} phase={i * 0.9} color={col} />;
            })}
          </svg>
        </>
      );
    }

    case "minimal_black_outro": {
      const showBrand = localFrame >= 28;
      return (
        <AbsoluteFill
          style={{
            backgroundColor: "#000000",
            alignItems: "center",
            justifyContent: "center",
            fontFamily: "'Space Grotesk', 'Montserrat', sans-serif",
            color: "#ffffff",
            letterSpacing: "0.14em",
          }}
        >
          {!showBrand ? (
            <div style={{ fontSize: 28, fontWeight: 600, opacity: interpolate(localFrame, [0, 5], [0, 0.96], { extrapolateRight: "clamp" }) }}>
              This is what falling in love feels like - JVKE
            </div>
          ) : (
            <div style={{ textAlign: "center" }}>
              <div style={{ fontSize: 34, fontWeight: 700, letterSpacing: "0.28em" }}>@LONGME179</div>
              <div style={{ fontSize: 16, fontWeight: 600, opacity: 0.62, marginTop: 14, letterSpacing: "0.32em" }}>
                SAIGON · DISTRICT 5 · HCMUE
              </div>
            </div>
          )}
        </AbsoluteFill>
      );
    }
  }
};

export const SaigonPrismEdit: React.FC = () => {
  const frame = useCurrentFrame();

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      <PrismSvgDefs />
      <Audio src={staticFile("school08_motion_edit/audio/master_mix.wav")} />

      {PRISM_SHOTS.map((shot) => {
        const dur = shot.endFrame - shot.startFrame;
        return (
          <Sequence key={shot.id} from={shot.startFrame} durationInFrames={dur}>
            <ShotRenderer shot={shot} duration={dur} globalFrame={frame} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};

const ShotRenderer: React.FC<{ shot: PrismShotSpec; duration: number; globalFrame: number }> = ({
  shot,
  duration,
}) => {
  const localFrame = useCurrentFrame();
  const u = localFrame / Math.max(1, duration - 1);

  // Authentic @solplayground 12fps posterized camera motion on the base footage + whip-zoom punch at shot start!
  const steppedU = Math.floor(localFrame / 2) / Math.max(1, Math.floor((duration - 1) / 2));
  const baseScale = interpolate(steppedU, [0, 1], [shot.zoomFrom ?? 1.0, shot.zoomTo ?? 1.08]);
  const whipPunch =
    shot.effect !== "minimal_black_outro"
      ? interpolate(localFrame, [0, 3], [0.09, 0], { extrapolateRight: "clamp" })
      : 0;
  const whipBlur =
    shot.effect !== "minimal_black_outro"
      ? interpolate(localFrame, [0, 3], [6.5, 0], { extrapolateRight: "clamp" })
      : 0;
  const flashOp =
    shot.effect !== "minimal_black_outro" && shot.id !== "S01"
      ? interpolate(localFrame, [0, 3], [0.38, 0], { extrapolateRight: "clamp" })
      : 0;

  // Shot 11 signature comic/ink freeze filter during frames 24..30
  const isComicFreeze = shot.effect === "adv_wavy_comic_flash" && localFrame >= 24 && localFrame <= 30;
  const dynamicFilter = isComicFreeze
    ? "contrast(2.6) saturate(0.25) brightness(1.35)"
    : `${shot.videoFilter ?? ""}${whipBlur > 0.2 ? ` blur(${whipBlur.toFixed(1)}px)` : ""}`;

  return (
    <AbsoluteFill style={{ overflow: "hidden", backgroundColor: "#04060c" }}>
      {shot.clip && (
        <AbsoluteFill
          style={{
            transform: `scale(${(baseScale + whipPunch).toFixed(4)})`,
            filter: dynamicFilter || undefined,
          }}
        >
          <OffthreadVideo
            src={staticFile(`school08_motion_edit/clips/${shot.clip}`)}
            playbackRate={shot.playbackRate ?? 1.0}
            muted
            style={{ width: "100%", height: "100%", objectFit: "cover" }}
          />
        </AbsoluteFill>
      )}

      {/* Bespoke Per-Shot Iridescent Motion Graphics Layer */}
      <ShotMotionGraphics shot={shot} localFrame={localFrame} duration={duration} />

      {/* Editorial Playfair Display Kinetic Lyrics */}
      {shot.lyric && (
        <EditorialLyric
          xPct={shot.lyric.xPct}
          yPct={shot.lyric.yPct}
          align={shot.lyric.align}
          darkInk={shot.lyric.darkInk}
          spans={shot.lyric.spans}
          localFrame={localFrame}
        />
      )}

      {/* Prismatic Smash-Cut Flash + Subtle Film Vignette */}
      {flashOp > 0.01 && (
        <AbsoluteFill
          style={{
            background: "radial-gradient(circle, rgba(255,255,255,0.95) 0%, rgba(140,220,255,0.45) 65%, rgba(255,90,190,0.2) 100%)",
            opacity: flashOp,
            mixBlendMode: "screen",
            pointerEvents: "none",
          }}
        />
      )}
      {shot.effect !== "minimal_black_outro" && (
        <AbsoluteFill
          style={{
            background:
              "radial-gradient(circle at 50% 50%, transparent 62%, rgba(6,8,18,0.42) 100%)",
            pointerEvents: "none",
          }}
        />
      )}
    </AbsoluteFill>
  );
};
