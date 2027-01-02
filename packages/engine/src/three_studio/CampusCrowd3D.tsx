import React, { Component, Suspense, useEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { useGLTF } from "@react-three/drei";
import { SkeletonUtils } from "three-stdlib";
import { staticFile } from "remotion";
import { blRotZToThreeYRad, blToThree } from "./coords";
import { createFaceCanvasTexture, drawFaceCanvas, naturalBlinkLid } from "./faceRig4Layer";
import { applyV4PbrToActorOrProp } from "./pbrLibraryV4";
import type { CastPreset, CrowdPreset, Vec3 } from "./types";

const DRACO_PATH = staticFile("draco/");

const PRESET_RANK: Record<CrowdPreset, number> = {
  off: 0,
  quiet_evening: 1,
  busy_morning: 2,
  recess: 3,
  event_packed: 4,
};

const CROWD_EYE_PALETTES: Record<string, string> = {
  leo: "teal",
  marcus: "amber",
  maya: "warm_brown",
  mr_cole: "steel",
  chef_sam: "gold",
  sv_pe_male: "warm_brown",
  sv_pe_female: "warm_brown",
  sv_aodai: "warm_brown",
  sv_shirt_male: "steel",
  sv_pastel_female: "warm_brown",
  sv_club_polo: "amber",
  guard_bac: "steel",
  lecturer_ms_lan: "warm_brown",
  canteen_co: "gold",
  thth_student: "teal",
};

// Clip fallback map so future clips (act_sit_study_write, act_phone_scroll, etc.)
// automatically activate if present in actions_humanoid_v3.glb while gracefully falling back today!
const CLIP_FALLBACKS: Record<string, string[]> = {
  act_sit_study_write: ["act_sit_study_write", "act_sit_bench"],
  act_sit_chat: ["act_sit_chat", "act_sit_bench"],
  act_desk_nap: ["act_desk_nap", "act_sit_bench"],
  act_phone_scroll: ["act_phone_scroll", "act_idle_breathe"],
  act_phone_film: ["act_phone_film", "act_phone_scroll", "act_idle_breathe"],
  act_wave_hello: ["act_wave_hello", "act_talk_animated"],
  act_sip_drink: ["act_sip_drink", "act_idle_breathe"],
  act_clap_cheer: ["act_clap_cheer", "act_party_hop"],
  act_gossip_whisper: ["act_gossip_whisper", "act_talk_animated"],
  act_carry_books_walk: ["act_carry_books_walk", "act_walk_natural"],
  act_lean_rail_chill: ["act_lean_rail_chill", "act_idle_breathe"],
};

interface CrowdAgentDef {
  id: string;
  preset: Exclude<CastPreset, "milo">;
  minPreset: Exclude<CrowdPreset, "off">;
  zone: "sanh_b" | "front_gate" | "courtyard" | "canteen" | "san_m";
  /** Static Blender Z-up position [X, Y, Z] (ignored when waypoints provided) */
  pos_bl: Vec3;
  /** Optional closed/ping-pong walk loop waypoints in Blender Z-up meters */
  waypoints?: Vec3[];
  /** Walking speed in meters/sec along waypoints (default 1.15) */
  walkSpeedMps?: number;
  /** Deterministic starting distance offset along waypoint loop in meters */
  pathOffsetM?: number;
  rot_z_deg: number;
  action: string;
  animSpeed?: number;
  phaseOffset: number;
  blinkSeed: number;
  brow?: "neutral" | "happy" | "smug";
  mouth?: "closed" | "smile" | "smirk";
}

/**
 * Deterministic HCMUE Campus Crowd Roster (100% verified against scene_inventory.json):
 * - Sảnh B (`Z=0.45m`): seated strictly on verified Block B study tables, AVOIDING hero StudyTable_13 `[82.5, 80.8]` & `[76..85, 80..83]`!
 * - Block A Front & Gate 1/2 (`Y=2..14m`): guards near Gate 1/2 + walkers & chatters strictly clear of `Sedan_FrontYard_*` (`Y[6.53,8.47]`) & `I ❤️ HCMUE` (`X[96.3,103.7], Y[8.5,9.5]`)!
 * - Central Courtyard East Open Half (`X=58..96, Y=44..64m`): keeps West motorbike lot (`X=24..55`) 100% clear!
 * - Canteen C Patio (`X=135..152, Y=32..42m`) & Sân M (`X=14..38, Y=185..225m`): Canteen Auntie + patio tables + Sân M hoopers/cheerers!
 */
const CAMPUS_CROWD_ROSTER: CrowdAgentDef[] = [
  // =========================================================================
  // 1. SẢNH B SELF-STUDY HALL (Z = 0.45m) — 10 Seated Students seated cleanly on v4 2-bench tables (Y = ty ± 0.78m, 0° North / 180° South, ZERO clipping!)
  // =========================================================================
  {
    id: "crowd_sanhb_01",
    preset: "sv_shirt_male",
    minPreset: "quiet_evening",
    zone: "sanh_b",
    pos_bl: [82.1, 75.00, 0.45], // StudyTable_12 north detached bench
    rot_z_deg: 8,
    action: "act_sit_study_write",
    animSpeed: 0.94,
    phaseOffset: 0.37,
    blinkSeed: 101,
    brow: "neutral",
    mouth: "closed",
  },
  {
    id: "crowd_sanhb_02",
    preset: "sv_pastel_female",
    minPreset: "quiet_evening",
    zone: "sanh_b",
    pos_bl: [82.9, 73.40, 0.45], // StudyTable_12 south detached bench
    rot_z_deg: 172,
    action: "act_sit_chat",
    animSpeed: 1.04,
    phaseOffset: 1.13,
    blinkSeed: 107,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_sanhb_03",
    preset: "sv_club_polo",
    minPreset: "quiet_evening",
    zone: "sanh_b",
    pos_bl: [88.1, 81.60, 0.45], // StudyTable_16 (88.5, 80.8) north detached bench
    rot_z_deg: -10,
    action: "act_desk_nap",
    animSpeed: 0.88,
    phaseOffset: 2.09,
    blinkSeed: 113,
    brow: "neutral",
    mouth: "closed",
  },
  {
    id: "crowd_sanhb_04",
    preset: "sv_pe_female",
    minPreset: "busy_morning",
    zone: "sanh_b",
    pos_bl: [88.9, 80.00, 0.45], // StudyTable_16 (88.5, 80.8) south detached bench
    rot_z_deg: 172,
    action: "act_sit_study_write",
    animSpeed: 1.08,
    phaseOffset: 0.82,
    blinkSeed: 127,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_sanhb_05",
    preset: "sv_pe_male",
    minPreset: "busy_morning",
    zone: "sanh_b",
    pos_bl: [82.1, 86.80, 0.45], // StudyTable_14 (82.5, 87.6) south detached bench
    rot_z_deg: 184,
    action: "act_sit_study_write",
    animSpeed: 0.96,
    phaseOffset: 1.54,
    blinkSeed: 131,
    brow: "neutral",
    mouth: "closed",
  },
  {
    id: "crowd_sanhb_06",
    preset: "maya",
    minPreset: "busy_morning",
    zone: "sanh_b",
    pos_bl: [88.1, 75.00, 0.45], // StudyTable_15 (88.5, 74.2) north detached bench
    rot_z_deg: 10,
    action: "act_sit_chat",
    animSpeed: 1.02,
    phaseOffset: 2.61,
    blinkSeed: 137,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_sanhb_07",
    preset: "marcus",
    minPreset: "busy_morning",
    zone: "sanh_b",
    pos_bl: [64.4, 81.60, 0.45], // StudyTable_10 (64.0, 80.8) north detached bench
    rot_z_deg: -12,
    action: "act_desk_nap",
    animSpeed: 0.91,
    phaseOffset: 0.49,
    blinkSeed: 139,
    brow: "smug",
    mouth: "smirk",
  },
  {
    id: "crowd_sanhb_08",
    preset: "thth_student",
    minPreset: "busy_morning",
    zone: "sanh_b",
    pos_bl: [63.6, 75.00, 0.45], // StudyTable_09 (64.0, 74.2) north detached bench
    rot_z_deg: 8,
    action: "act_sit_study_write",
    animSpeed: 1.06,
    phaseOffset: 1.88,
    blinkSeed: 149,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_sanhb_09",
    preset: "sv_shirt_male",
    minPreset: "recess",
    zone: "sanh_b",
    pos_bl: [88.5, 86.80, 0.45], // StudyTable_17 (88.5, 87.6) south detached bench
    rot_z_deg: 176,
    action: "act_sit_chat",
    animSpeed: 0.98,
    phaseOffset: 0.95,
    blinkSeed: 151,
    brow: "neutral",
    mouth: "smile",
  },
  {
    id: "crowd_sanhb_10",
    preset: "sv_pastel_female",
    minPreset: "event_packed",
    zone: "sanh_b",
    pos_bl: [56.8, 81.60, 0.45], // StudyTable_07 (56.8, 80.8) north detached bench
    rot_z_deg: 6,
    action: "act_sit_study_write",
    animSpeed: 1.03,
    phaseOffset: 2.33,
    blinkSeed: 157,
    brow: "happy",
    mouth: "smile",
  },

  // =========================================================================
  // 2. BLOCK A FRONT APRON & GATE 1/2 (Y = 2..14m, Z = 0.03m)
  //    Strictly clears Sedan_FrontYard_00..05 (X[87..131], Y[6.5..8.5]) & I ❤️ HCMUE!
  // =========================================================================
  {
    id: "crowd_front_guard_g1",
    preset: "guard_bac",
    minPreset: "quiet_evening",
    zone: "front_gate",
    pos_bl: [70.0, 2.7, 0.03], // Beside Gate 1 GuardUmbrellaStall
    rot_z_deg: -18,
    action: "act_idle_breathe",
    animSpeed: 0.92,
    phaseOffset: 0.25,
    blinkSeed: 163,
    brow: "neutral",
    mouth: "closed",
  },
  {
    id: "crowd_front_guard_g2",
    preset: "guard_bac",
    minPreset: "recess",
    zone: "front_gate",
    pos_bl: [11.8, 2.7, 0.03], // Beside Gate 2 GuardBooth
    rot_z_deg: 22,
    action: "act_idle_breathe",
    animSpeed: 0.95,
    phaseOffset: 1.42,
    blinkSeed: 167,
    brow: "neutral",
    mouth: "closed",
  },
  {
    id: "crowd_front_walk_01",
    preset: "sv_pe_male",
    minPreset: "quiet_evening",
    zone: "front_gate",
    pos_bl: [64.0, 4.2, 0.03],
    waypoints: [
      [64.0, 4.2, 0.03],
      [94.0, 4.2, 0.03],
      [64.0, 4.2, 0.03],
    ],
    walkSpeedMps: 1.18,
    pathOffsetM: 4.5,
    rot_z_deg: 90,
    action: "act_walk_natural",
    phaseOffset: 0.14,
    blinkSeed: 173,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_front_walk_02",
    preset: "sv_aodai",
    minPreset: "busy_morning",
    zone: "front_gate",
    pos_bl: [118.0, 3.6, 0.03],
    waypoints: [
      [118.0, 3.6, 0.03],
      [84.0, 3.6, 0.03],
      [118.0, 3.6, 0.03],
    ],
    walkSpeedMps: 1.02,
    pathOffsetM: 11.2,
    rot_z_deg: -90,
    action: "act_walk_natural",
    phaseOffset: 0.61,
    blinkSeed: 179,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_front_walk_03",
    preset: "sv_shirt_male",
    minPreset: "busy_morning",
    zone: "front_gate",
    pos_bl: [66.0, 3.2, 0.03],
    waypoints: [
      [66.0, 3.2, 0.03],
      [60.0, 9.8, 0.03],
      [44.0, 9.8, 0.03],
      [60.0, 9.8, 0.03],
      [66.0, 3.2, 0.03],
    ],
    walkSpeedMps: 1.24,
    pathOffsetM: 8.7,
    rot_z_deg: 180,
    action: "act_walk_natural",
    phaseOffset: 0.89,
    blinkSeed: 181,
    brow: "neutral",
    mouth: "closed",
  },
  {
    id: "crowd_front_walk_04",
    preset: "sv_pastel_female",
    minPreset: "busy_morning",
    zone: "front_gate",
    pos_bl: [32.0, 5.2, 0.03],
    waypoints: [
      [32.0, 5.2, 0.03],
      [62.0, 5.2, 0.03],
      [32.0, 5.2, 0.03],
    ],
    walkSpeedMps: 1.08,
    pathOffsetM: 16.4,
    rot_z_deg: 90,
    action: "act_walk_natural",
    phaseOffset: 1.27,
    blinkSeed: 191,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_front_walk_05",
    preset: "thth_student",
    minPreset: "busy_morning",
    zone: "front_gate",
    pos_bl: [14.0, 4.4, 0.03],
    waypoints: [
      [14.0, 4.4, 0.03],
      [42.0, 4.4, 0.03],
      [14.0, 4.4, 0.03],
    ],
    walkSpeedMps: 1.2,
    pathOffsetM: 9.3,
    rot_z_deg: 90,
    action: "act_walk_natural",
    phaseOffset: 1.73,
    blinkSeed: 193,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_front_walk_06",
    preset: "lecturer_ms_lan",
    minPreset: "busy_morning",
    zone: "front_gate",
    pos_bl: [94.0, 4.8, 0.03],
    waypoints: [
      [94.0, 4.8, 0.03],
      [76.5, 4.8, 0.03],
      [76.5, 8.6, 0.03],
      [76.5, 4.8, 0.03],
      [94.0, 4.8, 0.03],
    ],
    walkSpeedMps: 1.04,
    pathOffsetM: 5.8,
    rot_z_deg: -90,
    action: "act_carry_books_walk",
    phaseOffset: 0.44,
    blinkSeed: 197,
    brow: "neutral",
    mouth: "smile",
  },
  {
    id: "crowd_front_walk_07",
    preset: "sv_club_polo",
    minPreset: "busy_morning",
    zone: "front_gate",
    pos_bl: [48.0, 3.4, 0.03],
    waypoints: [
      [48.0, 3.4, 0.03],
      [86.0, 3.4, 0.03],
      [48.0, 3.4, 0.03],
    ],
    walkSpeedMps: 1.26,
    pathOffsetM: 21.0,
    rot_z_deg: 90,
    action: "act_walk_natural",
    phaseOffset: 2.02,
    blinkSeed: 199,
    brow: "neutral",
    mouth: "closed",
  },
  {
    id: "crowd_front_walk_08",
    preset: "sv_pe_female",
    minPreset: "recess",
    zone: "front_gate",
    pos_bl: [92.0, 11.4, 0.03], // North of Sedans (Y<=8.47) & I❤️HCMUE (Y<=9.50)
    waypoints: [
      [92.0, 11.4, 0.03],
      [124.0, 11.4, 0.03],
      [92.0, 11.4, 0.03],
    ],
    walkSpeedMps: 1.15,
    pathOffsetM: 7.5,
    rot_z_deg: 90,
    action: "act_walk_natural",
    phaseOffset: 0.77,
    blinkSeed: 211,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_front_chat_01",
    preset: "sv_pastel_female",
    minPreset: "quiet_evening",
    zone: "front_gate",
    pos_bl: [58.2, 7.6, 0.03],
    rot_z_deg: 82,
    action: "act_talk_animated",
    animSpeed: 1.02,
    phaseOffset: 0.52,
    blinkSeed: 223,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_front_chat_02",
    preset: "sv_pe_female",
    minPreset: "busy_morning",
    zone: "front_gate",
    pos_bl: [59.5, 7.7, 0.03],
    rot_z_deg: -96,
    action: "act_idle_breathe",
    animSpeed: 0.96,
    phaseOffset: 1.31,
    blinkSeed: 227,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_front_phone_01",
    preset: "marcus",
    minPreset: "busy_morning",
    zone: "front_gate",
    pos_bl: [83.4, 4.9, 0.03],
    rot_z_deg: -24,
    action: "act_phone_scroll",
    animSpeed: 0.93,
    phaseOffset: 1.65,
    blinkSeed: 229,
    brow: "neutral",
    mouth: "closed",
  },
  {
    id: "crowd_front_phone_02",
    preset: "sv_shirt_male",
    minPreset: "busy_morning",
    zone: "front_gate",
    pos_bl: [67.2, 9.6, 0.03],
    rot_z_deg: 30,
    action: "act_phone_scroll",
    animSpeed: 1.05,
    phaseOffset: 0.19,
    blinkSeed: 233,
    brow: "neutral",
    mouth: "closed",
  },
  {
    id: "crowd_front_event_01",
    preset: "sv_aodai",
    minPreset: "event_packed",
    zone: "front_gate",
    pos_bl: [78.8, 3.9, 0.03],
    rot_z_deg: -12,
    action: "act_wave_hello",
    animSpeed: 1.08,
    phaseOffset: 0.88,
    blinkSeed: 239,
    brow: "happy",
    mouth: "smile",
  },

  // =========================================================================
  // 3. CENTRAL COURTYARD EAST OPEN HALF (X = 58..96, Y = 44..64m, Z = 0.03m)
  //    Keeps West motorbike lot (X=24..55) 100% clear of standing crowds!
  // =========================================================================
  {
    id: "crowd_court_walk_01",
    preset: "sv_aodai",
    minPreset: "quiet_evening",
    zone: "courtyard",
    pos_bl: [62.0, 52.0, 0.03],
    waypoints: [
      [62.0, 52.0, 0.03],
      [92.0, 52.0, 0.03],
      [62.0, 52.0, 0.03],
    ],
    walkSpeedMps: 1.05,
    pathOffsetM: 6.2,
    rot_z_deg: 90,
    action: "act_walk_natural",
    phaseOffset: 0.31,
    blinkSeed: 241,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_court_walk_02",
    preset: "sv_shirt_male",
    minPreset: "busy_morning",
    zone: "courtyard",
    pos_bl: [74.0, 46.5, 0.03],
    waypoints: [
      [74.0, 46.5, 0.03],
      [74.0, 62.5, 0.03],
      [74.0, 46.5, 0.03],
    ],
    walkSpeedMps: 1.22,
    pathOffsetM: 3.4,
    rot_z_deg: 180,
    action: "act_walk_natural",
    phaseOffset: 1.07,
    blinkSeed: 251,
    brow: "neutral",
    mouth: "closed",
  },
  {
    id: "crowd_court_walk_03",
    preset: "sv_pe_male",
    minPreset: "busy_morning",
    zone: "courtyard",
    pos_bl: [60.5, 58.5, 0.03],
    waypoints: [
      [60.5, 58.5, 0.03],
      [88.5, 48.0, 0.03],
      [60.5, 58.5, 0.03],
    ],
    walkSpeedMps: 1.28,
    pathOffsetM: 12.6,
    rot_z_deg: 70,
    action: "act_walk_natural",
    phaseOffset: 1.48,
    blinkSeed: 257,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_court_walk_04",
    preset: "lecturer_ms_lan",
    minPreset: "busy_morning",
    zone: "courtyard",
    pos_bl: [93.0, 56.0, 0.03],
    waypoints: [
      [93.0, 56.0, 0.03],
      [66.0, 56.0, 0.03],
      [93.0, 56.0, 0.03],
    ],
    walkSpeedMps: 1.04,
    pathOffsetM: 9.8,
    rot_z_deg: -90,
    action: "act_carry_books_walk",
    phaseOffset: 0.73,
    blinkSeed: 263,
    brow: "neutral",
    mouth: "smile",
  },
  {
    id: "crowd_court_walk_05",
    preset: "thth_student",
    minPreset: "recess",
    zone: "courtyard",
    pos_bl: [84.0, 62.0, 0.03],
    waypoints: [
      [84.0, 62.0, 0.03],
      [64.0, 49.0, 0.03],
      [84.0, 62.0, 0.03],
    ],
    walkSpeedMps: 1.2,
    pathOffsetM: 4.1,
    rot_z_deg: -120,
    action: "act_walk_natural",
    phaseOffset: 1.92,
    blinkSeed: 269,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_court_pair1_a",
    preset: "sv_club_polo",
    minPreset: "quiet_evening",
    zone: "courtyard",
    pos_bl: [68.4, 54.4, 0.03],
    rot_z_deg: 86,
    action: "act_talk_animated",
    animSpeed: 0.99,
    phaseOffset: 0.41,
    blinkSeed: 271,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_court_pair1_b",
    preset: "sv_pastel_female",
    minPreset: "quiet_evening",
    zone: "courtyard",
    pos_bl: [69.8, 54.5, 0.03],
    rot_z_deg: -92,
    action: "act_wave_hello",
    animSpeed: 1.06,
    phaseOffset: 1.18,
    blinkSeed: 277,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_court_pair2_a",
    preset: "sv_pe_female",
    minPreset: "busy_morning",
    zone: "courtyard",
    pos_bl: [82.2, 50.2, 0.03],
    rot_z_deg: 118,
    action: "act_talk_animated",
    animSpeed: 1.07,
    phaseOffset: 2.15,
    blinkSeed: 281,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_court_pair2_b",
    preset: "maya",
    minPreset: "busy_morning",
    zone: "courtyard",
    pos_bl: [83.4, 50.9, 0.03],
    rot_z_deg: -62,
    action: "act_sip_drink",
    animSpeed: 0.94,
    phaseOffset: 0.66,
    blinkSeed: 283,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_court_phone_01",
    preset: "marcus",
    minPreset: "busy_morning",
    zone: "courtyard",
    pos_bl: [91.2, 48.4, 0.03],
    rot_z_deg: -45,
    action: "act_phone_film",
    animSpeed: 0.94,
    phaseOffset: 1.59,
    blinkSeed: 293,
    brow: "smug",
    mouth: "smirk",
  },
  {
    id: "crowd_court_pair3_a",
    preset: "sv_shirt_male",
    minPreset: "busy_morning",
    zone: "courtyard",
    pos_bl: [78.6, 61.2, 0.03],
    rot_z_deg: 75,
    action: "act_gossip_whisper",
    animSpeed: 1.03,
    phaseOffset: 0.85,
    blinkSeed: 307,
    brow: "neutral",
    mouth: "smile",
  },
  {
    id: "crowd_court_pair3_b",
    preset: "sv_club_polo",
    minPreset: "busy_morning",
    zone: "courtyard",
    pos_bl: [79.9, 61.5, 0.03],
    rot_z_deg: -104,
    action: "act_idle_breathe",
    animSpeed: 0.97,
    phaseOffset: 2.41,
    blinkSeed: 311,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_court_event_01",
    preset: "sv_pe_male",
    minPreset: "event_packed",
    zone: "courtyard",
    pos_bl: [72.5, 50.5, 0.03],
    rot_z_deg: 10,
    action: "act_victory_groove",
    animSpeed: 1.06,
    phaseOffset: 0.55,
    blinkSeed: 313,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_court_event_02",
    preset: "sv_pe_female",
    minPreset: "event_packed",
    zone: "courtyard",
    pos_bl: [75.2, 50.8, 0.03],
    rot_z_deg: -14,
    action: "act_party_hop",
    animSpeed: 1.02,
    phaseOffset: 1.29,
    blinkSeed: 317,
    brow: "happy",
    mouth: "smile",
  },

  // =========================================================================
  // 4. CANTEEN C PATIO (X = 135..152, Y = 32..42m, Z = 0.02m)
  // =========================================================================
  {
    id: "crowd_canteen_auntie",
    preset: "canteen_co",
    minPreset: "quiet_evening",
    zone: "canteen",
    pos_bl: [133.2, 41.4, 0.02], // Welcoming students by Canteen C patio & kebab cart
    rot_z_deg: 20,
    action: "act_talk_animated",
    animSpeed: 0.96,
    phaseOffset: 0.28,
    blinkSeed: 331,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_canteen_sit_01",
    preset: "sv_pe_male",
    minPreset: "busy_morning",
    zone: "canteen",
    pos_bl: [137.0, 37.55, 0.02], // TableSet_00 south seat
    rot_z_deg: 180,
    action: "act_sit_chat",
    animSpeed: 1.01,
    phaseOffset: 0.94,
    blinkSeed: 337,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_canteen_sit_02",
    preset: "sv_pastel_female",
    minPreset: "busy_morning",
    zone: "canteen",
    pos_bl: [142.0, 39.45, 0.02], // TableSet_01 north seat
    rot_z_deg: 0,
    action: "act_sit_chat",
    animSpeed: 0.95,
    phaseOffset: 1.72,
    blinkSeed: 347,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_canteen_chat_01",
    preset: "sv_club_polo",
    minPreset: "busy_morning",
    zone: "canteen",
    pos_bl: [145.6, 35.8, 0.02], // Open patio walkway between umbrella rows
    rot_z_deg: 90,
    action: "act_talk_animated",
    animSpeed: 1.05,
    phaseOffset: 0.47,
    blinkSeed: 349,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_canteen_chat_02",
    preset: "sv_shirt_male",
    minPreset: "recess",
    zone: "canteen",
    pos_bl: [147.0, 35.9, 0.02],
    rot_z_deg: -90,
    action: "act_sip_drink",
    animSpeed: 0.93,
    phaseOffset: 1.38,
    blinkSeed: 353,
    brow: "neutral",
    mouth: "smile",
  },
  {
    id: "crowd_canteen_walk_01",
    preset: "sv_aodai",
    minPreset: "recess",
    zone: "canteen",
    pos_bl: [135.5, 35.6, 0.02],
    waypoints: [
      [135.5, 35.6, 0.02],
      [151.0, 35.6, 0.02],
      [135.5, 35.6, 0.02],
    ],
    walkSpeedMps: 1.02,
    pathOffsetM: 5.5,
    rot_z_deg: 90,
    action: "act_walk_natural",
    phaseOffset: 2.11,
    blinkSeed: 359,
    brow: "happy",
    mouth: "smile",
  },

  // =========================================================================
  // 5. SÂN M BASKETBALL COURT (X = 14..38, Y = 185..225m, Z = 0.025m)
  // =========================================================================
  {
    id: "crowd_sanm_hoop_01",
    preset: "sv_pe_male",
    minPreset: "quiet_evening",
    zone: "san_m",
    pos_bl: [23.5, 206.0, 0.025],
    rot_z_deg: 165,
    action: "act_dribble_ball",
    animSpeed: 1.04,
    phaseOffset: 0.22,
    blinkSeed: 367,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_sanm_hoop_02",
    preset: "marcus",
    minPreset: "quiet_evening",
    zone: "san_m",
    pos_bl: [27.2, 209.5, 0.025],
    rot_z_deg: -35,
    action: "act_talk_animated",
    animSpeed: 1.08,
    phaseOffset: 0.81,
    blinkSeed: 373,
    brow: "smug",
    mouth: "smirk",
  },
  {
    id: "crowd_sanm_cheer_01",
    preset: "sv_pe_female",
    minPreset: "busy_morning",
    zone: "san_m",
    pos_bl: [34.5, 204.0, 0.025],
    rot_z_deg: -85,
    action: "act_clap_cheer",
    animSpeed: 0.98,
    phaseOffset: 0.64,
    blinkSeed: 379,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_sanm_cheer_02",
    preset: "thth_student",
    minPreset: "busy_morning",
    zone: "san_m",
    pos_bl: [34.5, 206.2, 0.025],
    rot_z_deg: -95,
    action: "act_victory_groove",
    animSpeed: 1.03,
    phaseOffset: 1.44,
    blinkSeed: 383,
    brow: "happy",
    mouth: "smile",
  },
  {
    id: "crowd_sanm_walk_01",
    preset: "sv_club_polo",
    minPreset: "recess",
    zone: "san_m",
    pos_bl: [16.0, 190.0, 0.025],
    waypoints: [
      [16.0, 190.0, 0.025],
      [36.0, 190.0, 0.025],
      [16.0, 190.0, 0.025],
    ],
    walkSpeedMps: 1.15,
    pathOffsetM: 7.2,
    rot_z_deg: 90,
    action: "act_walk_natural",
    phaseOffset: 1.09,
    blinkSeed: 389,
    brow: "neutral",
    mouth: "smile",
  },
  {
    id: "crowd_sanm_event_01",
    preset: "sv_pastel_female",
    minPreset: "event_packed",
    zone: "san_m",
    pos_bl: [16.5, 214.0, 0.025],
    rot_z_deg: 82,
    action: "act_dance_wave_sway",
    animSpeed: 1.0,
    phaseOffset: 0.36,
    blinkSeed: 397,
    brow: "happy",
    mouth: "smile",
  },
];

// Shared soft contact shadow texture for crowd NPCs
let _crowdShadowTex: THREE.CanvasTexture | null = null;
function getCrowdShadowTexture(): THREE.CanvasTexture {
  if (_crowdShadowTex) return _crowdShadowTex;
  const c = document.createElement("canvas");
  c.width = 96;
  c.height = 96;
  const ctx = c.getContext("2d")!;
  const g = ctx.createRadialGradient(48, 48, 6, 48, 48, 44);
  g.addColorStop(0, "rgba(8, 10, 22, 0.50)");
  g.addColorStop(0.55, "rgba(8, 10, 22, 0.20)");
  g.addColorStop(1, "rgba(8, 10, 22, 0.0)");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 96, 96);
  _crowdShadowTex = new THREE.CanvasTexture(c);
  return _crowdShadowTex;
}

