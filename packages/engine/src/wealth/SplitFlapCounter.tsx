import React from "react";

interface SplitFlapCounterProps {
  text: string;
  color: string;
  tileWidth?: number;
  tileHeight?: number;
  fontSize?: number;
  label?: string;
  subLabel?: string;
}

/**
 * Solari-inspired Swiss mechanical split-flap counter tile board.
 * Renders individual matte-obsidian hinged flaps with horizontal split seam & subtle champagne bevel.
 */
export const SplitFlapCounter: React.FC<SplitFlapCounterProps> = ({
  text,
  color,
  tileWidth = 36,
  tileHeight = 52,
  fontSize = 31,
  label,
  subLabel,
}) => {
  const chars = text.split("");

  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 6 }}>
      {label && (
        <div
          style={{
            fontFamily: "'JetBrains Mono', monospace",
            fontSize: 13,
            fontWeight: 700,
            letterSpacing: 2.2,
            color: "rgba(212, 175, 55, 0.78)",
            textTransform: "uppercase",
          }}
        >
          {label}
        </div>
      )}

      <div style={{ display: "flex", alignItems: "center", gap: 4 }}>
        {chars.map((ch, idx) => {
          const isPunct = ch === "," || ch === "." || ch === "$";
          const w = isPunct ? Math.round(tileWidth * 0.68) : tileWidth;
          return (
            <div
              key={idx}
              style={{
                position: "relative",
                width: w,
                height: tileHeight,
                borderRadius: 5,
                background: "linear-gradient(180deg, #1A1E28 0%, #141720 49%, #0C0E14 51%, #11151E 100%)",
                border: "1px solid rgba(212, 175, 55, 0.24)",
                boxShadow: "0 4px 12px rgba(0,0,0,0.65), inset 0 1px 0 rgba(255,255,255,0.08)",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                overflow: "hidden",
              }}
            >
              <span
                style={{
                  fontFamily: "'JetBrains Mono', monospace",
                  fontWeight: 800,
                  fontSize,
                  lineHeight: 1,
                  color,
                  textShadow: `0 0 10px ${color}44`,
                }}
              >
                {ch}
              </span>
              {/* Mechanical horizontal split-flap hinge line */}
              <div
                style={{
                  position: "absolute",
                  left: 0,
                  right: 0,
                  top: "50%",
                  height: 1.5,
                  backgroundColor: "rgba(0, 0, 0, 0.78)",
                  boxShadow: "0 1px 0 rgba(255,255,255,0.06)",
                }}
              />
              {/* Tiny brass hinge pins on left & right edge */}
              <div
                style={{
                  position: "absolute",
                  left: 1,
                  top: "calc(50% - 2px)",
                  width: 3,
                  height: 4,
                  backgroundColor: "rgba(212, 175, 55, 0.45)",
                  borderRadius: 1,
                }}
              />
              <div
                style={{
                  position: "absolute",
                  right: 1,
                  top: "calc(50% - 2px)",
                  width: 3,
                  height: 4,
                  backgroundColor: "rgba(212, 175, 55, 0.45)",
                  borderRadius: 1,
                }}
              />
            </div>
          );
        })}
      </div>

      {subLabel && (
        <div
          style={{
            fontFamily: "'JetBrains Mono', monospace",
            fontSize: 13,
            fontWeight: 700,
            letterSpacing: 1.2,
            color: "rgba(235, 240, 245, 0.68)",
          }}
        >
          {subLabel}
        </div>
      )}
    </div>
  );
};
