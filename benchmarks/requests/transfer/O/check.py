"""Fresh recursive oracle, full-column comparisons and playlist invariants."""

if __package__:
    from .workload import cases, special
else:
    from workload import cases, special


def _scalar(x):
    return (x is None or (type(x) is int and abs(x) <= 10**18)
            or (type(x) in (str, bytes) and len(x) <= 2048))


def _same(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(a) is type(b) and a == b for a, b in zip(actual, expected))


class _Page:
    def __init__(self, inputs, compute):
        self.raw = inputs
        self.compute = compute
        self.memo = {}
        self.depth = {}

    def read(self, i):
        assert type(i) is int and 0 <= i < len(self.raw)
        return self.raw[i]

    def answer(self, q):
        if q not in self.memo:
            self.depth[q] = 1

            def ask(child):
                assert type(child) is int and 0 <= child < q
                x = self.answer(child)
                self.depth[q] = max(self.depth[q], self.depth[child] + 1)
                return x

            x = self.compute(q, self.read, ask)
            assert self.depth[q] <= 24 and _scalar(x)
            self.memo[q] = x
        return self.memo[q]

    def page(self, requests):
        return tuple(map(self.answer, requests))


def _ranking(page):
    # Derive the eligible order from raw columns with an explicit tie breaker.
    x = page.raw
    allowed = [i for i in range(96) if not x[192 + i] and (not x[688] or x[288 + i])]
    allowed.sort(key=lambda i: (3 * x[96 + i] - 2 * x[i], i))
    assert page.answer(288) == bytes(allowed)
    assert page.answer(493) == len(allowed)
    assert page.answer(494) == sum(x[384 + i] for i in allowed)
    for p, i in enumerate(allowed):
        caption, studio = x[480 + i], x[576 + i]
        if studio is not None:
            caption += " — " + x[672 + studio]
        assert page.answer(289 + p) == caption
        assert page.answer(385 + p) == x[384 + i]
    for p in range(len(allowed), 96):
        assert page.answer(289 + p) is None and page.answer(385 + p) == 0
    return bytes(allowed)


def _official(seed):
    samples = cases(seed)
    assert type(samples) is dict and set(samples) == {"automatic-playlist"}
    assert samples == cases(seed)
    initial, count, compute, frames = samples["automatic-playlist"]
    assert type(initial) is tuple and len(initial) == 689 and all(map(_scalar, initial))
    assert type(count) is int and count == 496 and type(frames) is list and len(frames) == 120
    direct = special(initial, count, compute)
    complete = special(initial, count, compute)
    raw, kept = list(initial), []
    orders = []
    total = reached = skipped = large = 0
    for delta, ids in frames:
        assert type(delta) is dict and type(ids) is tuple and len(ids) <= 200
        assert all(type(q) is int and 0 <= q < count for q in ids)
        for i, value in delta.items():
            assert type(i) is int and 0 <= i < len(raw) and _scalar(value)
            raw[i] = value
        page = _Page(raw, compute)
        want = page.page(ids)
        changes = delta.copy()
        got = direct.apply(changes, ids)
        assert changes == delta
        changes.clear()
        _same(got, want)
        if len(ids) > 1:
            assert ids[-2] in ids[:-2] and ids[-1] in ids[:-2]
            assert got[-2] is not None and got[-1] > 0
        kept.append((got, want))
        total += len(ids)
        reached += len(page.memo)
        skipped += not ids
        large += len(ids) == 198
        # A separate instance also receives all questions after every update.
        # These extra checks are excluded from the demand and reach counts.
        for start in range(0, count, 197):
            block = tuple(reversed(range(start, min(start + 197, count))))
            block += (block[0], block[-1])
            _same(complete.apply(delta if not start else {}, block), page.page(block))
        order = _ranking(page)
        if ids:
            orders.append(order)
    for got, want in kept:
        _same(got, want)
    assert 2000 <= total <= 20000 and reached <= 80000
    membership = sum(set(a) != set(b) for a, b in zip(orders, orders[1:]))
    reordered = sum(a != b for a, b in zip(orders, orders[1:])) - membership
    assert membership and reordered and skipped and large
    print(f"seed {seed} passed {total} requests, {reached} reached pairs, {large} large "
          f"pages, {skipped} silent frames, {membership} set changes, {reordered} pure reorders")


def _edges():
    initial, count, compute, _ = cases(1)["automatic-playlist"]
    editor = special(initial, count, compute)
    ids = (495, 288, 493, 494, 289, 385, 481, 288)
    empty = (None, b"", 0, 0, None, 0, 0, b"")
    _same(editor.apply({192 + i: 1 for i in range(96)}, ()), ())
    _same(editor.apply({688: 1, 192: 0, 288: 0}, ids), empty)
    _same(editor.apply({0: 3, 96: 2, 480: "Solo", 576: None, 384: 61}, ()), ())
    _same(editor.apply({288: 1}, ids),
          ("1 track · 1:01 · Starts with Solo", b"\0", 1, 61, "Solo", 61, 61, b"\0"))
    # Track 1 ties track 0, then overtakes it. Both have initially equal text.
    second = {193: 0, 289: 1, 1: 3, 97: 2, 481: "Solo", 577: None, 385: 125}
    _same(editor.apply(second, (288, 385, 494)), (b"\0\1", 61, 186))
    _same(editor.apply({1: 4}, (288, 385, 494)), (b"\1\0", 125, 186))
    _same(editor.apply({577: 0, 672: "Mix"}, ()), ())
    _same(editor.apply({673: "Mix", 577: 1}, (289,)), ("Solo — Mix",))
    _same(editor.apply({672: "Old", 673: "New"}, (289, 193)), ("Solo — New", "Solo — New"))
    _same(editor.apply({288: 0, 289: 0}, ids), empty)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable checks")
    for seed in (1, 2):
        _official(seed)
    _edges()
    print("empty, singleton, equal-label reorder, tied scores and credit changes passed")
