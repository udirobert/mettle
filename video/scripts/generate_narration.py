#!/usr/bin/env python3

import argparse
import json
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SEGMENTS = ROOT / "src" / "assets" / "audio" / "segments.json"


def edge_tts_command() -> list[str]:
    if shutil.which("edge-tts"):
        return ["edge-tts"]
    if shutil.which("uvx"):
        return ["uvx", "--from", "edge-tts", "edge-tts"]
    raise RuntimeError("install edge-tts, or install uv so uvx can run it")


def render_scene(
    scene: str,
    text: str,
    output_dir: Path,
    *,
    voice: str,
    rate: str,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    command = edge_tts_command()
    with tempfile.TemporaryDirectory(prefix="mettle-tts-") as tmp:
        tmpdir = Path(tmp)
        text_path = tmpdir / f"{scene}.txt"
        mp3_path = tmpdir / f"{scene}.mp3"
        m4a_path = output_dir / f"{scene}.m4a"
        text_path.write_text(text, encoding="utf-8")
        synth_command = command + [
            "-v",
            voice,
            f"--rate={rate}",
            "-f",
            str(text_path),
            "--write-media",
            str(mp3_path),
            "--no-progress",
        ]
        for attempt in range(3):
            try:
                result = subprocess.run(
                    synth_command,
                    capture_output=True,
                    text=True,
                    timeout=45,
                )
                error = result.stderr.strip()
            except subprocess.TimeoutExpired:
                result = None
                error = "timed out after 45s"
            if result is not None and result.returncode == 0:
                break
            if attempt == 2:
                raise RuntimeError(f"edge-tts failed for {scene}: {error}")
            time.sleep(1.5 * (attempt + 1))
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(mp3_path),
                "-ac",
                "1",
                "-ar",
                "22050",
                "-c:a",
                "aac",
                "-b:a",
                "96k",
                str(m4a_path),
            ],
            check=True,
        )
        probe = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "csv=p=0",
                str(m4a_path),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        print(f"{scene}: {float(probe.stdout.strip()):.2f}s -> {m4a_path}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--segments", type=Path, default=DEFAULT_SEGMENTS)
    parser.add_argument("--out", type=Path, default=DEFAULT_SEGMENTS.parent)
    parser.add_argument("--voice", default="en-US-AndrewNeural")
    parser.add_argument("--rate", default="+0%")
    parser.add_argument("--scene", action="append")
    args = parser.parse_args()

    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise RuntimeError("ffmpeg and ffprobe must be on PATH")

    segments = json.loads(args.segments.read_text(encoding="utf-8"))
    selected = args.scene or sorted(segments)
    for scene in selected:
        render_scene(
            scene,
            segments[scene],
            args.out,
            voice=args.voice,
            rate=args.rate,
        )


if __name__ == "__main__":
    main()
