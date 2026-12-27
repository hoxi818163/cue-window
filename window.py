"""Audit a cue against decoded presentation instants. All indices start at zero."""
import argparse
from bisect import bisect_left
from fractions import Fraction
import json
from math import ceil
from pathlib import Path


def validate(start, end):
    if not (type(start) is type(end) is int and 0 <= start < end):
        raise ValueError("Need 0 <= start_ms < end_ms as integer milliseconds")


def uniform(start, end, fps, count):
    validate(start, end)
    fps = Fraction(fps)
    if fps <= 0 or type(count) is not int or count < 0:
        raise ValueError("Invalid rate or frame count")
    return tuple(min(count, ceil(t * fps / 1000)) for t in (start, end))


def timeline(probe, origin_ticks):
    """Build once per video. Keep elapsed times in exact milliseconds."""
    stream, = probe["streams"]
    unit = Fraction(stream["time_base"]) * 1000
    pts = [frame.get("pts") for frame in probe["frames"]]
    if unit <= 0 or not pts or type(origin_ticks) is not int:
        raise ValueError("Expected a positive time base, frames and edit origin")
    if any(type(t) is not int for t in pts):
        raise ValueError("Missing or non-integer PTS")
    if any(a >= b for a, b in zip(pts, pts[1:])):
        raise ValueError("Review duplicate or nonmonotone PTS before sampling")
    return tuple((tick - origin_ticks) * unit for tick in pts)


def locate(times, start, end):
    validate(start, end)
    return bisect_left(times, start), bisect_left(times, end)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("probe_json", type=Path)
    p.add_argument("origin_ticks", type=int)
    p.add_argument("start_ms", type=int)
    p.add_argument("end_ms", type=int)
    a = p.parse_args()
    try:
        times = timeline(json.loads(a.probe_json.read_text()), a.origin_ticks)
        i, j = locate(times, a.start_ms, a.end_ms)
    except (ValueError, KeyError, TypeError, AttributeError, ZeroDivisionError, OSError) as e:
        p.error(str(e))
    print(json.dumps(dict(first=i, stop=j, samples=j-i)))
