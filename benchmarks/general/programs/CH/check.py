"""Offline differential, workload-format and deferred-evaluation checks."""

from itertools import product

import trial


def _allowed(x, depth=0):
    if type(x) is tuple:
        return depth < 12 and all(_allowed(y, depth + 1) for y in x)
    if type(x) is str:
        return x.isascii()
    if type(x) is int:
        return x.bit_length() <= 256
    return x is None or type(x) in (bool, bytes)


def _oracle(payload):
    kind, initial, edits = payload

    def good(x):
        if kind == "pages":
            return all(' ' <= c <= '~' for c in x)
        if kind == "audio":
            return all(-32768 <= s < 32768 for s in x)
        ordered = sorted(x)
        return all(a != b for a, b in zip(ordered, ordered[1:]))

    flags = [good(x) for x in initial]
    answer = [all(flags)]
    for i, value in edits:
        flags[i] = good(value)
        answer.append(all(flags))
    return tuple(answer)


def _verify(payload):
    want = _oracle(payload)
    for apply in (trial.direct, trial.strong, trial.optimized):
        got = apply(payload)
        assert type(got) is tuple and all(type(v) is bool for v in got)
        assert got == want and _allowed(got)
    return got, want


def _unique_tests(flags, changes):
    # Give each version its own identity. No stale or repeated test is legal.
    initial = tuple((i, i, flag) for i, flag in enumerate(flags))
    current = list(initial)
    seen = set()
    want = [all(flags)]

    def stream():
        for t, (i, flag) in enumerate(changes, len(initial)):
            current[i] = i, t, flag
            want.append(all(x[2] for x in current))
            yield i, current[i]

    def check(value):
        i, t, flag = value
        assert current[i] is value and t not in seen
        seen.add(t)
        return flag

    assert trial._deferred(check, initial, stream()) == tuple(want)


def _counts(payload):
    kind, initial, edits = payload
    test = trial._rule(kind)
    counts = []
    for policy in (trial._rescan, trial._incremental, trial._deferred):
        calls = 0

        def counted(value):
            nonlocal calls
            calls += 1
            return test(value)

        policy(counted, initial, edits)
        counts.append(calls)
    assert counts[2] <= counts[1] == len(initial) + len(edits)
    return counts


def main():
    for n in range(1, 4):
        for flags in product((True, False), repeat=n):
            updates = tuple(product(range(n), (True, False)))
            for changes in product(updates, repeat=4):
                _unique_tests(flags, changes)

    _verify(("pages", (), ()))
    _verify(("pages", ("", "\x7f", "ok"), ((1, " "), (2, "\n"), (2, "ok"))))
    _verify(("audio", ((-32768, 32767),), ((0, (32768,)), (0, (-32769,)), (0, (0,)))))
    _verify(("roster", ((1, 1), (2, 2)), ((0, ()), (1, (4, 4)), (1, (4, 5)))))
    names = trial.label()
    assert type(names) is tuple and len(set(names)) == len(names) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    saved = []
    first = trial.cases(1)
    for seed in (1, 2):
        cases = trial.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("first", "second", "third", "adverse")
        assert cases == trial.cases(seed)
        for key, payload in cases.items():
            assert seed == 1 or first[key] != payload
            assert _allowed(payload) and len(repr(payload)) < 2**20
            got, want = _verify(payload)
            saved.append((got, want))
            print(seed, key, len(got), sum(got), *_counts(payload))
    assert all(a == b for a, b in saved)
    print("All checks passed.")


if __name__ == "__main__":
    main()