function applyCrowdDesaturate(root: THREE.Object3D, desaturate: boolean): void {
  root.traverse((obj) => {
    if (!(obj as THREE.Mesh).isMesh) return;
    const mesh = obj as THREE.Mesh;
    const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    for (const mat of mats) {
      if (!mat || !("color" in mat)) continue;
      const std = mat as THREE.MeshStandardMaterial;
      if (std.name && std.name.includes("FaceCanvasMat")) continue;
      if (!std.userData.__origColor) {
        std.userData.__origColor = std.color.clone();
      }
      const orig = std.userData.__origColor as THREE.Color;
      if (desaturate) {
        const lum = orig.r * 0.299 + orig.g * 0.587 + orig.b * 0.114;
        std.color.setRGB(lum * 0.72, lum * 0.76, lum * 0.84);
      } else {
        std.color.copy(orig);
      }
    }
  });
}

function resolveCrowdClip(clips: THREE.AnimationClip[], actionName: string): THREE.AnimationClip | null {
  const candidates = CLIP_FALLBACKS[actionName] || [actionName, "act_idle_breathe"];
  for (const name of candidates) {
    const exact = clips.find((c) => c.name === name);
    if (exact) return exact;
  }
  return clips.find((c) => c.name.includes(actionName)) || clips[0] || null;
}

