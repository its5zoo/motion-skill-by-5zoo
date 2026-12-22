"""Render bounded-memory 30 fps edits using OpenCV and FFmpeg."""

import math
import subprocess as sp
import tempfile
import wave
from pathlib import Path

import cv2 as cv
import numpy as np

from .captions import finish, subtitles, transcribe
from .media import BASE, FPS, RATE, audio, frames
from .plan import build
from .style import SCHEMA, save_json

DEFAULT = {
    "seconds": 15,
    "mode": "montage",
    "size": "720",
    "shape": "portrait",
    "sync": "auto",
    "zoom": "auto",
    "ramp": "auto",
    "transition": "auto",
    "grade": 0.55,
    "tempo": 1.0,
    "captions": "off",
    "lower": False,
    "trim": True,
    "seed": 7,
}
CHOICES = {
    "mode": ["montage", "speech"],
    "size": ["360", "720", "1080"],
    "shape": ["portrait", "landscape", "square"],
    "sync": ["auto", "off", "on"],
    "zoom": ["auto", "off", "in", "out"],
    "ramp": ["auto", "off", "up", "down"],
    "transition": ["auto", "cut", "dissolve", "dip"],
    "captions": ["off", "srt", "whisper"],
}


def options(settings):
    result = dict(DEFAULT)
    for k, v in settings.items():
        if k not in DEFAULT or (k in CHOICES and v not in CHOICES[k]):
            raise ValueError(f"Unknown setting for {k}.")
        result[k] = v
    for key, low, high in [
        ("seconds", 1, 180),
        ("grade", 0, 1),
        ("tempo", 0.5, 2),
        ("seed", 0, 999999),
    ]:
        if not low <= float(result[key]) <= high:
            raise ValueError(f"{key} must be between {low} and {high}.")
        result[key] = float(result[key])
    result["seed"] = int(result["seed"])
    return result


def colour_table(source, target, amount):
    src, dest = np.array(source), np.array(target)
    scale = np.clip(dest[3:] / np.maximum(3.0, src[3:]), 0.76, 1.24)
    bias = np.clip(dest[:3] - src[:3], [-32, -13, -13], [32, 13, 13])
    x = np.arange(256)[:, None]
    table = x + amount * ((x - src[:3]) * (scale - 1.0) + bias)
    return np.rint(np.clip(table, 0, 255)).astype("uint8").reshape(256, 1, 3)


def paint(frame, table, zoom):
    if zoom > 0:
        h, w = frame.shape[:2]
        M = cv.getRotationMatrix2D(((w - 1) / 2, (h - 1) / 2), 0, 1 + zoom)
        frame = cv.warpAffine(
            frame, M, (w, h), flags=cv.INTER_LINEAR, borderMode=cv.BORDER_REPLICATE
        )
    if table is not None:
        frame = cv.cvtColor(
            cv.LUT(cv.cvtColor(frame, cv.COLOR_BGR2LAB), table), cv.COLOR_LAB2BGR
        )
    return frame


def shot_frames(path, shot, w, h, extra, table):
    count = shot["frames"]
    total = count + extra
    stream = frames(path, w, h, FPS, shot["start"], count, True)
    current, idx = None, -1
    try:
        for n in range(total):
            t = n / max(1, total - 1)
            phase = t + shot["ramp"] * (t * t - t)
            target = round(phase * (count - 1))
            while idx < target:
                next_frame = next(stream, None)
                if next_frame is not None:
                    current = next_frame
                elif current is None or idx < count - 5:
                    raise ValueError(
                        f"Insufficient video near {shot['start']}s in {Path(path).name}."
                    )
                idx += 1
            z = shot["zoom"]
            amount = abs(z) * (0.5 - 0.5 * math.cos(math.pi * (t if z >= 0 else 1 - t)))
            yield paint(current, table, amount)
    finally:
        stream.close()


