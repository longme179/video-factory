import React from "react";
import { SwissGearTurbine } from "./SwissGearTurbine";
import type { CoinEvent, WealthTelemetryFrame, WealthTimeline } from "./types";

interface CoinPhysicsChamberProps {
  timeline: WealthTimeline;
  frameIndex: number;
  current: WealthTelemetryFrame;
}

/** Deterministic pseudo-random [0..1) from integer seed */
function hash01(seed: number): number {
  const x = Math.sin(seed * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
}

/**
 * Dual-Chamber Obsidian Swiss Vault:
 *  - LEFT:  CASH VAULT (0% · 3.2% Inflation Furnace visibly shrinking/oxidizing minted gold coins & emitting crimson embers)
 *  - RIGHT: COMPOUND TURBINE (8% · Swiss Brass Gears spawning cascading emerald interest coins overflowing the vault!)
 */
export const CoinPhysicsChamber: React.FC<CoinPhysicsChamberProps> = ({
  timeline,
  frameIndex,
  current,
}) => {
  const fps = timeline.fps || 60;
  const nowSec = frameIndex / fps;

  // Dual chamber geometry (1080px wide canvas)
  const chW = 456;
  const chH = 740;
  const leftX = 64;
  const rightX = 560;
  const topY = 472;
  const floorY = topY + chH - 28;

  // Compute physical coin visual scale on left (shrinks visibly with real purchasing power: 1.0 -> 0.56!)
  const realRatioL = Math.max(0.35, current.cr / Math.max(1, timeline.principal));
  const coinScaleL = 0.52 + 0.48 * Math.sqrt(realRatioL);
  const heat = current.fh; // 0..1 inflation furnace glow

  // Separate coin events up to current time
  const leftPrincipal: CoinEvent[] = [];
  const leftAsh: CoinEvent[] = [];
  const rightPrincipal: CoinEvent[] = [];
  const rightInterest: CoinEvent[] = [];

  for (const ev of timeline.coinEvents) {
    if (ev.tSec > nowSec) break;
    if (ev.chamber === "L" && ev.kind === "principal") leftPrincipal.push(ev);
    else if (ev.chamber === "L" && ev.kind === "ash") leftAsh.push(ev);
    else if (ev.chamber === "R" && ev.kind === "principal") rightPrincipal.push(ev);
    else if (ev.chamber === "R" && ev.kind === "interest") rightInterest.push(ev);
  }

  // Helper: deterministic parabolic drop + damped bounce into clean stacked rows!
  const renderMintedCoin = (
    key: string,
    cxBase: number,
    slotIdx: number,
    cols: number,
    coinR: number,
    ageSec: number,
    startX: number,
    startY: number,
    chamberLeft: number,
    chamberW: number,
    seed: number,
    variant: "gold" | "oxidized" | "emerald",
    scaleMult: number = 1.0
  ) => {
    const row = Math.floor(slotIdx / cols);
    const col = slotIdx % cols;
    const spacingX = (chamberW - 46) / cols;
    const jitterX = (hash01(seed) - 0.5) * 9;
    const targetX = chamberLeft + 23 + (col + 0.5) * spacingX + jitterX + (row % 2 === 1 ? spacingX * 0.22 : 0);
    const rowHeight = coinR * 1.48;
    const targetY = Math.max(topY + 190, floorY - coinR - row * rowHeight);

    // Parabolic ballistic drop over 0.62s with realistic damped metallic bounce!
    const fallDur = 0.58;
    let x = targetX;
    let y = targetY;
    if (ageSec < fallDur) {
      const u = Math.max(0, ageSec / fallDur);
      // Horizontal ease-out from turbine/chute mouth to slot
      x = startX + (targetX - startX) * (1 - (1 - u) * (1 - u));
      // Gravity parabola + small upward ejection kick on right turbine
      const kick = variant === "emerald" ? -55 * Math.sin(u * Math.PI) : 0;
      y = startY + (targetY - startY) * (u * u) + kick;
    } else if (ageSec < fallDur + 0.34) {
      const b = (ageSec - fallDur) / 0.34;
      // Single damped bounce off the coin pile
      y = targetY - Math.abs(Math.sin(b * Math.PI)) * 18 * (1 - b);
    }

    const r = Math.max(6, coinR * scaleMult);
    const isEmerald = variant === "emerald";
    const isOx = variant === "oxidized";

    const fillMain = isEmerald ? "#178C61" : isOx ? "#6B5644" : "#B8922E";
    const strokeRim = isEmerald ? "#4DF0B3" : isOx ? "#B56A58" : "#F3D98B";
    const innerGlyph = isEmerald ? "#D8FFF0" : isOx ? "#D89A8A" : "#FFF3C4";

    return (
      <g key={key} transform={`translate(${x.toFixed(1)}, ${y.toFixed(1)})`}>
        {/* Subtle metallic drop shadow */}
        <circle cx={1.5} cy={2.5} r={r} fill="rgba(0,0,0,0.45)" />
        {/* Minted coin disc */}
        <circle r={r} fill={fillMain} stroke={strokeRim} strokeWidth={Math.max(1.4, r * 0.14)} />
        {/* Inner milled bezel ring */}
        <circle r={r * 0.72} fill="none" stroke={innerGlyph} strokeWidth={0.9} strokeOpacity={0.42} />
        {/* Tiny embossed $ hallmark */}
        {r >= 10 && (
          <text
            x={0}
            y={r * 0.34}
            textAnchor="middle"
            fill={innerGlyph}
            fillOpacity={0.75}
            fontFamily="'JetBrains Mono', monospace"
            fontWeight={800}
            fontSize={Math.round(r * 0.92)}
          >
            $
          </text>
        )}
      </g>
    );
  };

  // Bottom Chronograph Chart Geometry
  const chartX = 64;
  const chartY = 1244;
  const chartW = 952;
  const chartH = 228;
  const plotLeft = chartX + 26;
  const plotRight = chartX + chartW - 26;
  const plotTop = chartY + 48;
  const plotBottom = chartY + chartH - 34;
  const plotW = plotRight - plotLeft;
  const plotH = plotBottom - plotTop;
  const maxVal = 105000;

  // Build progressive SVG polyline points up to current.y
  const cashPts: string[] = [];
  const compRealPts: string[] = [];
  const compNomPts: string[] = [];
  let headCashX = plotLeft;
  let headCashY = plotBottom - (10000 / maxVal) * plotH;
  let headNomX = plotLeft;
  let headNomY = headCashY;

  for (const pt of timeline.annualCurve) {
    if (pt.year > current.y + 0.01) break;
    const x = plotLeft + (pt.year / timeline.totalYears) * plotW;
    const yc = plotBottom - (pt.cashReal / maxVal) * plotH;
    const ykr = plotBottom - (pt.compReal / maxVal) * plotH;
    const ykn = plotBottom - (pt.compNom / maxVal) * plotH;
    cashPts.push(`${x.toFixed(1)},${yc.toFixed(1)}`);
    compRealPts.push(`${x.toFixed(1)},${ykr.toFixed(1)}`);
    compNomPts.push(`${x.toFixed(1)},${ykn.toFixed(1)}`);
    headCashX = x;
    headCashY = yc;
    headNomX = x;
    headNomY = ykn;
  }
  // Interpolate exact sub-year leading point for silky 60fps progression
  const curX = plotLeft + (current.y / timeline.totalYears) * plotW;
  const curYc = plotBottom - (current.cr / maxVal) * plotH;
  const curYkr = plotBottom - (current.kr / maxVal) * plotH;
  const curYkn = plotBottom - (current.kn / maxVal) * plotH;
  if (current.y > 0) {
    cashPts.push(`${curX.toFixed(1)},${curYc.toFixed(1)}`);
    compRealPts.push(`${curX.toFixed(1)},${curYkr.toFixed(1)}`);
    compNomPts.push(`${curX.toFixed(1)},${curYkn.toFixed(1)}`);
    headCashX = curX;
    headCashY = curYc;
    headNomX = curX;
    headNomY = curYkn;
  }

  return (
    <svg width={1080} height={1920} viewBox="0 0 1080 1920" style={{ position: "absolute", inset: 0 }}>
      <defs>
        <linearGradient id="obsidianChamber" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#12161F" />
          <stop offset="55%" stopColor="#0C0F16" />
          <stop offset="100%" stopColor="#080A0F" />
        </linearGradient>
        <linearGradient id="furnaceGlowGrad" x1="0" y1="1" x2="0" y2="0">
          <stop offset="0%" stopColor="#E04F45" stopOpacity={0.58 * heat} />
          <stop offset="45%" stopColor="#B83227" stopOpacity={0.18 * heat} />
          <stop offset="100%" stopColor="#000000" stopOpacity={0} />
        </linearGradient>
        <linearGradient id="emeraldChamberGlow" x1="0" y1="1" x2="0" y2="0">
          <stop offset="0%" stopColor="#22C58B" stopOpacity={0.28 * Math.min(1, current.y / 22)} />
          <stop offset="55%" stopColor="#22C58B" stopOpacity={0.07 * Math.min(1, current.y / 22)} />
          <stop offset="100%" stopColor="#000000" stopOpacity={0} />
        </linearGradient>
        <clipPath id="leftChamberClip">
          <rect x={leftX + 4} y={topY + 4} width={chW - 8} height={chH - 8} rx={14} />
        </clipPath>
        <clipPath id="rightChamberClip">
          <rect x={rightX + 4} y={topY + 4} width={chW - 8} height={chH - 8} rx={14} />
        </clipPath>
      </defs>

      {/* =================================================================== */}
      {/* LEFT CHAMBER: CASH VAULT (0% · 3.2% INFLATION FURNACE)              */}
      {/* =================================================================== */}
      <g>
        <rect
          x={leftX}
          y={topY}
          width={chW}
          height={chH}
          rx={16}
          fill="url(#obsidianChamber)"
          stroke={heat > 0.25 ? "rgba(224, 79, 69, 0.55)" : "rgba(212, 175, 55, 0.30)"}
          strokeWidth={2}
        />

        {/* Chamber Header Strip */}
        <rect x={leftX + 2} y={topY + 2} width={chW - 4} height={54} rx={14} fill="rgba(255,255,255,0.03)" />
        <text
          x={leftX + chW / 2}
          y={topY + 26}
          textAnchor="middle"
          fill="#E8C66A"
          fontFamily="'Montserrat', sans-serif"
          fontWeight={800}
          fontSize={17}
          letterSpacing={2.2}
        >
          CASH VAULT
        </text>
        <text
          x={leftX + chW / 2}
          y={topY + 45}
          textAnchor="middle"
          fill="#E04F45"
          fontFamily="'JetBrains Mono', monospace"
          fontWeight={700}
          fontSize={13}
          letterSpacing={1.4}
        >
          0% APY · -3.2% INFLATION
        </text>

        <g clipPath="url(#leftChamberClip)">
          {/* Crimson Inflation Furnace heat rising from vault floor */}
          <rect x={leftX} y={topY + 260} width={chW} height={chH - 260} fill="url(#furnaceGlowGrad)" />

          {/* Ghost dashed outline showing ORIGINAL $10,000 pile height so viewer SEES 61% vanish! */}
          <line
            x1={leftX + 24}
            y1={floorY - 122}
            x2={leftX + chW - 24}
            y2={floorY - 122}
            stroke="rgba(212, 175, 55, 0.38)"
            strokeWidth={1.6}
            strokeDasharray="6 6"
          />
          <text
            x={leftX + chW - 28}
            y={floorY - 130}
            textAnchor="end"
            fill="rgba(212, 175, 55, 0.55)"
            fontFamily="'JetBrains Mono', monospace"
            fontSize={12}
            fontWeight={700}
          >
            ORIGINAL $10K VALUE
          </text>

          {/* Minted principal coins physically shrinking & oxidizing as inflation burns! */}
          {leftPrincipal.map((ev, idx) =>
            renderMintedCoin(
              `lp_${idx}`,
              leftX + chW / 2,
              idx,
              6,
              21,
              nowSec - ev.tSec,
              leftX + chW / 2,
              topY + 70,
              leftX,
              chW,
              ev.seed,
              heat > 0.45 ? "oxidized" : "gold",
              coinScaleL
            )
          )}

          {/* Rising glowing crimson inflation ash embers floating upward from the coins! */}
          {leftAsh.map((ev, idx) => {
            const age = nowSec - ev.tSec;
            if (age < 0 || age > 3.2) return null;
            const ex = leftX + 45 + hash01(ev.seed) * (chW - 90) + Math.sin(age * 3.5 + idx) * 16;
            const ey = floorY - 35 - age * 145;
            const op = Math.max(0, 1 - age / 3.2) * 0.82;
            return (
              <g key={`ash_${idx}`} opacity={op}>
                <circle cx={ex} cy={ey} r={4.5} fill="#FF6B57" />
                <circle cx={ex + 14} cy={ey + 18} r={2.5} fill="#F4A236" />
              </g>
            );
          })}

          {/* Furnace grate bars along bottom of Cash Vault */}
          <rect x={leftX} y={floorY + 2} width={chW} height={26} fill="#140C0C" />
          {Array.from({ length: 12 }, (_, i) => (
            <rect
              key={i}
              x={leftX + 18 + i * 36}
              y={floorY + 7}
              width={22}
              height={8}
              rx={2}
              fill="#E04F45"
              opacity={0.14 + 0.72 * heat}
            />
          ))}
        </g>

        {/* Nominal vs Real Value Loss Stamp inside top-center of Left Chamber */}
        <g transform={`translate(${leftX + chW / 2}, ${topY + 128})`}>
          <text
            x={0}
            y={0}
            textAnchor="middle"
            fill="rgba(235, 240, 245, 0.52)"
            fontFamily="'JetBrains Mono', monospace"
            fontSize={13}
            letterSpacing={1.4}
          >
            STATEMENT BALANCE: $10,000
          </text>
          <text
            x={0}
            y={32}
            textAnchor="middle"
            fill="#E04F45"
            fontFamily="'JetBrains Mono', monospace"
            fontWeight={800}
            fontSize={22}
            letterSpacing={1}
          >
            {`-${Math.max(0, Math.round((1 - current.cr / timeline.principal) * 100))}% REAL POWER`}
          </text>
        </g>
      </g>

      {/* =================================================================== */}
      {/* RIGHT CHAMBER: COMPOUND TURBINE (8% ANNUAL SWISS MULTIPLIER)        */}
      {/* =================================================================== */}
      <g>
        <rect
          x={rightX}
          y={topY}
          width={chW}
          height={chH}
          rx={16}
          fill="url(#obsidianChamber)"
          stroke={current.y > 12 ? "rgba(34, 197, 139, 0.62)" : "rgba(212, 175, 55, 0.34)"}
          strokeWidth={2}
        />

        {/* Chamber Header Strip */}
        <rect x={rightX + 2} y={topY + 2} width={chW - 4} height={54} rx={14} fill="rgba(255,255,255,0.03)" />
        <text
          x={rightX + chW / 2}
          y={topY + 26}
          textAnchor="middle"
          fill="#E8C66A"
          fontFamily="'Montserrat', sans-serif"
          fontWeight={800}
          fontSize={17}
          letterSpacing={2.2}
        >
          COMPOUND TURBINE
        </text>
        <text
          x={rightX + chW / 2}
          y={topY + 45}
          textAnchor="middle"
          fill="#22C58B"
          fontFamily="'JetBrains Mono', monospace"
          fontWeight={700}
          fontSize={13}
          letterSpacing={1.4}
        >
          8.0% ANNUAL · S&amp;P AVG
        </text>

        <g clipPath="url(#rightChamberClip)">
          {/* Radiant Emerald Compounding Aura */}
          <rect x={rightX} y={topY + 120} width={chW} height={chH - 120} fill="url(#emeraldChamberGlow)" />

          {/* Precision Swiss Mechanical Brass Multiplier Gears at top of chamber! */}
          <SwissGearTurbine
            cx={rightX + chW / 2}
            cy={topY + 150}
            angleDeg={current.ga}
            energy={Math.min(1, current.y / 22)}
          />

          {/* Minted Gold Principal Base Tokens */}
          {rightPrincipal.map((ev, idx) =>
            renderMintedCoin(
              `rp_${idx}`,
              rightX + chW / 2,
              idx,
              8,
              17.5,
              nowSec - ev.tSec,
              rightX + chW / 2,
              topY + 150,
              rightX,
              chW,
              ev.seed,
              "gold",
              1.0
            )
          )}

          {/* Cascading Minted EMERALD Interest Coins spawned by the Brass Gears! */}
          {rightInterest.map((ev, idx) =>
            renderMintedCoin(
              `ri_${idx}`,
              rightX + chW / 2,
              rightPrincipal.length + idx,
              8,
              16.5,
              nowSec - ev.tSec,
              rightX + chW / 2 + (hash01(ev.seed + 7) - 0.5) * 90,
              topY + 165,
              rightX,
              chW,
              ev.seed,
              "emerald",
              1.0
            )
          )}

          {/* Brushed brass vault floor plate */}
          <rect x={rightX} y={floorY + 2} width={chW} height={26} fill="#101815" />
          <line x1={rightX} y1={floorY + 2} x2={rightX + chW} y2={floorY + 2} stroke="#22C58B" strokeOpacity={0.45} strokeWidth={2} />
        </g>

        {/* Real Purchasing Power Badge below gears */}
        <text
          x={rightX + chW / 2}
          y={topY + 246}
          textAnchor="middle"
          fill="#4DF0B3"
          fontFamily="'JetBrains Mono', monospace"
          fontWeight={700}
          fontSize={14}
          letterSpacing={1.2}
        >
          {`REAL POWER: $${current.kr.toLocaleString("en-US")}`}
        </text>
      </g>

      {/* =================================================================== */}
      {/* BOTTOM LUXURY CHRONOGRAPH CURVE (30-YEAR WEALTH TRAJECTORY)         */}
      {/* =================================================================== */}
      <g>
        <rect
          x={chartX}
          y={chartY}
          width={chartW}
          height={chartH}
          rx={14}
          fill="rgba(10, 13, 19, 0.94)"
          stroke="rgba(212, 175, 55, 0.28)"
          strokeWidth={1.6}
        />

        {/* Header Row */}
        <text
          x={chartX + 26}
          y={chartY + 29}
          fill="#E8C66A"
          fontFamily="'JetBrains Mono', monospace"
          fontWeight={700}
          fontSize={14}
          letterSpacing={2}
        >
          30-YEAR TRAJECTORY
        </text>
        <g transform={`translate(${chartX + chartW - 26}, ${chartY + 29})`}>
          <text
            x={-215}
            y={0}
            textAnchor="end"
            fill="#22C58B"
            fontFamily="'JetBrains Mono', monospace"
            fontWeight={700}
            fontSize={13}
          >
            ● COMPOUND ($100.6K)
          </text>
          <text
            x={0}
            y={0}
            textAnchor="end"
            fill="#E04F45"
            fontFamily="'JetBrains Mono', monospace"
            fontWeight={700}
            fontSize={13}
          >
            ● CASH REAL ($3.9K)
          </text>
        </g>

        {/* Subtle horizontal reference gridlines ($10K, $50K, $100K) */}
        {[10000, 50000, 100000].map((val) => {
          const gy = plotBottom - (val / maxVal) * plotH;
          return (
            <g key={val}>
              <line
                x1={plotLeft}
                y1={gy}
                x2={plotRight}
                y2={gy}
                stroke="rgba(255,255,255,0.07)"
                strokeWidth={1}
                strokeDasharray={val === 10000 ? "4 4" : undefined}
              />
              <text
                x={plotLeft + 4}
                y={gy - 5}
                fill="rgba(235,240,245,0.35)"
                fontFamily="'JetBrains Mono', monospace"
                fontSize={11}
              >
                {`$${val / 1000}K`}
              </text>
            </g>
          );
        })}

        {/* Year X-Axis Labels */}
        {[0, 10, 20, 30].map((yr) => {
          const gx = plotLeft + (yr / 30) * plotW;
          return (
            <text
              key={yr}
              x={gx}
              y={chartY + chartH - 11}
              textAnchor={yr === 0 ? "start" : yr === 30 ? "end" : "middle"}
              fill="rgba(212, 175, 55, 0.55)"
              fontFamily="'JetBrains Mono', monospace"
              fontSize={12}
              fontWeight={700}
            >
              {`YR ${yr}`}
            </text>
          );
        })}

        {/* Compound Real Purchasing Power Dashed Curve ($39.1K) */}
        {compRealPts.length > 1 && (
          <polyline
            points={compRealPts.join(" ")}
            fill="none"
            stroke="#4DF0B3"
            strokeWidth={2}
            strokeOpacity={0.55}
            strokeDasharray="5 5"
          />
        )}

        {/* Compound Nominal Explosive Hockey-Stick Curve ($100.6K) */}
        {compNomPts.length > 1 && (
          <>
            <polyline
              points={compNomPts.join(" ")}
              fill="none"
              stroke="#22C58B"
              strokeWidth={8}
              strokeOpacity={0.18}
              strokeLinecap="round"
              strokeLinejoin="round"
            />
            <polyline
              points={compNomPts.join(" ")}
              fill="none"
              stroke="#22C58B"
              strokeWidth={3.4}
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </>
        )}

        {/* Cash Real Purchasing Power Erosion Curve ($10K -> $3.9K) */}
        {cashPts.length > 1 && (
          <polyline
            points={cashPts.join(" ")}
            fill="none"
            stroke="#E04F45"
            strokeWidth={3.2}
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        )}

        {/* Glowing leading dots */}
        <circle cx={headNomX} cy={headNomY} r={5.5} fill="#D8FFF0" stroke="#22C58B" strokeWidth={2.5} />
        <circle cx={headCashX} cy={headCashY} r={5} fill="#FFD6D2" stroke="#E04F45" strokeWidth={2.5} />

        {/* Live Real Wealth Multiplier Pill in upper-left of chart */}
        {current.y >= 1 && (
          <g transform={`translate(${plotLeft + 92}, ${plotTop + 14})`}>
            <rect
              x={0}
              y={0}
              width={168}
              height={34}
              rx={8}
              fill="rgba(34, 197, 139, 0.14)"
              stroke="rgba(34, 197, 139, 0.55)"
              strokeWidth={1.4}
            />
            <text
              x={84}
              y={22}
              textAnchor="middle"
              fill="#4DF0B3"
              fontFamily="'JetBrains Mono', monospace"
              fontWeight={800}
              fontSize={16}
              letterSpacing={1}
            >
              {`${current.rx.toFixed(1)}× REAL GAP`}
            </text>
          </g>
        )}
      </g>
    </svg>
  );
};