/**
 * Deterministic waypoint loop evaluator with smooth corner heading interpolation
 * (returns exact Blender Z-up position & Blender rot_z_deg facing along direction of travel).
 */
function evaluateWaypointPose(
  waypoints: Vec3[],
  speedMps: number,
  pathOffsetM: number,
  timeS: number
): { posBL: Vec3; rotZDeg: number } {
  const segLens: number[] = [];
  let totalLen = 0;
  for (let i = 0; i < waypoints.length - 1; i++) {
    const a = waypoints[i];
    const b = waypoints[i + 1];
    const d = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
    segLens.push(d);
    totalLen += d;
  }
  if (totalLen < 0.01) {
    return { posBL: waypoints[0], rotZDeg: 0 };
  }
  const dist = (((timeS * speedMps + pathOffsetM) % totalLen) + totalLen) % totalLen;
  let acc = 0;
  for (let i = 0; i < segLens.length; i++) {
    const len = segLens[i];
    if (dist <= acc + len || i === segLens.length - 1) {
      const u = len > 0.001 ? Math.max(0, Math.min(1, (dist - acc) / len)) : 0;
      const a = waypoints[i];
      const b = waypoints[i + 1];
      const posBL: Vec3 = [
        a[0] + (b[0] - a[0]) * u,
        a[1] + (b[1] - a[1]) * u,
        a[2] + (b[2] - a[2]) * u,
      ];
      const dx = b[0] - a[0];
      const dy = b[1] - a[1];
      let rotZDeg = (Math.atan2(dx, -dy) * 180) / Math.PI;
      // Smooth turnaround easing within the last 0.6m of a segment so turns never snap!
      const remM = (1 - u) * len;
      if (remM < 0.6 && segLens.length > 1) {
        const nextIdx = (i + 1) % segLens.length;
        const na = waypoints[nextIdx];
        const nb = waypoints[nextIdx + 1];
        const nextDeg = (Math.atan2(nb[0] - na[0], -(nb[1] - na[1])) * 180) / Math.PI;
        const diff = ((((nextDeg - rotZDeg + 180) % 360) + 360) % 360) - 180;
        const blend = (1 - remM / 0.6) * 0.5;
        rotZDeg += diff * blend;
      }
      return { posBL, rotZDeg };
    }
    acc += len;
  }
  return { posBL: waypoints[0], rotZDeg: 0 };
}

