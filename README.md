# 🎬 ContentCoach

![Python](https://img.shields.io/badge/Python-3.9+-blue)
![Status](https://img.shields.io/badge/Status-Active-success)
![Platform](https://img.shields.io/badge/Platform-Desktop-lightgrey)

**ContentCoach** is a powerful desktop tool that analyzes video files and generates detailed reports on video quality, audio characteristics, scene transitions, and pacing.

It helps **content creators, video editors, and developers** quickly identify technical issues and improve video quality with actionable recommendations.

---

# 🚀 Features

| Feature                 | Description                                                                      |
| ----------------------- | -------------------------------------------------------------------------------- |
| Metadata Extraction     | Detects resolution, FPS, codec, bitrate, aspect ratio, and duration              |
| Visual Quality Analysis | Evaluates brightness, contrast, sharpness, saturation, noise, and colour balance |
| Scene Detection         | Detects scene cuts and calculates pacing metrics                                 |
| Audio Analysis          | Detects audio presence, sample rate, channels, and quality                       |
| Sparkline Charts        | Displays per-frame brightness and sharpness trends                               |
| Overall Quality Score   | Generates weighted quality score from 0–100                                      |
| Smart Recommendations   | Suggests improvements for video quality                                          |
| AI Suggestions          | Optional AI-powered insights                                                     |
| Export Reports          | Export results as `.txt` or `.json`                                              |
| CLI Mode                | Command line video analysis                                                      |

---

# 📸 Screenshots

### Main Dashboard

![Dashboard](screenshots/dashboard.png)

### Video Analysis Report

![Report](screenshots/report.png)

### Visual Metrics

![Visual Metrics](screenshots/visual_metrics.png)

### Recommendation Panel

![Recommendations](screenshots/recommendation.png)

---

# 📂 Project Structure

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
│   ├── scene_detector.py            # Scene cuts & pacing analysis
│   └── recommendation_engine.py     # Improvement suggestions
│
├── utils/
│   ├── scorer.py                    # Weighted quality score
│   ├── reporter.py                  # Report generation
│   └── dependency_checker.py        # Auto dependency installer
│
├── ui/
│   └── app.py                       # Tkinter GUI
│
└── screenshots/                     # Project screenshots
```

---

# 🛠 Tech Stack

* Python
* OpenCV
* NumPy
* Tkinter
* MoviePy
* ffprobe
* Google Gemini API (optional AI suggestions)

---

# ⚙️ Installation

Clone the repository:

```
git clone https://github.com/yourusername/contentcoach.git
cd contentcoach
```

Install required packages:

```
pip install opencv-python numpy
```

Optional dependencies (for AI suggestions):

```
pip install google-generativeai requests moviepy
```

---

# ▶️ Usage

### Run GUI Application

```
python main.py
```

### Run CLI Mode

Analyze video using command line:

```
python main.py --cli video.mp4
```

Export results as JSON:

```
python main.py --cli video.mp4 --json
```

---

# 📋 Requirements

* Python 3.9+
* OpenCV (`opencv-python`)
* NumPy
* Tkinter (included with Python on Windows/macOS)
* ffprobe (recommended)

Linux users may need:

```
sudo apt install python3-tk
```

---

# 🎯 Use Cases

* Video creators improving YouTube videos
* Social media creators optimizing pacing
* Video editors analyzing scene transitions
* Educators reviewing recorded lectures
* Developers building video quality pipelines

---

# 🔮 Future Improvements

* Web version using React + FastAPI
* Cloud-based video processing
* AI editing suggestions
* Thumbnail quality detection
* Real-time video stream analysis

---

# 👨‍💻 Authors

| Name | Role |
|------|------|
| **Priyanshu Kamal** | Full Stack Developer |
| **Raj Katiyar** | Backend Developer |
| **Rajveer Singh Negi** | AI/ML Engineer |
| **Priya Kumari** | UI/UX Designer & Frontend Developer |

**Team:** BCA Students | Passionate about AI, Video Processing, and Full Stack Development

---


# ⭐ Support

If you find this project useful, consider **starring the repository** ⭐ to support development.
