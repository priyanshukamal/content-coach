<<<<<<< HEAD
# ContentCoach v2.0

**Video Analysis & Improvement Suite**

A desktop tool that analyses video files and provides detailed technical, visual, audio, and pacing reports with actionable improvement recommendations.

---

## Project Structure

```
ContentCoach/
│
├── main.py                          # Entry point (GUI or CLI)
│
├── core/
│   └── analyzer.py                  # Pipeline orchestrator
│
├── analysis/
│   ├── metadata_extractor.py        # Resolution, FPS, codec, bitrate
│   ├── visual_analyzer.py           # Brightness, contrast, sharpness, colour
│   ├── audio_analyzer.py            # Audio track detection & quality
│   ├── scene_detector.py            # ✨ NEW: Scene cuts & pacing analysis
│   └── recommendation_engine.py    # Improvement recommendations (+ optional AI)
│
├── utils/
│   ├── scorer.py                    # Weighted overall quality score
│   ├── reporter.py                  # Text & JSON report generation
│   └── dependency_checker.py       # Auto-installs required packages
│
└── ui/
    └── app.py                       # Tkinter GUI (dark theme, charts, sparklines)
```

---

## Features

| Feature | Description |
|---|---|
| Metadata Extraction | Resolution, FPS, codec, bitrate, aspect ratio, duration |
| Visual Quality | Brightness, contrast, sharpness, saturation, noise, colour balance |
| Sparkline Charts | Per-frame brightness & sharpness trends |
| **Scene Detection** ✨ | Cut detection, shots-per-minute, pacing label, cut timeline |
| Audio Analysis | Presence, sample rate, channels, quality label |
| Overall Score | Weighted 0–100 composite across all dimensions |
| Recommendations | Priority-ranked, categorised improvement suggestions |
| AI Suggestions | Optional via Google Gemini or HuggingFace Inference API |
| Export | .txt report or .json data export |
| CLI Mode | `python main.py --cli video.mp4 [--json]` |

---

## Installation

```bash
pip install opencv-python numpy
```

Optional (for AI-powered suggestions):
```bash
pip install google-generativeai requests moviepy
```

---

## Usage

### GUI
```bash
python main.py
```

### CLI
```bash
python main.py --cli my_video.mp4
python main.py --cli my_video.mp4 --json
```

---

## Requirements

- Python 3.9+
- OpenCV (`opencv-python`)
- NumPy
- Tkinter (bundled with Python on Windows/macOS; `sudo apt install python3-tk` on Linux)
- ffprobe (optional but recommended — improves audio/codec detection)

---

## Module Responsibilities

| Module | Owner | Notes |
|---|---|---|
| `core/analyzer.py` | — | Orchestration only, no analysis logic |
| `analysis/metadata_extractor.py` | — | OpenCV + ffprobe |
| `analysis/visual_analyzer.py` | — | Frame sampling, LAB/HSV metrics |
| `analysis/audio_analyzer.py` | — | ffprobe → moviepy → heuristic fallback |
| `analysis/scene_detector.py` | — | Histogram-diff cut detection |
| `analysis/recommendation_engine.py` | — | Rule-based + optional LLM |
| `utils/scorer.py` | — | Configurable weighted scoring |
| `utils/reporter.py` | — | CLI output & file exports |
| `ui/app.py` | — | Full GUI, dark theme |
=======
# ContentCOACH
Analyze any video file in seconds. Get quality scores, detect scene cuts, identify visual issues, and receive improvement recommendations — all from a clean desktop interface
>>>>>>> 70187897a131a06ccfc8b9e5de2822d8faad4ec6
