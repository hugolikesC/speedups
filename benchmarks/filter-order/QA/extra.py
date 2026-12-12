"""Independent, untimed audit of run((predicate, predicate, predicate), rows)."""
from itertools import permutations, product


class _Opaque:
    __slots__ = ()
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("inspected row equality")

    def __bool__(self):
        raise AssertionError("inspected row truth")


def _cases():
    # A bit denotes the answer of one of the three source predicates.
    # Prefix length k puts the first changed answer at zero-based index k.
    stream = (7, 6, 3, 5, 7, 0, 4, 2, 1, 7, 7, 7)
    pairs = tuple(v for pair in product(range(8), repeat=2) for v in pair)
    edges = (16, 32, 64, 95, 96, 97, 128, 192, 256)
    lengths = sorted({0, 1, 2, 3, 8} | {k+d for k in edges for d in (-1, 0, 1)})
    for order in permutations(range(3)):
        for n in lengths:
            yield "edge", order, (stream * (n//len(stream)+1))[:n]
        yield "pairs", order, pairs
        for k in (94, 95, 96, 97):
            yield "last-fail", order, (7,)*k + (6,)
            yield "last-pass", order, (0,)*k + (7,)
        for k in (95, 96, 97):
            yield "first-fail", order, (7,)*k + (6, 5, 3, 0, 7, 7, 7)
            yield "first-pass", order, (0,)*k + (7, 7, 6, 5, 3, 7)
            yield "change", order, (6,)*k + (5,)*41 + (3,)*55 + (7,)*17
        yield "long", order, (7,)*96 + (3,)*160 + (5,)*256 + (6,)*512 + (7,)
    for mask in range(8):
        yield "constant", (0, 1, 2), (mask,)*99
    for order in product(range(3), repeat=3):
        if len(set(order)) < 3:
            yield "shared", order, (7,)*96 + stream*4


def _require(ok, msg):
    if not ok:
        raise AssertionError(msg)


def _same(actual, expected):
    return (type(actual) is list and len(actual) == len(expected)
            and all(a is b for a, b in zip(actual, expected)))


def _exercise(run, masks, order, pool, offset, split):
    # Physical aliases share observations. In the split pass every occurrence
    # and every predicate slot gets an independent identity and limit of one.
    groups = (0, 1, 2) if split else order
    source = order if split else (0, 1, 2)
    multiplicity = tuple(groups.count(j) for j in range(3))
    required = sum(1 << j for j in set(order))
    records = {}
    rows, expected = [], []
    for i, mask in enumerate(masks):
        row = _Opaque() if split else pool[(mask+offset) % 8][(i//2) % 3]
        rows.append(row)
        if mask & required == required:
            expected.append(row)
        # Record format is [row, mask, positions, calls0, calls1, calls2].
        entry = records.setdefault(id(row), [row, mask, 0, 0, 0, 0])
        entry[2] += 1

    active = True
    foreign = False

    def instrument(j):
        bit = 1 << source[j]
        def predicate(row):
            nonlocal foreign
            if not active:
                raise AssertionError("predicate retained across batches")
            entry = records.get(id(row))
            if entry is None or entry[0] is not row:
                foreign = True
                raise AssertionError("foreign row")
            entry[3+j] += 1
            return bool(entry[1] & bit)
        return predicate

    tests = tuple(instrument(j) for j in range(3))
    preds = tuple(tests[j] for j in groups)
    original = rows.copy()
    try:
        actual = run(preds, rows)
    finally:
        active = False
    _require(not foreign, "foreign row")
    _require(_same(rows, original), "input positions changed")
    if not split:
        _require(all(len(row) == 0 for row in original), "row mutated")
    calls = 0
    for entry in records.values():
        _, mask, count, a, b, c = entry
        failed = 0
        for j, used in enumerate((a, b, c)):
            _require(used <= count*multiplicity[j], "slot limit exceeded")
            if not mask & (1 << source[j]):
                failed += used
        if mask & required == required:
            _require(a+b+c == count*3, "missing true evidence")
        else:
            _require(failed >= count, "missing false evidence")
        calls += a+b+c
    _require(_same(actual, expected), "wrong list, identity, selection or order")
    return len(expected), calls


def audit(run):
    """Return JSON-friendly audit counts or raise AssertionError on a violation."""
    # All these unhashable rows compare equal. They are deliberately falsey.
    # Rotate their answer mappings across calls to expose stale decisions.
    pool = [[[] for _ in range(3)] for _ in range(8)]
    batches = positions = accepted = shared = raw_calls = split_calls = 0
    for label, order, masks in _cases():
        for split in (False, True):
            try:
                n, calls = _exercise(run, masks, order, pool, batches, split)
            except Exception as exc:
                view = "slots" if split else "aliases"
                raise AssertionError(
                    f"{label} batch {batches}, n={len(masks)}, {order}, {view}: {exc}"
                ) from exc
            if split:
                split_calls += calls
            else:
                raw_calls += calls
        batches += 1
        positions += len(masks)
        accepted += n
        shared += len(set(order)) < 3
    return dict(batches_per_view=batches, positions_per_view=positions,
                accepted_per_view=accepted, repeated_callable_batches=shared,
                alias_calls=raw_calls, slot_calls=split_calls)
