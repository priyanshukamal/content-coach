"""
utils/dependency_checker.py
-----------------------------
Checks for required packages and installs them if missing.
Optional packages are reported but not force-installed.
"""

import sys
import subprocess


REQUIRED = [
    ("cv2",    "opencv-python"),
    ("numpy",  "numpy"),
]

OPTIONAL = [
    ("google.generativeai", "google-generativeai", "AI recommendations"),
    ("requests",            "requests",             "AI recommendations (fallback)"),
    ("moviepy.editor",      "moviepy",              "Audio detection fallback"),
]


def check_and_install():
    print("\n  Checking dependencies...")
    missing_required = []

    for module, package in REQUIRED:
        try:
            __import__(module)
            print(f"    ✓ {package}")
        except ImportError:
            missing_required.append((module, package))

    if missing_required:
        print("\n  Installing missing required packages...")
        for _, package in missing_required:
            subprocess.check_call([sys.executable, "-m", "pip", "install", package, "-q"])
            print(f"    ✓ {package} installed")

    print("\n  Optional packages:")
    for module, package, purpose in OPTIONAL:
        try:
            __import__(module)
            print(f"    ✓ {package}")
        except ImportError:
            print(f"    ✗ {package} — not installed ({purpose} unavailable)")

    print()
