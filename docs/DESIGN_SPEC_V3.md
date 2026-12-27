# `video-factory` V3 — Audio Studio & Lineless Editorial Upgrade Spec

> Chốt sau phiên `/grill-me` (2026-12-26) dựa trên phân tích độ phân giải cao 1080×1920 của `analysis/qfluvLG13Zg.mp4` ([highres_study_sheet.jpg](analysis/keyframes/highres_study_sheet.jpg)) và phân tích âm thanh trực tiếp từ `@bitwonder` ([OzwscWi0ef8.mp4](analysis/bitwonder/OzwscWi0ef8.mp4), [_OAWNbX8b_E.mp4](analysis/bitwonder/_OAWNbX8b_E.mp4)).

---

## 1. Kiến Trúc Âm Thanh V3 (DreadLore Narrative × `@bitwonder` Musical Sound Design)

Thay thế hoàn toàn bộ tổng hợp sine-wave thô bằng một **Local Audio Studio thật** cài đặt trực tiếp trong dự án (`tools/audio/`, `models/`, `assets/audio/`):

| Thành phần | Công cụ cài vào dự án | Vai trò |
| :--- | :--- | :--- |
| **DAW FX & Mastering** | `spotify/pedalboard` (JUCE C++ engine) | Chuỗi xử lý phòng thu thật cho từng stem: Reverb (shimmer/plate), Stereo Chorus, Analog Ladder Filter, Compressor, Delay, Tape-Stop PitchShift, Limiter (`-14.0 LUFS` chuẩn `@bitwonder`). |
| **MIDI Sequencer & Instruments** | `mido` + `FluidSynth 2.6.3` + SoundFonts (`MS Basic.sf3`, `FluidR3_GM.sf2` + Synth/Orchestral `.sf2` trong `tools/audio/soundfonts/`) + Linux VST3 mở (`Surge XT` trong `tools/audio/vst3/`) | Phối bản nhạc nền **khóa nhịp BPM thật** (trống, synth bass, arpeggio leo cao độ đồng bộ theo đồ họa, hợp âm mở rộng, riser, cú drop đúng khoảnh khắc reveal/twist). |
| **Expressive Local TTS** | `Qwen3-TTS` hoặc `Chatterbox` (chạy GPU RTX 4050 6GB VRAM) + giữ `Kokoro-82M` làm fallback nhanh & `ElevenLabs` adapter | Tạo giọng kể có sắc thái cảm xúc (thì thầm lo âu, nhấn nhá hồi hộp, bùng nổ bất ngờ) thay vì giọng đọc đều đều. |
| **Real CC0 Foley & Cinema SFX** | Bộ mẫu âm thanh thu thật bản quyền CC0 tải vào `assets/audio/sfx/` | Tiếng công tắc điện, quạt hút gió công nghiệp, lưỡi kiếm kim loại rung, bước chân, riser nhiễu trắng, sub-drop điện ảnh, tiếng đèn huỳnh quang. |

### Nguyên tắc đồng bộ Beat-Locked (`@bitwonder` × Audio-First)
- Mọi tập 90 giây đều có **BPM chủ đạo** (ví dụ `114 BPM` cho *The 18.9 Hz Room*).
- Timeline Resolver không chỉ khớp từ khóa giọng đọc (`Whisper`) mà còn **snap các hiệu ứng riser, chuyển cảnh cao trào, thanh đo tần số leo cao độ và cú chord drop vào lưới nhịp BPM** để hình ảnh và âm nhạc hòa làm một.

---

## 2. Kiến Trúc Hình Ảnh V3 ("Lineless Editorial Vector + SVG Grain/Lighting")

Áp dụng 4 bí quyết rút ra từ ảnh gốc `1080×1920` của `El Silbón` ([highres_study_sheet.jpg](analysis/keyframes/highres_study_sheet.jpg)):

