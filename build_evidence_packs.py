"""Build an evidence pack for each clip in the reviewer-labelled CSV.

For every clip_id (CLIP-001 .. CLIP-012) it writes, into its own folder out/<clip_id>/:
  - one frame per second, named <clip_id>_<second>.jpg, starting at 0 (FFmpeg)
  - <clip_id>_transcript.json: every speech line with start and end in seconds (faster-whisper)

Clips are looked up in --clips-dir by file name: CLIP-001.mp4, CLIP-002.mkv, ...
At the end it prints a run summary (frame count and transcript line count per clip) and says
plainly if any clip failed. Exit code is 0 only if every clip succeeded.

    python build_evidence_packs.py --clips-dir clips --out evidence
Needs: ffmpeg + ffprobe on PATH, and `pip install faster-whisper`.
"""


import argparse
import csv
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VIDEO_EXTS = {".mp4", ".avi", ".mkv", ".mov", ".webm", ".flv", ".m4v"}
DEFAULT_LABELS = ROOT / "data" / "Reviewer-Labelled Clip Set (12 clips).csv"

def run(cmd):
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as e:
        tail = (e.stderr or "").strip().splitlines()[-1:] or ["no error output"]
        raise RuntimeError(f"{cmd[0]} failed: {tail[0]}") from None


def probe(path):
    r = subprocess.run([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration:stream=codec_type",
        "-of", "json", str(path)
    ], capture_output=True, text=True)

    if r.returncode:
        raise RuntimeError(f"ffprobe failed: {r.stderr.strip()[-200:]}")

    info = json.loads(r.stdout)
    types = [s.get("codec_type") for s in info.get("streams", [])]

    return (
        float(info.get("format", {}).get("duration") or 0),
        "video" in types,
        "audio" in types
    )


def find_clip(clips_dir, clip_id):
    for p in sorted(clips_dir.iterdir()):
        if p.is_file() and p.stem.lower() == clip_id.lower() and p.suffix.lower() in VIDEO_EXTS:
            return p

    return None


def extract_frames(video, out_dir, clip_id):
    for old in out_dir.glob(f"{clip_id}_*.jpg"):    # no stale frames from an earlier run
        old.unlink()

    run([
        "ffmpeg", "-v", "error", "-y",
        "-i", str(video),
        "-an",
        "-vf", "fps=1, scale='min(640,iw)':-2",
        "-start_number", "0",
        "-q:v", "2",
        str(out_dir / f"{clip_id}_%d.jpg")
    ])

    return len(list(out_dir.glob(f"{clip_id}_*.jpg")))


def transcribe(model, video, vad):
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "audio.wav"
        run([
            "ffmpeg", "-v", "error", "-y",
            "-i", str(video),
            "-vn", "-ac", "1", "-ar", "16000",
            str(wav)
        ])

        segments, info = model.transcribe(str(wav), vad_filter=vad)

        lines = [
            {
                "start":round(s.start, 2),
                "end": round(s.end, 2),
                "text": s.text.strip()
            }
            for s in segments if s.text.strip()
        ]

        return lines, info.language



def process_clip(row, clips_dir, out_root, model, vad):
    clip_id = row["clip_id"]

    res = {
        "clip_id": clip_id,
        "frames": 0,
        "lines": 0,
        "ok": False,
        "error": "",
        "warnings": []
    }

    try:
        video = find_clip(clips_dir, clip_id)
        if video is None:
            raise RuntimeError(f"no video file named {clip_id}.<ext> in {clips_dir}")
        duration, has_video, has_audio = probe(video)
        if not has_video:
            raise RuntimeError("file has no video stream")
        if not has_audio:
            raise RuntimeError("file has no audio stream (real audio is required)")

        out_dir = out_root / clip_id
        out_dir.mkdir(parents=True, exist_ok=True)

        res["frames"] = extract_frames(video, out_dir, clip_id)
        if res["frames"] == 0:
            raise RuntimeError("FFmpeg produced 0 frames")

        lines, language = transcribe(model, video, vad)
        res["lines"] = len(lines)
        (out_dir / f"{clip_id}_transcript.json").write_text(
            json.dumps(
                {"clip_id": clip_id, "language": language, "lines": lines},
                indent=2,
                ensure_ascii=False
            ),
            encoding="utf-8"
        )

        if not lines:
            raise RuntimeError("no speech found in the audio (0 transcript lines)")

        expected = float(row.get("duration_seconds") or 0)
        if expected and abs(duration - expected) > 2:
            res["warnings"].append(f"duration {duration:.0f}s vs {expected:.0f}s in the CSV")
        end = row.get("reviewer_harm_end_seconds")
        if end and float(end) > duration:
            res["warnings"].append(f"harm window ends at {end}s but the file is {duration:.0f}s long")
        if abs(res["frames"] - math.ceil(duration)) > 1:
            res["warnings"].append(f"{res['frames']} frames for a {duration:.1f}s clip")
        res["ok"] = True

    except Exception as e:          # one bad clip must not stop the run
        res["error"] = str(e)
    return res


def print_summary(results):
    print("\n=== RUN SUMMARY ===")
    print(f"{'clip':10} {'frames':>7} {'transcript lines':>17}  status")
    for r in results:
        status = "OK" if r["ok"] else f"FAILED: {r['error']}"
        print(f"{r['clip_id']:10} {r['frames']:>7} {r['lines']:>17}  {status}")
    warned = [r for r in results if r["warnings"]]
    if warned:
        print("\nWarnings (clip still produced):")
        for r in warned:
            for w in r["warnings"]:
                print(f"  {r['clip_id']}: {w}")
    failed = [r["clip_id"] for r in results if not r["ok"]]
    print()
    if failed:
        print(f"{len(failed)} of {len(results)} CLIPS FAILED: {', '.join(failed)}")
    else:
        print(f"All {len(results)} clips succeeded.")
    return failed


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--clips-dir", type=Path, default=ROOT / "clips")
    ap.add_argument("--out", type=Path, default=ROOT / "evidence")
    ap.add_argument("--labels", type=Path, default=DEFAULT_LABELS)
    ap.add_argument("--model", default="small", help="faster-whisper model size or path (default: small)")
    ap.add_argument("--device", default="auto")
    ap.add_argument("--compute-type", default="auto")
    ap.add_argument("--no-vad", action="store_true", help="turn off the voice-activity filter")
    a = ap.parse_args()

    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            print(f"ERROR: {tool} not found on PATH")
            return 2

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("ERROR: faster-whisper is not installed")
        return 2
    
    if not a.clips_dir.is_dir():
        print(f"ERROR: clips directory not found: {a.clips_dir}")
        return 2

    with open(a.labels, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    try:
        model = WhisperModel(a.model, device=a.device, compute_type=a.compute_type)
    except Exception as e:
        print(f"ERROR: could not load the faster-whisper model '{a.model}': {e}") 
        return 2

    a.out.mkdir(parents=True, exist_ok=True)

    results = []
    for row in rows:
        print(f"[{row['clip_id']}] working...", flush=True)
        results.append(
            process_clip(row, a.clips_dir, a.out, model, not a.no_vad)
        )

    return 1 if print_summary(results) else 0


if __name__ == "__main__":
    sys.exit(main())