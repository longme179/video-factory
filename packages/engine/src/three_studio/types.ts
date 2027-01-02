import type { LiminalOverlayBundle } from "../liminal/types";

export type Vec3 = [number, number, number];

export type FilmicMood =
  | "filmic_daylight"
  | "filmic_twilight"
  | "filmic_dusk"
  | "filmic_dark_academia"
  | "filmic_eclipse"
  | "backrooms_fluorescent"
  | "poolrooms_cyan"
  | "dreamcore_bliss"
  | "analog_crt_night";

export interface FaceStateSpec {
  brow?: "neutral" | "happy" | "worried" | "angry" | "smug" | "shock" | "sad" | "deadpan";
  lid?: "open" | "half_smug" | "half_tired" | "closed_blink" | "happy_crescent";
  mouth?: "closed" | "A" | "E" | "I" | "O" | "U" | "F" | "M" | "smile" | "smirk" | "frown" | "shock_O";
  pupil?: "normal" | "tiny";
  fx?: "blush" | "sweat" | "silver_glow" | "gold_glow" | "crimson_glow" | "none";
  fx_strength?: number;
  speaking_role?: string;
}

export interface HeldPropSpec {
  glb: string;
  hand: "L" | "R";
  offset?: Vec3;
  rot_deg?: Vec3;
  scale?: number;
}

export type CastPreset =
  | "leo"
  | "marcus"
  | "maya"
  | "mr_cole"
  | "chef_sam"
  | "milo"
  | "sv_pe_male"
  | "sv_pe_female"
  | "sv_aodai"
  | "sv_shirt_male"
  | "sv_pastel_female"
  | "sv_club_polo"
  | "guard_bac"
  | "lecturer_ms_lan"
  | "canteen_co"
  | "thth_student";

export type CrowdPreset =
  | "off"
  | "quiet_evening"
  | "busy_morning"
  | "recess"
  | "event_packed";

export interface ActorSpec {
  id: string;
  preset: CastPreset;
  pos_bl: Vec3;
  end_pos_bl?: Vec3;
  rot_z_deg: number;
  /** Optional uniform scale multiplier (default 1.0; e.g. 8.5 for towering rooftop boss) */
  scale?: number;
  action: string;
  action_speed?: number;
  action_loop?: boolean;
  phase_offset_s?: number;
  look_at_bl?: Vec3;
  face?: FaceStateSpec;
  party_hat?: "party_hat_blue" | "party_hat_orange" | "party_hat_mini_gold" | "knit_beanie" | "gold_crown" | null;
  held_prop?: HeldPropSpec | null;
  /** Keep actor in vivid full color when shot.world_desaturate is true (defaults true for leo) */
  keep_color?: boolean;
}

export interface ScreenSlideSpec {
  png: string;
  pos_bl: Vec3;
  size?: [number, number];
  rot_z_deg?: number;
}

export interface BalloonSpec {
  pos_bl: Vec3;
  color?: string;
  scale?: number;
  bob_phase?: number;
}

export interface PropSyncSpec {
  mode: "dribble" | "throw_release" | "follow_bone";
  actor_id: string;
  hand?: "L" | "R";
  bone?: string;
  /** Local offset in bone space (Three.js meters; default palm center [0, 0.056, 0]) */
  offset_local?: Vec3;
  /** Floor height in Blender Z meters (defaults to actor ground Z) */
  floor_z?: number;
  /** Prop spherical radius for exact floor & palm surface contact (default 0.132 for basketball) */
  ball_radius?: number;
  /** Bounce cycles per animation clip loop (default 2 for act_dribble_ball) */
  bounces_per_clip?: number;
  /** Exact seconds into shot when ball releases from hand during throw_release (overrides release_u) */
  release_s?: number;
  /** Normalized shot progress [0..1] when ball releases from hand during throw_release (default 0.46) */
  release_u?: number;
  /** Target world Blender [X,Y,Z] after release_u (defaults to prop.end_pos_bl) */
  target_bl?: Vec3;
  /** Parabolic arc apex lift in meters after release (default 1.35) */
  arc_height?: number;
}

