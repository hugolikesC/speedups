"""Check full frames and the ranking shortcut using independent arithmetic."""

import re

import workload


LIMIT = 1 << 63


def number(x):
    return type(x) is int and -LIMIT < x < LIMIT


def fields(pairs):
    assert type(pairs) is tuple
    seen = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        name, value = pair
        assert type(name) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", name)
        assert name not in seen and number(value)
        seen.add(name)
    return seen


def independent(item, data):
    rest, code = divmod(item, 32)
    rest, prefix = divmod(rest, 32)
    suffix, gap = divmod(rest, 32)
    symbol, root = divmod(code, 16)
    latest = data[f"files_{root}"]
    if latest < 0:
        return 0
    score = 200 + 20 * (data["focus"] == root) - 3 * prefix - 4 * gap - suffix
    if symbol:
        version = data[f"symbols_{root}"]
        if version < 0:
            return 0
        age = latest - version
        score -= 12
        if age > 0:
            score -= 60 if age >= 20 else 3 * age
    return score


def exact(result, expected):
    assert type(result) is tuple and len(result) == len(expected)
    for i, (got, want) in enumerate(zip(result, expected)):
        assert type(got) is tuple and len(got) == len(want)
        assert all(number(x) for x in got) and got == want, (i, got, want)


def verify(payload, saved, name=None):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    before = repr(payload)
    assert before.isascii() and len(before) <= 1 << 20
    keys = fields(initial)
    assert 1 <= len(keys) <= 128
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    k = workload.k()
    assert number(k) and k == 8
    expected = []
    state = dict(initial)
    prior = {}
    amount = repeats = hits = raw_changes = stable = certified = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert fields(changes) <= keys
        state.update(changes)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert 1 <= k <= min(256, len(items))
        assert all(number(i) and 0 <= i < 2**20 for i in items)
        amount += len(items)
        repeats += len(items) - len(set(items))
        raw = []
        bands = []
        for item in items:
            value = workload.score(item, state.__getitem__)
            assert number(value) and value == independent(item, state)
            level = workload.post(value)
            # Count all the rounded band boundaries crossed, including ties.
            assert number(level) and level == sum(value >= b for b in range(5, 196, 10))
            raw.append(value)
            bands.append(level)
        reply = tuple(sorted(range(len(items)), key=lambda i: (-bands[i], i))[:k])
        expected.append(reply)
        if items in prior:
            old, old_bands, answer = prior[items]
            hits += 1
            raw_changes += raw != old
            stable += answer == reply
            # Express the guard independently as a comparison of sort keys.
            j = answer[-1]
            cutoff = (-old_bands[j], j)
            if all(a == b or min((-a, i), (-b, i)) > cutoff
                   for i, (a, b) in enumerate(zip(old_bands, bands))):
                assert answer == reply
                certified += 1
        prior[items] = raw, bands, reply
    assert 1024 <= amount <= 24_000
    actual = workload.special(payload)
    exact(actual, expected)
    assert repr(payload) == before
    assert repr(actual).isascii() and len(repr(actual)) <= 1 << 20
    saved.append((actual, tuple(expected)))
    if name is not None:
        # A separate job ending after the eighth frame must give that prefix.
        exact(workload.special((initial, frames[:8])), expected[:8])
        assert len(set(expected)) > 1 and 3000 <= amount <= 8000
        print(name, "frames", len(frames), "items", amount, "duplicate positions", repeats,
              "layouts", len(prior), "revisits", hits, "raw changes on revisit", raw_changes,
              "same winners on revisit", stable, "certified", certified,
              "distinct replies", len(set(expected)))
    return actual


def setup():
    rows = [("focus", 0)]
    for root in range(16):
        v = 100 if root == 0 else 20 if root == 1 else -1
        rows.extend(((f"files_{root}", v), (f"symbols_{root}", v)))
    return tuple(rows)


def hand(saved):
    # Eleven candidates decide the ranking. The remaining positions belong
    # to closed roots. The two identical 18-point hits must both survive.
    rows = (0, 16, 1, 17, 20 << 15, (20 << 15) + 1, (20 << 15) + 1,
            (30 << 15) + 16, 15 << 5, 17, 2) + (3,) * 117
    edits = ((), (("symbols_0", -1),), (("focus", 1),), (("files_1", 40),),
             (("files_0", -1), ("files_1", -1)), (("symbols_0", 100), ("focus", 0)),
             (("files_0", 100), ("files_1", 20)), (("files_1", 20),))
    first = (0, 1, 2, 4, 3, 9, 5, 6)
    zeros = tuple(range(8))
    known = (first, (0, 2, 4, 3, 9, 5, 6, 8), (0, 2, 3, 5, 6, 9, 4, 8),
             (0, 2, 5, 6, 4, 8, 3, 9), zeros, zeros, first, first)
    result = verify((setup(), tuple((edit, rows) for edit in edits)), saved)
    exact(result, known)


def limits(saved):
    # All metadata groups, maximum feature penalties, exact half bands,
    # large revision gaps, reversed layouts and context changes while away.
    long = tuple(g + ((13 * i + g) % 32) * 32 + ((7 * i + g // 4) % 32) * 1024 + (i // 2) * 32768
                 for i in range(64) for g in range(32))
    short = (2**20 - 1, 17, 1, 17, 16, 0, 31, 0)
    cases = (
        ((), long),
        ((("files_15", LIMIT - 1), ("symbols_15", 0), ("focus", 15)), short),
        ((("files_0", 0), ("symbols_0", LIMIT - 1)), long[::-1]),
        ((("focus", 1), ("files_1", 21)), long),
        ((("symbols_15", LIMIT - 1),), long),
        ((("files_15", -1), ("symbols_0", -1)), short),
        ((("files_1", -1), ("files_0", -1)), long),
        ((("files_15", LIMIT - 1),), long[::-1]),
    )
    verify((setup(), cases), saved)
    for raw in range(-248, 221):
        assert workload.post(raw) == sum(raw >= x for x in range(5, 196, 10))


def main():
    label = workload.label()
    assert type(label) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", label)
    previous = {}
    saved = []
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workload.cases(seed)
        assert cases["ordinary"] != cases["adverse"]
        for name, job in cases.items():
            if name in previous:
                assert job[0] != previous[name][0] and job[1] != previous[name][1]
            previous[name] = job
            verify(job, saved, (seed, name))
    hand(saved)
    limits(saved)
    for result, expected in saved:
        exact(result, expected)
    print("ok")


if __name__ == "__main__":
    main()
