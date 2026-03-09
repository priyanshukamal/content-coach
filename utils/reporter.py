"""
utils/reporter.py
------------------
Generates formatted text and JSON reports from analysis results.
Used by both CLI output and the GUI's export feature.
"""

import json
from datetime import datetime
from typing import Dict


def generate_text_report(result: Dict) -> str:
    """Return a human-readable text report."""
    if "error" in result:
        return f"\n[ERROR] {result['error']}\n"

    sep = "=" * 68
    thin = "-" * 68

    recs = result.get("recommendations", {})
    visual = result.get("visual_quality", {})
    audio  = result.get("audio_quality", {})
    scenes = result.get("scene_analysis", {})

    lines = [
        "",
        sep,
        "          CONTENTCOACH — VIDEO ANALYSIS REPORT",
        sep,
        f"  File    : {result.get('filename')}",
        f"  Size    : {result.get('file_size_mb')} MB",
        f"  Analyzed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        sep,
        "",
        "  TECHNICAL METADATA",
        thin,
        f"  Duration   : {result.get('duration_formatted')} ({result.get('duration_seconds')}s)",
        f"  Resolution : {result.get('resolution')} — {result.get('resolution_label')}",
        f"  Aspect     : {result.get('aspect_ratio')}",
        f"  FPS        : {result.get('fps')} — {result.get('fps_label')}",
        f"  Bitrate    : {result.get('bitrate_kbps')} kbps — {result.get('bitrate_label')}",
        f"  Codec      : {result.get('codec')}",
        f"  Frames     : {result.get('total_frames')}",
        "",
        "  VISUAL QUALITY",
        thin,
        f"  Score      : {visual.get('visual_quality_score')}/100",
        f"  Brightness : {visual.get('brightness_score')} — {visual.get('brightness_label')}",
        f"  Contrast   : {visual.get('contrast_score')} — {visual.get('contrast_label')}",
        f"  Sharpness  : {visual.get('sharpness_score')} — {visual.get('sharpness_label')}",
        f"  Saturation : {visual.get('saturation_score')}",
    ]

    issues = visual.get("detected_issues", [])
    if issues:
        lines.append("  Issues:")
        for i in issues:
            lines.append(f"    • {i}")

    lines += [
        "",
        "  AUDIO",
        thin,
        f"  Present    : {'Yes' if audio.get('has_audio') else 'No'}",
        f"  Quality    : {audio.get('audio_label', 'N/A')}",
        f"  Sample Rate: {audio.get('sample_rate', 'N/A')} Hz",
        f"  Channels   : {audio.get('channels', 'N/A')}",
        "",
        "  SCENE / PACING",
        thin,
        f"  Scenes     : {scenes.get('scene_count')}",
        f"  Cuts/min   : {scenes.get('cuts_per_minute')}",
        f"  Avg Shot   : {scenes.get('avg_scene_length_s')} s",
        f"  Pacing     : {scenes.get('pacing_label')}",
        "",
        sep,
        f"  OVERALL SCORE: {result.get('overall_score')}/100",
        sep,
        "",
        "  RECOMMENDATIONS",
        thin,
    ]

    for category, label in [
        ("priority",  "Priority"),
        ("technical", "Technical"),
        ("visual",    "Visual"),
        ("audio",     "Audio"),
        ("pacing",    "Pacing"),
        ("delivery",  "Best Practices"),
        ("ai_enhanced", "AI Suggestions"),
    ]:
        items = recs.get(category, [])
        if items:
            lines.append(f"\n  {label.upper()}:")
            for item in items:
                lines.append(f"    • {item}")

    lines += ["", sep, ""]
    return "\n".join(lines)


def generate_json_report(result: Dict) -> str:
    """Return a JSON-serialisable string of the full result."""
    return json.dumps(result, indent=2, default=str)
