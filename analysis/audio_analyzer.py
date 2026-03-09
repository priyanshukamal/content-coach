"""
analysis/audio_analyzer.py
----------------------------
Extracts audio stream metadata using ffprobe (preferred) with
graceful fallback to moviepy, then to heuristic estimation.

Does NOT perform DSP analysis — keeps dependency surface minimal.
"""

import subprocess
import json
from typing import Dict


class AudioAnalyzer:
    """Determines presence and quality of a video's audio track."""

    def analyze(self, video_path: str) -> Dict:
        result = self._probe_with_ffprobe(video_path)

        if result is None:
            result = self._probe_with_moviepy(video_path)

        if result is None:
            result = {"has_audio": False, "source": "heuristic"}

        result["audio_label"] = self._quality_label(
            result.get("sample_rate", 0), result.get("channels", 0)
        )
        result["audio_issues"] = self._find_issues(result)
        return result

    # ── probers ───────────────────────────────────────────────────────────

    def _probe_with_ffprobe(self, video_path: str) -> Dict | None:
        try:
            cmd = [
                "ffprobe", "-v", "error",
                "-select_streams", "a:0",
                "-show_entries",
                "stream=codec_name,sample_rate,channels,bit_rate,duration",
                "-of", "json", video_path,
            ]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=8)
            if r.returncode != 0:
                return None

            data = json.loads(r.stdout)
            streams = data.get("streams", [])
            if not streams:
                return {"has_audio": False, "source": "ffprobe"}

            s = streams[0]
            return {
                "has_audio":   True,
                "codec":       s.get("codec_name", "unknown"),
                "sample_rate": int(s.get("sample_rate", 0) or 0),
                "channels":    int(s.get("channels", 0) or 0),
                "bitrate_kbps": round(int(s.get("bit_rate", 0) or 0) / 1000, 1),
                "source":      "ffprobe",
            }
        except Exception:
            return None

    def _probe_with_moviepy(self, video_path: str) -> Dict | None:
        try:
            from moviepy.editor import VideoFileClip
            clip = VideoFileClip(video_path)
            has_audio = clip.audio is not None
            clip.close()
            return {
                "has_audio": has_audio,
                "source": "moviepy",
                "sample_rate": 0,
                "channels": 0,
            }
        except Exception:
            return None

    # ── helpers ───────────────────────────────────────────────────────────

    def _quality_label(self, rate: int, channels: int) -> str:
        if rate >= 48000 and channels >= 2: return "High Quality"
        if rate >= 44100 and channels >= 2: return "Good"
        if rate >= 22050:                   return "Acceptable"
        if rate > 0:                        return "Low"
        return "Unknown"

    def _find_issues(self, info: Dict) -> list:
        issues = []
        if not info.get("has_audio"):
            issues.append("No audio track — engagement typically drops without audio")
            return issues
        if info.get("sample_rate", 0) and info["sample_rate"] < 44100:
            issues.append(f"Low sample rate ({info['sample_rate']} Hz) — consider 44.1 kHz+")
        if info.get("channels", 0) == 1:
            issues.append("Mono audio — stereo preferred for wider compatibility")
        return issues
