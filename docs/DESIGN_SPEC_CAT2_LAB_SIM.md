# Category 2 Blueprint — `@longme179` Analog Oscilloscope Lab (`lab-sim`)

> **Reference Benchmark:** [hnpOKv6GPvw.mp4](file:///home/kimhoanglong/video-factory/analysis/cat2_ref/hnpOKv6GPvw.mp4) (*The Laboratory — "Why Do Sirens Sound So Scary?"*, 1080×1920 @ 60fps, 66.27s, 661K views).

## 1. Core Identity & Category Split

`video-factory` now supports **two distinct, reusable content categories** under the `@longme179` brand:

| Dimension | Category 1 — `narrative` (`ep001`–`ep003`) | Category 2 — `lab-sim` (`lab001`+) |
| :--- | :--- | :--- |
| **Voiceover** | Calm British narrator (`Kokoro bm_george -0.8st`) | **Zero-VO** (100% live physics/math-synthesized audio + short retro captions) |
| **Timing Source** | Audio-First TTS → Whisper 1:1 word alignment | **Deterministic Math Simulation** (`sim(t)` drives BOTH 48kHz DSP audio & 60fps visuals — `0.000ms` drift) |
| **Visual Style** | 2D lineless editorial vector storytelling | **`@longme179` Analog Oscilloscope Lab** (2.5D Canvas/SVG, volumetric light cones, CRT bloom, film grain) |
| **Audio Mastering** | Tight broadcast spoken-word (`-9.8 LUFS`, `LRA ~1.5–4 LU`) | **Dynamic Musical Master** (`-11.0 LUFS`, `LRA 5.0–7.5 LU`, `TP -0.5 dB`) |
| **Target Length** | 85–165s | **58–68s** (tight 4-act loopable Short) |

## 2. The 4-Act "Intuition → Math Twist → Musical Payoff" Arc

Every Category 2 episode follows this proven 66-second retention arc:
1. **Act 1 — Eerie Cold Open (`0–6s`):** Iconic atmospheric scene (`LAB-01 · EXT`), persistent top question pill (`WHY DO SIRENS SOUND SO SCARY?`), real synthesized acoustic hook, and a counter-intuitive 1-line thesis (`IT'S JUST A FAN WITH HOLES.`).
2. **Act 2 — Slow-Mo Deconstruction (`6–23s`):** Cut to macro machine view (`LAB-07 · ROTOR`). Slow the phenomenon below `20 Hz` so discrete physical pulses are individually audible and visible. Accelerate continuously across the `20 Hz` `NOTE / BEAT` threshold line so viewers **hear rhythm fuse into pitch live**.
3. **Act 3 — The "Aha!" Mathematical Ratio (`23–32s`):** Introduce a second coupled oscillator/element and expose the clean ratio (`12 / 10 = 6 / 5 = MINOR THIRD`).
4. **Act 4 — Epic Musical Climax & Seamless Loop (`32–66s`):** Scale the physical mechanism into a full multi-voice instrument (e.g., 8-rotor 1950 Yamaha Siren Organ) playing a spine-tingling original minor-key composition while the bottom oscilloscope morphs into a live **Piano Roll + 8-Band Spectrum**. Cut back to exterior (`POWER LOST`), wind down to `0 Hz`, and loop seamlessly into frame 0.

## 3. Reusable 4-Layer Visual Ergonomics (1080×1920 @ 60fps)

1. **Top Hook Banner (`y: 16%–24%`):** High-contrast crimson pill (`#E5284B`) with bold white ALL-CAPS question + blinking `● REC  LAB-XX  03:17:XX` analog telemetry bar.
2. **Center Interactive Lab Stage (`y: 24%–63%`):** Pluggable per-experiment 2.5D stage (`SirenLabStage`, future `PolyrhythmStage`, `ShepardSpiralStage`, `ModemConstellationStage`) with volumetric spotlighting, physical motion, and reactive bloom.
3. **Retro Instrument Subtitle (`y: 63%–69%`):** Crisp monospace/pixel-styled uppercase captions (max 2 short lines, 2–6 words) with dark shadow & subtle phosphor glow.
4. **Bottom Persistent Telemetry HUD (`y: 71%–82%`):** Smoked-glass analog oscilloscope bezel housing:
   - Mathematical formula (`f = n · r`) + variable legend
   - Vector **7-Segment LED readout** (`587 HZ` / `1.2 PUFFS/S`) color-synced to active oscillator
   - Real-time scrolling **Frequency Curve** (`NOTE / BEAT` dashed threshold) that morphs into a live **Piano Roll + Spectrum Meter** in Act 4
   - Etched `@longme179` badge in bottom-right corner

## 4. Audio Lab V2 — 3-Layer Cinematic Physics Audio Standard (`dsp_kit.py`)

Never play raw naked sine/synth oscillators alone in Acts 1–3. Every Category 2 experiment MUST compose from the 3 reusable layers in `packages/pipeline/src/vf_pipeline/lab_sim/dsp_kit.py`:
1. **Layer 1 — Zero-Seam Continuous Physics Oscillator (`synth_continuous_turbine_osc`):** Phase-locked across slow discrete pulses → continuous growl bridge (`10–65 Hz`, zero dip!) → distant air-absorbed harmonic tone (`Lowpass ~2.35 kHz`, warm midrange horn formant, `Centroid ~550–650 Hz`, never harsh `1000 Hz` synth!).
2. **Layer 2 — Dark Cinematic Sub-Bass & Atmospheric Drone (`synth_cinematic_sub_drone`):** `36–80 Hz` stereo-detuned foundation (`25–70%` sub energy underneath Acts 1–3, shifting into a brooding `53–55 Hz` heartbeat tension pulse before the Act 4 musical climax).
3. **Layer 3 — Tactile Industrial Foley & Milestone Impacts:** `add_breaker_thunk` (cold open), `add_tape_brake_drop` (slow-mo cut), `add_milestone_shimmer_hit` (pitch threshold/peak sheen), `add_shutter_slam` (reveal & pre-drop cue), plus `apply_distant_valley_space` reverb + **cinematic dynamic contrast** (slow-mo deconstruction sits ~4–5 dB quieter than climax; mastered Two-Pass EBU R128 `-11.0 LUFS`, `LRA 5.0–7.0 LU`).

## 5. Pipeline Architecture (`vf` CLI)

Any episode folder containing `lab_spec.json` is automatically recognized by `vf` as Category 2 (`lab-sim`):
- `packages/pipeline/.venv/bin/vf build-lab episodes/<lab_id>` → runs Python simulation + 48kHz physical DSP synthesis + `-11.0 LUFS` Two-Pass EBU R128 mastering → outputs `build/master_audio.{wav,mp3}` + `build/lab_timeline.json` and syncs to `packages/engine/public/active_lab/`.
- `packages/pipeline/.venv/bin/vf render episodes/<lab_id>` → auto-detects `lab_spec.json`, renders Remotion `LabSimVideo` at `1080×1920 @ 60fps`, extracts crisp thumbnail from Act 4 peak, and runs Category 2 QA (`-11.0 ±1.5 LUFS`, `LRA 3.5–10.0 LU`).
