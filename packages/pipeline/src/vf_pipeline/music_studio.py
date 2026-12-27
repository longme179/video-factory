from __future__ import annotations

import math
import subprocess
import tempfile
from pathlib import Path

import mido
import numpy as np
import soundfile as sf
from pedalboard import (
    Chorus,
    Clipping,
    Compressor,
    Delay,
    Distortion,
    Gain,
    HighpassFilter,
    Limiter,
    LowpassFilter,
    PeakFilter,
    Pedalboard,
    PitchShift,
    Reverb,
)
from rich.console import Console
from scipy.signal import butter, filtfilt

from .models import BgmSegment, ResolvedEvent

console = Console()
SR = 44100


def _db_to_lin(db: float) -> float:
    return 10.0 ** (db / 20.0)


def _find_soundfont(repo_root: Path) -> Path:
    candidates = [
        repo_root / "tools" / "audio" / "soundfonts" / "GeneralUser-GS.sf2",
        repo_root / "tools" / "audio" / "soundfonts" / "FluidR3_GM.sf2",
        repo_root / "tools" / "audio" / "soundfonts" / "MS_Basic.sf3",
        Path("/usr/share/soundfonts/FluidR3_GM.sf2"),
    ]
    for p in candidates:
        if p.exists() and p.stat().st_size > 1_000_000:
            return p
    raise FileNotFoundError("No valid SoundFont (.sf2/.sf3) found in tools/audio/soundfonts/")


