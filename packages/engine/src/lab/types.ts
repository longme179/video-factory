export interface OrganRotorConfig {
  id: number;
  holes: number;
  note: string;
  color: string;
  pan: number;
}

export interface OrganNoteEvent {
  startSec: number;
  endSec: number;
  rotorIdx: number;
  vel: number;
  color: string;
}

export interface LabCaption {
  startSec: number;
  endSec: number;
  lines: string[];
}

export interface LabTelemetryFrame {
  /** phase id */
  p: string;
  /** camera / channel label */
  c: string;
  /** readout mode */
  m: "hz" | "puffs" | "organ";
  /** LED display value string */
  v: string;
  /** LED unit string (HZ / PUFFS/S / BEATS/S) */
  u: string;
  /** active LED phosphor color */
  col: string;
  /** formula string */
  f: string;
  /** sub equation string */
  s: string;
  /** primary rotor/ring angle in degrees */
  a: number;
  /** optional 2nd ring angle in degrees */
  a2?: number;
  /** optional 3rd ring angle in degrees */
  a3?: number;
  /** primary puff/spark flash 0..1 */
  pf: number;
  /** optional 2nd ring spark 0..1 */
  pf2?: number;
  /** optional 3rd ring spark 0..1 */
  pf3?: number;
  /** overall signal amplitude 0..1 */
  amp: number;
  /** normalized log-frequency curve Y 0..1 */
  cy: number;
  /** second oscillator amplitude 0..1 */
  r2: number;
  /** 8-band organ/orrery envelope levels 0..1 */
  sp: number[];
}

export interface LabTimeline {
  episodeId: string;
  category: "lab-sim";
  experiment: string;
  title: string;
  hookBanner: string;
  accentColor?: string;
  accentGlow?: string;
  channelHandle: string;
  fps: number;
  width: number;
  height: number;
  durationSec: number;
  durationInFrames: number;
  audioSrc: string;
  thresholdNormY: number;
  thresholdUpperLabel?: string;
  thresholdLowerLabel?: string;
  scopeHeader?: string;
  organHeader?: string;
  organSubHeader?: string;
  legendTop?: string;
  legendBottom?: string;
  organStartSec: number;
  organEndSec: number;
  organRotors: OrganRotorConfig[];
  organNotes: OrganNoteEvent[];
  captions: LabCaption[];
  frames: LabTelemetryFrame[];
}
