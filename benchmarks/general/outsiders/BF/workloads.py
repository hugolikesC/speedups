"""Forecast page writes from the acquisition schedule of a test stand."""

from bisect import bisect_right
from itertools import accumulate
from random import Random


def label():
    return (
        "Data recorder page use over sustained test stand runs",
        "Data recorder page use during short calibration bursts",
    )


def cases(seed):
    random_value = Random(seed).random

    def draw(limit):
        return int(random_value() * limit)

    def cycle():
        # One status record, then four scans of the active channel banks.
        status = 8 + 4 * draw(4)
        banks = bytes(4 + 2 * (4 + draw(11)) for _ in range(1 + draw(3)))
        return bytes((status,)) + banks * 4

    initial = 2 * draw(257)
    runs = tuple((30 + draw(31), cycle()) for _ in range(6))
    remaining = sum(count for count, _ in runs)
    bursts = []
    while remaining:
        count = min(remaining, 1 + draw(8))
        bursts.append((count, cycle()))
        remaining -= count

    return {
        "ordinary": ("pack", 512, initial, runs),
        "adverse": ("pack", 512, initial, tuple(bursts)),
    }


def special(payload):
    """Advance by whole pages using the legal record boundaries in one cycle."""
    kind, capacity, used, batches = payload
    if kind != "pack":
        raise ValueError(kind)
    answers = []
    writes = 0
    for copies, word in batches:
        period = sum(word)
        end = copies * period
        # Stream offset zero is the first byte of this batch. The open page
        # can already contain bytes from the preceding batch.
        start = -used
        if start + capacity < end:
            offsets = list(accumulate(word, initial=0))
            seen = {}
            while start + capacity < end:
                whole, room = divmod(start + capacity, period)
                phase = offsets[bisect_right(offsets, room) - 1]
                start = whole * period + phase
                writes += 1
                if start + capacity >= end:
                    break

                # Every new page starts empty. Repeating the offset within
                # the cycle repeats the same sequence of page boundaries.
                prior = seen.get(phase)
                if prior is None:
                    seen[phase] = start, writes
                else:
                    old_start, old_writes = prior
                    stride = start - old_start
                    # Leave at least one byte for the final open page.
                    laps = (end - start - 1) // stride
                    start += laps * stride
                    writes += laps * (writes - old_writes)

        used = end - start
        answers.append((used, writes))
    return tuple(answers)
