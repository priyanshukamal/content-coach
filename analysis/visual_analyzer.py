"""
analysis/visual_analyzer.py
-----------------------------
Frame-level visual quality analysis:
brightness, contrast, sharpness, blur, color balance, noise estimation.

Samples N frames uniformly across the video timeline.
"""

import cv2
import numpy as np
from typing import Dict, List


SAMPLE_COUNT = 24  # number of frames to sample


class VisualAnalyzer:
    """Analyzes perceptual quality metrics from sampled video frames."""

    def analyze(self, video_path: str) -> Dict:
        cap = cv2.VideoCapture(video_path)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        if total == 0:
            cap.release()
            return {"error": "Empty video — no frames found"}

        indices = np.linspace(0, total - 1, min(SAMPLE_COUNT, total), dtype=int)
        metrics = self._collect_metrics(cap, indices)
        cap.release()

        if not metrics["brightness"]:
            return {"error": "Could not read frames"}

        avg = {k: float(np.mean(v)) for k, v in metrics.items()}
        issues = self._detect_issues(avg)

        return {
            # raw averages
            "brightness_score":     round(avg["brightness"], 1),
            "contrast_score":       round(avg["contrast"], 1),
            "sharpness_score":      round(avg["sharpness"], 1),
            "noise_score":          round(avg["noise"], 3),
            "color_balance_score":  round(avg["color_balance"], 3),
            "saturation_score":     round(avg["saturation"], 1),

            # labels
            "brightness_label":     self._brightness_label(avg["brightness"]),
            "contrast_label":       self._contrast_label(avg["contrast"]),
            "sharpness_label":      self._sharpness_label(avg["sharpness"]),

            # per-frame data (for sparkline charts in GUI)
            "brightness_series":    [round(v, 1) for v in metrics["brightness"]],
            "sharpness_series":     [round(v, 1) for v in metrics["sharpness"]],

            "detected_issues":      issues,
            "visual_quality_score": self._compute_score(avg),
        }

    # ── frame iteration ────────────────────────────────────────────────────

    def _collect_metrics(self, cap: cv2.VideoCapture, indices) -> Dict[str, List]:
        metrics: Dict[str, List] = {
            "brightness": [], "contrast": [], "sharpness": [],
            "noise": [], "color_balance": [], "saturation": [],
        }

        for idx in indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
            ret, frame = cap.read()
            if not ret or frame is None:
                continue

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            hsv  = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

            metrics["brightness"].append(float(np.mean(gray)))
            metrics["contrast"].append(float(np.std(gray)))

            laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
            metrics["sharpness"].append(laplacian_var)

            # Noise: difference between frame and its Gaussian blur
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            noise   = float(np.std(gray.astype(float) - blurred.astype(float)))
            metrics["noise"].append(noise)

            # Color balance: normalised std of per-channel means
            b, g, r = cv2.split(frame)
            ch_means = np.array([r.mean(), g.mean(), b.mean()])
            cb = float(np.std(ch_means) / np.mean(ch_means)) if np.mean(ch_means) > 0 else 0
            metrics["color_balance"].append(cb)

            # Saturation
            metrics["saturation"].append(float(np.mean(hsv[:, :, 1])))

        return metrics

    # ── scoring & labels ───────────────────────────────────────────────────

    def _compute_score(self, avg: Dict) -> float:
        score = 0
        score += 30 if 70 <= avg["brightness"] <= 180 else (20 if 50 <= avg["brightness"] <= 200 else 8)
        score += 25 if avg["contrast"] > 50 else (15 if avg["contrast"] > 30 else 5)
        score += 25 if avg["sharpness"] > 200 else (15 if avg["sharpness"] > 100 else (8 if avg["sharpness"] > 50 else 3))
        score += 10 if avg["color_balance"] < 0.15 else (5 if avg["color_balance"] < 0.3 else 0)
        score += 10 if avg["saturation"] > 60 else (5 if avg["saturation"] > 30 else 2)
        return min(100, score)

    def _detect_issues(self, avg: Dict) -> List[str]:
        issues = []
        if avg["brightness"] < 50:   issues.append("Underexposed — too dark")
        elif avg["brightness"] > 205: issues.append("Overexposed — too bright")
        if avg["contrast"] < 30:      issues.append("Low contrast")
        if avg["sharpness"] < 80:     issues.append("Soft / blurry footage")
        if avg["color_balance"] > 0.3: issues.append("Color cast detected")
        if avg["saturation"] < 20:    issues.append("Desaturated / flat colours")
        return issues

    def _brightness_label(self, v: float) -> str:
        if 70 <= v <= 180: return "Good"
        if v < 50:          return "Too Dark"
        if v > 205:         return "Overexposed"
        return "Acceptable"

    def _contrast_label(self, v: float) -> str:
        return "Good" if v > 50 else ("Acceptable" if v > 30 else "Low")

    def _sharpness_label(self, v: float) -> str:
        if v > 200: return "Very Sharp"
        if v > 100: return "Sharp"
        if v > 50:  return "Acceptable"
        return "Blurry"
