export interface LyricSpan {
  text: string;
  italic?: boolean;
  sizePx?: number;
  newLine?: boolean;
  delayFrames?: number;
}

export interface PrismShotSpec {
  id: string;
  clip: string | null; // path relative to public/school08_motion_edit/clips/
  startFrame: number;  // 24fps inclusive
  endFrame: number;    // 24fps exclusive
  effect:
    | "traffic_stickers"
    | "sun_halo_sky"
    | "tower_clone_cascade"
    | "pool_infinity_rings"
    | "topdown_overpass_ribbons"
    | "block_a_column_pulse"
    | "moto_flash_arrows"
    | "lhp_celestial_halo"
    | "sgu_giant_clock"
    | "san_m_hud_ring"
    | "adv_wavy_comic_flash"
    | "crosswalk_equalizer"
    | "nvc_chevron_spirals"
    | "river_of_light"
    | "skyline_crystal_finale"
    | "minimal_black_outro";
  playbackRate?: number;
  videoFilter?: string;
  zoomFrom?: number;
  zoomTo?: number;
  lyric?: {
    xPct: number;
    yPct: number;
    align?: "left" | "center" | "right";
    darkInk?: boolean;
    spans: LyricSpan[];
  };
}

export const PRISM_FPS = 24;
export const PRISM_WIDTH = 1080;
export const PRISM_HEIGHT = 1080;
export const PRISM_TOTAL_FRAMES = 504; // 21.00s @ 24fps
export const PRISM_BPM = 129.2;

