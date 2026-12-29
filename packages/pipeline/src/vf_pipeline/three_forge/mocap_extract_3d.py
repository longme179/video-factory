"""
VF Studio V7.0 — Video-to-3D Motion Capture Extractor (MediaPipe Pose Landmarker Heavy)

Extracts true 3D metric world landmarks (33 joints) from any reference dance/action video,
fills motion-blur dropout frames with smooth cubic/linear interpolation, applies
velocity-preserving Savitzky-Golay filtering (keeping sharp beat snaps!), and outputs
clean per-clip 3D joint trajectories ready for Blender R15_TPose_21Bones retargeting.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision
from scipy.signal import savgol_filter

REPO_ROOT = Path(__file__).resolve().parents[5]
MODEL_PATH = REPO_ROOT / "models" / "mediapipe" / "pose_landmarker_heavy.task"

# MediaPipe 33-landmark indices we need for full 20-bone R15_TPose_21Bones retargeting
LM_MAP: dict[str, int] = {
    "nose": 0,
    "l_ear": 7,
    "r_ear": 8,
    "l_shoulder": 11,
    "r_shoulder": 12,
    "l_elbow": 13,
    "r_elbow": 14,
    "l_wrist": 15,
    "r_wrist": 16,
    "l_hip": 23,
    "r_hip": 24,
    "l_knee": 25,
    "r_knee": 26,
    "l_ankle": 27,
    "r_ankle": 28,
    "l_foot": 31,
    "r_foot": 32,
}


def extract_segment_mocap(
    cap: cv2.VideoCapture,
    fps_src: float,
    start_s: float,
    end_s: float,
    landmarker: mp_vision.PoseLandmarker,
    target_fps: float = 30.0,
    video_mode: bool = False,
    ts_offset_ms: int = 0,
) -> dict[str, Any]:
    """Extract 3D world landmarks + normalized 2D hips bounce for a time range [start_s, end_s]."""
    step = max(1, int(round(fps_src / target_fps)))
    f0 = max(0, int(round(start_s * fps_src)))
    f1 = max(f0 + 2, int(round(end_s * fps_src)))
    cap.set(cv2.CAP_PROP_POS_FRAMES, f0)

    raw_frames: list[dict[str, list[float]] | None] = []
    hip_y_2d: list[float | None] = []
    hip_x_2d: list[float | None] = []
    vis_scores: list[float] = []

    idx = f0
    while idx <= f1:
        ok, frame_bgr = cap.read()
        if not ok:
            break
        if (idx - f0) % step == 0:
            rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
            mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            if video_mode:
                ts_ms = ts_offset_ms + int(round((idx - f0) * 1000.0 / max(1.0, fps_src)))
                res = landmarker.detect_for_video(mp_img, ts_ms)
            else:
                res = landmarker.detect(mp_img)
            if res.pose_world_landmarks and len(res.pose_world_landmarks) > 0:
                wlm = res.pose_world_landmarks[0]
                nlm = res.pose_landmarks[0]
                vis = float(np.mean([wlm[i].visibility for i in (11, 12, 13, 14, 23, 24, 25, 26)]))
                vis_scores.append(vis)
                # Convert MediaPipe World (+X right-of-image, +Y down, +Z away from cam)
                # into Blender R15 World (character facing -Y: +X = char left, +Y = back, +Z = up):
                # Note: facing camera, person's LEFT shoulder (idx 11) is on +X of image!
                joints = {}
                for k, li in LM_MAP.items():
                    p = wlm[li]
                    joints[k] = [float(p.x), float(p.z), float(-p.y)]
                raw_frames.append(joints)
                hy = 0.5 * (nlm[23].y + nlm[24].y)
                hx = 0.5 * (nlm[23].x + nlm[24].x)
                hip_y_2d.append(float(hy))
                hip_x_2d.append(float(hx))
            else:
                raw_frames.append(None)
                hip_y_2d.append(None)
                hip_x_2d.append(None)
                vis_scores.append(0.0)
        idx += 1

    n = len(raw_frames)
    detected = sum(1 for r in raw_frames if r is not None)
    det_ratio = detected / max(1, n)

    if detected == 0:
        return {"frames": [], "n_frames": n, "detected": 0, "det_ratio": 0.0, "avg_vis": 0.0}

    # Fill missing frames by linear interpolation across valid frames, then Savitzky-Golay smooth!
    valid_idxs = np.array([i for i, r in enumerate(raw_frames) if r is not None], dtype=np.float64)
    all_idxs = np.arange(n, dtype=np.float64)

    interp_joints: dict[str, np.ndarray] = {}
    for k in LM_MAP:
        arr = np.array([raw_frames[int(i)][k] for i in valid_idxs], dtype=np.float64)
        out_arr = np.zeros((n, 3), dtype=np.float64)
        for ax in range(3):
            out_arr[:, ax] = np.interp(all_idxs, valid_idxs, arr[:, ax])
            if n >= 7:
                win = min(7, n if n % 2 == 1 else n - 1)
                if win >= 5:
                    out_arr[:, ax] = savgol_filter(out_arr[:, ax], window_length=win, polyorder=2)
        interp_joints[k] = out_arr

    hy_valid = np.array([hip_y_2d[int(i)] for i in valid_idxs], dtype=np.float64)
    hx_valid = np.array([hip_x_2d[int(i)] for i in valid_idxs], dtype=np.float64)
    hy_full = np.interp(all_idxs, valid_idxs, hy_valid)
    hx_full = np.interp(all_idxs, valid_idxs, hx_valid)
    # Relative vertical bounce in meters (inverted Y: smaller 2D y = higher jump!)
    hy_rel = -(hy_full - np.median(hy_full)) * 1.15
    hx_rel = (hx_full - np.median(hx_full)) * 0.70
    if n >= 5:
        win = min(5, n if n % 2 == 1 else n - 1)
        hy_rel = savgol_filter(hy_rel, window_length=win, polyorder=2)
        hx_rel = savgol_filter(hx_rel, window_length=win, polyorder=2)

    frames_out = []
    for i in range(n):
        fdict = {k: [round(float(v), 4) for v in interp_joints[k][i]] for k in LM_MAP}
        fdict["root_bounce_z"] = round(float(hy_rel[i]), 4)
        fdict["root_sway_x"] = round(float(hx_rel[i]), 4)
        frames_out.append(fdict)

    return {
        "start_s": start_s,
        "end_s": end_s,
        "fps": target_fps,
        "n_frames": n,
        "detected": detected,
        "det_ratio": round(det_ratio, 3),
        "avg_vis": round(float(np.mean(vis_scores)), 3),
        "frames": frames_out,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video", type=Path)
    ap.add_argument("-o", "--out", type=Path, required=True)
    ap.add_argument("--segments", type=str, required=True, help="JSON list of {name, start_s, end_s}")
    ap.add_argument("--fps", type=float, default=30.0)
    ap.add_argument("--video-mode", action="store_true", help="Use MediaPipe temporal VIDEO tracking for smooth continuous dance clips")
    args = ap.parse_args()

    segs = json.loads(args.segments)
    cap = cv2.VideoCapture(str(args.video))
    fps_src = cap.get(cv2.CAP_PROP_FPS) or 60.0

    results: dict[str, Any] = {"source": str(args.video), "fps": args.fps, "clips": {}}
    for si, seg in enumerate(segs):
        nm = seg["name"]
        opts = mp_vision.PoseLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=str(MODEL_PATH)),
            running_mode=mp_vision.RunningMode.VIDEO if args.video_mode else mp_vision.RunningMode.IMAGE,
            num_poses=1,
            min_pose_detection_confidence=0.14 if args.video_mode else 0.25,
            min_pose_presence_confidence=0.14 if args.video_mode else 0.25,
            min_tracking_confidence=0.12 if args.video_mode else 0.25,
        )
        landmarker = mp_vision.PoseLandmarker.create_from_options(opts)
        res = extract_segment_mocap(
            cap, fps_src, float(seg["start_s"]), float(seg["end_s"]),
            landmarker, target_fps=args.fps, video_mode=args.video_mode, ts_offset_ms=si * 100000,
        )
        landmarker.close()
        results["clips"][nm] = res
        print(f"  [MOCAP 3D] {nm:26s} {seg['start_s']:5.2f}-{seg['end_s']:5.2f}s | {res['detected']:3d}/{res['n_frames']:3d} frames ({res['det_ratio']*100:5.1f}%, vis={res['avg_vis']:.2f})")

    cap.release()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Saved 3D mocap -> {args.out}")


if __name__ == "__main__":
    main()
