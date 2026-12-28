"""Deterministic, independent checks. Run with python3 -B check.py."""

from random import Random

import trial


def _plain(x, depth=0):
    assert depth <= 12
    if type(x) is tuple:
        for v in x:
            _plain(v, depth + 1)
    elif type(x) is str:
        assert x.isascii()
    elif type(x) is int:
        assert x.bit_length() <= 256
    else:
        assert type(x) in (bool, bytes, type(None))


def _reference(payload):
    kind, initial, rows = payload

    def fresh(key, rule):
        aux = rule[0] if kind == "frames" else rule[1] if kind == "parts" else 0
        return key, rule, 0, 0, aux

    slots = [fresh(*item) for item in initial]
    events = []
    for i, (amount, edit) in enumerate(rows):
        for pos, (key, rule, age, old, aux) in enumerate(slots):
            age += amount
            state = old
            if kind == "frames":
                aux -= amount
                while aux <= 0:
                    state = (state + 1) % len(rule)
                    aux += rule[state]
                notice = state
            elif kind == "levels":
                aux += amount
                gained = []
                while aux >= rule * (state + 1):
                    state += 1
                    aux -= rule * state
                    gained.append(state)
                notice = tuple(gained)
            else:
                usage, _, pack = rule
                aux -= amount * usage
                while aux < 0:
                    state += 1
                    aux += pack
                notice = ((state - old) * pack, aux)
            if state != old:
                events.append((i, key, notice))
            slots[pos] = key, rule, age, state, aux
        if edit:
            pos, key, rule = edit
            slots[pos] = fresh(key, rule)
    return tuple(events), tuple((k, age, state) for k, _, age, state, _ in slots)


def _counted(method, payload):
    # Instrument only the check process. Restore the factory even on failure.
    original = trial._operators
    calls = [0, 0, 0]

    def count(f, i):
        def wrapped(*args):
            calls[i] += 1
            return f(*args)
        return wrapped

    def operators(kind):
        return tuple(count(f, i) for i, f in enumerate(original(kind)))

    trial._operators = operators
    try:
        return method(payload), tuple(calls)
    finally:
        trial._operators = original


def _check(payload, report=None):
    expected = _reference(payload)
    before = repr(payload)
    counts = []
    for method in (trial.direct, trial.strong, trial.optimized):
        actual = method(payload)
        assert actual == expected and repr(payload) == before, (report, method.__name__)
        if report:
            _plain(actual)
            assert len(repr(actual)) < 2**20
            again, work = _counted(method, payload)
            assert again == actual
            counts.append(work)
    if report:
        print(report, "events", len(expected[0]), "calls", counts)
    return actual, expected


def _extras(seed):
    rng = Random(seed)
    for kind, rules in (("frames", ((1,), (1, 2), (3, 1, 4), (5, 6))),
                        ("levels", (1, 2, 3, 6)),
                        ("parts", ((1, 0, 1), (7, 4, 2), (1, 10, 4), (3, 3, 3)))):
        yield kind, (), ((1, None),)
        for n in (1, 4, 9, 16):
            initial = tuple((100 - k, rules[k % 2]) for k in range(n))
            rows = []
            for i in range(60):
                edit = None
                if rng.randrange(3) == 0:
                    edit = rng.randrange(n), 500 + i, rng.choice(rules)
                rows.append((rng.choice((0, 1, 2, 3, 12, 24)), edit))
            for end in (0, 1, 3, 15, 60):
                yield kind, initial, tuple(rows[:end])
        # Cross the grouping cutoff after a tie, then continue on the same row iterator.
        initial = tuple((k, rules[k % 2]) for k in range(8))
        rows = ((8, (7, 110, rules[0])), (0, (2, 120, rules[0])),
                (1, (3, 130, rules[1])), (4, (4, 140, rules[2])),
                (0, (0, 150, rules[1])), (16, None))
        yield kind, initial, rows


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    first = trial.cases(1)
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("first", "second", "third", "adverse")
        assert jobs == trial.cases(seed)
        for name, payload in jobs.items():
            _plain(payload)
            assert len(repr(payload)) < 2**20
            assert seed == 1 or payload != first[name]
            saved.append(_check(payload, (name, seed)))
        for payload in _extras(seed):
            _check(payload)
    assert all(answer == expected for answer, expected in saved)
    print("passed")


if __name__ == "__main__":
    main()
