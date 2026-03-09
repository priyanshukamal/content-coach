"""
utils/scorer.py
----------------
Calculates a single overall quality score (0–100) from
sub-analysis results. Weights are configurable.

Kept separate from the analyzers so scoring logic can
be adjusted or A/B tested independently.
"""

from typing import Dict


# Weights must sum to 1.0
WEIGHTS = {
    "resolution": 0.20,
    "fps":        0.15,
    "bitrate":    0.10,
    "visual":     0.35,
    "audio":      0.20,
}


class OverallScorer:

    def calculate(self, metadata: Dict, visual: Dict, audio: Dict) -> float:
        scores = {
            "resolution": self._resolution_score(metadata),
            "fps":        self._fps_score(metadata),
            "bitrate":    self._bitrate_score(metadata),
            "visual":     visual.get("visual_quality_score", 0),
            "audio":      self._audio_score(audio),
        }

        weighted = sum(scores[k] * WEIGHTS[k] for k in WEIGHTS)
        return round(min(100.0, max(0.0, weighted)), 1)

    # ── sub-scores (each returns 0–100) ───────────────────────────────────

    def _resolution_score(self, m: Dict) -> float:
        label = m.get("resolution_label", "")
        return {"4K / UHD": 100, "2K / QHD": 85, "Full HD": 70, "HD": 50}.get(label, 25)

    def _fps_score(self, m: Dict) -> float:
        fps = m.get("fps", 0)
        if fps >= 60: return 100
        if fps >= 30: return 80
        if fps >= 24: return 65
        return 30

    def _bitrate_score(self, m: Dict) -> float:
        return 80 if m.get("bitrate_label") == "Good" else 35

    def _audio_score(self, a: Dict) -> float:
        if not a.get("has_audio"):
            return 0
        return {"High Quality": 100, "Good": 80, "Acceptable": 55, "Low": 30}.get(
            a.get("audio_label", ""), 50
        )
