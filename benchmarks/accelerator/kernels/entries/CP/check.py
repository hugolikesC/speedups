"""Small differential tests against fresh, independent frame evaluation."""

from random import Random

from kernel import make


_BIG = (1 << 157) + 19
_FIELDS = ("a", "b", "c", "d", "e", "f")


def plain(x):
    return (x // 3) * (1 + x % 5) - 7


def watched(x, read):
    if x % 11 == 0:
        return x
    name = _FIELDS[(x + read("route")) % 6]
    value = read(name)
    if value % 2:
        return x + read(name) * read("extra")
    return x - value


def post(raw):
    return raw // 5


def exact(got, want):
    assert type(got) is tuple and all(type(x) is int for x in got)
    assert got == want, (got, want)


def verify(fn, initial, k, cap, stream):
    fields = None if initial is None else initial.copy()
    engine = make(fn, post, initial, k, cap)
    assert fields == initial
    saved = []
    total = 0
    for items, changes in stream:
        original = changes.copy()
        if fields is None:
            values = [post(fn(x)) for x in items]
        else:
            fields.update(changes)
            values = [post(fn(x, fields.__getitem__)) for x in items]
        if k is None:
            expected = tuple(values)
        else:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            expected = tuple(order[:k])
        got = engine.apply(items, changes)
        exact(got, expected)
        assert original == changes
        saved.append((got, expected, changes, original))
        total += len(items)
    for got, expected, changes, original in saved:
        exact(got, expected)
        assert changes == original
    return total


def example():
    def choose(x, read):
        if x == 0:
            return 0
        if x < 0:
            return read("other")
        return read("b") if read("switch") else read("a")

    fields = {"a": 23, "b": -26, "other": 21, "switch": 0}
    items = (1, -2, 1, 0, 2)
    all_values = make(choose, post, fields, None, 8)
    top = make(choose, post, fields, 2, 8)
    fields["a"] = -_BIG  # The two instances must own their initial values.
    saved = all_values.apply(items, {})
    ranked = top.apply(items, {})
    exact(saved, (4, 4, 4, 0, 4))
    exact(ranked, (0, 1))
    exact(all_values.apply(items, {"switch": 1}), (-6, 4, -6, 0, -6))
    exact(top.apply(items, {"switch": 1}), (1, 3))
    exact(saved, (4, 4, 4, 0, 4))
    exact(ranked, (0, 1))
    return 20


def history(seed, k, watch):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    def change(replacements):
        return replacements if watch else {}

    # Disjoint rewrites with broad edits.
    for t in range(7):
        row = tuple(100 * t + pick(50) for _ in range(18))
        yield row, change({f: t + i for i, f in enumerate(_FIELDS)})

    # One local field or position edit at a time. Some edits change the
    # branch that controls whether the next evaluation uses "extra".
    row = list(range(-5, 7)) + [0, 1, 1, _BIG, -_BIG, 2]
    for step in range(12):
        if not watch or step % 4 == 3:
            row[pick(len(row))] = pick(21) - 10
        yield tuple(row), change({_FIELDS[step % 6]: step + 1})
    for _ in range(5):
        yield tuple(row), change({"a": 7})

    # One unrelated frame followed by exact restoration. Then repeat
    # without restoring all fields, so forgotten readers would be stale.
    other = tuple(900 + i for i in range(18))
    yield other, change({"route": 5, "a": 99})
    yield tuple(row), change({"route": 0, "a": 7})
    yield other, change({"extra": -_BIG, "b": 45})
    yield tuple(row), change({"b": 8})
    for _ in range(4):
        pivot = 1 + pick(17)
        row = row[pivot:] + row[:pivot]
        yield tuple(row), change({_FIELDS[pick(6)]: pick(9)})

    # Vary frame sizes, including empty maps and oversized repeated keys.
    for size in (0, 1, 7, 14, 24, 6, 19, 18, 2, 0, 15, 24):
        size = max(k or 0, size)
        items = tuple(pick(8) - 4 for _ in range(size))
        updates = {f: pick(13) - 6 for f in _FIELDS if pick(2)}
        if pick(3) == 0:
            updates["route"] = pick(4)
        yield items, change(updates)


def compact():
    def no_reads(x, read):
        return -x

    stream = [((v,) * 9, {}) for v in (1, 1, 2, -3, -3, 4, 4)]
    total = verify(no_reads, {}, 9, 1, stream)
    total += verify(no_reads, {}, None, 0, [((), {})] + stream)
    # Fixed small distinct domain, changing positions and multiplicities.
    init = dict.fromkeys(_FIELDS, 0)
    init.update(route=0, extra=2)
    for k in (None, 1, 4):
        edits = []
        for j in range(22):
            items = tuple((i + j) % 3 for i in range(5 + j % 5))
            edits.append((items, {_FIELDS[j % 6]: j}))
        total += verify(watched, init, k, 3, edits)
    return total


def transitions():
    # Build from reorders without any field changes. Now introduce an edit,
    # switch read branches, exceed the key budget and revert or persist.
    init = dict.fromkeys(_FIELDS, 0)
    init.update(route=0, extra=2)
    row = tuple(range(1, 10))
    rotated = row[2:] + row[:2]
    outside = tuple(range(100, 113))
    edits = [
        (row, {}), (rotated, {}), (row, {}),
        (row, {"a": 1, "extra": -100}), (row, {"extra": _BIG}),
        (row, {"a": 2}), (row, {"extra": 0}),
        (row, {"route": 2}), (row, {"route": 0}),
        (outside, {"route": 3}), (row, {"route": 0}),
        (rotated, {"b": 7}), (rotated, {"extra": -3}),
        (outside, {"route": 2}), (outside, {"route": 4}),
        (row, {}), (rotated, {"b": 0}), (row, {"c": -3}),
        (row + row, {}), (row, {}), (row, {"extra": _BIG}),
        (row, {"route": 1}), (row, {"route": 2}),
    ]
    return sum(verify(watched, init, k, 9, edits) for k in (None, 1, 3, 9))


def main():
    total = example() + compact() + transitions()
    for seed in (1, 2):
        for watch in (False, True):
            for k in (None, 1, 2, 7):
                for capacity in (0, 1, 7, 16, 64):
                    initial = None
                    if watch:
                        initial = dict.fromkeys(_FIELDS, 0)
                        initial.update(route=0, extra=2)
                        old = initial.copy()
                    total += verify(watched if watch else plain, initial, k, capacity,
                                    history(seed, k, watch))
                    if watch:
                        assert old == initial
    assert 50000 < total < 80000


if __name__ == "__main__":
    main()