interface CrowdActorProps {
  def: CrowdAgentDef;
  posBL: Vec3;
  rotZDeg: number;
  timeS: number;
  frame: number;
  worldDesaturate: boolean;
  enablePBRTextures: boolean;
  pbrNormalStrength: number;
}

const CrowdActorInstance: React.FC<CrowdActorProps> = ({
  def,
  posBL,
  rotZDeg,
  timeS,
  frame,
  worldDesaturate,
  enablePBRTextures,
  pbrNormalStrength,
}) => {
  const castGltf = useGLTF(staticFile(`three_studio/cast/${def.preset}.glb`), DRACO_PATH);
  const animGltf = useGLTF(staticFile("three_studio/actions_humanoid_v3.glb"), DRACO_PATH);

  const cloned = useMemo(() => {
    const root = SkeletonUtils.clone(castGltf.scene);
    root.traverse((o) => {
      if ((o as THREE.Mesh).isMesh) {
        const m = o as THREE.Mesh;
        m.castShadow = true;
        m.receiveShadow = true;
        m.frustumCulled = false;
        if (Array.isArray(m.material)) {
          m.material = m.material.map((mat) => mat.clone());
        } else if (m.material) {
          m.material = m.material.clone();
        }
      }
    });
    return root;
  }, [castGltf.scene]);

  const faceRig = useMemo(() => createFaceCanvasTexture(), []);
  const lastFaceKeyRef = useRef<string>("");

  useEffect(() => {
    cloned.traverse((o) => {
      if ((o as THREE.Mesh).isMesh) {
        const m = o as THREE.Mesh;
        const mats = Array.isArray(m.material) ? m.material : [m.material];
        for (const mat of mats) {
          if (mat && mat.name.includes("FaceCanvasMat")) {
            const std = mat as THREE.MeshStandardMaterial;
            std.map = faceRig.texture;
            std.transparent = true;
            std.alphaTest = 0.04;
            std.depthWrite = false;
            std.needsUpdate = true;
          }
        }
      }
    });
    return () => {
      faceRig.texture.dispose();
    };
  }, [cloned, faceRig]);

  const mixer = useMemo(() => new THREE.AnimationMixer(cloned), [cloned]);
  const hipsRestY = useMemo(() => {
    const hb = cloned.getObjectByName("Hips");
    return hb ? hb.position.y : 0.78;
  }, [cloned]);
  const clip = useMemo(() => {
    const raw = resolveCrowdClip(animGltf.animations || [], def.action);
    if (!raw) return null;
    const filtered = raw.tracks.filter((tr) => {
      const isPosOrScale = tr.name.endsWith(".position") || tr.name.endsWith(".scale");
      if (!isPosOrScale) return true;
      return tr.name === "Hips.position" || tr.name === "Root.position";
    });
    return new THREE.AnimationClip(raw.name, raw.duration, filtered);
  }, [animGltf.animations, def.action]);

  // Deterministic, out-of-sync animation evaluation (with exact anti-moonwalk speed lock for walkers!)
  if (clip) {
    mixer.stopAllAction();
    const act = mixer.clipAction(clip);
    act.reset();
    act.play();
    const clipDur = Math.max(0.01, clip.duration);
    const speed =
      def.waypoints && def.walkSpeedMps
        ? Math.max(0.55, Math.min(2.0, (def.walkSpeedMps / 0.96) * clipDur))
        : (def.animSpeed ?? 1.0);
    const rawT = timeS * speed + def.phaseOffset;
    const evalT = ((rawT % clipDur) + clipDur) % clipDur;
    mixer.setTime(evalT);
    if (Math.abs(hipsRestY - 0.78) > 0.005) {
      const hb = cloned.getObjectByName("Hips");
      if (hb) hb.position.y += hipsRestY - 0.78;
    }
  }

  // Redraw 4-Layer CanvasTexture ONLY when blink state changes (super fast for 30+ crowd NPCs!)
  const lid = naturalBlinkLid(frame, def.blinkSeed, "open");
  const brow = def.brow ?? "neutral";
  const mouth = def.mouth ?? "closed";
  const faceKey = `${lid}|${brow}|${mouth}`;
  if (lastFaceKeyRef.current !== faceKey) {
    lastFaceKeyRef.current = faceKey;
    drawFaceCanvas(faceRig.ctx, 512, {
      eyePalette: CROWD_EYE_PALETTES[def.preset] || "warm_brown",
      pupilVariant: "normal",
      lookX: 0,
      lookY: 0,
      lid,
      brow,
      mouth,
      fx: "none",
      fxStrength: 0,
    });
    faceRig.texture.needsUpdate = true;
    const blinkVal = lid === "closed" ? 1.0 : lid === "half" ? 0.45 : 0.0;
    const mouthVal = mouth === "closed" || mouth === "smile" || mouth === "smirk" ? 0.0 : 0.42;
    const joyVal = mouth === "smile" || mouth === "smirk" ? 0.55 : 0.0;
    cloned.traverse((o) => {
      const m = o as THREE.Mesh;
      if (m.isMesh && m.morphTargetDictionary && m.morphTargetInfluences) {
        const bi = m.morphTargetDictionary["blink"];
        if (bi !== undefined) m.morphTargetInfluences[bi] = blinkVal;
        const mi = m.morphTargetDictionary["viseme_A"] ?? m.morphTargetDictionary["mouthOpen"];
        if (mi !== undefined) m.morphTargetInfluences[mi] = mouthVal;
        const ji = m.morphTargetDictionary["joy"];
        if (ji !== undefined) m.morphTargetInfluences[ji] = joyVal;
      }
    });
  }

  applyV4PbrToActorOrProp(cloned, enablePBRTextures, pbrNormalStrength);
  applyCrowdDesaturate(cloned, worldDesaturate);

  const posThree = blToThree(posBL);
  const rotYRad = blRotZToThreeYRad(rotZDeg);
  const shadowTex = useMemo(() => getCrowdShadowTexture(), []);

  return (
    <group position={posThree} rotation={[0, rotYRad, 0]}>
      <primitive object={cloned} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.018, 0]}>
        <circleGeometry args={[0.42, 18]} />
        <meshBasicMaterial map={shadowTex} transparent depthWrite={false} opacity={0.78} />
      </mesh>
    </group>
  );
};

