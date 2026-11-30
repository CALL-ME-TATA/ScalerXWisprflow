"""Audio preparation: convert any WhatsApp/phone format to 16 kHz mono WAV, measure
how much of it is speech, trim leading/trailing silence and split long notes at
quiet points so each piece fits the speech API's 30-second limit.

Trimming silence matters: research on Whisper (Koenecke et al., FAccT 2024)
found invented text was linked to long non-speech stretches.
"""

from __future__ import annotations

import io
import math
import shutil
import subprocess
import wave
from array import array
from dataclasses import dataclass
from pathlib import Path

SAMPLE_RATE = 16000
FRAME_MS = 30
FRAME = SAMPLE_RATE * FRAME_MS // 1000

ALLOWED_EXTENSIONS = {".opus", ".ogg", ".oga", ".m4a", ".mp4", ".aac", ".mp3", ".wav", ".webm", ".amr", ".3gp", ".flac"}


class AudioError(Exception):
    pass


def ffmpeg_path() -> str | None:
    """System ffmpeg, else the static build from imageio-ffmpeg (used on Vercel)."""
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:  # noqa: BLE001 - not installed or no build for this platform
        return None


def ffmpeg_available() -> bool:
    return ffmpeg_path() is not None


def convert_to_wav(src: Path, dst: Path, max_seconds: int) -> None:
    if not ffmpeg_available():
        raise AudioError("ffmpeg is not installed on the server")
    cmd = [
        ffmpeg_path() or "ffmpeg",
        "-nostdin",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(src),
        "-t",
        str(max_seconds),
        "-ac",
        "1",
        "-ar",
        str(SAMPLE_RATE),
        "-sample_fmt",
        "s16",
        str(dst),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, timeout=120, check=False)
    except subprocess.TimeoutExpired as exc:
        raise AudioError("Audio conversion took too long") from exc
    if proc.returncode != 0 or not dst.exists() or dst.stat().st_size < 100:
        raise AudioError("Could not read this audio file")


@dataclass
class AudioInfo:
    seconds: float
    voiced_seconds: float
    speech_start: float
    speech_end: float
    energies: list[float]
    threshold: float


def read_samples(path: Path) -> array:
    with wave.open(str(path), "rb") as w:
        if w.getsampwidth() != 2 or w.getnchannels() != 1:
            raise AudioError("Expected 16-bit mono WAV")
        samples = array("h")
        samples.frombytes(w.readframes(w.getnframes()))
        return samples


def analyse(path: Path) -> AudioInfo:
    samples = read_samples(path)
    n_frames = max(1, len(samples) // FRAME)
    energies = []
    for k in range(n_frames):
        chunk = samples[k * FRAME : (k + 1) * FRAME]
        if not chunk:
            energies.append(0.0)
            continue
        energies.append(math.sqrt(sum(s * s for s in chunk) / len(chunk)))
    ordered = sorted(energies)
    noise = ordered[int(len(ordered) * 0.05)] if ordered else 0.0
    peak = ordered[int(len(ordered) * 0.95)] if ordered else 0.0
    # Adaptive threshold between the noise floor and the speech level, never above half the
    # speech level (a note that is almost all speech) and never below an absolute floor.
    threshold = max(300.0, min(noise + (peak - noise) * 0.2, peak * 0.5))
    voiced = [e >= threshold for e in energies]
    seconds = len(samples) / SAMPLE_RATE
    if any(voiced):
        first = voiced.index(True)
        last = len(voiced) - 1 - voiced[::-1].index(True)
        start = max(0.0, first * FRAME_MS / 1000 - 0.25)
        end = min(seconds, (last + 1) * FRAME_MS / 1000 + 0.25)
    else:
        start, end = 0.0, 0.0
    return AudioInfo(seconds, sum(voiced) * FRAME_MS / 1000, start, end, energies, threshold)


def split_points(info: AudioInfo, max_chunk: float) -> list[tuple[float, float]]:
    """Chunks of the speech region, each <= max_chunk seconds, cut at the quietest frame."""
    start, end = info.speech_start, info.speech_end
    if end <= start:
        return []
    chunks: list[tuple[float, float]] = []
    cursor = start
    while end - cursor > max_chunk:
        lo = cursor + max_chunk * 0.6
        hi = cursor + max_chunk
        lo_f, hi_f = int(lo * 1000 / FRAME_MS), int(hi * 1000 / FRAME_MS)
        window = info.energies[lo_f:hi_f] or [0.0]
        cut_f = lo_f + min(range(len(window)), key=window.__getitem__)
        cut = cut_f * FRAME_MS / 1000
        chunks.append((cursor, cut))
        cursor = cut
    chunks.append((cursor, end))
    return chunks


def slice_wav(path: Path, start: float, end: float) -> bytes:
    with wave.open(str(path), "rb") as w:
        w.setpos(int(start * SAMPLE_RATE))
        frames = w.readframes(int((end - start) * SAMPLE_RATE))
        params = w.getparams()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as out:
        out.setparams(params)
        out.writeframes(frames)
    return buf.getvalue()
