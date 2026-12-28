"""Exact per-source rejection witnesses and an interior certificate for points."""

from itertools import islice
from operator import le


def _messages(phrases, rows):
    rejected_by, reserve = {}, {}
    lookup = rejected_by.get
    passed = []
    for source, text in rows:
        witness = lookup(source)
        if witness is not None and witness in text:
            passed.append(False)
            continue
        other = reserve.get(source)
        if other is not None and other in text:
            rejected_by[source], reserve[source] = other, witness
            passed.append(False)
            continue
        for phrase in phrases:
            if phrase in text:
                # A single outlier need not displace a recurring witness.
                if witness is None:
                    rejected_by[source] = phrase
                else:
                    reserve[source] = phrase
                passed.append(False)
                break
        else:
            passed.append(True)
    return tuple(passed)


def _points(planes, rows):
    # Every plane with nonnegative offset contains the origin. Intersect
    # their origin-centred inscribed disks using exact integer distances.
    radius2 = None
    for a, b, c in planes:
        if c < 0:
            radius2 = -1
            break
        norm2 = a*a + b*b
        if norm2:
            bound = c*c // norm2
            if radius2 is None or bound < radius2:
                radius2 = bound
    if radius2 is None:
        return (True,) * len(rows)

    rejected_by, reserve = {}, {}
    lookup = rejected_by.get
    passed = []
    for source, (x, y) in rows:
        witness = lookup(source)
        if witness is not None:
            a, b, c = witness
            if a*x + b*y > c:
                passed.append(False)
                continue
        if radius2 >= 0 and x*x + y*y <= radius2:
            passed.append(True)
            continue
        other = reserve.get(source)
        if other is not None:
            a, b, c = other
            if a*x + b*y > c:
                rejected_by[source], reserve[source] = other, witness
                passed.append(False)
                continue
        for plane in planes:
            a, b, c = plane
            if a*x + b*y > c:
                if witness is None:
                    rejected_by[source] = plane
                else:
                    reserve[source] = plane
                passed.append(False)
                break
        else:
            passed.append(True)
    return tuple(passed)


def _demands(caps, rows):
    # Probe a short prefix for acceptance. For mostly passing input let
    # all(map(...)) handle the remaining comparisons without a Python loop.
    rejected_by, reserve = {}, {}
    lookup = rejected_by.get
    passed = []
    stream = iter(rows)
    for part in (islice(stream, 8), stream):
        for source, values in part:
            j = lookup(source)
            if j is not None and values[j] > caps[j]:
                passed.append(False)
                continue
            other = reserve.get(source)
            if other is not None and values[other] > caps[other]:
                rejected_by[source], reserve[source] = other, j
                passed.append(False)
                continue
            for i, limit in enumerate(caps):
                if values[i] > limit:
                    if j is None:
                        rejected_by[source] = i
                    else:
                        reserve[source] = i
                    passed.append(False)
                    break
            else:
                passed.append(True)
        if len(passed) == 8 and sum(passed) >= 6:
            passed.extend(all(map(le, values, caps)) for _, values in stream)
            break
    return tuple(passed)


def competitor(payload):
    operation, rules, rows = payload
    if not rules:
        return (True,) * len(rows)
    if operation == "message":
        return _messages(rules, rows)
    if operation == "point":
        return _points(rules, rows)
    if operation == "demand":
        return _demands(rules, rows)
    raise ValueError(operation)
