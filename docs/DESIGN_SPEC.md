# `video-factory` — Technical Design Specification (v1.0)

> Chốt sau phiên `/grill-me` (2026-12-26) dựa trên phân tích video tham chiếu `analysis/qfluvLG13Zg.mp4` ([ANALYSIS_AND_REPLICATION_BLUEPRINT.md](analysis/ANALYSIS_AND_REPLICATION_BLUEPRINT.md)).

---

## 1. Tổng Quan & Mục Tiêu Sản Phẩm

Xây dựng hệ thống **`video-factory`** (Programmatic 2D Vector Storytelling Engine + Audio-First Pipeline) cho phép tái tạo sức hút, nhịp dựng, đồ họa 2D vector puppet, âm thanh đa lớp và phụ đề karaoke chuẩn **1080×1920 @ 60fps** của phong cách *DreadLore* trên **nhiều chủ đề khác nhau** (Dark Science, Historical Survival, Folklore/Mystery, True Crime) thông qua cơ chế **Theme Presets**.

### Phần cứng mục tiêu (đã kiểm tra cục bộ)
- **CPU / RAM:** 12 threads · 14 GiB RAM
- **GPU:** NVIDIA GeForce RTX 4050 Laptop (6 GiB VRAM)
- **Runtimes có sẵn:** `Node v22.23.4`, `npm 10.9.9`, `Python 3.14.11`, `uv 0.13.6`, `FFmpeg 8.1.4`, `git 2.56.1`

---

## 2. Các Quyết Định Thiết Kế Đã Chốt

| Hạng mục | Quyết định đã chốt |
| :--- | :--- |
| **Ngôn ngữ chính** | **Tiếng Anh (Global market)** — tối ưu RPM, TTS & WhisperX; kiến trúc sẵn sàng mở rộng tiếng Việt sau. |
| **Phạm vi nội dung** | **Đa chủ đề qua Theme Preset** (`dark-science`, `folklore-horror`, `historical-archive`, `true-crime`) điều khiển bảng màu, font phụ, style thẻ hồ sơ, style flashback và skin mascot bằng config. |
| **Định dạng đầu ra** | **`1080 × 1920` (9:16 dọc) @ `60 fps`**, thời lượng **`90s – 180s`** (YouTube Shorts / TikTok / Reels); hệ tọa độ thiết kế tương đối (normalized/layout-aware) để dễ mở rộng 16:9 sau này. |
| **Công nghệ hình ảnh & Asset** | **100% Programmatic 2D Vector** dùng **Remotion (React + TypeScript + SVG)**. 5 Scene Templates + VFX + Mascot viết sẵn; nhân vật/vật thể/bối cảnh riêng từng tập được AI Agent sinh thành **layered SVG Rig** theo chuẩn `SVG Rig Spec`. |
| **Nhân vật dẫn chuyện (Mascot)** | **1 Core `MascotRig` cố định nhận diện** (dáng đầu tròn, kính tròn, 6 biểu cảm swap, walk/idle cycle) + **Theme Skin & Prop Overrides** (đổi áo khoác, mũ, vật cầm tay: đèn lồng, đồ lặn/mũ bảo hộ biển sâu, áo phao tuyết, sổ tay...). |
| **TTS (Voiceover)** | **Pluggable TTS Adapter**: mặc định dùng **Kokoro-82M local ($0)** với giọng British narrator (`bm_george` / `bm_daniel`), tích hợp sẵn **ElevenLabs API adapter** chuyển đổi bằng 1 biến cấu hình (`.env` / `episode.json`). |
| **Đồng bộ Timeline** | **Audio-First Resolution**: Sinh giọng trước -> chạy **WhisperX** (forced alignment) xuất `words.json` chính xác đến mili-giây -> `resolve_timeline.py` ánh xạ các mốc `triggerWord` sang `startFrame`/`endFrame` cho cảnh, hành động, SFX và caption. |
| **Âm thanh (SFX & Dynamic BGM)** | **Hybrid Audio Bank + Procedural DSP + Pluggable AI SFX**: Kho SFX/BGM nền sạch bản quyền phân loại theo mood + bộ tổng hợp DSP bằng Python/FFmpeg (motif sonar/whistle/heartbeat, hiệu ứng reverb gần-xa, sidechain ducking, chuẩn hóa **`-13 LUFS` / `LRA ~7 LU`**) + hook sẵn cho ElevenLabs SFX API / MMAudio. |
| **Vận hành & Authoring** | **Staged CLI Pipeline + Remotion Studio Preview** với **2 điểm chốt HITL** (duyệt Script/Storyboard -> xem live 60fps trong Remotion Studio -> Render MP4 cuối). **Agent-First** (Skill + Zod Schema + SVG Rig Spec đóng gói trong repo, kèm hook LLM API CLI cho batch về sau). |
| **Milestone 1 (MVP) & Pilot #1** | Dựng trọn bộ Engine + Audio Pipeline + **Tập Pilot #1 hoàn chỉnh** chủ đề **Deep-Sea Mystery (`dark-science` theme)**: *"The Sound From 11,000 Meters Down (Mariana Trench / The Bloop)"*. |

