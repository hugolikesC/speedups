"""Rehearse the pace display for checkpoint timing at a running event."""

from functools import cache
from random import Random


def label():
    return "Running event checkpoint pace sheets"


def score(item):
    """Average pace in completed milliseconds per kilometre."""
    metres = item & 65535
    return (item >> 16) * 1000 // metres if metres else 0


def post(value):
    """Display seconds per kilometre, rounding a half second upward."""
    return (value + 500) // 1000


def _seconds(item):
    metres = item & 65535
    return ((item >> 16) + (metres >> 1)) // metres if metres else 0


def special(payload):
    """Reuse final values across edits and bypass the cache on cold runs."""
    _, frames = payload
    replay = cache(_seconds)
    replies = []
    hits = skip = 0
    gap = 1
    for _, items in frames:
        if skip:
            reply = tuple(map(_seconds, items))
            skip -= 1
        else:
            reply = tuple(map(replay, items))
            total = replay.cache_info().hits
            if replies and 2 * (total - hits) < len(items):
                skip = gap
                gap = min(8, gap * 2)
            else:
                gap = 1
            hits = total
        replies.append(reply)
    return tuple(replies)


def _crossings(metres, paces, pick):
    # Pace targets are seconds per kilometre, hence milliseconds per metre.
    # Vary the course conditions and the spread within the pacing groups.
    grade = pick(13) - 6
    return [metres * (pace + grade) + pick(6001) - 3000 for pace in paces]


def _sheet(mats, by_group):
    # A timing record carries raw elapsed milliseconds and distance in metres.
    rows = [[(elapsed << 16) | metres for elapsed in times]
            for metres, times in mats]
    if by_group:
        return tuple(item for column in zip(*rows) for item in column)
    return tuple(item for row in rows for item in row)


def _review(pick):
    paces = [235 + 15 * i + pick(8) for i in range(16)]
    mats = [(d, _crossings(d, paces, pick)) for d in range(1000, 10001, 1000)]
    by_group = False
    frames = [((), _sheet(mats, by_group))]
    for turn in range(1, 30):
        if turn % 9 == 0:
            # A missing intermediate mat reports between two existing mats.
            gaps = [i for i in range(1, len(mats)) if mats[i][0] - mats[i - 1][0] >= 800]
            i = gaps[pick(len(gaps))]
            d = (mats[i - 1][0] + mats[i][0]) // 2
            times = [(left + right) // 2 + pick(2001) - 1000
                     for left, right in zip(mats[i - 1][1], mats[i][1])]
            mats.insert(i, (d, times))
        elif turn % 7 == 0:
            by_group = not by_group
        elif turn % 5 == 0:
            # A course survey corrects a marker, leaving the readings intact.
            i = pick(len(mats) - 1)
            d, times = mats[i]
            shift = (1 + pick(20)) * (-1 if pick(2) else 1)
            mats[i] = d + shift, times
        elif turn % 6 == 0:
            # Adjust the start offset of one group throughout the course.
            j = pick(len(paces))
            offset = pick(8001) - 4000
            for _, times in mats:
                times[j] += offset
        else:
            times = mats[pick(len(mats))][1]
            times[pick(len(times))] += pick(5001) - 2500
        frames.append(((), _sheet(mats, by_group)))
    return (), tuple(frames)


def _heats(pick):
    # A control desk advances through separate start waves on the same course.
    frames = []
    for _ in range(30):
        paces = [225 + pick(281) for _ in range(13 + pick(7))]
        mats = [(d, _crossings(d, paces, pick)) for d in range(1000, 10001, 1000)]
        frames.append(((), _sheet(mats, False)))
    return (), tuple(frames)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    return {"ordinary": _review(pick), "adverse": _heats(pick)}
