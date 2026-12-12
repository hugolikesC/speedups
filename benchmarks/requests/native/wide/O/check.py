"""Reference recursion plus an independent calculation at each delivery cutoff."""

if __package__:
    from .workload import cases, special
else:
    from workload import cases, special


def _same(got, want):
    assert type(got) is tuple and len(got) == len(want)
    assert all(type(a) is type(b) and a == b for a, b in zip(got, want))


class _Page:
    def __init__(self, stock, compute, inputs):
        self.stock, self.compute, self.inputs = stock, compute, inputs
        self.memo, self.depth = {}, {}

    def read(self, i):
        assert type(i) is int and 0 <= i < len(self.stock)
        self.inputs.add(i)
        return self.stock[i]

    def get(self, q):
        if q not in self.memo:
            self.depth[q] = 1

            def ask(child):
                assert type(child) is int and 0 <= child < q
                value = self.get(child)
                self.depth[q] = max(self.depth[q], 1 + self.depth[child])
                return value

            value = self.compute(q, self.read, ask)
            assert value is None or (type(value) is int and abs(value) <= 10**18)
            assert self.depth[q] <= 24
            self.memo[q] = value
        return self.memo[q]


def _all_answers(stock):
    # Recompute each cutoff separately and search delivery times linearly.
    hours = (0, 2, 4, 8, 12, 24, 30, 36, 42, 48, 60, 72)
    out = []
    for base in range(0, len(stock), 21):
        row = stock[base:base + 21]
        balance = [None if x is None else x - row[6 + i] for i, x in enumerate(row[:6])]
        out.extend(balance)
        totals = []
        for cutoff in range(12):
            units = sum(max(0, b + (row[12 + i] if i + 6 <= cutoff else 0))
                        for i, b in enumerate(balance) if b is not None and i <= cutoff)
            totals.append(units)
        out.extend(totals)
        for need in row[18:]:
            out.append(next((h for h, n in zip(hours, totals) if n >= need), None))
    for k in range(48):
        for option in range(3):
            times = [out[p * 21 + 18 + option] for p in range(15 * k, 15 * k + 20)]
            out.append(None if None in times else max(times))
    return out


def _verify(seed):
    group = cases(seed)
    assert type(group) is dict and list(group) == ["kit-availability"] and group == cases(seed)
    initial, count, compute, frames = group["kit-availability"]
    assert type(initial) is tuple and len(initial) == 15225 and count == 15369
    assert type(frames) is list and len(frames) == 111
    live = special(initial, count, compute)
    silent = special(initial, count, compute)
    stock, saved = list(initial), []
    seen, inputs, depths = set(), set(), set()
    total = pairs = 0
    for edits, ids in frames:
        assert type(edits) is dict and type(ids) is tuple and len(ids) <= 256
        assert all(type(q) is int and 0 <= q < count for q in ids)
        for i, value in edits.items():
            assert type(i) is int and 0 <= i < len(initial)
            stock[i] = value
        ref = _Page(stock, compute, inputs)
        expected = tuple(map(ref.get, ids))
        changes = edits.copy()
        got = live.apply(changes, ids)
        _same(got, expected)
        _same(silent.apply(changes, ()), ())
        assert changes == edits
        changes.clear()
        saved.append((got, expected))
        total += len(ids)
        pairs += len(ref.memo)
        seen.update(ref.memo)
        depths.update(ref.depth[q] for q in ids)

    assert 1800 <= total <= 20000 and pairs <= 80000
    assert len(inputs) == len(initial) and len(seen) == count
    assert min(depths) == 1 and max(depths) == 15
    answers = _all_answers(stock)
    assert len(answers) == count
    for start in range(0, count, 253):
        block = tuple(reversed(range(start, min(start + 253, count))))
        ids = block + (block[-1], block[0], block[-1])
        expected = tuple(answers[q] for q in ids)
        _same(live.apply({}, ids), expected)
        _same(silent.apply({}, ids), expected)
    for got, want in saved:
        _same(got, want)
    print(f"seed {seed} passed {total} requests, {pairs} reached pairs, "
          f"{len(inputs)} inputs, {len(seen)} questions, depths {min(depths)}–{max(depths)}")


def _edges():
    initial, count, compute, _ = cases(1)["kit-availability"]
    # Part 15 belongs to both kits 0 and 1. Its local deficit consumes
    # three of seven inbound units. The second depot contributes four now.
    stock = [0] * len(initial)
    b, k = 15 * 21, len(initial)
    stock[b:b + 2] = [5, 4]
    stock[b + 6] = 8
    stock[b + 12:b + 14] = [7, 2]
    stock[b + 18:b + 21] = [4, 8, 11]
    desk = special(tuple(stock), count, compute)
    page = (k + 2, k + 5, k + 8, b, b + 11, b + 17, b + 18, b + 19)
    _same(desk.apply({}, page), (None, None, 0, -3, 4, 10, 2, 30))
    _same(desk.apply({b: 12, b + 12: 0}, page), (None, None, 0, 4, 8, 10, 0, 2))
    _same(desk.apply({b: None}, page), (None, None, 0, None, 4, 6, 2, None))
    _same(desk.apply({b + 6: 3, b + 12: 12}, ()), ())
    _same(desk.apply({b: 7}, page), (30, 30, 0, 4, 8, 22, 0, 2))
    # The last part has only one parent kit.
    _same(desk.apply({k - 1: 1}, (count - 1,)), (None,))
    _same(desk.apply({k - 16: 1}, (count - 1, count - 4)), (24, 0))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable checks")
    for seed in (1, 2):
        _verify(seed)
    _edges()
    print("shared parts, shortages, receipts, recounts and boundary kits passed")
