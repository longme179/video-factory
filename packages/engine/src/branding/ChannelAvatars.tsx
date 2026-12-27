import React from "react";
import { AbsoluteFill } from "remotion";

/**
 * PFP Option A (1080x1080): "Obsidian Chronometer & Harmonic Pulse"
 * Luxury Swiss watchmaker bezel × oscilloscope wave × orbital gold/cyan/emerald aperture.
 * Zero tiny text — engineered for maximum clarity in a 48px circular TikTok/YouTube avatar crop.
 */
export const PfpObsidianEmblem: React.FC = () => {
  const cx = 540;
  const cy = 540;

  // Build smooth glowing harmonic wave across the inner chronometer dial
  const wavePts: string[] = [];
  for (let i = 0; i <= 120; i++) {
    const u = i / 120; // 0..1
    const x = 250 + u * 580;
    // Windowed rising harmonic pulse (evokes BOTH acoustic soundwave AND exponential compounding!)
    const env = Math.sin(u * Math.PI) ** 1.35;
    const trend = -(u - 0.5) * 95 * env;
    const osc =
      Math.sin(u * Math.PI * 5.0 - 0.4) * 115 * env +
      Math.sin(u * Math.PI * 10.0 + 0.6) * 28 * env;
    const y = cy + trend + osc;
    wavePts.push(`${x.toFixed(1)},${y.toFixed(1)}`);
  }

  return (
    <AbsoluteFill style={{ backgroundColor: "#06080C" }}>
      <svg width={1080} height={1080} viewBox="0 0 1080 1080">
        <defs>
          <radialGradient id="pfpObsBg" cx="50%" cy="44%" r="58%">
            <stop offset="0%" stopColor="#1B2232" />
            <stop offset="52%" stopColor="#0C0F16" />
            <stop offset="100%" stopColor="#050609" />
          </radialGradient>
          <radialGradient id="pfpCenterAura" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#38D9F5" stopOpacity={0.28} />
            <stop offset="45%" stopColor="#D4AF37" stopOpacity={0.14} />
            <stop offset="100%" stopColor="#000000" stopOpacity={0} />
          </radialGradient>
          <linearGradient id="brassRingGrad" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#FFF0B8" />
            <stop offset="32%" stopColor="#D4AF37" />
            <stop offset="68%" stopColor="#9A7620" />
            <stop offset="100%" stopColor="#F5DC8B" />
          </linearGradient>
          <linearGradient id="pulseWaveGrad" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor="#D4AF37" />
            <stop offset="48%" stopColor="#38D9F5" />
            <stop offset="100%" stopColor="#22C58B" />
          </linearGradient>
          <filter id="neonGlow" x="-30%" y="-30%" width="160%" height="160%">
            <feGaussianBlur stdDeviation="12" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>

        {/* Matte Obsidian Backdrop */}
        <rect width={1080} height={1080} fill="url(#pfpObsBg)" />
        <circle cx={cx} cy={cy} r={440} fill="url(#pfpCenterAura)" />

        {/* Subtle circular brushed dial rings */}
        <circle cx={cx} cy={cy} r={430} fill="none" stroke="rgba(212,175,55,0.18)" strokeWidth={3} />
        <circle cx={cx} cy={cy} r={394} fill="#0A0D13" stroke="url(#brassRingGrad)" strokeWidth={14} />
        <circle cx={cx} cy={cy} r={374} fill="none" stroke="rgba(255,240,184,0.22)" strokeWidth={2} />

        {/* 60 Precision Swiss Watchmaker Dial Ticks + 12 Bold Brass Cardinal Markers */}
        {Array.from({ length: 60 }, (_, i) => {
          const deg = i * 6;
          const rad = ((deg - 90) * Math.PI) / 180;
          const isCardinal = i % 5 === 0;
          const isQuarter = i % 15 === 0;
          const rOut = 366;
          const rIn = isQuarter ? 322 : isCardinal ? 336 : 350;
          return (
            <line
              key={i}
              x1={cx + Math.cos(rad) * rIn}
              y1={cy + Math.sin(rad) * rIn}
              x2={cx + Math.cos(rad) * rOut}
              y2={cy + Math.sin(rad) * rOut}
              stroke={isCardinal ? "#E8C66A" : "rgba(212,175,55,0.34)"}
              strokeWidth={isQuarter ? 10 : isCardinal ? 6 : 2.6}
              strokeLinecap="round"
            />
          );
        })}

        {/* Inner Tilted Orbital Ellipse (Category 2 Celestial Orrery nod) */}
        <g transform={`translate(${cx}, ${cy}) rotate(-24)`}>
          <ellipse
            cx={0}
            cy={0}
            rx={292}
            ry={142}
            fill="none"
            stroke="#38D9F5"
            strokeWidth={5}
            strokeOpacity={0.55}
            filter="url(#neonGlow)"
          />
          <circle cx={292} cy={0} r={16} fill="#38D9F5" filter="url(#neonGlow)" />
          <circle cx={292} cy={0} r={7} fill="#FFFFFF" />
          <circle cx={-292} cy={0} r={13} fill="#F2D27A" filter="url(#neonGlow)" />
          <circle cx={-292} cy={0} r={5.5} fill="#FFFFFF" />
        </g>

        {/* Central Dark Machined Aperture Ring */}
        <circle cx={cx} cy={cy} r={222} fill="none" stroke="rgba(212,175,55,0.28)" strokeWidth={3} strokeDasharray="8 10" />

        {/* Glowing Harmonic Soundwave & Growth Pulse */}
        <polyline
          points={wavePts.join(" ")}
          fill="none"
          stroke="url(#pulseWaveGrad)"
          strokeWidth={26}
          strokeOpacity={0.32}
          strokeLinecap="round"
          strokeLinejoin="round"
          filter="url(#neonGlow)"
        />
        <polyline
          points={wavePts.join(" ")}
          fill="none"
          stroke="url(#pulseWaveGrad)"
          strokeWidth={13}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <polyline
          points={wavePts.join(" ")}
          fill="none"
          stroke="#FFFFFF"
          strokeWidth={3.5}
          strokeOpacity={0.78}
          strokeLinecap="round"
          strokeLinejoin="round"
        />

        {/* Radiant leading apex star-dot on right end of wave */}
        <circle cx={830} cy={cy} r={20} fill="#22C58B" filter="url(#neonGlow)" />
        <circle cx={830} cy={cy} r={9} fill="#E6FFF5" />
      </svg>
    </AbsoluteFill>
  );
};

