"""
analysis/metadata_extractor.py
--------------------------------
Extracts technical metadata from video files using OpenCV.
Handles resolution, FPS, codec, duration, bitrate, and aspect ratio.
"""

import os
import cv2
import numpy as np
from datetime import datetime
from typing import Dict


class MetadataExtractor:
    """Extracts all technical metadata from a video file."""

    def extract(self, video_path: str) -> Dict:
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video: {video_path}")

        width  = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps    = cap.get(cv2.CAP_PROP_FPS)
        frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        cap.release()

        duration = frames / fps if fps > 0 else 0
        file_size = os.path.getsize(video_path)
        bitrate  = (file_size * 8) / (duration * 1000) if duration > 0 else 0

        return {
            "filename":          os.path.basename(video_path),
            "file_path":         video_path,
            "file_size_mb":      round(file_size / (1024 * 1024), 2),
            "duration_seconds":  round(duration, 2),
            "duration_formatted": self._format_duration(duration),
            "resolution":        f"{width}x{height}",
            "width":             width,
            "height":            height,
            "resolution_label":  self._resolution_label(height),
            "aspect_ratio":      self._aspect_ratio(width, height),
            "fps":               round(fps, 2),
            "fps_label":         self._fps_label(fps),
            "total_frames":      frames,
            "bitrate_kbps":      round(bitrate, 2),
            "bitrate_label":     self._bitrate_label(bitrate, height),
            "codec":             self._get_codec(video_path),
            "created":           datetime.fromtimestamp(
                                     os.path.getctime(video_path)
                                 ).strftime("%Y-%m-%d %H:%M:%S"),
        }

    # ── helpers ────────────────────────────────────────────────────────────

    def _format_duration(self, seconds: float) -> str:
        m, s = divmod(int(seconds), 60)
        h, m = divmod(m, 60)
        return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"

    def _resolution_label(self, height: int) -> str:
        if height >= 2160: return "4K / UHD"
        if height >= 1440: return "2K / QHD"
        if height >= 1080: return "Full HD"
        if height >= 720:  return "HD"
        return "SD"

    def _aspect_ratio(self, w: int, h: int) -> str:
        g = int(np.gcd(w, h))
        return f"{w//g}:{h//g}" if g else f"{w}:{h}"

    def _fps_label(self, fps: float) -> str:
        if fps >= 60:  return "High (60fps+)"
        if fps >= 30:  return "Standard (30fps)"
        if fps >= 24:  return "Cinematic (24fps)"
        return "Low (<24fps)"

    def _bitrate_label(self, kbps: float, height: int) -> str:
        thresholds = {2160: 35000, 1080: 8000, 720: 4000}
        needed = next((v for k, v in thresholds.items() if height >= k), 2000)
        return "Good" if kbps > needed else "Low"

    def _get_codec(self, video_path: str) -> str:
        """Try ffprobe first, fall back to OpenCV."""
        import subprocess, json
        try:
            cmd = [
                "ffprobe", "-v", "error",
                "-select_streams", "v:0",
                "-show_entries", "stream=codec_name",
                "-of", "json", video_path
            ]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            data = json.loads(r.stdout)
            return data["streams"][0].get("codec_name", "unknown").upper()
        except Exception:
            cap = cv2.VideoCapture(video_path)
            fourcc = int(cap.get(cv2.CAP_PROP_FOURCC))
            cap.release()
            return "".join([chr((fourcc >> 8 * i) & 0xFF) for i in range(4)]).strip() or "Unknown"
