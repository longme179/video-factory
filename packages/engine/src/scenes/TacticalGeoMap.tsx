import React, { useMemo } from "react";
import { interpolate } from "remotion";
import { geoNaturalEarth1, geoPath } from "d3-geo";
import { feature } from "topojson-client";
import type { Topology, GeometryCollection } from "topojson-specification";
import worldAtlas from "world-atlas/countries-110m.json";
import type { ThemePalette } from "../themes";

interface MapPin {
  label: string;
  lonLat: [number, number];
  isOrigin?: boolean;
}

interface TacticalGeoMapProps {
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
 * Real d3-geo + world-atlas dark tactical vector map with glowing highlighted regions,
 * animated acoustic triangulation beams, and smooth camera zoom-in (matching 00:15-00:17 archetype).
 */
export const TacticalGeoMap: React.FC<TacticalGeoMapProps> = ({
  localFrame,
  durationInFrames,
  fps,
  width,
  height,
  theme,
  props,
}) => {
  const regionTitle = (props.regionTitle as string) || "SOUTH PACIFIC OCEAN";
  const regionSubtitle = (props.regionSubtitle as string) || "50°S · 100°W · POINT NEMO SECTOR";
  const rangeBadge = (props.rangeBadge as string) || "RANGE: 5,000 KM";
  const centerLonLat = (props.centerLonLat as [number, number]) || [-100, -34];
  const baseScale = (props.scale as number) || 460;
  const highlightNames = (props.highlightCountries as string[]) || ["Chile", "Antarctica", "Argentina", "Peru"];
  const pins = (props.pins as MapPin[]) || [
    { label: "BLOOP ORIGIN (50°S, 100°W)", lonLat: [-100, -50], isOrigin: true },
    { label: "HYDROPHONE A · CHILE", lonLat: [-73, -38] },
    { label: "HYDROPHONE B · EASTER ISL.", lonLat: [-109.3, -27.1] },
    { label: "HYDROPHONE C · PACIFIC EQUATOR", lonLat: [-110, -8] },
  ];

  const progress = localFrame / Math.max(1, durationInFrames);
  const zoom = interpolate(progress, [0, 1], [0.95, 1.14]);

  const { countries, projection, pathGen } = useMemo(() => {
    const topo = worldAtlas as unknown as Topology<{ countries: GeometryCollection }>;
    const geo = feature(topo, topo.objects.countries);
    const proj = geoNaturalEarth1()
      .center(centerLonLat)
      .scale(baseScale)
      .translate([width / 2, height * 0.51]);
    return {
      countries: geo.features,
      projection: proj,
      pathGen: geoPath(proj),
    };
  }, [centerLonLat, baseScale, width, height]);

  const originPin = pins.find((p) => p.isOrigin) || pins[0];
  const originXY = projection(originPin.lonLat) || [width / 2, height / 2];
  const t = localFrame / fps;

  return (
    <div
      style={{
        width,
        height,
        backgroundColor: "#040A12",
        position: "relative",
        overflow: "hidden",
      }}
    >
      {/* Tactical Radar Grid */}
      <svg width={width} height={height} style={{ position: "absolute", inset: 0 }}>
        <defs>
          <pattern id="mapGrid" width="54" height="54" patternUnits="userSpaceOnUse">
            <path d="M 54 0 L 0 0 0 54" fill="none" stroke={theme.gridColor} strokeWidth="1" />
          </pattern>
        </defs>
        <rect width={width} height={height} fill="url(#mapGrid)" opacity={0.55} />
      </svg>

      {/* Zooming Vector Map Layer */}
      <svg
        width={width}
        height={height}
        viewBox={`0 0 ${width} ${height}`}
        style={{
          transform: `scale(${zoom})`,
          transformOrigin: "50% 51%",
        }}
      >
        {/* Countries */}
        {countries.map((c, idx) => {
          const name = String((c.properties as Record<string, unknown>)?.name || "");
          const isHighlighted = highlightNames.some((h) => name.toLowerCase().includes(h.toLowerCase()));
          const d = pathGen(c) || "";
          return (
            <path
              key={idx}
              d={d}
              fill={isHighlighted ? "rgba(46, 230, 214, 0.16)" : "#0B1624"}
              stroke={isHighlighted ? theme.accentPrimary : "#1D3550"}
              strokeWidth={isHighlighted ? 2.6 : 1.2}
            />
          );
        })}

        {/* Expanding Acoustic Shockwave Rings from Origin (5,000 km reach!) */}
        {[0, 0.33, 0.66].map((offset, i) => {
          const p = (t * 0.55 + offset) % 1;
          const r = 18 + p * 430;
          return (
            <circle
              key={i}
              cx={originXY[0]}
              cy={originXY[1]}
              r={r}
              fill="none"
              stroke={theme.accentDanger}
              strokeWidth={3.5 * (1 - p * 0.5)}
              opacity={(1 - p) * 0.85}
            />
          );
        })}

        {/* Dashed Triangulation Lines from Origin to Hydrophones */}
        {pins
          .filter((p) => !p.isOrigin)
          .map((pin, idx) => {
            const pt = projection(pin.lonLat);
            if (!pt) return null;
            const lineReveal = interpolate(localFrame, [15 + idx * 14, 42 + idx * 14], [0, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            });
            const ex = originXY[0] + (pt[0] - originXY[0]) * lineReveal;
            const ey = originXY[1] + (pt[1] - originXY[1]) * lineReveal;
            return (
              <g key={pin.label}>
                <line
                  x1={originXY[0]}
                  y1={originXY[1]}
                  x2={ex}
                  y2={ey}
                  stroke={theme.accentPrimary}
                  strokeWidth={2.5}
                  strokeDasharray="10 8"
                  opacity={0.85}
                />
              </g>
            );
          })}

        {/* Pins & Callout Labels */}
        {pins.map((pin, idx) => {
          const pt = projection(pin.lonLat);
          if (!pt) return null;
          const pinOpacity = interpolate(localFrame, [6 + idx * 10, 18 + idx * 10], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          });
          return (
            <g key={pin.label} transform={`translate(${pt[0]}, ${pt[1]})`} opacity={pinOpacity}>
              <circle
                r={pin.isOrigin ? 12 : 8}
                fill={pin.isOrigin ? theme.accentDanger : theme.accentPrimary}
                stroke="#040A12"
                strokeWidth={3}
              />
              <rect
                x={16}
                y={-18}
                width={pin.label.length * 11.5 + 18}
                height={32}
                rx={4}
                fill="rgba(4, 10, 18, 0.84)"
                stroke={pin.isOrigin ? theme.accentDanger : theme.accentPrimary}
                strokeWidth={1.5}
              />
              <text
                x={25}
                y={4}
                fill={pin.isOrigin ? "#FF8A98" : "#E2F8F5"}
                fontFamily="JetBrains Mono, monospace"
                fontSize={17}
                fontWeight={700}
              >
                {pin.label}
              </text>
            </g>
          );
        })}
      </svg>

      {/* Top Region Header */}
      <div
        style={{
          position: "absolute",
          top: 148,
          left: 0,
          right: 0,
          textAlign: "center",
          pointerEvents: "none",
        }}
      >
        <div
          style={{
            fontFamily: "Montserrat, sans-serif",
            fontWeight: 900,
            fontSize: 56,
            letterSpacing: "0.12em",
            color: theme.textPrimary,
            textShadow: "0 4px 18px rgba(0,0,0,0.9)",
          }}
        >
          {regionTitle}
        </div>
        <div
          style={{
            fontFamily: "JetBrains Mono, monospace",
            fontSize: 22,
            letterSpacing: "0.2em",
            color: theme.accentPrimary,
            marginTop: 10,
          }}
        >
          {regionSubtitle}
        </div>
      </div>

      {/* Scale Indicator */}
      <div
        style={{
          position: "absolute",
          top: 310,
          right: 64,
          fontFamily: "JetBrains Mono, monospace",
          fontSize: 20,
          color: theme.accentDanger,
          backgroundColor: "rgba(4,10,18,0.8)",
          padding: "8px 16px",
          border: `1.5px solid ${theme.accentDanger}`,
          borderRadius: 4,
        }}
      >
        {rangeBadge}
      </div>
    </div>
  );
};
