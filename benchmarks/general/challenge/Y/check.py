"""python3 -B check.py PATH_TO_TRIAL_PY"""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from competitor import competitor


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for left, right in zip(actual, expected):
            exact(left, right)
    else:
        assert actual == expected, (actual, expected)


def replay(job):
    """Per-slot simulation plus an independent census of output grouping."""
    kind, initial, rows = job
    live = [[key, rule, 0, 0] for key, rule in initial]
    labels = [(0, raw) for key, raw in initial]
    events = []
    single = full = partial = grouped_events = splits = 0
    for row, (delta, edit) in enumerate(rows):
        changed = set()
        before = len(events)
        for i, slot in enumerate(live):
            key, rule, age, old = slot
            age += delta
            slot[2] = age
            if kind == "frames":
                rem = age % sum(rule)
                state = 0
                while rem >= rule[state]:
                    rem -= rule[state]
                    state += 1
                notice = state
            elif kind == "parts":
                use, stock, pack = rule
                units = max(0, age * use - stock)
                full_packs, remainder = divmod(units, pack)
                state = full_packs + int(remainder != 0)
                notice = ((state - old) * pack, stock + state * pack - age * use)
            else:
                state = old
                crossed = []
                while rule * (state + 1) * (state + 2) <= 2 * age:
                    state += 1
                    crossed.append(state)
                notice = tuple(crossed)
            if state != old:
                slot[3] = state
                events.append((row, key, notice))
                changed.add(labels[i])

        groups = len(set(labels))
        if 2 * groups <= len(live) and changed:
            grouped_events += len(events) - before
            if len(changed) == 1:
                single += 1
            elif len(changed) == groups:
                full += 1
            else:
                partial += 1
        if edit is not None:
            pos, key, raw = edit
            live[pos] = [key, raw, 0, 0]
            labels[pos] = (1, row)
            if 2 * groups <= len(live) and len(set(labels)) > groups:
                splits += 1
    final = tuple((k, age, state) for k, _, age, state in live)
    return (tuple(events), final), (single, full, partial, grouped_events, splits)


def verify(target, job):
    expected, counts = replay(job)
    for solve in (target.direct, target.strong, target.optimized):
        exact(solve(job), expected)
    actual = competitor(job)
    exact(actual, expected)
    return actual, expected, counts


def toys():
    for kind, rules in (
        ("frames", ((1,), (1, 2), (2, 1, 3))),
        ("parts", ((2, 0, 1), (5, 1, 9), (1, 12, 3))),
        ("levels", (1, 2, 7)),
    ):
        yield kind, (), ((1, None),)
        yield kind, ((0, rules[0]),), ()
        for design in product(rules, repeat=4):
            initial = tuple((i % 2, r) for i, r in enumerate(design))
            rows = ((0, (0, 0, rules[0])), (1, None), (2, (2, 0, rules[1])),
                    (0, (1, 1, rules[1])), (6, None), (31, (3, 1, rules[0])),
                    (1, (3, 2, rules[2])), (2, None), (1, None))
            yield kind, initial, rows
        for n in (2, 5, 8, 17):
            initial = tuple((i % 3, rules[i % min(n // 2, 3)]) for i in range(n))
            rows = tuple((t % 7, (t % n, t % 3, rules[t % 3])) for t in range(3 * n))
            yield kind, initial, rows
    big = 1 << 96
    for kind, raw in (("frames", (1, 2, 5)), ("parts", (17, 2, 13)), ("levels", big)):
        yield kind, ((0, raw),) * 8, ((big, (0, 3, raw)), (1, None), (5 * big, None))
    slots = tuple((i, 2) for i in range(8))
    resets = tuple((0, (i, 7 - i, 2)) for i in range(8))
    yield "levels", slots, resets + tuple((2 * i, None) for i in range(1, 65))


def main(path):
    spec = spec_from_file_location("subject", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    print("seed case events final single full partial grouped_events splits")
    for seed in (1, 2):
        for name, payload in target.cases(seed).items():
            answer, expected, counts = verify(target, payload)
            saved.append((answer, expected))
            print(seed, name, len(answer[0]), len(answer[1]), *counts)
    for n, job in enumerate(toys(), 1):
        verify(target, job)
    for answer, expected in saved:
        exact(answer, expected)
    print(n, "additional jobs passed and saved outputs rechecked")


if __name__ == "__main__":
    main(sys.argv[1])
