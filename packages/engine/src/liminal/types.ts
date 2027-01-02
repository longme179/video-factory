export interface IosRuleBannerSpec {
  title: string;
  subtitle?: string;
  app_label?: string;
  time_label?: string;
  icon?: string;
  variant?: "rule" | "call" | "alert";
  start_s?: number;
  duration_s?: number;
}

export interface HeldPhoneMessage {
  text: string;
  sender?: "unknown" | "self" | "system";
  at_s?: number;
  highlight?: boolean;
}

export interface HeldPhoneSpec {
  clock: string;
  sender?: string;
  battery_pct?: number;
  signal_bars?: number;
  messages: HeldPhoneMessage[];
  incoming_call?: {
    caller: string;
    status?: string;
    start_s?: number;
    end_s?: number;
  };
}

export interface VhsCamcorderHudSpec {
  date: string;
  /** Starting clock time in seconds of day (e.g. 61410 -> 17:03:30:00) */
  time_start_s?: number;
  label?: string;
  show_rec?: boolean;
  aspect_4_3?: boolean;
  scanlines?: boolean;
}

export interface WeirdcoreTextItem {
  text: string;
  x_pct: number;
  y_pct: number;
  color?: string;
  size_px?: number;
  repeat?: number;
  font?: "serif" | "mono" | "sans" | "impact";
  glow?: boolean;
  start_s?: number;
  end_s?: number;
}

export interface BlackCensorBoxSpec {
  x_pct: number;
  y_pct: number;
  w_pct: number;
  h_pct: number;
  color?: string;
  start_s?: number;
  end_s?: number;
}

export interface LiminalOverlayBundle {
  ios_rule_banner?: IosRuleBannerSpec | null;
  held_phone?: HeldPhoneSpec | null;
  vhs_hud?: VhsCamcorderHudSpec | null;
  weirdcore_text?: WeirdcoreTextItem[];
  black_censor_box?: BlackCensorBoxSpec | null;
}

// ---------------------------------------------------------------------------
// Standalone 2D / Code-Render / Hybrid AI-Still TikTok Liminal Studio Schema
// ---------------------------------------------------------------------------
export type LiminalSceneKind =
  | "eas_broadcast"
  | "scream_loop"
  | "win95_analog"
  | "cutout_puppet"
  | "dreamcore_montage"
  | "blackout_card";

export interface LiminalPuppetLayer {
  /** Path relative to Remotion public/ (e.g., "liminal_assets/creature_hand.png") */
  src: string;
  x_pct?: number;
  y_pct?: number;
  scale?: number;
  scale_peak?: number;
  /** Times (s from scene start) when the layer lunges / pulses */
  pulse_times_s?: number[];
  /** Continuous erratic jitter frequency (Hz) for Doctor Nowhere thrashing */
  thrash_hz?: number;
  thrash_start_s?: number;
  /** Render 4 trailing echo frames for motion-blur thrash */
  motion_echo?: boolean;
  appear_s?: number;
  disappear_s?: number;
  blend_mode?: "normal" | "screen" | "multiply";
  z_index?: number;
}

export interface LiminalSceneEntry {
  id: string;
  kind: LiminalSceneKind;
  start_s: number;
  end_s: number;
  /** Optional background image or video relative to Remotion public/ */
  bg_src?: string;
  bg_is_video?: boolean;
  bg_color?: string;
  /** Optional slow luminance ramp (Doctor Nowhere tt07: #0A0A0A -> #FFFFFF) */
  bg_ramp_to_color?: string;
  /** Gentle Ken Burns zoom from -> to */
  ken_burns?: [number, number];
  /** Optional square 1:1 or 4:3 framed window inside 9:16 black canvas */
  frame_box?: "full" | "square_1_1" | "retro_4_3";
  /** Archival filename tucked under square frame (e.g. "longboy_img0274.jpg") */
  archive_filename?: string;

  // --- EAS Broadcast fields (Local 58) ---
  eas_header?: string;
  eas_title?: string;
  eas_lines?: string[];
  eas_theme?: "black" | "crimson" | "blue" | "hijack_inverted";

  // --- Win95 Analog fields (tt06 Smile Dog) ---
  win95_title?: string;
  win95_body?: string;
  win95_buttons?: [string, string];
  win95_image_src?: string;

  // --- Scream-Seam Loop fields (tt09 Fridge) ---
  calm_image_src?: string;
  blink_image_src?: string;
  scream_image_src?: string;
  scream_head_s?: number;
  scream_tail_s?: number;
  blink_times_s?: number[];

  // --- Cutout Puppet fields (TOE1 / longboy_bonsai) ---
  layers?: LiminalPuppetLayer[];
  /** Overlay glass crack PNGs sitting ABOVE all layers (4th-wall breach!) */
  glass_cracks?: Array<{ src: string; appear_s: number }>;

  // --- Blackout / Confession Card fields ---
  card_lines?: Array<{ text: string; start_s: number; color?: string; font?: "mono" | "serif" | "sans" | "impact" }>;

  // --- Shared overlays ---
  overlays?: LiminalOverlayBundle;
  crt_black_lift?: boolean;
  rgb_split_px?: number;
  film_grain?: number;
  scanlines?: boolean;
  bloom_glow?: boolean;
}

export interface LiminalCue {
  id: string;
  text: string;
  start: number;
  end: number;
  style?: "yellow_analog" | "white_clean" | "whisper" | "karaoke_vn" | "archive_caption" | "red_taunt";
  position?: "bottom" | "above_phone" | "below_box" | "top" | "center";
}

export interface LiminalStudioTimeline {
  episode_id: string;
  title: string;
  preset?: string;
  vhs_preset?: string | null;
  expect_seamless_loop?: boolean;
  fps: number;
  duration_s: number;
  total_frames: number;
  width: number;
  height: number;
  audioSrc?: string;
  channelHandle?: string;
  showWatermark?: boolean;
  cues?: LiminalCue[];
  scenes: LiminalSceneEntry[];
}
