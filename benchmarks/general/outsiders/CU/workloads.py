"""Hourly rainfall map coverage from half-hour gauge reports."""

from itertools import compress
from operator import ne
from random import Random


_DAY = (1 << 48) - 1


def label():
    return (
        "Revise hourly rainfall map coverage as late gauge reports arrive",
        "Rebuild rainfall map coverage for successive archive days",
    )


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    width, height = 10 + pick(3), 8 + pick(3)
    size = width * height
    triangles = []
    for y in range(height - 1):
        for x in range(width - 1):
            a = y * width + x
            b, c, d = a + 1, a + width, a + width + 1
            if pick(2):
                triangles.extend(((a, b, d), (a, d, c)))
            else:
                triangles.extend(((a, b, c), (b, d, c)))
    rows = tuple(triangles)

    def day():
        # Some gauges have one gap of one to three half-hour reports.
        masks = []
        for _ in range(size):
            available = _DAY
            if pick(5) < 2:
                count = 1 + pick(3)
                available ^= ((1 << count) - 1) << pick(49 - count)
            masks.append(available)
        return tuple(masks)

    start = day()
    received = list(start)
    pending = [i for i, mask in enumerate(start) if mask != _DAY]
    approved = [_DAY] * size
    ordinary = [start]
    for _ in range(15 + pick(6)):
        if pending and pick(4):
            for _ in range(min(len(pending), 1 + pick(4))):
                received[pending.pop(pick(len(pending)))] = _DAY
        else:
            # Review rejects one interval for neighboring gauges in a row.
            count = 1 + pick(5)
            first = pick(height) * width + pick(width - count + 1)
            keep = _DAY ^ (1 << pick(48))
            for i in range(first, first + count):
                approved[i] &= keep
        ordinary.append(tuple(r & q for r, q in zip(received, approved)))

    archive = tuple(day() for _ in range(16 + pick(6)))
    return {"ordinary": ("openings", rows, tuple(ordinary)),
            "adverse": ("openings", rows, archive)}


def _rebuild(rows, masks):
    return [(free := masks[a] & masks[b] & masks[c]) & (free >> 1)
            for a, b, c in rows]


def _coverage(rows, frames):
    snapshots = iter(frames)
    previous = next(snapshots, None)
    if previous is None:
        return ()

    # Each entry can be visited once per changed corner. The assignment
    # always reads all corners from the final snapshot, so repeats are safe.
    incident = [[] for _ in previous]
    for index, (a, b, c) in enumerate(rows):
        entry = index, a, b, c
        incident[a].append(entry)
        incident[b].append(entry)
        incident[c].append(entry)

    values = _rebuild(rows, previous)
    results = [tuple(values)]
    for masks in snapshots:
        changes = list(compress(incident, map(ne, previous, masks)))
        if not changes:
            results.append(results[-1])
            continue
        if sum(map(len, changes)) >= len(rows):
            values = _rebuild(rows, masks)
        else:
            for group in changes:
                for index, a, b, c in group:
                    free = masks[a] & masks[b] & masks[c]
                    values[index] = free & (free >> 1)
        results.append(tuple(values))
        previous = masks
    return tuple(results)


def special(payload):
    operation, rows, frames = payload
    if operation == "openings":
        return _coverage(rows, frames)
    if operation == "price":
        return tuple(tuple(
            (((s[a] * (10000 - s[b]) + 5000) // 10000) * (10000 + s[c]) + 5000) // 10000
            for a, b, c in rows) for s in frames)
    if operation == "path":
        return tuple(tuple("/" + "/".join((s[a], s[b], s[c])) + ".html"
                           for a, b, c in rows) for s in frames)
    raise ValueError(operation)
