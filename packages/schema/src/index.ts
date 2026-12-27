import { z } from "zod";

export const ThemeIdSchema = z.enum([
  "dark-science",
  "folklore-horror",
  "historical-archive",
  "true-crime",
  "warm-editorial",
]);
export type ThemeId = z.infer<typeof ThemeIdSchema>;

export const MascotExpressionSchema = z.enum([
  "neutral",
  "curious",
  "worried",
  "shocked",
  "asleep",
  "determined",
  "pale",
]);
export type MascotExpression = z.infer<typeof MascotExpressionSchema>;

export const MascotSkinSchema = z.enum([
  "deep-sea-researcher",
  "folklore-traveler",
  "arctic-expedition",
  "detective-archivist",
  "lab-engineer",
]);
export type MascotSkin = z.infer<typeof MascotSkinSchema>;

export const TransitionTypeSchema = z.enum([
  "cut",
  "black-flash",
  "crossfade",
  "dip-to-black",
]);
export type TransitionType = z.infer<typeof TransitionTypeSchema>;

export const WordTimestampSchema = z.object({
  word: z.string(),
  start: z.number().nonnegative(),
  end: z.number().nonnegative(),
  confidence: z.number().min(0).max(1).optional(),
});
export type WordTimestamp = z.infer<typeof WordTimestampSchema>;

export const TriggerAnchorSchema = z.object({
  /** Exact word or short phrase from script.txt (case-insensitive match) */
  phrase: z.string().min(1),
  /** 1-based occurrence index when a phrase appears multiple times */
  occurrence: z.number().int().min(1).default(1),
  /** Fine offset in seconds relative to matched word start */
  offsetSec: z.number().default(0),
});
export type TriggerAnchor = z.infer<typeof TriggerAnchorSchema>;

export const AudioCueSchema = z.object({
  id: z.string(),
  /** Procedural DSP generator or bank key, e.g. "sonar_ping", "bloop_groan", "hull_creak", "alarm_beep", "silence_drop" */
  sound: z.string(),
  trigger: TriggerAnchorSchema.optional(),
  /** Explicit time in seconds (used for intro before first spoken word or outro) */
  atSec: z.number().nonnegative().optional(),
  /** Volume gain in dB (-30 to +6) */
  gainDb: z.number().min(-40).max(12).default(0),
  /** Distance/muffle filter: 0 = crisp close, 1 = far/reverb/muffled */
  distance: z.number().min(0).max(1).default(0),
  durationSec: z.number().positive().optional(),
});
export type AudioCue = z.infer<typeof AudioCueSchema>;

export const BgmSegmentSchema = z.object({
  id: z.string(),
  mood: z.enum([
    "abyss-drone",
    "curious-pulse",
    "cold-war-tension",
    "silence",
    "dread-heartbeat",
    "climax-alarm",
    "false-relief",
    "dissonant-outro",
  ]),
  startTrigger: TriggerAnchorSchema.optional(),
  startSec: z.number().nonnegative().optional(),
  gainDb: z.number().min(-40).max(6).default(-14),
  fadeInSec: z.number().min(0).default(0.6),
  fadeOutSec: z.number().min(0).default(0.6),
});
export type BgmSegment = z.infer<typeof BgmSegmentSchema>;

export const SceneArchetypeSchema = z.enum([
  "parallax-exterior",
  "dossier-card",
  "tactical-geo-map",
  "archive-flashback",
  "cutaway-stage",
  "action-insert",
  "editorial-lab",
  "subway-platform",
]);
export type SceneArchetype = z.infer<typeof SceneArchetypeSchema>;

export const SceneDefinitionSchema = z.object({
  id: z.string(),
  archetype: SceneArchetypeSchema,
  /** Start at explicit sec (usually scene 0 at 0.0) OR anchored to spoken trigger phrase */
  startSec: z.number().nonnegative().optional(),
  startTrigger: TriggerAnchorSchema.optional(),
  transitionIn: TransitionTypeSchema.default("cut"),
  /** Arbitrary archetype-specific props validated by the engine */
  props: z.record(z.unknown()).default({}),
});
export type SceneDefinition = z.infer<typeof SceneDefinitionSchema>;

export const EpisodeManifestSchema = z.object({
  id: z.string(),
  title: z.string(),
  subtitle: z.string().optional(),
  channelHandle: z.string().default("@longme179"),
  theme: ThemeIdSchema,
  mascotSkin: MascotSkinSchema,
  fps: z.number().int().default(60),
  width: z.number().int().default(1080),
  height: z.number().int().default(1920),
  introLeadSec: z.number().nonnegative().default(2.6),
  outroTailSec: z.number().nonnegative().default(3.0),
  tts: z
    .object({
      provider: z.enum(["kokoro", "elevenlabs"]).default("kokoro"),
      voice: z.string().default("bm_george"),
      speed: z.number().min(0.6).max(1.4).default(0.95),
    })
    .default({}),
  scenes: z.array(SceneDefinitionSchema).min(1),
  bgmSegments: z.array(BgmSegmentSchema).default([]),
  sfxCues: z.array(AudioCueSchema).default([]),
});
export type EpisodeManifest = z.infer<typeof EpisodeManifestSchema>;

export const ResolvedSceneSchema = z.object({
  id: z.string(),
  archetype: SceneArchetypeSchema,
  startFrame: z.number().int().nonnegative(),
  endFrame: z.number().int().positive(),
  durationInFrames: z.number().int().positive(),
  transitionIn: TransitionTypeSchema,
  props: z.record(z.unknown()),
});
export type ResolvedScene = z.infer<typeof ResolvedSceneSchema>;

export const ResolvedEventSchema = z.object({
  id: z.string(),
  sound: z.string(),
  frame: z.number().int().nonnegative(),
  timeSec: z.number().nonnegative(),
  gainDb: z.number(),
  distance: z.number(),
  durationSec: z.number().optional(),
});
export type ResolvedEvent = z.infer<typeof ResolvedEventSchema>;

export const ResolvedTimelineSchema = z.object({
  episodeId: z.string(),
  title: z.string(),
  channelHandle: z.string(),
  theme: ThemeIdSchema,
  mascotSkin: MascotSkinSchema,
  fps: z.number().int(),
  width: z.number().int(),
  height: z.number().int(),
  durationSec: z.number().positive(),
  durationInFrames: z.number().int().positive(),
  audioSrc: z.string(),
  words: z.array(WordTimestampSchema),
  scenes: z.array(ResolvedSceneSchema),
  events: z.array(ResolvedEventSchema),
});
export type ResolvedTimeline = z.infer<typeof ResolvedTimelineSchema>;
