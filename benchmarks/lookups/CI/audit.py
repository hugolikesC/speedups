"""Deterministic differential tests for independent range-minimum engines."""

from random import Random


_LIMIT = 10**9


def _scan(spec, request, counts):
    """Scan in original-index order. Only a strict decrease moves the winner."""
    answers = []
    for left, right in request:
        if left == right:
            counts["empty_intervals"] += 1
            answers.append((None, None))
            continue
        best = left
        tied = False
        for i in range(left + 1, right):
            if spec[i] < spec[best]:
                best, tied = i, False
            elif spec[i] == spec[best]:
                tied = True
        counts["tied_intervals"] += int(tied)
        answers.append((spec[best], best))
    return tuple(answers)


def _check(reply, expected, request, where):
    if type(reply) is not tuple or len(reply) != len(expected):
        raise AssertionError(f"{where} expected a tuple of {len(expected)} pairs")
    for pos, (got, want) in enumerate(zip(reply, expected)):
        if (type(got) is not tuple or len(got) != 2
                or type(got[0]) is not type(want[0])
                or type(got[1]) is not type(want[1])):
            raise AssertionError(
                f"{where} item {pos} {request[pos]} expected exact types for {want}"
            )
        if got != want:
            raise AssertionError(
                f"{where} item {pos} {request[pos]} expected {want}, got {got}"
            )


def _edges(n):
    m = n // 2
    return ((n, n), (0, n), (n - 1, n), (0, 0), (0, 1), (m, m),
            (0, m), (m, n), (0, n - 1), (1, n), (0, n))


def _trial(make, counts, label, x, y, batches):
    # Batches fit both specs. Only a fixed number of replies outlive their calls.
    saved = []

    def ask(engine, spec, side, request, keep=False):
        counts["requests"] += 1
        counts["empty_requests"] += int(not request)
        counts["intervals"] += len(request)
        where = f"{label} {side} call {counts['requests']}"
        expected = _scan(spec, request, counts)
        result = engine.apply(request)
        _check(result, expected, request, where)
        if keep:
            saved.append((result, expected, request, where))

    def revisit(stage):
        for result, expected, request, where in saved:
            _check(result, expected, request, f"{where} saved {stage}")
            counts["saved_checks"] += 1

    hot = _edges(len(x))
    other = hot if len(x) == len(y) else _edges(len(y))
    a = make(x)
    ask(a, x, "A", (), keep=True)
    ask(a, x, "A", hot, keep=True)
    b = make(y)
    ask(b, y, "B", other, keep=True)
    ask(a, x, "A", hot)
    ask(a, x, "A", hot)
    ask(b, y, "B", ())
    ask(b, y, "B", ((0, 0), (len(y), len(y)), (0, 0)))
    ask(b, y, "B", other)
    ask(a, x, "A", ((0, len(x)),))
    ask(b, y, "B", ((len(y) - 1, len(y)),) * 80)

    batches = iter(batches)
    first = next(batches)
    ask(a, x, "A", first, keep=True)
    ask(b, y, "B", first, keep=True)
    for batch in batches:
        ask(a, x, "A", batch)
        ask(b, y, "B", batch)

    ask(b, y, "B", first[::-1])
    ask(a, x, "A", first)
    ask(b, y, "B", tuple((l, r) for l, r in first))
    ask(a, x, "A", tuple(reversed(hot)))
    ask(a, x, "A", hot)
    ask(a, x, "A", tuple((l, r) for l, r in hot))
    ask(b, y, "B", other)
    revisit("after replay")

    # Overlap two lifetimes on exactly the same spec, then retire the older one.
    c = make(x)
    ask(c, x, "C", ((0, len(x)),))
    ask(c, x, "C", hot, keep=True)
    ask(a, x, "A", ())
    del a
    revisit("after dropping A")
    ask(b, y, "B", other)
    ask(c, x, "C", hot)
    del b, c
    revisit("after dropping all engines")
    counts["engines"] += 3


def _boundaries(n):
    # Move both query endpoints around aligned cuts, including the last partial block.
    batch = []
    width = 1
    while width <= n:
        for k in (width, (n // 2 // width) * width, (n // width) * width):
            if 0 < k < n:
                lo, hi = max(0, k - width), min(n, k + width)
                batch.extend(((k - 1, k + 1), (lo, hi), (lo + 1, hi - 1),
                              (lo, k), (k, hi)))
        for size in (width - 1, width, width + 1):
            if size <= n:
                end = n - size
                for left in (0, min(1, end), end // 2, end):
                    batch.append((left, left + size))
        if len(batch) >= 80:
            yield tuple(batch[:80])
            del batch[:80]
        width *= 2
    if batch:
        yield tuple(batch)


def _draw(rng, stop):
    # Use only Random.random()'s version-stable stream.
    return int(rng.random() * stop)


def _mixed(rng, n, rounds):
    sizes = (80, 1, 2, 0, 7, 15, 16, 17, 31, 32, 33, 63, 64, 65, 79)
    for turn in range(rounds):
        size = sizes[turn] if turn < len(sizes) else _draw(rng, 81)
        batch = []
        for i in range(size):
            a, b = _draw(rng, n + 1), _draw(rng, n + 1)
            if i % 8 == 1:
                batch.append(batch[0])
            elif i % 8 == 2:
                batch.append((a, a))
            elif i % 8 == 3:
                batch.append((a, min(n, a + _draw(rng, 18))))
            else:
                batch.append((min(a, b), max(a, b)))
        yield tuple(batch)


def exercise(make) -> dict[str, int]:
    """Raise on a mismatch and otherwise return integer coverage counts."""
    counts = dict(engines=0, requests=0, empty_requests=0, intervals=0,
                  empty_intervals=0, tied_intervals=0, saved_checks=0)

    # Complementary base-three words cover every array over {-1, 0, 1} up to n=4.
    for n in range(1, 5):
        spans = tuple((l, r) for l in range(n + 1) for r in range(l, n + 1))
        for code in range((3**n + 1) // 2):
            x = tuple(code // 3**i % 3 - 1 for i in range(n))
            y = tuple(-v for v in x)
            _trial(make, counts, f"tiny n={n} code={code}", x, y,
                   (spans, spans[::-1], spans))

    for power in range(1, 13):
        for n in (2**power - 1, 2**power, 2**power + 1):
            up = tuple(range(_LIMIT - n + 1, _LIMIT + 1))
            down = tuple(-v for v in up)
            _trial(make, counts, f"ramps n={n}", up, down, _boundaries(n))
            cuts = (0, n // 4, n // 2 - 1, n // 2, 3 * n // 4, n - 1)
            dips = tuple(-_LIMIT if i in cuts else i % 7 for i in range(n))
            _trial(make, counts, f"ties n={n}", (_LIMIT,) * n, dips, _boundaries(n))

    for seed in (1, 2):
        rng = Random(seed)
        for n in (3, 6, 11, 23, 47, 97, 193, 389, 769, 1024, 2053, 4097):
            m = n + _draw(rng, 12)
            x = tuple(_draw(rng, 9) - 4 for _ in range(n))
            y = tuple(_draw(rng, 2 * _LIMIT + 1) - _LIMIT for _ in range(m))
            _trial(make, counts, f"mixed seed={seed} n={n} m={m}", x, y,
                   _mixed(rng, n, 96 if n == 1024 else 15))
    return counts
