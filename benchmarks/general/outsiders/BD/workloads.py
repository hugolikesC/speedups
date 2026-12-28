"""Score a rolling-ball arcade replay after edits to its event timeline."""

from random import Random


def label():
    return ("Correct individual throws in an arcade replay",
            "Compare alternate takes of whole segments in a practice session")


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    def segment():
        # Four ticks per second. Idle ticks do not end a streak.
        ticks = bytearray(b"." * (4 * (15 + pick(4))))
        i = pick(4)
        while i < len(ticks):
            ticks[i] = b"HHHMML"[pick(6)]
            i += 3 + pick(6)
        return bytes(ticks)

    initial = segment() + segment() + segment()
    timeline = bytearray(initial)
    corrections = []
    for _ in range(18 + pick(4)):
        action = pick(10)
        if action == 9:
            # Restore missing idle ticks.
            p, d, added = pick(len(timeline) + 1), 0, b"." * (1 + pick(3))
        elif action >= 7:
            gaps = [i for i, event in enumerate(timeline) if event == b"."[0]]
            p, d = gaps[pick(len(gaps))], 1
            # Supply a missed throw or trim a duplicated idle tick.
            added = bytes((b"HML"[pick(3)],)) if action == 7 else b""
        else:
            throws = [i for i, event in enumerate(timeline) if event != b"."[0]]
            p, d = throws[pick(len(throws))], 1
            # Correct a classification or remove a false detection.
            choices = b"HML".replace(timeline[p:p + 1], b"")
            added = bytes((choices[pick(2)],)) if action < 6 else b"."
        timeline[p:p + d] = added
        corrections.append((p, d, added))

    takes = [segment() for _ in range(3)]
    session = b"".join(takes)
    replacements = []
    for _ in range(18 + pick(4)):
        slot = pick(len(takes))
        start = sum(map(len, takes[:slot]))
        fresh = segment()
        replacements.append((start, len(takes[slot]), fresh))
        takes[slot] = fresh
    return {"ordinary": ("meter", initial, tuple(corrections)),
            "adverse": ("meter", session, tuple(replacements))}


def _score(data, marks, discard):
    # Each H has one set bit. Only L and M consume a zero byte.
    hits = int.from_bytes(data.translate(marks, discard), "big")
    pairs = hits & (hits >> 8)
    triples = pairs & (pairs >> 8)
    fours = pairs & (pairs >> 16)
    score = (2 * data.count(b"M") + 3 * hits.bit_count() + pairs.bit_count()
             + 2 * triples.bit_count() + 3 * fours.bit_count())
    streak = (hits & 1) + (pairs & 1) + (triples & 1)
    return score, streak


def _other(kind, data):
    """Direct compatibility scans for the two remaining operation codes."""
    total = state = 0
    if kind == "kits":
        start, fragile, paper, bubble, close, cancel = b"SFPBCX"
        for event in data:
            if event == start:
                state = 1
            elif event == fragile:
                state = 2
            elif event in (close, cancel):
                total += event == close and state == 3
                state = 0
            elif (state == 1 and event == paper) or (state == 2 and event == bubble):
                state = 3
    elif kind == "config":
        lf, slash, quote, comma = b'\n\\",'
        for event in data:
            if event == lf:
                state = 0
            elif state >= 2:
                state -= 2
            elif event == slash:
                state += 2
            elif event == quote:
                state ^= 1
            elif event == comma and state == 0:
                total += 1
    else:
        raise ValueError(kind)
    return total, state


def special(payload):
    kind, initial, edits = payload
    data = bytearray(initial)
    if kind == "meter":
        marks = bytearray(256)
        marks[ord("H")] = 1
        discard = bytes(range(256)).translate(None, b"LMH")
        results = [_score(data, marks, discard)]
        for p, d, added in edits:
            data[p:p + d] = added
            results.append(_score(data, marks, discard))
    else:
        results = [_other(kind, data)]
        for p, d, added in edits:
            data[p:p + d] = added
            results.append(_other(kind, data))
    return tuple(results)
