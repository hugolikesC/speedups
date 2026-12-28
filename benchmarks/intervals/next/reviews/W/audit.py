"""Differential audit of editable cut lists and repeated parts."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
import sys


class Opaque:
    """Only the application callbacks and the verifier read the payload."""

    __slots__ = ("data",)
    __hash__ = None

    def __init__(self, data):
        object.__setattr__(self, "data", data)

    def denied(self, *args):
        raise AssertionError("unexpected operation on opaque value")

    __eq__ = __ne__ = __lt__ = __bool__ = __getitem__ = __iter__ = denied
    __setattr__ = __delattr__ = __repr__ = denied


def size(part, capacity):
    if type(part) is Opaque:
        return part.data
    # A dedicated full strip is distinct from a one-unit cut.
    return capacity if part is True else part


def callbacks(capacity):
    def scan(piece, offset, used):
        assert type(piece) is tuple and piece
        assert type(offset) is int and type(used) is int
        material = cuts = waste = ordinal_sum = 0
        first = last = None
        for ordinal, part in enumerate(piece, 1):
            units = size(part, capacity)
            material += units
            if used + units > capacity:
                last = (offset + ordinal - 1, capacity - used)
                if not cuts:
                    first = last
                cuts += 1
                waste += capacity - used
                ordinal_sum += ordinal
                used = 0
            used += units
        return used, Opaque((len(piece), material, cuts, waste, first, last, ordinal_sum))

    def join(left, right):
        n, size_a, a, loss_a, first_a, last_a, ord_a = left.data
        m, size_b, b, loss_b, first_b, last_b, ord_b = right.data
        return Opaque((n + m, size_a + size_b, a + b, loss_a + loss_b,
                       first_a if a else first_b, last_b if b else last_a,
                       ord_a + ord_b + n * b))

    return scan, join, Opaque((0, 0, 0, 0, None, None, 0))


def replay(lengths, capacity, lo, hi, used):
    """Independent free-space model. Keep actual offcuts until reporting."""
    free = capacity - used
    offcuts = []
    for i in range(lo, hi):
        if lengths[i] > free:
            offcuts.append((i, free))
            free = capacity
        free -= lengths[i]
    return capacity - free, (
        hi - lo, sum(lengths[lo:hi]), len(offcuts), sum(x for _, x in offcuts),
        offcuts[0] if offcuts else None, offcuts[-1] if offcuts else None,
        sum(i - lo + 1 for i, _ in offcuts))


def identical_parts(lengths, capacity, index, count, used):
    """Closed form for the test fixture, even for the largest legal count."""
    unit = lengths[index]
    fit, first_loss = divmod(capacity - used, unit)
    material = count * unit
    if count <= fit:
        return used + material, (count, material, 0, 0, None, None, 0)
    per_strip, loss = divmod(capacity, unit)
    full, remaining = divmod(count - fit - 1, per_strip)
    cuts = full + 1
    # The first part on each fresh strip has ordinal fit+1+j*per_strip.
    ordinal_sum = cuts * (fit + 1) + per_strip * full * cuts // 2
    return (remaining + 1) * unit, (
        count, material, cuts, first_loss + full * loss, (index, first_loss),
        (index, loss if full else first_loss), ordinal_sum)


def same(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def verify(reply, expected, where):
    if expected is None:
        if reply is not None:
            raise AssertionError((where, "expected None from mutator"))
        return
    if type(reply) is not tuple or len(reply) != 2 or type(reply[1]) is not Opaque:
        raise AssertionError((where, "wrong pair or contribution type"))
    actual = reply[0], reply[1].data
    if not same(actual, expected):
        raise AssertionError((where, "expected", expected, "received", actual))


def exercise(name, base, candidate, items, capacity, width, requests):
    args = callbacks(capacity)
    options = dict(width=width, states=capacity + 1)
    engines = (base(items, *args, **options), candidate.make(base, items, *args, **options))
    lengths = [size(part, capacity) for part in items]
    counts, saved = Counter(), []
    for step, (op, *params) in enumerate(requests, 1):
        counts[op] += 1
        if op == "query":
            expected = replay(lengths, capacity, *params)
        elif op == "repeat":
            expected = identical_parts(lengths, capacity, *params)
        else:
            expected = None
            if op == "replace":
                for i, part in params[0]:
                    lengths[i] = size(part, capacity)
            else:
                assert op == "clear"
        for who, engine in zip(("base", "candidate"), engines):
            where = name, step, op, who
            reply = getattr(engine, op)(*params)
            verify(reply, expected, where)
            if expected is not None:
                saved.append((reply, expected, where))
    del engine, engines
    for reply, expected, where in reversed(saved):
        verify(reply, expected, where + ("saved",))
    print(name, dict(counts), "saved replies checked", len(saved))
    return counts


def ordinary(n):
    # Revisit a job, a section of it and a quote for a repeated part.
    yield "query", 0, n, 0
    for day in range(12):
        i = 23 * day + 9
        yield "query", i - 4, i + 121, day
        yield "repeat", i, 7 + day * 5, day
        yield "replace", ((i, Opaque(1 + day % 8)), (i + 2, Opaque(7)))
        yield "query", 0, n, 0
        yield "repeat", i, 7 + day * 5, day
        yield "query", i, n - 3, 4
        yield "query", 0, n, 0
        if day in (3, 8):
            yield "clear",


def adverse(n, w, capacity):
    # Mark two paths. Read only a subrange, edit a sibling and change
    # entry states before returning to the clipped whole-array root.
    yield "query", 0, n, 0
    yield "query", 0, n, 1
    yield "repeat", n - 1, 83, 1
    for j in range(8):
        i = 3 * w + j
        yield "replace", ((i, Opaque(4)), (n - 1, Opaque(2 + j)), (i, Opaque(1 + j)))
        yield "repeat", n - 1, 83, 1
        yield "query", i, i + 1, j
        yield "query", w, 5 * w, j
        yield "replace", ((i + w, Opaque(9 - j)),)
        yield "query", 1, n - 1, j
        yield "query", 0, n, j
        yield "query", 0, n, capacity - j
    # Four pending blocks lie below the reset threshold. Five cross it.
    for blocks in (4, 5):
        for i in range(blocks):
            yield "replace", ((i * w, Opaque(i + 1)),)
        yield "query", 0, n, 2
        yield "query", 0, n, 3

    # Change value type without changing ordinary Python equality.
    for part in (True, 1, True):
        yield "replace", ((7, part),)
        yield "repeat", 7, 13, 3
        yield "query", 0, n, 2
    yield "replace", ()
    yield "query", n, n, capacity
    yield "clear",
    # Start in different tails that merge into the same cycle, then
    # alternate long counts with short jumps and exceed both reply caches.
    yield "replace", ((7, Opaque(3)),)
    threshold = 2 * (capacity + 1)
    for state in (1, 5, 8, 3, 0, capacity, 2):
        for count in (threshold, threshold - 1, threshold + 1, 0, 1, 2, (1 << 63) - 1):
            yield "repeat", 7, count, state
    for i in range(131):
        yield "repeat", 7, 200 + i, 5
        yield "query", i, n - 2, i % (capacity + 1)
    yield "repeat", 7, 200, 5
    yield "query", 0, n - 2, 0
    yield "clear",
    # The same immutable item at different absolute offsets must still
    # produce distinct cut locations. Cycle through 65 atom positions.
    for _ in range(2):
        for i in range(65):
            yield "repeat", n - 100 + i, threshold, 0


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(original_path, candidate_path):
    base = load("reference_interval", original_path).Interval
    candidate = load("tested_candidate", candidate_path)
    regular = tuple(Opaque(1 + (i * 7 + i // 5) % 9) for i in range(413))
    total = exercise("ordinary", base, candidate, regular, 24, 16, ordinary(len(regular)))
    width = 37
    items = (Opaque(3),) * (19 * width + 5)
    total.update(exercise("adverse", base, candidate, items, 12, width, adverse(len(items), width, 12)))
    print("total operations per engine", sum(total.values()))


if __name__ == "__main__":
    main(*sys.argv[1:])