export interface PropSpec {
  id: string;
  glb: string;
  pos_bl: Vec3;
  end_pos_bl?: Vec3;
  rot_deg?: Vec3;
  scale?: number;
  bounce_amp?: number;
  bounce_hz?: number;
  /** Live bone-anchored spatial sync (guarantees 1:1 palm-to-prop contact!) */
  sync?: PropSyncSpec;
}

export interface StringLightSpec {
  start_bl: Vec3;
  end_bl: Vec3;
  count?: number;
  sag?: number;
  colors?: string[];
}

export interface VfxSpec {
  id: string;
  kind:
    | "huss"
    | "minus2"
    | "fail_3"
    | "score_525"
    | "aura_zero"
    | "exclamation"
    | "question"
    | "impact_flash"
    | "impact_silhouette"
    | "speedlines"
    | "spark_burst"
    | "slash_arc"
    | "aura_pillar"
    | "aura_shockwave";
  pos_bl?: Vec3;
  start_s: number;
  duration_s: number;
  scale?: number;
  color?: string;
  secondary_color?: string;
}

export interface CameraShotSpec {
  mode: "custom" | "aerial_dive" | "profile_90" | "ots" | "closeup" | "prop_insert";
  // Custom / aerial_dive params (Blender Z-up coordinates)
  loc_bl?: Vec3;
  end_loc_bl?: Vec3;
  target_bl?: Vec3;
  end_target_bl?: Vec3;
  // 180-deg directing presets
  speaker_id?: string;
  listener_id?: string;
  cam_side?: 1 | -1;
  // Prop insert
  prop_pos_bl?: Vec3;
  approach_xy?: [number, number];
  dist_m?: number;
  // Lens & FX
  lens_mm: number;
  punch_lens_mm?: number;
  fstop?: number;
  shake_amp?: number;
  /** Subtle continuous low-freq handheld camera drift (non-strobing, keeps frame alive during hype cuts) */
  handheld_energy?: number;
}

export interface ShotEntry {
  id: string;
  start_s: number;
  end_s: number;
  zone_glb:
    | "campus_full"
    | "stage_lecture_hall_v3"
    | "zone1_block_a_gate"
    | "zone2_lobbyb_canteen"
    | "zone3_gym"
    | "zone4_baobab_libg"
    | "zone5_sanm_court"
    | "campus_aerial_lod";
  mood: FilmicMood;
  focus_bl: Vec3;
  camera: CameraShotSpec;
  actors: ActorSpec[];
  props?: PropSpec[];
  string_lights?: StringLightSpec[];
  balloons?: BalloonSpec[];
  screen_slide?: ScreenSlideSpec | null;
  vfx?: VfxSpec[];
  disco_pos_bl?: Vec3;
  fog_density?: number;
  enable_motes?: boolean;
  enable_confetti?: boolean;
  /** True 3D selective-color time-freeze: desaturates stage & crowd to monochrome while hero stays vivid */
  world_desaturate?: boolean;
  /** Falling glowing star-streaks drifting down into a luminous pool around focus_bl */
  enable_falling_stars?: boolean;
  /** Optional color override for falling stars / ground pool (default silver-cyan "#a8ecff") */
  star_color?: string;
  /** Optional bold hook badge at top of frame (e.g., "MY AURA BROKE THE CURVE") */
  top_badge?: string;
  /** Optional subtle small bottom tag (e.g. "DANCING IS ILLEGAL") */
  bottom_tag?: string;
  /** Explosive decaying zoom-punch + whip-blur burst on the first ~0.20s of a beat-cut shot */
  whip_zoom_punch?: number;
  /** Enable pure Beat Time-Jump inside this shot: on each beat hit, skip forward by `beat_chop_jump_s` and keep looping (ZERO camera shake/zoom!) */
  beat_chop?: boolean;
  /** Seconds to jump forward in the dance clip on every beat hit (default 0.24s) */
  beat_chop_jump_s?: number;
  /** Hard cut to solid black frame (e.g. final outro cut) */
  blackout?: boolean;
  /** Dramatic overhead theatrical Noir-Plus spotlight pool (dims ambient room to deep shadows & blasts crisp circle pool onto solo hero!) */
  noir_spotlight?: boolean;
  film_grain?: number;
  /** Ambient campus crowd density preset (defaults to "busy_morning" on outdoor campus_full, "off" on lecture hall) */
  crowdPreset?: CrowdPreset;
  /** Render surrounding 500m Saigon/District 5 city context around HCMUE when city_context_500m.glb is present (defaults true on campus_full) */
  showCityContext?: boolean;
  /** Attach a handheld POV flashlight spotlight mounted to camera looking toward target (Analog / Backrooms / POV Rules) */
  flashlight?: boolean | { intensity?: number; color?: string; angle?: number; distance?: number };
  /** TikTok Liminal/Analog HUD overlays (iOS Rule Banner, Held Smartphone, VHS Camcorder OSD, Weirdcore Text, Mandela Censor Box) */
  overlays?: LiminalOverlayBundle;
  /** Shift main subtitles cleanly above the held smartphone HUD (`bottom: 615`) to preserve TikTok 9:16 safe-zones */
  caption_above_phone?: boolean;
}

