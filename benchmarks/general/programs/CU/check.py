"""Check the complete ordered answers and report logical work, without timing."""

from trial import cases, direct, label, optimized, strong


def valid(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for part in value:
            valid(part, depth + 1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    elif type(value) is str:
        assert value.isascii()
    else:
        assert type(value) in (bytes, bool, type(None))


def reference(tag, a, b, c):
    if tag == "openings":
        return sum(1 << j for j in range(47)
                   if (a >> j) & 3 == (b >> j) & 3 == (c >> j) & 3 == 3)
    if tag == "price":
        whole, fraction = divmod(a * (10000 - b), 10000)
        net = whole + (fraction >= 5000)
        return (net * (10000 + c) + 5000) // 10000
    assert tag == "path"
    return "/".join(("", a, b, c + ".html"))


def verify(payload):
    tag, rows, frames = payload
    valid(payload)
    original = repr(payload)
    assert len(original) < 2 ** 20
    expected = tuple(tuple(reference(tag, s[a], s[b], s[c]) for a, b, c in rows)
                     for s in frames)
    saved = [fn(payload) for fn in (optimized, strong, direct, optimized)]
    for answer in saved:
        assert answer == expected
        valid(answer)
        assert len(repr(answer)) < 2 ** 20
    assert repr(payload) == original
    return saved[0], expected


def edge_cases():
    for tag in ("price", "openings", "path"):
        verify((tag, (), ()))
        verify((tag, (), ((), ())))
    verify(("price", ((0, 1, 2),), ((1, 5000, 5000), (1, 5001, 5000))))
    verify(("openings", ((0, 0, 0), (0, 1, 0)),
            ((3 << 46, 0), (3 << 46, 3 << 46), (0, 0))))
    # All edit subsets, repeated references, identical rows and unused slots.
    rows = ((0, 0, 1), (2, 3, 4), (0, 0, 1), (2, 4, 0), (5, 1, 4))
    base = tuple("abcdefgh")
    frames = [base]
    for mask in range(256):
        frames.append(tuple(x.upper() if mask & (1 << j) else x
                            for j, x in enumerate(base)))
        frames.append(base)
    verify(("path", rows, tuple(frames)))
    # Exercise a sparse union, then a hot key, a dense replacement and a return.
    many = tuple((0, 1, j) for j in range(2, 14))
    x = tuple(range(14))
    y = x[:2] + (13, 14) + x[4:]
    verify(("openings", many, (x, y, (0xff,) + y[1:], x[::-1], x, x)))


def work(payload):
    """Count rows visited or recomputed from the input and selection rules."""
    _, rows, frames = payload
    n = len(rows)
    scanned = compared = linked = dense = 0
    built = strong_calls = n
    for old, new in zip(frames, frames[1:]):
        if old == new:
            continue
        scanned += n
        compared += len(new)
        changed = {i for i, (a, b) in enumerate(zip(old, new)) if a != b}
        affected = sum(any(i in changed for i in row) for row in rows)
        strong_calls += affected
        if 3 * len(changed) < len(new):
            linked = 3 * n
            if 2 * affected < n:
                built += affected
                continue
        built += n
        dense += 1
    return (n * len(frames), scanned, strong_calls, compared, linked, built, dense)


def check():
    labels = label()
    assert type(labels) is tuple and len(set(labels)) == len(labels) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels)
    edge_cases()
    first, second = cases(1), cases(2)
    held = []
    print("seed case answers strong_rows strong_calls input_checks links optimized_calls refills")
    for seed, jobs in ((1, first), (2, second)):
        assert type(jobs) is dict and tuple(jobs) == ("first", "second", "third", "adverse")
        assert jobs == cases(seed)
        for name, payload in jobs.items():
            assert first[name] != second[name]
            held.append(verify(payload))
            print(seed, name, *work(payload))
    assert all(answer == expected for answer, expected in held)
    assert first == cases(1) and second == cases(2)
    print("OK")


if __name__ == "__main__":
    check()
