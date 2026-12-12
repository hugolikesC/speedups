"""Generated correctness checks for three-predicate filters. No timing required."""

from collections import Counter

from order import run


class _Row:
    __slots__ = ("_truthy", "compared")
    __hash__ = None

    def __init__(self, truthy=False):
        self._truthy = truthy
        self.compared = False

    def __bool__(self):
        return self._truthy

    def _compare(self, other):
        self.compared = True
        raise AssertionError("rows must not be compared")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = _compare


class _Probe:
    __slots__ = ("_observe", "_bit")
    __hash__ = None

    def __init__(self, observe, bit):
        self._observe = observe
        self._bit = bit

    def __bool__(self):
        return False

    def __call__(self, row):
        return self._observe(row, self._bit)


def _same(left, right):
    return len(left) == len(right) and all(a is b for a, b in zip(left, right))


def _check(run, masks, pool_size, slots):
    """Set bits denote successes. A zero pool size gives each position its own row."""
    pool = {}
    rows = []
    truth = {}
    for i, mask in enumerate(masks):
        token = (mask, i % pool_size) if pool_size else i
        if token not in pool:
            pool[token] = _Row(bool(i % 2))
        row = pool[token]
        truth[id(row)] = mask
        rows.append(row)
    original = tuple(rows)
    expected = [r for r in original if all(truth[id(r)] & bit for bit in slots)]
    copies = Counter(map(id, original))
    calls = Counter()
    foreign = False

    def observe(row, bit):
        nonlocal foreign
        ident = id(row)
        if ident not in truth:
            foreign = True
            return False
        calls[ident, bit] += 1
        return bool(truth[ident] & bit)

    probes = {bit: _Probe(observe, bit) for bit in slots}
    result = run(tuple(probes[bit] for bit in slots), rows)
    if any(row.compared for row in pool.values()):
        raise AssertionError("rows must not be compared")
    if foreign or not _same(rows, original):
        raise AssertionError("foreign row or changed input order")
    if type(result) is not list or not _same(result, expected):
        raise AssertionError("incorrect result type, order, multiplicity or identity")

    # Visits can arrive in any order. Identical references cannot reveal the
    # specific position visited. These bounds are exact for observable traces.
    # Distribute rejecting calls cyclically across the copies, using a fresh
    # predicate slot for each lap within a group of aliased predicates.
    multiplicities = Counter(slots)
    for ident, n in copies.items():
        failed = 0
        total = 0
        for bit, width in multiplicities.items():
            count = calls[ident, bit]
            if count > n * width:
                raise AssertionError("predicate slot evaluated more than once")
            total += count
            if not truth[ident] & bit:
                failed += count
        if all(truth[ident] & bit for bit in slots):
            if total != 3 * n:
                raise AssertionError("missing success on a matching position")
        elif failed < n:
            raise AssertionError("missing rejection on a nonmatching position")


def _cases():
    for mask in range(8):
        yield [mask], 0, (1, 2, 4)
        yield [mask] * 33, 1, (1, 2, 4)
        yield [mask] * 65, 0, (1, 2, 4)
    for n in (2, 3, 7, 8, 9, 15, 16, 17, 31, 32, 33, 63, 64, 65, 127, 128, 129,
              175, 176, 177, 255, 256, 257, 415, 416, 417, 511, 512, 513,
              1023, 1024, 1025, 2049, 4097, 8193):
        # The most frequent rejecting predicate changes twice. Each third
        # also contains successes and correlated failures.
        masks = [(6, 5, 3)[3 * i // n] if i % 5 else (7, 0, 7)[(i // 5) % 3]
                 for i in range(n)]
        yield masks, 0, (1, 2, 4)
        yield [(5 * i + 3) % 8 for i in range(n)], 3, (1, 2, 4)
    for slots in ((1, 1, 2), (4, 2, 4), (2, 2, 2)):
        for pool_size in (0, 1):
            yield list(range(8)) * 17, pool_size, slots


def verify(run):
    """Check a filter implementation and return the number of batches checked."""
    count = 0
    for count, args in enumerate(_cases(), 1):
        try:
            _check(run, *args)
        except AssertionError as exc:
            raise AssertionError(f"batch {count} failed ({exc})") from exc
    return count


if __name__ == "__main__":
    print(f"Passed {verify(run)} generated batches.")