1. **Lineless Vector Art (Bỏ viền đen cartoon):** Thay toàn bộ `stroke="#070B12" strokeWidth={4}` trên phông nền và trang phục bằng **mảng khối đa giác sáng/tối (faceted tonal shading)**, bóng đổ mềm và đường **rim-light** mảnh.
2. **SVG Film Grain & Organic Texture:** Thêm lớp `<feTurbulence>` nhẹ (`opacity 0.04–0.07`), vân gỗ, đốm giấy da hữu cơ, bụi bay trong tia nắng (dust motes), và phản chiếu kính/mặt bàn.
3. **Mật độ chi tiết bối cảnh gấp 3x (Lived-in Environments):** Không để cảnh nền trống — phòng thí nghiệm Anh 1980s sẽ có đủ xà gỗ trần, cửa sổ mở ra cây cối ngoài trời đung đưa, bàn gỗ lộn xộn sách/hồ sơ/kính hiển vi đồng, kiếm đấu kiếm kẹp trên ê-tô, bảng đen công thức, máy hiện sóng phát sáng, quạt hút gió gắn tường, ly cà phê bốc khói.
4. **Hòa sắc điện ảnh Ấm–Lạnh:** Phòng lab ban ngày ấm áp (kem ấm `#DDD6C1`, gỗ trầm `#463626`, ánh nắng hổ phách `#E89B48`) -> chuyển dần sang sắc xanh tím lạnh rợn gáy (`#161E3A`, `#5B3766`) khi hạ âm `18.9 Hz` làm xuất hiện bóng người xám ở rìa kính -> bừng sáng trở lại đúng cú **chord drop** khi tắt quạt.

---

## 3. Thiết Kế Tập Tiếp Theo (1 phút 30 giây): *"The 18.9 Hz Room"*

- **Thư mục:** `episodes/ep002_the_18_9hz_room/`
- **Thời lượng mục tiêu:** **`88 – 92 giây`** (`~215–230 từ`, nhịp cắt nhanh **16–18 cảnh / ~4.5–5.5 giây mỗi cảnh**).
- **Ý tưởng sáng tạo (Chuyện khoa học có thật — Vic Tandy, Coventry Lab 1980s):**
  - **0:00–0:04 (Hook & Audio Interrupt):** Phòng lab yên tĩnh bỗng vang nhịp rung trầm **18.9 Hz** khóa nhịp `114 BPM` — lưỡi kiếm đấu kiếm kẹp trên ê-tô tự rung dữ dội dù không có gió!
  - **0:04–0:15 (Paradox Hook + Dossier Card + UK Map):** Nhân viên phòng thí nghiệm y tế ở Coventry liên tục thấy một **bóng người xám** đứng ở rìa tầm mắt rồi tan biến ngay khi quay lại -> Thẻ hồ sơ `18.9 HZ [ THE GHOST FREQUENCY ]` + Bản đồ nước Anh (`COVENTRY, UK · 1980s`).
  - **0:15–0:35 (Lived-in Lab Setup + 3 Chekhov's Guns):** Giới thiệu xưởng Anh ấm áp với 3 chi tiết gieo sẵn: (1) Lưỡi kiếm đấu kiếm kẹp trên ê-tô, (2) Quạt hút gió mới lắp trên tường, (3) Đèn bàn & kính cận của nhân vật chính.
  - **0:35–0:55 (Encounter + `@bitwonder` Musical Science Breakdown):** Đêm làm việc muộn, phòng chuyển xanh tím lạnh -> bóng xám xuất hiện ở rìa kính -> cắt sang sơ đồ giải phẫu mắt & sóng đứng trong phòng: **Arpeggio synth leo cao độ đồng bộ theo thang tần số `5 Hz -> 18.9 Hz`** -> đạt đúng tần số cộng hưởng của **nhãn cầu người** khiến mắt rung nhẹ và não tự vẽ ra "bóng ma"!
  - **0:55–1:16 (Climax & Euphoric Chord Drop):** Nhân vật phát hiện lưỡi kiếm rung mạnh nhất ở giữa phòng -> lần theo nguồn sóng âm đến **quạt hút gió mới lắp** -> gạt công tắc **TẮT** (`switch_click` -> **0.6s im lặng tuyệt đối** -> **cú Chord Drop sáng rực kiểu `@bitwonder`** khi bóng ma biến mất vĩnh viễn!).
  - **1:16–1:30 (Playful-Eerie Twist & Circular Loop):** Nhạc chậm lại trầm sâu, quay về cận cảnh một căn phòng ngủ hiện đại với cục điều hòa/quạt đang chạy khe khẽ: *"Next time you feel watched in an empty room... don't look for a ghost. Listen to the fan."* -> cắt vòng lặp về lưỡi kiếm rung ở giây `0:00`.
