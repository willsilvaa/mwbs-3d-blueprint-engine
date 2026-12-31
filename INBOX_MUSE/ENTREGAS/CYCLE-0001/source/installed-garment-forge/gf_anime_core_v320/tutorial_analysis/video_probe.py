"""Local video inspection using ffprobe/ffmpeg; does not claim visual understanding."""
from __future__ import annotations
import json, shutil, subprocess
from pathlib import Path

class VideoToolError(RuntimeError):
    pass

def probe_video(video_path: str | Path) -> dict:
    path = Path(video_path)
    if not path.is_file():
        raise FileNotFoundError(path)
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise VideoToolError("ffprobe não encontrado")
    cmd = [ffprobe, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)]
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode:
        raise VideoToolError(result.stderr.strip() or "ffprobe falhou")
    raw = json.loads(result.stdout)
    streams = raw.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), {})
    audio = next((s for s in streams if s.get("codec_type") == "audio"), {})
    fmt = raw.get("format", {})
    return {
        "source": str(path.resolve()), "duration_seconds": float(fmt.get("duration", 0) or 0),
        "format_name": fmt.get("format_name"), "size_bytes": int(fmt.get("size", 0) or 0),
        "video": {k: video.get(k) for k in ("codec_name", "width", "height", "r_frame_rate", "avg_frame_rate", "pix_fmt")},
        "audio": {k: audio.get(k) for k in ("codec_name", "sample_rate", "channels")} if audio else None,
        "visual_analysis": "NOT_PERFORMED",
    }

def sample_frames(video_path: str | Path, output_dir: str | Path, interval_seconds: float = 5.0, max_frames: int = 120) -> list[str]:
    if interval_seconds <= 0 or max_frames < 1:
        raise ValueError("interval_seconds deve ser positivo e max_frames >= 1")
    info = probe_video(video_path)
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise VideoToolError("ffmpeg não encontrado")
    out = Path(output_dir); out.mkdir(parents=True, exist_ok=True)
    # Extract one frame at each interval, bounded to avoid unexpectedly huge output.
    fps = 1.0 / interval_seconds
    pattern = out / "frame_%05d.jpg"
    cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-i", str(video_path), "-vf", f"fps={fps}", "-frames:v", str(max_frames), "-q:v", "2", str(pattern)]
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode:
        raise VideoToolError(result.stderr.strip() or "ffmpeg falhou")
    return [str(p) for p in sorted(out.glob("frame_*.jpg"))]
