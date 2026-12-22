"""Import final-timeline SRT files or create short captions from local speech."""

import re
from pathlib import Path

import numpy as np

from .media import audio, run, source


def stamp(time):
    ms = round(max(time, 0) * 1000)
    return (
        f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
    )


def transcribe(wav):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise ValueError(
            "Install the optional caption engine first. Run enable-captions.bat or pip install faster-whisper."
        )
    model = WhisperModel("base", device="cpu", compute_type="int8")
    speech = audio(wav, 181, rate=16000)
    segments, _ = model.transcribe(
        speech, word_timestamps=True, vad_filter=True, beam_size=3
    )
    blocks = []
    for segment in segments:
        words = []
        for word in segment.words or []:
            if words and (
                word.start - words[-1].end > 0.35
                or len(words) >= 5
                or word.end - words[0].start > 2.1
            ):
                blocks.append(
                    (
                        words[0].start,
                        words[-1].end,
                        "".join(w.word for w in words).strip(),
                    )
                )
                words = []
            words.append(word)
        if words:
            blocks.append(
                (words[0].start, words[-1].end, "".join(w.word for w in words).strip())
            )
        elif not segment.words:
            blocks.append((segment.start, segment.end, segment.text.strip()))
    if not blocks:
        raise ValueError("No speech detected. Try an SRT file or switch captions off.")
    return (
        "\n\n".join(
            f"{i}\n{stamp(a)} --> {stamp(b)}\n{text}"
            for i, (a, b, text) in enumerate(blocks, 1)
        )
        + "\n"
    )


def subtitles(path):
    text = Path(path).read_text(encoding="utf-8-sig").strip()
    if not re.search(r"\d+:\d\d:\d\d[,.]\d+\s*-->\s*\d+:\d\d:\d\d[,.]\d+", text):
        raise ValueError("Provide UTF-8 SRT subtitles timed to the final edit.")
    return text + "\n"


def finish(video, wav, out, style, caption_file, lower):
    args = source(video) + source(wav) + ["-map", "0:v:0", "-map", "1:a:0"]
    if caption_file:
        band = style.get("caption") or [0.78, 0.052]
        margin = round(
            288 * (1 - (0.78 if lower else np.clip(band[0], 0.48, 0.89))) - 7
        )
        size = round(np.clip(band[1] * 350, 16, 25))
        fmt = (
            f"FontName=Arial,FontSize={size},Bold=1,Outline=1.75,Shadow=0,"
            f"Alignment=2,MarginV={margin},MarginL=10,MarginR=10"
        )
        args += [
            "-vf",
            f"subtitles=caption.srt:force_style='{fmt}'",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
        ]
    else:
        args += ["-c:v", "copy"]
    run(
        args
        + [
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(Path(out).resolve()),
        ],
        cwd=video.parent,
    )