/**
 * PFP Option B (1080x1080): "Midnight Lab Archivist Mascot"
 * Iconic lineless 2D editorial vector portrait — mysterious, calm, smart creator identity for @longme179.
 */
export const PfpMidnightMascot: React.FC = () => {
  const cx = 540;
  const cy = 540;

  return (
    <AbsoluteFill style={{ backgroundColor: "#070B14" }}>
      <svg width={1080} height={1080} viewBox="0 0 1080 1080">
        <defs>
          <radialGradient id="mascotBg" cx="50%" cy="62%" r="60%">
            <stop offset="0%" stopColor="#1E2B44" />
            <stop offset="50%" stopColor="#0D1322" />
            <stop offset="100%" stopColor="#05070D" />
          </radialGradient>
          <radialGradient id="amberDeskGlow" cx="50%" cy="92%" r="55%">
            <stop offset="0%" stopColor="#F6B84E" stopOpacity={0.55} />
            <stop offset="48%" stopColor="#D4AF37" stopOpacity={0.18} />
            <stop offset="100%" stopColor="#000000" stopOpacity={0} />
          </radialGradient>
          <linearGradient id="coatGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#1B2436" />
            <stop offset="100%" stopColor="#0B0F1A" />
          </linearGradient>
          <linearGradient id="lensGrad" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#FFE699" />
            <stop offset="55%" stopColor="#F6B84E" />
            <stop offset="100%" stopColor="#D97724" />
          </linearGradient>
          <filter id="softGlow" x="-30%" y="-30%" width="160%" height="160%">
            <feGaussianBlur stdDeviation="14" result="b" />
            <feMerge>
              <feMergeNode in="b" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
          <clipPath id="badgeClip">
            <circle cx={cx} cy={cy} r={430} />
          </clipPath>
        </defs>

        <rect width={1080} height={1080} fill="#05070D" />

        {/* Circular Masked Editorial Portrait */}
        <g clipPath="url(#badgeClip)">
          <rect width={1080} height={1080} fill="url(#mascotBg)" />
          <rect width={1080} height={1080} fill="url(#amberDeskGlow)" />

          {/* Subtle orbital halo rings behind archivist head */}
          <circle cx={cx} cy={470} r={275} fill="none" stroke="rgba(212,175,55,0.28)" strokeWidth={3.5} />
          <circle cx={cx} cy={470} r={330} fill="none" stroke="rgba(56,217,245,0.18)" strokeWidth={2.5} strokeDasharray="10 14" />

          {/* Glowing orbiting cyan & brass nodes (radial halo, zero filter box clip) */}
          <circle cx={780} cy={335} r={34} fill="#38D9F5" opacity={0.22} />
          <circle cx={780} cy={335} r={14} fill="#38D9F5" />
          <circle cx={780} cy={335} r={6} fill="#FFFFFF" />
          <circle cx={290} cy={360} r={28} fill="#F2D27A" opacity={0.22} />
          <circle cx={290} cy={360} r={11} fill="#F2D27A" />
          <circle cx={290} cy={360} r={4.5} fill="#FFFFFF" />

          {/* Trench / Lab Coat Shoulders & High Collar */}
          <path
            d="M 210 1040 C 235 795 345 705 540 705 C 735 705 845 795 870 1040 Z"
            fill="url(#coatGrad)"
          />
          {/* Warm amber rim-light along shoulders */}
          <path
            d="M 236 960 C 266 792 365 718 540 718 C 715 718 814 792 844 960"
            fill="none"
            stroke="#F6B84E"
            strokeOpacity={0.35}
            strokeWidth={6}
            strokeLinecap="round"
          />
          {/* Stylish Upturned Trench Coat Lapels & Tie/V-neck */}
          <polygon points="410,705 540,860 455,955 375,785" fill="#233047" />
          <polygon points="670,705 540,860 625,955 705,785" fill="#233047" />
          <polygon points="468,712 612,712 540,842" fill="#0B0F18" />
          {/* Warm glowing tie / lab badge glint */}
          <polygon points="528,765 552,765 556,842 540,862 524,842" fill="#D4AF37" opacity={0.85} />

          {/* Neck */}
          <rect x={492} y={625} width={96} height={110} rx={28} fill="#141C2B" />

          {/* Stylized Head Silhouette */}
          <ellipse cx={cx} cy={492} rx={152} ry={178} fill="#121928" stroke="rgba(246,184,78,0.22)" strokeWidth={3} />

          {/* Sleek Styled Nocturnal Hair / Cap Silhouette */}
          <path
            d="M 380 470 C 370 340 445 270 550 272 C 660 274 715 352 700 470 C 675 405 630 375 540 375 C 455 375 408 408 380 470 Z"
            fill="#0A0E18"
          />
          {/* Subtle brass highlight stroke on hair */}
          <path
            d="M 435 316 Q 545 282 645 332"
            fill="none"
            stroke="#D4AF37"
            strokeOpacity={0.32}
            strokeWidth={5}
            strokeLinecap="round"
          />

          {/* ICONIC ROUND GLOWING AMBER GLASSES */}
          {/* Ambient glow around glasses */}
          <circle cx={466} cy={502} r={74} fill="#F6B84E" opacity={0.22} filter="url(#softGlow)" />
          <circle cx={614} cy={502} r={74} fill="#F6B84E" opacity={0.22} filter="url(#softGlow)" />

          {/* Left Lens */}
          <circle cx={466} cy={502} r={54} fill="url(#lensGrad)" stroke="#FFF2C2" strokeWidth={7} />
          {/* Right Lens */}
          <circle cx={614} cy={502} r={54} fill="url(#lensGrad)" stroke="#FFF2C2" strokeWidth={7} />
          {/* Nose Bridge */}
          <path d="M 520 500 Q 540 486 560 500" fill="none" stroke="#FFF2C2" strokeWidth={7} strokeLinecap="round" />

          {/* Tiny Cyan Oscilloscope Wave Reflection Inside Both Lenses! */}
          <path
            d="M 432 504 L 448 504 L 458 486 L 470 518 L 480 496 L 498 504"
            fill="none"
            stroke="#0A1320"
            strokeWidth={4.5}
            strokeLinecap="round"
            strokeLinejoin="round"
            opacity={0.72}
          />
          <path
            d="M 580 504 L 596 504 L 606 486 L 618 518 L 628 496 L 646 504"
            fill="none"
            stroke="#0A1320"
            strokeWidth={4.5}
            strokeLinecap="round"
            strokeLinejoin="round"
            opacity={0.72}
          />

          {/* Subtle Calm Confident Smile Hint */}
          <path
            d="M 510 598 Q 540 612 570 598"
            fill="none"
            stroke="#E8C66A"
            strokeOpacity={0.62}
            strokeWidth={5}
            strokeLinecap="round"
          />
        </g>

        {/* Crisp Luxury Champagne-Brass Outer Circular Frame */}
        <circle cx={cx} cy={cy} r={430} fill="none" stroke="#D4AF37" strokeWidth={10} />
        <circle cx={cx} cy={cy} r={448} fill="none" stroke="rgba(212,175,55,0.28)" strokeWidth={2.5} />
      </svg>
    </AbsoluteFill>
  );
};
