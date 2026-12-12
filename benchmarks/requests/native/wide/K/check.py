"""Replay buyer pages and audit the full catalogue at selected checkpoints."""
from hashlib import sha256
import json

from workload import cases, special


def _scalar(v):
    return (v is None or (type(v) is int and abs(v) <= 10**18)
            or (type(v) in (str, bytes) and len(v) <= 2048))


def _equal(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(a) is type(b) for a, b in zip(actual, expected))
    assert actual == expected


def _reference(data, count, compute, questions, reads):
    # A fresh recursive memo. Include the full child height even on a hit.
    memo, heights = {}, {}

    def read(i):
        assert type(i) is int and 0 <= i < len(data)
        reads.add(i)
        return data[i]

    def ask(q):
        assert type(q) is int and 0 <= q < count
        if q in memo:
            return memo[q]
        height = 1

        def lower(p):
            nonlocal height
            assert type(p) is int and 0 <= p < q
            answer = ask(p)
            height = max(height, 1 + heights[p])
            return answer

        v = compute(q, read, lower)
        assert _scalar(v) and height <= 24
        memo[q], heights[q] = v, height
        return v

    result = tuple(map(ask, questions))
    del ask
    return result, memo, max(heights.values(), default=0)


def _whole(data, compute, engine):
    # Independent calculation by sorting all eligible rows and rounding
    # with quotient and remainder. Test internal questions as well as reports.
    fees, delays, rates = [], [], []
    for i in range(15360, 15648, 6):
        mode, bp, fee0, day0, fee1, day1 = data[i:i + 6]
        fee, days = (fee1, day1) if data[-1] else (fee0, day0)
        active = mode == "open" and fee is not None
        fees.append(fee if active else None)
        delays.append(days if active else None)
        rates.append(10000 - bp if active else None)
    full = fees + delays + rates
    for i in range(0, 15360, 10):
        qty = data[i]
        valid, costs = [], [None] * 3
        for j in range(3):
            k = i + 1 + 3 * j
            seller, price, stock = data[k:k + 3]
            if fees[seller] is not None and price is not None and stock >= qty:
                cents, rest = divmod(price * qty * rates[seller], 10000)
                costs[j] = cents + (rest >= 5000) + fees[seller]
                valid.append((costs[j], delays[seller], j, seller, stock - qty))
        full.extend(costs)
        if not valid:
            full.extend([None] * 6 + ["unavailable"])
            continue
        valid.sort()
        total, days, winner, seller, left = valid[0]
        gap = valid[1][0] - total if len(valid) > 1 else None
        status = "ready" if left >= qty else "low stock"
        full.extend((winner, seller, total, days, left, gap,
                     "single offer" if len(valid) == 1 else status))

    forward = []
    for q in range(len(full)):
        forward.append(compute(q, data.__getitem__, forward.__getitem__))
    _equal(tuple(forward), tuple(full))
    for top in range(len(full), 0, -254):
        page = (*range(top - 1, max(0, top - 254) - 1, -1), 0, top - 1)
        _equal(engine.apply({}, page), tuple(full[q] for q in page))


def _stream(seed):
    samples = cases(seed)
    assert type(samples) is dict and list(samples) == ["supplier-quotes"]
    sample = samples["supplier-quotes"]
    assert type(sample) is tuple
    initial, n, compute, frames = sample
    assert type(initial) is tuple and len(initial) == 15649 and all(map(_scalar, initial))
    assert type(n) is int and n == 15504 and callable(compute)
    assert type(frames) is list and 64 <= len(frames) <= 160
    data = list(initial)
    live, audit = special(initial, n, compute), special(initial, n, compute)
    digest = sha256(json.dumps(initial).encode("ascii"))
    reads, winners, retained = set(), {}, []
    total = reached = depth = switches = 0
    for step, frame in enumerate(frames):
        assert type(frame) is tuple
        edits, questions = frame
        assert type(edits) is dict and type(questions) is tuple and len(questions) <= 256
        for i, v in edits.items():
            assert type(i) is int and 0 <= i < len(data) and _scalar(v)
            data[i] = v
        expected, memo, height = _reference(data, n, compute, questions, reads)
        patch = edits.copy()
        got = live.apply(patch, questions)
        _equal(got, expected)
        retained.append((got, expected))
        assert patch == edits
        patch.clear()
        _equal(audit.apply(dict(reversed(edits.items())), ()), ())
        _equal(audit.apply({}, questions[::-1]), expected[::-1])
        if step in (0, len(frames) - 1) or len(edits) > 1000:
            _whole(data, compute, audit)

        for q, v in memo.items():
            if q >= 144 and (q - 144) % 10 == 3:
                switches += q in winners and winners[q] != v
                winners[q] = v
        depth = max(height, depth)
        total += len(questions)
        reached += len(memo)
        digest.update(json.dumps((edits, questions, got)).encode("ascii"))

    assert 1800 <= total <= 20000 and reached <= 80000
    assert len(winners) == 1536 and switches and all(a == b for a, b in retained)
    assert samples == cases(seed)
    print(f"seed {seed} | {len(frames)} frames | {total} requests | {reached} reached pairs")
    print(f"  {len(reads)} distinct inputs read | depth {depth} | {switches} winner changes")
    print(f"  SHA256 {digest.hexdigest()}")


def _boundaries():
    initial, count, compute, _ = cases(1)["supplier-quotes"]
    data = list(initial)
    data[:10] = [3, 0, 5, 3, 1, 4, 3, 2, 0, 2]
    data[15360:15378] = ["open", 1000, 0, 2, None, 4, "open", 0, 2, 5, 0, 3,
                         "open", 0, 0, 1, None, 8]
    engine = special(tuple(data), count, compute)
    row = tuple(range(144, 154))

    def apply(patch, page=row):
        for k, v in patch.items():
            data[k] = v
        actual = engine.apply(patch, page)
        _equal(actual, _reference(data, count, compute, page, set())[0])
        return actual

    # Three units at five cents less 10% round once from 13.5 to 14.
    assert apply({}) == (14, 14, None, 0, 0, 14, 2, 0, 0, "low stock")
    assert apply({15369: 2})[3] == 0  # same cost and transit, earlier slot
    assert apply({15369: 1})[3:6] == (1, 1, 14)  # faster tie
    apply({15366: "paused"}, ())
    apply({5: 1}, ())
    assert apply({})[3] == 0
    assert apply({15366: "open"})[5] == 5
    assert apply({9: 3})[3:6] == (2, 2, 0)  # exactly enough free stock
    assert apply({15648: 1})[-1] == "single offer"
    assert apply({5: None})[-1] == "unavailable"
    assert apply({15648: 0}, (148,)) == (2,)
    apply({7: 3, 15378: "open", 15380: 0}, ())
    assert apply({}, (148, 148, 149)) == (3, 3, 0)
    assert apply({15380: 40})[3] == 0


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    for example in (1, 2):
        _stream(example)
    _boundaries()
    print("OK")
