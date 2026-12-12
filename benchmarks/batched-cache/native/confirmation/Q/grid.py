"""Deterministic capacity and list-boundary stress cases."""


def _number(key):
    return int(key)


def _ids(numbers):
    return [f"{n:05d}" for n in numbers]


def _cycle(width, laps, chunk):
    return [_ids(i % width for i in range(start, start + chunk))
            for start in range(0, width * laps, chunk)]


def _pulses(k, laps, singles):
    batches = []
    for lap in range(laps):
        row = _ids(range(k))
        if lap % 4 == 2:
            row[:0] = _ids([k + lap // 4])
        if singles:
            batches.extend([key] for key in row)
        else:
            batches.append(row)
    return batches


def _bursts(k, rounds):
    batches = [_ids(range(k))]
    start = k
    for _ in range(rounds):
        for width in (k - 1, k, k + 1):
            batches.append(_ids(range(start, start + width)))
            start += width
            # The last hot ID is newest again before the next burst.
            batches.append(_ids((k - 1, 0, k - 1)))
    return batches


def _cold(k, rounds):
    batches = []
    start = 0
    for _ in range(rounds):
        for width in (1, k - 1, k, k + 1, k // 2, k // 2):
            batches.append(_ids(range(start, start + width)))
            start += width
    return batches


def cases(k):
    """Yield ten (name, evaluate, batches) triples for the given capacity."""
    if type(k) is not int or k not in (16, 64, 256, 1024):
        raise ValueError("k must be 16, 64, 256 or 1024")
    laps = 4096 // k
    for label, width in (("below", k - 1), ("fit", k), ("over", k + 1)):
        yield f"q-{label}-single", _number, _cycle(width, laps, 1)

    width = k + 1
    yield "q-over-lap", _number, _cycle(width, laps, width)
    yield "q-over-wide", _number, _cycle(width, laps, width * (laps // 2))
    gaps = [[]]
    for _ in range(laps):
        gaps.append(_ids(range(width)))
        gaps.extend([] for _ in range(k // 4))
    yield "q-over-gaps", _number, gaps

    yield "q-pulse-single", _number, _pulses(k, laps, True)
    yield "q-pulse-lap", _number, _pulses(k, laps, False)
    yield "q-cold-bursts", _number, _bursts(k, laps // 4)
    yield "q-cold-only", _number, _cold(k, laps // 4)