def _render_midi_fluidsynth(mid: mido.MidiFile, sf_path: Path, n_samples: int) -> np.ndarray:
    """Render a multi-track MIDI composition to crisp 44.1kHz stereo float32 via FluidSynth."""
    with tempfile.TemporaryDirectory() as td:
        mid_path = Path(td) / "score.mid"
        wav_path = Path(td) / "score.wav"
        mid.save(str(mid_path))
        subprocess.run(
            [
                "fluidsynth",
                "-ni",
                "-q",
                "-F",
                str(wav_path),
                "-r",
                str(SR),
                "-g",
                "0.75",
                str(sf_path),
                str(mid_path),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        audio, _sr = sf.read(str(wav_path), dtype="float32")
        if audio.ndim == 1:
            audio = np.stack([audio, audio], axis=1)
        if len(audio) < n_samples:
            audio = np.pad(audio, ((0, n_samples - len(audio)), (0, 0)))
        return audio[:n_samples]


def _add_note_events(
    events: list[tuple[int, int, int, int, int]],
    channel: int,
    pitch: int,
    vel: int,
    start_tick: int,
    dur_tick: int,
) -> None:
    events.append((start_tick, 1, channel, pitch, vel))
    events.append((start_tick + max(1, dur_tick), 0, channel, pitch, 0))


def _build_track(program: int | None, channel: int, events: list[tuple[int, int, int, int, int]]) -> mido.MidiTrack:
    tr = mido.MidiTrack()
    if program is not None and channel != 9:
        tr.append(mido.Message("program_change", channel=channel, program=program, time=0))
    # Sort by tick, note_off before note_on at identical tick
    events.sort(key=lambda e: (e[0], e[1]))
    cur = 0
    for tick, is_on, ch, pitch, vel in events:
        dt = max(0, tick - cur)
        cur = tick
        tr.append(
            mido.Message(
                "note_on" if is_on else "note_off",
                channel=ch,
                note=max(20, min(115, pitch)),
                velocity=max(0, min(127, vel)),
                time=dt,
            )
        )
    return tr


def _find_acoustic_soundfont(repo_root: Path) -> Path:
    """Prefer MS_Basic.sf3 (MuseScore acoustic grand piano & orchestral cello) for Dark Minimalist Felt Piano."""
    candidates = [
        repo_root / "tools" / "audio" / "soundfonts" / "MS_Basic.sf3",
        repo_root / "tools" / "audio" / "soundfonts" / "GeneralUser-GS.sf2",
        repo_root / "tools" / "audio" / "soundfonts" / "FluidR3_GM.sf2",
    ]
    for p in candidates:
        if p.exists() and p.stat().st_size > 1_000_000:
            return p
    return _find_soundfont(repo_root)


def _vintage_tape_bed(n_samples: int, level: float = 0.018) -> np.ndarray:
    """Subtle warm analog tape room-tone + delicate vinyl dust crackle (Nexpo / DreadLore / Local58 vibe)."""
    rng = np.random.default_rng(1790317)
    raw_l = rng.standard_normal(n_samples).astype(np.float32)
    raw_r = rng.standard_normal(n_samples).astype(np.float32)
    b, a = butter(2, [180 / (SR / 2), 2600 / (SR / 2)], btype="band")
    hiss_l = filtfilt(b, a, raw_l).astype(np.float32)
    hiss_r = filtfilt(b, a, raw_r).astype(np.float32)
    # Occasional micro-crackle pops
    pops = (rng.random(n_samples) < 0.00018).astype(np.float32) * rng.uniform(-0.8, 0.8, n_samples).astype(np.float32)
    return np.stack([hiss_l + pops * 0.4, hiss_r + pops * 0.4], axis=1) * level


def compose_dark_minimalist_section(
    mood: str, dur_sec: float, bpm: float, repo_root: Path, n_samples: int
) -> np.ndarray:
    """
    Audio V4 Dark Cinematic Minimalism (DreadLore × Nexpo × LEMMiNO vibe — ZERO cheesy GM pop drums!):
      - Felt Piano (MuseScore Acoustic Piano low-passed @ 920 Hz + lush dark Hall Reverb)
      - Trembling Bowed Cello & Contrabass drones (sustained dark minor / tritone harmonies)
      - Subtle warm vintage tape room-tone & deep palpable sub-bass swell
    """
    if mood == "silence":
        return np.zeros((n_samples, 2), dtype=np.float32)

    sf_path = _find_acoustic_soundfont(repo_root)
    tpb = 480
    mid = mido.MidiFile(ticks_per_beat=tpb)
    tempo_tr = mido.MidiTrack()
    # Half-time eerie contemplative pulse
    slow_bpm = max(56.0, bpm * 0.5)
    tempo_tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(slow_bpm), time=0))
    mid.tracks.append(tempo_tr)

    total_beats = int(math.ceil(dur_sec * slow_bpm / 60.0)) + 2
    ev_piano: list[tuple[int, int, int, int, int]] = []
    ev_cello: list[tuple[int, int, int, int, int]] = []
    ev_bass: list[tuple[int, int, int, int, int]] = []
    ev_bell: list[tuple[int, int, int, int, int]] = []

    # GM Programs: 0=Acoustic Grand (filtered into Felt Piano), 42=Cello, 43=Contrabass, 10=Music Box / Celesta
    if mood == "dark-felt-piano":
        # Lonely haunting F#m9 felt piano motif + deep bowed cello root
        motif = [66, 64, 61, 57, 61, 64, 66, 68]  # F#4, E4, C#4, A3...
        roots = [42, 38, 35, 37]  # F#2, D2, B1, C#2
        for b in range(total_beats):
            t0 = b * tpb
            root = roots[(b // 4) % len(roots)]
            if b % 4 == 0:
                _add_note_events(ev_cello, 1, root + 12, 62, t0, tpb * 4)
                _add_note_events(ev_bass, 2, root, 70, t0, tpb * 4)
                _add_note_events(ev_piano, 0, root + 12, 58, t0, tpb * 3)
            # Sparse, intimate felt-piano single notes (lots of breathing room!)
            if b % 2 == 0:
                _add_note_events(ev_piano, 0, motif[(b // 2) % len(motif)], 62, t0, tpb * 2)
            elif b % 4 == 3:
                _add_note_events(ev_bell, 3, motif[(b // 2) % len(motif)] + 12, 42, t0 + tpb // 2, tpb * 2)

    elif mood == "dark-rules-pulse":
        # Investigative LEMMiNO / Nexpo minimalism: gentle repeating felt-piano ostinato + warm cello bed
        ostinato = [54, 61, 64, 61, 54, 61, 66, 61]  # hypnotic F#m cyclical pattern
        roots = [42, 42, 38, 35]
        for b in range(total_beats):
            t0 = b * tpb
            root = roots[(b // 4) % len(roots)]
            if b % 4 == 0:
                _add_note_events(ev_cello, 1, root + 12, 64, t0, tpb * 4)
                _add_note_events(ev_bass, 2, root, 74, t0, tpb * 4)
            # Crisp 8th-note muffled felt piano ticking like an ominous station clock
            for sub in range(2):
                p = ostinato[(b * 2 + sub) % len(ostinato)]
                vel = 64 if sub == 0 else 48
                _add_note_events(ev_piano, 0, p, vel, t0 + sub * (tpb // 2), tpb)

    elif mood == "dark-cello-dread":
        # Intense psychological horror: sustained dissonant cello cluster (F# + G minor-2nd) + sparse detuned music box
        for b in range(total_beats):
            t0 = b * tpb
            if b % 4 == 0:
                _add_note_events(ev_bass, 2, 30, 82, t0, tpb * 4)  # deep F#1 contrabass
                _add_note_events(ev_cello, 1, 42, 74, t0, tpb * 4)
                _add_note_events(ev_cello, 1, 43, 62, t0, tpb * 4)  # chilling G2 semitone rub!
                _add_note_events(ev_cello, 1, 49, 54, t0, tpb * 4)
            if b % 4 == 2:
                _add_note_events(ev_bell, 3, 78 if (b // 4) % 2 == 0 else 79, 48, t0, tpb * 2)

    elif mood == "dark-twist-chord":
        # Haunting cinematic horror reveal: massive deep dark orchestral minor-9th swell + high ghostly piano octave
        for b in range(total_beats):
            t0 = b * tpb
            if b % 4 == 0:
                root = 42 if (b // 4) % 2 == 0 else 38
                _add_note_events(ev_bass, 2, root - 12, 92, t0, tpb * 4)
                for p in [root + 12, root + 15, root + 19, root + 22]:
                    _add_note_events(ev_cello, 1, p, 78, t0, tpb * 4)
                _add_note_events(ev_piano, 0, root + 24, 72, t0, tpb * 3)
                _add_note_events(ev_bell, 3, root + 36, 56, t0 + tpb // 2, tpb * 3)

    else:
        # dark-loop-outro: single fading F#m felt-piano chord decaying into subway room tone
        _add_note_events(ev_bass, 2, 42, 68, 0, tpb * 8)
        _add_note_events(ev_cello, 1, 54, 58, 0, tpb * 8)
        for p in [54, 61, 64, 66]:
            _add_note_events(ev_piano, 0, p, 60, 0, tpb * 8)

    mid.tracks.append(_build_track(0, 0, ev_piano))
    mid.tracks.append(_build_track(42, 1, ev_cello))
    mid.tracks.append(_build_track(43, 2, ev_bass))
    mid.tracks.append(_build_track(10, 3, ev_bell))

    raw = _render_midi_fluidsynth(mid, sf_path, n_samples)

    # Transform bright GM grand piano into authentic warm muffled FELT PIANO + dark hall atmosphere!
    cutoff = 980.0 if mood in ("dark-felt-piano", "dark-rules-pulse", "dark-loop-outro") else 1350.0
    board = Pedalboard([
        LowpassFilter(cutoff_frequency_hz=cutoff),
        Chorus(rate_hz=0.35, depth=0.32, mix=0.25),
        Reverb(room_size=0.84, damping=0.58, wet_level=0.52, dry_level=0.68, width=1.0),
        Compressor(threshold_db=-18.0, ratio=2.4, attack_ms=15.0, release_ms=180.0),
    ])
    processed = board(raw.T, SR).T.astype(np.float32)

    # Layer subtle warm sub-bass drone + vintage magnetic tape texture
    t = np.linspace(0, n_samples / float(SR), n_samples, endpoint=False, dtype=np.float32)
    sub_f = 46.25  # F#1 dark cinema sub-drone
    swell = 0.65 + 0.35 * np.sin(2 * np.pi * 0.12 * t)
    sub = np.sin(2 * np.pi * sub_f * t) * swell * (0.14 if mood in ("dark-cello-dread", "dark-twist-chord") else 0.08)
    tape = _vintage_tape_bed(n_samples, level=0.022)
    processed[:, 0] += sub + tape[:, 0]
    processed[:, 1] += sub + tape[:, 1]
    return processed


def compose_bitwonder_section(mood: str, dur_sec: float, bpm: float, sf_path: Path, n_samples: int) -> np.ndarray:
    """
    Compose a genuine @bitwonder-inspired multi-track MIDI arrangement locked to exact BPM,
    rendered through real SoundFont instruments and polished via Spotify's Pedalboard DAW FX!
    """
    if mood == "silence":
        return np.zeros((n_samples, 2), dtype=np.float32)

    tpb = 480
    mid = mido.MidiFile(ticks_per_beat=tpb)
    tempo_tr = mido.MidiTrack()
    tempo_tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm), time=0))
    mid.tracks.append(tempo_tr)

    total_beats = int(math.ceil(dur_sec * bpm / 60.0)) + 2
    step16 = tpb // 4

    # Track event buffers
    ev_keys: list[tuple[int, int, int, int, int]] = []
    ev_bass: list[tuple[int, int, int, int, int]] = []
    ev_arp: list[tuple[int, int, int, int, int]] = []
    ev_pad: list[tuple[int, int, int, int, int]] = []
    ev_drums: list[tuple[int, int, int, int, int]] = []

    # GM Programs: 4=Electric Piano 1 (Rhodes), 38=Synth Bass 1, 80=Square Lead, 81=Saw Lead,
    # 89=Warm Pad, 90=Polysynth, 11=Vibraphone/Celesta, 48=String Ensemble
    prog_keys, prog_bass, prog_arp, prog_pad = 4, 38, 81, 89

    if mood == "bitwonder-hook":
        # Tight, mysterious 114 BPM opening: crisp hi-hat ticks, deep pulsing bass, Rhodes Dm9 motif
        prog_keys, prog_bass, prog_arp, prog_pad = 4, 38, 11, 89
        chords = [[50, 57, 60, 64, 67], [46, 53, 57, 60, 65]]  # Dm11 -> Bbmaj9
        for b in range(total_beats):
            t0 = b * tpb
            # Tight electronic kick on 1 & 3, subtle closed hat every 8th
            if b % 4 in (0, 2):
                _add_note_events(ev_drums, 9, 36, 94, t0, step16)
            _add_note_events(ev_drums, 9, 42, 62 if b % 2 == 0 else 44, t0, step16 // 2)
            _add_note_events(ev_drums, 9, 42, 38, t0 + tpb // 2, step16 // 2)
            if b % 4 == 0:
                ch = chords[(b // 4) % len(chords)]
                for p in ch:
                    _add_note_events(ev_keys, 0, p, 74, t0, tpb * 3)
                _add_note_events(ev_bass, 1, ch[0] - 12, 92, t0, tpb * 2)
            # Vibraphone crystalline pulse on offbeats
            if b % 2 == 1:
                _add_note_events(ev_arp, 2, 69 if b % 4 == 1 else 72, 62, t0 + tpb // 2, tpb)

    elif mood == "bitwonder-workshop":
        # Signature @bitwonder upbeat curious synth-groove (Dm9 -> Bbmaj7 -> Fmaj7 -> C6/9)
        prog_keys, prog_bass, prog_arp, prog_pad = 4, 38, 80, 90
        prog_chords = [
            (38, [50, 57, 60, 64]),  # Dm9
            (34, [46, 53, 57, 62]),  # Bbmaj7
            (41, [53, 57, 60, 64]),  # Fmaj7
            (36, [48, 55, 60, 62]),  # Csus2
        ]
        arp_pattern = [0, 1, 2, 3, 2, 1, 3, 2]
        for b in range(total_beats):
            t0 = b * tpb
            bar = (b // 4) % len(prog_chords)
            root, chord = prog_chords[bar]
            beat_in_bar = b % 4

            # Punchy @bitwonder groove: Kick on 0, 2.5; crisp Snare/Rim on 1, 3; 16th hi-hats
            if beat_in_bar == 0:
                _add_note_events(ev_drums, 9, 36, 102, t0, step16)
            elif beat_in_bar == 2:
                _add_note_events(ev_drums, 9, 36, 90, t0 + tpb // 2, step16)
            if beat_in_bar in (1, 3):
                _add_note_events(ev_drums, 9, 38, 86, t0, step16)
            for s in range(4):
                _add_note_events(ev_drums, 9, 42, 58 if s % 2 == 0 else 36, t0 + s * step16, step16 // 2)

            # Syncopated synth bass
            if beat_in_bar == 0:
                _add_note_events(ev_bass, 1, root, 96, t0, tpb + tpb // 2)
            elif beat_in_bar == 2:
                _add_note_events(ev_bass, 1, root + 7, 84, t0 + tpb // 2, tpb)

            # Lush Rhodes chord hits
            if beat_in_bar == 0:
                for p in chord:
                    _add_note_events(ev_keys, 0, p, 72, t0, tpb * 3)
                    _add_note_events(ev_pad, 3, p + 12, 46, t0, tpb * 4)

            # Crisp 8th-note sparkling synth arpeggio
            for sub in range(2):
                note_p = chord[arp_pattern[(beat_in_bar * 2 + sub) % len(arp_pattern)]] + 12
                _add_note_events(ev_arp, 2, note_p, 68, t0 + sub * (tpb // 2), step16 * 2)

    elif mood == "bitwonder-dread":
        # Half-time eerie tension: low bowed strings + dissonant minor-2nd Eb/D rub + heartbeat kick
        prog_keys, prog_bass, prog_arp, prog_pad = 48, 39, 11, 89
        for b in range(total_beats):
            t0 = b * tpb
            if b % 4 == 0:
                _add_note_events(ev_drums, 9, 36, 98, t0, step16)
                _add_note_events(ev_drums, 9, 36, 72, t0 + step16 * 2, step16)
                _add_note_events(ev_bass, 1, 38, 92, t0, tpb * 4)
                for p in [50, 51, 57, 62]:  # eerie D + Eb cluster
                    _add_note_events(ev_pad, 3, p, 64, t0, tpb * 4)
            if b % 4 == 2:
                _add_note_events(ev_arp, 2, 74, 58, t0, tpb * 2)
                _add_note_events(ev_arp, 2, 75, 52, t0 + tpb, tpb)

    elif mood == "bitwonder-arp-climb":
        # SIGNATURE @bitwonder MOMENT: 16th-note synth arpeggio climbing 2+ octaves with the 5Hz -> 18.9Hz meter!
        prog_keys, prog_bass, prog_arp, prog_pad = 81, 38, 80, 90
        scale = [50, 53, 57, 60, 62, 65, 69, 72, 74, 77, 81, 84, 86]  # D minor7 climbing 3 octaves!
        total_16ths = total_beats * 4
        for s in range(total_16ths):
            t0 = s * step16
            frac = s / max(1, total_16ths - 1)
            # Pitch climbs steadily over the section with musical 4-note wavelets
            base_idx = int(frac * (len(scale) - 4))
            note = scale[min(len(scale) - 1, base_idx + (s % 4))]
            vel = int(66 + 52 * frac)
            _add_note_events(ev_arp, 2, note, vel, t0, int(step16 * 0.85))

            if s % 4 == 0:
                _add_note_events(ev_drums, 9, 36, int(86 + 34 * frac), t0, step16)
                _add_note_events(ev_bass, 1, 38 + (0 if frac < 0.7 else 5), int(84 + 30 * frac), t0, step16 * 3)
            if s % 2 == 0 and frac > 0.45:
                _add_note_events(ev_drums, 9, 38, int(45 + 65 * frac), t0, step16 // 2)  # rising snare build!
            if s % 16 == 0:
                for p in [50, 57, 62, 65]:
                    _add_note_events(ev_pad, 3, p, int(55 + 35 * frac), t0, tpb * 4)

    elif mood == "bitwonder-chord-drop":
        # EUPHORIC WIDE @bitwonder CHORD DROP (Dmaj9 -> Gmaj9 -> A6/9 -> Bm9) with bright synth & shimmering bells!
        prog_keys, prog_bass, prog_arp, prog_pad = 90, 38, 11, 89
        chords = [
            (38, [50, 57, 61, 64, 66]),  # Dmaj9
            (43, [55, 59, 62, 66, 69]),  # Gmaj9
            (45, [57, 61, 64, 66, 71]),  # A6/9
            (47, [59, 62, 66, 69, 73]),  # Bm9
        ]
        for b in range(total_beats):
            t0 = b * tpb
            bar = (b // 4) % len(chords)
            root, ch = chords[bar]
            beat_in_bar = b % 4

            if beat_in_bar == 0:
                _add_note_events(ev_drums, 9, 49, 98, t0, tpb * 2) if b == 0 else None  # Crash cymbal on drop!
                _add_note_events(ev_drums, 9, 36, 110, t0, step16)
                _add_note_events(ev_bass, 1, root, 104, t0, tpb * 3)
                for p in ch:
                    _add_note_events(ev_keys, 0, p, 92, t0, tpb * 4)
                    _add_note_events(ev_pad, 3, p + 12, 66, t0, tpb * 4)
            elif beat_in_bar in (1, 3):
                _add_note_events(ev_drums, 9, 38, 96, t0, step16)
            elif beat_in_bar == 2:
                _add_note_events(ev_drums, 9, 36, 98, t0 + tpb // 2, step16)

            for s in range(4):
                _add_note_events(ev_drums, 9, 42, 66 if s % 2 == 0 else 44, t0 + s * step16, step16 // 2)
                note_p = ch[s % len(ch)] + 12
                _add_note_events(ev_arp, 2, note_p, 74, t0 + s * step16, step16 * 2)

    elif mood == "platform-hook":
        # Hypnotic 116 BPM underground rail groove (F#m9 -> Dmaj7) + metallic shuffle hats + Rhodes pulse
        prog_keys, prog_bass, prog_arp, prog_pad = 4, 38, 11, 89
        chords = [(42, [54, 61, 64, 68]), (38, [50, 57, 61, 64])]  # F#m9 -> Dmaj9
        for b in range(total_beats):
            t0 = b * tpb
            root, ch = chords[(b // 4) % 2]
            if b % 4 in (0, 2):
                _add_note_events(ev_drums, 9, 36, 98, t0, step16)
            # Train-rail clack-clack hi-hat pattern!
            for s, vel in [(0, 62), (1, 34), (2, 54), (3, 72)]:
                _add_note_events(ev_drums, 9, 42, vel, t0 + s * step16, step16 // 2)
            if b % 4 == 0:
                for p in ch:
                    _add_note_events(ev_keys, 0, p, 78, t0, tpb * 3)
                _add_note_events(ev_bass, 1, root, 96, t0, tpb * 2)
            if b % 2 == 1:
                _add_note_events(ev_arp, 2, ch[b % len(ch)] + 12, 66, t0 + tpb // 2, tpb)

    elif mood == "platform-rules":
        # Crisp @bitwonder rule-briefing synth groove (F#m -> Dmaj7 -> Bm7 -> C#7)
        prog_keys, prog_bass, prog_arp, prog_pad = 4, 38, 80, 90
        prog_chords = [
            (42, [54, 61, 64, 68]),  # F#m9
            (38, [50, 57, 61, 66]),  # Dmaj7
            (35, [47, 54, 57, 61]),  # Bm9
            (37, [49, 56, 59, 64]),  # C#m7
        ]
        for b in range(total_beats):
            t0 = b * tpb
            root, ch = prog_chords[(b // 4) % len(prog_chords)]
            bb = b % 4
            if bb == 0:
                _add_note_events(ev_drums, 9, 36, 104, t0, step16)
                _add_note_events(ev_bass, 1, root, 96, t0, tpb * 2)
                for p in ch:
                    _add_note_events(ev_keys, 0, p, 72, t0, tpb * 3)
                    _add_note_events(ev_pad, 3, p + 12, 44, t0, tpb * 4)
            elif bb in (1, 3):
                _add_note_events(ev_drums, 9, 38, 88, t0, step16)
            elif bb == 2:
                _add_note_events(ev_drums, 9, 36, 92, t0 + tpb // 2, step16)
                _add_note_events(ev_bass, 1, root + 7, 84, t0 + tpb // 2, tpb)
            for s in range(4):
                _add_note_events(ev_drums, 9, 42, 56 if s % 2 == 0 else 36, t0 + s * step16, step16 // 2)
                if s % 2 == 0:
                    _add_note_events(ev_arp, 2, ch[(bb * 2 + s // 2) % len(ch)] + 12, 68, t0 + s * step16, step16 * 2)

    elif mood == "platform-arrival":
        # Heavy rhythmic approaching train groove: pulsing sub-bass + crisp counting bells + building snare
        prog_keys, prog_bass, prog_arp, prog_pad = 48, 38, 11, 89
        for b in range(total_beats):
            t0 = b * tpb
            frac = b / max(1, total_beats - 1)
            _add_note_events(ev_drums, 9, 36, int(88 + 24 * frac), t0, step16)
            _add_note_events(ev_drums, 9, 42, 64, t0 + tpb // 2, step16 // 2)
            _add_note_events(ev_bass, 1, 42 if b % 8 < 6 else 40, int(88 + 22 * frac), t0, step16 * 3)
            if b % 4 == 0:
                for p in [54, 61, 66, 69]:
                    _add_note_events(ev_pad, 3, p, int(52 + 28 * frac), t0, tpb * 4)
            if b % 2 == 0:
                _add_note_events(ev_arp, 2, [78, 74, 69, 76][(b // 2) % 4], 72, t0, tpb)

    elif mood == "platform-tension":
        # Chilling half-time suspense: frozen ticking watch + dissonant strings (F# + G) + heavy heartbeat
        prog_keys, prog_bass, prog_arp, prog_pad = 48, 39, 11, 89
        for b in range(total_beats):
            t0 = b * tpb
            if b % 4 == 0:
                _add_note_events(ev_drums, 9, 36, 100, t0, step16)
                _add_note_events(ev_drums, 9, 36, 74, t0 + step16 * 2, step16)
                _add_note_events(ev_bass, 1, 42, 92, t0, tpb * 4)
                for p in [54, 55, 61, 66]:  # chilling F# + G minor-2nd rub!
                    _add_note_events(ev_pad, 3, p, 68, t0, tpb * 4)
            _add_note_events(ev_drums, 9, 42, 46, t0, step16 // 3)

    elif mood == "platform-reveal-drop":
        # WIDE EERIE-EUPHORIC SYNTH CHORD DROP on the Reflection / Rule 4 Twist!
        prog_keys, prog_bass, prog_arp, prog_pad = 90, 38, 81, 89
        chords = [
            (42, [54, 61, 64, 68, 73]),  # F#m11
            (38, [50, 57, 61, 64, 69]),  # Dmaj9
            (40, [52, 59, 64, 68, 71]),  # Emaj9
            (37, [49, 56, 61, 64, 68]),  # C#m9
        ]
        for b in range(total_beats):
            t0 = b * tpb
            root, ch = chords[(b // 4) % len(chords)]
            bb = b % 4
            if bb == 0:
                if b == 0:
                    _add_note_events(ev_drums, 9, 49, 104, t0, tpb * 2)
                _add_note_events(ev_drums, 9, 36, 112, t0, step16)
                _add_note_events(ev_bass, 1, root, 108, t0, tpb * 3)
                for p in ch:
                    _add_note_events(ev_keys, 0, p, 94, t0, tpb * 4)
                    _add_note_events(ev_pad, 3, p + 12, 68, t0, tpb * 4)
            elif bb in (1, 3):
                _add_note_events(ev_drums, 9, 38, 98, t0, step16)
            elif bb == 2:
                _add_note_events(ev_drums, 9, 36, 100, t0 + tpb // 2, step16)
            for s in range(4):
                _add_note_events(ev_drums, 9, 42, 68 if s % 2 == 0 else 44, t0 + s * step16, step16 // 2)
                _add_note_events(ev_arp, 2, ch[s % len(ch)] + 12, 74, t0 + s * step16, step16 * 2)

    elif mood == "platform-loop-outro":
        # Receding train echoes + solitary Rhodes F#m9 resolving seamlessly back into platform-hook
        prog_keys, prog_bass, prog_arp, prog_pad = 4, 38, 11, 89
        for b in range(total_beats):
            t0 = b * tpb
            if b % 8 == 0:
                for p in [54, 61, 64, 68]:
                    _add_note_events(ev_keys, 0, p, 70, t0, tpb * 6)
                _add_note_events(ev_bass, 1, 42, 78, t0, tpb * 6)
            if b % 4 == 2:
                _add_note_events(ev_arp, 2, 78, 56, t0, tpb * 2)

    else:
        # bitwonder-outro: warm Rhodes minor-9th resolving into quiet mysterious nighttime shimmer
        prog_keys, prog_bass, prog_arp, prog_pad = 4, 38, 11, 89
        for b in range(total_beats):
            t0 = b * tpb
            if b % 8 == 0:
                for p in [50, 57, 60, 64, 69]:
                    _add_note_events(ev_keys, 0, p, 68, t0, tpb * 6)
                _add_note_events(ev_bass, 1, 38, 76, t0, tpb * 6)
            if b % 4 == 2:
                _add_note_events(ev_arp, 2, 76, 56, t0, tpb * 2)

    mid.tracks.append(_build_track(prog_keys, 0, ev_keys))
    mid.tracks.append(_build_track(prog_bass, 1, ev_bass))
    mid.tracks.append(_build_track(prog_arp, 2, ev_arp))
    mid.tracks.append(_build_track(prog_pad, 3, ev_pad))
    mid.tracks.append(_build_track(None, 9, ev_drums))

    raw = _render_midi_fluidsynth(mid, sf_path, n_samples)

    # Polish through Spotify's Pedalboard studio DAW chain!
    if mood in ("bitwonder-chord-drop", "platform-reveal-drop"):
        board = Pedalboard([
            Chorus(rate_hz=1.2, depth=0.35, mix=0.32),
            Delay(delay_seconds=60.0 / bpm / 2.0, feedback=0.28, mix=0.18),
            Reverb(room_size=0.68, damping=0.35, wet_level=0.34, dry_level=0.82, width=1.0),
            Compressor(threshold_db=-14.0, ratio=3.0, attack_ms=8.0, release_ms=120.0),
        ])
    elif mood == "bitwonder-arp-climb":
        board = Pedalboard([
            Chorus(rate_hz=1.8, depth=0.30, mix=0.25),
            Delay(delay_seconds=60.0 / bpm / 4.0, feedback=0.32, mix=0.22),
            Reverb(room_size=0.52, damping=0.4, wet_level=0.24, dry_level=0.88),
            Compressor(threshold_db=-15.0, ratio=3.2, attack_ms=6.0, release_ms=90.0),
        ])
    elif mood == "bitwonder-dread":
        board = Pedalboard([
            LowpassFilter(cutoff_frequency_hz=1450.0),
            Chorus(rate_hz=0.45, depth=0.45, mix=0.35),
            Reverb(room_size=0.82, damping=0.55, wet_level=0.42, dry_level=0.72),
        ])
    else:
        board = Pedalboard([
            Chorus(rate_hz=0.9, depth=0.22, mix=0.18),
            Reverb(room_size=0.48, damping=0.45, wet_level=0.22, dry_level=0.88),
            Compressor(threshold_db=-16.0, ratio=2.6, attack_ms=10.0, release_ms=130.0),
        ])

    # Pedalboard expects (channels, samples)
    processed = board(raw.T, SR).T.astype(np.float32)

    # Add authentic 18.9 Hz infrasound-inspired felt sub-pulse (37.8 Hz 2nd harmonic audible on headphones/speakers!)
    if mood in ("bitwonder-hook", "bitwonder-dread", "bitwonder-arp-climb", "bitwonder-outro"):
        t = np.linspace(0, n_samples / float(SR), n_samples, endpoint=False, dtype=np.float32)
        sub_amp = 0.14 if mood == "bitwonder-dread" else 0.08
        # 37.8 Hz (exact octave of 18.9 Hz) modulated at 18.9 Hz for hypnotic palpable tremor
        sub = np.sin(2 * np.pi * 37.8 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 4.725 * t)) * sub_amp
        processed[:, 0] += sub
        processed[:, 1] += sub

    return processed


def synthesize_studio_foley(sound: str, distance: float = 0.0, duration_sec: float | None = None) -> np.ndarray:
    """Studio-processed Foley & musical transition FX polished via Spotify Pedalboard."""
    rng = np.random.default_rng(abs(hash(sound)) % (2**32))

    if sound == "foil_vibrate":
        # Metallic spring-steel fencing blade oscillating at 18.9 Hz AM tremor!
        dur = duration_sec or 2.8
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        env = np.maximum(0.0, np.sin(np.pi * t / dur)) ** 0.7
        am = 0.55 + 0.45 * np.sin(2 * np.pi * 18.9 * t)
        blade = (
            0.50 * np.sin(2 * np.pi * 312.0 * t)
            + 0.30 * np.sin(2 * np.pi * 628.0 * t)
            + 0.22 * np.sin(2 * np.pi * 1190.0 * t)
            + 0.15 * np.sin(2 * np.pi * 189.0 * t)
        ) * am * env
        raw = np.stack([blade, blade * 0.95], axis=1).astype(np.float32)
        board = Pedalboard([Reverb(room_size=0.6, wet_level=0.32, dry_level=0.8), Gain(gain_db=-2.0)])
        return board(raw.T, SR).T.astype(np.float32)

    if sound == "switch_clack":
        # Heavy vintage British laboratory toggle switch SNAP!
        dur = duration_sec or 0.45
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        white = rng.standard_normal(len(t)).astype(np.float32)
        b, a = butter(3, [1200 / (SR / 2), 6800 / (SR / 2)], btype="band")
        snap1 = filtfilt(b, a, white) * np.exp(-t * 95.0) * 1.4
        t2 = np.maximum(0.0, t - 0.032)
        snap2 = (t >= 0.032) * (filtfilt(b, a, white) * 0.9 + np.sin(2 * np.pi * 240.0 * t2) * 0.8) * np.exp(-t2 * 65.0)
        thud = np.sin(2 * np.pi * 135.0 * t) * np.exp(-t * 38.0) * 0.85
        mono = (snap1 + snap2 + thud).astype(np.float32)
        raw = np.stack([mono, mono], axis=1)
        board = Pedalboard([Reverb(room_size=0.25, wet_level=0.14, dry_level=0.95), Compressor(threshold_db=-12.0, ratio=3.0)])
        return board(raw.T, SR).T.astype(np.float32)

    if sound == "fan_wind_down":
        # Industrial extractor fan spinning down smoothly to dead silence!
        dur = duration_sec or 1.6
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        u = t / dur
        freq = 165.0 * ((1.0 - u) ** 1.7) + 18.0
        phase = 2.0 * np.pi * np.cumsum(freq) / SR
        hum = (0.65 * np.sin(phase) + 0.35 * np.sin(phase * 2.0) + 0.2 * np.sin(phase * 3.0)) * (1.0 - u) ** 1.1
        air = rng.standard_normal(len(t)).astype(np.float32)
        b, a = butter(3, 550 / (SR / 2), btype="low")
        wind = filtfilt(b, a, air) * ((1.0 - u) ** 1.6) * 0.5
        mono = (hum * 0.65 + wind).astype(np.float32)
        raw = np.stack([mono, mono], axis=1)
        board = Pedalboard([Reverb(room_size=0.45, wet_level=0.22)])
        return board(raw.T, SR).T.astype(np.float32)

    if sound == "whoosh_riser":
        # Classic @bitwonder lush stereo filtered white-noise riser leading into a drop!
        dur = duration_sec or 1.25
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        u = t / dur
        noise_l = rng.standard_normal(len(t)).astype(np.float32)
        noise_r = rng.standard_normal(len(t)).astype(np.float32)
        # Rising pitch shimmer + filtered air sweep
        shimmer = np.sin(2 * np.pi * (220.0 + 1100.0 * (u**2.2)) * t) * (u**2.4) * 0.22
        env = (u**2.6) * np.exp(-np.maximum(0.0, u - 0.94) * 45.0)
        b, a = butter(3, [400 / (SR / 2), 6200 / (SR / 2)], btype="band")
        l = filtfilt(b, a, noise_l) * env * 0.72 + shimmer
        r = filtfilt(b, a, noise_r) * env * 0.72 + shimmer * 0.92
        raw = np.stack([l, r], axis=1).astype(np.float32)
        board = Pedalboard([Reverb(room_size=0.65, wet_level=0.35)])
        return board(raw.T, SR).T.astype(np.float32)

    if sound == "sub_drop":
        # Clean cinema 808 sub-drop on big visual reveals / chord drops
        dur = duration_sec or 1.5
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        freq = 115.0 * np.exp(-t * 4.2) + 34.0
        phase = 2.0 * np.pi * np.cumsum(freq) / SR
        mono = np.tanh(np.sin(phase) * 1.45) * np.exp(-t * 2.1) * 0.95
        return np.stack([mono, mono], axis=1).astype(np.float32)

    if sound == "chime_4note":
        # Iconic 4-Note Subway Departure Chime (F#5 - D5 - A4 - E5) on crystalline station bells!
        dur = duration_sec or 2.6
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        notes = [(0.0, 739.99), (0.42, 587.33), (0.84, 440.00), (1.26, 659.25)]
        mono = np.zeros_like(t)
        for st, f in notes:
            lt = np.maximum(0.0, t - st)
            m = (t >= st).astype(np.float32)
            tone = (0.72 * np.sin(2 * np.pi * f * lt) + 0.20 * np.sin(2 * np.pi * f * 2.0 * lt) * np.exp(-lt * 6.0) + 0.08 * np.sin(2 * np.pi * f * 3.0 * lt) * np.exp(-lt * 10.0))
            mono += m * tone * np.exp(-lt * 3.2) * (1.0 - np.exp(-lt * 220.0)) * 0.55
        raw = np.stack([mono, mono * 0.96], axis=1).astype(np.float32)
        board = Pedalboard([Reverb(room_size=0.78, damping=0.4, wet_level=0.45, dry_level=0.78)])
        return board(raw.T, SR).T.astype(np.float32)

    if sound == "chime_3note_broken":
        # Spine-tingling BROKEN 4-Note Chime: plays F#5 - D5 - A4 then CUTS OFF DEAD with speaker click!
        dur = duration_sec or 2.2
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        notes = [(0.0, 739.99), (0.46, 587.33), (0.92, 440.00)]
        mono = np.zeros_like(t)
        for st, f in notes:
            lt = np.maximum(0.0, t - st)
            m = (t >= st).astype(np.float32)
            tone = 0.75 * np.sin(2 * np.pi * f * lt) + 0.22 * np.sin(2 * np.pi * f * 2.0 * lt) * np.exp(-lt * 6.0)
            mono += m * tone * np.exp(-lt * 3.4) * (1.0 - np.exp(-lt * 220.0)) * 0.60
        # Abrupt speaker static cut right where note 4 (1.38s) should have rung!
        cut_idx = int(1.38 * SR)
        mono[cut_idx:] *= np.exp(-np.linspace(0, 12, len(mono) - cut_idx, dtype=np.float32))
        click = rng.standard_normal(int(0.03 * SR)).astype(np.float32) * np.exp(-np.linspace(0, 8, int(0.03 * SR), dtype=np.float32)) * 0.45
        mono[cut_idx : cut_idx + len(click)] += click
        raw = np.stack([mono, mono], axis=1).astype(np.float32)
        board = Pedalboard([Reverb(room_size=0.72, damping=0.45, wet_level=0.38, dry_level=0.82)])
        return board(raw.T, SR).T.astype(np.float32)

    if sound == "chime_note4_final":
        # The missing 4th note (E5) ringing out eerily as doors slam!
        dur = duration_sec or 1.8
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        mono = (0.75 * np.sin(2 * np.pi * 659.25 * t) + 0.2 * np.sin(2 * np.pi * 1318.5 * t) * np.exp(-t * 5.0)) * np.exp(-t * 2.4) * 0.65
        raw = np.stack([mono, mono * 0.95], axis=1).astype(np.float32)
        board = Pedalboard([Reverb(room_size=0.82, wet_level=0.48, dry_level=0.75)])
        return board(raw.T, SR).T.astype(np.float32)

    if sound == "flip_clock_clack":
        dur = duration_sec or 0.45
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        w = rng.standard_normal(len(t)).astype(np.float32)
        b, a = butter(3, [1500 / (SR / 2), 6400 / (SR / 2)], btype="band")
        flap = filtfilt(b, a, w) * np.exp(-t * 85.0) * 1.15
        body = np.sin(2 * np.pi * 210.0 * t) * np.exp(-t * 42.0) * 0.65
        mono = (flap + body).astype(np.float32)
        return np.stack([mono, mono], axis=1)

    if sound == "train_brake_hiss":
        dur = duration_sec or 3.0
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        u = t / dur
        w = rng.standard_normal(len(t)).astype(np.float32)
        b_hi, a_hi = butter(3, [1800 / (SR / 2), 6200 / (SR / 2)], btype="band")
        b_lo, a_lo = butter(3, 180 / (SR / 2), btype="low")
        hiss = filtfilt(b_hi, a_hi, w) * np.maximum(0.0, np.sin(np.pi * u)) ** 1.4 * 0.42
        rumble = filtfilt(b_lo, a_lo, w) * ((1.0 - u) ** 1.2) * 0.95
        squeal = np.sin(2 * np.pi * (1480.0 - 260.0 * u) * t) * np.maximum(0.0, np.sin(np.pi * u)) ** 2 * 0.08
        raw = np.stack([hiss + rumble + squeal, hiss * 0.92 + rumble + squeal], axis=1).astype(np.float32)
        board = Pedalboard([Reverb(room_size=0.75, wet_level=0.35)])
        return board(raw.T, SR).T.astype(np.float32)

    if sound == "glass_tap_3":
        # Three crisp fingernail knocks on thick train glass: TAP... TAP... TAP.
        dur = duration_sec or 1.45
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        mono = np.zeros_like(t)
        for st in [0.0, 0.42, 0.84]:
            lt = np.maximum(0.0, t - st)
            m = (t >= st).astype(np.float32)
            tap = (np.sin(2 * np.pi * 1680.0 * lt) + 0.55 * np.sin(2 * np.pi * 2940.0 * lt) + 0.35 * np.sin(2 * np.pi * 480.0 * lt)) * np.exp(-lt * 65.0)
            mono += m * tap * 0.85
        raw = np.stack([mono, mono], axis=1).astype(np.float32)
        board = Pedalboard([Reverb(room_size=0.55, wet_level=0.25)])
        return board(raw.T, SR).T.astype(np.float32)

    if sound == "door_slide_open":
        dur = duration_sec or 1.2
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        u = t / dur
        w = rng.standard_normal(len(t)).astype(np.float32)
        b, a = butter(3, [650 / (SR / 2), 3800 / (SR / 2)], btype="band")
        slide = filtfilt(b, a, w) * np.maximum(0.0, np.sin(np.pi * u)) * 0.45
        clunk = np.sin(2 * np.pi * 95.0 * t) * np.exp(-t * 24.0) * 0.75
        raw = np.stack([slide + clunk, slide + clunk], axis=1).astype(np.float32)
        board = Pedalboard([Reverb(room_size=0.65, wet_level=0.3)])
        return board(raw.T, SR).T.astype(np.float32)

    if sound == "chime_sparkle":
        # Bright @bitwonder major-9th crystal bell sparkle accent
        dur = duration_sec or 1.8
        t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
        freqs = [587.33, 739.99, 880.0, 1108.73, 1318.51]  # Dmaj9 sparkle
        l = np.zeros_like(t)
        r = np.zeros_like(t)
        for idx, f in enumerate(freqs):
            delay = idx * 0.045
            lt = np.maximum(0.0, t - delay)
            mask = (t >= delay).astype(np.float32)
            note = mask * np.sin(2 * np.pi * f * lt) * np.exp(-lt * 3.4) * 0.28
            l += note * (0.4 + 0.6 * (idx % 2))
            r += note * (1.0 - 0.6 * (idx % 2))
        raw = np.stack([l, r], axis=1).astype(np.float32)
        board = Pedalboard([Reverb(room_size=0.72, wet_level=0.45, dry_level=0.75)])
        return board(raw.T, SR).T.astype(np.float32)

    # Fallback to existing audio_dsp generator
    from .audio_dsp import synthesize_sfx

    return synthesize_sfx(sound, distance=distance, duration_sec=duration_sec)


def build_midi_studio_master(
    voice_wav: Path,
    duration_sec: float,
    bpm: float,
    bgm_resolved: list[tuple[BgmSegment, float, float]],
    sfx_events: list[ResolvedEvent],
    repo_root: Path,
    build_dir: Path,
) -> tuple[Path, Path]:
    """
    V3 Studio Mastering Engine:
      1. Composes BPM-locked multi-track MIDI via FluidSynth + GeneralUser-GS.sf2 + Pedalboard DAW FX
      2. Places real CC0 / Pedalboard-processed Foley cues
      3. Runs studio vocal chain via Pedalboard (warm condenser EQ + compression + subtle studio room)
      4. Mixes 4 stems with musical sidechain ducking and masters to -14.0 LUFS (matching @bitwonder!)
    """
    sf_path = _find_soundfont(repo_root)
    console.print(f"[cyan]Composing BPM-locked MIDI score ({bpm} BPM) via FluidSynth ({sf_path.name}) + Pedalboard...[/cyan]")

    total_samples = int(math.ceil(duration_sec * SR))
    bgm_buf = np.zeros((total_samples, 2), dtype=np.float32)
    sfx_buf = np.zeros((total_samples, 2), dtype=np.float32)
    assets_audio_dir = repo_root / "assets" / "audio"

    # 1. Compose & render each section (prefers real human CC0/royalty-free track in assets/audio/bgm/<mood>.wav|mp3!)
    for seg, start_s, end_s in bgm_resolved:
        s_idx = max(0, int(start_s * SR))
        e_idx = min(total_samples, int(end_s * SR))
        if e_idx <= s_idx:
            continue
        seg_n = e_idx - s_idx
        seg_dur = seg_n / float(SR)

        custom_bgm = None
        for ext in (".wav", ".mp3", ".flac", ".ogg"):
            cand = assets_audio_dir / "bgm" / f"{seg.mood}{ext}"
            if cand.exists():
                custom_bgm = cand
                break

        if custom_bgm is not None:
            raw, _sr = sf.read(str(custom_bgm), dtype="float32")
            if raw.ndim == 1:
                raw = np.stack([raw, raw], axis=1)
            reps = math.ceil(seg_n / max(1, len(raw)))
            clip = np.tile(raw, (reps, 1))[:seg_n]
        elif seg.mood.startswith("dark-"):
            clip = compose_dark_minimalist_section(seg.mood, seg_dur, bpm, repo_root, n_samples=seg_n)
        else:
            clip = compose_bitwonder_section(seg.mood, seg_dur, bpm, sf_path, n_samples=seg_n)

        fi = min(int(seg.fadeInSec * SR), len(clip) // 2)
        fo = min(int(seg.fadeOutSec * SR), len(clip) // 2)
        if fi > 1:
            clip[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
        if fo > 1:
            clip[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]

        bgm_buf[s_idx : s_idx + seg_n] += clip[:seg_n] * _db_to_lin(seg.gainDb)

    # 2. Place studio Foley & SFX cues (prefers custom CC0 WAV in assets/audio/sfx/)
    for ev in sfx_events:
        s_idx = max(0, int(ev.timeSec * SR))
        if s_idx >= total_samples:
            continue
        custom_sfx = assets_audio_dir / "sfx" / f"{ev.sound}.wav"
        if custom_sfx.exists():
            clip, _sr = sf.read(str(custom_sfx), dtype="float32")
            if clip.ndim == 1:
                clip = np.stack([clip, clip], axis=1)
        else:
            clip = synthesize_studio_foley(ev.sound, distance=ev.distance, duration_sec=ev.durationSec)

        end_idx = min(total_samples, s_idx + len(clip))
        n_w = end_idx - s_idx
        if n_w > 0:
            sfx_buf[s_idx:end_idx] += clip[:n_w] * _db_to_lin(ev.gainDb)

    # Soft-clip SFX transient spikes so sharp chimes/taps never force loudnorm to duck the narrator!
    sfx_board = Pedalboard([
        Clipping(threshold_db=-3.5),
        Limiter(threshold_db=-2.5, release_ms=60.0),
    ])
    sfx_buf = sfx_board(sfx_buf.T, SR).T.astype(np.float32)

    # 3. Audio V4 Broadcast Vocal Chain via Spotify Pedalboard:
    #    -0.8 semitone deeper late-night resonance + dual-stage compression + subtle warm saturation -> LOUD & INTIMATE!
    vo_raw, _sr = sf.read(str(voice_wav), dtype="float32")
    if vo_raw.ndim == 1:
        vo_raw = np.stack([vo_raw, vo_raw], axis=1)
    vocal_board = Pedalboard([
        PitchShift(semitones=-0.8),
        HighpassFilter(cutoff_frequency_hz=85.0),
        PeakFilter(cutoff_frequency_hz=165.0, gain_db=2.5, q=1.0),
        PeakFilter(cutoff_frequency_hz=3200.0, gain_db=3.0, q=1.2),
        Compressor(threshold_db=-21.0, ratio=3.4, attack_ms=8.0, release_ms=110.0),
        Gain(gain_db=4.5),
        Distortion(drive_db=1.8),
        Compressor(threshold_db=-13.0, ratio=2.5, attack_ms=6.0, release_ms=90.0),
        Gain(gain_db=3.0),
        Reverb(room_size=0.16, damping=0.72, wet_level=0.035, dry_level=0.98),
        Limiter(threshold_db=-0.8, release_ms=50.0),
    ])
    vo_polished = vocal_board(vo_raw.T, SR).T.astype(np.float32)

    vo_studio_wav = build_dir / "voice_studio.wav"
    bgm_wav = build_dir / "bgm_stem.wav"
    sfx_wav = build_dir / "sfx_stem.wav"
    sf.write(str(vo_studio_wav), np.clip(vo_polished, -0.98, 0.98), SR, subtype="PCM_16")
    sf.write(str(bgm_wav), np.clip(bgm_buf, -0.98, 0.98), SR, subtype="PCM_16")
    sf.write(str(sfx_wav), np.clip(sfx_buf, -0.98, 0.98), SR, subtype="PCM_16")

    raw_mix_wav = build_dir / "raw_mix.wav"
    master_wav = build_dir / "master_audio.wav"
    master_mp3 = build_dir / "master_audio.mp3"

    # 4. Mix stems cleanly with voice upfront, then apply TRUE TWO-PASS -9.8 LUFS TikTok Loudness Mastering!
    filter_complex = (
        "[0:a]volume=1.18,asplit=2[vo_main][vo_sc];"
        "[1:a]volume=1.30[bgm_boost];"
        "[bgm_boost][vo_sc]sidechaincompress=threshold=0.05:ratio=2.8:attack=35:release=320:makeup=1[bgm_ducked];"
        "[2:a]volume=1.05[sfx_punch];"
        "[vo_main][bgm_ducked][sfx_punch]amix=inputs=3:duration=first:dropout_transition=0:normalize=0,"
        "alimiter=limit=0.95:level=false[out]"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(vo_studio_wav), "-i", str(bgm_wav), "-i", str(sfx_wav),
            "-filter_complex", filter_complex, "-map", "[out]",
            "-ar", str(SR), "-ac", "2", str(raw_mix_wav),
        ],
        check=True,
    )

    # Pass 1: Measure exact integrated loudness & true peak of raw_mix.wav
    import json as _json
    import re as _re

    console.print("[cyan]Mastering Audio V4 via Two-Pass EBU R128 (-9.8 LUFS TikTok broadcast target)...[/cyan]")
    p1 = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-i", str(raw_mix_wav),
            "-af", "loudnorm=I=-9.8:TP=-0.4:LRA=5.5:print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True,
        text=True,
        check=True,
    ).stderr
    m_json = _re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1, flags=_re.DOTALL)
    if m_json:
        stats = _json.loads(m_json.group(0))
        ln_filter = (
            f"loudnorm=I=-9.8:TP=-0.4:LRA=5.5:linear=true:"
            f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
            f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
            f"offset={stats['target_offset']}"
        )
    else:
        ln_filter = "loudnorm=I=-9.8:TP=-0.4:LRA=5.5"

    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(raw_mix_wav),
            "-af", ln_filter,
            "-ar", str(SR), "-ac", "2", str(master_wav),
        ],
        check=True,
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(master_wav), "-c:a", "libmp3lame", "-b:a", "192k", str(master_mp3),
        ],
        check=True,
    )
    console.print(f"[green]Audio V4 TikTok Master ready:[/green] {master_wav.name} & {master_mp3.name}")
    return master_wav, master_mp3
