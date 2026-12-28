"""Minimum viewer revision at each checkpoint of a progressive drawing."""

from bisect import bisect_left, bisect_right
from random import Random


def label():
    return (
        "Viewer requirements as individual drawing paths are edited",
        "Viewer requirements after repeated imports of a complex drawing layer",
    )


def _draw(rng, size):
    return int(rng.random() * size)


def _path(rng):
    # One style command followed by a sequence of basic geometric commands.
    kind = _draw(rng, 10)
    if kind < 7:
        style = _draw(rng, 4)
    elif kind < 9:
        style = 4 + _draw(rng, 5)
    else:
        style = 9 + _draw(rng, 7)
    return bytes((style,)) + bytes(_draw(rng, 3) for _ in range(4 + _draw(rng, 12)))


def _drawing(rng):
    paths = [_path(rng) for _ in range(120)]
    original = b"".join(paths)
    edits = []
    for _ in range(22):
        action = _draw(rng, 8)
        remove_count = 0 if action == 0 else 1
        slot = _draw(rng, len(paths) + 1 - remove_count)
        start = sum(map(len, paths[:slot]))
        removed = len(paths[slot]) if remove_count else 0
        new = b"" if action == 1 else _path(rng)
        edits.append((start, start + removed, new))
        paths[slot:slot + remove_count] = [new] if new else []
    return "peak", 1, original, tuple(edits)


def _imports(rng):
    def layer(count):
        return b"".join(_path(rng) for _ in range(count))

    front = layer(12)
    imported = layer(95)
    original = front + imported + layer(14)
    edits = []
    for _ in range(14):
        replacement = layer(85 + _draw(rng, 26))
        edits.append((len(front), len(front) + len(imported), replacement))
        imported = replacement
    return "peak", 1, original, tuple(edits)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _drawing(rng), "adverse": _imports(rng)}


def _history(state, commands):
    """Fill each running maximum's interval from its leftmost occurrence."""
    end = len(commands)
    if state == 15:
        return bytes((state,)) * end
    if end <= 24:
        out = bytearray()
        for code in commands:
            if code > state:
                state = code
            out.append(state)
        return bytes(out)

    out = bytearray((state,)) * end
    for level in range(15, state, -1):
        first = commands.find(level, 0, end)
        if first >= 0:
            out[first:end] = bytes((level,)) * (end - first)
            end = first
            if not end:
                break
    return bytes(out)


def special(payload):
    tag, initial, original, edits = payload
    if tag != "peak":
        raise ValueError("expected a viewer revision stream")
    source = bytearray(original)
    trace = _history(initial, source)
    answers = [trace]
    for a, b, insert in edits:
        before = trace[a-1] if a else initial
        old = trace[b-1] if b else initial
        piece = _history(before, insert) if insert else b""
        new = piece[-1] if piece else before
        if new == old or b == len(trace):
            tail = trace[b:]
        elif new > old:
            stop = bisect_left(trace, new, b)
            tail = bytes((new,)) * (stop - b) + trace[stop:]
        else:
            # The next strict rise certifies the old and new states agree.
            stop = bisect_right(trace, old, b)
            tail = _history(new, source[b:stop]) + trace[stop:]
        source[a:b] = insert
        trace = b"".join((trace[:a], piece, tail))
        answers.append(trace)
    return tuple(answers)
