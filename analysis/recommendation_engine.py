"""
analysis/recommendation_engine.py
-----------------------------------
Generates structured improvement recommendations from analysis results.
Optionally enriches with AI suggestions via Google Gemini or HuggingFace.

Recommendation categories:
  priority    — highest-impact items (shown first)
  technical   — resolution, fps, bitrate, codec
  visual      — brightness, contrast, sharpness
  audio       — track presence, quality, issues
  pacing      — scene rhythm, cuts-per-minute
  delivery    — evergreen best-practice tips
  ai_enhanced — LLM-generated suggestions (optional)
"""

from typing import Dict, List


class RecommendationEngine:

    def generate(
        self,
        metadata: Dict,
        visual: Dict,
        audio: Dict,
        scenes: Dict,
        overall_score: float,
    ) -> Dict:

        recs: Dict[str, List[str]] = {
            "priority":  [],
            "technical": [],
            "visual":    [],
            "audio":     [],
            "pacing":    [],
            "delivery":  self._evergreen_tips(),
        }

        self._add_technical_recs(recs, metadata)
        self._add_visual_recs(recs, visual)
        self._add_audio_recs(recs, audio)
        self._add_pacing_recs(recs, scenes, metadata)
        self._add_duration_recs(recs, metadata)
        self._rank_priorities(recs, overall_score)

        # Optional AI enrichment
        ai = self._ai_suggestions(metadata, visual, audio, overall_score)
        if ai:
            recs["ai_enhanced"] = ai

        return recs

    # ── category builders ─────────────────────────────────────────────────

    def _add_technical_recs(self, recs, meta):
        if "SD" in meta.get("resolution_label", ""):
            recs["technical"].append(
                f"Upgrade from {meta['resolution']} to at least 1920×1080 (Full HD)"
            )
            recs["priority"].append("🔴 High — Resolution below HD")

        if meta.get("fps", 30) < 24:
            recs["technical"].append(
                f"Increase frame rate from {meta['fps']} fps to 24 fps minimum"
            )
            recs["priority"].append("🔴 High — Frame rate too low")

        if "Low" in meta.get("bitrate_label", ""):
            recs["technical"].append(
                f"Raise bitrate (current: {meta.get('bitrate_kbps')} kbps) to reduce compression artefacts"
            )

        codec = meta.get("codec", "")
        if codec and codec.upper() not in ("H264", "H265", "AVC", "HEVC", "AV1"):
            recs["technical"].append(
                f"Re-encode from {codec} to H.264/H.265 for broader device support"
            )

    def _add_visual_recs(self, recs, visual):
        issues = visual.get("detected_issues", [])
        for issue in issues:
            recs["visual"].append(f"Fix: {issue}")
            if "dark" in issue.lower() or "overexposed" in issue.lower():
                recs["priority"].append("🟡 Medium — Exposure problem")

        if visual.get("contrast_label") == "Low":
            recs["visual"].append("Increase contrast in post — consider an S-curve or curves adjustment")

        if visual.get("sharpness_label") in ("Blurry", "Acceptable"):
            recs["visual"].append("Apply sharpening (unsharp mask: amount 0.5–1.0, radius 1 px)")

        if visual.get("saturation_score", 50) < 30:
            recs["visual"].append("Boost colour saturation — footage appears flat or grey")

    def _add_audio_recs(self, recs, audio):
        if not audio.get("has_audio"):
            recs["audio"].append("Add an audio track — videos without audio get significantly less engagement")
            recs["priority"].append("🔴 High — No audio detected")
            return

        for issue in audio.get("audio_issues", []):
            recs["audio"].append(issue)

        if audio.get("audio_label") in ("Low", "Acceptable"):
            recs["audio"].append("Re-export audio at 44.1 kHz stereo for optimal compatibility")

    def _add_pacing_recs(self, recs, scenes, meta):
        label = scenes.get("pacing_label", "")
        cpm   = scenes.get("cuts_per_minute", 0)

        if label == "Static / Single Shot" and meta.get("duration_seconds", 0) > 60:
            recs["pacing"].append("No scene cuts detected in a long video — add B-roll or cutaways to maintain viewer attention")
            recs["priority"].append("🟡 Medium — Static / no cuts")

        elif label == "Very Fast":
            recs["pacing"].append(
                f"Very high cut rate ({cpm}/min) — consider slowing pacing to let key moments breathe"
            )

        avg_scene = scenes.get("avg_scene_length_s", 0)
        if 0 < avg_scene < 2:
            recs["pacing"].append("Average shot length under 2 s — may feel hectic; try holding shots longer")

    def _add_duration_recs(self, recs, meta):
        dur = meta.get("duration_seconds", 0)
        if dur > 600:
            mins = round(dur / 60, 1)
            recs["pacing"].append(
                f"Video is {mins} min — consider splitting into shorter segments for better retention"
            )
        elif 0 < dur < 15:
            recs["pacing"].append("Video under 15 s — extend to ≥30 s for meaningful content delivery")

    def _rank_priorities(self, recs, score):
        if not recs["priority"]:
            if score >= 80:
                recs["priority"].append("🟢 Low — Only minor polish needed")
            elif score >= 60:
                recs["priority"].append("🟡 Medium — Several improvements recommended")
            else:
                recs["priority"].append("🔴 High — Significant quality improvements needed")

    # ── evergreen tips ────────────────────────────────────────────────────

    def _evergreen_tips(self) -> List[str]:
        return [
            "Add captions/subtitles — improves accessibility and watch-time",
            "Design an engaging custom thumbnail (avoid auto-generated stills)",
            "Open with a hook in the first 3–5 seconds",
            "Include a clear call-to-action at the end",
            "Export as MP4 / H.264 for maximum platform compatibility",
        ]

    # ── AI suggestions ────────────────────────────────────────────────────

    def _ai_suggestions(self, meta, visual, audio, score) -> List[str]:
        prompt = (
            "You are a professional video editor. "
            "Based on these metrics, give 3 concise, actionable improvement tips:\n"
            f"Resolution: {meta.get('resolution')} ({meta.get('resolution_label')})\n"
            f"FPS: {meta.get('fps')} — {meta.get('fps_label')}\n"
            f"Brightness: {visual.get('brightness_score')} ({visual.get('brightness_label')})\n"
            f"Sharpness: {visual.get('sharpness_score')} ({visual.get('sharpness_label')})\n"
            f"Has audio: {audio.get('has_audio')}\n"
            f"Overall score: {score}/100\n\n"
            "Reply with 3 bullet points only. No preamble."
        )

        # Try Gemini
        try:
            import google.generativeai as genai
            model = genai.GenerativeModel("gemini-pro")
            response = model.generate_content(prompt)
            lines = [l.strip().lstrip("•-* ") for l in response.text.splitlines() if l.strip()]
            return lines[:3]
        except Exception:
            pass

        # Try HuggingFace (free inference API, no key needed for small models)
        try:
            import requests
            r = requests.post(
                "https://api-inference.huggingface.co/models/mistralai/Mistral-7B-Instruct-v0.1",
                json={"inputs": prompt, "parameters": {"max_new_tokens": 200}},
                timeout=10,
            )
            if r.status_code == 200:
                data = r.json()
                if isinstance(data, list):
                    text = data[0].get("generated_text", "")
                    # strip the prompt echo
                    if prompt in text:
                        text = text[len(prompt):]
                    lines = [l.strip().lstrip("•-* ") for l in text.splitlines() if l.strip()]
                    return [l for l in lines if len(l) > 15][:3]
        except Exception:
            pass

        return []
