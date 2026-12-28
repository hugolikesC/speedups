"""Compare full ordered decisions on two example seeds and constructed jobs."""

import importlib.util
import sys

from improved import improved


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _failures(op, rules, item):
    if op == "message":
        return tuple(i for i, phrase in enumerate(rules) if phrase in item)
    if op == "point":
        x, y = item
        return tuple(i for i, (a, b, c) in enumerate(rules) if a*x + b*y > c)
    if op == "demand":
        assert len(item) == len(rules)
        return tuple(i for i, (v, cap) in enumerate(zip(item, rules)) if v > cap)
    raise ValueError(op)


def _edges():
    big = 1 << 160
    for op, rules, item, empty_item in (
            ("message", ("M", "m"), "M", ""),
            ("demand", (0, -1), (1, 0), ()),
            ("point", ((1, 2, 3), (0, 0, 0)), (1, 1), (0, 0))):
        yield op, rules, ()
        yield op, (), ((-128, empty_item),)
        yield op, rules[:1], ((big, item[:1] if op == "demand" else item),)

    texts = ("", "CAT", "catalog", "Cat", "cat", "catCat", "at",
             "a\0b", "a", "\0", "log", "logCat", "atcat", "a\0b\0")
    messages = tuple((128 * (i % 3 - 1), text)
                     for i, text in enumerate(texts * 5))
    phrases = ("at", "Cat", "cat", "catalog", "cat", "a\0b", "log")
    yield "message", phrases, messages
    yield "message", phrases + ("",), messages
    yield "message", ("",), messages

    points = tuple((x % 3, (x, y))
                   for x in range(-8, 9) for y in range(-8, 9))
    for planes in (
            ((0, 0, 0), (0, 0, 7)),
            ((0, 0, 4), (0, 0, -1)),
            ((3, 4, 25), (-3, 4, 25), (0, 0, 0), (3, 4, 25)),
            ((0, -3, -1), (1, 0, 2), (0, 1, 2), (-2, 1, 12)),
            ((1, 1, 7), (-1, 2, 9), (2, 1, 3), (0, 1, 0))):
        yield "point", planes, points
    yield ("point", ((big, -1, big*big), (0, 0, 2), (0, 1, 1)),
           tuple((-big, (big + dx, y)) for dx in (-1, 0, 1) for y in (-1, 0, 1)))

    caps = (-big, -3, 0, 5, 5, big, big + 1, 77, 6)
    # Start with a long accepting phase. Revisit the same sources after
    # switching bottlenecks, sometimes with two failures on the same row.
    phase = ((),) * 48 + ((8,), (8, 3), (0,), (5,), (8,), (0,)) * 12
    phase += ((),) * 18 + ((1,), (2,), (2,), (1,), (), (1, 5)) * 7
    yield ("demand", caps, tuple(
        ((0, 128, -128, big)[i % 4],
         tuple(cap + int(j in bad) for j, cap in enumerate(caps)))
        for i, bad in enumerate(phase)))
    yield "demand", (0,), tuple((1, (v,)) for v in (-big, 0, big, 1, -1))


def _cycles():
    # All sources and all low-seven-bit slots are fresh. Only the rule
    # position is shared. Every record fails exactly one specified rule.
    size = 64
    phrases = tuple(f"[topic-{i}]" for i in range(size))
    planes = tuple((2*i, -1, i*i - 1) for i in range(size))
    caps = (0,) * size
    for name, pattern in (("late", (61, 62, 63)), ("early", tuple(range(8))),
                          ("shift", (63, 63) + (1,) * 28)):
        indices = pattern * (120 // len(pattern))
        jobs = (
            ("message", phrases, tuple((s, phrases[j]) for s, j in enumerate(indices))),
            ("point", planes, tuple((s, (j, j*j)) for s, j in enumerate(indices))),
            ("demand", caps, tuple((s, tuple(int(i == j) for i in range(size)))
                                   for s, j in enumerate(indices))),
        )
        for op, rules, rows in jobs:
            for (_, item), j in zip(rows, indices):
                assert _failures(op, rules, item) == (j,)
            yield name, (op, rules, rows)


def _run(tag, payload, methods):
    op, rules, rows = payload
    expected = tuple(not _failures(op, rules, value) for _, value in rows)
    for method in methods:
        actual = method(payload)
        if type(actual) is not tuple or len(actual) != len(expected):
            raise AssertionError((tag, op, method.__name__, "reply shape"))
        for i, (got, want) in enumerate(zip(actual, expected)):
            if type(got) is not bool or got is not want:
                raise AssertionError((tag, op, method.__name__, i, rows[i], want, got))
    return len(rows), sum(expected)


def _project(payload, shared):
    """Replay rule choices on truth sets. Used only on multi-rule jobs."""
    op, rules, rows = payload
    vector = op == "demand"
    size = len(rules)
    history = {}
    limit = size.bit_length()
    training = []
    front = []
    active = True
    last_passed = None
    tests = passed = 0
    for i, (source, item) in enumerate(rows):
        bad = _failures(op, rules, item)
        if vector and not shared and i >= 8 and passed >= 6:
            tests += bad[0] + 1 if bad else size
            continue
        if i < 8 and not bad:
            passed += 1
        enabled = active
        if vector and shared:
            if last_passed == (not bad):
                active = bool(bad)
            last_passed = not bad
        a, b = history.get(source, (None, None))
        if enabled and a is not None:
            tests += 1
            if a in bad:
                continue
        if op == "point":
            x, y = item
            if all(w >= 0 and (u*u + v*v)*(x*x + y*y) <= w*w
                   for u, v, w in rules):
                assert not bad
                continue
        if enabled and b is not None:
            tests += 1
            if b in bad:
                history[source] = (b, a)
                continue
        paired = front if enabled else ()
        for idx, f in enumerate(paired):
            tests += 1
            if idx in bad:
                j = idx
                break
            tests += 1
            if f in bad:
                j = f
                break
        else:
            tests += (bad[0] + 1 if bad else size) - len(paired)
            if not enabled and not active:
                continue
            j = bad[0] if bad else None
            if shared:
                if len(training) == 2 * limit:
                    training.clear()
                    front.clear()
                training.append(j)
                if j is not None and j + 1 >= limit and training.count(j) == 2:
                    front.append(j)
        if j is not None and j != a:
            history[source] = (j, None) if a is None else (a, j)
    return tests


def main():
    if len(sys.argv) != 3:
        raise SystemExit("expected the original and challenge Python module paths")
    trial = _load("original", sys.argv[1])
    rival = _load("challenge", sys.argv[2])
    methods = (trial.direct, trial.strong, trial.optimized, rival.competitor, improved)
    checked = []
    print("Projected individual rule tests, rival then shared")
    for seed in (1, 2):
        for name, payload in trial.cases(seed).items():
            checked.append(_run((seed, name), payload, methods))
            print(seed, name, _project(payload, False), _project(payload, True))
    print("Generated jobs", len(checked), "rows", sum(n for n, _ in checked))
    for i, payload in enumerate(_edges()):
        checked.append(_run(("edge", i), payload, methods))
        if payload[0] == "demand" and len(payload[1]) > 1 and payload[2]:
            print("demand phase changes", _project(payload, False), _project(payload, True))
    for name, payload in _cycles():
        checked.append(_run((name, payload[0]), payload, methods))
        print(name, payload[0], _project(payload, False), _project(payload, True))
    print("Agreed with full scans across", len(checked), "jobs,",
          sum(n for n, _ in checked), "rows per method,",
          sum(p for _, p in checked), "passing rows per method")


if __name__ == "__main__":
    main()