---

## 3. Kiến Trúc Hệ Thống & Cấu Trúc Monorepo

```text
/home/kimhoanglong/video-factory/
├── analysis/                         # Video mẫu & bản phân tích tham chiếu
├── DESIGN_SPEC.md                    # Tài liệu thiết kế này
├── .agents/skills/video-factory/     # Agent Skill hướng dẫn tạo tập mới chuẩn 6-beat & Rig Spec
├── packages/
│   ├── schema/                       # Zod + JSON Schema chuẩn cho ThemePreset, EpisodeManifest, WordsTimeline
│   ├── engine/                       # Remotion Project (1080×1920 @ 60fps)
│   │   ├── src/
│   │   │   ├── themes/               # dark-science.ts, folklore-horror.ts, historical-archive.ts
│   │   │   ├── rigs/                 # MascotRig.tsx, HumanRig.tsx, ArticulatedSvgRig.tsx
│   │   │   ├── scenes/
│   │   │   │   ├── ParallaxExterior.tsx   # 5-layer depth + reflection/marine-snow + palette crossfade
│   │   │   │   ├── DossierCard.tsx        # RPG/Anomaly Threat Card + animated meter + typewriter
│   │   │   │   ├── TacticalGeoMap.tsx     # d3-geo + world-atlas glowing map + triangulation rings
│   │   │   │   ├── ArchiveFlashback.tsx   # Parchment shadow-puppet / Sonar blueprint / Newsprint
│   │   │   │   └── CutawayStage.tsx       # Side-view interior + camera pan + POV viewport/crack mask
│   │   │   ├── vfx/                  # Rain, MarineSnow, WaterRipple, SonarRings, ScreenShake, BlackFlash
│   │   │   ├── captions/             # WordHighlightCaption.tsx (safe-zone 78–83%, 2–4 từ, active accent)
│   │   │   └── EpisodeComposition.tsx# Bộ đọc resolved_timeline.json -> render toàn tập
│   └── pipeline/                     # Python 3.14 (quản lý bằng uv)
│       ├── pyproject.toml
│       └── src/vf_pipeline/
│           ├── cli.py                # vf init | vf audio | vf resolve | vf preview | vf render | vf qa
│           ├── tts/                  # base.py, kokoro_provider.py, elevenlabs_provider.py
│           ├── align.py              # WhisperX / faster-whisper word-level forced alignment
│           ├── audio_dsp.py          # Procedural motifs (sonar, bloop, whistle, drone, risers) + 4-stem FFmpeg mixer (-13 LUFS)
│           ├── sfx_providers.py      # Curated bank + optional ElevenLabs SFX / MMAudio hook
│           └── resolver.py           # triggerWord -> exact frame resolution + duration & beat validation
├── assets/
│   ├── audio/                        # Kho SFX & BGM nền (tự sinh procedural + royalty-free bank)
│   └── fonts/                        # Montserrat ExtraBold / Space Grotesk / JetBrains Mono
└── episodes/
    └── ep001_the_bloop/              # Pilot Episode #1 hoàn chỉnh
        ├── script.txt                # Kịch bản 6 hồi (~360–400 từ, ~140 WPM, ~2:35–2:50)
        ├── episode.json              # Manifest khai báo theme, scenes, triggerWords, audio cues
        ├── assets/                   # Custom SVG rigs riêng tập (Submersible, GiantSilhouette, Hydrophone)
        ├── build/                    # voice.wav, words.json, master_audio.wav, resolved_timeline.json
        └── output/                   # final_1080x1920_60fps.mp4, thumbnail.jpg
```

