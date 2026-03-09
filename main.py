"""
ContentCoach - Video Analysis & Improvement Platform
Entry point for the application.

Run:
    python main.py              # Launch GUI
    python main.py --cli <file> # Run CLI analysis
    python main.py --help       # Show help
"""

import sys
import argparse


def parse_args():
    parser = argparse.ArgumentParser(
        description="ContentCoach - Video Analysis & Improvement Platform",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                        Launch GUI
  python main.py --cli video.mp4        Analyze in CLI mode
  python main.py --cli video.mp4 --json Export JSON report
        """
    )
    parser.add_argument("--cli", metavar="VIDEO", help="Run in CLI mode with specified video file")
    parser.add_argument("--json", action="store_true", help="Output results as JSON (CLI mode only)")
    parser.add_argument("--output", metavar="FILE", help="Save report to file")
    parser.add_argument("--no-ai", action="store_true", help="Skip AI recommendations")
    parser.add_argument("--version", action="version", version="ContentCoach v2.0.0")
    return parser.parse_args()


def run_gui():
    from ui.app import ContentCoachApp
    app = ContentCoachApp()
    app.run()


def run_cli(video_path: str, json_output: bool, output_file: str, use_ai: bool):
    import json
    from core.analyzer import VideoAnalyzer
    from reports.generator import ReportGenerator

    print("\n ContentCoach - CLI Mode")
    print("=" * 50)

    analyzer = VideoAnalyzer(use_ai=use_ai)
    result = analyzer.analyze(video_path)

    if "error" in result:
        print(f"[ERROR] {result['error']}")
        sys.exit(1)

    if json_output:
        output = json.dumps(result, indent=2)
        print(output)
        if output_file:
            with open(output_file, "w") as f:
                f.write(output)
    else:
        reporter = ReportGenerator(result)
        report = reporter.to_text()
        print(report)
        if output_file:
            with open(output_file, "w") as f:
                f.write(report)
            print(f"\nReport saved to: {output_file}")


def main():
    args = parse_args()

    if args.cli:
        run_cli(
            video_path=args.cli,
            json_output=args.json,
            output_file=args.output,
            use_ai=not args.no_ai,
        )
    else:
        run_gui()


if __name__ == "__main__":
    main()
