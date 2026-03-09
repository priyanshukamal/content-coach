"""
ui/app.py
----------
ContentCoach GUI — built with tkinter + ttk.
Redesigned v2.0: tabbed results, sparkline canvas charts,
score dial, scene timeline, and one-click export.
"""

import os
import json
import threading
import queue
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from datetime import datetime
from typing import Dict, Optional

from core.analyzer import VideoAnalyzer
from utils.reporter import generate_text_report, generate_json_report


# ── Colour palette ─────────────────────────────────────────────────────────────
BG_DARK   = "#0f1117"
BG_PANEL  = "#1a1d27"
BG_CARD   = "#232736"
BG_HOVER  = "#2d3145"
ACCENT    = "#6c63ff"
ACCENT2   = "#00d4aa"
WARN      = "#f6a623"
DANGER    = "#e74c3c"
SUCCESS   = "#2ecc71"
TEXT_HI   = "#ffffff"
TEXT_MID  = "#c0c4d6"
TEXT_LOW  = "#70748c"
BORDER    = "#2e3150"

FONT_HEAD = ("Segoe UI", 20, "bold")
FONT_SUBH = ("Segoe UI", 13, "bold")
FONT_BODY = ("Segoe UI", 10)
FONT_MONO = ("Consolas",  10)
FONT_TINY = ("Segoe UI",  9)


# ── helpers ────────────────────────────────────────────────────────────────────

def score_colour(score: float) -> str:
    if score >= 75: return SUCCESS
    if score >= 50: return WARN
    return DANGER


def label_badge(parent, text: str, colour: str) -> tk.Label:
    return tk.Label(
        parent, text=text,
        bg=colour, fg=TEXT_HI,
        font=("Segoe UI", 9, "bold"),
        padx=8, pady=2,
        relief="flat"
    )


# ── Sparkline widget ───────────────────────────────────────────────────────────

class Sparkline(tk.Canvas):
    """Mini line chart for per-frame metric series."""

    def __init__(self, parent, values=None, colour=ACCENT, **kwargs):
        kwargs.setdefault("width",  200)
        kwargs.setdefault("height", 40)
        kwargs.setdefault("bg",     BG_CARD)
        kwargs.setdefault("highlightthickness", 0)
        super().__init__(parent, **kwargs)
        if values:
            self.draw(values, colour)

    def draw(self, values, colour=ACCENT):
        self.delete("all")
        if not values or len(values) < 2:
            return
        w = int(self["width"])
        h = int(self["height"])
        mn, mx = min(values), max(values)
        span = mx - mn or 1

        def px(i):
            return int(i / (len(values) - 1) * w)
        def py(v):
            return h - 4 - int((v - mn) / span * (h - 8))

        pts = []
        for i, v in enumerate(values):
            pts += [px(i), py(v)]

        self.create_line(*pts, fill=colour, width=2, smooth=True)
        # fill area under line
        poly = [pts[0], h] + pts + [pts[-2], h]
        self.create_polygon(*poly, fill=colour, stipple="gray25", outline="")


# ── Score dial ────────────────────────────────────────────────────────────────

class ScoreDial(tk.Canvas):
    def __init__(self, parent, score: float = 0, **kwargs):
        kwargs.setdefault("width",  130)
        kwargs.setdefault("height", 130)
        kwargs.setdefault("bg",     BG_PANEL)
        kwargs.setdefault("highlightthickness", 0)
        super().__init__(parent, **kwargs)
        self.draw(score)

    def draw(self, score: float):
        self.delete("all")
        w, h = int(self["width"]), int(self["height"])
        cx, cy, r = w // 2, h // 2, min(w, h) // 2 - 12

        colour = score_colour(score)

        # Background arc
        self.create_arc(
            cx - r, cy - r, cx + r, cy + r,
            start=-210, extent=240,
            style="arc", outline=BG_CARD, width=12
        )
        # Value arc
        extent = int(240 * score / 100)
        self.create_arc(
            cx - r, cy - r, cx + r, cy + r,
            start=-210, extent=extent,
            style="arc", outline=colour, width=12
        )
        # Score text
        self.create_text(
            cx, cy - 5,
            text=f"{int(score)}",
            fill=colour,
            font=("Segoe UI", 22, "bold")
        )
        self.create_text(
            cx, cy + 18,
            text="/ 100",
            fill=TEXT_LOW,
            font=("Segoe UI", 9)
        )


