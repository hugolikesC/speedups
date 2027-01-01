"""A long match can finish a staircase of shorter matches at the same byte.

Stopping at the first terminal can lose proper suffixes. Stopping at a
previously seen suffix too early can hide a new longer match. The files
change which steps occur, repeat endpoints and split terms at boundaries.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    alphabet = [c for c in range(1, 253) if c not in (10, 13)]

    # Grow the matched suffix one step at a time. The last staircase
    # reaches 1024 bytes. The missing extension is split across two files.
    for period, start, step, count in ((1, 1, 1, 320), (3, 5, 1, 162), (17, 4, 17, 61)):
        tile = bytes(rng.sample(alphabet, period))
        base = (tile * (1024 // period + 1))[-1023:] + b"\x00"
        steps = [base[-(start + i * step):] for i in range(count)]
        top = steps[-1]
        split = rng.randrange(1, len(top))
        missing = b"\xff" + top[1:]
        terms = steps + [missing, steps[0], top, steps[count // 2]]
        rng.shuffle(terms)
        climb = b"\xfe".join(steps)
        if len(climb) < 24000:
            climb += b"\xfe" + b"\xfe".join(reversed(steps))
        files = (top[:split], top[split:], climb, b"", top, missing[:1], missing[1:])
        yield files, tuple(terms)

    # The two interleaved staircases overlap at every byte of a long run.
    pair = bytes(rng.sample(alphabet, 2))
    run = pair * 108
    endings = (run, run[::-1])
    terms = [s[-n:] for n in range(1, len(run) + 1) for s in endings]
    terms.extend((run, pair, pair[:1] * 2))
    files = (run[:-1], pair * 7000, pair[::-1] * 6900, run[1:], pair)
    yield files, tuple(terms)

    # Two branches share the bottom 80 steps. Each prefixed branch is
    # also a nonterminal prefix of an absent query, even at end of file.
    tail = bytes(rng.sample(alphabet, 80))
    a, b = rng.sample(alphabet, 2)
    tips = (bytes([a]) * 96 + tail, bytes([b]) * 96 + tail)
    terms = [tail[-n:] for n in range(2, 81)]
    for tip in tips:
        terms.extend(tip[-n:] for n in range(81, 177))
        terms.append(b"\xfd" + tip + b"\xff")
    left, right = (b"\xfd" + tip for tip in tips)
    files = (tail, left * 80, right * 80, left + right, right + left, b"")
    yield files, tuple(terms)

    # A different maximum suffix in each row changes hundreds of duplicate
    # output bits. Include duplicate misses and a row with no input.
    top = bytes(rng.sample(alphabet, 26))
    steps = [top[-n:] for n in range(1, 27)]
    queries = steps + [b"\xff\xfe"]
    terms = [queries[i % len(queries)] for i in range(4096)]
    rng.shuffle(terms)
    files = [b""] + [(steps[i % 26] + b"\xfe") * 40 for i in range(63)]
    yield tuple(files), tuple(terms)
