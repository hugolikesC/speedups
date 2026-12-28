"""Differential tests for ordered, mutable group selection."""

from itertools import product

import trial


def oracle(payload):
    kind, initial, rows, requests = payload
    current = list(initial)
    replies = []
    for edits, target, arg in requests:
        for pos, key in edits:
            current[pos] = key
        selected = [row for key, row in zip(current, rows) if key == target]
        if kind == "notify":
            result = tuple(uid for uid, mask in selected if arg & mask)
        elif kind == "fill":
            lines = []
            filled = 0
            for lot, quantity in selected:
                end = min(arg, filled + quantity)
                if end > filled:
                    lines.append((lot, end - filled))
                filled = end
            result = tuple(lines), arg - filled
        else:
            x, y = arg
            ranked = [(abs(x - u) + abs(y - v), rank, uid)
                      for rank, (uid, u, v) in enumerate(selected)]
            result = None
            if ranked:
                distance, _, uid = min(ranked)
                result = distance, uid
        replies.append(result)
    return tuple(replies)


def domain(data, depth=0):
    t = type(data)
    if t is tuple:
        assert depth < 12
        for child in data:
            domain(child, depth + 1)
    elif t is int:
        assert data.bit_length() <= 256
    elif t is str:
        assert data.isascii()
    else:
        assert t is bytes or t is bool or data is None


def compare(payload):
    expected = oracle(payload)
    answers = []
    for algorithm in (trial.optimized, trial.strong, trial.direct):
        result = algorithm(payload)
        assert result == expected and repr(result) == repr(expected)
        domain(result)
        answers.append(result)
    return answers, expected


def generated():
    labels = trial.label()
    assert type(labels) is tuple and len(set(labels)) == len(labels) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels)
    saved = []
    other = trial.cases(2)
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("first", "second", "third", "adverse")
        assert jobs == trial.cases(seed)
        for name, payload in jobs.items():
            if seed == 1:
                assert payload != other[name]
            domain(payload)
            original = repr(payload)
            answers, expected = compare(payload)
            assert original == repr(payload)
            assert max(len(original), len(repr(expected))) < 1 << 20
            saved.append((answers, expected))
    for answers, expected in saved:
        assert all(answer == expected for answer in answers)


def all_tasks(keys, steps):
    ids = range(len(keys))
    # Vehicle distances tie. The first row has the largest identifier.
    for kind, rows, arg in (
        ("notify", tuple((i, 3) for i in ids), 1),
        ("fill", tuple((i, 1 + i % 4) for i in ids), 7),
        ("dispatch", tuple((1000 - i, 1, 1) for i in ids), (0, 0)),
    ):
        compare((kind, keys, rows, tuple((edits, key, arg) for edits, key in steps)))


def extra():
    for n in range(5):
        for keys in product((0, 1), repeat=n):
            steps = [((), k) for k in (0, 1, 2)]
            for i, new in product(range(n), range(3)):
                steps.extend([(((i, new),), new), ((), keys[i]),
                              (((i, new), (i, keys[i])), new)])
            all_tasks(keys, steps)
    all_tasks((), [])
    # Grow a cached group past its limit, shrink it, recycle an empty label,
    # evict with distinct misses, and then revisit both early groups.
    keys = (0,) * 32 + (1,) * 35 + (2,)
    steps = [((), 0), ((), 1), ((), 3), (((32, 0),), 0),
             (((1, 3),), 0), ((), 3), (((1, 2),), 3), (((67, 3),), 3)]
    steps += [((), 10**15 + i) for i in range(12)]
    steps += [(((67, 0), (32, 1)), 0), ((), 1), ((), 3)]
    all_tasks(keys, steps)


if __name__ == "__main__":
    generated()
    extra()
    print("All eight generated jobs and 99 additional differential jobs passed")
