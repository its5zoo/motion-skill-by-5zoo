"""Measure each reference once. Fit a compact, interpretable shot-duration model."""

import hashlib
import itertools
import json
import math
import os
import re
import tempfile
from pathlib import Path

import cv2 as cv
import numpy as np

from .media import accents, audio, frames

cv.setNumThreads(2)
HZ = 15
SCHEMA = 1
MODES = ["cut", "dissolve", "dip"]
SAFE_NAME = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,47}")


def save_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf8") as f:
            json.dump(obj, f, indent=2, allow_nan=False)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(2**20), b""):
            h.update(block)
    return h.hexdigest()


def caption_band(gray):
    # Bright connected components arranged like a row of letters.
    mask = cv.threshold(gray, 207, 255, cv.THRESH_BINARY)[1]
    _, _, stats, centers = cv.connectedComponentsWithStats(mask)
    ok = (
        (stats[:, 3] >= 3)
        & (stats[:, 3] <= 18)
        & (stats[:, 2] <= 20)
        & (stats[:, 4] >= 4)
    )
    for y in (65, 75, 85, 95, 105, 115):
        keep = ok & (np.abs(centers[:, 1] - y) <= 6)
        if keep.sum() >= 5 and np.ptp(centers[keep, 0]) > 28:
            return [
                float(np.median(centers[keep, 1]) / 128),
                float(np.median(stats[keep, 3]) / 128),
            ]
    return None


def flow(prev, gray):
    points = cv.goodFeaturesToTrack(
        prev, maxCorners=70, qualityLevel=0.025, minDistance=6
    )
    if points is None or len(points) < 7:
        return 0.0, 0.0
    new, status, err = cv.calcOpticalFlowPyrLK(
        prev, gray, points, None, winSize=(15, 15), maxLevel=2
    )
    if new is None:
        return 0.0, 0.0
    ok = (status.ravel() == 1) & (err.ravel() < 19)
    a, b = points[ok].reshape(-1, 2), new[ok].reshape(-1, 2)
    if len(a) < 6:
        return 0.0, 0.0
    speed = float(np.median(np.linalg.norm(b - a, axis=1)))
    mat, inliers = cv.estimateAffinePartial2D(a, b, ransacReprojThreshold=1.8)
    if mat is None or inliers.sum() < len(a) * 0.62:
        return speed, 0.0
    z = math.log(max(0.001, np.linalg.norm(mat[0, :2])))
    return speed, float(z) if abs(z) < 0.1 else 0.0


def boundaries(changes, lum, thumbs):
    """Pick isolated large changes, short linear blends and dips to black."""

    def diff(a, b):
        return float(cv.absdiff(thumbs[a], thumbs[b]).mean())

    x = np.asarray(changes)
    candidates = []
    for i in range(2, len(x) - 2):
        local = x[max(0, i - 7) : i + 8]
        if (
            x[i] >= 22
            and x[i] >= 2.25 * np.median(local)
            and x[i] == x[i - 2 : i + 3].max()
        ):
            candidates.append((float(x[i]), i, "cut", 0))
        if (
            lum[i] < 17
            and min(lum[i - 2], lum[i + 2]) > 46
            and lum[i] == min(lum[i - 2 : i + 3])
        ):
            candidates.append((300.0, i, "dip", 4 / HZ))
        if i < 4 or i >= len(x) - 4 or x[i] < 3:
            continue
        for k in (2, 3, 4):
            d = diff(i - k, i + k)
            if d < 32 or np.max(x[i - k + 1 : i + k + 1]) > d * 0.64:
                continue
            blend = cv.addWeighted(thumbs[i - k], 0.5, thumbs[i + k], 0.5, 0)
            err = cv.absdiff(thumbs[i], blend).mean()
            if err < 0.14 * d and min(diff(i - k, i), diff(i, i + k)) > 0.32 * d:
                candidates.append((float(d - err), i, "dissolve", 2 * k / HZ))
    result = []
    used = set()
    for _, i, mode, length in sorted(candidates, reverse=True):
        if i not in used and min(i, len(x) - i) >= 4:
            result.append((i, mode, length))
            used.update(range(i - 3, i + 4))
    return sorted(result)


