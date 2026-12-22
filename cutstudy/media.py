"""Local FFmpeg access. No network protocols, shell, or user-supplied filters."""

import shutil
import subprocess as sp
from pathlib import Path

import numpy as np

try:
    from imageio_ffmpeg import get_ffmpeg_exe

    FFMPEG = get_ffmpeg_exe()
except ImportError:
    FFMPEG = shutil.which("ffmpeg")
    if not FFMPEG:
        raise RuntimeError(
            "Install dependencies with python -m pip install -r requirements.txt"
        )

VIDEOS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v"}
MUSIC = {".mp3", ".m4a", ".wav", ".flac", ".aac", ".ogg"}
FPS = 30
RATE = 48000
BASE = [FFMPEG, "-hide_banner", "-nostdin", "-v", "error", "-y"]


def source(path, seek=0):
    return [
        "-protocol_whitelist",
        "file,pipe",
        "-threads",
        "3",
        "-ss",
        f"{seek:.7f}",
        "-i",
        str(Path(path).resolve()),
    ]


def run(args, cwd=None, stdin=None):
    result = sp.run(BASE + args, input=stdin, capture_output=True, check=False, cwd=cwd)
    if result.returncode:
        raise ValueError(
            result.stderr.decode(errors="replace")[-900:]
            or "FFmpeg could not process this file."
        )
    return result.stdout


def frames(path, w, h, fps, seek=0, count=None, crop=False):
    scale = (
        f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
        if crop
        else f"scale={w}:{h}:flags=area"
    )
    args = source(path, seek) + [
        "-map",
        "0:v:0",
        "-an",
        "-vf",
        f"fps={fps},{scale},setsar=1",
    ]
    if count:
        args += ["-frames:v", str(count)]
    args += ["-threads", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "pipe:1"]
    with sp.Popen(BASE + args, stdout=sp.PIPE, stderr=sp.DEVNULL) as proc:
        try:
            while True:
                b = proc.stdout.read(w * h * 3)
                if len(b) < w * h * 3:
                    break
                yield np.frombuffer(b, dtype=np.uint8).reshape(h, w, 3)
            if proc.wait():
                raise ValueError(
                    f"Video decode failed for {Path(path).name}. Try an H.264 MP4."
                )
        finally:
            if proc.poll() is None:
                proc.kill()


def audio(path, duration, seek=0, rate=RATE, optional=False, channels=1):
    try:
        data = run(
            source(path, seek)
            + [
                "-t",
                f"{duration:.6f}",
                "-map",
                "0:a:0",
                "-vn",
                "-ac",
                str(channels),
                "-ar",
                str(rate),
                "-f",
                "f32le",
                "pipe:1",
            ]
        )
    except ValueError:
        if not optional:
            raise ValueError(f"Cannot decode audio from {Path(path).name}.")
        return np.empty(0, dtype=np.float32)
    out = np.frombuffer(data, dtype="<f4")
    return out if channels == 1 else out.reshape(-1, channels)


def accents(samples, rate):
    """Peak-pick positive spectral changes. These are transients, not a metronome."""
    hop = rate // 100
    n = hop * 4
    if len(samples) < 2 * n or np.max(np.abs(samples)) < 0.002:
        return []
    blocks = np.lib.stride_tricks.sliding_window_view(samples, n)[::hop]
    window = np.hanning(n).astype(np.float32)
    prev = np.zeros(n // 2 + 1)
    flux = []
    for i in range(0, len(blocks), 512):
        spec = np.log1p(np.abs(np.fft.rfft(blocks[i : i + 512] * window, axis=1)))
        flux.extend(
            np.maximum(0, np.diff(spec, axis=0, prepend=prev[None])).mean(axis=1)
        )
        prev = spec[-1]
    x = np.array(flux)
    threshold = max(0.035 * x.max(), np.median(x) + 0.45 * np.std(x), 0.0003)
    peaks = (
        np.flatnonzero((x[1:-1] > x[:-2]) & (x[1:-1] >= x[2:]) & (x[1:-1] > threshold))
        + 1
    )
    selected = []
    for p in peaks:
        if x[p] < 1.55 * np.median(x[max(0, p - 20) : p + 21]):
            continue
        if selected and p - selected[-1] < 18:
            if x[p] > x[selected[-1]]:
                selected[-1] = p
        else:
            selected.append(p)
    return [round((int(t) * hop + n / 2) / rate, 4) for t in selected]


def speech_intervals(signal, rate=RATE, min_pause=0.48):
    """Keep speech in sequence, with handles. Use the whole take if detection is uncertain."""
    hop = rate // 50
    length = len(signal) / rate
    if length < 0.45:
        return [(0, length)]
    x = signal[: len(signal) // hop * hop].reshape(-1, hop)
    rms = np.sqrt(np.mean(x * x, axis=1))
    thresh = max(
        0.002, min(np.percentile(rms, 85) * 0.14, np.percentile(rms, 10) * 2.6 + 0.002)
    )
    loud = np.flatnonzero(rms > thresh)
    if len(loud) < 3:
        return [(0, length)]
    groups = np.split(loud, np.where(np.diff(loud) > min_pause * 50)[0] + 1)
    return [
        (
            max(0.0, float(g[0]) * 0.02 - 0.14),
            min(length, float(g[-1] + 1) * 0.02 + 0.18),
        )
        for g in groups
    ]
