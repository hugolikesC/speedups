"""Independent truth tables, boundary cases and rule-count projections."""

from random import Random

import trial


def valid(value, depth=0):
    if type(value) is tuple:
        return depth < 12 and all(valid(x, depth + 1) for x in value)
    if type(value) is int:
        return value.bit_length() <= 256
    if type(value) is str:
        return value.isascii()
    return value is None or type(value) in (bytes, bool)


def failures(op, rules, item):
    if op == "message":
        return [i for i, s in enumerate(rules) if item.find(s) != -1]
    if op == "point":
        x, y = item
        return [i for i, (a, b, c) in enumerate(rules) if c < x * a + y * b]
    assert op == "demand" and len(item) == len(rules)
    return [i for i, (v, cap) in enumerate(zip(item, rules)) if cap < v]


def verify(payload):
    op, rules, rows = payload
    assert valid(payload) and len(repr(payload)) < 1 << 20
    bad = [failures(op, rules, item) for _, item in rows]
    expected = tuple(not indices for indices in bad)
    for method in (trial.direct, trial.strong, trial.optimized):
        result = method(payload)
        assert type(result) is tuple and result == expected
        assert all(type(x) is bool for x in result)
    return bad


def projected(payload, bad):
    # Model elementary rule tests, including a repeated test after a missed hint.
    _, rules, rows = payload
    slots = [None] * 128
    last = None
    direct = strong = local = 0
    stop = 32 if sum(not x for x in bad[:32]) >= 24 else len(rows)
    for i, ((key, _), indices) in enumerate(zip(rows, bad)):
        cost = indices[0] + 1 if indices else len(rules)
        direct += cost
        strong += (last is not None) + (0 if last in indices else cost)
        if indices and last not in indices:
            last = indices[0]
        slot = key & 127
        hint = slots[slot] if i < stop else None
        local += (hint is not None) + (0 if hint in indices else cost)
        if indices and hint not in indices:
            slots[slot] = indices[0]
    assert max(strong, local) <= direct + len(rows)
    return direct, strong, local


def stress(seed):
    rng = Random(seed)
    big = 2**255 - 1
    for n in (0, 1, 31, 32, 33, 129):
        for k in (0, 1, 3, 4, 9):
            ids = tuple((i % 5 - 2) * 128 for i in range(n))
            words = ("a", "ab", "aba", "cc", "b", "ab", "xy", "a", "")[:k]
            texts = ("", "aba", "c", "cc", "baa", "xy")
            verify(("message", words, tuple((key, texts[int(rng.random() * 6)]) for key in ids)))
            planes = ((1, 0, 1), (0, 1, 1), (-1, 0, 1), (0, -1, 1),
                      (0, 0, 0), (1, 0, 1), (big, -big, 0), (1, 1, 2), (0, 0, -1))[:k]
            points = ((1, 1), (-2, 0), (0, -2), (2, 2), (big, -big))
            verify(("point", planes, tuple((key, points[i % 5]) for i, key in enumerate(ids))))
            limits = tuple(range(k))
            values = tuple((key, tuple(j + int(rng.random() * 3) - 1 for j in limits))
                           for key in ids)
            verify(("demand", limits, values))

    # Opposite phases around the decline threshold. Every key shares one slot.
    for passed in (23, 24, 32):
        events = ("ok",) * passed + ("a",) * (32 - passed) + ("d", "a", "ok") * 40
        verify(("message", tuple("abcd"), tuple((128 * i, s) for i, s in enumerate(events))))


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    first = None
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("first", "second", "third", "adverse")
        assert jobs == trial.cases(seed)
        if first is not None:
            assert all(jobs[name] != first[name] for name in jobs)
        first = jobs
        for name, job in jobs.items():
            bad = verify(job)
            saved.append((trial.optimized(job), tuple(not indices for indices in bad)))
            print(seed, name, "accepted", sum(not x for x in bad),
                  "projected direct/strong/optimized tests", projected(job, bad))
        stress(seed)
    assert all(result == expected for result, expected in saved)
    print("Checks passed.")


if __name__ == "__main__":
    main()