def analyze(path, raw=False):
    # Small samples keep analysis independent of the input resolution.
    thumbs, change, lum, motions, scales, look, bands = [], [], [], [], [], [], []
    previous = None
    for i, frame in enumerate(frames(path, 192, 128, HZ)):
        gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
        t = cv.resize(frame, (24, 16), interpolation=cv.INTER_AREA)
        d = float(cv.absdiff(thumbs[-1], t).mean()) if thumbs else 0.0
        thumbs.append(t)
        change.append(d)
        lum.append(float(gray.mean()))
        m, z = flow(previous, gray) if previous is not None and d < 25 else (0.0, 0.0)
        motions.append(m)
        scales.append(z)
        previous = gray
        if i % 5 == 0:
            lab = cv.cvtColor(frame, cv.COLOR_BGR2LAB)
            avg, dev = cv.meanStdDev(lab)
            look.append(np.r_[avg.ravel(), dev.ravel()])
            band = caption_band(gray)
            if band:
                bands.append(band)
    n = len(lum)
    if n < 5:
        raise ValueError(
            f"{Path(path).name} has under a third of a second of readable video."
        )
    duration = n / HZ
    cuts = boundaries(change, lum, thumbs)
    marks = [0] + [item[0] for item in cuts] + [n]
    shots = []
    for j, (a, b) in enumerate(itertools.pairwise(marks)):
        v = np.asarray(motions[a + 1 : b])
        zoom = float(np.sum(scales[a + 1 : b]))
        if abs(zoom) < 0.045:
            zoom = 0.0
        ramp = 0.0
        if len(v) >= 8:
            early, middle, late = [np.median(k) for k in np.array_split(v, 3)]
            if max(early, late) > 1.2 and max(early, late) > 2.4 * max(0.35, middle):
                ramp = 0.6 if late > early else -0.6
        _, kind, span = cuts[j] if j < len(cuts) else (0, "cut", 0)
        shots.append(
            {
                "start": a / HZ,
                "seconds": (b - a) / HZ,
                "position": (a + b) / (2 * n),
                "zoom": float(np.clip(zoom, -0.24, 0.24)),
                "ramp": ramp,
                "motion": float(np.median(v)),
                "transition": kind,
                "blend": span,
            }
        )
    info = {
        "duration": duration,
        "shots": shots,
        "lab": np.median(look, axis=0).tolist(),
        "caption": np.median(bands, axis=0).tolist()
        if len(bands) > 0.09 * len(look)
        else None,
    }
    if raw:
        # One quality and motion observation per third of a second.
        info["windows"] = [
            [
                i / HZ,
                float(np.median(motions[i : i + 5])),
                float(np.mean(lum[i : i + 5])),
                float(cv.Laplacian(thumbs[i], cv.CV_32F).var()),
            ]
            for i in range(0, n, 5)
        ]
    else:
        hits = accents(audio(path, duration, rate=12000, optional=True), 12000)
        info["sync"] = None
        if hits and cuts:
            aligned = [min(abs(i / HZ - h) for h in hits) <= 0.085 for i, _, _ in cuts]
            info["sync"] = float(np.mean(aligned))
    return info


def basis(t):
    return np.r_[1.0, np.exp(-0.5 * ((np.linspace(0, 1, 7) - t) / 0.128) ** 2)]


def predict(profile, position):
    log_seconds = float(np.dot(profile["weights"], basis(position)))
    return float(np.exp(np.clip(log_seconds, np.log(0.28), np.log(20))))


def fit(rows):
    """Weighted ridge regression on log shot length. Each reference has equal total weight."""
    if not rows:
        raise ValueError("Choose at least one finished reference edit.")
    edited = [row for row in rows if len(row["shots"]) > 1]
    usable = edited or rows
    X, y, w = [], [], []
    for r in usable:
        for s in r["shots"]:
            X.append(basis(s["position"]))
            y.append(np.log(np.clip(s["seconds"], 0.28, 20.0)))
            w.append(1.0 / (len(usable) * len(r["shots"])))
    x, y, w = map(np.array, (X, y, w))
    penalty = np.diag([0.0] + [0.022] * 7)
    weights = np.linalg.solve(x.T @ (w[:, None] * x) + penalty, x.T @ (w * y))
    sync = [r["sync"] for r in rows if r["sync"] is not None]
    captions = [r["caption"] for r in rows if r["caption"]]
    events = [s for r in usable for s in r["shots"]]
    transitions = [s["transition"] for r in usable for s in r["shots"][:-1]]
    common = max(MODES, key=transitions.count)
    # Keep relative patterns as examples. No raw frames, speech or file paths.
    examples = []
    for row in usable:
        shots = row["shots"]
        for s in shots[:: max(1, math.ceil(len(shots) / 96))]:
            expected = predict({"weights": weights}, s["position"])
            examples.append(
                {
                    "t": round(s["position"], 5),
                    "ratio": round(s["seconds"] / expected, 4),
                    "zoom": s["zoom"],
                    "ramp": s["ramp"],
                    "motion": s["motion"],
                    "kind": s["transition"],
                    "blend": s["blend"],
                }
            )
    p = {
        "schema": SCHEMA,
        "sources": len(rows),
        "cuts": sum(len(r["shots"]) - 1 for r in rows),
        "weights": weights.tolist(),
        "samples": examples,
        "transition": common,
        "sync": float(np.mean(sync)) if sync else None,
        "color": np.median([r["lab"] for r in rows], axis=0).tolist(),
        "caption": np.median(captions, axis=0).tolist() if captions else None,
        "zoom_share": float(np.mean([s["zoom"] != 0 for s in events])),
        "ramp_share": float(np.mean([s["ramp"] != 0 for s in events])),
    }
    p["pace"] = [round(predict(p, t), 3) for t in np.linspace(0.05, 0.95, 10)]
    return p


def learn(paths, cache, report=print):
    cache = Path(cache)
    rows, seen = [], set()
    for index, path in enumerate(paths, 1):
        report(f"Studying reference {index} of {len(paths)}")
        key = digest(path)
        if key in seen:
            continue
        seen.add(key)
        saved = cache / f"v{SCHEMA}-{key}.json"
        if saved.exists():
            data = json.loads(saved.read_text(encoding="utf8"))
        else:
            data = analyze(path)
            save_json(saved, data)
        rows.append(data)
    return fit(rows)
