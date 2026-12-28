"""Estimate per-file storage blocks for batches of local source index jobs."""

from functools import cache
from random import Random


def label():
    return "Source index block requests"


def score(item):
    """Byte count for one serialized file index, before block rounding."""
    size = item >> 32
    symbols = (item >> 16) & 65535
    breaks = item & 65535
    offset = 2 if size < 65536 else 4
    return 32 + (breaks + 2) * offset + symbols * (8 + 2 * offset)


def post(value):
    return (value + 1023) // 1024


def _blocks(item):
    """Combine layout and rounding, in units of one offset."""
    symbols = (item >> 16) & 65535
    breaks = item & 65535
    if item < (1 << 48):
        return (breaks + 6 * symbols + 529) >> 9
    return (breaks + 4 * symbols + 265) >> 8


def special(payload):
    """Memoize final answers locally and bypass on sustained cold traffic."""
    _, frames = payload
    lookup = cache(_blocks)
    previous_misses = cold = bypass = 0
    answers = []
    for _, items in frames:
        if bypass:
            answers.append(tuple(map(_blocks, items)))
            bypass -= 1
            continue

        answers.append(tuple(map(lookup, items)))
        misses = lookup.cache_info().misses
        added = misses - previous_misses
        cold = cold + 1 if 4 * added >= 3 * len(items) else 0
        if cold == 2:
            bypass = 4
            cold = 0
        if bypass or misses >= 4096:
            lookup.cache_clear()
            misses = 0
        previous_misses = misses
    return tuple(answers)


def _metadata(pick, large):
    breaks = 1200 + pick(4300) if large else 20 + pick(550)
    columns = 24 + pick(48)
    size = breaks * columns + pick(columns)
    symbols = 1 + breaks // (2 + pick(10)) + pick(5)
    return size, symbols, breaks


def _edit(pick, stats):
    size, symbols, breaks = stats
    added = pick(8)
    return (size + 1 + pick(12) + 36 * added,
            symbols + (pick(2) if added else 0), breaks + added)


def _pack(stats):
    size, symbols, breaks = stats
    return (size << 32) | (symbols << 16) | breaks


def _local_build(pick):
    # Related source units include a common header chain. Some also use
    # a small feature-specific chain before their private header.
    shared = [_metadata(pick, pick(8) == 0) for _ in range(32)]
    features = [tuple(_metadata(pick, False) for _ in range(1 + pick(3)))
                for _ in range(4)]
    private = [_metadata(pick, False) for _ in range(24)]
    source = [_metadata(pick, True) for _ in range(24)]
    extra = [features[pick(4)] if pick(3) == 0 else () for _ in source]
    unit = pick(len(source))
    frames = []
    for frame in range(28):
        if frame:
            if pick(4) == 0:
                i = pick(len(shared))
                shared[i] = _edit(pick, shared[i])
            else:
                source[unit] = _edit(pick, source[unit])
        requests = []
        for _ in range(5 + pick(2)):
            requests.extend(_pack(meta) for meta in shared)
            requests.extend(_pack(meta) for meta in extra[unit])
            requests.append(_pack(private[unit]))
            requests.append(_pack(source[unit]))
            unit = (unit + 1) % len(source)
        frames.append(((), tuple(requests)))
    return (), tuple(frames)


def _bulk_import(pick):
    # Independent packages share a short runtime preamble but have their
    # own generated declarations and source units.
    common = tuple(_metadata(pick, False) for _ in range(2))
    frames = []
    for _ in range(28):
        requests = []
        for _ in range(5 + pick(2)):
            requests.extend(_pack(meta) for meta in common)
            for _ in range(25 + pick(13)):
                requests.append(_pack(_metadata(pick, pick(3) == 0)))
            requests.append(_pack(_metadata(pick, True)))
        frames.append(((), tuple(requests)))
    return (), tuple(frames)


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    return {"ordinary": _local_build(pick), "adverse": _bulk_import(pick)}