---

## 4. Hợp Đồng Dữ Liệu Cốt Lõi (Audio-First Contract)

1. **Stage 1 — Authoring (`script.txt` + `episode.json` + custom SVGs):**
   - Mỗi scene và cue hành động/SFX neo vào `triggerWord` (hoặc `triggerPhrase` + `occurrence`), **không hardcode giây thủ công**.
   - **HITL Checkpoint #1:** Người dùng duyệt `script.txt` (nhịp 6 hồi, 3 Chekhov's Guns, false relief, circular ending).
2. **Stage 2 — Audio-First Build (`vf audio <ep>` + `vf resolve <ep>`):**
   - TTS đọc theo từng đoạn (hỗ trợ `[PAUSE:0.6s]` chính xác), ghép thành `voice.wav`.
   - WhisperX căn chỉnh ra `words.json` (`[{ word, start, end }]`).
   - `resolver.py` khớp `triggerPhrase` trong `words.json` -> sinh `resolved_timeline.json` (tất cả timestamp quy đổi ra integer frames @ 60fps).
   - `audio_dsp.py` tổng hợp & mix 4 stems (`VO` + `Signature Motif` + `Dynamic BGM` + `Micro-Foley`) với `sidechaincompress` và `loudnorm` đạt **`-13 LUFS` / `TP -1.0 dB`**.
3. **Stage 3 — Preview & Render (`vf preview <ep>` -> `vf render <ep>`):**
   - **HITL Checkpoint #2:** Xem live 60fps trong Remotion Studio, kiểm tra khung hình, caption safe-zone, biểu cảm mascot.
   - Render `final_1080x1920_60fps.mp4` + tự động chạy QA kiểm tra ffprobe specs & LUFS + xuất `thumbnail.jpg`.

---

## 5. Thiết Kế Pilot Episode #1: *"The Sound From 11,000 Meters Down (The Bloop)"*

- **Theme Preset:** `dark-science` (bảng màu Deep Ocean Indigo `#061322`, Bioluminescent Cyan `#2EE6D6`, Sonar Amber `#F59E0B`, Alert Crimson `#E84A5F`).
- **Mascot Skin:** `deep-sea-researcher` (mũ len/mũ kỹ sư hải dương, áo khoác thám hiểm tối màu + đèn pin/máy đo áp suất).
- **Signature Sound Motif:** Tiếng **Sonar Ping + Ultra-low Bloop Groan** (biến thiên độ vang và tần số theo độ sâu & khoảng cách — tương đương vai trò tiếng huýt sáo 7 nốt của El Silbón).
- **3 Chekhov's Guns:** (1) Màn hình **Hydrophone Frequency Dial** (`< 100 Hz`), (2) Đồng hồ **Hull Pressure Gauge**, (3) Nút **Active Sonar Ping**.
- **5 Scene Archetypes được kiểm chứng đủ 100%:**
  1. `ParallaxExterior`: Đáy Thái Bình Dương nhiều tầng độ sâu + tuyết biển + bóng khổng lồ thoáng qua.
  2. `DossierCard`: `THE BLOOP [ UNIDENTIFIED ACOUSTIC ANOMALY ]` · `ORIGIN: 50°S 100°W` · Meter `UNEXPLAINED -> EXTREME`.
  3. `TacticalGeoMap`: Nam Thái Bình Dương (Chile – Nam Cực) với 3 trạm thủy âm SOSUS phát vòng tam giác định vị 5.000 km.
  4. `ArchiveFlashback` (Sonar Blueprint Mode): So sánh kích thước bóng đen (Người -> Cá voi xanh 30m -> *Sinh vật giả định tạo ra âm thanh xa 5.000 km* -> Vết nứt băng Nam Cực).
  5. `CutawayStage`: Khoang tàu lặn nghiên cứu mặt cắt ngang + cửa sổ tròn POV nhìn ra bóng tối + cảnh đồng hồ áp suất & sonar nhấp nháy -> **Twist cuối & Circular Loop** quay về bóng tối và tiếng sonar lặp lại đầu video.
