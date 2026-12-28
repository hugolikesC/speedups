"""Edit a chain of independent byte transformations and return every snapshot."""

from functools import lru_cache, reduce
from random import Random


def label():
    return (
        "Shortcut layout edits in a key remapping script",
        "Revised deliveries and demand across a fleet of stock bins",
        "Conditional style toggles for illustration layers",
        "Key remapping edits jumping between distant rules",
    )


def _setup(payload):
    kind, source, program, edits = payload
    identity = bytes(range(256))
    if kind == "keys":
        def build(pair):
            return bytes.maketrans(pair, pair[::-1])
    elif kind == "stock":
        def build(delta):
            if delta > 0:
                return identity[delta:] + b"\xff" * delta
            return b"\0" * (-delta) + identity[:256 + delta]
    elif kind == "layers":
        states = int.from_bytes(identity, "little")

        def build(rule):
            condition, toggle = rule
            # The condition bit is off and on in alternating runs of width w.
            w = 1 << condition
            pattern = (bytes(w) + bytes([1 << toggle]) * w) * (128 // w)
            return (states ^ int.from_bytes(pattern, "little")).to_bytes(256, "little")
    else:
        raise ValueError(kind)

    # No compiled commands survive this job.
    resolve = lru_cache(maxsize=64)(build)
    return source, list(map(resolve, program)), edits, resolve, identity


def direct(payload):
    """Apply the script in sequence using the built-in byte translator."""
    source, maps, edits, resolve, _ = _setup(payload)
    answers = [reduce(bytes.translate, maps, source)]
    for slot, command in edits:
        new = resolve(command)
        if maps[slot] == new:
            answers.append(answers[-1])
        else:
            maps[slot] = new
            answers.append(reduce(bytes.translate, maps, source))
    return tuple(answers)


def _tree(source, maps, edits, resolve, identity, answers):
    """Keep one composed map per interval of a complete binary tree."""
    size = 1 << (len(maps) - 1).bit_length()
    tree = [identity] * size + maps + [identity] * (size - len(maps))
    for i in range(size - 1, 0, -1):
        tree[i] = tree[i + i].translate(tree[i + i + 1])
    answers.append(source.translate(tree[1]))
    for slot, command in edits:
        i = size + slot
        new = resolve(command)
        if tree[i] == new:
            answers.append(answers[-1])
            continue
        tree[i] = new
        while i > 1:
            left = i & -2
            i >>= 1
            tree[i] = tree[left].translate(tree[left + 1])
        answers.append(source.translate(tree[1]))
    return tuple(answers)


def strong(payload):
    """Update a root path in logarithmic work independent of edit locality."""
    source, maps, edits, resolve, identity = _setup(payload)
    if not maps:
        return (source,)
    return _tree(source, maps, edits, resolve, identity, [])


def optimized(payload):
    """Reuse prefix and suffix compositions around the previous edited rule."""
    source, maps, edits, resolve, identity = _setup(payload)
    n = len(maps)
    if not n:
        return (source,)

    # At cursor j, entries 0..j are prefixes and j+1..n are suffixes.
    # Prefixes operate directly on short inputs, otherwise on the alphabet.
    short = len(source) <= 256
    cache = [identity] * (n + 1)
    cache[0] = source if short else identity
    for i in range(n - 1, 0, -1):
        cache[i] = maps[i].translate(cache[i + 1])
    cursor = 0
    first = cache[0].translate(maps[0]).translate(cache[1])
    answers = [first if short else source.translate(first)]
    jump = 2 * (n - 1).bit_length()
    remaining = iter(edits)
    for slot, command in remaining:
        new = resolve(command)
        if maps[slot] == new:
            answers.append(answers[-1])
            continue
        maps[slot] = new
        if abs(slot - cursor) > jump:
            # The tree's initial answer belongs to the just-applied edit.
            del cache
            return _tree(source, maps, remaining, resolve, identity, answers)
        while cursor < slot:
            cache[cursor + 1] = cache[cursor].translate(maps[cursor])
            cursor += 1
        while cursor > slot:
            cache[cursor] = maps[cursor].translate(cache[cursor + 1])
            cursor -= 1
        result = cache[slot].translate(new).translate(cache[slot + 1])
        answers.append(result if short else source.translate(result))
    return tuple(answers)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def command(kind):
        if kind == "keys":
            a = pick(94)
            b = (a + 1 + pick(93)) % 94
            return bytes((33 + min(a, b), 33 + max(a, b)))
        if kind == "stock":
            return (1 + pick(7)) * (1 if pick(2) else -1)
        test = pick(8)
        return test, (test + 1 + pick(7)) % 8

    def job(kind, data, depth, count, span):
        current = [command(kind) for _ in range(depth)]
        initial = tuple(current)
        edits = []
        slot = 0
        for t in range(count):
            if span is None:
                slot = (depth - 6 if t % 2 else 0) + pick(6)
            elif pick(3) == 0:
                slot = min(span - 1, max(0, slot + (1 if pick(2) else -1)))
            new = command(kind)
            while new == current[slot]:
                new = command(kind)
            edits.append((slot, new))
            current[slot] = new
        return kind, data, initial, tuple(edits)

    keys = list(range(33, 127))
    for i in range(len(keys) - 1, 0, -1):
        j = pick(i + 1)
        keys[i], keys[j] = keys[j], keys[i]
    return {
        "first": job("keys", bytes(keys), 64, 128, 8),
        "second": job("stock", bytes(32 + pick(192) for _ in range(80)), 128, 96, 12),
        "third": job("layers", bytes(pick(256) for _ in range(144)), 64, 120, 10),
        "adverse": job("keys", bytes(reversed(keys)), 64, 48, None),
    }
