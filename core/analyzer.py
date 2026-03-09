"""
core/analyzer.py
----------------
Main orchestrator for video analysis.
Coordinates metadata extraction, visual analysis, audio analysis,
and recommendation generation.

Responsibility: Pipeline coordination only — delegates to specialist modules.
"""

import os
import queue
from datetime import datetime
from typing import Dict

from analysis.metadata_extractor import MetadataExtractor
from analysis.visual_analyzer import VisualAnalyzer
from analysis.audio_analyzer import AudioAnalyzer
from analysis.recommendation_engine import RecommendationEngine
from analysis.scene_detector import SceneDetector
from utils.scorer import OverallScorer


class VideoAnalyzer:
    """
    Central analysis orchestrator.
    Runs all sub-analyzers and combines results into a unified report.
    """

    def __init__(self):
        self.progress_queue = queue.Queue()
        self.analysis_results: Dict = {}

        # Initialize all sub-analyzers
        self._metadata = MetadataExtractor()
        self._visual = VisualAnalyzer()
        self._audio = AudioAnalyzer()
        self._scenes = SceneDetector()
        self._recommender = RecommendationEngine()
        self._scorer = OverallScorer()

    def analyze_video(self, video_path: str) -> Dict:
        """
        Full pipeline: extract → analyze → score → recommend.

        Args:
            video_path: Absolute or relative path to the video file.

        Returns:
            Dict containing all analysis results and recommendations.
        """
        if not os.path.exists(video_path):
            return {"error": f"File not found: {video_path}"}

        try:
            self._emit("Extracting metadata...", 10)
            metadata = self._metadata.extract(video_path)

            self._emit("Analyzing visual quality...", 30)
            visual = self._visual.analyze(video_path)

            self._emit("Detecting scenes...", 50)
            scenes = self._scenes.detect(video_path)

            self._emit("Analyzing audio...", 65)
            audio = self._audio.analyze(video_path)

            self._emit("Scoring quality...", 80)
            overall_score = self._scorer.calculate(metadata, visual, audio)

            self._emit("Generating recommendations...", 90)
            recommendations = self._recommender.generate(
                metadata, visual, audio, scenes, overall_score
            )

            result = {
                **metadata,
                "visual_quality": visual,
                "audio_quality": audio,
                "scene_analysis": scenes,
                "overall_score": overall_score,
                "recommendations": recommendations,
                "analyzed_at": datetime.now().isoformat(),
            }

            self.analysis_results = result
            self._emit("Analysis complete!", 100)
            return result

        except Exception as e:
            return {"error": str(e)}

    def _emit(self, message: str, progress: int):
        """Push progress update to the GUI queue."""
        self.progress_queue.put((message, progress))
        print(f"  [{progress:3d}%] {message}")
