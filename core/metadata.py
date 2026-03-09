"""
core/metadata.py
Responsible for extracting video file metadata using OpenCV.
Author: Team - Video Pipeline Module
"""

import os
import cv2
import numpy as np
from datetime import datetime
from typing import Dict


class MetadataExtractor:
    """Extracts technical metadata from a video file."""

    def extract(self, video_path: str) -> Dict:
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video file: {video_path}")

        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = total_frames / fps if fps > 0 else 0

        fourcc_int = int(cap.get(cv2.CAP_PROP_FOURCC))
        codec = "".join([chr((fourcc_int >> 8 * i) & 0xFF) for i in range(4)]).strip()

        file_size = os.path.getsize(video_path)
        bitrate_kbps = (file_size * 8) / (duration * 1000) if duration > 0 else 0
        creation_time = datetime.fromtimestamp(os.path.getctime(video_path))

        cap.release()

        return {
            "filename": os.path.basename(video_path),
            "file_path": video_path,
            "file_size_mb": round(file_size / (1024 * 1024), 2),
            "duration_seconds": round(duration, 2),
            "resolution": f"{width}x{height}",
            "width": width,
            "height": height,
            "resolution_quality": self._rate_resolution(width, height),
            "aspect_ratio": self._aspect_ratio(width, height),
            "fps": round(fps, 2),
            "fps_category": self._rate_fps(fps),
            "total_frames": total_frames,
            "codec": codec or "Unknown",
            "bitrate_kbps": round(bitrate_kbps, 2),
            "bitrate_quality": self._rate_bitrate(bitrate_kbps, height),
            "created": creation_time.strftime("%Y-%m-%d %H:%M:%S"),
        }

    # ── helpers ──────────────────────────────────────────────────────────────

    def _rate_resolution(self, w: int, h: int) -> str:
        if h >= 2160: return "4K/UHD (Excellent)"
        if h >= 1440: return "2K/QHD (Very Good)"
        if h >= 1080: return "Full HD (Good)"
        if h >= 720:  return "HD (Average)"
        return "SD (Low)"

    def _aspect_ratio(self, w: int, h: int) -> str:
        gcd = int(np.gcd(w, h))
        return f"{w // gcd}:{h // gcd}" if gcd else f"{w}:{h}"

    def _rate_fps(self, fps: float) -> str:
        if fps >= 60: return "High (60fps+)"
        if fps >= 30: return "Standard (30fps)"
        if fps >= 24: return "Cinematic (24fps)"
        return "Low (choppy)"

    def _rate_bitrate(self, kbps: float, height: int) -> str:
        thresholds = {2160: 35000, 1080: 8000, 720: 4000}
        for h, t in thresholds.items():
            if height >= h:
                return "Good" if kbps > t else "Low"
        return "Good" if kbps > 2000 else "Low"
