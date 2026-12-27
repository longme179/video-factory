export interface WealthWord {
  word: string;
  start: number;
  end: number;
  confidence?: number;
}

export interface CoinEvent {
  tSec: number;
  chamber: "L" | "R";
  kind: "principal" | "interest" | "ash";
  prog: number;
  seed: number;
}

export interface AnnualCurvePoint {
  year: number;
  cashReal: number;
  compNom: number;
  compReal: number;
}

export interface WealthTelemetryFrame {
  /** phase id */
  p: "deposit" | "illusion" | "hockey-stick" | "verdict" | "cta";
  /** simulated year 0..30 */
  y: number;
  /** left cash nominal */
  cn: number;
  /** left cash real purchasing power */
  cr: number;
  /** right compound nominal */
  kn: number;
  /** right compound real purchasing power */
  kr: number;
  /** real wealth multiplier ratio (kr / cr) */
  rx: number;
  /** swiss turbine gear rotation angle (deg) */
  ga: number;
  /** left inflation furnace heat 0..1 */
  fh: number;
}

export interface WealthTimeline {
  episodeId: string;
  category: "wealth-machine";
  experiment: string;
  title: string;
  hookHeader: string;
  ctaLabel: string;
  channelHandle: string;
  fps: number;
  width: number;
  height: number;
  durationSec: number;
  durationInFrames: number;
  audioSrc: string;
  principal: number;
  totalYears: number;
  inflationRate: number;
  compoundRate: number;
  milestones: Record<string, number>;
  words: WealthWord[];
  coinEvents: CoinEvent[];
  annualCurve: AnnualCurvePoint[];
  frames: WealthTelemetryFrame[];
}