export const PRISM_SHOTS: PrismShotSpec[] = [
  {
    id: "S01",
    clip: "clip01_traffic_light.mp4",
    startFrame: 0,
    endFrame: 24, // 0.00-1.00s
    effect: "traffic_stickers",
    playbackRate: 1.0,
    videoFilter: "contrast(1.08) saturate(1.22) brightness(1.04)",
    zoomFrom: 1.06,
    zoomTo: 1.0,
  },
  {
    id: "S02",
    clip: "clip02_real_skyline.mp4",
    startFrame: 24,
    endFrame: 54, // 1.00-2.25s
    effect: "sun_halo_sky",
    playbackRate: 1.0,
    videoFilter: "contrast(1.05) saturate(1.30) brightness(1.08)",
    zoomFrom: 1.02,
    zoomTo: 1.12,
    lyric: {
      xPct: 26,
      yPct: 72,
      align: "left",
      spans: [
        { text: "feel like", sizePx: 54, delayFrames: 0 },
        { text: "sun", italic: true, sizePx: 98, newLine: true, delayFrames: 8 },
      ],
    },
  },
  {
    id: "S03",
    clip: "clip03_everrich_night.mp4",
    startFrame: 54,
    endFrame: 80, // 2.25-3.33s
    effect: "tower_clone_cascade",
    playbackRate: 1.0,
    videoFilter: "contrast(1.18) saturate(1.32) brightness(1.08)",
    zoomFrom: 1.0,
    zoomTo: 1.08,
  },
  {
    id: "S04",
    clip: "clip04_real_libg_pool.mp4",
    startFrame: 80,
    endFrame: 110, // 3.33-4.58s
    effect: "pool_infinity_rings",
    playbackRate: 1.15,
    videoFilter: "contrast(1.06) saturate(1.28) brightness(1.08)",
    zoomFrom: 1.02,
    zoomTo: 1.10,
    lyric: {
      xPct: 14,
      yPct: 82,
      align: "left",
      spans: [
        { text: "on my", sizePx: 54, delayFrames: 0 },
        { text: "skin", italic: true, sizePx: 92, newLine: true, delayFrames: 7 },
      ],
    },
  },
  {
    id: "S05",
    clip: "clip05_nvc_overpass_top.mp4",
    startFrame: 110,
    endFrame: 136, // 4.58-5.67s
    effect: "topdown_overpass_ribbons",
    playbackRate: 1.0,
    videoFilter: "contrast(1.12) saturate(1.28) brightness(1.04)",
    zoomFrom: 1.04,
    zoomTo: 1.12,
  },
  {
    id: "S06",
    clip: "clip06_block_a_night.mp4",
    startFrame: 136,
    endFrame: 168, // 5.67-7.00s
    effect: "block_a_column_pulse",
    playbackRate: 1.0,
    videoFilter: "contrast(1.16) saturate(1.30) brightness(1.12)",
    zoomFrom: 1.02,
    zoomTo: 1.10,
    lyric: {
      xPct: 18,
      yPct: 68,
      align: "left",
      spans: [
        { text: "this is", sizePx: 54, delayFrames: 0 },
        { text: "love", italic: true, sizePx: 98, newLine: true, delayFrames: 9 },
      ],
    },
  },
  {
    id: "S07",
    clip: "clip07_moto_flash_night.mp4",
    startFrame: 168,
    endFrame: 178, // 7.00-7.42s
    effect: "moto_flash_arrows",
    playbackRate: 1.25,
    videoFilter: "contrast(1.25) saturate(1.45) brightness(1.15)",
    zoomFrom: 1.08,
    zoomTo: 1.16,
  },
  {
    id: "S08",
    clip: "clip08_lhp_heritage.mp4",
    startFrame: 178,
    endFrame: 222, // 7.42-9.25s
    effect: "lhp_celestial_halo",
    playbackRate: 1.0,
    videoFilter: "contrast(1.08) saturate(1.32) brightness(1.08)",
    zoomFrom: 1.02,
    zoomTo: 1.10,
    lyric: {
      xPct: 14,
      yPct: 26,
      align: "left",
      spans: [
        { text: "I know", sizePx: 58, delayFrames: 2 },
        { text: "it is", italic: true, sizePx: 74, newLine: true, delayFrames: 12 },
      ],
    },
  },
  {
    id: "S09",
    clip: "clip09_sgu_clock_hero.mp4",
    startFrame: 222,
    endFrame: 248, // 9.25-10.33s
    effect: "sgu_giant_clock",
    playbackRate: 1.0,
    videoFilter: "contrast(1.12) saturate(1.28) brightness(1.05)",
    zoomFrom: 1.02,
    zoomTo: 1.09,
    lyric: {
      xPct: 50,
      yPct: 84,
      align: "center",
      spans: [
        { text: "I know", sizePx: 48, delayFrames: 0 },
        { text: "it sounds", italic: true, sizePx: 66, newLine: true, delayFrames: 8 },
      ],
    },
  },
  {
    id: "S10",
    clip: "clip10_san_m_orbit.mp4",
    startFrame: 248,
    endFrame: 274, // 10.33-11.42s
    effect: "san_m_hud_ring",
    playbackRate: 1.0,
    videoFilter: "contrast(1.12) saturate(1.28) brightness(1.06)",
    zoomFrom: 1.04,
    zoomTo: 1.14,
    lyric: {
      xPct: 50,
      yPct: 50,
      align: "center",
      spans: [
        { text: "super", sizePx: 56, delayFrames: 0 },
        { text: "cliché", italic: true, sizePx: 80, newLine: true, delayFrames: 6 },
      ],
    },
  },
  {
    id: "S11",
    clip: "clip11_adv_traffic_diag.mp4",
    startFrame: 274,
    endFrame: 310, // 11.42-12.92s
    effect: "adv_wavy_comic_flash",
    playbackRate: 1.0,
    videoFilter: "contrast(1.12) saturate(1.25) brightness(1.06)",
    zoomFrom: 1.03,
    zoomTo: 1.10,
    lyric: {
      xPct: 78,
      yPct: 82,
      align: "right",
      spans: [
        { text: "but you", sizePx: 46, delayFrames: 4 },
        { text: "make me feel", italic: true, sizePx: 64, newLine: true, delayFrames: 12 },
      ],
    },
  },
  {
    id: "S12",
    clip: "clip12_adv_nvc_crosswalk.mp4",
    startFrame: 310,
    endFrame: 336, // 12.92-14.00s
    effect: "crosswalk_equalizer",
    playbackRate: 1.0,
    videoFilter: "contrast(1.22) saturate(1.36) brightness(1.10)",
    zoomFrom: 1.02,
    zoomTo: 1.10,
    lyric: {
      xPct: 50,
      yPct: 50,
      align: "center",
      spans: [
        { text: "some type", sizePx: 50, delayFrames: 0 },
        { text: "of way", italic: true, sizePx: 74, newLine: true, delayFrames: 7 },
      ],
    },
  },
  {
    id: "S13",
    clip: "clip13_nvc_boulevard_fly.mp4",
    startFrame: 336,
    endFrame: 364, // 14.00-15.17s
    effect: "nvc_chevron_spirals",
    playbackRate: 1.0,
    videoFilter: "contrast(1.10) saturate(1.30) brightness(1.06)",
    zoomFrom: 1.02,
    zoomTo: 1.11,
    lyric: {
      xPct: 28,
      yPct: 72,
      align: "left",
      spans: [{ text: "this is", italic: true, sizePx: 84, delayFrames: 0 }],
    },
  },
  {
    id: "S14",
    clip: "clip14_river_of_light.mp4",
    startFrame: 364,
    endFrame: 390, // 15.17-16.25s
    effect: "river_of_light",
    playbackRate: 1.0,
    videoFilter: "contrast(1.12) saturate(1.35) brightness(1.04)",
    zoomFrom: 1.02,
    zoomTo: 1.14,
    lyric: {
      xPct: 24,
      yPct: 52,
      align: "left",
      spans: [{ text: "falling", italic: true, sizePx: 92, delayFrames: 0 }],
    },
  },
  {
    id: "S15",
    clip: "clip15_district5_finale.mp4",
    startFrame: 390,
    endFrame: 446, // 16.25-18.58s
    effect: "skyline_crystal_finale",
    playbackRate: 1.0,
    videoFilter: "contrast(1.18) saturate(1.42) brightness(1.12)",
    zoomFrom: 1.0,
    zoomTo: 1.14,
    lyric: {
      xPct: 16,
      yPct: 82,
      align: "left",
      spans: [
        { text: "falling", sizePx: 74, delayFrames: 0 },
        { text: "in love", italic: true, sizePx: 96, newLine: true, delayFrames: 20 },
      ],
    },
  },
  {
    id: "S16",
    clip: null,
    startFrame: 446,
    endFrame: 504, // 18.58-21.00s
    effect: "minimal_black_outro",
  },
];