export interface ThreeCue {
  id: string;
  role: "minh" | "khai" | "linh" | "hung" | "chu_nam" | "leo" | "kevin" | "linda" | "professor" | "student";
  speaker: string;
  style: "hook" | "calm" | "whisper" | "authority" | "shout" | "taunt" | "hype" | "warm" | "punch" | "noir_center" | "stamp";
  text: string;
  start: number;
  end: number;
}

export interface RenderProfileSpec {
  enableN8AO?: boolean;
  enableDOF?: boolean;
  enableGodRays?: boolean;
  enableBlockAPracticals?: boolean;
  enableGroundSheen?: boolean;
  enableMieClouds?: boolean;
  enableLightBending?: boolean;
  enablePBRTextures?: boolean;
  enableSetDressing?: boolean;
  pbrNormalStrength?: number;
  shadowMapSize?: 1024 | 2048 | 4096;
  aoRadius?: number;
  aoIntensity?: number;
  filmGrain?: number;
  /** High-contrast Noir Black & White cinema grade (e.g. viral Roblox Noir edit style) */
  noir_bw?: boolean;
  /** Noir-Plus silver-halide film grade (keeps ~18% moody tonal tint instead of dead flat B&W!) */
  noir_plus?: boolean;
  noir_contrast?: number;
  caption_mode?: "default" | "noir_center_pop";
  crowdPreset?: CrowdPreset;
  showCityContext?: boolean;
  /** Lift pure blacks toward #242229 for authentic CRT phosphor glow (Mandela / Local 58 style) */
  crt_black_lift?: boolean;
  /** Custom bloom intensity override (e.g. 0.72 for Dreamcore Bliss halation) */
  dream_bloom_intensity?: number;
}

export interface ThreeStudioTimeline {
  episode_id: string;
  title: string;
  preset?: string;
  /** Optional ntsc-rs VHS preset name applied automatically after render (e.g. "vhs_1989_kane") */
  vhs_preset?: string | null;
  /** Enable post-render frame-0 vs frame-N seamless loop verification in vf-guard */
  expect_seamless_loop?: boolean;
  renderProfile?: RenderProfileSpec;
  crowdPreset?: CrowdPreset;
  showCityContext?: boolean;
  fps: number;
  duration_s: number;
  total_frames: number;
  width: number;
  height: number;
  audioSrc?: string;
  fontSrc?: string;
  channelHandle: string;
  showWatermark: boolean;
  enableN8AO?: boolean;
  enableDOF?: boolean;
  silent_caption_windows?: [number, number][];
  /** Exact audio-detected beat-hit timestamps (seconds) driving Beat-Chop keyframe jumps & camera bounce */
  beat_times_s?: number[];
  cues: ThreeCue[];
  visemes?: Record<string, Record<string, string>>;
  shots: ShotEntry[];
}