# ── Main application ──────────────────────────────────────────────────────────

class ContentCoachApp:

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("ContentCoach v2.0")
        self.root.geometry("1100x740")
        self.root.minsize(900, 640)
        self.root.configure(bg=BG_DARK)

        self.analyzer   = VideoAnalyzer()
        self.video_path = ""
        self.is_busy    = False
        self.results: Optional[Dict] = None

        self._apply_theme()
        self._build_ui()

    # ── ttk theme ──────────────────────────────────────────────────────────

    def _apply_theme(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except Exception:
            pass

        style.configure("TNotebook",            background=BG_DARK,  borderwidth=0)
        style.configure("TNotebook.Tab",        background=BG_PANEL, foreground=TEXT_MID,
                        padding=[14, 6],        font=FONT_BODY)
        style.map("TNotebook.Tab",
                  background=[("selected", BG_CARD)],
                  foreground=[("selected", TEXT_HI)])
        style.configure("TProgressbar",         background=ACCENT,   troughcolor=BG_CARD,
                        bordercolor=BG_CARD,    lightcolor=ACCENT,   darkcolor=ACCENT)
        style.configure("Vertical.TScrollbar",  background=BG_PANEL, troughcolor=BG_DARK,
                        arrowcolor=TEXT_LOW,    bordercolor=BG_DARK)

    # ── layout ─────────────────────────────────────────────────────────────

    def _build_ui(self):
        # ── top bar
        topbar = tk.Frame(self.root, bg="#0b0d14", height=58)
        topbar.pack(fill="x")
        topbar.pack_propagate(False)

        tk.Label(topbar, text="◉ ContentCoach", font=("Segoe UI", 16, "bold"),
                 fg=ACCENT, bg="#0b0d14").pack(side="left", padx=20, pady=12)
        tk.Label(topbar, text="v2.0  •  Video Analysis Suite",
                 font=FONT_TINY, fg=TEXT_LOW, bg="#0b0d14").pack(side="left", pady=12)

        # ── body
        body = tk.Frame(self.root, bg=BG_DARK)
        body.pack(fill="both", expand=True, padx=16, pady=(10, 0))

        self._build_sidebar(body)
        self._build_results_panel(body)

        # ── status bar
        self.status_var = tk.StringVar(value="Ready — select a video to begin")
        sb = tk.Label(self.root, textvariable=self.status_var,
                      bg="#0b0d14", fg=TEXT_LOW, font=FONT_TINY,
                      anchor="w", padx=12, pady=5)
        sb.pack(fill="x", side="bottom")

    def _build_sidebar(self, parent):
        sidebar = tk.Frame(parent, bg=BG_PANEL, width=260)
        sidebar.pack(side="left", fill="y", padx=(0, 12), pady=(0, 10))
        sidebar.pack_propagate(False)

        # Upload card
        card = tk.Frame(sidebar, bg=BG_CARD, padx=18, pady=18)
        card.pack(fill="x", padx=12, pady=(14, 8))

        tk.Label(card, text="VIDEO FILE", font=("Segoe UI", 9, "bold"),
                 fg=TEXT_LOW, bg=BG_CARD).pack(anchor="w")

        self.select_btn = tk.Button(
            card, text="  📁  Choose File",
            command=self._select_file,
            bg=ACCENT, fg=TEXT_HI,
            font=("Segoe UI", 11, "bold"),
            relief="flat", bd=0,
            padx=14, pady=10,
            cursor="hand2", activebackground=BG_HOVER,
            activeforeground=TEXT_HI
        )
        self.select_btn.pack(fill="x", pady=(10, 0))

        self.file_lbl = tk.Label(
            card, text="No file selected",
            font=FONT_TINY, fg=TEXT_LOW, bg=BG_CARD,
            wraplength=200, justify="left"
        )
        self.file_lbl.pack(anchor="w", pady=(8, 0))

        # Analyse button
        self.analyse_btn = tk.Button(
            sidebar, text="▶  Analyse Video",
            command=self._start_analysis,
            bg=ACCENT2, fg="#0f1117",
            font=("Segoe UI", 12, "bold"),
            relief="flat", bd=0,
            padx=14, pady=12,
            cursor="hand2",
            state="disabled",
            activebackground="#00b896",
            activeforeground="#0f1117"
        )
        self.analyse_btn.pack(fill="x", padx=12, pady=4)

        # Progress
        prog_frame = tk.Frame(sidebar, bg=BG_PANEL, padx=12)
        prog_frame.pack(fill="x", pady=(4, 0))

        self.prog_var = tk.DoubleVar()
        self.prog_bar = ttk.Progressbar(prog_frame, variable=self.prog_var, maximum=100)
        self.prog_bar.pack(fill="x", pady=(0, 4))

        self.prog_lbl = tk.Label(prog_frame, text="", font=FONT_TINY,
                                 fg=TEXT_LOW, bg=BG_PANEL)
        self.prog_lbl.pack(anchor="w")

        # Score dial (hidden until results)
        self.dial_frame = tk.Frame(sidebar, bg=BG_PANEL)
        self.dial_frame.pack(pady=12)

        self.dial_lbl = tk.Label(self.dial_frame, text="Overall Score",
                                  font=("Segoe UI", 10, "bold"),
                                  fg=TEXT_MID, bg=BG_PANEL)

        self.dial = ScoreDial(self.dial_frame, score=0)

        # Export buttons (hidden until done)
        self.export_frame = tk.Frame(sidebar, bg=BG_PANEL, padx=12)
        self.export_frame.pack(fill="x", pady=4)

        self.export_txt_btn = tk.Button(
            self.export_frame, text="📄  Export Report (.txt)",
            command=lambda: self._export("txt"),
            bg=BG_CARD, fg=TEXT_MID,
            font=FONT_TINY, relief="flat", bd=0,
            padx=10, pady=8, cursor="hand2",
            state="disabled"
        )
        self.export_txt_btn.pack(fill="x", pady=2)

        self.export_json_btn = tk.Button(
            self.export_frame, text="{ }  Export Data (.json)",
            command=lambda: self._export("json"),
            bg=BG_CARD, fg=TEXT_MID,
            font=FONT_TINY, relief="flat", bd=0,
            padx=10, pady=8, cursor="hand2",
            state="disabled"
        )
        self.export_json_btn.pack(fill="x", pady=2)

    def _build_results_panel(self, parent):
        right = tk.Frame(parent, bg=BG_DARK)
        right.pack(side="right", fill="both", expand=True)

        self.notebook = ttk.Notebook(right)
        self.notebook.pack(fill="both", expand=True, pady=(0, 10))

        self._tab_summary    = self._make_tab("📊  Summary")
        self._tab_technical  = self._make_tab("⚙️  Technical")
        self._tab_visual     = self._make_tab("🎨  Visual")
        self._tab_audio      = self._make_tab("🔊  Audio & Scenes")
        self._tab_recs       = self._make_tab("💡  Recommendations")

        self._build_placeholder()

    def _make_tab(self, title: str) -> tk.Frame:
        frame = tk.Frame(self.notebook, bg=BG_DARK)
        self.notebook.add(frame, text=title)
        return frame

    def _build_placeholder(self):
        for tab in [self._tab_summary, self._tab_technical,
                    self._tab_visual, self._tab_audio, self._tab_recs]:
            for w in tab.winfo_children():
                w.destroy()
            tk.Label(tab, text="Select a video and click Analyse to begin.",
                     fg=TEXT_LOW, bg=BG_DARK, font=("Segoe UI", 12)).pack(
                         expand=True)

    # ── file selection ──────────────────────────────────────────────────────

    def _select_file(self):
        path = filedialog.askopenfilename(
            title="Select Video File",
            filetypes=[
                ("Video files", "*.mp4 *.avi *.mov *.mkv *.webm *.flv *.wmv *.m4v"),
                ("All files", "*.*"),
            ]
        )
        if path:
            self.video_path = path
            name = os.path.basename(path)
            size = os.path.getsize(path) / (1024 * 1024)
            self.file_lbl.config(
                text=f"{name}\n{size:.1f} MB",
                fg=ACCENT2
            )
            self.analyse_btn.config(state="normal")
            self._status(f"Loaded: {name}")

    # ── analysis ────────────────────────────────────────────────────────────

    def _start_analysis(self):
        if not self.video_path or self.is_busy:
            return

        self.is_busy = True
        self.analyse_btn.config(state="disabled", text="⏳  Analysing…")
        self.prog_var.set(0)
        self._build_placeholder()

        t = threading.Thread(target=self._worker, daemon=True)
        t.start()
        self._poll_progress()

    def _worker(self):
        result = self.analyzer.analyze_video(self.video_path)
        self.results = result
        self.root.after(0, self._on_done, result)

    def _poll_progress(self):
        try:
            while True:
                msg, pct = self.analyzer.progress_queue.get_nowait()
                self.prog_var.set(pct)
                self.prog_lbl.config(text=msg)
                self._status(msg)
        except queue.Empty:
            pass
        if self.is_busy:
            self.root.after(120, self._poll_progress)

    def _on_done(self, result: Dict):
        self.is_busy = False
        self.analyse_btn.config(state="normal", text="▶  Analyse Video")

        if "error" in result:
            messagebox.showerror("Analysis Failed", result["error"])
            self._status("Analysis failed.")
            return

        self._status(f"Done — overall score: {result.get('overall_score')}/100")
        self.prog_var.set(100)
        self.prog_lbl.config(text="Complete ✓")

        # Show score dial
        self.dial_lbl.pack()
        self.dial.draw(result.get("overall_score", 0))
        self.dial.pack()

        # Enable export
        self.export_txt_btn.config(state="normal")
        self.export_json_btn.config(state="normal")

        self._render_summary(result)
        self._render_technical(result)
        self._render_visual(result)
        self._render_audio_scenes(result)
        self._render_recommendations(result)

    # ── renderers ───────────────────────────────────────────────────────────

    def _render_summary(self, r: Dict):
        tab = self._tab_summary
        for w in tab.winfo_children(): w.destroy()

        canvas, frame = self._scrollable(tab)
        frame.configure(bg=BG_DARK)

        # Title row
        top = tk.Frame(frame, bg=BG_DARK)
        top.pack(fill="x", padx=16, pady=(14, 4))

        tk.Label(top, text=r.get("filename", ""), font=FONT_SUBH,
                 fg=TEXT_HI, bg=BG_DARK).pack(side="left")

        sc = r.get("overall_score", 0)
        label_badge(top, f"  {int(sc)}/100 ", score_colour(sc)).pack(side="right", padx=4)

        # Quick-stats grid
        grid = tk.Frame(frame, bg=BG_DARK)
        grid.pack(fill="x", padx=16, pady=8)

        stats = [
            ("Duration",    r.get("duration_formatted", "—")),
            ("Resolution",  f"{r.get('resolution')} ({r.get('resolution_label')})"),
            ("FPS",         f"{r.get('fps')} — {r.get('fps_label')}"),
            ("Bitrate",     f"{r.get('bitrate_kbps')} kbps"),
            ("Codec",       r.get("codec", "—")),
            ("File Size",   f"{r.get('file_size_mb')} MB"),
            ("Aspect",      r.get("aspect_ratio", "—")),
            ("Created",     r.get("created", "—")),
        ]

        for i, (label, value) in enumerate(stats):
            cell = tk.Frame(grid, bg=BG_CARD, padx=14, pady=10)
            cell.grid(row=i // 4, column=i % 4, padx=5, pady=5, sticky="ew")
            grid.columnconfigure(i % 4, weight=1)
            tk.Label(cell, text=label, font=FONT_TINY, fg=TEXT_LOW, bg=BG_CARD).pack(anchor="w")
            tk.Label(cell, text=value, font=("Segoe UI", 11, "bold"),
                     fg=TEXT_HI, bg=BG_CARD).pack(anchor="w")

        # Score summary row
        score_row = tk.Frame(frame, bg=BG_DARK)
        score_row.pack(fill="x", padx=16, pady=6)

        for label, val in [
            ("Visual Quality", r.get("visual_quality", {}).get("visual_quality_score", 0)),
            ("Audio Quality",  100 if r.get("audio_quality", {}).get("has_audio") else 0),
            ("Overall Score",  r.get("overall_score", 0)),
        ]:
            c = tk.Frame(score_row, bg=BG_CARD, padx=20, pady=14)
            c.pack(side="left", expand=True, fill="x", padx=5)
            tk.Label(c, text=label, font=FONT_TINY, fg=TEXT_LOW, bg=BG_CARD).pack()
            tk.Label(c, text=f"{int(val)}", font=("Segoe UI", 26, "bold"),
                     fg=score_colour(val), bg=BG_CARD).pack()
            # mini bar
            bar_bg = tk.Frame(c, bg=BG_PANEL, height=5)
            bar_bg.pack(fill="x", pady=(4, 0))
            bar_fill = tk.Frame(bar_bg, bg=score_colour(val), height=5)
            bar_fill.place(relx=0, rely=0, relwidth=val/100, relheight=1)

    def _render_technical(self, r: Dict):
        tab = self._tab_technical
        for w in tab.winfo_children(): w.destroy()

        _, frame = self._scrollable(tab)
        frame.configure(bg=BG_DARK)

        rows = [
            ("Filename",          r.get("filename")),
            ("Full Path",         r.get("file_path")),
            ("File Size",         f"{r.get('file_size_mb')} MB"),
            ("Duration",          f"{r.get('duration_formatted')} ({r.get('duration_seconds')} s)"),
            ("Total Frames",      r.get("total_frames")),
            ("Resolution",        f"{r.get('resolution')} — {r.get('resolution_label')}"),
            ("Aspect Ratio",      r.get("aspect_ratio")),
            ("FPS",               f"{r.get('fps')} — {r.get('fps_label')}"),
            ("Codec",             r.get("codec")),
            ("Bitrate",           f"{r.get('bitrate_kbps')} kbps — {r.get('bitrate_label')}"),
            ("Created",           r.get("created")),
            ("Analysed At",       r.get("analyzed_at")),
        ]

        self._render_table(frame, rows, "Technical Metadata")

    def _render_visual(self, r: Dict):
        tab = self._tab_visual
        for w in tab.winfo_children(): w.destroy()

        _, frame = self._scrollable(tab)
        frame.configure(bg=BG_DARK)

        v = r.get("visual_quality", {})

        tk.Label(frame, text="Visual Quality Analysis", font=FONT_SUBH,
                 fg=TEXT_HI, bg=BG_DARK).pack(anchor="w", padx=16, pady=(14, 4))

        # Metric cards with sparklines
        metrics = [
            ("Brightness",  v.get("brightness_score", 0), v.get("brightness_label", ""),  v.get("brightness_series", [])),
            ("Contrast",    v.get("contrast_score",   0), v.get("contrast_label",   ""),  []),
            ("Sharpness",   v.get("sharpness_score",  0), v.get("sharpness_label",  ""),  v.get("sharpness_series",  [])),
            ("Saturation",  v.get("saturation_score", 0), "",                              []),
        ]

        grid = tk.Frame(frame, bg=BG_DARK)
        grid.pack(fill="x", padx=16, pady=6)

        for i, (name, val, lbl, series) in enumerate(metrics):
            card = tk.Frame(grid, bg=BG_CARD, padx=14, pady=12)
            card.grid(row=0, column=i, padx=5, pady=5, sticky="nsew")
            grid.columnconfigure(i, weight=1)

            tk.Label(card, text=name.upper(), font=("Segoe UI", 8, "bold"),
                     fg=TEXT_LOW, bg=BG_CARD).pack(anchor="w")
            tk.Label(card, text=f"{val:.1f}", font=("Segoe UI", 20, "bold"),
                     fg=TEXT_HI, bg=BG_CARD).pack(anchor="w")
            if lbl:
                tk.Label(card, text=lbl, font=FONT_TINY, fg=TEXT_MID,
                         bg=BG_CARD).pack(anchor="w")
            if series:
                Sparkline(card, values=series, colour=ACCENT, width=160, height=32).pack(pady=(6, 0))

        # Issues
        issues = v.get("detected_issues", [])
        if issues:
            tk.Label(frame, text="Detected Issues", font=FONT_SUBH,
                     fg=WARN, bg=BG_DARK).pack(anchor="w", padx=16, pady=(14, 4))
            for iss in issues:
                row = tk.Frame(frame, bg=BG_CARD, padx=14, pady=8)
                row.pack(fill="x", padx=16, pady=2)
                tk.Label(row, text="⚠  " + iss, font=FONT_BODY,
                         fg=WARN, bg=BG_CARD).pack(anchor="w")
        else:
            ok = tk.Frame(frame, bg=BG_CARD, padx=14, pady=10)
            ok.pack(fill="x", padx=16, pady=8)
            tk.Label(ok, text="✓  No visual issues detected", font=FONT_BODY,
                     fg=SUCCESS, bg=BG_CARD).pack(anchor="w")

        # Color balance & noise
        rows = [
            ("Color Balance Score", f"{v.get('color_balance_score', 0):.3f}  (lower = more balanced)"),
            ("Noise Score",         f"{v.get('noise_score', 0):.2f}"),
        ]
        self._render_table(frame, rows, "Additional Metrics")

    def _render_audio_scenes(self, r: Dict):
        tab = self._tab_audio
        for w in tab.winfo_children(): w.destroy()

        _, frame = self._scrollable(tab)
        frame.configure(bg=BG_DARK)

        a = r.get("audio_quality", {})
        s = r.get("scene_analysis", {})

        # Audio card
        tk.Label(frame, text="Audio", font=FONT_SUBH,
                 fg=TEXT_HI, bg=BG_DARK).pack(anchor="w", padx=16, pady=(14, 4))

        acard = tk.Frame(frame, bg=BG_CARD, padx=16, pady=14)
        acard.pack(fill="x", padx=16, pady=4)

        has = a.get("has_audio", False)
        tk.Label(acard, text="✅  Audio Present" if has else "❌  No Audio Track",
                 font=("Segoe UI", 12, "bold"),
                 fg=SUCCESS if has else DANGER, bg=BG_CARD).pack(anchor="w")

        if has:
            for label, val in [
                ("Quality",     a.get("audio_label", "—")),
                ("Sample Rate", f"{a.get('sample_rate', '—')} Hz"),
                ("Channels",    a.get("channels", "—")),
                ("Bitrate",     f"{a.get('bitrate_kbps', '—')} kbps"),
                ("Codec",       a.get("codec", "—")),
            ]:
                row = tk.Frame(acard, bg=BG_CARD)
                row.pack(fill="x", pady=2)
                tk.Label(row, text=label, font=FONT_TINY, fg=TEXT_LOW,
                         bg=BG_CARD, width=14, anchor="w").pack(side="left")
                tk.Label(row, text=str(val), font=FONT_BODY,
                         fg=TEXT_HI, bg=BG_CARD).pack(side="left")

        issues = a.get("audio_issues", [])
        for iss in issues:
            tk.Label(acard, text="⚠  " + iss, font=FONT_TINY,
                     fg=WARN, bg=BG_CARD).pack(anchor="w", pady=2)

        # Scene / pacing
        tk.Label(frame, text="Scene Analysis & Pacing", font=FONT_SUBH,
                 fg=TEXT_HI, bg=BG_DARK).pack(anchor="w", padx=16, pady=(14, 4))

        pcard = tk.Frame(frame, bg=BG_CARD, padx=16, pady=14)
        pcard.pack(fill="x", padx=16, pady=4)

        scene_stats = [
            ("Total Scenes",         s.get("scene_count",       "—")),
            ("Total Cuts",           s.get("cut_count",         "—")),
            ("Avg Shot Length",      f"{s.get('avg_scene_length_s', '—')} s"),
            ("Cuts / Minute",        s.get("cuts_per_minute",   "—")),
            ("Pacing",               s.get("pacing_label",      "—")),
        ]
        for label, val in scene_stats:
            row = tk.Frame(pcard, bg=BG_CARD)
            row.pack(fill="x", pady=2)
            tk.Label(row, text=label, font=FONT_TINY, fg=TEXT_LOW,
                     bg=BG_CARD, width=18, anchor="w").pack(side="left")
            tk.Label(row, text=str(val), font=("Segoe UI", 10, "bold"),
                     fg=TEXT_HI, bg=BG_CARD).pack(side="left")

        # Cut timeline
        cuts = s.get("cut_timestamps", [])
        dur  = r.get("duration_seconds", 1) or 1
        if cuts:
            tk.Label(frame, text="Cut Timeline", font=("Segoe UI", 9, "bold"),
                     fg=TEXT_LOW, bg=BG_DARK).pack(anchor="w", padx=16, pady=(10, 2))
            timeline = tk.Canvas(frame, bg=BG_CARD, height=28,
                                  highlightthickness=0)
            timeline.pack(fill="x", padx=16, pady=(0, 8))
            timeline.update_idletasks()
            w = timeline.winfo_width() or 600
            timeline.create_rectangle(0, 8, w, 20, fill=BG_PANEL, outline="")
            for t in cuts:
                x = int(t / dur * w)
                timeline.create_line(x, 4, x, 24, fill=ACCENT, width=2)

    def _render_recommendations(self, r: Dict):
        tab = self._tab_recs
        for w in tab.winfo_children(): w.destroy()

        _, frame = self._scrollable(tab)
        frame.configure(bg=BG_DARK)

        recs = r.get("recommendations", {})

        sections = [
            ("priority",   "🚨  Priority Actions",        DANGER),
            ("technical",  "🔧  Technical Improvements",  ACCENT),
            ("visual",     "🎨  Visual Improvements",     ACCENT),
            ("audio",      "🔊  Audio Enhancements",      ACCENT2),
            ("pacing",     "🎬  Pacing & Structure",      WARN),
            ("delivery",   "🚀  Delivery Best Practices", TEXT_MID),
            ("ai_enhanced","🤖  AI-Powered Suggestions",  "#a78bfa"),
        ]

        for key, title, colour in sections:
            items = recs.get(key, [])
            if not items:
                continue

            tk.Label(frame, text=title, font=("Segoe UI", 11, "bold"),
                     fg=colour, bg=BG_DARK).pack(anchor="w", padx=16, pady=(14, 4))

            for item in items:
                card = tk.Frame(frame, bg=BG_CARD, padx=14, pady=10)
                card.pack(fill="x", padx=16, pady=2)
                # colour left-bar
                bar = tk.Frame(card, bg=colour, width=3)
                bar.pack(side="left", fill="y", padx=(0, 10))
                tk.Label(card, text=item, font=FONT_BODY,
                         fg=TEXT_HI, bg=BG_CARD,
                         wraplength=680, justify="left").pack(anchor="w")

    # ── helpers ─────────────────────────────────────────────────────────────

    def _render_table(self, parent, rows, title: str):
        tk.Label(parent, text=title, font=FONT_SUBH,
                 fg=TEXT_HI, bg=BG_DARK).pack(anchor="w", padx=16, pady=(14, 4))
        tbl = tk.Frame(parent, bg=BG_CARD, padx=16, pady=12)
        tbl.pack(fill="x", padx=16, pady=4)

        for label, val in rows:
            row = tk.Frame(tbl, bg=BG_CARD)
            row.pack(fill="x", pady=2)
            tk.Label(row, text=label, font=FONT_TINY, fg=TEXT_LOW,
                     bg=BG_CARD, width=20, anchor="w").pack(side="left")
            tk.Label(row, text=str(val) if val is not None else "—",
                     font=FONT_BODY, fg=TEXT_HI, bg=BG_CARD,
                     wraplength=600, justify="left").pack(side="left")

    def _scrollable(self, parent):
        """Return (canvas, inner_frame) with a scrollbar."""
        container = tk.Frame(parent, bg=BG_DARK)
        container.pack(fill="both", expand=True)

        canvas = tk.Canvas(container, bg=BG_DARK, highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        inner = tk.Frame(canvas, bg=BG_DARK)

        inner.bind("<Configure>", lambda e: canvas.configure(
            scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        canvas.bind_all("<MouseWheel>",
            lambda e: canvas.yview_scroll(int(-1 * (e.delta / 120)), "units"))

        return canvas, inner

    # ── export ──────────────────────────────────────────────────────────────

    def _export(self, fmt: str):
        if not self.results:
            return
        ext = f".{fmt}"
        path = filedialog.asksaveasfilename(
            defaultextension=ext,
            filetypes=[(f"{fmt.upper()} files", f"*{ext}"), ("All files", "*.*")],
            initialfile=f"contentcoach_{datetime.now():%Y%m%d_%H%M%S}",
        )
        if not path:
            return
        try:
            content = generate_json_report(self.results) if fmt == "json" \
                      else generate_text_report(self.results)
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            messagebox.showinfo("Exported", f"Report saved to:\n{path}")
        except Exception as e:
            messagebox.showerror("Export Error", str(e))

    def _status(self, msg: str):
        self.status_var.set(msg)

    # ── run ─────────────────────────────────────────────────────────────────

    def run(self):
        self.root.mainloop()
