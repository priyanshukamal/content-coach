"""
analysis/scene_detector.py
---------------------------
Detects scene cuts and measures shot diversity using inter-frame
histogram difference (fast, no ML required).

New feature added to ContentCoach v2.0.
"""

import cv2
import numpy as np
from typing import Dict, List


CUT_THRESHOLD = 0.45   # chi-squared histogram distance threshold
SAMPLE_FPS    = 2.0    # frames-per-second to sample for efficiency


class SceneDetector:
    """
    Detects hard cuts between scenes and reports shot statistics.
    Useful for pacing analysis — too few cuts = static/boring,
    too many = disorienting.
    """

    def detect(self, video_path: str) -> Dict:
        cap   = cv2.VideoCapture(video_path)
        fps   = cap.get(cv2.CAP_PROP_FPS) or 30
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        cap.release()

        if total == 0 or fps == 0:
            return self._empty()

        step      = max(1, int(fps / SAMPLE_FPS))
        cut_times = self._find_cuts(video_path, step, fps, total)
        duration  = total / fps

        scene_count    = len(cut_times) + 1
        avg_scene_len  = round(duration / scene_count, 1) if scene_count else duration
        cuts_per_min   = round(len(cut_times) / (duration / 60), 1) if duration > 0 else 0

        return {
            "scene_count":       scene_count,
            "cut_count":         len(cut_times),
            "cut_timestamps":    [round(t, 2) for t in cut_times[:20]],  # first 20
            "avg_scene_length_s": avg_scene_len,
            "cuts_per_minute":   cuts_per_min,
            "pacing_label":      self._pacing_label(cuts_per_min),
        }

    # ── internals ─────────────────────────────────────────────────────────

    def _find_cuts(self, path: str, step: int, fps: float, total: int) -> List[float]:
        cap  = cv2.VideoCapture(path)
        cuts = []
        prev_hist = None

        for frame_idx in range(0, total, step):
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
            ret, frame = cap.read()
            if not ret or frame is None:
                continue

            hist = self._compute_hist(frame)
            if prev_hist is not None:
                diff = cv2.compareHist(prev_hist, hist, cv2.HISTCMP_CHISQR_ALT)
                if diff > CUT_THRESHOLD:
                    cuts.append(frame_idx / fps)
            prev_hist = hist

        cap.release()
        return cuts

    def _compute_hist(self, frame) -> np.ndarray:
        hsv  = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv], [0, 1], None, [50, 60], [0, 180, 0, 256])
        cv2.normalize(hist, hist)
        return hist

    def _pacing_label(self, cuts_per_min: float) -> str:
        if cuts_per_min > 20:  return "Very Fast"
        if cuts_per_min > 10:  return "Fast"
        if cuts_per_min > 4:   return "Moderate"
        if cuts_per_min > 1:   return "Slow"
        return "Static / Single Shot"

    def _empty(self) -> Dict:
        return {
            "scene_count": 1, "cut_count": 0,
            "cut_timestamps": [], "avg_scene_length_s": 0,
            "cuts_per_minute": 0, "pacing_label": "Unknown",
        }
