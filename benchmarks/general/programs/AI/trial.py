"""Reuse exact state transitions even when earlier input histories differ."""

from random import Random


def _queue(waiting, data):
    total = 0
    for job in data:
        waiting -= job >> 4
        if waiting < 0:
            waiting = 0
        total += waiting
        waiting += (job & 15) + 1
    return waiting, total


def _wrap(column, data):
    breaks = 0
    for width in data:
        if not width:
            breaks += 1
            column = 0
        elif not column:
            column = width
        elif column + 1 + width <= 72:
            column += 1 + width
        else:
            breaks += 1
            column = width
    return column, breaks


def _pack(pending, data):
    color, count = pending
    out = bytearray()
    for pixel in data:
        if pixel == color and count < 255:
            count += 1
        else:
            if count:
                out.append(count)
                out.append(color)
            color, count = pixel, 1
    return (color, count), bytes(out)


def _report(state, parts):
    return sum(parts), state


def _flush(state, parts):
    color, count = state
    if count:
        parts.append(bytes((count, color)))
    return b"".join(parts)


def _operations(tag):
    if tag == "queue":
        return _queue, 0, _report
    if tag == "wrap":
        return _wrap, 0, _report
    if tag == "pack":
        return _pack, (0, 0), _flush
    raise ValueError(tag)


def direct(payload):
    tag, streams = payload
    step, initial, finish = _operations(tag)
    output = []
    for data in streams:
        state, part = step(initial, data)
        output.append(finish(state, [part]))
    return tuple(output)


def _shared_length(strings):
    lo, hi = min(strings), max(strings)
    for i, (a, b) in enumerate(zip(lo, hi)):
        if a != b:
            return i
    return len(lo)


def strong(payload):
    """Memoize duplicates and factor a common prefix and a common suffix."""
    tag, streams = payload
    step, initial, finish = _operations(tag)
    answers = dict.fromkeys(streams)
    if len(answers) <= 1:
        return direct((tag, tuple(answers))) * len(streams)
    left = _shared_length(answers)
    right = _shared_length([data[left:][::-1] for data in answers])
    sample = streams[0]
    before, head = step(initial, sample[:left])
    tail = sample[len(sample) - right:]
    suffixes = {}
    for data in answers:
        state, middle = step(before, data[left:len(data) - right])
        parts = [head, middle]
        if right:
            last = suffixes.get(state)
            if last is None:
                last = suffixes[state] = step(state, tail)
            state, part = last
            parts.append(part)
        answers[data] = finish(state, parts)
    return tuple(answers[data] for data in streams)


_BLOCK = 24
_LIMIT = 256


def optimized(payload):
    tag, streams = payload
    step, initial, finish = _operations(tag)
    cache = {}
    output = []
    cold = 0
    for data in streams:
        if cold < 0:
            state, part = step(initial, data)
            output.append(finish(state, [part]))
            cold += 1
            continue
        state = initial
        parts = []
        reused = False
        for i in range(0, len(data), _BLOCK):
            chunk = data[i:i + _BLOCK]
            key = state, chunk
            entry = cache.get(key)
            if entry is None:
                entry = step(state, chunk)
                if len(cache) == _LIMIT:
                    cache.clear()
                cache[key] = entry
            else:
                reused = True
            state, part = entry
            parts.append(part)
        output.append(finish(state, parts))
        # Sample again after a bounded pause, even if the workload changes.
        cold = 0 if reused else cold + 1
        if cold == 3:
            cold = -5
    return tuple(output)


def label():
    return ("Waiting time for revised service schedules",
            "Greedy line breaks for edited paragraphs",
            "Run-length encoding of recolored raster strips",
            "Waiting time for independent congested schedules")


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def job():
        return (pick(16) << 4) | pick(11)

    def word():
        return 0 if pick(13) == 0 else 1 + pick(12)

    def variants(base, replacement):
        versions = [base]
        for _ in range(13):
            changed = bytearray(base)
            for _ in range(1 + pick(3)):
                index = pick(len(base))
                changed[index] = replacement()
            versions.append(bytes(changed))
        versions.insert(5, versions[2])
        versions.append(versions[0])
        return tuple(versions)

    queue = bytes(job() for _ in range(288))
    paragraph = bytes(word() for _ in range(288))
    pixels = bytearray()
    while len(pixels) < 288:
        pixels.extend(bytes([pick(16)]) * (1 + pick(8)))
    noisy = tuple(bytes((pick(5) << 4) | (6 + pick(10)) for _ in range(288))
                  for _ in range(16))
    return {
        "first": ("queue", variants(queue, job)),
        "second": ("wrap", variants(paragraph, word)),
        "third": ("pack", variants(bytes(pixels[:288]), lambda: pick(16))),
        "adverse": ("queue", noisy),
    }
