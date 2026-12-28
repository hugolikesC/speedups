"""Differential checks for the static range benchmark."""

from itertools import product

import trial


def validate(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for child in value:
            validate(child, depth + 1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    elif type(value) is str:
        assert value.isascii()
    else:
        assert value is None or type(value) in (bool, bytes)


def check(payload, expected=None):
    before = repr(payload)
    validate(payload)
    assert len(before) < 2**20
    results = []
    for method in (trial.optimized, trial.direct, trial.strong, trial.optimized):
        result = method(payload)
        assert type(result) is tuple and len(result) == len(payload[2])
        validate(result)
        assert len(repr(result)) < 2**20
        assert repr(payload) == before
        results.append(result)
    if expected is None:
        expected = results[1]
    assert all(result == expected for result in results)
    return results[0]


def oracle(kind, data, request):
    lo, hi, state = request
    if kind == "schedule":
        lateness = []
        for r, p, h in data[lo:hi + 1]:
            if state < r:
                state = r
            state += p
            lateness.append(state - h)
        return state, max(lateness)
    if kind == "peak":
        best = 0
        for i in range(lo, hi + 1):
            score = 0
            for j in range(i, hi + 1):
                score += data[j]
                if score > best:
                    best = score
        return best
    # Check independently one bit at a time, including a high bit.
    result = 0
    for bit in (1, 2, 4, 8, 1 << 63):
        value = bool(state & bit)
        for i in range(lo, hi + 1):
            keep, toggle = data[i]
            if not keep & bit:
                value = False
            if toggle & bit:
                value = not value
        if value:
            result += bit
    return result


def all_intervals():
    top = 1 << 63
    for n in (1, 2, 7, 8, 9, 11, 15, 16, 17, 31, 32, 33):
        inputs = (
            ("schedule", tuple(((i * 13) % 57, i % 9 + 1, 37 + i % 17) for i in range(n))),
            ("peak", tuple((i * 5 + 1) % 11 - 5 for i in range(n))),
            ("stencil", tuple(((top if i % 3 else 0) | (7 * i % 16),
                               (top if i % 2 else 0) | (9 * i % 16)) for i in range(n))),
        )
        for kind, data in inputs:
            requests = tuple((a, b, None if kind == "peak" else (a + b) % 16)
                             for a in range(n) for b in range(a, n))
            requests += requests[::-3]
            expected = tuple(oracle(kind, data, req) for req in requests)
            check((kind, data, requests), expected)


def edge_cases():
    check(("peak", (), ()), ())
    check(("schedule", ((10, 1, 11), (0, 2, 2)), ((0, 1, 0),)), ((13, 11),))
    check(("schedule", ((0, 2, 2), (10, 1, 11)), ((0, 1, 0),)), ((11, 0),))
    # Enumerate sign patterns, including the empty best subarray.
    for signs in product((-1, 1), repeat=5):
        data = signs * 2
        queries = tuple((i, 9, None) for i in range(10))
        check(("peak", data, queries), tuple(oracle("peak", data, q) for q in queries))

    # Few queries on a longer source, then dense queries beyond the space cap.
    for n, m in ((53, 11), (5100, 5100)):
        requests = ((0, n - 1, None),) + ((1, 2, None),) * (m - 1)
        check(("peak", (1,) * n, requests), (n,) + (2,) * (m - 1))


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    first, second = trial.cases(1), trial.cases(2)
    saved = []
    for seed, stream in ((1, first), (2, second)):
        assert tuple(stream) == ("first", "second", "third", "adverse")
        assert stream == trial.cases(seed)
        for key, payload in stream.items():
            assert first[key] != second[key]
            result = check(payload)
            saved.append((result, repr(result)))
    all_intervals()
    edge_cases()
    assert all(repr(result) == original for result, original in saved)
    print("All job, interval, order and fallback checks passed.")


if __name__ == "__main__":
    main()
