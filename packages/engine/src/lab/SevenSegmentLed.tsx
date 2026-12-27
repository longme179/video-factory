import React from "react";

// Standard 7-segment bitmask: [a(top), b(tr), c(br), d(bot), e(bl), f(tl), g(mid)]
const DIGIT_MAP: Record<string, [number, number, number, number, number, number, number]> = {
  "0": [1, 1, 1, 1, 1, 1, 0],
  "1": [0, 1, 1, 0, 0, 0, 0],
  "2": [1, 1, 0, 1, 1, 0, 1],
  "3": [1, 1, 1, 1, 0, 0, 1],
  "4": [0, 1, 1, 0, 0, 1, 1],
  "5": [1, 0, 1, 1, 0, 1, 1],
  "6": [1, 0, 1, 1, 1, 1, 1],
  "7": [1, 1, 1, 0, 0, 0, 0],
  "8": [1, 1, 1, 1, 1, 1, 1],
  "9": [1, 1, 1, 1, 0, 1, 1],
  "-": [0, 0, 0, 0, 0, 0, 1],
  " ": [0, 0, 0, 0, 0, 0, 0],
};

interface DigitProps {
  char: string;
  color: string;
  ghostColor: string;
  width?: number;
  height?: number;
}

const SingleDigit: React.FC<DigitProps> = ({ char, color, ghostColor, width = 38, height = 66 }) => {
  const segs = DIGIT_MAP[char] ?? DIGIT_MAP[" "];
  const t = 6.2; // segment thickness
  const pad = 2.5;
  const w = width;
  const h = height;
  const mid = h / 2;

  const poly = {
    a: `${pad + t * 0.6},${pad} ${w - pad - t * 0.6},${pad} ${w - pad - t * 1.1},${pad + t} ${pad + t * 1.1},${pad + t}`,
    b: `${w - pad},${pad + t * 0.6} ${w - pad},${mid - t * 0.35} ${w - pad - t},${mid - t * 0.85} ${w - pad - t},${pad + t * 1.15}`,
    c: `${w - pad},${mid + t * 0.35} ${w - pad},${h - pad - t * 0.6} ${w - pad - t},${h - pad - t * 1.15} ${w - pad - t},${mid + t * 0.85}`,
    d: `${pad + t * 1.1},${h - pad - t} ${w - pad - t * 1.1},${h - pad - t} ${w - pad - t * 0.6},${h - pad} ${pad + t * 0.6},${h - pad}`,
    e: `${pad},${mid + t * 0.35} ${pad + t},${mid + t * 0.85} ${pad + t},${h - pad - t * 1.15} ${pad},${h - pad - t * 0.6}`,
    f: `${pad},${pad + t * 0.6} ${pad + t},${pad + t * 1.15} ${pad + t},${mid - t * 0.85} ${pad},${mid - t * 0.35}`,
    g: `${pad + t * 0.7},${mid} ${pad + t * 1.2},${mid - t * 0.5} ${w - pad - t * 1.2},${mid - t * 0.5} ${w - pad - t * 0.7},${mid} ${w - pad - t * 1.2},${mid + t * 0.5} ${pad + t * 1.2},${mid + t * 0.5}`,
  };

  const keys: (keyof typeof poly)[] = ["a", "b", "c", "d", "e", "f", "g"];

  return (
    <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} style={{ overflow: "visible" }}>
      {keys.map((k, idx) => {
        const active = segs[idx] === 1;
        return (
          <polygon
            key={k}
            points={poly[k]}
            fill={active ? color : ghostColor}
            style={active ? { filter: `drop-shadow(0 0 6px ${color})` } : undefined}
          />
        );
      })}
    </svg>
  );
};

interface SevenSegmentLedProps {
  value: string;
  color: string;
  minDigits?: number;
  digitWidth?: number;
  digitHeight?: number;
}

export const SevenSegmentLed: React.FC<SevenSegmentLedProps> = ({
  value,
  color,
  minDigits = 3,
  digitWidth = 40,
  digitHeight = 68,
}) => {
  // Split into digit slots with optional decimal dot attached to the preceding digit
  const tokens: { char: string; hasDot: boolean }[] = [];
  for (let i = 0; i < value.length; i++) {
    const ch = value[i];
    if (ch === ".") {
      if (tokens.length > 0) tokens[tokens.length - 1].hasDot = true;
    } else {
      tokens.push({ char: ch, hasDot: false });
    }
  }
  while (tokens.length < minDigits) {
    tokens.unshift({ char: " ", hasDot: false });
  }

  const ghostColor = "rgba(255, 255, 255, 0.065)";

  return (
    <div style={{ display: "flex", alignItems: "flex-end", gap: 8 }}>
      {tokens.map((tok, i) => (
        <div key={i} style={{ position: "relative", display: "flex", alignItems: "flex-end" }}>
          <SingleDigit
            char={tok.char}
            color={color}
            ghostColor={ghostColor}
            width={digitWidth}
            height={digitHeight}
          />
          {tok.hasDot && (
            <div
              style={{
                width: 7,
                height: 7,
                borderRadius: "50%",
                backgroundColor: color,
                boxShadow: `0 0 8px ${color}`,
                marginLeft: 3,
                marginBottom: 2,
              }}
            />
          )}
        </div>
      ))}
    </div>
  );
};