class CrowdErrorBoundary extends Component<
  { children: React.ReactNode },
  { hasError: boolean }
> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false };
  }
  static getDerivedStateFromError(): { hasError: boolean } {
    return { hasError: true };
  }
  render() {
    if (this.state.hasError) return null;
    return this.props.children;
  }
}

export interface CampusCrowd3DProps {
  zoneGlb: string;
  crowdPreset: CrowdPreset;
  focusBL: Vec3;
  camPosBL: Vec3;
  timeS: number;
  frame: number;
  heroPositionsBL: Vec3[];
  worldDesaturate?: boolean;
  enablePBRTextures?: boolean;
  pbrNormalStrength?: number;
}

export const CampusCrowd3D: React.FC<CampusCrowd3DProps> = ({
  zoneGlb,
  crowdPreset,
  focusBL,
  camPosBL,
  timeS,
  frame,
  heroPositionsBL,
  worldDesaturate = false,
  enablePBRTextures = false,
  pbrNormalStrength = 1.0,
}) => {
  if (zoneGlb !== "campus_full" || crowdPreset === "off") return null;

  const targetRank = PRESET_RANK[crowdPreset] ?? 2;
  const isAerial = camPosBL[2] >= 18.0;
  const activeRadiusM = 74.0;

  const activeAgents = CAMPUS_CROWD_ROSTER.reduce<
    Array<{ def: CrowdAgentDef; posBL: Vec3; rotZDeg: number }>
  >((acc, def) => {
    if (PRESET_RANK[def.minPreset] > targetRank) return acc;

    const resolved = def.waypoints
      ? evaluateWaypointPose(def.waypoints, def.walkSpeedMps ?? 1.15, def.pathOffsetM ?? 0, timeS)
      : { posBL: def.pos_bl, rotZDeg: def.rot_z_deg };

    // Distance-cull distant zones on ground shots for blazing RTX 4050 render speeds
    if (!isAerial) {
      const dFocus = Math.hypot(resolved.posBL[0] - focusBL[0], resolved.posBL[1] - focusBL[1]);
      const dCam = Math.hypot(resolved.posBL[0] - camPosBL[0], resolved.posBL[1] - camPosBL[1]);
      if (dFocus > activeRadiusM && dCam > activeRadiusM) return acc;
    }

    // Strict 2.8m Hero Collision Exclusion: background NPCs NEVER collide with story characters!
    for (const hero of heroPositionsBL) {
      const dHeroXY = Math.hypot(resolved.posBL[0] - hero[0], resolved.posBL[1] - hero[1]);
      const dHeroZ = Math.abs(resolved.posBL[2] - hero[2]);
      if (dHeroXY < 2.8 && dHeroZ < 2.2) return acc;
    }

    acc.push({ def, posBL: resolved.posBL, rotZDeg: resolved.rotZDeg });
    return acc;
  }, []);

  if (activeAgents.length === 0) return null;

  return (
    <CrowdErrorBoundary>
      <group name="CampusCrowd3D">
        {activeAgents.map(({ def, posBL, rotZDeg }) => (
          <Suspense key={def.id} fallback={null}>
            <CrowdActorInstance
              def={def}
              posBL={posBL}
              rotZDeg={rotZDeg}
              timeS={timeS}
              frame={frame}
              worldDesaturate={worldDesaturate}
              enablePBRTextures={enablePBRTextures}
              pbrNormalStrength={pbrNormalStrength}
            />
          </Suspense>
        ))}
      </group>
    </CrowdErrorBoundary>
  );
};
