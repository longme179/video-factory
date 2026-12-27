export interface Blocky3DWord {
  word: string;
  start: number;
  end: number;
  confidence?: number;
}

export interface Blocky3DShot {
  id: string;
  startSec: number;
  endSec: number;
  startFrame: number;
  endFrame: number;
}

export interface Blocky3DCaptionTheme {
  primaryColor: string;
  ruleAccentColor: string;
  twistAccentColor: string;
  ruleWords: string[];
  twistWords: string[];
}

export interface Blocky3DTimeline {
  episodeId: string;
  category: "blocky-3d";
  series: string;
  episodeNumber: number;
  title: string;
  channelHandle: string;
  showWatermark: boolean;
  fps: number;
  width: number;
  height: number;
  durationSec: number;
  durationInFrames: number;
  audioSrc: string;
  videoSrc: string;
  captionTheme: Blocky3DCaptionTheme;
  beats: Record<string, number | boolean>;
  shots: Blocky3DShot[];
  words: Blocky3DWord[];
}
