"""Forecast pending work in a bounded queue of shipping label jobs."""

from math import isqrt
from random import Random


def label():
    return ("Revise release waves and printer capacity for a four-hour shift",
            "Adjust four isolated events in a full day of label printing")


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def plan(cycles, sparse):
        rules = tuple(range(-36, 37, 4))
        # Each two-minute cycle first submits jobs, then services the queue.
        codes = []
        for cycle in range(cycles):
            peak = 15 <= cycle % 30 < 25
            arriving = 5 + pick(5) if peak else 1 + pick(4)
            capacity = 3 + pick(3)
            codes.extend((9 + arriving, 9 - capacity))

        if sparse:
            # One exception in each quarter, reported out of calendar order.
            quarters = [0, 1, 2, 3]
            width = len(codes) // 4
            positions = [quarters.pop(pick(len(quarters))) * width + pick(width)
                         for _ in range(4)]
        else:
            # Review the order forecast, then review station staffing.
            positions = [2 * i for i in range(cycles) if pick(3) == 0]
            positions.extend(2 * i + 1 for i in range(cycles) if pick(5) == 0)

        opening = 32 + pick(120)
        edits = []
        for pos in positions:
            # A correction adds or removes one bundle of four jobs.
            old = codes[pos]
            change = 1 if old < len(rules) - 1 and pick(2) else -1
            edits.append((pos, old + change, opening))
        return "charge", rules, tuple(codes), None, tuple(edits)

    return {"ordinary": plan(120, False), "adverse": plan(240, True)}


def _summary(events):
    """Return delta, lower and upper for a clamped translation."""
    delta = lower = 0
    upper = 255
    for step in reversed(events):
        delta += step
        if delta >= upper:
            return 0, upper, upper
        if delta + 255 <= lower:
            return 0, lower, lower
        if delta > lower:
            lower = delta
        elif delta + 255 < upper:
            upper = delta + 255
    return delta, lower, upper


def special(payload):
    """Replay current charge schedules via compact summaries of short blocks."""
    _, rules, timeline, _, edits = payload
    width = isqrt(len(timeline))
    blocks = [list(map(rules.__getitem__, timeline[i:i + width]))
              for i in range(0, len(timeline), width)]
    summaries = list(map(_summary, blocks))
    answers = []
    for pos, code, level in edits:
        which, offset = divmod(pos, width)
        changed = blocks[which]
        amount = rules[code]
        if changed[offset] != amount:
            changed[offset] = amount
            summaries[which] = _summary(changed)
        for delta, low, high in summaries:
            level += delta
            if level < low:
                level = low
            elif level > high:
                level = high
        answers.append(level)
    return tuple(answers)
