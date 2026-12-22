"""Build an edit decision list in integral frames. No input files are modified."""

import itertools
import math
import random

import numpy as np

from .media import FPS, RATE, accents, audio, speech_intervals
from .style import analyze, predict


def example(style, t, rng):
    rows = sorted(style["samples"], key=lambda s: abs(s["t"] - t))
    return rng.choice(rows[: min(24, max(1, math.ceil(len(rows) * 0.09)))])


def grid(style, total, hits, sync, tempo, rng):
    cursor, slots = 0, []
    weight = {
        "auto": style["sync"] if style.get("sync") is not None else 0.5,
        "off": 0,
        "on": 1,
    }[sync]
    while cursor < total:
        t = cursor / total
        sample = example(style, t, rng)
        seconds = (
            predict(style, t) * np.clip(sample["ratio"], 0.56, 1.8) ** 0.55 / tempo
        )
        boundary = min(total, cursor + max(8, round(seconds * FPS)))
        if boundary < total and weight > 0 and hits:
            best = round(min(hits, key=lambda b: abs(b * FPS - boundary)) * FPS)
            if (
                best >= cursor + 8
                and best <= total - 8
                and abs(best - boundary) <= weight * min(9, seconds * FPS * 0.4)
            ):
                boundary = best
        if total - boundary < 8:
            boundary = total
        slots.append((boundary - cursor, sample))
        cursor = boundary
    return slots


def effects(opt, ex, count, has_music):
    zoom = {"auto": ex["zoom"], "off": 0.0, "in": 0.115, "out": -0.115}[opt["zoom"]]
    ramp = {"auto": ex["ramp"], "off": 0.0, "up": 0.66, "down": -0.66}[opt["ramp"]]
    if opt["mode"] == "speech":
        return zoom, 0.0, "cut", 0
    mode = opt["transition"] if opt["transition"] != "auto" else ex["kind"]
    length = min(round((ex["blend"] or 0.24) * FPS), count // 3)
    # Preserve the source sound of each slice when there is no backing track.
    return zoom, (ramp if has_music else 0.0), mode, length if mode != "cut" else 0


def place(info, used, last, count, sample, rng):
    """Prefer clean moving windows, avoid prior intervals and embedded cuts."""
    duration = count / FPS
    best, choice = -1e9, None
    for i, row in enumerate(info):
        if row["duration"] + 1e-5 < duration:
            continue
        cuts = np.array([s["start"] for s in row["shots"][1:]])
        windows = row["windows"]
        end = row["duration"] - duration
        for pos, m, lum, detail in windows[:: max(1, len(windows) // 240)]:
            start = max(0.0, min(end, pos - duration * 0.35))
            overlaps = sum(
                max(0.0, min(b, start + duration) - max(a, start)) for a, b in used[i]
            )
            hidden = int(
                ((cuts > start + 0.08) & (cuts < start + duration - 0.08)).sum()
            )
            score = (
                0.16 * math.log1p(detail)
                - abs(math.log1p(m) - math.log1p(sample["motion"])) * 0.52
                - (2 if lum < 14 or lum > 243 else 0)
                - 4 * hidden
                - 14 * overlaps / duration
                - (1.5 if i == last else 0)
                - 0.25 * len(used[i])
                + rng.random() * 0.25
            )
            if score > best:
                best, choice = score, (i, start, overlaps > 0.06, hidden)
    if choice is None:
        raise ValueError(
            "No clip can fill this shot. Add a longer clip or increase pacing."
        )
    return choice


def build(style, clips, song, opt, report=print):
    rng = random.Random(opt["seed"])
    target = round(opt["seconds"] * FPS)
    notes = []
    if not style["cuts"]:
        notes.append("No cuts were found in the examples. Pacing uses take lengths.")
    rows = []
    for i, path in enumerate(clips, 1):
        report(f"Scanning footage {i} of {len(clips)}")
        rows.append(analyze(path, raw=True))
    if not rows:
        raise ValueError("Choose one or more clips to edit.")
    music = audio(song, target / FPS, channels=2) if song else None
    if song and len(music) < target * RATE // FPS - RATE // 10:
        notes.append(
            "The soundtrack ends early. The rest of the music track will be silent."
        )
    hits = accents(music.mean(axis=1), RATE) if song else []
    plan = []
    cursor = 0

    def add(i, start, count, sample):
        nonlocal cursor
        z, r, k, n = effects(opt, sample, count, bool(song))
        plan.append(
            {
                "clip": i,
                "start": round(start, 5),
                "at": cursor,
                "frames": count,
                "zoom": z,
                "ramp": r,
                "transition": k,
                "blend": n,
            }
        )
        cursor += count

    if opt["mode"] == "speech":
        for i, (path, info) in enumerate(zip(clips, rows)):
            if cursor >= target:
                break
            spans = [(0.0, info["duration"])]
            if opt["trim"]:
                signal = audio(path, info["duration"], optional=True)
                if len(signal):
                    spans = speech_intervals(signal)
                else:
                    notes.append(f"Clip {i + 1} has no readable audio. Kept the take.")
            for start, end in spans:
                count = min(target - cursor, round((end - start) * FPS))
                if count >= 2:
                    add(i, start, count, example(style, cursor / target, rng))
                if cursor >= target:
                    break
        if cursor < target:
            notes.append(
                "The dialogue was shorter than the target. The edit ends with the last take."
            )
    else:
        if not song and opt["ramp"] not in ("off", "auto"):
            notes.append("Ramps need a music track. Kept source audio at normal speed.")
        windows = [[] for _ in rows]
        longest = max(math.floor(row["duration"] * FPS + 0.00001) for row in rows)
        last = -1
        repeats, embedded = 0, 0
        for count, sample in grid(style, target, hits, opt["sync"], opt["tempo"], rng):
            while count:
                n = min(longest, count)
                if 0 < count - n < 6:
                    n = count // 2
                i, start, overlap, hidden = place(rows, windows, last, n, sample, rng)
                windows[i].append((start, start + n / FPS))
                repeats += int(overlap)
                embedded += hidden
                add(i, start, n, sample)
                last = i
                count -= n
        if repeats:
            notes.append(
                f"Shots with some repeated footage · {repeats}. Add longer takes for more variety."
            )
        if embedded:
            notes.append(f"{embedded} extra cuts remain inside the selected footage.")
    if not plan:
        raise ValueError("No playable shots in the selected takes.")
    plan[-1].update(transition="cut", blend=0)
    for a, b in itertools.pairwise(plan):
        a["blend"] = min(a["blend"], b["frames"] // 3)
    return {
        "fps": FPS,
        "frames": cursor,
        "shots": plan,
        "notes": notes,
        "accents": hits,
        "input_colors": [r["lab"] for r in rows],
    }, music
