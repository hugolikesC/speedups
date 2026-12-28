"""Pack anchored callout boxes on the side rails of an illustrated guide."""

from bisect import bisect_left
from random import Random


def label():
    return ("Reflow callouts as captions change beside individual diagrams",
            "Preview section-wide line spacing across many diagram margins")


def _boxes(rails, first, stop, leading):
    return tuple((j, (anchor, lines * leading + 3))
                 for j in range(first, stop) for anchor, lines in rails[j])


def _guide(pick, bulk):
    count = 4 * (12 + pick(4)) if bulk else 24 + pick(9)
    inset = tuple(6 + pick(10) for _ in range(count))
    rails = []
    for _ in range(count):
        anchor = pick(16)
        notes = []
        for _ in range(5 + pick(4) if bulk else 9 + pick(6)):
            notes.append((anchor, 1 + pick(3)))
            anchor += 8 + pick(34)
        rails.append(notes)
    start = _boxes(rails, 0, count, 11)
    edits = []
    if bulk:
        # Select a range of chapters and try several line spacings.
        chapter = count // 4
        for _ in range(4):
            length = 2 + pick(2)
            lo = chapter * pick(5 - length)
            hi = lo + chapter * length
            pos = sum(map(len, rails[:lo]))
            leading = 9 + pick(3)
            for adjustment in (0, 2, 4, 3, 1):
                block = _boxes(rails, lo, hi, leading + adjustment)
                edits.append((pos, len(block), block))
    else:
        for _ in range(26 + pick(9)):
            j = pick(count)
            notes = rails[j]
            pos = sum(map(len, rails[:j]))
            action = pick(6)
            if action == 0 or not notes:
                anchor = pick(320)
                i = bisect_left(notes, (anchor,))
                notes.insert(i, (anchor, 1 + pick(3)))
                remove = 0
            elif action == 1:
                i = pick(len(notes))
                del notes[i]
                edits.append((pos + i, 1, ()))
                continue
            else:
                i = pick(len(notes))
                anchor, lines = notes[i]
                notes[i] = (anchor, 2 if lines != 2 else 1 + 2 * pick(2))
                remove = 1
            anchor, lines = notes[i]
            edits.append((pos + i, remove, ((j, (anchor, lines * 11 + 3)),)))
    return "schedule", inset, start, tuple(edits)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(n * draw())

    return {"ordinary": _guide(pick, False), "adverse": _guide(pick, True)}


def _ordered(events, left, right):
    for slot, _ in events:
        if slot < left:
            return False
        left = slot
    return left <= right


def _apply(kind, state, events):
    out = []
    if kind == "schedule":
        for slot, (anchor, height) in events:
            bottom = state[slot]
            bottom = (bottom if bottom > anchor else anchor) + height
            state[slot] = bottom
            out.append(bottom)
    elif kind == "stock":
        for slot, delta in events:
            value = state[slot] + delta
            if value >= 0:
                state[slot] = value
            out.append(state[slot])
    elif kind == "paint":
        for slot, (color, alpha) in events:
            old = state[slot]
            value = 0
            for shift in (16, 8, 0):
                a, b = (old >> shift) & 255, (color >> shift) & 255
                value = (value << 8) | ((a * (255 - alpha) + b * alpha + 127) // 255)
            state[slot] = value
            out.append(value)
    else:
        raise ValueError(kind)
    return out


def special(payload):
    kind, initial, events, edits = payload
    tape = list(events)
    state = list(initial)
    after = _apply(kind, state, tape)
    versions = [(tuple(after), tuple(state))]
    limit = len(initial)
    grouped = _ordered(tape, -1, limit)
    for pos, remove, incoming in edits:
        if not remove and not incoming:
            versions.append(versions[-1])
            continue
        stop = pos + remove
        left = tape[pos - 1][0] if pos else -1
        right = tape[stop][0] if stop < len(tape) else limit
        grouped = grouped and _ordered(incoming, left, right)
        if grouped:
            low = min(tape[pos][0] if remove else limit,
                      incoming[0][0] if incoming else limit)
            high = max(tape[stop - 1][0] if remove else -1,
                       incoming[-1][0] if incoming else -1)
            # Only the highest affected rail can continue into the suffix.
            end = bisect_left(tape, (high + 1,), stop) if right == high else stop
            state[low:high + 1] = initial[low:high + 1]
            if left == low:
                state[low] = after[pos - 1]
            patch = _apply(kind, state, incoming)
            if end > stop:
                patch.extend(_apply(kind, state, tape[stop:end]))
            after[pos:end] = patch
            tape[pos:stop] = incoming
        else:
            tape[pos:stop] = incoming
            state = list(initial)
            after = _apply(kind, state, tape)
        versions.append((tuple(after), tuple(state)))
    return tuple(versions)
