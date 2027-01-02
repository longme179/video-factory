"""Single source of truth for the unhurried 42-second "arrived in a strange midnight place"
one-shot timeline & exact 1:1 footstep schedule shared by BOTH `camera_rig.py` (step-bob)
and `soundscape_cc0.py` (exact single CC0 footstep WAV placement).
"""

from __future__ import annotations

DURATION_42S = 42.0
CLATTER_TIME_S = 20.80  # Exact moment metallic/hard object drops & echoes up from `xuống nhà xe`

# Exact footfall timestamps: (time_s, surface: "tile"|"stairs"|"terrace", gain_mult)
# - 00.0-04.2s: Standing still looking around in unfamiliar dark Sảnh B (0 steps!)
# - 04.2-11.2s: Slow deliberate arrival walk East (1 step every ~0.95s, 7 steps)
# - 11.2-13.0s: Brief curious pause near Bàn 13 looking at table & 2-bar metal rail (0 steps!)
# - 13.0-20.3s: Slow walk down 2 steps into wide lobby toward 3 dark elevators (8 steps)
# - 20.3-24.8s: Stopped at elevators -> 20.8s CLATTER -> 4.0s frozen hesitation staring at stairwell (0 steps!)
# - 24.8-28.9s: Slow reluctant hesitant steps across lobby to top of `xuống nhà xe` (4 steps, ~1.05s apart)
# - 29.4-35.3s: Slow careful concrete stairwell descent down 20 steps (9 steps, ~0.72s apart)
# - 35.8-37.5s: Final 3 soft steps onto Poolrooms mosaic terrace -> halt at water's edge (37.5-42.0s: 0 steps!)
STEP_EVENTS_42S: list[tuple[float, str, float]] = [
    # Phase 1: Slow cautious first walk East (X=72.5 -> 82.2)
    (4.35,  "tile", 0.78),
    (5.32,  "tile", 0.85),
    (6.28,  "tile", 0.88),
    (7.24,  "tile", 0.84),
    (8.22,  "tile", 0.86),
    (9.20,  "tile", 0.82),
    (10.18, "tile", 0.76),
    (11.05, "tile", 0.68),  # Soft stop at Bàn 13 pause
    # Phase 2: Resume walk -> step down 2 granite steps -> lobby toward 3 elevators
    (13.15, "tile", 0.80),
    (14.08, "tile", 0.86),
    (15.00, "tile", 0.88),
    (15.92, "tile", 0.85),
    (16.84, "tile", 0.88),
    (17.78, "tile", 0.92),  # Step down granite step 1
    (18.68, "tile", 0.90),  # Step down onto lobby floor
    (19.55, "tile", 0.84),
    (20.30, "tile", 0.72),  # Soft stop facing 3 elevators -> 20.80s CLATTER!
    # Phase 3: After 4s frozen hesitation, slow reluctant approach across lobby to `xuống nhà xe`
    (24.95, "tile", 0.76),
    (26.02, "tile", 0.82),
    (27.08, "tile", 0.84),
    (28.12, "tile", 0.80),
    (28.98, "tile", 0.70),  # Pause briefly at top edge peering down
    # Phase 4: Slow careful concrete stairwell descent (`xuống nhà xe`, booming concrete reverb)
    (29.65, "stairs", 0.86),
    (30.38, "stairs", 0.92),
    (31.10, "stairs", 0.90),
    (31.82, "stairs", 0.94),
    (32.54, "stairs", 0.90),
    (33.26, "stairs", 0.92),
    (33.98, "stairs", 0.88),
    (34.70, "stairs", 0.86),
    (35.38, "stairs", 0.82),
    # Phase 5: Final 3 soft wet-mosaic terrace steps into luminous Poolrooms -> silent awe halt!
    (36.12, "terrace", 0.72),
    (36.88, "terrace", 0.66),
    (37.58, "terrace", 0.56),
]
