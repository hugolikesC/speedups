"""Run python3 -B check.py /path/to/trial.py after inspecting the target."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from competitor import competitor


def _passes(kind, record, key):
    if kind == "search":
        return record.find(key) >= 0
    a, b = key
    if kind == "kits":
        return record[a] >= b
    return not any(a <= t < b for t in record)


def _expected(payload):
    kind, checks, rules, records = payload
    return tuple(bytes(all(_passes(kind, record, checks[i]) for i in rule)
                       for rule in rules) for record in records)


def _verify(target, payload):
    expected = _expected(payload)
    results = []
    for fn in (target.direct, target.strong, target.optimized, competitor):
        result = fn(payload)
        assert type(result) is tuple and all(type(row) is bytes for row in result)
        assert result == expected, (fn.__name__, result, expected)
        results.append(result)
    return results[-1], expected


def _cost(payload):
    # Structural counts: the competitor evaluates every surviving group's
    # distinct tails. The set control evaluates each used index once.
    kind, checks, rules, records = payload
    used = set(i for rule in rules for i in rule)
    flat = len(used) * len(records)
    if kind == "kits":
        return flat, flat
    groups = {}
    for rule in rules:
        if rule:
            lead = checks[rule[0]]
            groups.setdefault(lead, set()).update(checks[i] for i in rule if checks[i] != lead)
    count = sum(1 + (len(tails) if _passes(kind, row, lead) else 0)
                for row in records for lead, tails in groups.items())
    return flat, count


def _fixtures():
    rules = ((), (0,), (0, 1, 2), (0, 2, 1), (1, 0), (1, 1), (), (2, 2, 0))
    for kind, checks, records in (
        ("search", (b"aa", b"", b"aa"), (b"", b"aaa", b"baab", b"a")),
        ("calendar", ((0, 4), (3, 7), (7, 7)), ((), (0,), (4, 4), (3, 7), (7,))),
        ("kits", ((0, 0), (0, 4), (1, 1)), ((0, 0), (4, 0), (4, 1), (3, 1))),
    ):
        yield kind, checks, rules, records
        yield kind, checks, rules, ()
        yield kind, (), (), records
        yield kind, (), ((),) * 5, records

    # Every lead passes and each partition repeats the same tail.
    keys = tuple(bytes([i]) for i in range(48))
    common = tuple(range(32, 48))
    yield "search", keys, tuple((i,) + common for i in range(32)), (bytes(range(48)),) * 3


def _random_jobs(seed):
    rnd = Random(seed).random

    def draw(n):
        return int(rnd() * n)

    for width in (1, 3, 7, 8, 9, 31, 65, 129):
        rules = tuple(tuple(draw(15) for _ in range(draw(7))) for _ in range(width))
        phrases = tuple(bytes(draw(4) for _ in range(draw(5))) for _ in range(15))
        reports = tuple(bytes(draw(4) for _ in range(draw(40))) for _ in range(13))
        yield "search", phrases, rules, reports
        needs = tuple((draw(6), draw(7)) for _ in range(15))
        inventories = tuple(tuple(draw(8) for _ in range(6)) for _ in range(13))
        yield "kits", needs, rules, inventories
        windows = tuple((a, a + draw(9)) for a in (draw(25) - 10 for _ in range(15)))
        calendars = tuple(tuple(sorted(draw(25) - 10 for _ in range(draw(15))))
                          for _ in range(13))
        yield "calendar", windows, rules, calendars


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    for seed in (1, 2):
        jobs = target.cases(seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        for name, job in jobs.items():
            saved.append(_verify(target, job))
            print(seed, name, "set control / competitor condition calls", _cost(job))
        for job in _random_jobs(seed):
            _verify(target, job)
    for job in _fixtures():
        _verify(target, job)
    print("repeated tails", _cost(job))
    assert all(old == expected for old, expected in saved)
    print("ok")


if __name__ == "__main__":
    main(argv[1])