def video_track(plan, clips, profile, opt, target, report):
    edge = int(opt["size"])
    long = round(edge * 16 / 9)
    w, h = {
        "portrait": (edge, long),
        "landscape": (long, edge),
        "square": (edge, edge),
    }[opt["shape"]]
    tables = [
        colour_table(s, profile["color"], opt["grade"]) if opt["grade"] else None
        for s in plan["input_colors"]
    ]
    command = BASE + [
        "-f",
        "rawvideo",
        "-s",
        f"{w}x{h}",
        "-pix_fmt",
        "bgr24",
        "-r",
        str(FPS),
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "veryfast",
        str(target),
    ]
    tail = []
    written = 0
    with sp.Popen(command, stdin=sp.PIPE, stderr=sp.PIPE) as proc:
        try:
            for j, shot in enumerate(plan["shots"]):
                report(f"Rendering shot {j + 1} of {len(plan['shots'])}")
                i = shot["clip"]
                extra = len(tail)
                hold = shot["blend"]
                length = shot["frames"] + extra
                new_tail = []
                for n, b in enumerate(
                    shot_frames(clips[i], shot, w, h, extra, tables[i])
                ):
                    if n < extra:
                        t = (n + 1) / (extra + 1)
                        a = tail[n]
                        k = plan["shots"][j - 1]["transition"]
                        u, v = (
                            (1 - t, t)
                            if k == "dissolve"
                            else (max(0, 1 - 2 * t), max(0, 2 * t - 1))
                        )
                        b = cv.addWeighted(a, u, b, v, 0)
                    if n >= length - hold:
                        new_tail.append(b)
                    else:
                        proc.stdin.write(b.tobytes())
                        written += 1
                tail = new_tail
            proc.stdin.close()
            msg = proc.stderr.read().decode(errors="replace")
            if proc.wait():
                raise ValueError(msg[-700:])
        except BaseException:
            proc.kill()
            raise
    if written != plan["frames"]:
        raise ValueError(
            f"Unexpected frame count {written}. Expected {plan['frames']}."
        )


def write_wav(path, arr):
    with wave.open(str(path), "wb") as f:
        f.setparams((2, 2, RATE, 0, "NONE", ""))
        f.writeframes((np.clip(arr, -1.0, 1.0) * 32766).astype("<i2").tobytes())


def audio_tracks(plan, clips, music, opt, folder):
    step = RATE // FPS
    mix = np.zeros((plan["frames"] * step, 2), dtype=np.float32)
    speech = opt["mode"] == "speech"
    if speech or music is None:
        missing = set()
        for shot in plan["shots"]:
            a, n = shot["at"] * step, shot["frames"] * step
            take = audio(
                clips[shot["clip"]], n / RATE, shot["start"], optional=True, channels=2
            )[:n].copy()
            if not len(take):
                missing.add(shot["clip"] + 1)
                continue
            fade = min(RATE // 140, len(take) // 2)
            if fade:
                edge = np.linspace(0, 1, fade)[:, None]
                take[:fade] *= edge
                take[-fade:] *= edge[::-1]
            mix[a : a + len(take)] = take
        if missing:
            plan["notes"].append(
                f"No audio in clips {sorted(missing)}. Used silence for these sections."
            )
    if opt["captions"] == "whisper":
        write_wav(folder / "voice.wav", mix)
    if music is not None:
        track = music[: len(mix)].copy()
        n = min(len(track), RATE // 2)
        if n:
            track[-n:] *= np.linspace(1, 0, n)[:, None]
        mix[: len(track)] += track * (0.13 if speech else 0.92)
    mix /= max(1.0, float(np.max(np.abs(mix))) / 0.98)
    write_wav(folder / "mix.wav", mix)


def render(style, clips, out, settings=None, song=None, srt=None, report=print):
    if style.get("schema") != SCHEMA:
        raise ValueError("Relearn this profile with the current version.")
    opt = options(settings or {})
    if opt["captions"] == "whisper" and opt["mode"] == "montage" and song:
        raise ValueError(
            "Montage music replaces dialogue. Use talking-head mode for automatic captions or load an SRT."
        )
    if opt["captions"] == "srt" and not srt:
        raise ValueError("Select a matching SRT file.")
    out = Path(out)
    if (
        out.suffix.lower() != ".mp4"
        or any(out.with_suffix(e).exists() for e in (".mp4", ".json", ".srt"))
        or out.exists()
    ):
        raise ValueError(
            "Choose a new .mp4 filename. Existing files will be preserved."
        )
    out.parent.mkdir(parents=True, exist_ok=True)
    plan, music = build(style, clips, song, opt, report)
    plan["settings"] = opt
    plan["clips"] = [Path(c).name for c in clips]
    plan["soundtrack"] = Path(song).name if song else None
    with tempfile.TemporaryDirectory(dir=out.parent) as d:
        tmp = Path(d)
        report("Mixing audio")
        audio_tracks(plan, clips, music, opt, tmp)
        caption = None
        if opt["captions"] != "off":
            report(
                "Preparing captions. First automatic use downloads the speech model."
            )
            text = (
                transcribe(tmp / "voice.wav")
                if opt["captions"] == "whisper"
                else subtitles(srt)
            )
            caption = tmp / "caption.srt"
            caption.write_text(text, encoding="utf8")
        video_track(plan, clips, style, opt, tmp / "video.mp4", report)
        report("Finishing MP4")
        finish(
            tmp / "video.mp4",
            tmp / "mix.wav",
            tmp / "final.mp4",
            style,
            caption,
            opt["lower"],
        )
        (tmp / "final.mp4").replace(out)
        if caption:
            caption.replace(out.with_suffix(".srt"))
        save_json(out.with_suffix(".json"), plan)
    return plan
