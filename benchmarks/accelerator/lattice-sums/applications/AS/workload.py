"""Measure how much of the next printed label a wrapping seam covers.

A synthetic wrapping machine feeds a fixed length of printed film per
wrap. Labels repeat at a constant pitch. Each seam may cover the rest of
its starting label. The report totals the millimetres that spill onto
the next label across all wraps.

Coordinates are integer millimetres from the start of the film. A seam
starting at s occupies [s, s + width). Floor division by pitch assigns
the first and last covered millimetres to label numbers y and z. Using
s + width - 1 for the last one gives no spill on an exact end tie.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    pitch = rng.choice((80, 90, 100, 110, 120))
    # Each extra feed is coprime to every pitch. One cycle of 80 to
    # 120 wraps visits every starting millimetre exactly once. At least
    # seven wraps spill, each separated from the next by a clean wrap.
    feed = rng.randint(2, 4) * pitch + rng.choice((29, 31, 37, 41, 43, 47))
    start = rng.randrange(pitch)
    width = rng.randint(8, 20)
    first = (feed, start, pitch)
    last = (feed, start + width - 1, pitch)

    # For a crossing, subtract the boundary (y + 1)*pitch from the
    # exclusive seam end. The seam is always shorter than one pitch.
    spill = (start + width - pitch, feed, -pitch, 0, 0, 0, 0, 0, 0, 0)
    return n, first, "<", last, spill, (0,) * 10


def direct(n, left, rel, right, yes, no):
    """Track the start within a label and add the overhang on each wrap."""
    feed, phase, pitch = left
    width = right[1] - phase + 1
    last_clean_start = pitch - width
    advance = feed % pitch
    covered = 0
    for x in range(n):
        if phase > last_clean_start:
            covered += phase - last_clean_start
        phase += advance
        if phase >= pitch:
            phase -= pitch
    return covered
